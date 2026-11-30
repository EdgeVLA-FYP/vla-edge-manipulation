# Roadmap — 30 Nov 2026 → 7 Mar 2027 (14 weeks)

The week-by-week plan for delivering `specification.md`. Each week is split into **parallel tracks** (A/B/C), which are independent streams of work that can run in the same week; they are not assignments to people. Tick items off (`[x]`) as they land. If a week slips, push the later weeks back instead of compressing them silently, and log the reason in `decisions.md`.

**Feasibility gates (G1–G4)** decide whether the plan holds. If a gate fails, apply its fallback (§ Gates) before continuing.

## Overview

| Wk | Dates | Phase | Milestone |
|---|---|---|---|
| 1 | 30 Nov – 6 Dec | Bring-up | Arm teleoperating, Jetson flashed |
| 2 | 7 – 13 Dec | Decide | Task, environment and cameras decided; G1 |
| 3 | 14 – 20 Dec | Build | `real.py` merged; G2, G3 |
| 4 | 21 – 27 Dec | Build | Recording pipeline works; G4; sim scene for task |
| 5 | 28 Dec – 3 Jan | Pilot | Pipeline proven end to end; own pilot episodes recorded |
| 6 | 4 – 10 Jan | Data | ~50% of demonstrations recorded |
| 7 | 11 – 17 Jan | Data | Dataset complete and published |
| 8 | 18 – 24 Jan | Train | Checkpoint frozen |
| 9 | 25 – 31 Jan | Ladder | L1–L4 built and validated on Jetson |
| 10 | 1 – 7 Feb | Eval | Sim context complete; real-arm protocol piloted |
| 11 | 8 – 14 Feb | Eval | Real context ≥50% |
| 12 | 15 – 21 Feb | Eval | Real context complete |
| 13 | 22 – 28 Feb | Analysis | Results final |
| 14 | 1 – 7 Mar | Release | Dataset, code, report |

## Gates

| Gate | Question | Week | Fallback if it fails |
|---|---|---|---|
| G1 | Does SmolVLA (FP32 PyTorch) run on the Jetson within 8 GB, and at what latency? | 2 | Reduce input resolution / camera count, or adjust the action-chunk size; record the cause |
| G2 | Does SmolVLA export to ONNX, including the flow-matching action expert (10 denoising steps unrolled, spec §10.4)? | 3 | Export only the VLM backbone to TensorRT and keep the action expert in PyTorch; report it as a finding |
| G3 | How many layers does INT8 TensorRT actually run in INT8 (layer-acceptance log)? | 3 | If very few, keep L4 and report the collapse as a finding |
| G4 | Do MuJoCo and the policy fit in 8 GB together on the Jetson? | 4 | Run MuJoCo on the workstation, using SmolVLA's async inference (robot client ↔ policy server) as the bridge; measure transport latency separately |

---

## Week 1 — 30 Nov – 6 Dec · Hardware bring-up

**A. SO-101 arm**
- [ ] Inspect the assembly of both arms; check the cables and the power supply for each arm (leader/follower voltages differ)
- [ ] Set servo IDs and baud rate (`lerobot-setup-motors`) for the follower, then the leader
- [ ] Clamp the follower to the work table at a fixed, marked position
- [ ] Add udev rules for stable serial names for the leader and follower
- [ ] Calibrate the follower and leader (`lerobot-calibrate`); back up the calibration files outside the repo
- [ ] Teleoperation smoke test (`lerobot-teleoperate`): full range on every joint, gripper open/close
- [ ] Check every servo's temperature after 15 minutes of continuous teleoperation

**B. Jetson Orin Nano**
- [ ] Flash JetPack 6.2.2 (TensorRT 10.3), matching [1] (spec §10.2); install an NVMe SSD if available; configure swap
- [ ] Set `MAXN_SUPER` (`nvpmodel` mode 2) as the experiment power mode, matching [1]; record it and the `jetson_clocks` setting
- [ ] Install a CUDA-enabled PyTorch build for Jetson and TensorRT (from JetPack); verify with a GPU matmul test
- [ ] Create the project venv on the Jetson; `pip install -e .`; tests pass
- [ ] Check that `tegrastats` logging to file works; check whether on-board power rails are readable

**C. Task & environment research**
- [ ] Shortlist 2–3 tasks from spec §10.1 (published SmolVLA baselines). Criteria: SmolVLA success roughly 30–70%, language/distractor potential, fast reset, can be modelled in MuJoCo
- [ ] For each candidate, note from its source paper: objects, workspace size, success criterion, episode length, camera layout
- [ ] Compare the enclosure options in spec §10.2: cardboard backdrop [11] or light box [12]
- [ ] Download `lerobot/svla_so101_pickplace` and the candidate tasks' public datasets; check episode length, camera framing and action representation

**Exit:** the follower is teleoperated by the leader; the Jetson runs PyTorch on its GPU; there is a task shortlist with a published baseline for each task.

## Week 2 — 7 – 13 Dec · Decide task, environment, cameras · G1

**A. Cameras & workspace**
- [ ] Build the enclosure chosen in week 1 (cardboard backdrop or light box); clamp the arm at a marked position
- [ ] 3D-print the camera mounts ([11] / [12] designs); mount the cameras; test at 640×480 and 30 fps on both the workstation and the Jetson (USB bandwidth with all cameras connected)
- [ ] Fix lighting and table surface; photograph the reference setup
- [ ] Fix camera exposure, white balance and focus settings (`configs/cameras.yaml`)

**B. G1 — SmolVLA on Jetson**
- [ ] Load the base SmolVLA checkpoint on the Jetson; run inference on dummy observations
- [ ] Record peak memory, per-call latency and chunk length → decide G1
- [ ] Start a SmolVLA → ONNX export spike on the workstation: CPU-traced, with the 10-step flow-matching loop unrolled

**C. Decisions**
- [ ] Decide the task(s) and environment from the shortlist; record the published SmolVLA baseline we will compare L1 against
- [ ] Order the task objects (match the source paper's objects where possible)
- [ ] Decide the camera setup; if it differs from front + wrist, update `schema.py` in its own PR
- [ ] Write the instruction set (and distractor/instruction variation, if used), success criterion and episode length; update `configs/task_*.yaml.example`
- [ ] Adapt [13]'s failure taxonomy to the chosen task (grasp instability, repetition loop, state mismatch, precision misalignment); define the partial-credit score [9]
- [ ] Log the decisions in `decisions.md`; close the open items in `specification.md` §9

**Exit:** task, environment and cameras are fixed and logged, along with the baseline to compare against; G1 is decided.

## Week 3 — 14 – 20 Dec · Real backend · G2, G3

**A. `backends/real.py`**
- [ ] Implement `RobotBackend` on top of LeRobot's SO-101 follower; add `lerobot` as a project dependency
- [ ] Convert units to the schema: arm joints → radians, gripper → 0 = closed / 100 = open; reject out-of-range actions. Check [12]'s calibration-normalized action before fixing the conversion
- [ ] Read camera frames through the backend in `schema.CAMERA_KEYS` order and shape
- [ ] Add a hardware-free test entry to `BACKEND_FACTORIES` (mocked bus/camera); add real-hardware tests that are skipped by default
- [ ] On hardware: check that `get_observation()`/`send_action()` round-trip matches teleop poses

**B. G2 / G3 — export**
- [ ] Finish the ONNX export (VLM + action expert); confirm ONNX Runtime outputs match PyTorch → decide G2
- [ ] Build test engines on the Jetson for FP32, FP16 and INT8 (FP32 input/output boundaries, dummy calibration); save layer-acceptance logs → decide G3

**C. Sim scene for the chosen task**
- [ ] Model the chosen task's objects and workspace in `so101.xml` / the `workspace:` config, matching real dimensions
- [ ] Match sim camera poses and FOV to the real cameras; compare sim and real frames side by side
- [ ] Implement a sim success check for the task's success criterion

**Exit:** `real.py` merged; G2 and G3 decided; the sim scene for the task renders.

## Week 4 — 21 – 27 Dec · Recording pipeline · G4

**A. Recording pipeline (real)**
- [ ] Recording loop: leader → follower teleop through `real.py`, written as a LeRobotDataset at 30 Hz
- [ ] Episode controls (start/stop/re-record/discard), reset prompt, task instruction stored per episode
- [ ] Check: dataset loads in LeRobot, videos decode, state/action units match `schema.py`
- [ ] Write the reset procedure and a recording checklist; vary object placement across episodes

**B. G4 — MuJoCo on Jetson**
- [ ] Run the task scene headless (`MUJOCO_GL=egl`) on the Jetson at the evaluation camera resolution
- [ ] Run MuJoCo and SmolVLA together; record peak memory and loop rate → decide G4
- [ ] If G4 fails: set up SmolVLA's async inference as the bridge (policy server on the Jetson, robot client next to MuJoCo on the workstation)

**C. Evaluation protocol & pilot training**
- [ ] Write the pre-registered protocol: trial counts, interleaving schedule, metric definitions (incl. recovery rate and the three-way labels successful / suboptimal / failure), failure labels, analysis plan
- [ ] Define fixed test scenes [12]: starting layouts per task, each saved as a reference image; build the camera-overlay tool used to reproduce them
- [ ] Fix the INT8 calibration-set rule (≈100 observations, drawn from varied episodes)
- [ ] Set up the training environment on RunPod / the workstation (`lerobot-train`, Hugging Face Hub access); start a pilot fine-tune on `lerobot/svla_so101_pickplace` (pipeline test only)

**Exit:** a 5-episode test dataset records and loads cleanly; G4 is decided; the protocol and test scenes are written; the pilot fine-tune is running.

## Week 5 — 28 Dec – 3 Jan · Pilot, end to end

**A. Pilot data**
- [ ] Record ~10 pilot episodes; review the videos for framing, motion blur and dropped frames
- [ ] Fix any problems found in recording, setup or reset

**B. Pilot training**
- [ ] Finish the pilot fine-tune on `svla_so101_pickplace`; log it in `experiments.md`
- [ ] Run the pilot checkpoint on our arm from the workstation; confirm that actions move the arm sensibly (expect poor success: different cell)
- [ ] Short fine-tune on our own pilot episodes, to check that our dataset trains

**C. Evaluation harness**
- [ ] Episode runner over `RobotBackend`: reset → run policy → score → log, same code for sim and real
- [ ] Logging: per-step inference latency and loop latency, `tegrastats` sampler, power, episode time, outcome, partial-credit score, test-scene ID
- [ ] Generator for the interleaved trial schedule (shuffled across L1–L4)

**Exit:** the whole pipeline (record → train → act on the arm) has run once on pilot data.

## Week 6 — 4 – 10 Jan · Data collection (1/2)

**A. Recording**
- [ ] Record ~50% of the target demonstrations (50 per task in total [11], [12]), varying object placement across the workspace
- [ ] Do a daily QA pass on each session; log every session in `sessions.md`

**B. Inference pipeline on Jetson**
- [ ] Policy runner on the Jetson consuming `RobotBackend` observations (real arm connected to the Jetson)
- [ ] If G4 failed: wire up the async-inference bridge for sim (workstation MuJoCo ↔ Jetson policy server)
- [ ] Run the pilot checkpoint at L1 on the Jetson against the real arm, end to end

**C. Export tooling**
- [ ] Script the ONNX export → TensorRT engine build (L2–L4) as one reproducible command (`IInt8EntropyCalibrator2` for L4)
- [ ] Script the fidelity check: action deviation versus L1 on real observations, normalized per action dimension

**Exit:** half the dataset is recorded; the pilot checkpoint runs on the Jetson against the arm.

## Week 7 — 11 – 17 Jan · Data collection (2/2)

**A. Recording**
- [ ] Record the remaining demonstrations; re-record failed or poor episodes
- [ ] Do a final dataset QA pass; push to the Hugging Face Hub (`so101_{task}_real_v1_{n}ep`)

**B. Calibration & latency**
- [ ] Extract the INT8 calibration set from the final dataset (rule fixed in week 4)
- [ ] Validate the latency measurement against [1]'s protocol: 20 warmup iterations, non-default CUDA stream, byte-identical inputs, ≥15 s runs, cross-check against `trtexec`

**C. Analysis tooling**
- [ ] Analysis scripts: Wilson CIs, bootstrap CIs, trade-off plots, sim-vs-real invariance table, failure-mode distribution, recovery rate, energy per successful task
- [ ] Run them on the pilot logs from weeks 5–6

**Exit:** the dataset is complete and published; the measurement and analysis tooling is validated.

## Week 8 — 18 – 24 Jan · Train & freeze

**A. Training**
- [ ] Full SmolVLA fine-tune on the real dataset, starting from [12]'s 40k-step budget; log every run in `experiments.md`
- [ ] Evaluate intermediate checkpoints with offline action error on held-out episodes and pick the step
- [ ] **Freeze the checkpoint** (`smolvla_{task}_real_v1@{step}`); push it to the Hub

**B. Sanity checks (no metrics)**
- [ ] Optional: run the frozen checkpoint in workstation MuJoCo at L1
- [ ] Real-arm check at L1 on the Jetson, a handful of trials; compare against the published baseline chosen in week 2 and investigate the setup if it is far off

**C. Dry run**
- [ ] Dry-run the full evaluation harness in sim with the pilot engines; fix any logging gaps

**Exit:** the checkpoint is frozen; the sanity checks have run.

## Week 9 — 25 – 31 Jan · Precision ladder

**A. Engine builds**
- [ ] Build L2 (FP32 TensorRT), L3 (FP16 TensorRT) and L4 (INT8 TensorRT, entropy calibration) from the frozen checkpoint
- [ ] Save layer-acceptance logs and engine sizes on disk

**B. Validation**
- [ ] Fidelity check of L2–L4 against L1 on real observations
- [ ] Standalone latency and memory benchmark per level on the Jetson (at the fixed `nvpmodel` mode)

**C. Deployment**
- [ ] Deploy all four levels on the Jetson; confirm each one drives the sim and the real arm through the same runner
- [ ] Finalize the trial schedule for weeks 10–12

**Exit:** L1–L4 are built, validated and runnable on the Jetson.

## Week 10 — 1 – 7 Feb · Sim context + real pilot

**A. Sim evaluation**
- [ ] Run the sim context for L1–L4, interleaved, at high trial counts (as fixed in the protocol)
- [ ] Check the logs are complete after each batch

**B. Real-arm protocol pilot**
- [ ] 3–5 trials per level, interleaved, from the fixed test scenes; time the reset with the overlay tool; refine the reset procedure
- [ ] Check that the failure-labelling guide works on the real trials

**C. Analysis**
- [ ] First pass of analysis on the sim results

**Exit:** the sim context is complete; the real-arm protocol is confirmed.

## Week 11 — 8 – 14 Feb · Real context (1/2)

**A + B. Real-arm trials**
- [ ] Interleaved L1–L4 trials toward ≥30 per level per task; log servo temperature with every trial
- [ ] Label each trial (three-way label, partial-credit score, primary failure mode, recovery events), reviewing the video in the same session

**C. Analysis**
- [ ] Update the analysis after each session; check for drift across sessions

**Exit:** ≥50% of the real-context trials are done.

## Week 12 — 15 – 21 Feb · Real context (2/2)

**A + B. Real-arm trials**
- [ ] Finish the remaining trials to ≥30 per level per task
- [ ] Re-run trials invalidated by setup faults (log the reasons)

**C. Analysis**
- [ ] Invariance check: compare sim and real latency, memory and power per level; investigate any shift

**Exit:** all evaluation data is collected.

## Week 13 — 22 – 28 Feb · Analysis

**A. Results**
- [ ] Final statistics: success rate with Wilson CIs, completion time, bootstrapped differences between levels
- [ ] Trade-off plots (robot vs system metrics, L1–L4, sim and real); energy per successful task
- [ ] Failure-mode breakdown and recovery rate per level
- [ ] Compare L1 with the published SmolVLA baseline for the task (spec §10.1)

**B. Buffer**
- [ ] Reserved for re-running any trials that are missing or invalid

**C. Docs**
- [ ] Update `ARCHITECTURE.md`, `decisions.md`, `experiments.md` and `sessions.md` to their final state

**Exit:** results are final.

## Week 14 — 1 – 7 Mar · Release & write-up

**A. Release**
- [ ] Publish the dataset (with a dataset card), the frozen checkpoint and the engine build scripts
- [ ] Code cleanup; README reproduction steps; tag a release

**B. Report**
- [ ] Write up results: methods, results, trade-off discussion, limitations (including real-data policy performance in sim)

**C. Presentation**
- [ ] Final presentation slides and demo video of L1–L4 on the real arm

**Exit:** project delivered.
