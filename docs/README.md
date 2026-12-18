# Docs map

One home per fact. Link to it; never copy it.

```mermaid
flowchart LR
    E["Evidence<br/>experiments.md · sessions.md<br/>specification.md §10–11"] --> Q["decisions_to_take.md<br/>open + proposed"]
    R["research_directions.md<br/>candidate directions"] --> Q
    Q -- team confirms --> D["decisions.md<br/>append-only log"]
    D --> S["specification.md"]
    D --> A["ARCHITECTURE.md"]
    Q --> P["roadmap.md<br/>tentative plan + gates"]
    P -- gate result --> E
```

## Where does it go?

| I have… | Write it in |
|---|---|
| A number we measured | `experiments.md` (one entry; raw output under `docs/results/`) |
| A recording session | `sessions.md` |
| A paper's claim or protocol | `specification.md` §10 (option) and §11 (reference) |
| A new open question, or a lean on one | `decisions_to_take.md` |
| A decision the team confirmed | `decisions.md`, then delete it from `decisions_to_take.md` |
| A candidate research direction | `research_directions.md` |
| A built component or interface | `ARCHITECTURE.md` (current state only, no history) |
| A plan or a gate result | `roadmap.md` |

## Decision lifecycle

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Proposed: lean written, with evidence
    Proposed --> Provisional: team agrees to proceed
    Provisional --> Confirmed: evidence in, no revisit trigger left
    Provisional --> Open: a revisit-if trigger fired
    Confirmed --> Superseded: new entry in decisions.md
```

- **Open:** options known, no lean.
- **Proposed:** a lean exists. Nobody has agreed to it.
- **Provisional:** the team agreed to work on it. It lists its *revisit-if* triggers.
- **Confirmed:** evidence is in. It changes only by a new entry that supersedes it.
- Only the team moves a decision to Provisional or Confirmed. Agents propose; they never decide.

## Evidence labels

| Label | Meaning |
|---|---|
| **M** | Measured by us. Reproducible, with commit, script and raw output |
| **L** | Reported in a paper or repo. Not reproduced by us |
| **?** | Reasoning or a guess. Allowed in a Proposed lean, never enough for Provisional |

## Writing rules (for people and agents)

- Lead with the fact, then one line of *why*. A table beats a paragraph.
- A diagram only when it replaces 10+ lines of prose; at most ~8 nodes.
- Living docs (`ARCHITECTURE.md`, `roadmap.md`, `research_directions.md`) hold the current picture only. History goes in the logs.
- Logs are append-only: supersede, don't edit. Dates are absolute (`2026-12-18`).
- Write a doc when its content is settled, so nothing is written twice and later superseded.
- Every Proposed or Provisional entry carries: evidence label, *revisit if*, and the gate that produces the missing evidence.
