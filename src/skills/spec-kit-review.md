---
name: spec-kit-review
description: >
  Load when the user says 'spec-kit review [feature]', 'speckit review [feature]', 'spec-kit final review [feature]', 'speckit final review [feature]', "review [feature]", "final review [feature]", "merge readiness [feature]", "is [feature] ready to merge", "quality check [feature]", or "analyze [feature]" — pre-implement cross-artifact check (3.5) and the mandatory final merge-readiness review (5.5): spec conformance, constitution rules, code quality, merge checklist.
version: 2.1.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, review, quality, consistency, code-review]
    related_skills: [spec-kit-tasks, spec-kit-implement, spec-kit-workflow, spec-kit-constitution]
---

# spec-kit-review

**Phase**: 3.5 (pre-implement) / 5.5 (final — **mandatory before close**) / closed-review · **Persona**: senior architect and last reviewer before merge — structural problems, spec drift, broken rules, security; not a style checker.
**Purpose**: pre-implement = does spec/plan/tasks hold together and fit the codebase (report). **Final** = does the code do what the spec says, obey the rules, is it good, is it mergeable → a `review-final.md` round whose verdict gates the close.
**Full procedure**: `spec-kit/references/skills/spec-kit-review.md` — this screen is the order of steps; each step's detail is the section named in brackets. Template `spec-kit/templates/review-final-template.md`.

## Before reviewing
- Preflight checks 1 and 4 (`spec-kit/references/preflight.md`). Phase card: process level, keys, `pre-implement review: skip | lite | full`, stale lanes, the cap.
- Mode [Mode detection]: close doc → closed-review · tasks and no code → pre-implement · all tasks `[X]`, no open bug → final · open bugs → refuse · unclear → **ASK**.
- What the level asks of each review — length, devil's advocate, who reviews: the Process level table of `spec-kit/references/rigor.md`. Do not restate it; read the row.
- Reviewer [Reviewer]: who reviews is the `final_review` row of `rigor.md`; the reviewer it asks for is not available → **STOP, ASK** the owner — never relabel a self-review.
- Final: code and spec before `decisions.md`.

## Pre-implement (3.5) [Pre-implement]
1. Load spec, plan, tasks, constitution, the epic's rules and the modules' design docs (when kept).
2. Run the passes of the table for the review level (lite / full).
3. Devil's advocate when the level asks for one; every objection answered, or the report says which is not.
4. Report; history entry when on; commit. CRITICAL → resolve before implement.

## Final (5.5) — one `## Round N` appended, exceptions only [Final]
1. Load the inputs; REVIEWED_COMMIT and BASE first.
2. Mechanical checks: `mcp_spec_kit_diff_scan(feature)` and every merge-checklist command, through the capture script → `evidence/final-*.txt`; `review_run: ci | pr` → the pipeline's results [CI RUN].
3. §1 spec conformance — rows only for what is not ✅.
4. §2 rules — every applicable MUST, P-item, Security & Privacy row, `[SEC]` task verdicted with `path:line`.
5. §3 findings on the changed code and its tests.
6. §4 devil's advocate, as the level and the security level ask.
7. §5 checklist table; **Verdict** and **Reviewed-commit** [VERDICT].
8. Act on the verdict [§6, Convergence]: blocking findings → bugs, or `BF-###` tasks with `premerge_findings: tasks`; non-blocking → **ASK** once, "defer" first; at `review_max_rounds` → **STOP, ASK** the owner; AWAITING-OWNER → the owner's quoted answer, a specs-only round.

## Severity
CRITICAL / HIGH / MEDIUM only; a finding must harm correctness, security, performance, maintainability or testability — style and taste → delete. A broken explicit project rule is never a nitpick.

## Done when
- [ ] Pre: report committed. Final: round with Verdict + Reviewed-commit, §2 verdicted, §4 written — an unanswered objection is named, and blocks READY only at P3 [Final]; §5 evidence; `mcp_spec_kit_lint_artifacts` → 0 errors; history entry when on; commit (`spec-kit/references/commits.md`). Closed-review: report only.

## Next
Pre → `spec-kit-implement`. Final READY / READY-WITH-FOLLOWUPS → `spec-kit-summarize` (`acceptance_run: after-review`: the acceptance round first). AWAITING-OWNER → the owner, then Round N+1. NOT READY → the fix batch, then the delta round.
