# Decisions to take

Open questions that block the next step. When one is decided, in the same PR: log it in `decisions.md` (dated, with the reason), update `specification.md`, and remove the entry here. Later questions (chunk size, calibration settings, trial counts, failure labels, analysis plan, ...) are raised when the work reaches them; their options and sources are already in `specification.md` §10.

**Board priority.** For Jetson-dependent decisions, papers that ran on our board (Orin Nano 8 GB or Super: [1], [19], [21], [22], [35]) weigh most. Papers on other boards (AGX Orin, Thor, Orin NX) are not baselines.

## Order

1. **Novelty angle and model.** What is not yet answered by [1], [19], [21], [22], [24], and which model (SmolVLA or a lighter VLA) tests it? Decided by the team and supervisors after the pilot (`roadmap.md`) and their own reading. Everything below depends on it.
2. **Jetson software stack.** JetPack and TensorRT version, and Python: this repo and LeRobot need 3.12, JetPack 6.2.2 ships 3.10. Also decides which INT8 calibrator exists (`IInt8EntropyCalibrator2` is removed in TensorRT 11). Options on our board: JetPack 6.2.2 + TensorRT 10.3 [1]; TensorRT 10.11 on L4T R36.4.4 [19]; FP16 with fused SDPA [22]. Check what the board runs now before changing it.
3. **Power mode.** `MAXN_SUPER` [1], [22]; 15 W [35]; or both. Fix before any latency or energy number is compared.
4. **Task and demonstration count.** Candidates with published SmolVLA results are in §10.1; prefer tasks where it succeeds 30–70%.
5. **Cameras, recording rate and joint units.** Changes `schema.py` and can invalidate recorded datasets, so fix before any real recording (options in §10.2–10.3).
