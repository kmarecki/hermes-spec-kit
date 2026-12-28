# spec-kit-review — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## Mode detection
```
close doc exists, server status closed           → closed-review (report only, no round)
close doc exists, status close-blocked            → final (the close did not pass; a round is allowed)
tasks.md exists AND no implementation code        → pre-implement
every task [X] AND code AND no close doc          → bugs.md open/in-progress? REFUSE ("bugfix first") : final
both match → ASK which; undetermined → ASK
```
SIZE from spec.md. REVIEWED_COMMIT = `git rev-parse --short HEAD` before anything else.
BASE = `branch_source` in git-conventions (the one base-branch key), else main.

## Reviewer
Who runs the final review — by the `final_review` key, by process level when the key is absent,
and what to do when the reviewer it asks for is not available (STOP, ASK) — is the `final_review`
row and *Who reviews* of `spec-kit/references/rigor.md`; it is not restated here. How the round is
labelled: `Implemented-by` = every implementing agent (`spec-kit/references/evidence.md`); an agent
not among them → `review:<agent>` · a **fresh-context sub-agent** (Claude Code: the Agent tool)
given ONLY this procedure, the feature path, BASE and the project rule files — never the
implementation transcript → `self-review by <agent> (fresh context: yes)` — with `final_review:
other-model` it runs on a model that implemented nothing (Claude Code: the Agent tool's `model`, e.g.
Sonnet when Opus implemented; tasks.md `**Implemented-models**:` lists the implementers) · the implementing
context (`self-check`) → `self-review by <agent>`. A self-review opens the merge gate; it never
verifies a bug. With the key written every round header names the reviewing model:
`## Round N — <date> — review:<agent> · model: <model id>` — two reviews by the same model are
one opinion, and the record should show it.
**Order of reading for the final review**: diff and spec first, acceptance.md, then plan, then
`decisions.md` last — so the author's rationale does not anchor the verdict.

## Pre-implement (3.5)
Scope: this feature only. Out of scope (note under "Project-level notes", no severity): missing
constitution or CI, pre-existing debt elsewhere, broad stack opinions, taste.

| Pass | lite | full |
|------|------|------|
| Coverage: every FR / story / SC / AC → a task; tasks → a requirement | ✓ | ✓ |
| Underspecification: verbs without measurable objects; vague adjectives; placeholders | ✓ | ✓ |
| Codebase fit: existing patterns, abstractions reused, integration points, paths match layout | ✓ | ✓ |
| Design soundness: abstraction level, data flow traceable, error-handling strategy, next 2–3 features | ✓ | ✓ |
| Security & Privacy: each spec row has a design answer in the plan | ✓ | ✓ |
| Duplication, ambiguity, naming drift, completeness, inconsistency | | ✓ |
| Best practice: research current guidance for each major technology / pattern | | ✓ |
| Bugfix coverage (bugfix mode): every open bug → BF task + verifying test | ✓ | ✓ |

The phase card's `pre-implement review:` says which column runs — `skip`, `lite` or `full`; the
rule that picks it is the Pre-implement review row of `spec-kit/references/rigor.md`.

**Devil's advocate** (whether, and by whom: `rigor.md`; a different agent is briefed with the plan
and the code, not the review so far):
1. the strongest case against the plan, and the simplest alternative delivering ~80 % of the value — which FR, AC or task can be dropped and still meet the spec's intent;
2. pre-mortem — "it is three months later and this failed in production; why?";
3. abuse cases per new seam: another tenant's id, unauthorized role, oversized / malformed input,
   data exposure in a response or a log, replay / concurrency;
4. the riskiest assumptions in decisions.md — which would hurt most if wrong.
Every objection with a concrete scenario, never capped; the author answers every one (accepted →
task / spec change; rebutted with evidence; deferred → follow-up). Unanswered → the report says so.

Severity: CRITICAL (zero coverage, architecture violation, security, data integrity) · HIGH
(maintainability pain, pattern misalignment, missing error chain) · MEDIUM (drift, non-functional
gap) · LOW → do not report. Report: findings table, coverage table, codebase-fit assessment,
devil's-advocate table, metrics. CRITICAL → resolve before implement.

## Final (5.5)
```
LOAD spec (FR/SC/ACs/edge cases), plan (Current Design, seams), tasks, data-model, contracts,
     acceptance.md (latest round), bugs.md, evidence/, constitution (MUSTs for the touched
     layers), specs/merge-checklist.md (missing → from the template, ASK to confirm), AGENTS.md
     + agent rule files, linter configs; decisions.md LAST
RUN  git diff --stat BASE...HEAD; git diff BASE...HEAD -- . ':(exclude)specs'
MECHANICAL  mcp_spec_kit_diff_scan(feature, base=BASE) → evidence/final-diff-scan.txt
            (no MCP: git merge-tree, grep the added lines for secrets / conflict markers /
            focused tests / TODO, list forbidden and > 1 MB files, unplanned files)
            skipped-test · tests-removed · test-file-deleted: a test switched off or taken
            away (rigor regulated: error) — restore it, or quote the owner's ruling from
            decisions.md beside the finding in §5 (the scan cannot read rulings; the quote answers it)
            missed-trigger (trigger_paths): the diff touches an area the spec did not declare
            → raise the Security level / add the [SEAM] probe / a walked AC / the rollback
            line, or the owner's ruling; rigor regulated: blocking
            the project's `review` checks (`checks:`), captured → evidence/final-check-<name>.txt;
            check-not-run / check-failed from the diff scan or lint: run it;
            every merge-checklist command, captured → evidence/final-<name>.txt; a command that cannot
            run (exit 126 / 127, missing tool, no network) = ❌ unverified with the reason —
            ASK, never a finding, never assumed green;
            screenshots: evidence_images external → link, do not commit; regulated → commit
            only what a manual AC cites; ci:<id> for REVIEWED_COMMIT; code unchanged since a green ci:<id> → cite it
CI RUN      review_run (merge-checklist; default local) — ci | pr: REVIEWED_COMMIT pushed (not → push
            it as commits.md § Pushing allows, else ASK); ci → ci_queue
            each pipeline of ci_jobs, ci_status until done · pr → read pr_checks of the DRAFT PR
            implement opened (commits.md; missing → open it as a draft now), nothing queued,
            nothing re-run. Source commit ≠ REVIEWED_COMMIT → not evidence. Per check (ci_jobs
            maps it): succeeded → final-<check>.txt = the status lines, evidence ci:<run>/<job>
            · skipped / not run → local · failed → ❌. Local always: diff_scan, probes, rulings.
            Write evidence/final-ci.txt: run id, source commit, one line per job with its
            result — CI runs expire, the committed summary is the record (regulated: lint error
            when missing or for another commit).
            No CLI / auth / timeout → all local, said in the round. A required approval may be
            the PR's: `**Approved-by**: <name> — pr:<id>` (read from that draft PR, never assumed).
§1  spec has ACs → latest acceptance round PASS and not stale (else NOT READY: "run accept") —
    acceptance_run: after-review → no round is needed yet: write "acceptance: pending — one round
    after this review"; deferred e2e and manual ACs are not judged here — that round settles
    them and does not pass until it has (acceptance.md §7);
    frozen tests unchanged (test_freeze: diff → read the diff of every AC test changed since RED
    and say whether it weakens a criterion). before-review: deferred e2e → run now if the stack
    is up (captured, evidence/final-AC-###.txt) else 👤; manual ACs → the user's quoted words or 👤.
    For each FR / SC / edge case: find the code (path:line) and the proving test — write ONLY
    the rows that are not ✅ (⚠️ partial / unproven · ❌ missing = CRITICAL · ↔ deviates · 👤).
    Contracts and data-model vs code; unplanned files / behaviour → scope creep (HIGH if it
    changes behaviour).
§2  every applicable constitution MUST, merge-checklist P-item, AGENTS.md / rule-file rule, epic
    cross-feature rule, design-doc invariant, each non-empty spec Security & Privacy row and —
    compliance: baseline — [SEC] task, threat-model row and S-item → ✅ / ❌ with path:line;
    n/a rows one line.
    Violated MUST = HIGH; CRITICAL when security, data or a declared non-negotiable.
§3  on the changed code: architecture conformance, error chains (nothing swallowed, no internals
    leaked), security (secrets, injection, authz, tenant / ownership, unvalidated input),
    data integrity (transactions, races, migrations), concurrency, structural duplication,
    complexity (> ~100-line functions, deep nesting), API surface. Stack practice: M/L.
    Tests: assert §1 behaviour; edge cases; every [SEAM] fixture matches the probe it names
    (missing = HIGH) and holds no personal, production or licensed data;
    the evidence files the process level asks for (rigor.md); acceptance round present with every AC's outcome
    (manual ACs → the user's quoted confirmation, else 👤).
§4  devil's advocate (final): concrete break attempts — another tenant's id, empty / stale /
    boundary period, concurrent edit, failing dependency, unauthorized role, oversized input;
    "would this test still pass if the code were wrong?"; argue the opposite verdict.
    Whether it runs and who runs it: rigor.md (Devil's advocate row); a different agent reads the
    code and the spec, not this round. compliance: baseline — Security medium+ → abuse cases per
    Security row; high → compliance.md §6. Each objection answered (accepted → a finding, filed as `premerge_findings` says / rebutted
    with evidence / deferred); unanswered blocks READY at P3.
§5  checklist: every G-item and P-item with ✅ / ❌ and its evidence file.
VERDICT  CRITICAL / HIGH or blocking ❌           → NOT READY
         no defect, owner confirmations pending   → AWAITING-OWNER   (👤 rows, ↔ rulings, a
                                                    required **Approved-by** still missing)
         only MEDIUM / non-blocking ❌             → READY-WITH-FOLLOWUPS
         else                                     → READY
§6  bugs for CRITICAL / HIGH / blocking failures (spec-kit-test format, mcp_spec_kit_next_id;
    listed once in the report, no per-bug confirmation); MEDIUM → follow-ups; a finding that asks for **behaviour the spec does not contain** is a follow-up (or a new feature), never a fix task — scope grows by the owner's decision, not by review; ↔ deviations → WAIT: patch spec/plan
    (intentional) / log a bug / defer to close; PR description: what / why / how verified /
    risks / rollback / strongest objections and how they were answered
```
## Convergence — rounds 2+, the cap, findings as tasks
```
ROUND N+1  the delta only: the commits since the last Reviewed-commit, the findings they answer,
           and the checks of the lanes they touched (lanes; the phase card names them). Nothing
           already ✅ is re-derived. A fix that adds behaviour beyond its finding (a new branch,
           endpoint, setting) → its plan round gets the pre-implement devil's-advocate check first.
NON-BLOCKING findings (MEDIUM, non-blocking ❌) → ASK the owner once, for the list, options in
           this order: defer (follow-up — the default) · fix now (reopens the review) · drop.
           "Fix now" costs a delta round and a new acceptance round; say so.
premerge_findings: tasks  → the finding is written ONCE, in its §3 row; the task line only cites it
           ("BF-### fix Q1 — path"). A CRITICAL / HIGH finding is a BF-### task (mcp_spec_kit_next_id
           kind="BF"; tasks.md, before "Dependencies") and its §3 row names it. ONE fix batch
           (spec-kit-implement), then the delta round's row: … | BF-### | <fix sha> | ci:<id> /
           review:<agent> / user |. bugs.md keeps user-reported bugs, acceptance failures and
           everything after the first merge; a finding there is logged before it is fixed, as ever.
review_max_rounds  counts rounds that reviewed new code (a specs-only owner round does not).
           At the cap with CRITICAL / HIGH open → STOP. ASK the owner: another fix round · defer
           the finding (a ruling — never silent) · accept the risk. The answer is quoted as
           "**Cap-decision**: <human> — "<words>"" in the next round. Rigor regulated: a named
           human, and the close refuses a round past the cap without it. The cap never passes a
           review; it moves the decision to a person.
```

An unverified blocking item is ❌ unless the user accepts the risk in writing (quote in
decisions.md and the round). A code commit after Reviewed-commit makes the round stale (with `lanes`: a commit in a lane's
paths); a specs-only commit (the owner's answers, Round N+1) or a docs commit does not.

**Nitpick filter**: formatting, import order, naming that is clear, 2–3-line repetition,
micro-optimisations without a measured problem, edge cases the spec does not require → delete.
"Is this in the top things that must change before merge?" — if not, it is not a finding.

## Closed-review
Same checks as final, written as a report; no round, no commit. CRITICAL / HIGH → offer:
refactoring tasks in tasks.md + `reopen`, or note for future work — with the user's approval.

## Commit
Messages: `spec-kit/references/commits.md`. The final round's commit is specs only, so the round
stays fresh. **The round is the only copy of the reviewer's report** — findings, notes, break attempts and a
reviewer sub-agent's report go into the round, nowhere else; a round's evidence files hold command output only
(captured, `evidence.md`). Read-only on source code; writes only the report / round, evidence, bugs.md entries,
tasks.md: BF-### lines only (`premerge_findings: tasks`), approved spec/plan patches,
merge-checklist.md on first use (the guardrail table: `spec-kit-workflow`).
