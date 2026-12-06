# Decisions to take

Open decisions, ordered so that no decision depends on one that comes later. Resolve them top to bottom. When one is decided, log it in `decisions.md` (dated, with the reason), update `specification.md` in a separate PR, and remove the entry here.

**Board priority.** For any decision that depends on the Jetson, options from papers that ran on our board (Orin Nano 8 GB or Orin Nano Super: [1], [19], [21], [22], [35]) come first and weigh most. Papers on other boards (AGX Orin: [2], [20], [23]; Thor: [25], [26]; Orin NX: [36]) are listed after, marked "other board", and are not baselines. Papers with no Jetson ([9], [24], [29] and others) inform model and protocol choices only.

Option details and sources are in `specification.md` §10; this file keeps the short form and the order. *Check* marks a paper that probably reports the value but where it was not found in the extracted text.

**Hard ordering constraints**
- Cameras, rate and joint units (B5, B6) are fixed before any recording: they change `schema.py`, which can invalidate every recorded dataset.
- Chunk size (D1) is fixed before training: it is a training-time parameter.
- The checkpoint-selection rule (D3) is fixed before training results are seen.
- Instruction token width (E2) follows the instruction wording (B2).
- The INT8 calibrator and ladder (E4) follow the TensorRT version (A2) and the G3 result.
- Trial counts (F3) follow the time limit (B4), the labelling scheme (F2) and pilot noise.
- Invariance predictions (F4) follow the sim design (F1) and the measurement definitions (A4).

---

## A. Scope and platform (week 1–2)

**A1. Objectives and contribution framing.** *Needed: before B1. Depends on: nothing.*
- Options: keep the four objectives in §2, or the proposed five (dataset kept; policy with an explicit freeze rule; deployment with layer- and phase-level INT8 acceptance; evaluation of resources vs performance; new transfer objective testing whether Jetson-hosted sim reproduces on-robot costs).
- Also decides: whether the proposal docx is updated to match; whether the dataset stays an objective (current intent: yes).

**A2. Jetson software stack.** *Needed: week 1, before flashing. Depends on: A1.*
- Options (all on our board): JetPack 6.2.2 + TensorRT 10.3 ([1]; INT8 calibrator still available); newer TensorRT such as 10.11 on L4T R36.4.4 ([19]); [22] FP16 with fused SDPA. JetPack 7.x has no Orin Nano paper behind it. Repo and LeRobot need Python 3.12, JetPack 6.2.2 ships 3.10.
- Consequence: TensorRT 11 removes `IInt8EntropyCalibrator2`, so this decides which INT8 path exists (E4).
- Checks: [21] (8 GB Orin Nano; its Jetson configuration).
- Power mode (`nvpmodel`), decided with the stack: `MAXN_SUPER` ([1], [22]; the roadmap's current plan); 15 W ([35], an Orin Nano Super at 15 W DVFS; it notes this is not the highest Super mode); or `MAXN_SUPER` plus one 15 W pass so energy is comparable with [35]. [19] did not record its mode. It changes latency and energy, so fix it before G1. `MAXN_SUPER` needs an Orin Nano Super on JetPack 6.2 or later. Record `nvpmodel` and `jetson_clocks` every session (A3).

**A3. What is archived every session.** *Needed: before the first G1 measurement. Depends on: A2.*
- Options: [1] `tegrastats` memory, swap, RSS, CPU; [35] VDD_IN power, 30 warm-ups with thermal stabilization; [19] lists what it failed to archive (memory SKU, power mode, clock state, link rate, action rate); also board variant, cooling, ambient temperature, servo temperature. [22] reports voltage transients that can reset the Jetson without isolated supply.

**A4. Measurement definitions.** *Needed: before G1 numbers are used. Depends on: A2, A3.*
- Latency boundary: component, policy-only, request round trip, camera-to-action, whole episode ([19], [1], [22]; [21] reports inference latency excluding transport). Record all; choose the reported one. Other board: *check* [25], [26] for their stage definitions.
- Latency protocol: [1] (20 warm-ups, non-default CUDA stream, ≥15 s, `trtexec` cross-check); [19] (50 synchronised calls; 100 warm-ups and 1,000 iterations for component engines); [35] (30 warm-ups, 300 calls). All three on our board.
- Memory: [1] `tegrastats` plus swap; [19] stored size and peak allocation.
- Power and energy: [35] idle-subtracted from VDD_IN (our board). Other boards: [26] GPU and CPU rails; [23] total system; [36] module supply rail (Orin NX). [6] power meter. [1] measured none.
- Reference numbers as a sanity range only: [1], [22], [19], and [21] (SmolVLA on 8 GB Orin Nano; median latency 353–457 ms and peak process RSS about 2 GB in its sweep; *check* the table before quoting).

## B. Task and cell (week 2–3)

**B1. Task and demonstration count, decided together.** *Needed: week 2. Depends on: A1; roadmap capacity (25 demos by week 4, 50 by week 5).*
- Task options: lego into box [9] (90% ID / 50% OOD; *check* trial count); green ball into basket with distractors [34] (21/40 at 50 demos); Pen Transfer 70%, Precision Pen Placement 45%, Selective Color Sorting 5% [13]; `ring_insert` 33%, `eye_drops_to_basket` 23%, `block_stack` 7% [11]; [12] 10-task suite. Prefer 30–70%.
- Demonstration count: 50 [9], [11], [12] (500 across 10 tasks, one jointly trained model); 100 [13]; [34] 12 to 200, with SmolVLA fragile at 50 and flat to 200 under fixed training.
- Flag: more than 50 demos pushes week 5 and compresses training.

**B2. Instruction wording and distractors.** *Depends on: B1.* Options: one fixed instruction; paraphrases; distractors ([13], [34]); colour or count variants ([12]); class and instance splits ([33]). *Check* exact prompts in [9], [11], [34].

**B3. Success criterion and scoring.** *Needed: before the first demo. Depends on: B1, B2.* Options: binary; 0.5/0.5 partial credit [9]; three-way successful/suboptimal/failure [11]; stage ladder from recordings [34]; per-task rules [12]; no human correction [13]. *Check* [14].

**B4. Per-trial time limit and reset rule.** *Depends on: B1, B3.* Options: 30 s [34]; 90 s [12]; 60 s [9]; operator judgement with no limit [11]; 280 environment steps [19]; control steps only [33]. *Check* [1], [13]. Affects demo length, `episode_length_target`, and the real-trial budget (F3).

**B5. Cameras.** *Needed: before recording. Depends on: B1 (views needed), A4 (memory and latency).* Options: front + wrist [34]; top + front + wrist [11]; top RGB-D + wrist [12]; head + two wrist [1]; overhead + wrist [33]. Resolution and rate: 640×480 at 10 fps [1], 30 fps [34]; 1024×576 and 1280×720 at 20 fps [11]; images resized to 512×512 for training [9]. *Check* [12], [13]. Changes `schema.py` and engine input shapes.

**B6. Recording rate, control rate and joint units.** *Needed: before recording; same `schema.py` PR as B5. Depends on: B5, A4.* Options: 10 Hz [1]; 20 fps [11]; 30 Hz [33], [34] (current default). Units: radians in code with the recorder converting to LeRobot degrees; [12]'s calibration-normalised "universal action". *Check* [9], [12], [13] for rate.

**B7. Cell: enclosure, lighting, resets, test scenes.** *Needed: before recording. Depends on: B1, B5.* Options: cardboard workspace [11]; light box at ~5600 K [12]; ambient office light [11]; varied lighting across batches [34]; reference-image overlay and AprilTag [12]; fixed placements [34]. Fixed test scenes are defined after demos exist (they follow the training distribution [12]). *Check* [1], [13].

## C. Data (week 3–5)

**C1. Collection method and quality rules.** *Depends on: B1, B5, B7.* Options: leader-follower [1], [34] (one operator, nine batches); end-effector control [13]; fixed home position [12]; trim idle lead-in, which mattered for Diffusion Policy in [34]. Decide discard rules for poor episodes. *Check* [9].

**C2. Public dataset use (not confirmed; not in the spec).** *Depends on: B1, B6.* Options: pilot only (`lerobot/svla_so101_pickplace`, −100…100 scale, run with `--use_degrees=false`); a public dataset matching the chosen task as extra training data; none. Decide only if a public dataset fits the task, cameras and units.

## D. Training (week 4–6)

**D1. Inference configuration, including chunk size.** *Needed: before D2 (chunk size is set at training time). Depends on: A4 (G1 latency), B6, pilot results.* Options, our board first: released setting (10 steps, 1 executed, chunk 50) and selected (2, 20, 20) in [19]; [21] sweeps executed steps S with chunk 50 on Orin Nano (S = 16 gives 49/50, S = 50 gives 19/50 on its LIBERO-Object run); [22] horizon 20, prefix 10, 10 steps. No Jetson: [9] chunk 50, 10 flow steps, synchronous vs asynchronous, with sim results falling from 82.8 to 51.8 as executed actions go from 10 to 50; [12] chunk 32, 32 executed. Run one pilot on the base checkpoint to confirm the choice.

**D2. Training recipe.** *Depends on: B1, C1, D1.* Options: step budget 40K [12], 100k (sim) or 200k (real) [9], fixed near LeRobot defaults [34]; batch 128 [12], 64 [9]; action expert only [9] vs LoRA [34]; compute 4× A6000 Ada [12]. *Check* [11], [13] (steps), [9] (hours), [34] (steps).

**D3. Checkpoint selection and freeze rule.** *Needed: before training results are seen. Depends on: D2, B3.* Options: held-out action error; a few pilot trials; last vs best step. State the rule in advance.

## E. Export and ladder (week 2–7, gates G2/G3)

**E1. Export granularity.** *Needed: week 2 (G2). Depends on: A2.* Options: per-component graphs (vision, prefix, expert step) as in [19] (our board, fits 8 GB); one graph with 10 steps unrolled (no Orin Nano result for a monolithic build yet). Steps unrolled: 2, 5 or 10 [19]; 10 [9]; adaptive [23] (AGX Orin, other board).

**E2. Instruction token width.** *Depends on: B2.* Options: 16, 24 or 32 tokens ([24] found 16 truncates and cuts success). Choose to cover our instruction.

**E3. Engine settings.** *Depends on: A2, E1.* Options: FP32 input/output boundaries [1]; strongly typed vs flag-based precision.

**E4. Ladder composition and INT8 path.** *Needed: week 3 (G3). Depends on: A2, E1, G3 result.* Options: L1–L4 as in the spec; add an explicit Q/DQ INT8 level; calibrator `IInt8EntropyCalibrator2` [1] vs none (weight-only, [19]), both on our board; custom plugins ([20], AGX Orin) are out of scope.

**E5. Calibration and quantization settings.** *Needed: week 6. Depends on: E4, D3, C1.* Options: ~100 observations from varied episodes [1] (our board); other board or no Jetson: ten trajectories [20]; 512 samples [29]; closed-loop rollouts [31]; per-channel weights with max calibration, per-tensor activations [17]; layers kept in higher precision.

**E6. Fidelity checks.** *Depends on: E3, E5.* Options: action deviation from L1 normalised per dimension [1]; full chunk identical check [1]; fixed-input parity check before rollouts [21].

## F. Evaluation design (week 3–5, pre-registered in week 5)

**F1. Sim context design.** *Needed: week 3 (G4). Depends on: B1, A4.* Options: existing MuJoCo scene vs task-matched scene; MuJoCo on the workstation, on the Jetson, or both; transport, our board first: HTTP/JSON with base64 PNG [19] (33.5–34.1 ms overhead), Protobuf over ZeroMQ [21]; SmolVLA's async client [9] (no Jetson); scene alignment methods [4], [5], [33]. *Check* [3] (its simulators).

**F2. Failure labels and recovery.** *Needed: before pilot trials (week 4). Depends on: B2, B3.* Options: [13]'s four labels; [34]'s stage ladder; a grounding label if distractors; one label per failed trial vs several ([13] counts several); recovery rate as recoveries over opportunities [13]; graded labels [11]. *Check* [14], [33].

**F3. Trial counts, schedule and statistics.** *Depends on: B4, F2, pilot noise, weeks 8–9 capacity.* Options: 20 per level [1] (our board), 50 per setting [19], [21] (our board); 20 [13]; 30 [11]; 40 per cell in blocks of 10 [34]; 45 [33]. Interleaved conditions [1]. Wilson intervals [19], [33]; bootstrap; equivalence margin and power analysis (our own, not from a paper). [34]: re-testing one checkpoint differs by 2 successes in 10 on average.

**F4. Invariance predictions and sim–real metrics.** *Depends on: A1, A4, F1, F3.* Options: strict invariance vs two tiers (predicted same, predicted different); Spearman, Pearson and MMRV [3], [4]; Pearson r [5]; Spearman and MMRV on a twin [33].

**F5. Final analysis plan.** *Depends on: everything above. Pre-registered in `docs/protocol.md` in week 5.*

---

## Checks still open

[1] time limit, demo count, lighting, enclosure. [9] trial count for Table 4, collection method, camera rate, training hours, transport. [11] training recipe, object initialisation. [12] camera resolution, recording rate. [13] time limit, cameras, training steps, rate, lighting. [14] scoring classes. [21] Jetson configuration. [25], [26] stage definitions. [33] failure analysis. [34] training steps, prompt strings.
