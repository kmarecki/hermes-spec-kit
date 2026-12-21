# Features: A leaner feature loop

**Epic**: epic.md · **Plan**: plan.md · **Order**: #6 → #4 → #2 → #7 → #9 → #1 → #3 *(row numbers are ids and do not change; #5 and #8 are dropped; order ruled by the owner, 2026-12-18)*

> Stage E3 — the epic's "tasks" are features. One row per single-spec feature, ordered; every
> EAC covered by ≥ 1 feature. Rows are added before a spec exists; `spec-kit-specify` fills the
> spec dir, the feature close sets Status. Size here is the plan's guess — the spec's `**Size**:`
> is the size. PR, health and ADRs are in the feature's own close; progress is derived
> (`mcp_spec_kit_project_status` → `epics`).

| # | Feature | Priority | Spec dir | Size (guess) | Depends on | Modules | EACs | Status | Note |
|---|---------|----------|----------|--------------|------------|---------|------|--------|------|
| 1 | Review loop — a final-review finding is confirmed or unconfirmed; in a later round an unconfirmed finding outside the fix commits is not raised; unconfirmed MEDIUM findings are offered for deferral, unconfirmed CRITICAL, HIGH or security ones never (ED-009); a fix searches for siblings. | must | — | M | #9 | skills, process-rules, artifacts, workflow-state, integrity | EAC-001, EAC-002, EAC-003, EAC-019, EAC-011 | planned | After the certain rows (the owner, 2026-12-18); the limit raise moved to #6. Points at the existing delta-round and fix-batch rules; restates neither |
| 2 | Fix in one step — a bug's entry, plan reference, task and fix in one commit, by a project setting the constitution proposes; every fix shows its own test failing first (ED-010); a review or acceptance record needs no commit of its own | must | 005-fix-in-one-step | S | #4 | skills, process-rules, settings, integrity | EAC-004, EAC-023, EAC-011, EAC-013 | specified | "Records ride fewer commits" put back (the owner, 2026-12-18). Its per-fix failing run and #7's per-feature rule change the same check; #7's plan reads what #2 built (review round 2, F13). Size guess questioned in round 2 (F9) |
| 3 | Case list — a case list per criterion in the plan from the fixed checklist (ED-005), lint for a case no test task names, a fresh test author in the profile template | must | — | M | #1 | skills, process-rules, artifacts, settings, integrity | EAC-005, EAC-007, EAC-011, EAC-013 | planned | Last in order, so the trial of EAC-012. Split in review round 1 (F4); the rest is #7 |
| 4 | Evidence capture — a script writes an evidence file from a command: result, commit, start time, ~~the oracle of a pipeline result~~ *(struck for #4 — the owner, 2026-12-20: "yes drop it and apply all fixes", 004 D-004)* and a summary inside the size limit; the review round is the only copy of the reviewer's report | must | 004-evidence-capture | M | #6 | skills, process-rules, integrity, distribution | EAC-009, EAC-022, EAC-011 | closed | "The round is the only copy" put back (the owner, 2026-12-18). Split in review round 1 (F4); the rest was #8, now dropped |
| 5 | Project defaults — the constitution proposes lanes, a formatter as a blocking phase check and pipeline results, and the new settings of #2 to #4, where the repository shows they apply | must | — | S | #4 | skills, process-rules, settings | EAC-013, EAC-011 | dropped | Review round 1: the constitution already proposes a test author, a formatter check and lanes; each new setting's proposal is folded into #2, #3 and #8. The owner, 2026-12-17: "yes apply all" |
| 6 | Loop report — a read-only server tool (ED-012) that reports, per closed feature and in total, rounds, bugs, commits by kind, test, product and paperwork lines, and active time per stage, each figure with its source; the close writes commit counts by kind into its facts (EAC-021) | must | 003-loop-report | S | — | skills, workflow-state, portfolio | EAC-014, EAC-021, EAC-011 | closed | Review round 3: the sources per figure, the line counter, the close facts (the owner, 2026-12-18: "yes add it to #6"). Raises the skill-set size limit (ED-001), moved from #1. Also counts declared against measured size, as a report figure only: the rule that would have used it is dropped. First in order (F9): the baseline. Demo: the report on this repository's two closed features |
| 7 | Failing run and test rules — one failing run per feature where one is asked today (ED-004), test-writing rules the final review checks, a phase done by its criteria, phases of one or two tasks merged | must | — | M | #2 | skills, process-rules, integrity | EAC-006, EAC-015, EAC-020, EAC-011 | planned | From the split of #3 |
| 8 | Background checks — the check timing `background`, its own running state with a time limit (ED-011), staleness by commit and paths, the running state in the check reader, the verdict waits for running checks | must | — | M | #4 | skills, process-rules, settings, workflow-state, integrity | EAC-008, EAC-011, EAC-013 | dropped | the owner, 2026-12-18: "drop 8 and 10" — it saves waiting time only, never tokens, and the verdict would wait for the check anyway. From the split of #4. `[SEAM]`: a detached run under both runtimes. This repository has no `checks:` block; the feature's own tests are the proof |
| 9 | Measured ceremony — owner confirmations without a review round; a shorter list of required artifacts and shorter templates for size S *(the measured size and review depth by risk are dropped — the owner, 2026-12-18)* | must | — | M | #7 | skills, process-rules, artifacts, settings, workflow-state, integrity | EAC-016, EAC-018, EAC-011 | planned | Added in review round 1 at the owner's word. No longer held: the open parts are dropped. The trial of EAC-012 moved to the last row built, #3 |

> `could` rows are below the cut line: dropped first when the epic runs past its appetite, with the owner's words.
> This epic has none: the owner, 2026-12-17: "i want all 6 in epic", then "yes apply all" to review round 1 (eight rows). If it must stop early, the plan names #9, then #8. Since the owner, 2026-12-18: seven rows; the certain rows #6, #4, #2, #7, #9 are built first, so an early stop drops #3, then #1.

**Status values**: planned · specified · implementing · closed · dropped (reason in Note)

## Follow-ups

Findings a feature's final review deferred. Written by each feature close; the epic cannot close
while a Target is empty.

| ID | From feature | Finding (its Q id in that feature's review-final.md — not restated) | Target (row # / new row / dropped — who said so) |
|----|--------------|---------|---------------------------------------------------|
| FU-001 | 003-loop-report | Q5 | |
| FU-002 | 003-loop-report | D-011 — not a review finding: the review procedure (`references/skills/spec-kit-review.md`, Commit) says a documentation commit keeps a round valid; the server does so only when `lanes` is set | |
| FU-003 | 004-evidence-capture | Q6 | |
| FU-004 | 004-evidence-capture | Q7 | |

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
| EAC-008 | withdrawn with row #8 | |
| EAC-009 | #4 | |
| EAC-010 | withdrawn (review round 1, F8) | |
| EAC-011 | every row | |
| EAC-012 | #3 (the last row built) | |
| EAC-013 | #2, #3 | |
| EAC-014 | #6 | |
| EAC-015 | #7 | |
| EAC-016 | #9 | |
| EAC-017 | withdrawn (the measured-size rule dropped) | |
| EAC-018 | #9 | |
| EAC-019 | #1 | |
| EAC-020 | #7 | |
| EAC-021 | #6 | |
| EAC-022 | #4 | |
| EAC-023 | #2 | |
