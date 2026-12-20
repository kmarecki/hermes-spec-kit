# 0013 — The owner lifts one rule for one feature by a quoted waiver; never silent, never for record integrity

> **Status:** ADR — Accepted · **Date:** 2026-12-20 · **Deciders:** Krzysztof Marecki (owner) — "All but integrity (Recommended)" (D-003), "Yes, not secrets (Recommended)" (D-004)
> **Origin:** feature `004-owner-waivers` — rulings D-003, D-004; assumptions D-005 – D-008 confirmed by the owner

## Context

Under `rigor: regulated` a lint error blocks the close (ADR 0002). oesgpoint feature 273 could not meet `test_author: fresh` truthfully — its only acceptance test came with the fix — and its owner accepted the gap in writing. The server had no way to record that, so the feature stayed `close-blocked` unless the agent wrote a false "(fresh context: yes)". A gate that only a false record can pass pushes the agent toward one.

## Decision

1. A decisions.md row of kind `waiver` — Taken `rule: <id>[ · <subject>]` and nothing after it, Source `user …` with the human's quoted words — lifts that rule in that feature only. Its matching errors become warnings `waived by D-### (user: "…")`, with `waived_by` on the finding.
2. Every lint finding names its rule (`rule`, the rule function's name without `_rule_`); diff_scan's `check` is its id (D-008). `_rule_waivers` warns about a row that names no known id, cannot be waived, has no human's quoted words, or has text after the rule (D-006): such a row lifts nothing.
3. Never waivable: findings that say the record itself is wrong (`waivable: False` — ids out of order or duplicated, a missing Verdict / Commit line, frozen tests changed, a test that passed in the failing run, an unknown rigor) (D-003); in the diff scan, merge conflicts, conflict markers, secrets and forbidden files (D-004); the close gate's own checks, which are not lint.
4. A subject narrows the waiver to findings naming it; a finding that names no id of the subject's kind is covered (D-005). Waivers are read at every rigor (D-007).
5. Never silent: `close_feature` returns `facts.waivers` and a `- Waivers:` line in `facts_md`; the drafted change record has a **Waivers** row.

## Alternatives considered

- An allow-list of waivable rules, or `test_author` only — narrower, but every next unmeetable rule would need a release (rejected by the owner, D-003).
- Lint only, the diff scan untouched — a `missed-trigger` error would stay unliftable (rejected, D-004).
- A project-wide setting — would weaken the rule for every feature, not the one the owner looked at.
- Read only under `regulated` — a lint error blocks a commit at every level (D-007).

## Consequences

- + An accepted gap is recorded as what it is; the server no longer leaves a false record as the only way to close.
- + An auditor finds every waiver in one place: the close facts and the change record.
- − The server cannot prove the quoted words were said — the same trust as quoted rulings, `**Approved-by**:` and `**Cap-decision**:`; the record makes the claim checkable.
- − A new lint rule whose findings mean the record is wrong must mark them `waivable: False`, or join `NOT_WAIVABLE_RULES`.

## Evidence

`spec-kit-mcp-server/speckit/artifacts.py` (`_waivers`, `_subject_covers`, `_apply_waivers`), `speckit/lint.py` (`_rule_waivers`, `LINT_RULE_IDS`, `NOT_WAIVABLE_RULES`, `run_lint`), `speckit/scan.py` (`CHECK_IDS`, `NOT_WAIVABLE`, `run_scan`), `speckit/review.py` (`_facts`, `_waivers_line`, `_change_record_md`); `specs/004-owner-waivers/evidence/acceptance-r1-AC-001.txt`, `acceptance-r1-AC-002.txt`, `acceptance-r1-SC-001-probe.txt`.

## Related

ADR 0002 (one close gate) — unchanged: a waived finding is a warning, so the regulated lint check stops counting it. ADR 0003 (evidence needs an oracle) — a waiver is a human's ruling, not evidence. ADR 0008 (rules are registries) — the rule id is the registry function's name.
