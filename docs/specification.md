# Project Specification — VLA-Bench-Edge

**Characterizing edge-deployment efficiency and performance trade-offs for VLA-based physical robot manipulation.**

Closest prior work: [1] characterized FP32/FP16/INT8 TensorRT on the same Jetson and arm, but for ACT [8] only, on the real robot only, and with no FP32-TensorRT level. [2], [6] and [7] profile VLA efficiency without closing the loop on a physical arm. [3]–[5] study sim–real correlation at full precision on workstation compute. This project measures a VLA with a language input across the full precision ladder on edge hardware, in sim and on the real arm.

What the project builds and measures. `ARCHITECTURE.md` covers how the code is structured; `decisions.md` records why things changed. Source documents: the project proposal (2026-09-12) and the group submission (FYP Project Group 1). Where they disagree, this file is the one that applies.

## 1. Aim

Measure the trade-off between computational efficiency and manipulation performance when a single frozen SmolVLA [9] policy is deployed on an 8 GB Jetson Orin Nano at reduced numerical precision.

## 2. Objectives

1. **Dataset:** collect a real-arm demonstration dataset on the SO-101 in LeRobotDataset format, ready for public release.
2. **Policy:** fine-tune SmolVLA on that dataset and freeze a single checkpoint.
3. **Deployment:** build an optimized deployment pipeline for the Jetson that produces the four-level precision ladder (§5.3).
4. **Evaluation:** measure how Jetson resource use relates to manipulation performance at every precision level, in simulation and on the physical arm.

## 3. Scope

**In scope:** SmolVLA only, the SO-101 arm, the Jetson Orin Nano 8 GB, and commodity TensorRT post-training quantization.

**Non-goals:**
- New quantization algorithms or policy architectures.
- Improving state-of-the-art task success.
- Testing whether simulation pre-training helps real-world performance.
- ACT, Diffusion Policy, or any other baseline policy.
- RL or reward design (imitation learning only).

## 4. Platform

| Component | Specification |
|---|---|
| Arm | SO-101 (Seeed SO-ARM101) leader-follower pair |
| Edge device | NVIDIA Jetson Orin Nano 8 GB unified memory; `nvpmodel` power mode fixed and stated with every result |
| Training compute | Workstation GPU / RunPod GPU instances |
| Simulator | MuJoCo, vendored SO-101 model (`assets/robotstudio_so101/`, from TheRobotStudio SO-ARM100 [18]) |
| Frameworks | LeRobot [10] (data and training); ONNX → TensorRT (deployment) |
| Cameras | **Open** (§9). `schema.py`'s front + wrist RGB at 640×480 is the current baseline |
| Control/recording rate | 30 Hz (`schema.FPS`) |

## 5. Pipeline

```
 Real data collection ──▶ Training ──▶ Export & precision ladder ──▶ Deployment ──▶ Inference ──▶ Evaluation ──▶ Analysis
 (SO-101 teleop,          (SmolVLA      (ONNX: workstation,            (engines to    (policy on    (sim + real    (§7)
  LeRobot)                 fine-tune,    TensorRT: Jetson)              Jetson)        Jetson)       arm, §6)
                           GPU)
                              │
                              └──▶ optional sanity check: workstation MuJoCo, FP32 (no metrics recorded)
```

### 5.1 Data collection
- Main data source: leader-follower teleoperation on the real SO-101, recorded as a LeRobotDataset. Target ≈50 episodes per task, the usual SO-101 count [11], [12]; leader-follower collection follows [1].
- Recorded data stays in LeRobot's units as `lerobot-record` writes them: `robot_type: so_follower`, `<joint>.pos` names, arm joints in degrees (`use_degrees=True`, the default), gripper 0 = closed / 100 = open. `schema.py` keeps radians internally; the recorder converts at the dataset boundary. Datasets on a different scale (e.g. `lerobot/svla_so101_pickplace`, −100…100) are never mixed with ours.
- **Simulation data collection is frozen.** No sim dataset is used for training.
- Names follow `CLAUDE.md`'s naming conventions; each recording session is logged in `sessions.md`.

### 5.2 Training
- Fine-tune the released SmolVLA checkpoint on real data only, using `lerobot-train`.
- Freeze a single checkpoint. Every evaluation context uses those same weights. Each run is logged in `experiments.md`.

### 5.3 Precision ladder
All levels are built from the frozen checkpoint.

| Level | Configuration | Purpose |
|---|---|---|
| L1 | FP32, PyTorch eager | Reference implementation |
| L2 | FP32, TensorRT | Separates TensorRT graph-compilation gains from precision gains (the level [1] lacked) |
| L3 | FP16, TensorRT | Standard deployment precision |
| L4 | INT8, TensorRT, entropy-calibrated [17] | Aggressive precision. Calibrated on ≈100 preprocessed real observations drawn from varied episodes [1] |

ONNX export is traced on CPU, the workaround [1] used for a constant-folding defect. TensorRT engines are built on the Jetson itself, since an engine is tied to the GPU and TensorRT version that built it. Each engine's layer-level precision acceptance is logged, and its numerical fidelity is checked against L1 before it is evaluated.

### 5.4 Deployment and inference
- The policy always runs on the Jetson, at every ladder level. If inference latency exceeds the action-chunk period, asynchronous chunk execution [16] is the reference approach.
- **Simulation evaluation:** MuJoCo runs on the Jetson alongside the policy if both fit in 8 GB. Otherwise MuJoCo runs on the workstation and talks to the Jetson policy over a network bridge.
- **Real evaluation:** the physical SO-101 is driven by the Jetson.
- The policy reaches every robot through the `RobotBackend` interface. Nothing above the backend layer knows whether it is talking to sim or the real arm (`ARCHITECTURE.md`).

## 6. Evaluation design

One frozen checkpoint is evaluated at all four ladder levels in two contexts:

| Context | World | Policy compute | Metrics |
|---|---|---|---|
| Sanity check (optional) | MuJoCo on workstation | Workstation, L1 | None. Confirms the trained policy behaves before deployment |
| Sim | MuJoCo (Jetson or workstation, §5.4) | Jetson, L1–L4 | Full (§7). Real-trained policy evaluated in sim, as in [4] |
| Real | Physical SO-101 | Jetson, L1–L4 | Full (§7) |

**Invariance check:** latency, memory, and power belong to the compute platform, so they should be the same in the sim and real contexts. Task metrics are free to change. A resource metric that shifts between the two contexts points to a measurement confound. To keep the check valid:
- Measure model inference latency separately from end-to-end control-loop latency. When the network bridge is in use, the loop latency includes transport time.
- When MuJoCo runs on the Jetson, report the policy process's memory and power separately from whole-device totals.

## 7. Metrics (analysis)

**System metrics** (measurement conventions from [1], [7]):
- Inference latency: mean, p95, and max, plus the achieved control frequency. Warmup iterations are discarded, an explicit CUDA stream is used, and inputs are byte-identical across ladder levels [1].
- Memory: peak and average unified memory (`tegrastats`), engine size on disk, and peak runtime memory per engine.
- Power: average power at the stated `nvpmodel` mode, plus energy per successful task [6].

**Robot metrics:**
- Success rate, reported with Wilson confidence intervals.
- Task completion time.
- Failure mode, labelled on every failed trial. The taxonomy's structure follows [13] and will be defined together with the task (§9). Graded outcome metrics [11], [14] are an option once the task is fixed.

**Trade-off analysis:** robot metrics plotted against system metrics across L1–L4, for each context.

**Protocol:**
- At least 30 trials per real-arm condition, and substantially more in sim.
- Conditions are interleaved within each session so environmental and servo-thermal drift can't favour one level.
- All reported differences use bootstrapped confidence intervals. The analysis plan is written before the trials start [15].

## 8. Risks

| Risk | Mitigation |
|---|---|
| SmolVLA's flow-matching action expert resists ONNX export | Attempt the export early. If it fails, the failure is itself a reportable finding |
| INT8 calibration accepts few SmolVLA layers, collapsing the ladder | Inspect the layer-acceptance log before running evaluation. If it happens, report it as a finding |
| MuJoCo + policy don't fit in 8 GB | Run MuJoCo on the workstation (§5.4) and measure transport latency separately |
| A policy fine-tuned on real data performs poorly in MuJoCo | Expected, given the visual gap between sim and real. The sim context still yields valid resource metrics, and its task metrics are reported as-is |
| Real-robot trial burden exceeds available time | Run the full grid in sim first, then restrict real trials to the most informative conditions |
| Servo thermal drift biases late trials | Interleave conditions and log temperature with each trial |
| JetPack 6.2.2 ships Python 3.10, while this repo and LeRobot require Python 3.12 | Resolve in week 1 before flashing: a working CUDA PyTorch on 3.12, or a JetPack with 3.12; record any deviation from [1] |
| `IInt8EntropyCalibrator2` is deprecated since TensorRT 10.1 (still works on 10.3) | Keep it to match [1]; fall back to explicit Q/DQ quantization (ModelOpt) if it fails |

## 9. Open decisions

- **Task(s) and environment:** not yet decided; candidates with published SmolVLA baselines are in §10.1. The current pick-cube→bin scene is an experimental placeholder. The failure taxonomy, and whether distractors or instruction variation are used, depend on this decision.
- **Camera setup:** the number, type, and placement of cameras are not decided. Any change to `schema.py` must be logged in `decisions.md` before recording begins.

## 10. What we adapt from existing work

Everything here is reused, not re-derived: a quantity measured the way published work measured it can be compared directly with that work, and an FP32 result that roughly reproduces a published number shows the setup is sound before any new claim relies on it.

### 10.1 Baselines: tasks with published SmolVLA results on SO-101

Choosing the task from this list (§9) gives L1 a published number to check against. Those numbers come from other cells, cameras and lighting, so they are a check that our setup is roughly right, not a target to match.

| Task | Source | SmolVLA success | Also reusable |
|---|---|---|---|
| Pink lego brick into transparent box | [9] | in [9]'s Table 4 | Public dataset `lerobot/svla_so101_pickplace` |
| Pen Transfer | [13] | 70% (n=20) | Success/failure criteria; public datasets |
| Precision Pen Placement | [13] | 45% (n=20) | Tight-tolerance variant of Pen Transfer |
| Selective Color Sorting (with distractors) | [13] | 5% (n=20) | Exercises language grounding |
| `ring_insert` | [11] | 33% (n=30) | Released per-task checkpoints |
| `eye_drops_to_basket` | [11] | 23% (n=30) | |
| `block_stack` | [11] | 7% (n=30) | |
| 10-task suite (pick-place, stacking, object interaction) | [12] | in [12]'s Table 4 (n=5 per task) | Object set as a purchasable parts list; reference scene images |

Tasks where SmolVLA succeeds well below or well above the middle (e.g. 5% or near 100%) leave no room to see a drop or a difference between precision levels. Prefer tasks where it succeeds about 30–70% of the time.

### 10.2 Environment and setup

| Element | Source | What is taken |
|---|---|---|
| Workspace enclosure | [11] | A3 cardboard backdrop (3 sheets), table-clamped arm, per-cell parts list |
| Lighting | [12] | Light box at ~5600K, if room lighting is not controllable |
| Camera layout and mounts | [11], [12] | Top + front + wrist [11], or top RGB-D + wrist [12]; 3D-printed mount designs |
| Repeatable resets | [12] | Live camera overlay of a reference image to place objects; AprilTag camera alignment |
| Fixed test scenes | [12] | Predefined starting layouts per task, chosen from where objects sat in the training data, so every ladder level starts from the same scenes |
| Jetson configuration | [1] | JetPack 6.2.2, TensorRT 10.3, `MAXN_SUPER` (`nvpmodel` mode 2) on the same Orin Nano |

### 10.3 Data and training

| Element | Source | What is taken |
|---|---|---|
| Demonstration count | [11], [12] | 50 per task |
| Collection method | [1], [12] | Leader-follower teleoperation, object placement varied across episodes |
| Fine-tuning budget | [9], [12] | Start from [12]'s 40k steps; [9] used up to 200k for real tasks |
| Joint-unit normalization | [12] | Calibration-normalized "universal action"; reference for `real.py`'s unit conversion |
| Pipeline pilot data | [9] | `lerobot/svla_so101_pickplace`, so the pipeline can be tested before our own recording. Pilot only, never final training (different cell). Recorded on the −100…100 scale: run its checkpoints with `--robot.use_degrees=false` |

### 10.4 Export and deployment

| Element | Source | What is taken |
|---|---|---|
| ONNX export | [1] | CPU-traced export to avoid a constant-folding defect |
| Engine I/O | [1] | FP32 input/output boundaries; reduced precision for internal compute only |
| INT8 calibration | [1], [17] | `IInt8EntropyCalibrator2`, ~100 real preprocessed observations from varied episodes |
| Flow-matching export | [9] | Fixed 10 denoising steps at inference, so the loop can be unrolled |
| Remote inference | [9] | SmolVLA's async inference (robot client talks to a policy server) as the network bridge if MuJoCo runs off-device (§5.4) |
| Expected INT8 outcome | [1] | INT8 kept none of ACT's transformer layers in INT8; check the layer-acceptance log early |

### 10.5 Measurement and analysis

| Element | Source | What is taken |
|---|---|---|
| Latency protocol | [1] | 20 warmup iterations, non-default CUDA stream, byte-identical inputs, ≥15 s runs, cross-check against `trtexec` |
| Numerical fidelity | [1] | Action deviation from L1 on real observations, normalized per action dimension |
| Memory and power | [1], [7] | `tegrastats` with the power mode stated |
| Energy per successful task | [6] | Penalizes fast but unreliable configurations |
| Failure taxonomy | [13] | Grasp instability, repetition loop, state mismatch, precision misalignment; one primary label per failed trial |
| Recovery rate | [13] | Failure events the policy recovered from ÷ all failure events |
| Graded outcome labels | [11] | Successful / suboptimal / failure |
| Partial-credit score | [9] | E.g. 0.5 for a successful grasp + 0.5 for a successful place: more sensitive than binary success at 20–30 trials |
| Trial protocol | [1], [11] | 30 trials per condition [11], conditions interleaved within each session [1] |

## 11. References

| # | Paper | Used for |
|---|---|---|
| 1 | E. Singh, E. Samuel, A. Reneau, R. Schmeelk, Y. Gandhi, "Bimanual Manipulation Within an 8 GB Budget: Zero-Copy Sensing and Quantized ACT on an Entry-Level Jetson," arXiv:2608.03938, 2026 | Closest prior work; teleop, export, INT8 calibration, latency and power protocol |
| 2 | A. Taherin et al., "Cross-Platform Scaling of Vision-Language-Action Models from Edge to Cloud GPUs," GLSVLSI 2026, arXiv:2509.11480 | Edge-to-cloud VLA efficiency (sim only) |
| 3 | S. Wang, H. Xu et al., "A Practical Recipe Towards Improving Sim-and-Real Correlation for VLA Evaluation," arXiv:2606.10366, 2026 | Sim–real correlation |
| 4 | X. Li, K. Hsu, J. Gu et al., "Evaluating Real-World Robot Manipulation Policies in Simulation" (SimplerEnv), arXiv:2405.05941, 2024 | Evaluating real-trained policies in sim |
| 5 | J. Lu, Z. Shen, Y. Wang et al., "From Seeing to Simulating: Generative High-Fidelity Simulation with Digital Cousins for Generalizable Robot Learning and Evaluation," arXiv:2604.15805, 2026 | Sim–real ranking preservation |
| 6 | K. Zhou, Q. Chen, D. Peng et al., "Characterizing Vision-Language-Action Models across XPUs: Constraints and Acceleration for On-Robot Deployment," arXiv:2604.24447, 2026 | Energy per successful task |
| 7 | W. Jiang, J. Clemons, K. Sankaralingam, C. Kozyrakis, "How Fast Can I Run My VLA? Demystifying VLA Inference Performance with VLA-Perf," NVIDIA, arXiv:2602.18397, 2026 | VLA inference measurement conventions |
| 8 | T. Z. Zhao, V. Kumar, S. Levine, C. Finn, "Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware" (ACT), RSS 2023, arXiv:2304.13705 | ACT (the policy [1] studied) |
| 9 | M. Shukor, D. Aubakirova, F. Capuano et al., "SmolVLA: A Vision-Language-Action Model for Affordable and Efficient Robotics," arXiv:2506.01844, 2025 | The policy under study |
| 10 | R. Cadene et al., "LeRobot: An Open-Source Library for End-to-End Robot Learning," ICLR 2026, arXiv:2602.22818 | Data, training framework |
| 11 | P. Selvaraj, L. Uttini, V. Kuosmanen, "ArmnetBench v0.1: Parallel Real-World Evaluation of Manipulation Policies on a Low-Cost Arm Farm," arXiv:2607.24481, 2026 | SO-101 task candidates; 50-demo convention |
| 12 | A. S. Huang, J. Zhang, S. Tang, Y. Xiang, "VLA-REPLICA: A Low-Cost, Reproducible Benchmark for Real-World Evaluation of Vision-Language-Action Models," arXiv:2605.20774, 2026 | 50-demo convention; real-world evaluation |
| 13 | Y. Yu, X. Qiu, "Benchmarking Vision-Language-Action Models on SO-101: Failure and Recovery Analysis," arXiv:2606.08881, 2026 | Failure taxonomy structure |
| 14 | Y. R. Wang et al., "RoboEval: Where Robotic Manipulation Meets Structured and Scalable Evaluation," arXiv:2507.00435, 2025 | Graded outcome metrics |
| 15 | T. Jiang, X. Tan, S. Wheeler, L. Sun, T. W. Ayalew, M. Walter, "What Are We Actually Benchmarking in Robot Manipulation?," arXiv:2606.04233, 2026 | Statistical protocol |
| 16 | K. Black, M. Y. Galliker, S. Levine, "Real-Time Execution of Action Chunking Flow Policies," arXiv:2506.07339, 2025 | Action-chunk latency handling |
| 17 | H. Wu, P. Judd, X. Zhang, M. Isaev, P. Micikevicius, "Integer Quantization for Deep Learning Inference: Principles and Empirical Evaluation," NVIDIA, arXiv:2004.09602, 2020 | INT8 calibration |
| 18 | TheRobotStudio, "SO-ARM100 / SO-101 Open-Source Robot Arm," simulation models and hardware documentation (Apache-2.0) | Source of the vendored MuJoCo SO-101 model |
