# Epic review: A leaner feature loop

> One `## Round N` per run, appended. Stage E3.5 (before the first feature is specified) and
> E6 (at close). Verdict gates the next stage.

## Round 1 — 2026-12-17 — E3.5 pre-build — review:claude-opus-5-5 (fresh context: yes)

**Verdict**: GO-WITH-CHANGES

> The epic was written by claude-fable-5-2. The reviewer was a separate sub-agent on another model,
> read-only. The author checked the cited lines against the source before triage; every one held.
> The owner approved the changes on 2026-12-17: "yes apply all and record the review round".

### 1. Coverage and scope
EAC → features: 14/14 covered · features without an EAC: none, but five items inside rows had no
criterion ("records ride fewer commits" in #2; "test-writing rules", "phase done by criteria" and
"small phases merged" in #3; "the review round is the only copy" in #4) ·
non-goals respected: yes · size realism: feature 002 was declared M at about 15 files and changed 36
outside `specs/` in four final-review rounds; against it #1 is M or more, #3 and #4 are L, and #5 is
mostly done already (`src/references/skills/spec-kit-constitution.md:293-302`, `src/references/rigor.md:91`).

### 2. Fit and rules
- **plan.md, Current state, wrong:** "nothing records what a round read" — each round carries its
  reviewed commit, and `src/references/skills/spec-kit-review.md:144` already defines a later round as
  the commits since it. "The bugfix chain is plan, tasks, implement" — true only for `bugs.md`; under
  `premerge_findings: tasks` a finding is a fix task in one batch (`spec-kit-review.md:151-156`).
- **ED-004 against ED-007 and `AGENTS.md` principle 6:** one failing run at every level adds a run at
  P1 and contradicts test-after (`src/references/rigor.md:58`, `:121-123`).
- **EAC-008 against ADR 0011:** a check listed in `waiting` would trigger the stop answer.
- **EAC-002:** "any severity" against "LOW → do not report" (`spec-kit-review.md:63`).
- **EAC-001:** the reviewer is read-only on source; a failing test as reproduction has no place defined.
- **"Only the owner defers, in quoted words":** not checkable today; lint accepts the bare word.
- **EAC-009:** the command's whole output breaks the 20,000-byte evidence limit (`speckit/lint.py:96`).
- **EAC-010, EAC-012:** cannot fail as written.

### 3. Sequencing and risk
First feature delivers something testable and demo-able: yes · hidden dependency: new finding columns
shift the cells the fix-commit check reads (`speckit/lint.py:626-627`) · migration: "rounds dated after
the install" needs a date the stateless server does not have · the trial of EAC-012 ran before #4 to #6
were installed, and this repository has no `checks:` block to exercise a background check · #6, the only
measurement, was last and first to be dropped.

### 4. Devil's advocate *(separate sub-agent, another model)*

| # | Objection (concrete) | Answer | Outcome |
|---|----------------------|--------|---------|
| O1 | Most of the mechanism exists already (delta rounds, one fix batch, the acceptance round after the review, the cap, the test-author question, lanes, formatter checks), and the measured features mostly predate those settings. About 80%: the report first, #1 reduced to the evidence class, #5 and #2 dropped or folded | True for #1, #2 and #5. The owner keeps every row: where a rule exists the row shrinks to its new part and points at the rule | accepted → #1 and #2 narrowed, #5 folded, a cross-feature rule added; the report is first but not a gate (the owner) |
| O2 | Pre-mortem: #3 and #4 were really L and took four rounds each; the trial "stated why not"; the report was dropped first, so nobody could say whether the epic worked | Agreed | accepted → #3 and #4 split, #6 first, EAC-012 without its escape |
| O3 | Gaming: (a) a defect labelled unconfirmed is deferred by default; (b) a one-commit fix ships a test that never failed, since the failing-run check is per feature; (c) a dead background run holds the gate for good | Agreed on all three | accepted → ED-009, ED-010, ED-011 |
| O4 | The riskiest assumption: narrower later rounds miss nothing. Counted only at HIGH. And a confirmed MEDIUM now blocks, so rounds could rise | Not answerable from the existing data | deferred → measured by #6 on the first features; a plan risk |
| O5 | A shell report would parse rounds, bugs and tasks a second time | Agreed | accepted → ED-012: a read-only server tool |

### 5. Findings
| ID | Severity | Where | Finding | Fix |
|----|----------|-------|---------|-----|
| F1 | HIGH | epic EAC-002, ED-002 | An unconfirmed finding is deferred by default whatever its severity; the label cannot be checked | applied — ED-009, EAC-002, a cross-feature rule |
| F2 | HIGH | ED-004, EAC-004 | A fix's test is never shown failing; the rule adds a run at P1 and breaks test-after | applied — ED-010; ED-004 narrowed to P2 and P3; EAC-004, EAC-006 |
| F3 | HIGH | plan, Current state | Two statements wrong | applied — both corrected with their sources; #1 and #2 narrowed |
| F4 | HIGH | features #1, #3, #4 | Undersized against feature 002 | applied — #3 split into #3 and #7, #4 into #4 and #8; #2 is S |
| F5 | MEDIUM | EAC-008, ADR 0011 | `waiting` triggers the stop answer; a running file never expires | applied — ED-011 |
| F6 | MEDIUM | plan, Migration | No install date exists | applied — ED-013 |
| F7 | MEDIUM | EAC-009 | Breaks the evidence size limit | applied — EAC-009: a summary inside the limit |
| F8 | MEDIUM | EAC-010, EAC-012 | Not real measures | applied — EAC-010 withdrawn; EAC-012 has no escape and its trial is the last row |
| F9 | MEDIUM | features, Order | The report is last and dropped first | applied — #6 first |
| F10 | LOW | EAC-001 | Where a reproduction lives; LOW is not reported | applied in part — EAC-002 says "any reported severity"; where the reproduction lives is left to #1's plan |
| F11 | LOW | `speckit/lint.py:626` | New columns shift cell positions | applied — the seam row places them before the task column |

### 6. Outcome
Changes applied to epic.md / plan.md / features.md:
- **epic.md** — scope reworded for the review loop and the fix paperwork; EAC-002, 003, 004, 006, 009, 012, 013, 014 reworded; EAC-010 withdrawn; EAC-015 to EAC-018 added; three cross-feature rules added; appetite eight features.
- **plan.md** — Current state corrected; seams re-owned; ED-004 narrowed; ED-009 to ED-014 added; sequencing and migration rewritten in place; two risks added.
- **features.md** — order #6 → #1 → #2 → #3 → #7 → #4 → #8 → #9; #5 dropped; #7, #8, #9 added.
- **Added by the owner during the triage, not by the reviewer:** row #9, measured ceremony ("ceremony effortt shoudl correspond to actual implementation size"). The lint warning on a paperwork ratio first proposed with it was withdrawn at the owner's objection that a warning after the artifacts exist saves nothing; the ratio stays in the report only.
- **Left out of the rows:** "the review round is the only copy of the reviewer's report" and "records ride fewer commits" had no criterion and are not in any row now.

Open rulings for the owner: none.
Not verified by the reviewer: the consumer project's figures in epic.md `## Evidence`; how a detached run behaves under Hermes.

## Round 2 — 2026-12-18 — E3.5 pre-build — review:claude-opus-5-5 (fresh context: yes)

**Verdict**: GO-WITH-CHANGES

> The delta since round 1 only (`147913f..56ee704`): row #9, the splits into #7 and #8, ED-009 to
> ED-014, the fold of #5, the new order. A separate read-only sub-agent on another model. The author
> checked the cited lines before triage; those checked held (`speckit/settings.py:124-126`, `:190`,
> `speckit/review.py:149-166`, `src/references/sizing.md:14-24`, `:53-54`, `src/references/rigor.md:58`, `:92`,
> feature 002 rounds 3 and 4). Rows #6, #1, #2, #3, #7, #4 and #8 may proceed. **Row #9 is not to be
> specified before the owner rules** on the items listed at the end.

### 1. Coverage and scope
EAC → features: 19/19 live criteria covered after this round · items without a criterion: "a fix
searches for siblings", "phase done by criteria, small phases merged" (now EAC-019, EAC-020) ·
EAC-018 could not fail (no list named) · the fold of #5 lost nothing: the constitution already proposes
pipeline results (`src/references/skills/spec-kit-constitution.md:249`), lanes, a test author and checks ·
size realism: #9 carries four mechanisms and reads as L; #2 and #6 read as M.

### 2. Fit and rules
- **EAC-008 against ED-011:** "shows as waiting" against "outside the `waiting` list".
- **ED-014 against ADR 0005 and `sizing.md:53-54`:** the process level comes from the declared size
  (`speckit/settings.py:124-126`) and many checks read it; a size switched after implement would ask
  for failing runs that can no longer be taken, or drop the approval that regulated asks for at size L
  (`speckit/review.py:149-153`). "No downgrade once higher-tier artifacts exist."
- **"The size the diff shows" is undefined:** of the seven signals of `sizing.md:14-24` only the file
  count can be read from git. By file count feature 002 (36 files) measures L, so the rule as written
  would raise its ceremony.
- **The non-goal "what the first final-review round reads" against EAC-017**, which implies a reduced
  first round; and plan.md's flow step against ED-014 ("follows the size" against "follows risk").
- **"A path the project marks as risky"** is the existing `trigger_paths`, unset below regulated
  (`speckit/settings.py:190`). #9 was not a setting (ED-007, EAC-013).
- **EAC-016:** most of it exists — the `Confirm at` rows are parsed and an owner round on the same
  commit does not count toward the cap. Feature 002 spent one such round, not two.
- **ED-009 against EAC-003:** a held finding on round-1 code could be neither read again nor deferred.
- **ED-010:** adds a run at P1 and under test-after, the objection accepted in round 1 for ED-004.
- **ED-011:** the time limit makes a derived state depend on the clock (ADR 0001, ADR 0011).

### 3. Sequencing and risk
#2 and #7 both change the failing-run check, #2 first · #9 depends on #1 and #7, not only #8 ·
"stop early: #9 first" would drop the only trial · #9 as the trial measures #1 to #8, not itself.

### 4. Devil's advocate *(separate sub-agent, another model)*

| # | Objection (concrete) | Answer | Outcome |
|---|----------------------|--------|---------|
| O1 | #9 is another epic: it reopens ADR 0005, was added in triage and is the largest row and the trial. Most of the value: keep the declared size, warn when the diff exceeds the tier, ship only the confirmations | The confirmations and the shorter list stand without the size change | open → the owner (ruling 1) |
| O2 | The implementer gains from a small diff: work moved to follow-ups, documents committed after the measure | True if a measured size may lower ceremony | open → the owner (ruling 1) |
| O3 | Nothing has to be marked risky: `trigger_paths` is unset at standard | Agreed | accepted in part → EAC-017 and ED-014 name `trigger_paths`; the default is open (ruling 2) |
| O4 | The data may argue the other way: by file count 002 is L, and 15 of the 30 measured features are L | Not measured | accepted → #6 counts declared against measured size before #9 is specified |
| O5 | A confirmation without a round has one reader fewer | The gate reads the same rows; `Approved-by` stays in a round | accepted → EAC-016 scoped |

### 5. Findings
| ID | Severity | Where | Finding | Fix |
|----|----------|-------|---------|-----|
| F1 | HIGH | EAC-008, ED-011 | Contradiction on `waiting` | applied — EAC-008 and the cross-feature rule reworded |
| F2 | HIGH | ED-014, #9 | A size switched after implement breaks the process level both ways; ADR 0005 | open — the owner (ruling 1); ED-014 and EAC-017 marked open |
| F3 | HIGH | EAC-017 | The measure is undefined; by file count it raises ceremony | open — the owner (ruling 1); #6 counts declared against measured |
| F4 | HIGH | epic non-goal, EAC-017, plan flow | Review depth against the non-goal | open — the owner (ruling 2) |
| F5 | HIGH | EAC-017, ED-007 | `trigger_paths` is the key; #9 was not a setting | applied — ED-007, EAC-013 and row #9 name it; the default at standard is open (ruling 2) |
| F6 | MEDIUM | plan Current state, EAC-016 | One round, not two; most exists | applied — both lines corrected, EAC-016 scoped |
| F7 | MEDIUM | ED-009, EAC-003 | A held finding cannot be read again | applied — carried over by id |
| F8 | MEDIUM | ED-010, EAC-004, EAC-006 | Adds a run at P1; asks more passing runs than today | applied — P2 and P3 only; "the passing runs its level asks for today" |
| F9 | MEDIUM | features, size guesses | #9 is L, #2 and #6 are M | open — the owner (ruling 3); noted on #2 and #9 |
| F10 | MEDIUM | EAC-018 | Cannot fail | applied — the list lives in `sizing.md`; regulated keeps the change record |
| F11 | MEDIUM | ED-011 | Clock-dependent state | open — the owner (ruling 4); noted in ED-011 |
| F12 | MEDIUM | plan sequencing, EAC-012 | The trial is dropped first; which rounds count | applied — the last row built is the trial; rounds that reviewed code |
| F13 | LOW | features | Hidden dependencies | applied — #9 depends on #1, #7, #8; a note on #2 |
| F14 | LOW | epic scope, plan rollout | Stale text; items without a criterion | applied — lines patched; EAC-019, EAC-020 |
| F15 | LOW | ED-009 | "Security" is the reviewer's own label | applied — the category or a place under `trigger_paths` security |

### 6. Outcome
Changes applied to epic.md / plan.md / features.md:
- **epic.md** — scope lines corrected; EAC-003, 004, 006, 008, 012, 016, 018 reworded; EAC-017 marked open; EAC-019 and EAC-020 added; two cross-feature rules reworded.
- **plan.md** — Current state and the confirmation seam corrected; ED-009, ED-010, ED-011 amended; ED-014 marked open; ED-007 names #9; sequencing and rollout patched.
- **features.md** — #9 depends on #1, #7, #8 and is held; notes on #2 and #6; coverage rows for EAC-013, 019, 020.

Open rulings for the owner:
1. **The measured size (F2, F3, O1, O2).** Split #9 into the confirmations (EAC-016), the shorter size S list (EAC-018) and the measured size (EAC-017), and hold the last until #6 has counted declared against measured size — or keep #9 whole and define the measure in its plan.
2. **Review depth by risk (F4, F5).** Drop it from #9, or lift the non-goal on the first round; and whether `trigger_paths` is proposed at standard.
3. **Sizes (F9).** #2 and #6 as M; #9 as L against "size ≤ M".
4. **The time limit (F11).** Accept a state that depends on the clock, recorded in an ADR, or find another expiry.

Not verified by the reviewer: the consumer project's figures; how a detached run behaves under Hermes; no test suite was run by the reviewer.

## Round 3 — 2026-12-18 — E3.5 pre-build — findings supplied by the owner (source not named); verified by claude-fable-5-2

**Verdict**: GO-WITH-CHANGES

> Eight findings on rows #6, #4 and #8, pasted by the owner on 2026-12-18. The author checked every
> cited line; all held (`speckit/gitstate.py:54-78`, `speckit/review.py:294-321`, `speckit/lint.py:96-133`,
> `src/references/history-tracking.md:14-15`, `src/scripts/spec-kit-log.sh:1-23`; no `--numstat` in the
> server). Two premises were checked apart: the consumer project's base branch is squash-merged
> (193 of its last 200 commits have one parent) — the author's first answer doubted it and was wrong;
> and `cold_evidence` proposes only result files and images, never text logs (H6, half right).
> The owner, 2026-12-18: "yes add it to #6 and apply all as round 3".

### 5. Findings
| ID | Severity | Where | Finding | Fix |
|----|----------|-------|---------|-----|
| H1 | HIGH | #6, EAC-014 | Commits by kind and time per stage do not survive a squash merge; a timeline exists only where a history or change record was kept | applied — EAC-014 names the source of each figure and lists a feature without one; EAC-021: the close writes commit counts by kind into its facts |
| H2 | HIGH | ED-011 | `_stale_since` works on lanes and knows no `paths=`; the reference is the run's start commit | applied — ED-011 names `_matching` (the error was the author's, in round 2) |
| H3 | HIGH | #8, EAC-008 | An evidence file written at launch is read as unreadable and blocks the gate with a false message | applied — a seam row for the check reader; EAC-008 |
| H4 | HIGH | #8 | A background check that fails after the review costs a delta round and an acceptance round | applied — a round's verdict waits for running checks; a plan risk |
| H5 | MEDIUM | ED-006, epic Security | The scripts are bash, not POSIX shell; a detached run must fix the project root | applied — ED-006; the Security row corrected |
| H6 | MEDIUM | #6 | The feature folder shrinks at close (result files, images, archived rounds) | applied — ED-012: lines are counted from commits. The ratio budget the finding mentions was withdrawn in round 1 |
| H7 | MEDIUM | plan risk, #4 | A result fetched from a pipeline cannot be told from a local run | applied — the evidence form names the oracle `ci:<run-id>` |
| H8 | LOW | #6, EAC-017 | The server has no line counter | applied — #6 adds it (ED-012), #9 reuses it |

### 6. Outcome
Changes applied to epic.md / plan.md / features.md:
- **epic.md** — EAC-008 and EAC-014 extended; EAC-021 added; the Security row, one assumption and the note under `## Evidence` corrected.
- **plan.md** — Current state (measurement); two seam rows added, one extended; ED-006, ED-011, ED-012 amended; one risk added, one extended.
- **features.md** — rows #4, #6, #8 extended; coverage row for EAC-021.

Open rulings for the owner: the four of round 2, unchanged. Row #6 now also touches the close, which adds weight to ruling 3 (its size).
Not verified: how a detached run behaves under Hermes; the consumer project's figures beyond the merge shape of its base branch.

### Rulings after round 3 — 2026-12-18

A cost review of every row by the author (which rows remove work for certain, which add work first)
preceded these. The owner, 2026-12-18: "drop 8 and 10 than 1. Build the certain rows first: #6, #4, #2,
#7, #9. 2. Put the two dropped cuts back, into #4 and #2."

- **Row #8 dropped**, with EAC-008 and ED-011. Ruling 4 of round 2 (the time limit) is moot.
- **The measured-size rule dropped** (it was to become a row #10, never added), with EAC-017 and ED-014; review depth by risk goes with it. Rulings 1 and 2 of round 2 are settled. #9 keeps the owner confirmations and the shorter size S list and is no longer held.
- **Order**: #6 → #4 → #2 → #7 → #9 → #1 → #3. The limit raise (ED-001) moves to #6; the trial of EAC-012 is the last row built, #3.
- **Two cuts put back**: EAC-022 in #4 (the round is the only copy of the reviewer's report), EAC-023 in #2 (a round's record needs no commit of its own).
- **#1 and #3 stay** (the owner, 2026-12-18: "ok both stay"), last in order, with no exit condition recorded.

Open rulings for the owner: none that blocks. The size guesses of #2 and #6 (ruling 3 of round 2) are left to each spec, which sets the size.

### Amendment from feature 003 — 2026-12-18

EAC-014 no longer asks for active time per stage. The pre-implement review of `003-loop-report` tested the commit-gap rule on this repository: feature 001 totalled 11 minutes, design read 0 wherever the design is one commit, and features worked in parallel were counted twice. The owner, 2026-12-18: "Drop active time" (feature ruling D-008). The share of time per stage in `## Evidence` stays as the hand measurement it was; the trial of EAC-012 compares rounds, bugs, commits and lines.
