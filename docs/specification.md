# Project Specification — VLA-Bench-Edge

**Characterizing edge-deployment efficiency and performance trade-offs for VLA-based physical robot manipulation.**

Closest prior work: [1] characterized FP32/FP16/INT8 TensorRT on the same Jetson and arm, but for ACT [8] only, on the real robot only, and with no FP32-TensorRT level. [2], [6] and [7] profile VLA efficiency without closing the loop on a physical arm. [3]–[5] study sim–real correlation at full precision on workstation compute. [19] runs SmolVLA on the same Jetson in Jetson-hosted simulation with weight-only quantization, but with no TensorRT ladder, no power measurement and no physical arm; [20] has a language VLA, TensorRT and a physical SO-101, but custom W4A4 plugins on an AGX Orin. [37] puts an Orin NX in the loop with a simulator to measure SmolVLA latency and energy, but varies only clock frequency and never checks the numbers against a physical arm. This project measures a VLA with a language input across the full precision ladder on edge hardware, in sim and on the real arm, and tests whether the sim context reproduces the on-robot compute costs.

What the project builds and measures. `ARCHITECTURE.md` covers how the code is structured; `decisions.md` records why things changed. Source documents: the project proposal (2026-09-12) and the group submission (FYP Project Group 1). Where they disagree, this file is the one that applies.

## 1. Aim

Measure the trade-off between computational efficiency and manipulation performance when a single frozen SmolVLA [9] policy is deployed on an 8 GB Jetson Orin Nano at reduced numerical precision.

## 2. Objectives

1. **Dataset:** collect a real-arm demonstration dataset on the SO-101 in LeRobotDataset format, ready for public release.
2. **Policy:** fine-tune SmolVLA on that dataset and freeze a single checkpoint, chosen by a rule stated before training results are seen.
3. **Deployment:** build an optimized deployment pipeline for the Jetson that produces the four-level precision ladder (§5.3), and report each engine's precision acceptance (share of layers and of execution time per precision) and latency per phase (vision, prefix, action-expert step).
4. **Evaluation:** measure how Jetson resource use relates to manipulation performance at every precision level, in simulation and on the physical arm.
5. **Transfer:** test whether the sim context reproduces the on-robot compute costs (latency, memory, power) at every precision level, against predictions stated before the trials. MuJoCo on the Jetson is the primary configuration if it fits (G4); MuJoCo on a workstation over a bridge is the setup [19] and [37] use.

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

**Transfer test (objective 5):** latency, memory, and power belong to the compute platform, so the baseline prediction is that they match between the sim and real contexts; each metric is tested against its stated prediction (F4). Task metrics are free to change. To keep the comparison valid:
- Measure model inference latency separately from end-to-end control-loop latency. When the network bridge is in use, the loop latency includes transport time.
- When MuJoCo runs on the Jetson, report the policy process's memory and power separately from whole-device totals.

## 7. Metrics (analysis)

**System metrics** (latency and memory conventions from [1]; power and energy methods in §10.5):
- Inference latency: mean, p95, and max, plus the achieved control frequency. Warmup iterations are discarded, an explicit CUDA stream is used, and inputs are byte-identical across ladder levels [1].
- Memory: peak and average unified memory (`tegrastats`), engine size on disk, and peak runtime memory per engine.
- Power: average power at the stated `nvpmodel` mode, plus energy per successful task (our own metric: energy divided by successful trials, as [35] reports per successful episode; [6] reports energy and success side by side). [1] measured no power, so the method follows the sources in §10.5.

**Robot metrics:**
- Success rate, reported with Wilson confidence intervals.
- Task completion time.
- Failure mode, labelled on every failed trial. The taxonomy's structure follows [13] and will be defined together with the task (§9). Graded outcome metrics [11], [14] are an option once the task is fixed.

**Trade-off analysis:** robot metrics plotted against system metrics across L1–L4, for each context.

**Protocol:**
- At least 30 trials per real-arm condition, and substantially more in sim.
- Conditions are interleaved within each session so environmental and servo-thermal drift can't favour one level.
- All reported differences use bootstrapped confidence intervals. The analysis plan is written before the trials start. This is our own rule; [15] motivates it by showing that most reported benchmark gains are not provably statistically significant.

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
| `IInt8EntropyCalibrator2` is deprecated since TensorRT 10.1 (still works on 10.3) and is removed in TensorRT 11 | Keep it to match [1] on JetPack 6.2.2; fall back to explicit Q/DQ quantization (ModelOpt) if it fails, and consider it as an additional INT8 level |
| A monolithic FP32 SmolVLA engine build runs out of memory on the 8 GB Jetson (reported in public repositories, not peer-reviewed) | Build per-component engines (vision, prefix, expert step) with swap enabled and log peak build memory (G2 fallback) |
| SmolVLA export or inference silently changes behavior (e.g. truncated instruction tokens, FP16 drift) [24] | Fix the instruction token width to cover our instruction; check action parity against L1 on fixed observations at every level before any rollout |
| Concurrent work overlaps the project ([19] on SmolVLA + Orin Nano; public repositories planning the same ladder) | Cite and position against it; re-search arXiv cs.RO for "SmolVLA", "Orin Nano", "SO-101" weekly until submission |

## 9. Open decisions

- **Task(s) and environment:** not yet decided; candidates with published SmolVLA baselines are in §10.1. The current pick-cube→bin scene is an experimental placeholder. The failure taxonomy, and whether distractors or instruction variation are used, depend on this decision.
- **Camera setup:** the number, type, and placement of cameras are not decided. Any change to `schema.py` must be logged in `decisions.md` before recording begins.

## 10. What we adapt from existing work

Everything here is reused, not re-derived: a quantity measured the way published work measured it can be compared directly with that work, and an FP32 result that roughly reproduces a published number shows the setup is sound before any new claim relies on it.

Each row lists the options the sources use. **No value is decided yet**; each is chosen and logged in `decisions.md` before use. *Check* marks a paper that probably reports the attribute but where the value was not found in its text.

### 10.1 Baselines: tasks with published SmolVLA results on SO-101

Choosing the task from this list (§9) gives L1 a published number to check against. Those numbers come from other cells, cameras and lighting, so they are a check that our setup is roughly right, not a target to match.

| Task | Source | SmolVLA success | Also reusable |
|---|---|---|---|
| Pink lego brick into transparent box | [9] | 90% in distribution, 50% out of distribution (single-task; ACT 70% / 40%); trial count not found, *check* [9] | Public dataset `lerobot/svla_so101_pickplace` |
| Green ball into basket, two distractor objects | [34] | 4/40 at 25 demos, 21/40 at 50, 14/40 at 100, 15/40 at 200 | 225 demonstrations at 30 fps, nested subsets, 10 fixed placements |
| Pen Transfer | [13] | 70% (n=20; 100 demos) | Success/failure criteria; public datasets |
| Precision Pen Placement | [13] | 45% (n=20; 100 demos) | Tight-tolerance variant of Pen Transfer |
| Selective Color Sorting (with distractors) | [13] | 5% (n=20; 100 demos) | Exercises language grounding |
| `ring_insert` | [11] | 33% (n=30; 50 demos) | Released per-task checkpoints |
| `eye_drops_to_basket` | [11] | 23% (n=30; 50 demos) | |
| `block_stack` | [11] | 7% (n=30; 50 demos) | |
| 10-task suite (pick-place, stacking, object interaction) | [12] | in [12]'s Table 4 (5 in-distribution test scenes per task) | Object set as a purchasable parts list; reference scene images |

Tasks where SmolVLA succeeds well below or well above the middle (e.g. 5% or near 100%) leave no room to see a drop or a difference between precision levels. Prefer tasks where it succeeds about 30–70% of the time.

Task attributes to fix once the task is chosen:

| Attribute | Source | Options in the sources |
|---|---|---|
| Success criterion and scoring | [1], [9], [11], [12], [13], [33], [34] | [1] beanbag lifted and placed fully inside a marked zone, both grippers released, before the time limit. [9] binary in sim; real tasks scored 0.5 grasp + 0.5 place. [11] three-way human label (successful, suboptimal, failure). [12] one pass/fail rule per task (its Appendix C), each rollout scored 1/0. [13] final object state meets predefined criteria with no human intervention. [33] scored automatically from simulator state in sim, by an operator on the real arm. [34] ball in basket within 30 s, a ball still held at timeout is a failure; operator scoring audited against recordings; stage ladder (started, reached, carried, delivered). *Check* [14] for its scoring classes |
| Instruction wording | [9], [12], [13], [33], [34] | [12] instruction varies in object colour or count between in-distribution and out-of-distribution scenes (e.g. pour pepper 1–3 vs 4–5 times). [13] distractor objects (Selective Color Sorting). [33] instance- and class-level object splits. [34] two distractor objects; ACT and Diffusion Policy take no language. Exact prompt strings not found, *check* [9], [11], [34] |
| Per-trial time limit and reset rule | [1], [9], [11], [12], [19], [33], [34] | [1] an episode time limit (value not found, *check* [1]); reset to the initial region between trials. [9] a fixed limit (e.g. 60 s) in one evaluation. [11] no standardised per-task limit; the operator ends the rollout. [12] 90 s; arm returns to start; objects placed by matching a reference-image overlay. [19] 280 environment steps. [33] limit counts control steps only. [34] 30 s. *Check* [13] |

### 10.2 Environment and setup

| Element | Source | Options in the sources |
|---|---|---|
| Workspace enclosure | [11], [12] | [11] bounded cardboard workspace per cell, three cameras; [12] 32×32×32 in photography light box with LED panels, white background sheet and diffuser. *Check* [1], [13], [34] |
| Lighting | [11], [12], [34] | [12] light box at ~5600 K. [11] ambient office light, cells away from windows, not calibrated or matched across cells. [34] lighting varied between demonstration batches; test blocks dimmer than training. *Check* [1], [13] |
| Camera layout and mounts | [1], [9], [11], [12], [19], [33], [34] | [11] top (≈46.9 cm) + front (≈6.3 cm) + wrist. [12] top RGB-D (RealSense D455) + wrist webcam, 3D-printed mount. [1] one head-mounted + two wrist. [34] front (fixed) + wrist, no overhead camera by design. [33] overhead + wrist. [9] views mapped to a standard order (top, wrist, side). [19] agent-view + wrist-view. *Check* [13] |
| Camera specification | [1], [9], [11], [33], [34] | [1] 3 USB cameras 640×480, 10 fps capture. [34] 2 USB cameras 640×480 at 30 fps (OpenCV). [11] 16:9; context 1024×576, wrist 1280×720; 20 fps. [33] 640×480 both. [9] images resized to 512×512 for training. *Check* [12], [13] |
| Repeatable resets | [1], [11], [12], [34] | [12] live camera overlay of a reference image, AprilTag camera alignment, arm returns to start. [34] fixed object placements per block. [1] reset to an initial region. [11] manual resets; two rollouts excluded after wrong resets |
| Fixed test scenes | [12], [34] | [12] five in-distribution test scenes per task chosen from the training distribution, plus out-of-distribution scenes. [34] 10 fixed placements per block. *Check* [11] (object initialisation) |
| Jetson configuration | [1], [19], [22], [35] | [1] Orin Nano Super 8 GB, JetPack 6.2.2, TensorRT 10.3.0.30, `MAXN_SUPER` (`nvpmodel` mode 2). [19] Orin Nano, L4T R36.4.4, TensorRT 10.11.0, ONNX 1.17.0, PyTorch 2.8.0a0. [22] Orin Nano Super, `MAXN_SUPER`, FP16 with fused SDPA. [35] Orin Nano at 15 W (DVFS). Other tiers: AGX Orin ([2], [23]), Thor ([25], [26]), Orin NX 16 GB ([36]). *Check* [21] |
| Jetson state archived per session | [1], [19], [35] | [1] memory, swap, process RSS and CPU via `tegrastats`; no power, energy or temperature. [19] did not archive memory SKU, power mode, clock state, link rate or action rate. [35] power from VDD_IN (CPU, GPU, DRAM), 30 warm-up calls and thermal stabilization before timing. [22] reports voltage transients that can reset the Jetson unless isolated from actuator power rails |
| Simulator attributes | [3], [4], [5], [19], [24], [33] | [33] Isaac Lab twin, physics 240 Hz, policy 30 Hz, 22 backgrounds, real-arm calibration aligned to sim kinematics. [4] controller system identification, green-screening with real backgrounds, texture baking. [5] 3D Gaussian splatting digital cousins. [19], [24] MuJoCo 3.3.2 with EGL rendering. *Check* [3] for its three simulators |

### 10.3 Data and training

| Element | Source | Options in the sources |
|---|---|---|
| Demonstration count | [9], [11], [12], [13], [34] | [9] 50 per dataset (10 trajectories × 5 start positions). [11] 50 per task. [12] 500 in total across 10 tasks, one model fine-tuned on all. [13] 100 per task. [34] 12, 25, 50, 100, 200 (225 recorded): SmolVLA 4/40 at 25, 21/40 at 50, 14–15/40 at 100–200, with training length fixed. *Check* [1] |
| Collection method | [1], [11], [12], [13], [34] | [1], [34] leader-follower teleoperation ([34]: one operator, 30 fps, nine batches of 25, average 17 s). [13] teleoperation with end-effector control. [12] expert teleoperator with a fixed home position, object placements randomized. [11] human-teleoperated reference demonstrations. *Check* [9] |
| Fine-tuning budget | [1], [9], [12], [34] | [12] 40K steps. [9] 100k steps (sim) and 200k (real tasks), "much fewer" possible. [1] ACT 100k, Diffusion Policy 200k steps. [34] a fixed length per recipe near LeRobot's defaults; the step count was not captured, *check* [34]. [11], [13] not stated in the paper text, *check* their released checkpoints or code |
| Training hyperparameters | [1], [9], [12], [34] | [9] pre-training: batch 256, AdamW (β 0.9, 0.95), cosine 1e-4→2.5e-6, 100 warm-up steps; sim fine-tune batch 64; only the action expert trained, VLM frozen. [12] SmolVLA batch 128, chunk 32, 32 action steps, default optimizer/LR. [1] batch 8 (ACT, DP). [34] π0.5 action-expert fine-tune 130/200 vs LoRA 4/110. *Check* [11], [13] |
| Training compute and time | [1], [12], [34] | [12] SmolVLA on 4× A6000 Ada, 40K steps. [1] RTX 3070. *Check* [9] (single-GPU claim, hours), [34], [13] |
| Recording and control rate | [1], [11], [33], [34] | [1] 10 Hz. [11] 20 fps. [33], [34] 30 Hz. *Check* [9], [12], [13] |
| Joint-unit normalization | [12] | Calibration-normalized "universal action": per-joint degrees in [−180, 180] via a calibration matrix; reference for `real.py`'s unit conversion |
| Pipeline pilot data | [9] | `lerobot/svla_so101_pickplace`, so the pipeline can be tested before our own recording. Pilot only, never final training (different cell). Recorded on the −100…100 scale: run its checkpoints with `--robot.use_degrees=false` |

### 10.4 Export and deployment

| Element | Source | Options in the sources |
|---|---|---|
| ONNX export | [1], [19], [24] | [1] CPU-traced export (legacy TorchScript exporter constant-folding bug); 132 MB graph from a 206 MB checkpoint. [24] SmolVLA exported with `tether`, run on ONNX Runtime CUDA EP; requested FP16/INT8 files were byte-identical FP32 graphs (checked by graph audit). [19] component engines (vision encoder, connector) rather than the whole policy |
| Engine I/O | [1] | FP32 input/output boundaries (TensorRT default); reduced precision for internal compute only |
| INT8 calibration | [1], [17], [19], [20], [23], [28], [29], [30], [31] | [1] `IInt8EntropyCalibrator2`, ~100 real observations from diverse episodes. [17] max, entropy and percentile calibration compared. [20] ten calibration trajectories (quoted from HoloQ-VLA). [29] 512 text samples (SmoothQuant). [31] calibrated on the policy's own closed-loop rollouts. [19], [23], [28], [30] no calibration data (weight-only or round-to-nearest) |
| Quantization settings | [17], [19], [20], [28], [29], [30], [31] | [17] per-channel weights with max calibration, per-tensor activations. [30] 4-bit weights per-group (128), 8-bit per-channel, per-token dynamic activations. [19] weight-only INT8 and mixed 4/8-bit, dequantized before floating-point linear layers. [20] W4A4 with custom TensorRT plugins. [31] 2-bit. [28] per-channel weights with per-flow-step bit widths. [29] SmoothQuant α 0.85 |
| Flow-matching export | [9], [19], [23], [28] | [9] fixed 10 denoising steps. [19] steps N ∈ {10, 5, 2}. [23] adaptive step count. [28] weight precision varied across the flow steps |
| Remote inference | [9], [16], [19], [21] | [9] asynchronous client/policy-server with a queue-threshold rule (real-robot evaluation itself synchronous). [16] real-time chunking for inference delay. [19] HTTP. [21] Protobuf over ZeroMQ; round trips 111.4–3652.9 ms across four backends |
| Transport format | [19], [21] | [19] HTTP/JSON, images as base64 PNG; 33.5–34.1 ms transport and service overhead per request (inference 96.1–96.8% of the round trip). [21] Protobuf + ZeroMQ. *Check* [9] |
| Inference configuration | [1], [9], [12], [19], [21], [22] | [9] chunk 50, 10 flow steps; sim success vs actions executed before replanning: 80.3 (1), 82.8 (10), 70.8 (30), 51.8 (50). [19] (steps, executed, chunk) = released (10, 1, 50); selected (2, 20, 20); sweeps over executed 1–50. [12] chunk 32, 32 executed. [22] SmolVLA horizon 20, prefix 10, 10 steps. [1] ACT chunk 100, all 100 executed, temporal ensembling off. [21] 25 actions at 20 Hz |
| Expected INT8 outcome | [1], [19], [24], [32] | [1] INT8 kept none of ACT's 145 transformer layers. [24] a requested INT8 build produced an FP32 graph. [19] no weight-only variant beat FP16 latency. [32] an unoptimised dequantize path ran 3.7× slower than BF16. [6], [25], [28] describe the action expert as memory-bound |
| Prior SmolVLA export | [21], [24] | [24] a too-narrow static instruction width (16 tokens) cut success on LIBERO Spatial to 41%, vs 75% at 24 and 71% at 32. [21] links positional-index precision to gripper commands in SmolVLA and recommends fixed-input numerical checks |

### 10.5 Measurement and analysis

| Element | Source | Options in the sources |
|---|---|---|
| Latency protocol | [1], [19], [35] | [1] 20 warm-up iterations, non-default CUDA stream, byte-identical inputs, ≥15 s, cross-check against `trtexec` (16.6 vs 17.93 ms). [19] 50 CUDA-synchronised calls (policy-only); component engines 100 warm-up and 1,000 timed iterations by CUDA event. [35] 30 warm-ups, thermal stabilization, mean of 300 synchronised calls |
| Latency boundary | [1], [19], [22], [25], [26] | [19] four boundaries: component, policy-only, request (round trip vs server-side), whole episode. [1] pipeline latency (decode, colour conversion, copy) reported apart from inference. [22] end-to-end from camera acquisition to action output. [25], [26] stage-level breakdowns, *check* for their stage definitions |
| Reference latency numbers | [1], [19], [22] | [1] ACT 114.02 / 17.93 / 12.65 ms (FP32 / FP16 / INT8), success 19/20, 18/20, 19/20. [22] SmolVLA 713.8 ± 9.3 ms, ACT 36.0 ms, Diffusion Policy 539.6 ms (FP16, `MAXN_SUPER`). [19] SmolVLA FP16 825.1 ms through the Jetson-hosted loop at (2, 20, 20). Sanity range for G1 and L1, not a target |
| Numerical fidelity | [1], [21] | [1] action deviation from L1 on real observations through the frozen preprocessor, normalized per action dimension; full action chunk confirmed identical across backends. [21] fixed-input numerical checks before rollouts |
| Memory | [1], [19] | [1] `tegrastats`: system RAM, swap, process RSS, CPU utilization (swap ≈2.4 GB in use). [19] stored parameter size and peak allocation, reported apart from latency |
| Power and energy | [6], [23], [26], [35] | [35] idle-subtracted energy e = (E_active − P_idle·T)/N from Jetson VDD_IN (CPU, GPU, DRAM). [26] joules per inference on the GPU and CPU rails. [23] total system energy (CPU, GPU, motherboard), averaged over 10 rollouts per task. [6] a physical power meter. [1], [19] measured none |
| Energy per successful task | [6], [35], [36] | Not a published metric of [6], which reports energy and success side by side (cost, energy, time leaderboard); dividing energy by successes is ours and penalizes fast but unreliable configurations. [35] idle-subtracted energy per successful episode. [36] energy per navigation step |
| Failure taxonomy | [13], [34] | [13] grasp instability, repetition loop, state mismatch, precision misalignment. [34] stage ladder (started, reached, carried, delivered) and outcome classes such as initiation failure and location failure, placed from joint and camera recordings. *Check* [14], [33] |
| Labels per failed trial | [11], [13], [34] | [13] several modes can apply to one failed trial (SmolVLA: 92.6% grasp instability, 94.4% repetition loop, 70.4% state mismatch, 7.4% precision misalignment, summing above 100%). [11], [34] one outcome class per episode |
| Recovery rate | [13] | Successful recoveries ÷ recovery opportunities; a recovery restores a valid task state and continues without external intervention. Evaluated under execution disturbances; confirm how they are applied in [13] |
| Graded outcome labels | [11], [14] | [11] successful / suboptimal / failure (suboptimal used on 3.5% of rollouts). *Check* [14] for its graded metrics |
| Partial-credit score | [9], [34] | [9] 0.5 for a successful grasp + 0.5 for a successful place. [34] four-stage ladder from recordings |
| Trial protocol | [1], [11], [12], [13], [19], [33], [34] | Trials per condition: [1] 20 per precision (10 for Diffusion Policy), conditions interleaved in the session; [11] 30; [13] 20; [19] 50, Wilson 95% intervals; [33] 45 per policy on the real arm, Wilson intervals; [34] 40 per cell in blocks of 10 fixed placements; the same checkpoint re-tested differs by 2 successes in 10 on average; [12] 5 in-distribution scenes per task |
| Sim–real ranking metrics | [3], [4], [5], [33] | [3], [4] Spearman, Pearson and Mean Maximum Rank Violation. [5] Pearson r = 0.91. [33] Spearman ρ = 1.00 and MMRV = 0 on its twin, with simulation overestimating success |

## 11. References

| # | Paper | Used for |
|---|---|---|
| 1 | E. Singh, E. Samuel, A. Reneau, R. Schmeelk, Y. Gandhi, "Bimanual Manipulation Within an 8 GB Budget: Zero-Copy Sensing and Quantized ACT on an Entry-Level Jetson," arXiv:2608.03938, 2026 | Closest prior work; teleop, export, INT8 calibration, latency and power protocol |
| 2 | A. Taherin et al., "Cross-Platform Scaling of Vision-Language-Action Models from Edge to Cloud GPUs," GLSVLSI 2026, arXiv:2509.11480 | Edge-to-cloud VLA efficiency (sim only) |
| 3 | S. Wang, H. Xu et al., "A Practical Recipe Towards Improving Sim-and-Real Correlation for VLA Evaluation," arXiv:2606.10366, 2026 | Sim–real correlation |
| 4 | X. Li, K. Hsu, J. Gu et al., "Evaluating Real-World Robot Manipulation Policies in Simulation" (SimplerEnv), arXiv:2405.05941, 2024 | Evaluating real-trained policies in sim |
| 5 | J. Lu, Z. Shen, Y. Wang et al., "From Seeing to Simulating: Generative High-Fidelity Simulation with Digital Cousins for Generalizable Robot Learning and Evaluation," arXiv:2604.15805, 2026 | Sim–real ranking preservation |
| 6 | K. Zhou, Q. Chen, D. Peng et al., "Characterizing Vision-Language-Action Models across XPUs: Constraints and Acceleration for On-Robot Deployment," arXiv:2604.24447, 2026 | Cost, energy and time leaderboard; energy measured with a power meter |
| 7 | W. Jiang, J. Clemons, K. Sankaralingam, C. Kozyrakis, "How Fast Can I Run My VLA? Demystifying VLA Inference Performance with VLA-Perf," NVIDIA, arXiv:2602.18397, 2026 | VLA inference measurement conventions |
| 8 | T. Z. Zhao, V. Kumar, S. Levine, C. Finn, "Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware" (ACT), RSS 2023, arXiv:2304.13705 | ACT (the policy [1] studied) |
| 9 | M. Shukor, D. Aubakirova, F. Capuano et al., "SmolVLA: A Vision-Language-Action Model for Affordable and Efficient Robotics," arXiv:2506.01844, 2025 | The policy under study |
| 10 | R. Cadene et al., "LeRobot: An Open-Source Library for End-to-End Robot Learning," ICLR 2026, arXiv:2602.22818 | Data, training framework |
| 11 | P. Selvaraj, L. Uttini, V. Kuosmanen, "ArmnetBench v0.1: Parallel Real-World Evaluation of Manipulation Policies on a Low-Cost Arm Farm," arXiv:2607.24481, 2026 | SO-101 task candidates; 50-demo convention |
| 12 | A. S. Huang, J. Zhang, S. Tang, Y. Xiang, "VLA-REPLICA: A Low-Cost, Reproducible Benchmark for Real-World Evaluation of Vision-Language-Action Models," arXiv:2605.20774, 2026 | 50-demo convention; real-world evaluation |
| 13 | Y. Yu, X. Qiu, "Benchmarking Vision-Language-Action Models on SO-101: Failure and Recovery Analysis," arXiv:2606.08881, 2026 | Failure taxonomy structure |
| 14 | Y. R. Wang et al., "RoboEval: Where Robotic Manipulation Meets Structured and Scalable Evaluation," arXiv:2507.00435, 2025 | Graded outcome metrics |
| 15 | T. Jiang, X. Tan, S. Wheeler, L. Sun, T. W. Ayalew, M. Walter, "What Are We Actually Benchmarking in Robot Manipulation?," arXiv:2606.04233, 2026 | Statistical significance of benchmark gains; motivates a pre-stated analysis plan |
| 16 | K. Black, M. Y. Galliker, S. Levine, "Real-Time Execution of Action Chunking Flow Policies," arXiv:2506.07339, 2025 | Action-chunk latency handling |
| 17 | H. Wu, P. Judd, X. Zhang, M. Isaev, P. Micikevicius, "Integer Quantization for Deep Learning Inference: Principles and Empirical Evaluation," NVIDIA, arXiv:2004.09602, 2020 | INT8 calibration |
| 18 | TheRobotStudio, "SO-ARM100 / SO-101 Open-Source Robot Arm," simulation models and hardware documentation (Apache-2.0) | Source of the vendored MuJoCo SO-101 model |
| 19 | Y. Huang, Y. Zhang, X. Shen, Z. Que, "Do Inference Optimisations Survive the Closed Loop? A Cross-Layer Time-Budget Analysis of SmolVLA with Jetson Orin Nano Inference," arXiv:2611.36267, 2026 | Closest concurrent work: SmolVLA, Orin Nano, Jetson-hosted simulation, weight-only PTQ |
| 20 | H. T. Ho, K. D. Nguyen, Q. D. Nguyen, T. Q. Duong, N. Le, M. Guo, V. A. Ngo, A. T. Le, "FoldQuantVLA: Native Low-Bit Quantization of Vision-Language-Action Models via Consistent Folding," arXiv:2609.24433, 2026 | Custom W4A4 TensorRT plugins, AGX Orin, SO-101 |
| 21 | K. D. Nguyen, H. T. Ho, C. T. Nguyen, T. Q. Duong, L. D. Le, D. M. H. Nguyen, V. A. Ngo, A. T. Le, "vla.cpp: A Unified Inference Runtime for Vision-Language-Action Models," arXiv:2606.08094, 2026 | Non-TensorRT runtime on an 8 GB Orin Nano; positional-precision hazard for SmolVLA |
| 22 | A. Shaw, C. Liu, J. Costa, R. Gray, A. Skowronek, K. Diaz, N. Bui, N. Correll, "Cutting the Cord: System Architecture for Low-Cost, GPU-Accelerated Bimanual Mobile Manipulation," arXiv:2603.09051, 2026 | SmolVLA on an Orin Nano without TensorRT |
| 23 | S. Han, Y. Han, Y. Yi, "AdaVLA: Adaptive Step Flow Matching for Training-free Acceleration of Vision-Language-Action Models," arXiv:2608.29208, 2026 | SmolVLA on SO-ARM101 with Jetson AGX Orin latency |
| 24 | R. Islam, "When Faster VLA Deployment Changes Closed-Loop Behavior: Task Success–Latency Analysis of SmolVLA Across PyTorch and ONNX Variants," arXiv:2609.14146, 2026 | SmolVLA ONNX variants; instruction-truncation hazard |
| 25 | B. Xu, H. Tan, W. Jiang, B. He, M. Wu, J. Zeng, M. Heinrich, "VLA-HWBench: Where the Time Goes When VLA Models Run on Edge Hardware," arXiv:2610.34717, 2026 | Stage-level VLA latency; memory-bound denoising steps |
| 26 | M. D. Waseem, A. Ali-Eldin Hassan, "Where Is VLA Inference Time Spent? Bottlenecks and Optimization Interactions Across GPUs," arXiv:2611.06710, 2026 | Optimization interactions across GPUs, including SmolVLA |
| 27 | Q. Wen, B. Xu, H. Amro et al., "VLALagBench: Understanding When and Why VLA Inference Latency Matters," arXiv:2611.03103, 2026 | Latency injection, including an SO-101 |
| 28 | R. Geens, S. Haepers, J. Crols, C. Fang, M. Verhelst, "Hardware Acceleration of Vision-Language-Action Models with Weight Precision Rising over the Flow Steps," arXiv:2611.24234, 2026 | Memory-bound action head |
| 29 | J. Xu, Q. Jin, M. Chen, S. Wang, Y. Sui, Y. Shi, "VLAQuantBench: Closed-Loop Evaluation of Post-Training Quantization for Vision-Language-Action Models," arXiv:2609.25376, 2026 | Closed-loop PTQ benchmark, simulation plus a physical Franka |
| 30 | J. Xu, X. Hu, M. Chen, S. Wang, Y. Ye, Y. Shi, "Quantize by Doing: Task-Guided Mixed-Precision Quantization of Vision-Language-Action Models," arXiv:2610.38661, 2026 | Closed-loop-guided mixed precision |
| 31 | Y. Chen, T. Chamadol, Y. Guo, Y. Gao, M. Liu, A. L. Wang, Y. Li, "Quantizing in the Loop: Drift-Aware Ultra-Low-Bit Vision-Language-Action Models," arXiv:2611.30178, 2026 | Closed-loop ultra-low-bit quantization, custom kernels |
| 32 | X. Qiu, Z. Wu, Q. Zheng, W. Ou, "Two Bits per Weight, One Demo per Task: Data-Efficient W2A4 Quantization of VLA Models," arXiv:2611.41603, 2026 | W2A4 quantization; dequantize path slower than BF16 |
| 33 | T. Hickok, "SO-101 Bench: Accessible Spatial Manipulation," arXiv:2610.36420, 2026 | Sim–real ranking on SO-101, sim-trained policies |
| 34 | S. Cowling, "From 12 to 200 Demonstrations: How ACT, Diffusion Policy, SmolVLA and π0.5 Scale on a Low-Cost Arm," arXiv:2610.37170, 2026 | SmolVLA demonstration-count scaling on SO-101 |
| 35 | D. Cao, R. Oi, K. Matsushima, Y. Pan, Z. Wang, D. Fujiki, A. Kosuge, "VLA-ULAP: Interleaving Cloud VLA Calls with Ultra-Lightweight Local Action Prediction at the Edge," arXiv:2609.18663, 2026 | Orin Nano idle-subtracted energy per inference |
| 36 | R. Jonna, M. Namgung, A. Gurram, T. Mohsenin, "EdgeVLN: Runtime-Aware Deployment Ready Quantized Vision Language Navigation Model," arXiv:2609.35570, 2026 | Runtime, not bit width, determines fit on a Jetson |
| 37 | C. Wu, A. Nourian, Y. Wei, H. Haghbayan, "VLA-HIL: Hardware-Aware Closed-Loop Evaluation of VLA Policies on Embedded Platforms," arXiv:2612.13613, 2026 | SmolVLA on an Orin NX in the loop with Isaac Sim; whole-module energy; no physical arm |
