# vla-edge-manipulation

Vision-Language-Action model (VLA) driving an SO-101 arm, developed against a MuJoCo simulation and deployed to an NVIDIA Jetson Orin Nano. University Final Year Project, team org `EdgeVLA-FYP`.

This file is project-wide context for anyone (or any agent) working in this repo, on any machine. It intentionally does not encode a phase-by-phase roadmap — the plan changes as the project learns things; see "Where things actually stand" below for where the live version of that lives. It also must never describe anything local-only (personal tooling, gitignored files, one machine's setup) as if it were project-wide — other contributors merge `main` and see this file with no way to act on a reference to something that only exists on your machine.

## Core rules

1. **One schema file, owned deliberately.** `src/vla_edge_manipulation/schema.py` defines joint order, dimensions, units, camera keys, gripper convention. Everything else imports it; it imports nothing project-specific. Changing it can silently invalidate every dataset recorded before the change.
2. **One backend interface, multiple implementations.** `backends/base.py`'s `RobotBackend` is the only thing the rest of the code may depend on — never branch on "is this sim or real" above that layer. `backends/mock.py` exists so anyone can develop against the interface with no hardware and no simulator installed.
3. **Configuration in files, never hardcoded.** Ports, camera indices, calibration paths, and task definitions belong in `configs/*.yaml` (copied by each developer from the committed `*.yaml.example` templates, then gitignored) — never inline in source.
4. **Branch per task, PR + at least a skim review, nobody pushes to `main` directly.** Keep branches short-lived.
5. **Keep every PR scoped to one task.** Only the implementation that task actually needs — no unrelated fixes, refactors, or "while I'm here" additions. If something else is needed, open a follow-up PR.
6. **Every PR should be production-grade: clean and elegant, no dead, duplicate, or redundant code.** Comments and docstrings only where genuinely non-obvious, and kept short and informational — no verbose explanations, reasonings, no restating what the code already says.
7. **Install dependencies when the work in front of you actually needs them, not upfront.** — this has already saved real time on this project.
8. **Test infrastructure is shared, not duplicated.** Reuse/extend existing fixtures and factories (e.g. `test_backends.py`'s `BACKEND_FACTORIES` conformance pattern) instead of copy-pasting setup per file; put anything more than one file needs in `tests/conftest.py`; parametrize near-identical cases instead of writing them out repeatedly. Write tests that catch real regressions, root causes, and edge cases (schema mismatches, race conditions between concurrent calls) — not exhaustive trivial coverage. Test code follows the same rule 6 bar: clean, elegant, no unnecessary lines.
9. **Keep documentation concise — verbosity compounds.** Applies to every doc in this repo: Lead with the fact and one line of *why*; point to code or another doc for detail instead of restating it. This matters most for the append-only logs (`decisions.md`, `experiments.md`, `sessions.md`) and `ARCHITECTURE.md`, but it applies everywhere. Also it is better if can write docs when finalize the all the things and it's ready to merge otherwise content can be duplicate or supersede each other — a bloated doc is harder for a human to skim and burns real context/tokens for every agent that reads it.
10. **When a decision is taken, move it out of `decisions_to_take.md`.** In the same PR, remove its entry there, append it to `decisions.md` as the next `DECISION-NN` (dated, with the reason), and update `specification.md` to match.

## Repo layout

```
src/vla_edge_manipulation/
  schema.py          the shared contract — read this first
  backends/
    base.py          RobotBackend interface
    mock.py          fake backend, no hardware/sim required
    sim.py           MuJoCo backend, SO-101
    real.py          (lands once hardware is available)
  controllers/       frozen scripted sim expert — consumes a backend, isn't one
  data/              stage 1: episode validation, Hub push
  training/          stage 2: lerobot-train recipe, checkpoint freeze
  policies/          policy interface + one implementation per precision level
  deploy/            stage 3: ONNX export, TensorRT engines, INT8 calibration
  evaluation/        stage 4: trial runner, resource logging, trial labels
  analysis/          stage 5: statistics and figures from trial logs
configs/              *.yaml.example templates; real *.yaml is gitignored
scripts/              thin entry points, per-stage subfolders; no logic
jetson/               Jetson rebuild notes (JetPack, power mode, tegrastats)
hardware/             physical cell documentation
artifacts/            gitignored stage-to-stage handover (datasets, checkpoints, engines, logs)
tests/                 schema validation + backend conformance tests
docs/
  specification.md     what the project studies and how
  roadmap.md           week-by-week plan
  ARCHITECTURE.md      current system design — living doc, edited in place as it evolves
  decisions.md         append-only decision log (DECISION-NN) — the dated *why* behind changes
  decisions_to_take.md open decisions in the order to resolve them; remove an entry once decided
  experiments.md       append-only checkpoint/training-run registry
  sessions.md          append-only dataset-recording session log
```

Stage folders hold a README until their first module lands; see `docs/ARCHITECTURE.md` for how they connect.

## Environment

Each contributor's machine may differ; don't assume a specific OS/GPU. What should stay consistent regardless of machine:
- A dedicated conda/virtualenv for this project. Install packages into it explicitly rather than relying on ambient detection, since a stray local venv can silently outrank the intended environment.
- `pip install -e ".[dev]"` (add `sim` once doing MuJoCo work) gets the project code, `ruff` (lint+format), `mypy`, and `pre-commit`; run `pre-commit install` once per clone. CI re-runs all of it plus `pytest tests/ -v` on every PR — must pass before merging.
- MuJoCo needs a headless rendering backend on a machine with no GPU/no display — `MUJOCO_GL=egl` (software EGL via Mesa) works without sudo or a GPU on Linux, including under WSL2.

## Naming conventions

| Artefact | Pattern | Example |
|---|---|---|
| Dataset | `so101_{task}_{source}_{version}_{n}ep` | `so101_pickcube_sim_v1_50ep` |
| Training run | `{policy}_{task}_{data}_{variant}` | `smolvla_pickcube_real_v1_bf16` |
| Checkpoint | `{run_name}@{step}` | `smolvla_pickcube_real_v1@14000` |
| Eval result | `{checkpoint}_{protocol}_{date}` | `smolvla_v1@14000_realeval20_20261110` |

## Where things actually stand

`docs/` is the source of truth for the current understanding of the project; read it before starting work, in this order:

1. `docs/specification.md` — what the project studies and how (objectives, ladder, protocol, metrics, what we adapt from existing work).
2. `docs/roadmap.md` — week-by-week plan to the IROS 2027 deadline, with gates.
3. `docs/decisions.md` — decisions taken (`DECISION-NN`, dated, most recent last).
4. `docs/decisions_to_take.md` — decisions still open, in resolution order; don't assume an answer to any of them.
5. `docs/ARCHITECTURE.md` — current system design and folder responsibilities.
6. `docs/experiments.md` / `docs/sessions.md` — what has actually been run and recorded.

Then open PRs/issues on `EdgeVLA-FYP/vla-edge-manipulation`. This file deliberately doesn't say "we are on Phase N"; the docs above are where that lives.
