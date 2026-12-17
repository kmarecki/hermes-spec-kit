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
