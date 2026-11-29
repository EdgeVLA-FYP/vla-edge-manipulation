"""The pick-cube sim as a LeRobot-convention Gymnasium env — a twin of
LeRobot's `so_follower` (same joint names, degrees, gripper 0-100), so a
leader arm or a policy drives it through LeRobot's own tools exactly as it
drives the real arm. Loaded by LeRobot via `envhub/env.py`.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from vla_edge_manipulation.backends.sim import MuJoCoBackend
from vla_edge_manipulation.config import default_config_path, load_config
from vla_edge_manipulation.schema import (
    ACTION_DIM,
    ACTION_KEY,
    CAMERA_KEYS,
    FPS,
    IMAGE_SHAPE,
    JOINT_NAMES,
    OBS_STATE_KEY,
    STATE_DIM,
    image_key,
)

TASK = "pickcube"
_LEROBOT_JOINT_NAMES = [f"{name}.pos" for name in JOINT_NAMES]


def sim_settings(task: str, **make_env_kwargs: Any) -> dict[str, Any]:
    return {
        "fps": FPS,
        "control_mode": "position",
        "semantics": "so101-joint-degrees-v1",
        "state_names": _LEROBOT_JOINT_NAMES,
        "action_names": _LEROBOT_JOINT_NAMES,
        "robot_type": "so_follower",
        "features": {
            **{image_key(camera): IMAGE_SHAPE for camera in CAMERA_KEYS},
            OBS_STATE_KEY: (STATE_DIM,),
            ACTION_KEY: (ACTION_DIM,),
        },
    }


class PickCubeEnv(gym.Env):
    metadata = {"render_modes": ["rgb_array"], "render_fps": FPS}

    def __init__(
        self,
        robot_config: str | Path | None = None,
        task_config: str | Path | None = None,
    ):
        super().__init__()
        task = load_config(
            Path(task_config) if task_config else default_config_path("task_pickcube")
        )
        self.task = TASK
        self.task_description = task["instruction"]
        self._max_episode_steps = task["max_episode_steps"]
        self._backend = MuJoCoBackend(robot_config)
        self._connected = False

        image = spaces.Box(0, 255, IMAGE_SHAPE, np.uint8)
        self.observation_space = spaces.Dict(
            {
                "agent_pos": spaces.Box(-360.0, 360.0, (STATE_DIM,), np.float32),
                "pixels": spaces.Dict(dict.fromkeys(CAMERA_KEYS, image)),
            }
        )
        self.action_space = spaces.Box(-360.0, 360.0, (ACTION_DIM,), np.float32)

    def reset(
        self, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        super().reset(seed=seed)
        if seed is not None:
            self._backend.seed(seed)
        if self._connected:
            self._backend.reset_to_home()
        else:
            # Deferred from __init__ so each worker process owns its GL context.
            self._backend.connect()
            self._connected = True
        return self._observation(), {"is_success": False}

    def step(self, action: np.ndarray) -> tuple[dict[str, Any], float, bool, bool, dict[str, Any]]:
        target = np.asarray(action, dtype=np.float64).copy()
        target[:-1] = np.deg2rad(target[:-1])
        self._backend.send_action(self._backend.clip_action(target))
        success = self._backend.cube_in_bin()
        return self._observation(), float(success), success, False, {"is_success": success}

    def close(self) -> None:
        if self._connected:
            self._backend.disconnect()
            self._connected = False

    def _observation(self) -> dict[str, Any]:
        obs = self._backend.get_observation()
        state = obs[OBS_STATE_KEY].copy()
        state[:-1] = np.rad2deg(state[:-1])
        return {
            "agent_pos": state,
            "pixels": {camera: obs[image_key(camera)].copy() for camera in CAMERA_KEYS},
        }


def make_env(
    n_envs: int = 1, use_async_envs: bool = False, **kwargs: Any
) -> dict[str, dict[int, gym.vector.VectorEnv]]:
    factory = partial(PickCubeEnv, **kwargs)
    vector_cls = gym.vector.AsyncVectorEnv if use_async_envs else gym.vector.SyncVectorEnv
    return {TASK: {0: vector_cls([factory] * n_envs)}}
