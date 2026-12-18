# Experiments / checkpoint registry

Append-only. One entry per training run, checkpoint evaluation or measurement, whether it worked or not.

## Format

```
## {run_name}@{step} — YYYY-MM-DD
dataset: {repo_id}
lerobot version/commit: ...
result: one-line summary (offline error, eval success rate, or "failed: why")
```

## so101_tabletop_smolvla@18000 — 2026-12-18
checkpoint: `BabaOriley/so101_tabletop_smolvla@0244988` (third-party; training stopped at 18k of 20k steps)
dataset: `BabaOriley/so101_tabletop_sim`
lerobot version/commit: saved by a newer lerobot; run on 0.6.1 (config patched to load)
result: 0/12 in `lerobot/so101-tabletop-mujoco@4684f50` (3 seeds × 4 colours, 300 steps; success = instructed cube in the box for 30 steps). The arm reaches the cubes but never grasps. Not the simulator: replaying a recorded episode with its cube placed at the grasp pose puts the cube in the box.

## so101_sim_blue_cube_act@30000 — 2026-12-18
checkpoint: `lerobot/so101_sim_blue_cube_act@70994b0` (third-party)
dataset: `nikodembartnik/so101_sim_blue_cube_v2_plus_rollouts`
lerobot version/commit: saved by 0.7.1; run on 0.6.1 (config patched) and 0.7.1 (unmodified)
result: 0/10 on both versions (10 seeds, 450 steps, same success rule); the blue cube is never lifted, 1–2 of 10 episodes put another cube in the box.

## Jetson latency pilot — 2026-12-18
setup: Orin Nano 8 GB in MAXN_SUPER, JetPack 6.2 (L4T 36.5), CUDA 12.6, Python 3.10, torch 2.8.0, lerobot 0.4.4
checkpoints: `lerobot/smolvla_base@5e8d12a` (450M), `lerobot/so101_sim_blue_cube_act@70994b0` (52M; timing only, see above)
method: random observations; 3 warm-up then 20 timed chunks (ACT: 200); end-to-end including pre/post-processing; board power from `tegrastats`
reproduce: `python scripts/bench_policy_latency.py <checkpoint> --amp {fp32,fp16,bf16} --runs 20 --power --out <file>`
raw results: `docs/results/jetson_pilot_20261218/`

| policy | precision | ms per chunk, median (p95) | chunk of motion at 30 Hz | compute ÷ motion | GPU MB | board W (GPU busy) |
|---|---|---|---|---|---|---|
| SmolVLA | fp32 | 1486 (1498) | 50 steps = 1.67 s | 89% | 1276 | 12.8 (58%) |
| SmolVLA | fp16 | 1161 (1170) | 50 steps = 1.67 s | 70% | 1263 | 9.9 (53%) |
| SmolVLA | bf16 | 1080 (1110) | 50 steps = 1.67 s | 65% | 1263 | 9.0 (46%) |
| ACT | fp32 | 66 (67) | 100 steps = 3.33 s | 2% | 284 | 18.2 (92%) |
| ACT | fp16 | 49 (56) | 100 steps = 3.33 s | 1.5% | 298 | 16.5 (86%) |

Idle board power is 4.5 W. SmolVLA peaks at ~3.8 GB process memory and loads in ~30 s.
limits: latency only, fp16/bf16 accuracy not checked; fp16/bf16 are autocast, so weights stay fp32; one power mode; run-to-run spread ~1%.
