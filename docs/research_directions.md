# Research directions

Candidates for X1 (`decisions_to_take.md`). None is chosen; the team and supervisors decide. Living doc: edit in place. Evidence labels: `README.md`.

## Closest work

| Work | Covers | Leaves open |
|---|---|---|
| [1] | ACT on our board and arm, FP32/FP16/INT8 TensorRT, real robot | VLA, FP32-TensorRT level, power |
| [19] | SmolVLA on our board, weight-only PTQ, Jetson in the loop (sim). No quantized variant beat FP16 latency | Physical arm, power, thermal, TensorRT ladder |
| [21], [22], [24] | SmolVLA on Orin Nano without TensorRT (vla.cpp, fused-SDPA FP16); ONNX variants and instruction truncation | Closed loop on a real arm |
| VLA-HIL (2612.13613) | SmolVLA, Orin NX vs RTX 5090, closed loop in Isaac Sim; latency degrades success | Other board, no real robot |
| EagleVLA (2607.12659) | Async inference on Jetson Orin | Not SmolVLA-specific in what we read |
| Community: `eetmie/smolvla-base-onnx`, `chalkp/so101-smolvla-edge`, `heinhtet14/edge-ai-engine` | ONNX/TensorRT SmolVLA exports on Orin Nano and SO-101 | Unreviewed; hardware and numbers unverified |

Read from search excerpts only, not full texts. Re-check before citing.

## Our measurements so far (**M**)

Orin Nano 8 GB, `MAXN_SUPER`, random observations, PyTorch eager. Full table, method and limits: `experiments.md` (PR #25).

| | SmolVLA fp32 | SmolVLA bf16 | ACT fp32 |
|---|---|---|---|
| ms per chunk | 1486 | 1080 | 66 |
| Inference ÷ chunk execution time at 30 Hz | 89% (50 steps) | 65% | 2% (100 steps) |
| Board power above idle (W) | 8.3 | 4.5 | 13.7 |
| Energy above idle per chunk (J, derived) | 12.3 | 4.9 | 0.9 |

Limits: fp16/bf16 are autocast, so weights stay fp32; GPU is only 46–58% busy for SmolVLA (cause untested); no real observations, no closed loop.

## Candidates

| # | Direction | Evidence | What would show it is wrong | Novelty risk |
|---|---|---|---|---|
| R1 | Precision ladder (FP32 / FP16 / INT8 TensorRT) for SmolVLA, sim + real. The #14 plan | **L** [1] INT8 accepted 0/145 layers; [24] INT8 request was an FP32 graph; [19] no latency gain. **M** latency baseline | G3 shows INT8 collapses, or [19]-style results repeat. A collapse is itself a reportable finding | High: crowded and growing |
| R2 | Keeping up on 8 GB: closed-loop success vs executed-chunk size and async scheduling | **M** inference is 65–89% of chunk time, so async is feasible but marginal. **L** [9], [16], [19], [21] | G4: sim contention pushes the ratio past 100% | Medium |
| R3 | Energy and thermal cost per successful task on the real arm | **M** power harness works. **L** [19] measured none; [35] has idle-subtracted energy per inference | Real-arm trials too few to compare configs | Low–medium: clearest gap |
| R4 | Do sim-measured edge costs reproduce on the real arm (A1's transfer objective) | **L** [19] and VLA-HIL never check it. **?** resource costs are platform properties, so likely yes | Costs differ by more than measurement noise: also a finding | Medium |
| R5 | Per-phase mixed precision (VLM vs action expert) | **L** [6] compute-bound VLM then memory-bound expert; [1] INT8 collapse | G3 shows no layer accepts INT8 in either phase | Low, but breaks the "no new algorithms" non-goal |
| R6 | Dataset and protocol release (separate paper) | **?** | Dataset too small or too like existing SO-101 sets | Different venue |

**Proposed lean (unconfirmed):** R2 + R3 as the question, R1 as the method that produces the data points, R5 as the fallback if INT8 collapses, R4 as an extension. All provisional until G1–G3.

**Revisit if:** G3 shows INT8 is useless on SmolVLA · concurrent work covers a physical-arm Nano result · a lighter VLA fits the board far better than SmolVLA.

## Venue and career fit (**L**, unverified)

- IROS reviewing criteria and acceptance rate: not found. Treat any claim about them as unknown.
- Workshops and NeurIPS D&B reward measurement and reproducibility; check each call.
- 2026 job postings (small sample) ask for TensorRT/CUDA, PyTorch-to-runtime export, diagnosing numerical differences, quantization, real-time latency, and sometimes flow-matching policies. The gate work (G2, G3, harness) builds those whatever the paper outcome.
