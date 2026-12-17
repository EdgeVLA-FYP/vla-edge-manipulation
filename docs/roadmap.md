# Roadmap — tentative next steps

JEDUF: only the next steps are listed. Nothing here is a commitment until the team confirms it and logs it in `decisions.md`. Dates are deliberately absent; add them when a step starts.

## Next: Jetson pilot

Measure before deciding what is novel. Each question has a published figure to sanity-check against (`specification.md` §10.4–10.5), not a target.

1. Does a VLA (SmolVLA first; lighter candidates are open) run on the Jetson within 8 GB — peak memory, latency, power at a fixed `nvpmodel`?
2. Does it export to ONNX, including the flow-matching action expert?
3. If TensorRT INT8 is tried, how many layers does it actually run in INT8?
4. Do MuJoCo and the policy fit in 8 GB together? If not, MuJoCo runs on the workstation.

The base released checkpoint is enough for all four; no real data is needed yet.

## In parallel: reading

Each teammate reads the closest papers (`specification.md` §11: [1], [19], [21], [22], [24]) and writes down in their own words what is not yet answered. The novelty angle is chosen from that, with supervisors, not before.

## Rules that save time

- **Use LeRobot's tools, don't rebuild them:** `lerobot-setup-motors`, `-calibrate`, `-teleoperate`, `-record`, `-train`, `-rollout`, `-policy-server`. The sim already runs as `--robot.type=sim`, so sim and real use the same commands.
- **Datasets stay in LeRobot's units** as `lerobot-record` writes them (`so_follower`, `<joint>.pos`, arm joints in degrees). `lerobot/svla_so101_pickplace` uses the older −100…100 scale, so a checkpoint trained on it runs on our arm only with `--robot.use_degrees=false`.
- **TensorRT engines are built on the Jetson** (tied to the GPU that built them); ONNX export can run on the workstation.
- **Jetson is headless and used over SSH from the laptop** (`DECISION-14`); install only what the pilot needs, and ask before large downloads.

## Tentative: publication targets

Unconfirmed; deadlines are estimates and the calls are not out. The team and supervisors choose the venue once there are results.

| Venue | Deadline | Note |
|---|---|---|
| IROS 2027 | 1 Mar 2027 | Earliest reachable top-tier deadline |
| CoRL 2027 | ~late May 2027 (est.) | Fallback if IROS is missed; never submitted in parallel with IROS |
| ICRA 2028 | ~Sep 2027 (est.) | Fallback if IROS rejects |
| Workshops | Apr–Sep 2027 | Short non-archival versions |
