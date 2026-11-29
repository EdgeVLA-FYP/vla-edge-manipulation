#!/usr/bin/env bash
# Records leader-arm teleoperated demonstrations in the sim through
# lerobot-record — the same command as for the real follower, with only
# --robot.* swapped. Each episode resets the scene and ends on success.
#
# Usage: bash scripts/record_teleop_sim.sh --teleop.port=PORT --teleop.id=ID \
#          --dataset.repo_id=ORG/NAME --dataset.num_episodes=N [lerobot-record options]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

FPS=$(python -c "from vla_edge_manipulation.schema import FPS; print(FPS)")
TASK=$(python -c "
from vla_edge_manipulation.config import default_config_path, load_config
print(load_config(default_config_path('task_pickcube'))['instruction'])")

lerobot-record \
  --robot.type=sim --robot.env.type=envhub --robot.env.hub_path=envhub \
  --robot.env.trust_remote_code=true \
  --teleop.type=so101_leader \
  --dataset.fps="$FPS" --dataset.reset_time_s=0 \
  --dataset.single_task="$TASK" \
  "$@"
