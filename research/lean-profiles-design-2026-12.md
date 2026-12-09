# Lean profiles — mvp / standard / regulated: design

> **Status:** implemented on `feat/lean-profiles` (2026-12-07, steps 1–8 of §9, one commit each), then
> hardened on 2026-12-08 after three adversarial reviews: one close gate, fail-closed parsing, test-integrity
> checks, the failing run by revert, `test_author`, status `close-blocked` (CHANGELOG, first Unreleased
> section; what newly blocks an existing project: `migration.md`). Three test suites green. The installers have not been run. Designed against `feat/compliance-baseline` at `a64127a`. Evidence: 27 features of the `oesgpoint` repository read in full (521 logged bugs, 65
> final-review rounds, 77 acceptance rounds), plus that repository's git history.

## 1. Constraints set by the owner

1. spec-kit stays a general workflow; sizing, rigor and optional TDD are deliberate.
2. Three profiles: `mvp`, `standard`, `regulated`. `regulated` replaces `strict` and must stay
   usable as ISO/IEC 27001 change evidence.
3. No existing skill, artifact or MCP tool is removed. Leanness comes from defaults, chaining and
   gates that fire on a trigger.
4. Clarify and the pre-implement review stay separate steps.

One more constraint comes from the repository itself: `test_skills.py` enforces a size budget on the
skill set (260 KB today, per the CHANGELOG). The owner raised it to **350 KB** for this work
(2026-12-07). The one-screen limit of 60 lines per `SKILL.md` is unchanged, so new procedure text
goes into `references/`, and mechanical rules go into the server, not into prose.

## 2. What the evidence says

| Step | Yield in the Nov–Dec features (16 features, 196 bugs) |
|---|---|
| Pre-implement review with a fresh-context devil's advocate | About 83 of 97 top-severity findings were real, before any code. Four objections that were deferred came back later as majors |
| Final review, round 1 | 68 bugs: the main defect finder |
| Final review, rounds 2+ | 71 bugs, at least 44 caused by earlier fixes; no HIGH in code that existed at round 1 |
| Acceptance rounds | 77 rounds, none failed on a code defect; more than 50 were re-runs after a fix |
| First walk of the running app (browser or real dependency) | 15 bugs, mostly major, all behind green tests. Repeat walks found none |
| Health score | 100 % almost everywhere, including before many further bugs |

In the nine Sep–Oct features (325 bugs) the owner found 54 % of the bugs by using the app, and 54 %
were logged after the first close. Tests passed while the app was broken in both periods: fixtures
invented the other system's behaviour, component specs called methods instead of the DOM.

Cost drivers that are not defects: the owner was asked about 25 questions per feature, took the
recommended option in 72 % of rulings, and about a third were process logistics; eleven agent
assumptions in four features were reversed late; each "fix it now" on a non-blocking finding reopened
acceptance and review.

## 3. Already in the toolkit — not proposed again

- `review_run: local | ci | pr`, `ci_jobs`, `ci_queue`, `ci_status`, `pr_checks` (merge checklist).
- No re-runs when only specs or docs changed since a green `ci:<id>`.
- AC matching scoped to the feature's own `[TEST] [AC-###]` files.
- MEDIUM findings do not block: `READY-WITH-FOLLOWUPS` already exists.
- TDD is not asked per feature when the constitution has Principle 1.
- Rigor lean defaults the size to S and asks only when a signal says M+.
- `compliance: baseline` with a per-feature `**Security**: none | low | medium | high` level, `[SEC]`
  tasks, a threat model and a named human approver for `high`. This is already a gate that fires on a
  trigger; the design below reuses it instead of adding a parallel "authz trigger".

## 4. Changes

Every new key keeps today's behaviour when it is absent. "Template" means the value the
constitution writes for a new project.

| # | Change | Key (absent = today) | Template: mvp / standard / regulated |
|---|---|---|---|
| C1 | Profile names | `rigor: mvp \| standard \| regulated`; `lean` and `strict` read as aliases, also in `**Rigor**:` | — |
| C2 | Regulated implies compliance | `rigor: regulated` forces `compliance: baseline` (today: suggested) | — |
| C3 | Size is length when compliance is on | With `compliance: baseline` the sizing row "security, auth, money, deletion, tenant, personal data → L" no longer raises the size; the `**Security**:` level carries that risk. With `compliance: none` the row stays | — |
| C3b | The review follows the risk, not the size | At P1 the pre-implement review is skipped, except for Security medium or high, which gets the lite review with its devil's advocate. Without this, C3 would let a small authorization change skip the step with the best yield | — |
| C4 | Missed-trigger check | `trigger_paths:` in the merge checklist (`security`, `seam`, `ui`, `migration` → globs). `diff_scan` compares the diff with what the spec declared: security paths with `**Security**: none \| low`, seam paths without a `[SEAM]` task, UI paths without a `manual` or `e2e` AC, migration paths without a rollback line | unset / unset / set; a mismatch is a warning, in regulated a blocking finding |
| C5 | Chained framing for M | Sizing: specify → plan → tasks in one commit for S and M; L per phase. The chain stops at clarify when markers remain | all |
| C6 | Legacy constitution without Principle 1 | Tasks asks once and offers to record the answer as a constitution amendment | all |
| C7 | Blocking questions and bulk confirmation | `decisions.md` gains `Confirm at`. Blocking: data model, external contract, security model, destructive operation, invented scope, deferring a HIGH or security objection of a devil's advocate. Everything else is an assumption confirmed at the demo or in the final review's owner round | all |
| C8 | Demo checkpoint | `demo_checkpoint: off \| ui \| always`; a `[DEMO]` task ends the first implement phase: the running slice is shown, assumptions marked `Confirm at: demo` are confirmed in bulk | ui / ui / ui |
| C9 | Fixture cites its probe | A fixture for a `[SEAM]` names its probe file; lint checks it. Fixtures carry no personal, production or licensed data | warn / warn / error |
| C10 | Implement tail | `sync_before_review: none \| merge \| rebase` (git conventions), `regen:` command (merge checklist); implement ends with the sync, regeneration and the local checks of the changed lanes, format check included. Drift from the base branch is not a bug | merge / merge / merge |
| C11 | One acceptance run | `acceptance_run: before-review \| after-review`. After-review: implement → final review → batched fixes → one acceptance round on the final code commit, read from CI when `review_run: ci` | after / after / after |
| C12 | Review convergence | `review_max_rounds:` (absent = unlimited). Round 2+ is the delta. The owner question on non-blocking findings lists "defer" first. A fix that adds behaviour beyond its finding gets the pre-implement devil's-advocate check on its plan round. At the cap with a blocker open: stop and ask; regulated needs a named human decision | 1 / 2 / 2 |
| C13 | Staleness by path | `lanes:` in the merge checklist (name → paths → commands). A commit re-runs and stales only the lanes it touches; specs and docs never stale a round | unset / set if detected / set |
| C14 | Pre-merge findings | `premerge_findings: bugs \| tasks`. Tasks: a final-review finding is a `BF-###` task plus a row in the round's findings table (fix commit, verified by). `bugs.md` keeps user-reported bugs, acceptance failures and everything after merge; log-before-fix is unchanged | tasks / tasks / tasks |
| C15 | Test freeze | `test_freeze: hash \| diff \| off`. The hash ignores whitespace; diff means the reviewer reads the AC tests' diff since RED | off / diff / hash |
| C16 | Reviewer | `final_review: self-check \| fresh \| other-agent`; the round header names the model | fresh / fresh / other-agent, model name required |
| C17 | CI summary and images | With `review_run: ci \| pr` the review writes `evidence/final-ci.txt` (per-job result, source commit). `evidence_images: commit \| external` | optional, external / optional, external / required, commit only what a manual AC cites |
| C18 | Close facts and the PR gate | Close and change record add a facts block: CI id, reviewer and model per round, who verified each bug, open follow-ups, unconfirmed assumptions. The health figure stays. `ci_before_pr: optional \| required` | optional / required when CI exists / required |

### What C11 and C12 change in the state machine

Today: implement → accept loop → final review → close. With `acceptance_run: after-review`:

| State | Route |
|---|---|
| all tasks `[X]`, changed lanes green locally | final review |
| review round with CRITICAL or HIGH | one fix batch → delta round (counts toward `review_max_rounds`) |
| review READY or READY-WITH-FOLLOWUPS, no fresh acceptance round | accept: one round on the final code commit |
| acceptance PASS and the review covers every code commit before it | must close |

The accept loop, `acceptance_max_rounds` and `accept [feature]` stay. The cost: a failing criterion
appears after the review, not before it. In 77 rounds this never happened.

## 5. Epic workflow alignment

The epic skill has no rigor scaling today and no mention of compliance, and features do not read the
epic's decisions.

| # | Gap | Change |
|---|---|---|
| E1 | The same four stages and four commits at every rigor | mvp: E1–E3 in one pass and one commit, E3.5 as one fresh-context pass with the devil's advocate inline. standard: as today. regulated: as today, the devil's advocate by another agent whatever the row count, the owner's approval quoted on GO |
| E2 | Small-scale projects get no `epics_dir`, so an MVP has no epic | The constitution offers a light epic to mvp projects: the MVP is one epic, its EACs are the MVP's success criteria, row #1 is the thinnest end-to-end slice |
| E3 | "First row must deliver something testable" | "Testable and demo-able". mvp: row N+1 is specified after row N's demo |
| E4 | Specify records `**Epic**:` but does not load the epic's `ED-###` or cross-feature rules | Specify, clarify and plan read them as rulings and do not ask again. Optional `**Feature defaults**:` line in `epic.md` (size ceiling, security floor, history) |
| E5 | C12 defers non-blocking findings, and nothing collects them across features | `features.md` gains `## Follow-ups` (id, from feature, finding, target row or dropped). The feature close writes there (no epic: the tracker and the change record). E6 cannot close with an unresolved row |
| E6 | Epic review rounds are unbounded and the reviewer is chosen by row count | `review_max_rounds` and `final_review` apply to E3.5; two NO-GO rounds → the owner rescopes or splits |
| E7 | `compliance: baseline` does not reach the epic | With baseline: each row carries its expected security level; the epic Security & Privacy table may not be empty; a `high` row makes the system-level abuse case (O3) a different agent's job. `docs/compliance.md` maps A.5.8 to the epic table |

Epic commits are specs only, so C13 never stales anything for them and `ci_before_pr` does not apply.

## 6. Constitution alignment

### Both modes

| # | Gap | Change |
|---|---|---|
| K1 | Level 0 recommends lean / standard / strict | hobby, learning, indie → `mvp`; startup → `standard` (`mvp` while the lifecycle trait is prototype); established → `standard`; regulated or safety-critical → `regulated`, forced, with `compliance: baseline` |
| K2 | The lifecycle trait `prototype` asks "what graduates it" but nothing records the answer | Record `graduation:` in the constitution. A rigor change applies to features specified after it; a spec may pin `**Rigor**:` |
| K3 | Step 7 writes rigor and the document scale only | It also writes the template values of §4 for the chosen profile, shown as one table for confirmation |
| K4 | Templates name lean and strict | Constitution header, git-conventions and merge-checklist templates use the new names and carry the new keys as commented lines |

### Greenfield (free-text and wizard)

| # | Gap | Change |
|---|---|---|
| K5 | An MVP is steered to "small, no epics" | Offer the light epic (E2) and name the first feature as the walking slice |
| K6 | CI and deployment are "TBD" until someone asks per feature | Ask once what the project will have: CI provider or none, base branch, merge style. With no CI, `ci_before_pr` and `review_run` stay local and the floor's oracle is the user's quoted words |

### Brownfield (existing codebase)

| # | Gap | Change |
|---|---|---|
| K7 | Detection names the CI platform for the summary only | Propose `review_run`, `ci_queue`, `ci_status` and candidate `ci_jobs` from the pipeline files found (GitHub Actions, Azure Pipelines, GitLab CI, Jenkins); propose `branch_source`, `blocked_branches` and `sync_before_review` from the default branch and merge history |
| K8 | Nothing maps the repository's layout | Propose `lanes` from the deployables found, and `trigger_paths` from migration, UI and authentication directories. All proposals wait for confirmation |
| K9 | A constitution that predates the principles makes Step 0 halt | `project_status` reports how many of the 12 principles and whether `rigor:` are present; the workflow offers an amendment that asks only the missing ones. Nothing is rewritten |

K6–K8 are what makes the workflow fit different git conventions, pipelines and deployments without
naming any of them in a skill.

## 7. Regulated and ISO/IEC 27001

`regulated` is strict rigor plus the baseline compliance profile. It is not the `formal` profile of
`docs/compliance.md`, which stays future work, and it does not make a project certified.

| Control | Evidence that must stay in the repository | Design item |
|---|---|---|
| A.5.33 Protection of records | CI runs expire in most providers, so a bare `ci:<id>` is not a record: the per-job summary is committed. The change record keeps the timeline that a squash-merge deletes | C17, change record unchanged |
| A.8.29 Security testing and acceptance | One acceptance round with a result per criterion; RED files for `[TEST] [SEC]` unchanged | C11 keeps `acceptance.md` |
| A.5.3 Segregation of duties | Review by another agent, model named; a named human for size L and for Security `high` | C16, unchanged gates |
| A.8.32 Change management | Change record at every size; rulings quoted; a review cap that escalates to a named human, never passes | C12, C18 |
| A.8.31, A.8.33 Environments and test information | Fixtures from probes are checked for production, personal and licensed data | C9 |
| A.8.25–A.8.28 | Spec Security & Privacy, plan, threat model, final review: unchanged; the diff is checked against the declared security level | C4 |
| Clause 9.1 | The health figure stays; the facts block adds what it does not measure | C18 |

## 8. Server and tests

- Rigor alias map; process-level table under the new names; phase card shows the new keys.
- State derivation for `acceptance_run: after-review`; staleness from `lanes`.
- `lint_artifacts`: probe citation, model name in round headers, CI summary file, `Confirm at`,
  follow-up rows, finding rows in `premerge_findings: tasks`.
- `diff_scan`: `trigger_paths` comparison. `acceptance_freeze`: whitespace-insensitive hash, modes.
- `close_feature`: `ci_before_pr`, the review cap's escalation, the facts block.
- `project_status`: principle count and rigor of an existing constitution.
- `test_workflow.py` gains a case per key with the key absent (today's behaviour) and present;
  `test_skills.py` keeps the one-screen and size budgets, and the Claude edition parity.

## 9. Order of work

Each step is one commit with both test files green and both installers run.

1. Raise the size budget in `test_skills.py` to 350 KB (and the "~55k tokens" note in `AGENT.md`);
   then C1, C2, K1, K4: names and aliases.
2. Every new key parsed and shown on the phase card, behaviour unchanged.
3. C10–C14: the tail.
4. C3–C9: framing, questions, demo, fixtures.
5. C15–C18: freeze, reviewer, evidence, close.
6. E1–E7: the epic.
7. K2, K3, K5–K9: the constitution.
8. `docs/compliance.md`, `user-guide.md`, `migration.md`, CHANGELOG.

### State of `feat/lean-profiles` (2026-12-07)

Steps 1–8 are committed, one commit per step, `test_workflow.py` and `test_skills.py` green at each.
The installers were not run from the branch: run `scripts/install.sh`, then
`scripts/install-claude.sh`, after review — they replace the toolkit every project on this machine uses.

Decisions taken while implementing, where the design left room:

- The review cap counts rounds with a new `Reviewed-commit`; a specs-only owner round does not count, and after a
  close only the reopen's rounds count.
- With `lanes`, code that no lane claims stales every lane (only docs stale nothing).
- A round past the cap carries `**Cap-decision**: <human> — "<words>"`; lint warns, rigor regulated blocks the close.
- `lanes` and `trigger_paths` are indented blocks under their key in the merge checklist (`name: globs → command`).
- `test_freeze` absent keeps the byte hash; with the key written the hash ignores spacing, blank lines and line
  ends but keeps indentation (owner, 2026-12-08), so existing `acceptance-freeze.json` files stay valid.
- At the cap the owner is asked on the first NOT READY round at `review_max_rounds: 1` (owner, 2026-12-08).
- One source of truth (owner, 2026-12-08): each key is read from one file and lint warns when it sits in the
  other; `rigor: regulated` implies baseline and no `compliance:` key is written; the constitution no longer
  restates the rigor or branch settings; `## Facts` is pasted into close.md only and the change record points at
  it; a finding is written once (its review row) and tasks and follow-up rows cite its id; the blocking-question
  list lives in preflight 6; the per-rigor key values live in `rigor.md` (the server's copy is test-checked).
- `demo_walk: human | e2e` (owner, 2026-12-08): the human walk at `[DEMO]` is optional when the constitution
  records an e2e platform; the e2e run's evidence file replaces it and `demo` assumptions move to the final review.
- At rigor regulated an incomplete finding row (no task, or no fix commit and Verified by) is a lint error.
- C9 (fixture cites its probe) has no key: a lint warning at mvp and standard, an error at regulated.
- The profile's key values live in the server too (`project_status.profile`); `test_skills.py` checks they match `rigor.md`.
- `## Facts` missing from a close document is a lint warning at rigor regulated only.
- With C18 changed as above, the facts block is no longer added to the change record (design: "close and change record").

## 10. First consumer: oesgpoint

After the install: `rigor: regulated`, `compliance: baseline`, `history: large` kept; the
constitution amended with the principles and its eight non-negotiables (K9); `lanes`,
`trigger_paths`, `review_max_rounds: 2`, `test_freeze: hash`, `acceptance_run: after-review` and
`regen:` in the merge checklist. `ci_before_pr` is already on a branch there.

## 11. Open points

1. An mvp project without compliance still gets size L from the security row (C3 only helps when
   baseline is on). Level 0 already suggests baseline for personal data; hobby projects keep the row.
2. Whether `after-review` should also be the template value for regulated. The evidence says yes.
3. The size budget is no longer a blocker at 350 KB (about 90 KB of headroom), but the text an agent
   loads per phase still matters: steps 3–7 should replace the rows of `rigor.md` that become keys
   and the parts of `sizing.md` that C3 and C5 supersede, not add beside them.
