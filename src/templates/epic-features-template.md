# Features: [EPIC NAME]

**Epic**: epic.md · **Plan**: plan.md · **Order**: [#1 → #2 → (#3 ∥ #4) → …]

> Stage E3 — the epic's "tasks" are features. One row per single-spec feature, ordered; every
> EAC covered by ≥ 1 feature. Rows are added before a spec exists; `spec-kit-specify` fills the
> spec dir, the feature close sets Status. Size here is the plan's guess — the spec's `**Size**:`
> is the size. PR, health and ADRs are in the feature's own close; progress is derived
> (`mcp_spec_kit_project_status` → `epics`).

| # | Feature | Priority | Spec dir | Size (guess) | Depends on | Modules | EACs | Status | Note |
|---|---------|----------|----------|--------------|------------|---------|------|--------|------|
| 1 | [short name — one sentence of intent; the thinnest slice that runs end to end and can be shown] | must | — | M? | — | [reader] | EAC-001 | planned | |
| 2 | | must / could | — | | #1 | | | planned | |

> `could` rows are below the cut line: dropped first when the epic runs past its appetite, with the owner's words.

*`compliance: baseline`*: add a **Security** column after EACs — the level each row is expected to carry (none / low / medium / high).

**Status values**: planned · specified · implementing · closed · dropped (reason in Note)

## Follow-ups

Findings a feature's final review deferred. Written by each feature close; the epic cannot close
while a Target is empty.

| ID | From feature | Finding (its Q id in that feature's review-final.md — not restated) | Target (row # / new row / dropped — who said so) |
|----|--------------|---------|---------------------------------------------------|
| FU-001 | [NNN-feature] | [Q2] | [row # / dropped — …] |

## EAC coverage

| EAC | Features | Verified by (filled at epic close) |
|-----|----------|------------------------------------|
| EAC-001 | #1, #2 | |
