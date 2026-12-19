# Final Review: Loop report

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run,
> appended, never edited. The close reads the LATEST round's Verdict and Reviewed-commit; a
> code commit after that sha makes the round stale. **Exceptions only**: the full AC → test
> matrix is in acceptance.md, the FR → task map in tasks.md — do not repeat them here.

## Round 1 — 2026-12-19 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: NOT READY
**Reviewed-commit**: 8193ca7
**Base**: origin/initial-design @ f56dbf3
**Counts**: CRITICAL 0 · HIGH 2 · MEDIUM 4 · checklist failures 1 · awaiting owner 2

### 1. Spec conformance

Coverage: FR 8/9 ✅ · SC 3/3 ✅ (SC-001 re-run: 002 reads 13 commits, `e7a8942`, 60 files, 24 / 816 / 1 and 36 / 783 / 106; SC-003: 30 features over 20,031 commits in 2.7 s; SC-002 by the AC-004 checks) · edge cases 4/7 ✅ · acceptance: pending — one round after this review.
Frozen tests (`test_freeze: diff`): `test_workflow.py` changed since RED. The frozen text is in no commit (the freeze was taken at `7e3b41d`, the test files first appear in `65d5cf9`), so the diff cannot be read; what `evidence/feature-red.txt` shows is one changed check — "AC-003 the change-record draft of advance_phase(5 → 6) carries the commits-by-kind line" now runs under `rigor: regulated` and asserts a longer line (`test_workflow.py:1745`–`1749`). That follows FR-004 ("the change record under rigor regulated": below it the record points at close.md) and weakens no criterion. Anything else that changed after RED could not be verified.

| ID | Requirement (short) | Verdict | Code / evidence | Why |
|----|---------------------|---------|-----------------|-----|
| FR-002 | final-review rounds that reviewed code | ↔ deviates | `speckit/loop.py:237` → `speckit/review.py:182`–`187` | Q1 |
| Edge: reopened feature | every cycle's rounds counted | ↔ deviates | same · no test builds a reopened feature | Q1; commits, lines and closes are right (scenario L) |
| Edge: rebase merge | "the source says so" | ⚠️ partial | `speckit/loop.py:160` | Q5: source reads "direct commit a, direct commit b", figures wrong, nothing says unsupported |
| Edge: shallow clone | figures from git carry the reason | ⚠️ partial | `speckit/loop.py:57`–`65`, `216`–`230` | Q5: depth 1 gives the reason, depth 3 gives 1 of 3 commits as source "git" |
| AC-001 | totals across the closed features | ⚠️ unproven | `test_workflow.py:1791` | Q3: the code is right (checked by hand on this repository), the check asserts two of the totals |

Contracts vs code: the output matches the plan's shape. Unplanned behaviour: a named feature without a close document is reported, with `closes: 1` (FR-001 allows "one named feature").

### 2. Constitution, project rules, Security & Privacy

| Rule (source §) | Verdict | Evidence (`path:line`) |
|-----------------|---------|------------------------|
| P1 downward imports, no mcp outside `server.py` | ✅ | `speckit/loop.py:5`–`8`; nothing imports `loop` but `server.py:50`; `test_units.py` package-shape and layering checks pass |
| P2 no rule in `server.py` | ✅ | `server.py:357`–`373` validates and calls `speckit/loop.py:276` |
| P3 skills ≤ 60 lines, edited with their reference | ✅ | `test_skills.py` 362 checks pass |
| P4 Claude Code edition generated, in parity | ✅ | `test_skills.py` parity checks pass |
| P5 README, user-guide, AGENTS.md, CHANGELOG updated | ❌ | Q2 — `user-guide.md:1104`–`1128`, `AGENTS.md:376` |
| Principle 4 no dependency · Principle 6 docs | ✅ · ❌ (P5) | no import beyond `re`; Q2 |
| Epic ED-001 (400,000 bytes), EAC-014 as amended, EAC-021 | ✅ | `test_skills.py:378`–`381`; `specs/epics/001-leaner-loop/review.md` amendment; `server.py:340`–`348` |
| S&P: no personal data | ✅ | log formats `%H %at %s`, `%H %P` only — `speckit/loop.py:61`, `97`, `148` |
| S&P: feature name validated before git | ✅ | tool guard `server.py:73`, `server.py:371`; `../x` refused, `nope` not found; git gets it after `--` (`speckit/loop.py:148`, `155`) |
| FR-007 read-only | ✅ | git `rev-parse`, `log`, `diff`, `merge-base`, `for-each-ref` only; no write call in `loop.py` |

### 3. Findings (code quality, best practice, tests)

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | HIGH | data | `spec-kit-mcp-server/speckit/loop.py:237` | `reviewed_code` is `_code_rounds`, the counter of the review cap: once a close document exists it counts only the rounds after the last passing round that has a later one. Proved (`evidence/final-break-attempts.txt`): a reopened feature with four rounds on four commits reads 2; one cycle NOT READY → READY-WITH-FOLLOWUPS → READY on three commits reads 1; the totals inherit it | count over every round (a round whose Reviewed-commit differs from the one before), leaving the cap's counter as it is; a check with a reopened feature and with a passing round followed by another | BF-001 | | |
| Q2 | HIGH | API (P5, blocking) | `user-guide.md:1104` | "Tools provided" lists the other 20 tools and not `loop_report`; the module list of `AGENTS.md:376` does not name `loop.py` | add the row and the module | BF-002 | | |
| Q3 | MEDIUM | tests | `spec-kit-mcp-server/test_workflow.py:1791`, `1797` | 14 mutations of `loop.py` pass both tests (list in the evidence file): totals of lines, rounds, bugs and the ratio; the landing excluded from the commits ("AC-002 the squash commit is not counted" passes without the exclusion — its subject names no feature); the facts winning over a smaller git count; the remote base; a reopen landing; closes; the archives; "no commits found" for commits | assert the full totals; a squash subject that names the feature; one reopened fixture | follow-up | | |
| Q4 | MEDIUM | data | `spec-kit-mcp-server/speckit/loop.py:158`, `193` | every first-parent base commit that changes a close document is a landing and its whole diff is the feature's: a later commit touching `close.md` with 40 other files turns 2 product files into 42 (S → L); features merged through an integration branch each get the whole merge and the totals count it once per feature | not in the spec — count a later landing only for the paths it shares with the feature, or say so in the source | follow-up | | |
| Q5 | MEDIUM | errors | `spec-kit-mcp-server/speckit/loop.py:160`, `229` | histories the spec calls unsupported give sourced figures with no warning: fast-forward / rebase reads 1 of 3 commits and 0 product lines from "direct commit …"; a shallow clone of depth 3 reads 1 of 3 commits as "git" | name it in the source (`git rev-parse --is-shallow-repository`; one-parent landings that do not hold the code) | follow-up | | |
| Q6 | MEDIUM | data | `spec-kit-mcp-server/speckit/loop.py:97`–`100` | `_close_line` does not leave out a landing commit as `_commits` does: in a squash project whose squash subject names the feature (`feat: f … (#1)`), a reopen's facts line counts that commit — 7 for 6 | leave out the commits `_landings` finds | follow-up | | |

Stack practice checked: git read through `core._git` with argument lists, no shell — follows. Tests: fixtures follow the probe (`evidence/T001-probe-git.txt`); RED, GREEN and the probe file are present; gaps in Q3.

### 4. Devil's advocate *(inline, by the reviewer; scenarios and output in `evidence/final-break-attempts.txt`)*

| # | Objection (concrete input / scenario that breaks it) | Author's answer | Outcome |
|---|------------------------------------------------------|-----------------|---------|
| O1 | A reopened feature, or a passing round followed by another: the code-round figure | reproduced | accepted → BF-001 (Q1) |
| O2 | "Would the tests pass if the code were wrong?" — 20 mutations, 14 survive | reproduced | deferred → Q3 |
| O3 | A later base commit that edits a close document; an integration-branch merge | reproduced; the plan chose "found by what it changes" | deferred → Q4 |
| O4 | Fast-forward or rebase landing; shallow clone | reproduced; the spec calls them unsupported but asks the source to say so | deferred → Q5 |
| O5 | Squash subject naming the feature, then a reopen | reproduced | deferred → Q6 |
| O6 | Feature ids that are prefixes of each other (`003-a`, `003-ab`); paths with a space, non-ASCII, a tab; a binary; a rename; a facts line quoted in a code fence; no git; no commit; a base that does not exist; `../x` | each reads right or gives its reason | rebutted (evidence) |
| O7 | 30 features on a long history exceed SC-003 | 20,031 commits: 2.7 s | rebutted (evidence) |
| O8 | Remote base behind the local base reads a merged feature as "not merged"; two commits with one subject in one second count once; a reverted and re-landed merge counts its lines twice | the first two are the plan's recorded choices (pre-implement review #5); the third is outside the spec | deferred — no finding |

### 5. Merge checklist

| # | Item | Result | Evidence |
|---|------|--------|----------|
| G1, G5, G6, G7, G8 | merges cleanly (0 behind), no secrets, markers, TODOs, unplanned files | ✅ | output:evidence/final-diff-scan.txt (0 errors, 0 warnings) |
| G3 | three suites: 352 + 425 + 362 checks, 0 failed · `ci:50415801990` success on 8193ca7 | ✅ | output:evidence/final-test.txt · output:evidence/final-ci.txt |
| G10, G11, G12, G14 | the new tool and the facts line are additive and documented (CHANGELOG, README, server README, AGENTS.md); no dependency, installer or configuration change; commit messages follow the conventions | ✅ | `CHANGELOG.md` `[Unreleased]` · `git log f56dbf3..8193ca7` |
| G15 | PR description | pending — after the fix batch | draft PR #15 |
| G4 · P1–P4 | no linter configured (n/a) · project rules | ✅ | §2 |
| P5 | `user-guide.md` not updated | ❌ blocking | Q2 |

### 6. Outcome

- `BF-###` tasks: BF-001 (Q1), BF-002 (Q2) → one fix batch, then the delta round (round 2 of `review_max_rounds: 2`).
- Follow-ups (MEDIUM), awaiting the owner's choice — defer / fix now / drop: Q3, Q4, Q5, Q6.
- Awaiting the owner: D-004 (test files by `[TEST]` task or naming) — the code agrees (`speckit/loop.py:34`, `113`–`116`), widened by the pre-implement review to `Tests` segments and `Test` / `Tests` stems; D-007 (ACs verified as `command`) — the checks are named `AC-00N …` in the suites and AC-007 has its saved output; both await confirmation.
- Not verified: the frozen text of `test_workflow.py` (§1); the Windows path forms; a real squash-merging host.
