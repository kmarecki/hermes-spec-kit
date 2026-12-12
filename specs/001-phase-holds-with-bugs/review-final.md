# Final Review: Phase 4 holds while a planned task is open

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run, appended, never edited. Process level P1: ≤ 30 lines per round, exceptions only.

## Round 1 — 2026-12-12 — self-review by claude (fresh context: yes) · model: claude-fable-5-2
**Verdict**: NOT READY
**Reviewed-commit**: 1269474
**Base**: origin/initial-design @ b0993b8
**Counts**: CRITICAL 0 · HIGH 1 · MEDIUM 0 · checklist failures 1 (P5) · awaiting owner 0 · unverified 1 (G3 `ci:<id>`)
### 1. Spec conformance
FR 3/3 ✅ · SC 1/1 ✅ · acceptance: pending — one round after this review · frozen test file unchanged (`acceptance_status`: `frozen_changed: []`).
FR-001 `speckit/state.py:67` · FR-002 `state.py:265-269` · FR-003 `state.py:60-66, 69`; proving checks `test_units.py:248-270`, `test_workflow.py:110-114`. Unplanned behaviour: none; every changed file is named in tasks.md.
### 2. Constitution, project rules, Security & Privacy
P1 ✅ no new import (`state.py:248` is the one deferred import) · P2 ✅ no rule in `server.py` (untouched) · P3 n/a — the one-screen skill does not state the rule · P4 ✅ `test_skills.py` parity passes · **P5 ❌ `user-guide.md:1245`** (Q1) · Principle 6 (docs with every change) ❌ same row · Security & Privacy: n/a — the spec has no such row.
Line references checked against the code: `docs/design/workflow-state.md` (`state.py:38, 54, 107, 192, 204, 234, 248, 254, 260`) and `specs/merge-checklist.md` P1 (`state.py:248`) all point at the right lines.
### 3. Findings
| ID | Severity | Category | `path:line` | Finding | Fix | Task |
|----|----------|----------|-------------|---------|-----|------|
| Q1 | HIGH | docs (MUST P5, blocking) | `user-guide.md:1232-1246` | "the same table, applied by code" still says `bugs.md` with open bugs → Testing (bugfix loop); the code now derives Implementing while a planned task is open. The identical row was corrected in `AGENTS.md:189-190` and `src/references/skills/spec-kit-workflow.md:15`; T005 did not list `user-guide.md` | reword rows 1244-1245 as in AGENTS.md | BF-001 |
Tests: assert behaviour through `_derive` / `_validate_phase` and over stdio; a mutant of `_open_planned` that ignores the task kind fails 3 unit and 3 workflow checks (reviewer's run). Evidence files asked at P1 present: `T001-red.txt` (3 AC-001 checks fail before the change), `T004-green.txt`.
### 4. Devil's advocate (by the reviewer — P1)
| # | Objection | Answer | Outcome |
|---|-----------|--------|---------|
| O1 | Some other tasks × bugs × close-doc combination now derives a wrong phase (closed, reopened, close-blocked, BF-only, `BF-###` review fix with no bugs.md, `BF002`, `BF-REGRESSION-001`, post-mark and unparsed ids) | old vs new `state.py` over 312 combinations: phase / status differ only for "open `T###` + bugs.md + no close doc" (5 → 4), as specified; no exception | rebutted (script `matrix.py`, reviewer's run) |
| O2 | A reopened feature that still has an open `T###` (closed before the gate existed): `advance_phase(4)` passed before, is refused now — FR-003 says reopened is unchanged | derived phase / status are unchanged (5 / reopened); the refusal is FR-002 as written, and the close gate already lists the same task | rebutted (script `srv.py` case 2) |
| O3 | In phase 4 with an open bug `get_next_actions` offers `bugfix` beside the blocked advance, and the card's allowed writes do not say which comes first | the spec asks only for phase and validation; ordering of bugfix vs planned tasks is behaviour the spec does not contain | deferred (follow-up, owner decides) |
| O4 | "Would the tests pass if the code were wrong?" — AC-002 checks never failed in RED | they pin unchanged behaviour; they fail under the mutant in §3 | rebutted (mutant run) |
### 5. Merge checklist
G1 ✅ G5 ✅ G6 ✅ G8 ✅ `output:evidence/final-diff-scan.txt` (re-run by the reviewer: 0 errors, 0 warnings, behind base 0) · G3 ✅ locally — the three suites re-run by the reviewer at 1269474, exit 0 each (278 / 390 / 350 ✓), `output:evidence/final-test.txt`; `ci:<id>` ❌ unverified — no run exists for this branch (`gh run list` → `[]`; the workflow's `branches: ["*"]` does not match a name with `/`, so a push to `feat/…` starts nothing until a PR is open) · G4 n/a (no linter) · G7 ✅ none added · G10 ✅ no tool, key or format change; CHANGELOG entry · G11 ✅ none · G12 n/a · G14 ✅ · G15 not drafted yet (non-blocking) · P1–P4 ✅ · P5 ❌ (Q1)
### 6. Outcome
- For the implementer (HIGH / blocking): Q1 — one documentation row; no code change. Follow-ups: O3. Oracle: reviewer's own suite runs and scripts (output above); no CI run and no user statement.
- Awaiting the owner: none. PR description: not opened yet — what / why / how verified are in the commit body of 1269474; add O1–O2 as the strongest objections.
