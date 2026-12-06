# data — stage 1: demonstration data

**Does:** validates recorded episodes (frame counts, units, camera keys, dropped frames), flags poor ones, pushes the dataset to the Hub.
**In → out:** `lerobot-record` output → a validated `so101_{task}_real_v1_50ep` dataset.
**Not here:** recording itself — use `lerobot-record`.
**Plan:** spec §5.1, roadmap weeks 3–5.
