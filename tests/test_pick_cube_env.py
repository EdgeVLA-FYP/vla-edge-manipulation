"""PickCubeEnv is the sim's LeRobot-facing twin of the real follower: its
units, names and episode logic must match what LeRobot's tools expect.
"""

from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("mujoco")
pytest.importorskip("yaml")
pytest.importorskip("gymnasium")

import mujoco  # noqa: E402

from vla_edge_manipulation.envs.pick_cube import TASK, PickCubeEnv, make_env  # noqa: E402
from vla_edge_manipulation.schema import ACTION_DIM, GRIPPER_MAX  # noqa: E402

_ENVHUB_DIR = Path(__file__).resolve().parents[1] / "envhub"


@pytest.fixture
def env():
    e = PickCubeEnv()
    yield e
    e.close()


def _cube_xy(env):
    return env._backend.get_body_pose("cube")[0][:2]


def _move_cube(env, pos):
    backend = env._backend
    backend._data.qpos[backend._cube_qpos_adr : backend._cube_qpos_adr + 3] = pos
    mujoco.mj_forward(backend._model, backend._data)


def test_observations_stay_within_declared_spaces(env):
    obs, _ = env.reset(seed=0)
    assert env.observation_space.contains(obs)
    obs, *_ = env.step(env.action_space.sample())
    assert env.observation_space.contains(obs)


def test_arm_joints_are_commanded_and_reported_in_degrees(env):
    env.reset(seed=0)
    action = np.array([20.0, -10.0, 25.0, 5.0, -30.0, 50.0], dtype=np.float32)
    for _ in range(60):
        obs, *_ = env.step(action)
    np.testing.assert_allclose(obs["agent_pos"], action, atol=1.5)


def test_action_beyond_joint_limits_is_clipped_not_rejected(env):
    env.reset(seed=0)
    beyond = np.array([300.0, 0.0, 0.0, 0.0, 0.0, GRIPPER_MAX + 20.0], dtype=np.float32)
    for _ in range(60):
        obs, *_ = env.step(beyond)
    pan_limit = np.rad2deg(env._backend._joint_range[0, 1])
    assert obs["agent_pos"][0] == pytest.approx(pan_limit, abs=1.5)
    assert obs["agent_pos"][-1] <= GRIPPER_MAX + 1.0


def test_same_seed_reproduces_cube_position(env):
    env.reset(seed=7)
    first = _cube_xy(env).copy()
    env.reset(seed=8)
    assert not np.allclose(_cube_xy(env), first)
    env.reset(seed=7)
    np.testing.assert_allclose(_cube_xy(env), first)


def test_episode_ends_only_once_cube_rests_in_bin(env):
    env.reset(seed=0)
    hold = np.zeros(ACTION_DIM, dtype=np.float32)
    *_, terminated, _, info = env.step(hold)
    assert not terminated and not info["is_success"]

    bin_pos, _ = env._backend.get_body_pose("bin")
    _move_cube(env, [*bin_pos[:2], 0.2])  # carried above the bin, not released
    assert not env._backend.cube_in_bin()

    _move_cube(env, [*bin_pos[:2], 0.011])
    *_, terminated, _, info = env.step(hold)
    assert terminated and info["is_success"]


def test_make_env_returns_one_factory_per_env():
    vec = make_env(n_envs=2)[TASK][0]
    try:
        assert len(vec.env_fns) == 2
    finally:
        vec.close()


def test_lerobot_sim_robot_matches_real_follower_contract():
    pytest.importorskip("lerobot")
    from lerobot.envs.configs import HubEnvConfig
    from lerobot.robots.sim_robot import SimRobot, SimRobotConfig
    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig

    sim = SimRobot(
        SimRobotConfig(env=HubEnvConfig(hub_path=str(_ENVHUB_DIR), trust_remote_code=True))
    )
    real = SO101Follower(SO101FollowerConfig(port="unused"))
    assert sim.robot_type == real.robot_type
    assert sim.action_features == real.action_features
