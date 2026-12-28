# Close: One push while a pull request is open

**Feature**: specs/006-one-push-while-pr-open/ · **Date**: 2026-12-29 · **Mode**: close

`always_push: until-pr` pushes after each commit until a pull request is open, then once with the closing commit. When an agent may push is now written in one place,
which every step that pushes points at. All 6 FRs and 6 criteria are met.

## Facts

- Implemented by: claude
- CI: ci:52408761790
- Review rounds: 1 self-review by claude · claude-sonnet-5-6 · NOT READY @ faa0774; 2 self-review by claude · claude-sonnet-5-6 · AWAITING-OWNER @ aaee6f5; 3 self-review by claude · claude-sonnet-5-6 · READY-WITH-FOLLOWUPS @ 4f3ecd4
- Bugs verified by: no verified bug
- Open follow-ups: none
- Unconfirmed assumptions: none
- Waivers: none
- Commits by kind: design 1 · pre-implement review 0 · implement 1 · final review 1 · fix 2 · bug log 0 · acceptance 0 · close 0 · ruling 0 · other 0 (before the close commit)

- Gate: passed 2026-12-28T23:32:18+00:00 at 4f3ecd4

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance | output:evidence/acceptance-r1-AC-001.txt … AC-006.txt · ci:52408761790 | round 1 PASS 6/6 @ 4f3ecd4 |
| The failing run | output:evidence/feature-red.txt, fix-r1-red.txt, fix-r2-red.txt | every new check failed before its change |
| Final review | self-review by claude (fresh context: yes) · model claude-sonnet-5-6 | round 3 READY-WITH-FOLLOWUPS @ 4f3ecd4; round 1 NOT READY (Q1 HIGH) |
| External seams | none | the server stays offline |

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` · `plan.md` | ✅ current — status and Current Design patched |
| `tasks.md` · `bugs.md` | ✅ 11/11 done · no bug logged |
| Design docs | ✅ `docs/design/process-rules.md`, the Commits row |

## Gaps

| Item | Planned | Actual | Verdict | Rationale / follow-up |
|------|---------|--------|---------|------------------------|
| Checks of the rule | a contradiction fails a suite | a contradicting sentence added later does not | ⚠️ acknowledged | the limit of testing prose (review Round 2) |
| SC-001 | one pipeline run per bugfix round on an open pull request | follows from the rule; not observed in a real round yet | ⚠️ acknowledged | the first project that sets `until-pr` shows it |

Unverified claims: none. Open questions: none.
After the merge: install the new version, then set `always_push: until-pr` where it is wanted.

## Architecture Decisions

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| A third value of `always_push`; the agent, not the server, asks whether a pull request is open | D-001, D-004 – D-006 | a value of an existing setting, reversible by one line; the rule is in commits.md | feature-local | — |

**ADR index**: n/a · **AGENTS.md**: no change needed · **Changelog**: written with the change
