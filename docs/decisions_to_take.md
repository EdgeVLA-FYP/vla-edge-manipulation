# Decisions to take

Open and proposed decisions, in resolution order. Status and evidence labels: `README.md`. Options and sources: `specification.md` §10. When the team confirms one, in the same PR: log it in `decisions.md`, update `specification.md`, and delete its row here.

**Board priority.** For Jetson-dependent decisions, papers that ran on our board (Orin Nano 8 GB or Super: [1], [19], [21], [22], [35]) weigh most. Other boards (AGX Orin, Thor, Orin NX) are not baselines.

```mermaid
flowchart LR
    X1["X1 direction + model"] --> A["A scope, stack,<br/>measurement"]
    A --> B["B task + cell"]
    B --> C["C data"]
    C --> D["D training"]
    D --> E["E export + ladder"]
    E --> F["F evaluation"]
    G["gates G1–G4<br/>(roadmap.md)"] -.evidence.-> X1
    G -.->|evidence| A
    G -.->|evidence| E
```

**Hard ordering**
- B5, B6 before any recording: they change `schema.py` and can invalidate every dataset.
- D1 before training (chunk size is a training parameter). D3 before any training result is seen.
- E2 follows B2. E4 follows A2 and G3. F3 follows B4, F2 and pilot noise. F4 follows F1 and A4.

## X. Direction

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| X1 | Novelty angle and model (SmolVLA or lighter). Feeds everything below | Open | **M** pilot: SmolVLA 1.08–1.49 s per 50-step chunk, ACT 49–66 ms (`experiments.md`). **L** [1], [19], [21], [22], [24] cover much of the ladder. Candidates R1–R6: `research_directions.md`. Team and supervisors decide after G1–G3 and their own reading |

## A. Scope and platform

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| A1 | Objectives and contribution framing | Proposed | Five objectives incl. sim-to-robot cost transfer, drafted by Ravimal on `docs/decisions-section-a` (as DECISION-13, no PR yet). **L** [19] and VLA-HIL (arXiv 2612.13613) never check sim-measured costs on a robot. Depends on X1 |
| A2 | Jetson stack and power mode (issue #17) | Proposed | **M** JetPack 6 (L4T R36.5): CUDA torch 2.8 works on Python 3.10; the cp312 wheel fails (needs glibc ≥ 2.38). Lean: keep the flash, Python 3.10 + lerobot 0.4.x on the board, 3.12 on the workstation, `MAXN_SUPER` plus one 15 W pass for [35]. Revisit if: lerobot ≥ 0.5 is needed on the board · TensorRT ≥ 10.11 or 11 is needed · a JetPack ships CUDA torch for 3.12 · 0.4.x/0.6.x checkpoint drift costs real time |
| A3 | What is archived every session | Open | **M** pilot harness logs `VDD_IN`, GPU busy, junction temperature, power mode. Options [1], [19], [35] (§10.2). Depends on A2 |
| A4 | Measurement definitions (latency boundary and protocol, memory, power) | Open | **M** pilot: end-to-end and model-only latency, peak GPU and RSS, idle-subtracted power. Caveat: fp16/bf16 were autocast, weights stayed fp32. Options §10.5. Depends on A2, A3 |

## B. Task and cell

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| B1 | Task and demonstration count, together | Open | **L** SmolVLA on SO-101: 90% [9], 21/40 at 50 demos [34], 5–70% [13], 7–33% [11]. Prefer 30–70%. Depends on X1, A1 |
| B2 | Instruction wording and distractors | Open | §10.1. Depends on B1 |
| B3 | Success criterion and scoring | Open | §10.1. Before the first demo. Depends on B1, B2 |
| B4 | Per-trial time limit and reset rule | Open | §10.1. Depends on B1, B3 |
| B5 | Cameras (views, resolution, rate) | Open | §10.2. Changes `schema.py` and engine input shapes. Depends on B1, A4 |
| B6 | Recording rate, control rate, joint units | Open | §10.2–10.3. Same `schema.py` PR as B5 |
| B7 | Cell: enclosure, lighting, resets, test scenes | Open | §10.2. Test scenes are defined once demos exist |

## C. Data

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| C1 | Collection method and quality rules | Open | §10.3. Depends on B1, B5, B7 |
| C2 | Public dataset use (pilot only, extra data, or none) | Open | `lerobot/svla_so101_pickplace` is on the −100…100 scale. **M** both third-party sim checkpoints we ran scored 0/N, so a working policy needs fine-tuning |

## D. Training

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| D1 | Inference configuration: chunk size, flow steps, executed actions | Open | **M** at chunk 50, inference takes 65–89% of the chunk's execution time: async looks feasible but marginal. **L** [9], [19], [21], [22]. Depends on A4, B6 |
| D2 | Training recipe (steps, batch, frozen parts) | Open | §10.3. Depends on B1, C1, D1 |
| D3 | Checkpoint selection and freeze rule | Open | State it before results exist. Depends on D2, B3 |

## E. Export and ladder

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| E1 | Export granularity (monolithic vs per-component) | Open | Gate G2 (#18). **L** per-component fits 8 GB [19] |
| E2 | Instruction token width | Open | **L** 16 tokens cut success to 41% [24]. Depends on B2 |
| E3 | Engine settings (I/O precision, strongly typed) | Open | §10.4. Depends on A2, E1 |
| E4 | Ladder composition and INT8 path | Open | Gate G3 (#22). **L** INT8 kept 0/145 ACT layers [1]; a requested INT8 build was FP32 [24]; no weight-only variant beat FP16 [19]. Depends on A2, E1 |
| E5 | Calibration and quantization settings | Open | §10.4. Depends on E4, D3, C1 |
| E6 | Fidelity checks | Open | §10.5. Depends on E3, E5 |

## F. Evaluation

| ID | Decision | Status | Evidence · lean · revisit if |
|---|---|---|---|
| F1 | Sim context design (where MuJoCo runs, transport) | Open | Gate G4 (#20). Depends on B1, A4 |
| F6 | Evaluation runner: `lerobot-rollout` vs our own on `RobotBackend` (#23) | Open | Shapes `evaluation/` and `policies/`. Depends on E4, F1 |
| F2 | Failure labels and recovery | Open | §10.5. Depends on B2, B3 |
| F3 | Trial counts, schedule, statistics | Open | §10.5. **L** re-testing one checkpoint differs by 2/10 on average [34] |
| F4 | Invariance predictions, sim–real metrics | Open | §10.5. Depends on A1, A4, F1, F3 |
| F5 | Final analysis plan, pre-registered | Open | Depends on all above |

## Checks still open

[1] time limit, demo count, lighting, enclosure · [9] Table 4 trials, collection method, camera rate, training hours · [11] training recipe, object initialisation · [12] camera resolution, recording rate · [13] time limit, cameras, steps, rate · [14] scoring classes · [21] Jetson configuration · [25], [26] stage definitions · [33] failure analysis · [34] steps, prompts.
