# Features: A leaner feature loop

**Epic**: epic.md · **Plan**: plan.md · **Order**: #1 → #2 → #3 → #4 → (#5 ∥ #6)

> Stage E3 — the epic's "tasks" are features. One row per single-spec feature, ordered; every
> EAC covered by ≥ 1 feature. Rows are added before a spec exists; `spec-kit-specify` fills the
> spec dir, the feature close sets Status. Size here is the plan's guess — the spec's `**Size**:`
> is the size. PR, health and ADRs are in the feature's own close; progress is derived
> (`mcp_spec_kit_project_status` → `epics`).

| # | Feature | Priority | Spec dir | Size (guess) | Depends on | Modules | EACs | Status | Note |
|---|---------|----------|----------|--------------|------------|---------|------|--------|------|
| 1 | Review loop — a final-review finding is confirmed or unconfirmed; a later round reads only the fix batch; unconfirmed findings are offered for deferral. Raises the skill-set size limit (ED-001) | must | — | M | — | skills, process-rules, artifacts, workflow-state, integrity | EAC-001, EAC-002, EAC-003, EAC-010, EAC-011 | planned | Demo: one review round with both classes, and the next actions it produces |
| 2 | Fix in one step — a fix that has a failing test is recorded and committed with its code in one commit, by a project setting; review and acceptance records ride fewer commits | must | — | M | #1 | skills, process-rules, settings, workflow-state | EAC-004, EAC-011 | planned | |
| 3 | Tests from cases — a case list per criterion in the plan, lint for an uncovered case, a fresh test author proposed, one failing run per feature at every level, test-writing rules, phase done by criteria | must | — | M | #2 | skills, process-rules, artifacts, settings, integrity | EAC-005, EAC-006, EAC-007, EAC-011 | planned | Phases of one or two tasks are merged by the same tasks rule |
| 4 | Evidence capture and background checks — a script writes an evidence file from a command; the check timing `background`; staleness by commit and paths; the review round is the only copy of the reviewer's report | must | — | M | #3 | skills, process-rules, settings, workflow-state, integrity, distribution | EAC-008, EAC-009, EAC-011, EAC-012 | planned | The trial feature of EAC-012; needs #1 to #3 installed, at the owner's word. `[SEAM]`: a detached run under both runtimes |
| 5 | Project defaults — the constitution proposes lanes, a formatter as a blocking phase check and pipeline results, and the new settings of #2 to #4, where the repository shows they apply | must | — | S | #4 | skills, process-rules, settings | EAC-013, EAC-011 | planned | |
| 6 | Loop report — a script that prints, per closed feature and in total, rounds, bugs, commits by kind, test and product lines, and active time per stage | must | — | S | — | distribution | EAC-014 | planned | Can start any time; last in order because it measures the others |

> `could` rows are below the cut line: dropped first when the epic runs past its appetite, with the owner's words.
> This epic has none: the owner, 2026-12-17: "i want all 6 in epic". If it must stop early, the plan names #6, then #5.

**Status values**: planned · specified · implementing · closed · dropped (reason in Note)

## Follow-ups

Findings a feature's final review deferred. Written by each feature close; the epic cannot close
while a Target is empty.

| ID | From feature | Finding (its Q id in that feature's review-final.md — not restated) | Target (row # / new row / dropped — who said so) |
|----|--------------|---------|---------------------------------------------------|

## EAC coverage

| EAC | Features | Verified by (filled at epic close) |
|-----|----------|------------------------------------|
| EAC-001 | #1 | |
| EAC-002 | #1 | |
| EAC-003 | #1 | |
| EAC-004 | #2 | |
| EAC-005 | #3 | |
| EAC-006 | #3 | |
| EAC-007 | #3 | |
| EAC-008 | #4 | |
| EAC-009 | #4 | |
| EAC-010 | #1 (and every later feature keeps it) | |
| EAC-011 | #1, #2, #3, #4, #5 | |
| EAC-012 | #4 | |
| EAC-013 | #5 | |
| EAC-014 | #6 | |
