# training — stage 2: fine-tuning

**Does:** wraps `lerobot-train` for SmolVLA, holds the run recipe, and picks and freezes the checkpoint.
**In → out:** a validated dataset → one frozen checkpoint (`{run_name}@{step}`), logged in `docs/experiments.md`.
**Not here:** a custom training loop.
**Plan:** spec §5.2, roadmap weeks 3 and 6.
