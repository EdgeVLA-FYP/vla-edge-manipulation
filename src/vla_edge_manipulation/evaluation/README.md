# evaluation — stage 4: running trials

**Does:** runs observation → policy → action on a `RobotBackend` (sim or real), in the interleaved schedule from `configs/eval/`. Logs latency, memory, power, servo temperature and trial labels (outcome, partial credit, failure mode, recovery).
**Depends on:** `backends/` and `policies/` interfaces only, never a specific implementation.
**In → out:** policy + schedule → per-trial logs in `artifacts/`.
**Plan:** spec §6–7, roadmap weeks 7–10.
