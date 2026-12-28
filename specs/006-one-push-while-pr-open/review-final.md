# Final Review: One push while a pull request is open

> Merge-readiness review — phase 5.5. One `## Round N` per run, appended, never edited. The close reads the latest round.

## Round 1 — 2026-12-29 — self-review by claude (fresh context: yes) · model: claude-sonnet-5-6

**Verdict**: NOT READY
**Reviewed-commit**: faa0774
**Base**: initial-design @ 893942d
**Counts**: CRITICAL 0 · HIGH 1 · MEDIUM 5 · checklist failures 1 (G3, no pipeline run: D-002) · awaiting owner 0

| ID | Severity | Finding | Task | Fix commit | Verified by |
|----|----------|---------|------|------------|-------------|
| Q1 | HIGH | commits.md § Pushing asks `pr_checks` first, which needs a known pull request and does not tell open from merged | BF-002 | the commit of this round | Round 2 |
| Q2 | MEDIUM | "absent → the owner's push" contradicts the template header "absent → the defaults shown" | BF-003, D-006 | the commit of this round | Round 2 |
| Q3 | MEDIUM | The checks match words: 7 of the reviewer's 9 mutations of the rule kept the suite green | BF-001 | the commit of this round | Round 2 |
| Q4 | MEDIUM | Nothing said about commits after the closing one, or about stopping with commits not pushed | BF-002 | the commit of this round | Round 2 |
| Q5 | MEDIUM | The close's procedure gained a push, its screen did not (P3) | BF-003 | the commit of this round | Round 2 |
| Q6 | MEDIUM | "One push per commit that run must be on" does not say which commits | BF-002 | the commit of this round | Round 2 |

**Spec**: FR-006 met and really tested; FR-001 – FR-005 met with the findings above. **Server**: `state.py` is the only reader of `always_push`; the parser takes the
first word, so the template's comment is safe. **Checklist**: P1, P2, P4 ✅ · P3 Q5 · P5 ✅ with one clause for the user guide · G1 ✅ · G3 open (D-002).

Objections: *the default stays `true`, so a project must opt in* — holds, out of scope by the spec · *a repository whose pipeline runs on every push still runs it
before the pull request exists* — holds; the owner's rule (D-001) · *local commits leave the pull request stale and without a backup* — held, now Q4.
Not checked: a live agent run against the text, the `az` and `glab` commands, an installation, a pipeline run.
