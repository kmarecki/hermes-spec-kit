# artifacts — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-20 by 004-owner-waivers and 004-evidence-capture
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

The on-disk formats of a feature and the code that reads them. Two halves that must agree:
`src/templates/` (25 Markdown templates the agent copies and fills) and
`spec-kit-mcp-server/speckit/artifacts.py` (228 lines of parsers). This is the one contract
between the Markdown side of the system and the Python side.

It owns what a bug, a task, an acceptance criterion, a decision row and a test result look
like. It does not decide what they mean for the workflow (→ [workflow-state](workflow-state.md))
or whether they are well formed (→ [integrity](integrity.md)), and it does not read the
project's configuration files (→ [settings](settings.md)).

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Feature templates | `src/templates/{spec,plan,tasks,bugs,decisions,history,acceptance,review-final,close,change-record}-template.md` | the files of one feature |
| Project templates | `src/templates/{constitution,git-conventions,merge-checklist,AGENTS,gitignore}-template.md` | written once per project |
| Scale templates | `src/templates/{adr,design-doc,design-index,epic*,epics-index}-template.md` | documents a project opts into |
| Bugs | `artifacts.py:12` | `bugs.md` → id, status, verified-by per `### BUG-NNN:` |
| Tasks | `artifacts.py:40` | `tasks.md` → `T###` and `BF-###` with their checkbox, and what an open task is blocked on: one `[BLOCKED: BUG-<n> \| D-<n> \| env]` tag on its line, outside backticks (`artifacts.py:60`) |
| Open questions | `artifacts.py:73`, `artifacts.py:123` | `decisions.md` rows of kind `ask`, open until the row's last cell starts with `answered`; the waiting list — each blocked task with its reference and whether that is settled, each open question with its tasks |
| Implementers | `artifacts.py:142` | who implemented: `history.md`, `**Implemented-by**:`, commit trailers |
| Spec headers | `artifacts.py:174`, `artifacts.py:183` | `**Epic**:` from `spec.md`, `**Modules**:` from `plan.md` |
| Acceptance criteria | `artifacts.py:198`, `artifacts.py:214` | `**AC-###**` lines with their FRs and verify level; the `[TEST] [AC-###]` task lines |
| Test results | `artifacts.py:227` | JUnit XML and TRX → name, outcome, owner |
| Test-file scope | `artifacts.py:272` | the file stems named on a feature's test tasks |
| Decisions | `artifacts.py:316`, `artifacts.py:385` | `decisions.md` rows; assumptions still waiting, by checkpoint |
| Waivers | `artifacts.py:338`, `artifacts.py:359`, `artifacts.py:372` | `decisions.md` rows of kind `waiver` → rule, subject, the human's quoted words, valid or why not; whether a subject covers a finding; error → warning `waived_by` for lint (`rule`) and the scan (`check`) |

## Data flow

The agent runs `spec-kit-specify`, copies `spec-template.md` to `specs/003-x/spec.md` and
writes `- **AC-001** (FR-002) Given … Then … — Verify: integration`. Later
`acceptance_status` calls `_parse_acs` (`artifacts.py:198`), which returns
`{id: "AC-001", frs: ["FR-002"], level: "integration"}`; `_parse_results` reads the JUnit file
the test run produced; the server matches the two by the AC id in the test's name.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Templates → parsers | file format | every line shape a template lays down has a pattern in `core.py` and a parser here | artifacts |
| Parsers → the rest of the server | Python import | plain lists and dicts; a missing file is an empty result, never an exception | artifacts |
| Test runners → `_parse_results` | file | JUnit XML (`testcase`) and TRX (`UnitTestResult`), namespaces ignored (`artifacts.py:247`, `artifacts.py:256`) | the consumer's test runner |
| git → `_implemented_by` | subprocess | `Spec-Kit-Agent` and `Co-Authored-By` trailers of `feat` / `fix` commits touching the feature (`artifacts.py:163`) | [skills](skills.md) (`commits.md` sets the trailer) |

## Invariants and security

- **Tolerant reading, strict meaning.** Decoration around a status word is ignored and
  "in progress" reads as `in-progress` (`artifacts.py:23`); an unfilled `**Verified-by**:` is
  empty, not a value (`artifacts.py:28`).
- **A placeholder is not data:** `**Epic**: epic`, `**Modules**: [ … ]` and `none — why` all
  read as absent (`artifacts.py:180`, `artifacts.py:189`, `artifacts.py:193`).
- **An unreadable result file is skipped, not fatal** (`artifacts.py:235`). The XML comes from
  the consumer's own test run and is parsed with the standard library's `ElementTree`.
- **A waiver row that is not exact lifts nothing:** no `rule:`, text after the rule and subject,
  a Source that is not `user` or holds no quoted words — the row is listed as invalid with the
  reason (`artifacts.py:350`), and lint warns about it.
- **Result matching stays inside the feature:** a test counts for a feature only when its
  owner carries one of the file stems named on that feature's test tasks (`artifacts.py:272`).
- Authorization boundary: none. Personal data: only the first word of a commit trailer — the
  agent's name — is kept (`artifacts.py:168`); e-mail addresses are not read.

## Testing

`test_units.py:145`–`test_units.py:159` pins the bug, task, decision and AC parsers on small
inputs; the result parser is exercised through `acceptance_freeze` and `acceptance_status`
in `test_units.py` and `test_workflow.py`. `test_skills.py` checks the templates' structure.
There is no test that reads each template through its parser.

## Known debt

- **No round-trip test between templates and parsers** — a template edit that breaks a pattern
  is caught only if a workflow test happens to use that line. No ticket.
- The patterns sit in `core.py`, the parsers here — see [core](core.md).
- `archive_feature` parses bug status with its own pattern (`server.py:686`) instead of
  `_parse_bugs`. No ticket.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0001](../adr/0001-no-stored-state.md) | The server keeps no state; the files under specs/ are the only truth | Accepted (retroactive) |
| [0003](../adr/0003-evidence-needs-an-oracle.md) | Evidence needs an oracle other than the implementing agent | Accepted (retroactive) |
| [0013](../adr/0013-owner-waivers.md) | The owner lifts one rule for one feature by a quoted waiver; never silent, never for record integrity | Accepted |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
- 2026-12-12 002-blocked-tasks-and-stop-rule — the blocked tag on a task line; the `ask` kind of decisions.md; the waiting list.
- 2026-12-20 004-owner-waivers — the `waiver` kind of decisions.md and its parser.
- 2026-12-20 004-evidence-capture — the review-final template says the round is the only copy of the reviewer's report; the merge-checklist template points at the capture script.
