# spec-kit MCP Server (v3 — derive and enforce)

A stateless MCP server for the spec-kit workflow, built on the official `mcp` Python SDK (FastMCP, stdio).
It keeps **no state of its own**: every call derives a feature's phase from the files under
`specs/<feature>/` at that moment and validates against them.

## Why no state file

v2 persisted `specs/.spec-kit/state.json`. In a real deployment 30 of 34 features had a stored
state that disagreed with the artifacts on disk, and the single shared JSON conflicted on every
merge. A state updated by voluntary calls from an agent that forgets after context compaction will
drift. The files are the only truth; the server reads them.

## What it is for

The things an LLM agent does badly and a script does perfectly:

| Need | Tool |
|------|------|
| Which phase am I in, what may I write, what is the next gate (also after compaction) | `get_next_actions` → ten-line **phase card** |
| May I stop, and if not what is next? What is each blocked task waiting on? | `get_next_actions` → `stop`, `waiting` |
| Is this transition valid given the files on disk | `advance_phase`, `close_feature`, `update_artifact` |
| Next BUG-NNN / T### / BF-### / project ADR number | `next_id` |
| Is the branch mechanically mergeable (conflicts, secrets, forbidden files, focused tests, TODOs, unplanned files), and were tests skipped, removed or deleted | `diff_scan` |
| Has the final review said READY on the current code | `get_feature_state.final_review`, `close_feature` |
| May this feature close — the one close gate | `advance_phase(5→6)`, `close_feature`; status `close-blocked` |
| Which acceptance criteria pass, fail, are missing or deferred — from JUnit/TRX results | `acceptance_status` |
| Have the acceptance tests been weakened since their RED run | `acceptance_freeze`, `acceptance_status.frozen_changed`, `lint_artifacts` |
| Can each acceptance test fail at all (the failing run) | `acceptance_freeze(red_results=…)`, `lint_artifacts`, the close gate |
| Are bugs.md / tasks.md / history.md / ACs / rounds well-formed (statuses, Verified-by, ids, probes, RED files) | `lint_artifacts` |
| Is there a fresh history entry for this phase since the last commit | `history_guard` |
| Append the history record with the real time and a word cap | `append_history` |
| What time is it (never type a timestamp from memory) | `timestamp` |
| Move what is closed out of the live files at close | `archive_feature` |

## Quick Start

```bash
./scripts/install.sh          # Hermes: copies the server to ~/.hermes/skills/spec-kit/mcp-server/ and configures config.yaml
./scripts/install-claude.sh   # Claude Code: claude mcp add -s user spec-kit … (same server file)
```

Hermes: `/reload-mcp`, then `/toolsets` should list `mcp_spec_kit_*`.
Claude Code: restart; tools appear as `mcp__spec-kit__*`.

## MCP Tools (20)

| Tool | Purpose | Writes |
|------|---------|--------|
| `init_feature` | Create `specs/<feature>/`; a history.md header only with `history: always` (otherwise specify creates it once the size is known); error if it exists | dir (+ history.md header) |
| `get_feature_state` | Derived phase, status (with `close_blocked` — the gate's problems — when the status is `close-blocked`), size tier (S/M/L from spec.md), rigor and process level, `keys`, artifacts, task/bug counts, acceptance round, final review (verdict, reviewed commit, stale, cap), phase card | — |
| `get_next_actions` | Available actions + phase card; `stop` (from phase 4: `{stop: false, next, skill, tasks}` or `{stop: true, why, waiting}`; `null` before a first task is done and when closed) and `waiting` (`{task, on, settled}` per blocked task, `{ask, tasks}` per open question); refreshes `context.md` | context.md |
| `advance_phase` | Validate leaving `from_phase`: derived phase is `from_phase` or already `from_phase+1`, named artifacts and next prerequisites exist; 5→6 is the close gate (below) | — |
| `project_status` | Constitution / git-conventions / merge-checklist present, `constitution_state` (principles answered, rigor key, graduation), rigor and compliance, `profile` (the rigor's keys: template, unset, differs), `delivery` (what is unanswered), epics, hints, ADR directory, feature count, legacy state file present? | — |
| `project_set_constitution` | Confirm `specs/constitution.md` matches the claimed status | — |
| `list_features` | Every feature's derived state | — |
| `reopen_feature` | Feature is closed on disk → branch hint; reopening is materialised by an open bug in bugs.md. A `close-blocked` feature is refused with its `close_blocked` list — it is not a reopen | — |
| `close_feature` | The close document's own checks (`_close_doc_problems`: a close doc with `## Architecture Decisions`; `change-record.md` at rigor regulated, P3 or Security high) plus the close gate (below). On success returns `facts` (with `waivers`: each honoured `waiver` row — id, rule, subject, the owner's words), the claimed-unverified list and `facts_md` — the `## Facts` block with the feature's commits by kind from git (`- Commits by kind: …`, before the close commit — what `loop_report` reads once a squash merge has removed the commits), ending in `- Gate: passed <time> at <commit>` | — |
| `update_artifact` | Named artifact exists (present/verified) or does not (absent) | — |
| `auto_detect_features` | Derived state of all features; flags legacy `state.json` | — |
| `loop_report` | Every closed feature (a close document), or the one named, and the totals: final-review rounds (all, and those whose reviewed commit changed), acceptance rounds, bugs — from the files; commits by kind — the subject's first word after the prefix names the feature, the prefix the kind (`references/commits.md`), from `git log --all`, else the summed `- Commits by kind:` lines of the close documents and `change-record.md` (they also win over a smaller git count after a squash); lines by class — paperwork (`specs/`), documentation (`adr_dir`, `design_dir`, `agents_file`, `changelog`), test (a `[TEST]` task's file or test naming), product — from the base branch's first-parent commits that add the feature's `spec.md` or add or change its close document (a merge, squash or direct commit; `<push_remote>/<branch_source>` preferred), else the branch against its merge base; declared against measured size (product and test files on the file-count row of `sizing.md`). A figure without a source carries the reason: `no git`, `branch gone`, `no commits found` | — |
| `next_id` | Scan files (archives included), return next id for kind BUG / T / BF / AC; ADR → next 4-digit number in the project's ADR directory (`adr_dir` in git-conventions, else docs/adr, docs/decisions, …); EPIC → next number in `epics_dir` | — |
| `acceptance_freeze` | SHA-256 of every file named on a `[TEST] [AC-###]` task → `evidence/acceptance-freeze.json`; additive; a changed frozen file is an error unless `refreeze=true` with the user's reason (`test_freeze: diff` reports instead of refusing; `off` freezes nothing). `red_results=<JUnit / TRX files or globs>` records the failing run per AC — the acceptance tests run without the implementation: before it is written, or with it reverted (`git stash` the implementation files, run, `git stash pop`). Read at every `test_freeze` value. A run in which no acceptance test of the feature fails is refused ("not a failing run"); a test that passes in the failing run is returned in `never_failed` and blocks the close until a run in which it fails is recorded | evidence/acceptance-freeze.json |
| `acceptance_status` | AC matrix from spec.md (`**AC-###** … Verify: <level>`), tasks.md tags and JUnit/TRX result files (test names carry the id): pass / fail / missing / deferred (e2e) / manual, regressions (failing untagged tests; `flaky=` names the ones the owner ruled out), frozen tests changed → Result PASS / FAIL / STOPPED. With `acceptance_run: after-review` a deferred criterion also keeps the result from PASS | — |
| `diff_scan` | Branch diff vs base (`branch_source`): merge conflicts (`git merge-tree`), conflict markers, private keys, secret assignments, AWS keys, focused tests, debugger, TODO/FIXME, forbidden files (.pfx/.pem/.key/.bacpac/.env), files > 1 MB, changed files not named in spec/plan/tasks; `behind-base` (`sync_before_review`), `missed-trigger` (`trigger_paths`). Checks about the tests themselves — `skipped-test` (a skip marker added in a test file), `tests-removed` (a file loses more test definitions than it gains), `test-file-deleted` (a deleted test file that was not moved): warnings, errors under rigor regulated. A `waiver` row lifts a `check` the same way, except `merge-conflict`, `conflict-marker`, `private-key`, `aws-access-key`, `secret-assignment`, `forbidden-file`. specs/ excluded; on trunk the scan starts at the feature's spec commit | — |
| `lint_artifacts` | Every finding names its `rule` (the rule function without `_rule_`); a decisions.md `waiver` row (`rule: <id>[ · <subject>]`, Source `user …: "<words>"`) turns that rule's errors into warnings with `waived_by` — never the record-integrity findings (`waivable: false`), and lint warns about a row that lifts nothing. Schema lint: status vocabulary (open/in-progress/claimed/verified/superseded; legacy resolved/fixed = warning), Verified-by on verified, Evidence on claimed, ascending ids, summary rows and totals, history header, review-final.md rounds (Verdict + Reviewed-commit, numbering), acceptance.md rounds (Result + Commit), ACs (ids, Verify level, a `[TEST] [AC-###]` task each), spec.md Size line, close doc Architecture Decisions section and `## Facts` block. Tests: a done `[TEST]` without a recorded failing run (a `*-red*` file or `red_results`, by process level; a `[SEC]` test always) or without a `*-green*` file, a RED file that shows no failing test (error), a test that passed in the failing run (error), frozen tests changed, `**Tests-by**:` missing or naming an implementer with `test_author: fresh` / `other-agent`. Rigor: an unknown `rigor:` value, a spec lowering the rigor without a ruling, under regulated a key written weaker than the regulated value (`final_review`, `test_freeze`, `ci_before_pr`) and a spec without ACs. Also the profile keys' rules, security level (`compliance: baseline`), epic and design-doc links; blocked tasks and open `ask` rows (tag grammar, reference exists and is still open, `env` evidence) | — |
| `timestamp` | UTC now, ISO 8601 | — |
| `history_guard` | A history.md entry mentioning `phase` exists and is newer than the last commit touching the feature; history off → ok | — |
| `append_history` | Append one fixed-field entry (timestamp \| phase \| skill \| agent; Artifacts, Tests, Evidence, Commit, Note ≤ 25 words) with the real UTC time | history.md |
| `archive_feature` | Make the folder cold: history entries → `history-archive.md`, verified / superseded bugs → `bugs-archive.md`, review rounds before the latest → `review-archive.md`; moves, never deletes. On a closed feature `evidence_remove` lists oversized result files and images not to be committed (no evidence file is changed) | the `*-archive.md` files, context.md |

> Hermes prefixes tools with `mcp_spec_kit_`; Claude Code with `mcp__spec-kit__`.

## Phase derivation

| Files under `specs/<feature>/` | Derived phase / status |
|---|---|
| no `spec.md` | 1 specify / `new` |
| `spec.md`, no `plan.md` | 2 plan |
| `plan.md`, no `tasks.md` | 3 tasks |
| `tasks.md` with a planned task (`T###`) pending — with or without `bugs.md` — no close doc | 4 implement |
| all tasks `[X]`, or `bugs.md` present and every planned task `[X]` (bugfix tasks may be open), no close doc | 5 test |
| `close.md` (+ `change-record.md`), no open bug | 6 / `closed` |
| close doc + `bugs.md` with open or in-progress bug | 5 / `reopened` |
| close doc with a `## Facts` block but no `Gate: passed` line, and the close gate is shut | 5 / `close-blocked` — the close did not pass; `close_blocked` lists why. Not a reopen |

A close document without `## Facts` (a feature closed before the gate existed) stays `closed`.

## The close gate

One list (`_gate_problems` in `speckit/review.py`) behind `advance_phase(5→6)`, `close_feature`,
`get_next_actions` and the derived status:

- every task done (a dropped task is marked `[X]` with its ruling);
- no bug open, in-progress or with a status the parser does not know; a verified bug carries
  Verified-by (a `claimed` bug may close and is listed as unverified);
- the acceptance tests frozen, unless `test_freeze: off`;
- no test that passed in the failing run;
- the acceptance round, when spec.md has ACs — at every process level: present, PASS, with a
  Commit, no code commit after it; with `acceptance_run: after-review` also no criterion
  deferred and no manual criterion without the user's quoted confirmation in its row;
- the final review: READY / READY-WITH-FOLLOWUPS, no code commit after its Reviewed-commit,
  `**Approved-by**:` where required, inside `review_max_rounds`;
- `ci_before_pr: required`: the latest review or acceptance round cites a `ci:<run>`;
- rigor regulated: `lint_artifacts` has no error (a waived rule's findings are warnings).

With `acceptance_run: after-review` the review is checked before the acceptance round. A close
that passes gets the `Gate: passed` line in the close document's `## Facts` block and stays
closed: later changes of rigor or keys do not reopen it.

## Profile keys

Optional keys in `specs/merge-checklist.md` and `specs/git-conventions.md`, parsed by `_keys()`
(`KEY_SPECS`, plus the `lanes` and `trigger_paths` blocks). An absent, commented or placeholder key
reads as its absent value (the third field of its `KEY_SPECS` entry, the **Absent** column of
`src/references/rigor.md`); an unreadable value is a lint warning.
The state carries them as `keys` (with `set` and `invalid`), the phase card lists the ones written.

| Key | Read by |
|---|---|
| `acceptance_run` | `get_next_actions` (review before acceptance), the 5→6 gate's order, the phase card |
| `review_max_rounds` | `final_review.code_rounds / cap / at_cap`; action `owner_decision`; `**Cap-decision**:` (lint; rigor regulated: the close gate) |
| `lanes` | staleness of review and acceptance rounds (`stale_lanes`): docs in no lane stale nothing, code in no lane stales every lane; without the key any code commit outside `specs/` stales a round |
| `premerge_findings` | lint of the review's finding rows against `BF-###` tasks |
| `test_freeze` | `acceptance_freeze`, `acceptance_status.frozen_changed / changed_since_red`, lint, the close gate (tests never frozen) |
| `test_author` | optional; `self` when absent. `fresh` / `other-agent`: the `[AC-###]` and `[SEC]` tests are written by an agent that sees the spec and the contracts, not the implementation — lint asks for `**Tests-by**: <agent>` in the tasks.md header and compares the name with the implementers (warning; error under rigor regulated) |
| `ui_acceptance` | optional; `manual` when absent. `e2e`: UI acceptance criteria are run by the project's e2e platform (`acceptance_e2e`, e.g. Playwright) instead of walked by a person — no per-criterion reason, no limit of two; `manual` stays for what no tool can judge |
| `checks` | optional block: the project's own quality commands in any language — `name: phase \| tail \| review → command [→ block \| warn] [→ paths=…]`. The output is saved as `evidence/<phase \| final>-check-<name>.txt` with `RESULT: PASS \| FAIL` first; a failed or never-run `block` check keeps the close gate shut, `warn` is a lint warning |
| `final_review`, `evidence_images` | lint of the latest round header and of `evidence/` |
| `demo_checkpoint`, `demo_walk` | lint: a `[DEMO]` task; assumptions still waiting for the demo (human) or the e2e run's evidence file (e2e) |
| `trigger_paths`, `sync_before_review` | `diff_scan`: `missed-trigger`, `behind-base` |
| `ci_before_pr` | the close gate |
| `regen` | shown on the phase card; the implement tail runs it |
| `e2e_env`, `run_local`, `deploy` | `project_status.delivery` (what the constitution still has to ask); lint: an e2e AC nothing can run |

`project_status.profile` returns the values the constitution writes for the project's rigor
(`PROFILE_TEMPLATE` — the same table as `src/references/rigor.md`; `test_skills.py` checks they
agree), which of them are unset and which differ. `close_feature` returns `facts` and `facts_md`.

## Blocked tasks and the stop answer

A task that cannot complete does not stop a feature. The open task line carries one tag —
`[BLOCKED: BUG-<n>]` (it needs that bug's fix), `[BLOCKED: D-<n>]` (it needs the answer to an open
`ask` row of `decisions.md`) or `[BLOCKED: env]` (the environment would not start) — and the
server derives the rest:

| Output | Where | Meaning |
|---|---|---|
| `open_tasks: {ready, blocked}` | `get_feature_state` | open tasks that can be done now, and those waiting on a reference that is still open |
| `held_bugs` | `get_feature_state` | open bugs that an open `ask` row names (`BUG-NNN` in the row): whether the feature fixes them is the owner's answer, so the bugfix chain and the `bugfix` action leave them out |
| `waiting` | `get_feature_state`, `get_next_actions`, one line of `context.md` | `{task, on, settled}` per blocked task; `{ask, tasks}` per open question. `settled`: the bug is no longer open or the question is answered — the tag is removed and the task taken up |
| `· N blocked` | the phase card's task line | only when not zero |
| `stop` | `get_next_actions` | the first matching row below |

| Situation | `stop` |
|---|---|
| before phase 4 · closed · phase 4 with no task done | `null` |
| the final review at its cap, AWAITING-OWNER, or missing a required approval | stop |
| an open task that is not blocked, or blocked on a settled reference | go on — `spec-kit-implement`, those tasks |
| a bug open or in-progress that no open question names | go on — the bugfix chain |
| every open task waits on an open `ask` or `env`; the only open bugs are named by an open `ask` | stop — each task and bug with what it waits on |
| phase 5: the final review, the acceptance round or the close is due | go on — `spec-kit-review` / `spec-kit-test` / `spec-kit-summarize`, in the order `acceptance_run` sets |
| phase 5, `acceptance_run: after-review`: the round waits only for the user's words on manual criteria | stop |
| phase 5: the gate shut only by `ci_before_pr` and `always_push` is neither `true` nor `until-pr` | stop — the push is the owner's |
| phase 5: the gate shut for another reason | go on — clear the gate |

A question is closed only by `answered D-<n>` in its last cell where D-<n> is a `ruling` row. A
review or a round is never listed in `available_actions` while a task is open, while the only open
bugs are held, or while the review waits on the owner (`owner_decision` is listed first then), so
`stop` and the actions do not disagree. Phase 4 holds while a planned task is open, blocked or not: the tail, the review and the
acceptance round do not run for half a feature. A blocked task that will never be done is marked
`[X]` with `dropped — D-###`, naming the owner's ruling. The answer overrides no BLOCK, STOP or ASK
of a skill.

## Bug tracking

File-based, deliberately. `bugs.md` is the single source of truth; only `spec-kit-test` writes it.
The server never edits bugs.md — it reads it for derivation, `next_id`, `lint_artifacts` and
`close_feature`. Status vocabulary and the oracle rule: `src/references/evidence.md`.

## Legacy state.json

Ignored. `project_status` and `auto_detect_features` report `legacy_state_file: true` when one
exists — delete it and add `specs/.spec-kit/` to `.gitignore` (the gitignore template does).

## Tests

Three suites. Run them with the Python that has the mcp SDK (`mcp<2`) and `pyyaml` —
`~/.hermes-venv/bin/python3`, the venv `install.sh` creates:

```bash
cd spec-kit-mcp-server
~/.hermes-venv/bin/python3 test_units.py      # the speckit package imported directly: settings, parsers, lint rules, diff checks — under a second
~/.hermes-venv/bin/python3 test_workflow.py   # through the MCP tools: derivation, validation, close/reopen, next_id, lint, timestamp, history_guard, acceptance — in temp projects with real files
~/.hermes-venv/bin/python3 test_skills.py     # skill/template/reference consistency, tool-name drift
```

`test_units.py` also starts under a Python without the mcp SDK, but then skips its tool-level
checks (it prints "skipped: the mcp SDK is not installed for this Python") — a green run there
has not exercised the tools. `test_server.py` runs `test_units.py` and `test_workflow.py`.
