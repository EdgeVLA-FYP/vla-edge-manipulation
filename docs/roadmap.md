# Roadmap (tentative)

A plan to steer by, not a commitment. It is re-read at every direction checkpoint; a step changes when a gate result or a *revisit-if* trigger (`decisions_to_take.md`) says so. Week numbers come from PR #14's plan (30 Nov = week 1) so issues that cite them still resolve.

```mermaid
flowchart LR
    G1["G1 fits + latency"] --> G2["G2 ONNX export"]
    G2 --> G3["G3 INT8 acceptance"]
    G1 --> G4["G4 MuJoCo + policy<br/>in 8 GB"]
    G3 --> CP{{"direction checkpoint"}}
    G4 --> CP
    CP --> REC["task fixed → record → train → freeze"]
    REC --> LAD["ladder on frozen checkpoint"]
    LAD --> TR["sim + real trials"]
    TR --> PAP["paper + release"]
```

## Gates

Each runs on the released base checkpoint, so none waits on our data. Re-run on the frozen checkpoint later.

| Gate | Question | Issue | Status 2026-12-18 | Feeds |
|---|---|---|---|---|
| G1 | Does SmolVLA run on the Jetson within 8 GB, at what latency and power? | #19 | **Partly done.** PyTorch eager on random observations: `experiments.md` (PR #25). Harness not yet in `src/` | X1, A2–A4, D1 |
| G2 | Does it export to ONNX incl. the flow-matching expert, with parity? | #18 | Not started | E1, E2 |
| G3 | How many layers does INT8 TensorRT really run in INT8? | #22 | Not started | E4, X1 |
| G4 | Do MuJoCo and the policy fit in 8 GB together? | #20 | Not started | F1 |

**Direction checkpoint (proposed):** when G1–G3 have landed, or 15 Jan 2027 if sooner. The team re-reads `decisions_to_take.md` and `research_directions.md`, settles X1, and picks the venue (below).

## Phases

| Phase | Plan wk | Work | Exit | Decisions needed first |
|---|---|---|---|---|
| Bring-up | 1–2 | Arm motors, calibration, teleop (`lerobot-*`); Jetson stack; task research | Arm teleoperates; G1 numbers | A2 |
| Cell + recording | 2–3 | Enclosure, lighting, cameras; `lerobot-record` at 30 fps; 5-episode test dataset decodes | Recording works | B1–B7 (B5, B6 before recording) |
| Pilot loop | 3–4 | ~10 episodes, pilot fine-tune on the public dataset, run on the arm with `--robot.use_degrees=false` | Loop closed end to end | D1, C2 |
| Data | 4–5 | 25 then 50 demos, pushed to the Hub as `so101_{task}_real_v1_50ep`; protocol pre-registered | Dataset public | C1, F2–F5 |
| Train + freeze | 6 | Fine-tune, pick step by the D3 rule, freeze, extract calibration set | Checkpoint frozen | D2, D3 |
| Ladder + sim | 7 | Re-run G2/G3 script on the frozen checkpoint; fidelity vs L1; sim trials | L1–L4 validated | E1–E6, F1 |
| Real trials | 8–9 | Interleaved L1–L4, labelled the same day, servo temperature logged | Trials complete | F3, F4 |
| Analysis + paper | 10–13 | Freeze results, statistics, draft, internal review, submit | Submitted | F5 |
| Release | 14 | Dataset card, checkpoint, engine scripts; FYP report from the paper | Tagged release | |

Not tracked in this doc: whether the arm already teleoperates and the Jetson cell is built. The team fills that in at the checkpoint.

## Rules that save time

- **Use LeRobot's tools, don't rebuild them:** `lerobot-setup-motors`, `-calibrate`, `-teleoperate`, `-record`, `-train`, `-rollout`, `-policy-server`. The sim already runs as `--robot.type=sim`, so sim and real use the same commands.
- **Datasets stay in LeRobot's units** as `lerobot-record` writes them (`so_follower`, `<joint>.pos`, arm joints in degrees). `lerobot/svla_so101_pickplace` uses the older −100…100 scale, so its checkpoints run on our arm only with `--robot.use_degrees=false`.
- **One task** for the main paper. A second task is extension material.
- **TensorRT engines are built on the Jetson** (tied to the GPU that built them); ONNX export can run on the workstation.
- **The Jetson is headless and used over SSH from the laptop** (`DECISION-15`). Install only what the work needs; ask before large downloads.

## Publication targets

Unconfirmed. The team and supervisors choose after the direction checkpoint. One archival venue at a time; arXiv and workshops are fine alongside.

| Venue | Deadline | Note |
|---|---|---|
| IROS 2027 | 1 Mar 2027 (per IEEE RAS listing; one site says 2 Mar 07:59 UTC) | Florence, 26 Sep – 1 Oct. Needs frozen results by ~7 Feb |
| CoRL 2027 | ~late May 2027 (**est.**: the 2026 deadline was 28 May) | No call yet. Fallback if IROS is skipped |
| ICRA 2028 | ~Sep 2027 (**est.**) | Fallback after an IROS rejection |
| NeurIPS 2027 Datasets & Benchmarks | ~May 2027 (**est.**) | Separate paper: dataset and protocol |
| Workshops | Apr–Sep 2027 | Short non-archival versions |
