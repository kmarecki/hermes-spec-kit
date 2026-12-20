# Feature Specification: Owner waivers for lint rules

**Feature Branch**: feat/004-owner-waivers · **Created**: 2026-12-19 · **Status**: Closed
**Size**: S — the owner's ruling (D-001); one mechanism (a decisions.md kind read by lint, the diff scan and the close facts), one additive format change
**Input**: oesgpoint 273's reopen, 2026-12-19: under `rigor: regulated` a lint error blocks the close, and `test_author: fresh` cannot be met truthfully for AC-001 (its only test came with the fix). The owner allowed it ("i allowe so close reopen"), but the server has no way to record that, so the feature stays `close-blocked` unless the agent writes a false "(fresh context: yes)". The owner asked for a manual, per-feature bypass that is never silent.

**Intent**: the owner can lift one lint or diff-scan rule for one feature by a `waiver` row in that feature's decisions.md that quotes them; the rule's error becomes a warning naming the row, and the close lists every waiver, so the server never pushes an agent toward a false record.

## Requirements

- **FR-001**: Every lint finding MUST name a stable rule id. A decisions.md row of kind `waiver` names a rule id (optionally narrowed to a subject such as `AC-001`, `T004` or a file) and a `user` source with the human's quoted words; lint MUST then report that rule's matching errors in this feature as warnings "waived by D-### (user: …)". A waiver without quoted words or from an `agent:` source MUST NOT lift anything. Rules meaning the record itself is wrong MUST NOT be waivable: malformed or duplicate ids, a missing Verdict / Commit line, frozen tests changed, a test that passed in the failing run, an unknown rigor. The close gate's own checks (tasks done, open bugs, acceptance tests frozen, the acceptance round, the final review's verdict, freshness and approval, `ci_before_pr`) are not lint and stay unwaivable.
- **FR-002**: The diff scan (whose findings already name a check) MUST honour the same rows the same way; merge conflicts and conflict markers, secrets (`private-key`, `aws-access-key`, `secret-assignment`) and forbidden files MUST NOT be waivable.
- **FR-003**: A waiver MUST never be silent: `close_feature`'s facts (`facts` / `facts_md`) list every honoured waiver — row id, rule, subject, the quoted words — and the server-drafted change record carries a "Waivers" row. A waiver lives in one feature only; the project's settings and every other feature are unchanged.

**Acceptance Criteria** (`spec-kit/references/acceptance.md`):
- **AC-001** (FR-001, FR-002) Given a regulated project with `test_author: fresh` and a feature whose `**Tests-by**:` names its implementer, When the artifacts are linted, Then the test_author finding is an error naming its rule id; with a decisions.md `waiver` row for `test_author` quoting the user it is a warning "waived by D-###" and the feature's regulated lint has no error left; the same row with an `agent:` source or no quote leaves the error; a waiver naming a non-waivable rule (duplicate ids) lifts nothing; a waiver for `missed-trigger` turns the diff scan's error into a warning, one for `private-key` does not; another feature of the same project still reports the error — Verify: command (the unit and workflow suites; they write no JUnit result)
- **AC-002** (FR-003) Given a feature that otherwise passes the close gate and has one honoured waiver, When `close_feature` runs, Then the close succeeds and its `facts` and `facts_md` list the waiver's row id, rule, subject and quoted words, and the drafted change record has a "Waivers" row naming them — Verify: command (the workflow suite)

## Security & Privacy

A waiver weakens a control, so it is bounded: per feature, only by a row quoting a human, never for the record-integrity rules, conflicts, secrets or forbidden files, never for the close gate's own checks, and always listed in the close facts and the change record. The server cannot prove the quoted words were said — the same trust as today's quoted rulings, `**Approved-by**:` and `**Cap-decision**:`; the record makes the claim auditable. No personal data beyond the name and words already quoted in rulings.

## Success Criteria

- **SC-001**: oesgpoint 273 closes with D-008 rewritten as a `waiver` row, without any "(fresh context: yes)", and its close facts name D-008.
