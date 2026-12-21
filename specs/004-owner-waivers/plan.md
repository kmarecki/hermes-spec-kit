# Implementation Plan: Owner waivers for lint rules

**Branch**: feat/004-owner-waivers | **Date**: 2026-12-20 | **Spec**: spec.md (size and security level are read there)
**Modules**: integrity, artifacts, workflow-state, process-rules

## Summary

A decisions.md row of kind `waiver` lifts one lint rule or diff-scan check for one feature. The server reads the row, turns that rule's matching errors into warnings that name the row, and lists every honoured waiver in the close facts and the drafted change record. Nothing else in the close gate changes: `_regulated_lint_problems` already counts only errors, so a waived finding stops blocking without touching `state.py` or `_gate_problems`.

- **Parsing** — `artifacts.py` `_waivers(fd)`: rows of kind `waiver` from `_decisions(fd)`. The Taken cell `rule: <id>[ · <subject>]` gives the id and subject. The Source cell must start with `user` and hold quoted words (`"…"` or `“…”`), else the row is invalid. Returns `{id, rule, subject, words, valid, why}`. Also `_apply_waivers(findings, waivers, key)` (pure): a finding whose `key` (`rule` for lint, `check` for scan) matches a valid row, whose `waivable` is not False, and whose subject matches (D-005) becomes `severity: warning`, `waived_by: D-###`, msg `waived by D-### (user: "…") — <msg>`. Only errors are changed. No new module: artifacts stays core-only.
- **Rule ids** (D-008) — `run_lint` stamps each finding `rule = <function name without _rule_>` (test_author, tasks, reviewer_and_ci, …), then applies the waivers. Existing rules stay unchanged except one key: `"waivable": False` on the record-integrity findings (D-003): bugs (ids not ascending), tasks (ids not ascending, duplicate ids, a test that passed in the failing run), acceptance_criteria (AC ids not ascending, frozen tests changed), rigor (unknown rigor). The whole of review_rounds, acceptance_rounds and adr_numbers is non-waivable, a set in lint.py.
- **New lint rule** `_rule_waivers` (D-006) — a warning per waiver row that is invalid, names an id that is neither a lint rule id nor a diff-scan check id, or names a non-waivable one. scan.py exports `CHECK_IDS` and `NOT_WAIVABLE` (merge-conflict, conflict-marker, private-key, aws-access-key, secret-assignment, forbidden-file).
- **Diff scan** — `run_scan` applies the same waivers on `check`, skipping `NOT_WAIVABLE`.
- **Never silent** — `review._facts` gains `waivers` (the valid rows: id, rule, subject, words); `_facts_md` adds `- Waivers: D-008 test_author · AC-001 — user: "…"` or `none`; `_change_record_md` adds a **Waivers** row. The lint output carries `waived_by` on each lifted finding.
- **Docs** — `src/templates/decisions-template.md` (the kind and an example row); `src/references/rigor.md` (a waiver, next to "a lint error blocks the close"); `src/references/preflight.md` 6 names the kind; `src/references/evidence.md` (a waiver is a human's quoted ruling, not evidence); the integrity and artifacts design docs are patched at close; README, user-guide, AGENTS.md (decisions kinds, `close_feature` facts) and CHANGELOG `[Unreleased]`; reinstall both editions (`install.sh`, `install-claude.sh`). (Updated at close) The reinstall follows the merge, not the branch — the installed server is the one every project uses; parity is checked by `test_skills.py` in a temporary directory (T011).

## Current Design

A decisions.md row of kind `waiver` lifts one lint rule or diff-scan check for one feature, quoting the owner.

- **Reading the row** — `artifacts.py` `_waivers(fd)` returns each `waiver` row as `{id, rule, subject, words, valid, why}`. Valid: Taken is `rule: <id>[ · <subject>]` with nothing after it, Source starts with `user` and holds quoted words (`"…"` or `“…”`). `_subject_covers` narrows by subject: an id subject (`AC-001`, `T004`) covers findings that name it or name no id of its kind; any other subject matches the finding's file or message. `_apply_waivers(findings, waivers, key, not_waivable)` turns a matching error into `severity: warning`, `waived_by: D-###`, message `waived by D-### (user: "…") — …`, skipping findings marked `waivable: False` and keys in `not_waivable`.
- **Lint** — `run_lint` stamps each finding `rule` (the function name without `_rule_`, listed in `LINT_RULE_IDS`), marks every finding of `NOT_WAIVABLE_RULES` (review_rounds, acceptance_rounds, adr_numbers) `waivable: False`, then applies the waivers. The record-integrity findings of other rules carry `waivable: False` themselves: BUG, T / BF and AC ids out of order, duplicate task ids, a test that passed in the failing run, frozen tests changed, an unknown rigor. `_rule_waivers` warns about a row that is invalid, names no lint rule or scan check, or names a non-waivable one.
- **Diff scan** — `CHECK_IDS` lists every check the scan emits, `NOT_WAIVABLE` the ones never lifted (merge-conflict, conflict-marker, private-key, aws-access-key, secret-assignment, forbidden-file); `run_scan` applies the same waivers on `check` after the regulated escalation.
- **Never silent** — `review._facts` carries `waivers` (the valid rows); `_facts_md` writes `- Waivers: D-### rule · subject — user: "…"` or `none`; `_change_record_md` has a **Waivers** row. The close gate is unchanged: under `regulated` it counts lint errors, and a waived finding is a warning.
- **Docs** — `rigor.md` § Waivers, the `waiver` kind in `decisions-template.md`, preflight 6, `evidence.md` (a waiver is a ruling, not evidence), the README, user guide and AGENTS.md rows.

## Technical Context

Python 3.12, no new dependency · the logic lives in `speckit/` (P2: rule in its registry, `server.py` untouched except docstrings) · modules import downwards only (P1) · the three suites in `spec-kit-mcp-server/`.

## External Seams

| Seam | Kind | Probe (what to query before writing the fixture) |
|------|------|------|
| decisions.md `waiver` row | file format (additive kind) | read oesgpoint `specs/273-v2-collect-iv/decisions.md` D-008 (read-only) and `_decisions()` on a copy of it: the header and cells the parser sees, so the fixture row has the real shape |
| lint / diff_scan / close_feature JSON | tool output (additive: `rule`, `waived_by`, `facts.waivers`) | `lint_artifacts` and `diff_scan` on this repository before the change: the keys a finding carries today |

## Acceptance Test Strategy

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command (unit + workflow) | `run_lint` on temp projects with the existing file-dict helper (regulated, `test_author: fresh`, Tests-by = implementer); a waiver row in the brief's exact form (`rule: test_author · AC-001`, `user (2026-12-19): "…"`), the same row with `agent:` and without a quote, a waiver for a duplicate-id finding, a second feature without the row; `diff_scan` in a temp git project with a missed-trigger path and a private key line | `test_units.py` (`test_waivers`), `test_workflow.py` (diff_scan) | none | `evidence/` summary of the suites' output |
| AC-002 | command (workflow) | `close_feature` over stdio on a temp project that passes the gate apart from the waived test_author error, rigor regulated | `test_workflow.py` | none | `evidence/` summary of the suite's output |

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited. At close, rounds that
> pass the ADR bar become project ADRs.
