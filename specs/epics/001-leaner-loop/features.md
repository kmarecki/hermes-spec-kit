# Features: A leaner feature loop

**Epic**: epic.md · **Plan**: plan.md · **Order**: #6 → #1 → #2 → #3 → #7 → #4 → #8 → #9 *(row numbers are ids and do not change; #5 is dropped)*

> Stage E3 — the epic's "tasks" are features. One row per single-spec feature, ordered; every
> EAC covered by ≥ 1 feature. Rows are added before a spec exists; `spec-kit-specify` fills the
> spec dir, the feature close sets Status. Size here is the plan's guess — the spec's `**Size**:`
> is the size. PR, health and ADRs are in the feature's own close; progress is derived
> (`mcp_spec_kit_project_status` → `epics`).

| # | Feature | Priority | Spec dir | Size (guess) | Depends on | Modules | EACs | Status | Note |
|---|---------|----------|----------|--------------|------------|---------|------|--------|------|
| 1 | Review loop — a final-review finding is confirmed or unconfirmed; in a later round an unconfirmed finding outside the fix commits is not raised; unconfirmed MEDIUM findings are offered for deferral, unconfirmed CRITICAL, HIGH or security ones never (ED-009); a fix searches for siblings. Raises the skill-set size limit (ED-001) | must | — | M | #6 | skills, process-rules, artifacts, workflow-state, integrity | EAC-001, EAC-002, EAC-003, EAC-019, EAC-011 | planned | Points at the existing delta-round and fix-batch rules; restates neither |
| 2 | Fix in one step — a bug's entry, plan reference, task and fix in one commit, by a project setting the constitution proposes; every fix shows its own test failing first (ED-010) | must | — | S | #1 | skills, process-rules, settings, integrity | EAC-004, EAC-011, EAC-013 | planned | Its per-fix failing run and #7's per-feature rule change the same check; #7's plan reads what #2 built (review round 2, F13). Size guess questioned in round 2 (F9) |
| 3 | Case list — a case list per criterion in the plan from the fixed checklist (ED-005), lint for a case no test task names, a fresh test author in the profile template | must | — | M | #2 | skills, process-rules, artifacts, settings, integrity | EAC-005, EAC-007, EAC-011, EAC-013 | planned | Split in review round 1 (F4); the rest is #7 |
| 4 | Evidence capture — a script writes an evidence file from a command: result, commit, start time, the oracle of a pipeline result and a summary inside the size limit | must | — | M | #7 | skills, process-rules, integrity, distribution | EAC-009, EAC-011 | planned | Split in review round 1 (F4); the rest is #8 |
| 5 | Project defaults — the constitution proposes lanes, a formatter as a blocking phase check and pipeline results, and the new settings of #2 to #4, where the repository shows they apply | must | — | S | #4 | skills, process-rules, settings | EAC-013, EAC-011 | dropped | Review round 1: the constitution already proposes a test author, a formatter check and lanes; each new setting's proposal is folded into #2, #3 and #8. The owner, 2026-12-17: "yes apply all" |
| 6 | Loop report — a read-only server tool (ED-012) that reports, per closed feature and in total, rounds, bugs, commits by kind, test, product and paperwork lines, and active time per stage, each figure with its source; the close writes commit counts by kind into its facts (EAC-021) | must | — | S | — | skills, workflow-state, portfolio | EAC-014, EAC-021, EAC-011 | planned | Review round 3: the sources per figure, the line counter, the close facts (the owner, 2026-12-18: "yes add it to #6"). Also counts declared against measured size, for #9 (review round 2, F3). First in order (F9): the baseline. Demo: the report on this repository's two closed features |
| 7 | Failing run and test rules — one failing run per feature where one is asked today (ED-004), test-writing rules the final review checks, a phase done by its criteria, phases of one or two tasks merged | must | — | M | #3 | skills, process-rules, integrity | EAC-006, EAC-015, EAC-020, EAC-011 | planned | From the split of #3 |
| 8 | Background checks — the check timing `background`, its own running state with a time limit (ED-011), staleness by commit and paths, the running state in the check reader, the verdict waits for running checks | must | — | M | #4 | skills, process-rules, settings, workflow-state, integrity | EAC-008, EAC-011, EAC-013 | planned | From the split of #4. `[SEAM]`: a detached run under both runtimes. This repository has no `checks:` block; the feature's own tests are the proof |
| 9 | Measured ceremony — owner confirmations without a review round; the size the diff shows drives the stages after implement; a shorter list of required artifacts and shorter templates for size S; review depth by risk (ED-014) | must | — | M | #1, #7, #8 | skills, process-rules, artifacts, settings, workflow-state, integrity | EAC-012, EAC-013, EAC-016, EAC-017, EAC-018, EAC-011 | planned | Added in review round 1 at the owner's word. The trial feature of EAC-012. **Not to be specified before the owner rules on review round 2** (F2 to F5, F9): the size and review-depth parts are open |

> `could` rows are below the cut line: dropped first when the epic runs past its appetite, with the owner's words.
> This epic has none: the owner, 2026-12-17: "i want all 6 in epic", then "yes apply all" to review round 1 (eight rows). If it must stop early, the plan names #9, then #8.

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
| EAC-006 | #7 | |
| EAC-007 | #3 | |
| EAC-008 | #8 | |
| EAC-009 | #4 | |
| EAC-010 | withdrawn (review round 1, F8) | |
| EAC-011 | every row | |
| EAC-012 | #9 | |
| EAC-013 | #2, #3, #8, #9 | |
| EAC-014 | #6 | |
| EAC-015 | #7 | |
| EAC-016 | #9 | |
| EAC-017 | #9 | |
| EAC-018 | #9 | |
| EAC-019 | #1 | |
| EAC-020 | #7 | |
| EAC-021 | #6 | |
