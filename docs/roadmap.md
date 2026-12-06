# Roadmap — 30 Nov 2026 → 1 Mar 2027 (paper-first)

The plan is driven by the paper deadline, not the FYP end date: **results frozen 7 Feb, paper submitted 1 Mar** (IROS 2027). The FYP report and release reuse the paper. Tracks A/B/C run in parallel; they are not assignments to people. Tick items (`[x]`) as they land. If a milestone slips by more than a week, log it in `decisions.md` and switch to the fallback target (§ Paper targets).

## Paper targets

| # | Venue | Deadline | What we submit | Why |
|---|---|---|---|---|
| 1 | IROS 2027 | 1 Mar 2027 | Main paper: SmolVLA precision ladder on Jetson, sim + real | Earliest top-tier deadline we can reach. RA-L is not a route for this date: its decision takes about 4 months on average, after the 30 Apr 2027 window for presenting at IROS 2027 |
| 2 | ICRA 2028 | ~Sep 2027 (est.) | Main paper, revised with reviews, if IROS rejects | IROS decisions (~June, judging by past years) come after CoRL's deadline, so CoRL can't be the resubmission |
| — | CoRL 2027 | ~late May 2027 (est.) | Main paper **only if** we miss 1 Mar | Better fit, more time; never in parallel with IROS |
| 3 | NeurIPS 2027 Datasets & Benchmarks | ~May 2027 (est.) | Separate paper: the real SO-101 dataset + evaluation protocol | Different contribution from the main paper |
| 4 | ICRA / RSS / CoRL 2027 workshops | Apr–Sep 2027 | Short non-archival versions | Feedback and visibility; don't block archival venues |

One archival venue at a time; arXiv and workshops are fine alongside. The IROS 2027 call is not out yet: confirm the page limit and review anonymity when it is published (ICRA 2027 is 8 pages including references and double-anonymous).

## Overview

| Wk | Dates | Milestone | Gates |
|---|---|---|---|
| 1 | 30 Nov – 6 Dec | Motors fixed; Jetson flashed; base SmolVLA running on Jetson | G1 |
| 2 | 7 – 13 Dec | **Arm teleoperating**; task and cameras fixed | G2 |
| 3 | 14 – 20 Dec | Cell built; recording works; ladder built from *base* SmolVLA | G3, G4 |
| 4 | 21 – 27 Dec | Pilot loop done (record → train → run on arm); 25 demos | |
| 5 | 28 Dec – 3 Jan | **50 demos recorded and published**; protocol pre-registered | |
| 6 | 4 – 10 Jan | **Checkpoint frozen** | |
| 7 | 11 – 17 Jan | **L1–L4 built and validated**; sim context run | |
| 8 | 18 – 24 Jan | Real trials ≥50% | |
| 9 | 25 – 31 Jan | Real trials complete | |
| 10 | 1 – 7 Feb | Buffer + analysis; **results frozen** | |
| 11 | 8 – 14 Feb | Full first draft | |
| 12 | 15 – 21 Feb | Internal review; figures final | |
| 13 | 22 Feb – 1 Mar | **Submit**; arXiv | |
| 14 | 2 – 7 Mar | Release dataset, checkpoint, code; FYP report from the paper | |

## Gates

The ladder does not depend on our data, so every gate runs on the **released base SmolVLA checkpoint** while the arm is still being brought up, and is re-run on the frozen checkpoint in week 7.

| Gate | Question | Week | Fallback |
|---|---|---|---|
| G1 | Does SmolVLA (FP32 PyTorch) run on the Jetson within 8 GB, at what latency? | 1 | Reduce resolution / camera count / chunk size; record the cause |
| G2 | Does SmolVLA export to ONNX, including the flow-matching expert (10 steps unrolled)? | 2 | VLM backbone in TensorRT, action expert in PyTorch; report as a finding |
| G3 | How many layers does INT8 TensorRT actually run in INT8? | 3 | Keep L4, report the collapse as a finding |
| G4 | Do MuJoCo and the policy fit in 8 GB together on the Jetson? | 3 | MuJoCo on the workstation via `lerobot-policy-server`; measure transport latency separately |

## Rules that save time

- **Use LeRobot's tools, don't rebuild them:** `lerobot-setup-motors`, `-calibrate`, `-teleoperate`, `-record` (data), `-train`, `-rollout` (evaluation), `-policy-server` (remote inference). The sim already runs as `--robot.type=sim` (PR #13), so sim and real use the same commands.
- **Datasets stay in LeRobot's units as `lerobot-record` writes them** (`so_follower`, `<joint>.pos`, arm joints in degrees by default). Converting would mean rebuilding LeRobot's recording and rollout tools. Public datasets differ: `lerobot/svla_so101_pickplace` uses the older −100…100 scale, so a checkpoint trained on it runs on our arm only with `--robot.use_degrees=false`.
- **One task** for the main paper. A second task is CoRL/ICRA extension material.
- **Sim context reuses the existing MuJoCo scene** for resource metrics; a task-matched sim scene is built only if time allows.
- **TensorRT engines are built on the Jetson** (engines are tied to the GPU they were built on); ONNX export can run on the workstation.

---

## Week 1 — 30 Nov – 6 Dec · Bring-up · G1

**A. SO-101 arm**
- [ ] Check each arm's power supply voltage and cables; connect directly, no USB hub
- [ ] `lerobot-setup-motors` for the follower, then the leader (fixes IDs and baud rate)
- [ ] Staged write test on one motor first if registers still look wrong after setup

**B. Jetson**
- [ ] Choose JetPack: the repo and LeRobot need **Python 3.12**; JetPack 6.2.2 ships 3.10. Confirm a working CUDA PyTorch on 3.12 before flashing, otherwise use JetPack 7.x and note the difference from [1]
- [ ] Flash; NVMe + swap; `MAXN_SUPER`; record `nvpmodel` and `jetson_clocks`
- [ ] Project venv, `pip install -e .`, tests pass; `tegrastats` logging to file
- [ ] **G1:** base SmolVLA on dummy observations — peak memory, latency, chunk length

**C. Task research**
- [ ] Shortlist 2–3 tasks from spec §10.1 with SmolVLA success ~30–70%
- [ ] Order a front camera (wrist works, front missing)
- [ ] Weekly until submission: search arXiv cs.RO for "SmolVLA", "Orin Nano", "SO-101"; closest concurrent work is [19]

## Week 2 — 7 – 13 Dec · Arm working, task fixed · G2

**A. Arm**
- [ ] `lerobot-calibrate` follower and leader; back up calibration files
- [ ] `lerobot-teleoperate`: full range on every joint; servo temperatures after 15 min

**B. Export**
- [ ] **G2:** ONNX export of base SmolVLA (CPU-traced, 10 steps unrolled); ONNX Runtime matches PyTorch. Pad the instruction to a fixed token width [24]. If a monolithic build runs out of memory, export per-component graphs (vision, prefix, expert step)
- [ ] Check `eetmie/jetson-orin-nano-vla` (SmolVLA → TensorRT FP16 on Orin Nano) for reusable export code

**C. Decisions** (log in `decisions.md`, close spec §9)
- [ ] Task, objects, success criterion, partial-credit score, instruction(s)
- [ ] Camera setup; if not front + wrist, `schema.py` change in its own PR
- [ ] Order task objects

## Week 3 — 14 – 20 Dec · Cell + recording · G3, G4

**A. Cell & recording**
- [ ] Enclosure, lighting, camera mounts; fix exposure/white balance; photograph the reference setup
- [ ] `lerobot-record` with `so101_follower` + `so101_leader` at 30 fps; 5-episode test dataset loads and decodes

**B. Ladder on base checkpoint**
- [ ] Build FP32 / FP16 / INT8 engines on the Jetson; save layer-acceptance logs → **G3**. `IInt8EntropyCalibrator2` is deprecated since TensorRT 10.1 but still works on 10.3 (removed in TensorRT 11); explicit Q/DQ quantization (ModelOpt) is the fallback. Log peak build memory and per-phase latency (vision, prefix, expert)
- [ ] One script: ONNX → engines (L2–L4), so week 7 is a re-run, not new work

**C. G4 + training setup**
- [ ] **G4:** MuJoCo (`MUJOCO_GL=egl`) + SmolVLA together on the Jetson; if not, `lerobot-policy-server` bridge
- [ ] RunPod/workstation `lerobot-train`; start pilot fine-tune on `lerobot/svla_so101_pickplace`

## Week 4 — 21 – 27 Dec · Pilot loop

- [ ] Record ~10 pilot episodes; review framing, blur, dropped frames; fix the setup
- [ ] Pilot checkpoint → `lerobot-rollout` on our arm with `--robot.use_degrees=false` (matches its dataset's scale; expect low success: different cell)
- [ ] Write the reset procedure; define fixed test scenes with reference images
- [ ] Record demos toward 25

## Week 5 — 28 Dec – 3 Jan · Data complete

- [ ] Record the remaining demos to 50; re-record poor ones; log sessions in `sessions.md`
- [ ] Push `so101_{task}_real_v1_50ep` to the Hub
- [ ] **Pre-register the protocol**: trial counts, interleaved schedule, metrics, failure labels, analysis plan
- [ ] Analysis scripts (Wilson + bootstrap CIs, trade-off plots, invariance table) tested on pilot logs

## Week 6 — 4 – 10 Jan · Train & freeze

- [ ] Fine-tune SmolVLA on our 50 demos (start from 40k steps); log in `experiments.md`
- [ ] Pick the step by held-out action error + a few real trials; **freeze** and push
- [ ] Extract the INT8 calibration set (~100 observations, varied episodes)

## Week 7 — 11 – 17 Jan · Ladder + sim context

- [ ] Re-run the week 3 script on the frozen checkpoint → L2–L4
- [ ] Fidelity vs L1 on real observations; standalone latency (protocol [1]) and memory per level
- [ ] Sim context: L1–L4 interleaved, high trial count, run overnight
- [ ] Real-arm pilot: 3–5 trials per level; check the failure-labelling guide

## Weeks 8–9 — 18 – 31 Jan · Real context

- [ ] Interleaved L1–L4 trials to ≥30 per level; log servo temperature per trial
- [ ] Label each trial the same day (outcome, partial credit, failure mode, recovery)
- [ ] Update analysis after each session; check drift

## Week 10 — 1 – 7 Feb · Results frozen

- [ ] Re-run invalid trials; final statistics and figures; invariance check (sim vs real resources)
- [ ] **Freeze results** — no new trials after this

## Weeks 11–13 — 8 Feb – 1 Mar · Paper

- [ ] 14 Feb: full draft (method, setup, results, limitations)
- [ ] 21 Feb: internal review by all three + supervisor; figures final
- [ ] 28 Feb: final pass; demo video; **submit 1 Mar**; post to arXiv

## Week 14 — 2 – 7 Mar · Release

- [ ] Dataset card, checkpoint, engine build scripts, README reproduction steps; tag a release
- [ ] FYP report and presentation built from the paper

## After submission

- Mar–May: dataset paper for NeurIPS D&B; workshop versions
- If 1 Mar was missed: main paper to CoRL 2027 (~late May)
- If IROS rejects (~late June): revise with reviews → ICRA 2028 (~Sep); a second task strengthens the resubmission
