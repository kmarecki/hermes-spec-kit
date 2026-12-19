# Final Review: [FEATURE NAME]

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run,
> appended, never edited. The close reads the LATEST round's Verdict and Reviewed-commit; a
> code commit after that sha makes the round stale. **Exceptions only**: the full AC → test
> matrix is in acceptance.md, the FR → task map in tasks.md — do not repeat them here.
> The round is the only copy of the reviewer's report: no report or notes file beside it; a round's
> evidence files hold command output only (captured — `spec-kit/references/evidence.md`).

> Who reviews: the `final_review` row of `spec-kit/references/rigor.md`. **Process level P1**: ≤ 30 lines — Verdict, Reviewed-commit, one line per section, §5 results, the oracle (test output or the user's quoted words), §4 inline. P2 ≤ 80 lines, later rounds the delta only; P3 ≤ 150.

## Round 1 — [YYYY-MM-DD] — [review:<agent> | self-review by <agent> (fresh context: yes/no)] · model: [model id]

**Verdict**: READY | READY-WITH-FOLLOWUPS | AWAITING-OWNER | NOT READY
**Reviewed-commit**: [short sha of HEAD when the review ran]
**Approved-by**: [only when required — rigor regulated + size L, or Security high (`spec-kit/references/compliance.md` §5 has the form); delete otherwise]
**Cap-decision**: [only in a round past `review_max_rounds` — <human> — "<quoted words>"; delete otherwise]
**Base**: [branch] @ [merge-base sha]
**Counts**: CRITICAL N · HIGH N · MEDIUM N · checklist failures N · awaiting owner N

### 1. Spec conformance

Coverage: FR [n/N] ✅ · SC [n/N] ✅ · edge cases [n/N] ✅ · acceptance round [N] PASS @ [sha] (frozen tests unchanged).
Rows for everything NOT ✅:

| ID | Requirement (short) | Verdict | Code / evidence | Why |
|----|---------------------|---------|-----------------|-----|
| [FR-00N] | … | ⚠️ partial / ❌ missing / ↔ deviates / 👤 awaiting owner | `path:line` · test | |

Contracts / data model vs code: [matches / differs — how]. Unplanned behaviour: [list / none].

### 2. Constitution, project rules, Security & Privacy

| Rule (source §) | Verdict | Evidence (`path:line`) |
|-----------------|---------|------------------------|
| [constitution MUST / merge-checklist P-item / AGENTS.md rule / spec Security & Privacy row] | ✅ / ❌ / n/a — why | |

### 3. Findings (code quality, best practice, tests)

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | CRITICAL / HIGH / MEDIUM | architecture / errors / security / data / concurrency / duplication / complexity / API / tests | | | | BUG-NNN · `premerge_findings: tasks`: BF-### · deferred | [delta round: sha] | [ci:<id> / review:<agent> / user] |

Q ids continue across rounds; the delta round repeats a fixed finding's row with its fix commit and Verified by.

Stack practice checked: [per framework the diff leans on — follows / deviates (source)] *(skip for S)*.
Tests: [prove §1 behaviour, not implementation; fixtures match `probe:` files; the evidence files the process level asks for].

### 4. Devil's advocate *(whether and by whom: the Devil's advocate row of `spec-kit/references/rigor.md`)*

| # | Objection (concrete input / scenario that breaks it) | Author's answer | Outcome |
|---|------------------------------------------------------|-----------------|---------|
| O1 | | | accepted → BUG-NNN or BF-### (`premerge_findings`) / rebutted (evidence) / deferred (follow-up) |

Every objection is answered; an unanswered one blocks READY at P3.

### 5. Merge checklist

| # | Item | Result | Evidence |
|---|------|--------|----------|
| G1 | Merges cleanly | ✅ / ❌ | output:evidence/final-diff-scan.txt |
| G2 | Build | | output:evidence/final-build.txt |
| G3 | Full tests · `ci:<id>` | | output:evidence/final-test.txt |
| … | | | |

### 6. Outcome

- Bugs logged — or `BF-###` tasks (CRITICAL / HIGH / blocking): [ids / none] · Follow-ups (MEDIUM, the owner chose: defer / fix now / drop): [Q ids / none]
- Awaiting the owner: [SC-00N manual check … / deviation FR-00N ruling … / none] → a specs-only Round N+1 turns AWAITING-OWNER into READY
- PR description: what / why / how verified (evidence + ci) / risks / rollback / strongest objections and how they were answered
