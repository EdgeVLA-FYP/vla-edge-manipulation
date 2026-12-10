# policies — the precision ladder at run time

**Does:** one interface (observation + instruction → action chunk) with one implementation per level: L1 PyTorch FP32, L2–L4 TensorRT FP32/FP16/INT8.
**Why:** `evaluation/` calls the interface and never knows the level, so only precision changes between runs. This is the policy counterpart of `RobotBackend`.
**In → out:** a checkpoint or engine from `deploy/` → actions.
**Plan:** spec §5.3–5.4, roadmap weeks 3 and 7.
