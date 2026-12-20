# Rigor — mvp / standard / regulated (per project)

`ceremony = rigor (project) × size (feature, sizing.md)`, plus the gates a feature's own content
fires: a `[SEAM]` task → a probe; with `compliance: baseline` the `**Security**:` level
(compliance.md). `rigor:` in `specs/git-conventions.md`, set by the constitution (Level 0); absent →
`standard`. A spec may raise it (`**Rigor**: regulated`); lowering it needs a `ruling` row in
`decisions.md` that names Rigor and quotes the owner — without one the server keeps the project's
level and lint errors. Under `regulated` a key written weaker than the regulated value
(`final_review` below `other-model`, `ci_before_pr` with a pipeline, `test_freeze: off` — `diff` and `hash`, `other-model` and `other-agent` are each allowed) is a lint error, an absent
`final_review` still means another agent, every size needs `change-record.md`, and a lint error blocks the close (`close_feature` refuses) unless waived (Waivers, below). `lean` and `strict` in older files read as `mvp` and `regulated`. `regulated`
carries `compliance: baseline` unless the project writes `compliance: none` — the owner's choice to keep
regulated change control (change record, another agent's review, clean lint) without the security
profile; `project_status` and the phase card say so, so it is never silent.

## Level 0 — context (constitution, asked first, both modes)

| Who / stakes | Rigor | Doc scale | Compliance |
|---|---|---|---|
| hobby · learning · experiment | **mvp** | small | none |
| indie / solo product · a product before launch (lifecycle prototype) | **mvp** — `graduation:` in the constitution says what moves it to standard (paying users, production data) | small; the MVP may be one light epic | none · baseline with personal data |
| startup / small team (2–5) | **standard** | small or platform | baseline with personal data |
| established product / platform / a team inside an enterprise (6+, several deployables) — the organisation's own policy (branch protection, required reviewers, release process, tracker) is recorded as it is, never replaced | **standard** | platform | baseline |
| regulated / safety-critical / audited changes (trait) | **regulated** — forced | platform | baseline — forced |

A rigor change applies to features specified after it; a spec may pin its own.

## Principle defaults — purpose matrix → rigor → traits (the stricter wins; mvp may relax the matrix)

| Principle | mvp | standard | regulated |
|---|---|---|---|
| 1 Testing | C (libraries: B) | matrix | A |
| 2 Linting | C — framework defaults | matrix | A |
| 3 Architecture | C / A1 — YAGNI | matrix ⭐ | matrix ⭐ + architecture tests |
| 5 Git workflow | A — trunk | matrix | B — branch + PR |
| 6 Documentation | C | matrix | A / B |
| 9 Code review | C | matrix | A |
| others | matrix | matrix | stricter of matrix and A |

## Process level — P1 light · P2 normal · P3 full (`rigor × size`)

| Size | mvp | standard | regulated |
|---|---|---|---|
| S | P1 | P1 | P2 |
| M | P1 | P2 | P2 |
| L | P2 | P3 | P3 |

Phase card `process: P2`; compliance adds security evidence on top. Regulated × M is P2: what
an auditor samples under `regulated` does not depend on the level (change record at every size,
another agent's review, the acceptance round, a clean lint), and the risk brings its own gates —
at `**Security**: medium | high` the pre-implement review is the full one, with the devil's
advocate by a different agent (`compliance.md` §6 adds the rest). P3 is for size L. How spec, plan and tasks are
committed follows the size alone (sizing.md).

| Practice | P1 | P2 | P3 |
|---|---|---|---|
| Branch | mvp: trunk (`blocked_branches: none`, Principle 5 = A) · else feature branch | feature branch | feature branch + PR |
| TDD | from Principle 1 (mvp: never asked; C → test-after) | from Principle 1 | RED/GREEN every phase |
| RED / GREEN evidence (what a file holds and when a result file replaces it: `evidence.md`) | none — one GREEN (or `ci:`) | one RED for a phase with an `[AC-###]` test or a `[SEAM]`; **sizes S and M: one RED and one GREEN for the whole feature** | RED + GREEN per phase (sizes S and M: for the whole feature) |
| Probe per `[SEAM]` | mvp: recommended · else required; a seam fixture names its probe file | required (rigor mvp: recommended) | required |
| Commits | implementation in ONE commit; lint once before it | per phase; lint + history guard at phase end | per phase; lint before every commit |
| Pre-implement review (the one statement of this rule; the phase card prints the result) | skip — Security medium / high: lite | lite — rigor regulated with Security medium / high: full | full |
| Devil's advocate | pre-implement: optional · final: **required**, inline by the reviewer | pre-implement: **required** · final: optional | both **required**, by a **different agent** (the other agent, else a separate sub-agent) · a feature review's objections are never capped at any level (an epic review's cap is the epic skill's own) |
| Acceptance — every feature with ACs, every level: a recorded round (`acceptance.md`, Result + Commit); a manual criterion carries the user's quoted words inside it | ONE round, no loop | by `acceptance_run` | by `acceptance_run`, + `ci:<id>` |
| Final review | ≤ 30 lines: checklist + diff scan, one line per section, the floor's oracle quoted | exceptions only, ≤ 80 lines; round N+1 records the delta | ≤ 150 lines; regulated L: named human `**Approved-by**:` |
| Close (depth follows the process level, not the size) | short `close.md`: no gap table, only the ⚠️ / ❌ items named; change record optional, AGENTS.md patch, ADR only if obvious; health = the server's; ONE confirmation at most | `close.md` with the gap table's exceptions (the rows that are not ✅) + change record; health = the server's | `summarize`: the full gap table (every FR / story / SC / entity / contract) + change record; health = the gap table's |
| `history.md` (when `history:` is not set) | off | off — timeline from git at close | on |
| Cold at close (`archive_feature`) | history, verified bugs, earlier rounds → `*-archive.md` (forensics only); oversized result files and uncommitted-by-rule images listed for removal, no evidence file changed (`evidence.md`, Cold evidence) | same | same; lint warns at 40 KB live |
| Engineering guidelines | mvp: one line · else MUSTs → merge-checklist P-items | MUSTs → P-items | + architecture tests |

Lint warns past the line caps and at 40 KB per live file; `next_id` reads the archives.

## Keys the constitution writes per rigor

In `specs/merge-checklist.md` unless marked *(gc)* = `specs/git-conventions.md` — each key is read
from that one file (lint warns when it is written in the other). This table is the one place the
values per rigor are written down; the server's copy is checked against it. An absent key keeps
the behaviour in the **Absent** column, so an existing project changes only when it adds the key.

| Key — what it decides | Absent | mvp | standard | regulated |
|---|---|---|---|---|
| `acceptance_run` — when the acceptance round runs | `before-review`: the accept loop, then the final review | `after-review`: final review → one fix batch → ONE round on the final code commit (read from CI when `review_run: ci`) | `after-review` | `after-review` |
| `review_max_rounds` — final-review rounds before a human decides; round 2+ is the delta; non-blocking findings are offered as "defer" first | unlimited | 1 | 2 | 2 — at the cap with a CRITICAL / HIGH open, a named human decides |
| `final_review` — who runs the final review (`self-check` · `fresh` · `other-model` · `other-agent`) | P1 `self-check` · P2 `fresh` · P3 `other-agent` | `fresh` | `fresh` | `other-agent` (`other-model` allowed); the round header names the model |
| `premerge_findings` — where a final-review finding is tracked before the first merge | `bugs`: a BUG entry and the bugfix chain | `tasks`: a `BF-###` task + a row in the round's findings table (fix commit, verified by) | `tasks` | `tasks` |
| `test_freeze` — the guard on `[AC-###]` tests after RED | `hash` | `off` | `diff`: the reviewer reads their diff since RED | `hash` |
| `test_author` (`self` · `fresh` · `other-agent`) — who writes the `[AC-###]` and `[SEC]` tests: `fresh` / `other-agent` = a sub-agent or second agent that sees the spec and the contracts, never the implementation; tasks.md names it in `**Tests-by**:` (lint). Optional at every rigor — the constitution asks once | `self` | not written | asked | asked |
| `ui_acceptance` (`manual` · `e2e`) — how a criterion about the running UI is accepted: `e2e` = by the project's e2e platform (`acceptance_e2e`: Playwright, Cypress, …), with no per-criterion reason and no limit of two; `manual` stays for what no tool can judge (`acceptance.md` §1). Needs an e2e harness (lint) | `manual` | asked when the project has an e2e harness | asked | asked |
| `demo_checkpoint` (`off` · `ui` · `always`) — a `[DEMO]` task ends the first implement phase (`ui`: a feature with a UI criterion; `always`: every feature); assumptions marked `Confirm at: demo` are confirmed in bulk | `off` | `ui` | `ui` | `ui` |
| `demo_walk` — who walks the slice at the `[DEMO]` task: `human`, or `e2e` — the project's e2e platform (`acceptance_e2e`, e.g. Playwright) runs the slice against the running app | `human` | `human` · `e2e` when the project has an e2e harness (`e2e_env`) and the owner chooses it | same | same |
| `checks` — the project's own quality commands, any tool and any language: `name: <phase \| tail \| review>[, …] → <command> [→ block \| warn] [→ paths=<globs>]`. `phase` = after each implement phase's GREEN · `tail` = once, in the implement tail · `review` = the final review's mechanical step. A summary of the output (command, exit code, what failed — `evidence.md`) is saved as `evidence/<phase \| final>-check-<name>.txt` with `RESULT: PASS` or `RESULT: FAIL` on its first line; a re-run overwrites the file — a FAIL file blocks until it is replaced. `block` (the default): a failed or never-run check keeps the close gate shut and is a lint error — phase checks from the first finished task, tail and review checks once every task is done; `warn`: a lint warning. With `paths=` a never-run check is reported by `diff_scan` only (it knows what the diff touches), not by the gate. A feature that is already closed is never asked for a check added later. What the constitution's Linting, Architecture and Dev-toolchain principles and the git conventions demand is written here, so it is run and not just stated | none — only the tail's build / test / lint | the constitution proposes them from the toolchain it detects; the owner sets when and how strict | same | same; `block` recommended for every check |
| `lanes` — name → paths → commands; a commit re-runs and stales only the lanes it touches; docs in no lane stale nothing, code in no lane stales every lane | one lane: any code commit stales every run | unset | set when detected | set |
| `trigger_paths` — security / seam / ui / migration globs the diff scan checks against what the spec declared | no check | unset | unset | set; a mismatch blocks |
| `sync_before_review` *(gc)* — implement ends by taking in the base branch; drift is not a bug | `none` | `merge` | `merge` | `merge` |
| `regen` — the command that regenerates derived files, run in the implement tail after the sync | none | when the project generates code | same | same |
| `ci_before_pr` *(gc)* — the pipeline passes on the branch before the PR is opened | `optional` | `optional` | `required` when CI exists | `required` |
| `evidence_images` — screenshots in git | `commit` | `external` | `external` | `commit`, only what a manual AC cites |

Specs and docs never stale a run; a green `ci:<id>` on unchanged code is cited, not repeated
(`review_run`). `bugs.md` stays the place for user-reported bugs, acceptance failures and everything
after the first merge, whatever `premerge_findings` says.

**Who reviews** is the `final_review` row, here only: `self-check` — the implementing agent's
checklist round · `fresh` — the other agent or a fresh-context sub-agent, never the implementing
context · `other-model` — another agent, or a fresh-context sub-agent on a model that implemented
nothing; another model of the same family counts (Sonnet reviewing Opus), the same model does not —
the implementing models are tasks.md's `**Implemented-models**:` and the commits' Co-Authored-By
trailers · `other-agent` — an agent that did not implement. When the row asks for `fresh`,
`other-model` or `other-agent` (written, or by level when the key is absent) and no such reviewer is
available: STOP and ASK the owner — a self-review is never relabelled.

## Waivers — the owner lifts one rule for one feature

A rule that cannot be met truthfully, its gap accepted by the owner: a `waiver` row in that feature's
`decisions.md` — Taken `rule: <id>[ · <subject>]`, nothing after it (a finding's `rule` or diff_scan `check`; an id
subject narrows to findings naming one of its kind), Source `user (<date>): "<words>"`. Its errors
become warnings naming the row, at every rigor; the close lists it in its facts and change record.
Never a false record instead. Not waivable: `waivable: false` findings (the record itself is wrong),
conflicts, secrets, forbidden files, the close gate's own checks.

## Floor — never below, at any rigor

A spec exists · something **not written by the agent** shows it works (test output, `ci:`, or the
user's quoted words) · a spec with ACs has one recorded acceptance round (the Acceptance row) ·
the diff scan (secrets, conflict markers) runs — on trunk it scans from the feature's spec commit ·
the close patches AGENTS.md. Regulated + size L: `**Approved-by**:` a named human (gate).

## Test-after (Principle 1 = C) — TDD bypassed by the user: `acceptance.md` §4

tasks.md header `> **TDD**: test-after (Principle 1 C)`; implement writes code, then the tests
for the phase's ACs and regressions; `evidence/<phase>-green.txt` only, no RED file;
`acceptance_freeze` after GREEN (unless `test_freeze: off`). Lint does not ask for RED files —
except for a `[TEST] [SEC]` task, whose failing run is taken by revert (implement procedure).
