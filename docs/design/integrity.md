# integrity — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-20 by 004-owner-waivers and 004-evidence-capture
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

The mechanical checks: is what the agent wrote well formed, is the branch fit to merge, and
were the acceptance tests left alone after they first failed. `speckit/lint.py` (795 lines),
`speckit/scan.py` (290), `speckit/freeze.py` (101), `speckit/gitstate.py` (85), and the three
tools in `server.py` that expose them plus the acceptance matrix.

It owns the two registries (`RULES`, `CHECKS`), the freeze record
`specs/<feature>/evidence/acceptance-freeze.json` and the definition of "stale". It reports;
it never decides that a feature may close — [workflow-state](workflow-state.md) reads its
answers into the gate.

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Lint context | `lint.py:30` | the feature, its derived state and the project settings, computed once per run |
| Lint rules | `lint.py:41`–`lint.py:745` | 29 functions, one per rule, each returning `{file, severity, msg}` findings; a finding that says the record itself is wrong carries `waivable: False` |
| Waiver rule | `lint.py:729` | `_rule_waivers`: a warning per decisions.md `waiver` row that lifts nothing — invalid, an unknown id, a non-waivable one |
| Rule registry | `lint.py:747`, `lint.py:779`, `lint.py:784` | `RULES`; `LINT_RULE_IDS` (the function names without `_rule_`) and `NOT_WAIVABLE_RULES`; `run_lint` runs the rules in order, stamps each finding's `rule`, then applies the feature's waivers |
| Scan range | `scan.py:65` | merge-base of the base branch and HEAD; on trunk, from the feature's spec commit |
| Scan context | `scan.py:100` | the range, the changed files outside `specs/`, the text of spec + plan + tasks |
| Line patterns | `scan.py:17` | conflict markers, private keys, secret assignments, AWS keys, focused or skipped tests, debugger, TODO |
| File checks | `scan.py:30`, `scan.py:153` | forbidden files (`.pem`, `.pfx`, `.env` …), files over 1 MB, deleted test files |
| Trigger check | `scan.py:207` | what the diff touches against what the spec declared (security, seam, ui, migration) |
| Check registry | `scan.py:256`, `scan.py:269`, `scan.py:275` | `CHECKS`; `CHECK_IDS` (every check the scan emits) and `NOT_WAIVABLE`; `run_scan`, which applies the feature's waivers on `check` |
| Check registry | `scan.py:256`, `scan.py:267` | `CHECKS`; `run_scan` |
| Captured file | `lint.py:88`, `lint.py:91` | the header the capture script writes: result, exit line, the output below `---` |
| Freeze record | `freeze.py:13` | reads the JSON; a damaged file is the same as never frozen |
| Failing run | `freeze.py:27`, `freeze.py:45` | per AC, failed and passed counts without the implementation; ACs whose tests never failed |
| Digests | `freeze.py:51`–`freeze.py:80` | byte SHA-256, or a whitespace-tolerant one that keeps indentation |
| Drift | `freeze.py:83`–`freeze.py:101` | frozen files that changed; blocking under `hash`, reported under `diff` |
| Globs | `gitstate.py:25`, `gitstate.py:54` | `**`, `*`, `?`, a bare name at any depth |
| Staleness | `gitstate.py:9`, `gitstate.py:60` | did code change since a commit; with `lanes`, in which lanes |
| Tools | `server.py:428`, `server.py:467`, `server.py:548`, `server.py:631` | `lint_artifacts`, `acceptance_freeze`, `acceptance_status`, `diff_scan` |

## Data flow

**Freeze.** After the tests are written and fail, the agent calls
`acceptance_freeze("003-x", red_results="red.xml")`. The tool finds the files named on
`[TEST] [AC-###]` task lines (`server.py:516`), records a digest per file (`server.py:531`) and,
from the result file, how many tests per AC failed and passed (`freeze.py:27`). Later
`_frozen_drift` compares the files with the record; `acceptance_status` answers `STOPPED` when
a frozen test changed under `hash` (`server.py:619`).

**Scan.** `diff_scan("003-x")` resolves the range once (`scan.py:65`), lists the changed files
with `specs/` excluded (`scan.py:113`), runs each check and counts errors (`scan.py:278`).

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Rule → lint | Python | a function of the `LintContext` returning findings, added to `RULES`; no existing rule changes (`lint.py:1`) | integrity |
| Check → scan | Python | a function of the `ScanContext`, added to `CHECKS` (`scan.py:1`) | integrity |
| Freeze file | JSON in the consumer repo | `{files: {path: digest}, red: {AC: {failed, passed}}, history: […]}` | integrity |
| integrity → git | subprocess | `diff`, `log`, `merge-base`, `merge-tree`, with fixed prefixes and no external diff driver (`scan.py:177`) | [core](core.md) |
| Project checks | evidence files | `evidence/<phase \| final>-check-<name>.txt`, first line `RESULT: PASS` or `RESULT: FAIL` (`review.py:294`) | shared with [workflow-state](workflow-state.md) |
| Test results | JUnit XML / TRX | a test belongs to an AC when its name carries the id | [artifacts](artifacts.md) |

## Invariants and security

- **A test that cannot fail proves nothing.** An AC whose tests passed in the failing run and
  never failed blocks the close (`freeze.py:45`, `review.py:421`).
- **A captured failing run is judged by its output, never its header** (`lint.py:255`): one whose command passed, could not run or did not finish is reported.
- **A recorded failure stands.** A later run in which the test passes does not erase it
  (`server.py:457`).
- **Formatting does not trip the freeze, a moved statement does.** The whitespace-tolerant
  digest drops spacing and blank lines but keeps indentation (`freeze.py:55`).
- **Docs never stale a round; code in no lane stales every lane** (`gitstate.py:76`).
- **A rebased or amended commit counts as changed** — the round no longer names this code
  (`gitstate.py:14`, `gitstate.py:71`).
- **The user's git configuration cannot change what the scan reads:** no colour, no external
  diff, no textconv, fixed `a/` `b/` prefixes (`scan.py:177`).
- **Secrets:** the scan flags private keys and AWS access keys as errors and secret-looking
  assignments as warnings (`scan.py:19`–`scan.py:21`); it reports the matching line, cut to
  120 characters (`scan.py:202`) — so a finding can carry the start of a secret into the tool
  result and any evidence file saved from it.
- **Only the owner lifts a rule, for one feature, in writing.** A decisions.md `waiver` row quoting a
  human turns that rule's errors into warnings naming the row (`artifacts.py:372`); never a
  `waivable: False` finding, a conflict, a secret or a forbidden file (`scan.py:272`), never the
  close gate's own checks; the close facts list every waiver.
- **Stricter under regulated:** skipped, removed or deleted tests become errors
  (`scan.py:274`); a missed trigger is an error (`scan.py:227`).
- Authorization boundary: none — local, as the user. Personal data: none.

## Testing

`test_units.py`: globs (`:69`), the digest (`:128`), scan and staleness (`:248`), the regulated
lint rules (`:261`), test integrity (`:315`), project checks (`:462`). `test_workflow.py`: lint
(`:211`), diff scan (`:308`), waivers (`test_waivers`, also in `test_units.py`), the acceptance tools (`:465`), lanes (`:1010`), triggers (`:1106`).

## Known debt

- **`lint.py` is the largest module** (661 lines, 27 rules) and imports from seven others; it is
  the top of the import graph in all but name. No ticket.
- **A scan finding echoes the matched line**, secret included (`scan.py:202`) — see above.
- `acceptance_freeze` and `acceptance_status` keep their logic in `server.py`, not here.
- `scan.py` imports `_check_findings` from `review.py` — the project-check evidence is read
  in [workflow-state](workflow-state.md)'s file.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0004](../adr/0004-acceptance-tests-are-frozen.md) | Acceptance tests are frozen after their failing run | Accepted (retroactive) |
| [0008](../adr/0008-rules-are-registries.md) | Lint rules and diff checks are registries of functions; server.py registers tools | Accepted (retroactive) |
| [0013](../adr/0013-owner-waivers.md) | The owner lifts one rule for one feature by a quoted waiver; never silent, never for record integrity | Accepted |
| [0014](../adr/0014-command-output-is-captured-not-retold.md) | A command's output is captured by a script, never retold; the review round is the only copy of the reviewer's report | Accepted |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
- 2026-12-20 004-owner-waivers — each lint finding names its `rule`; `waivable: False` on record-integrity findings; `_rule_waivers`; the scan's `CHECK_IDS` and `NOT_WAIVABLE`; both apply the feature's waivers.
- 2026-12-20 004-evidence-capture — lint's failing-run check reads a captured file by its output.
