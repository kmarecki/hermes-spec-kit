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

## Round 2 — 2026-12-29 — self-review by claude (fresh context: yes) · model: claude-sonnet-5-6 — the delta faa0774..aaee6f5

**Verdict**: AWAITING-OWNER
**Reviewed-commit**: aaee6f5
**Base**: initial-design @ 893942d
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 1 · checklist failures 1 (G3: no pipeline run, nothing is pushed, D-002) · awaiting owner 3

| ID | Severity | Finding | Task | Fix commit | Verified by |
|----|----------|---------|------|------------|-------------|
| Q1 – Q6 | HIGH, MEDIUM | Round 1 | BF-001 – BF-003 | aaee6f5 | review:claude-sonnet-5-6 (all nine mutations now fail a suite) |
| Q7 | MEDIUM | commits.md, "The closing commit": "after it push" and "one push when it is done" are not limited by value; read alone they contradict `false` and `true` | the owner decides | — | — |

- **Q3, left over**: a sentence *added* against the rule passes the checks; the limit of testing prose.
- **Frozen tests**: `test_skills.py` changed since RED and is stricter; one narrow loosening, a line that cites § Pushing is not scanned for a rule of its own.
- **D-006**: sound; both the old text and the server read a missing line that way.
- **Checklist**: G1 ✅ · G3 the three suites ✅ (evidence/final-test.txt), pipeline run ❌ · G5, G6, G8 ✅ (evidence/final-diff-scan.txt) · G10 ✅ CHANGELOG · G11, G12 not
  touched · G15 at the close · P1 – P5 ✅.
- In this repository the closing push starts two runs (`push` and `pull_request`), so SC-001 holds for projects whose pipeline follows the pull request only.
- Not checked: a live agent run, an installation, a pipeline run.

Awaiting the owner: leave to push (the gate needs a run) · Q7 now or later (a fix now is past `review_max_rounds: 2`) · the assumptions D-003 – D-006.

## Round 3 — 2026-12-29 — self-review by claude (fresh context: yes) · model: claude-sonnet-5-6 — the delta aaee6f5..4f3ecd4

**Verdict**: READY-WITH-FOLLOWUPS
**Reviewed-commit**: 4f3ecd4
**Cap-decision**: Krzysztof Marecki — "yes" (2026-12-29, D-007)
**Base**: initial-design @ 893942d
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 0 · checklist failures 0 · awaiting owner 0

| ID | Severity | Finding | Task | Fix commit | Verified by |
|----|----------|---------|------|------------|-------------|
| Q1 | HIGH | (Round 1) the lookup used a command that needs a known pull request | BF-002 | aaee6f5 | review:claude-sonnet-5-6 (round 2) |
| Q2 | MEDIUM | (Round 1) a missing line: text against template header | BF-003 | aaee6f5 | review:claude-sonnet-5-6 (round 2) |
| Q3 | MEDIUM | (Round 1) the checks matched words | BF-001 | aaee6f5 | review:claude-sonnet-5-6 (round 2) |
| Q4 | MEDIUM | (Round 1) unpushed commits, work after the close | BF-002 | aaee6f5 | review:claude-sonnet-5-6 (round 2) |
| Q5 | MEDIUM | (Round 1) the close screen did not name the push | BF-003 | aaee6f5 | review:claude-sonnet-5-6 (round 2) |
| Q6 | MEDIUM | (Round 1) which commits may be pushed for a run | BF-002 | aaee6f5 | review:claude-sonnet-5-6 (round 2) |
| Q7 | MEDIUM | the closing-commit bullet was not limited by value | BF-004 | 4f3ecd4 | review:claude-sonnet-5-6 |

The verdict was conditional on a pipeline run of this commit: ci:52408761790, success (evidence/final-ci.txt). All situations of round 1 read right; the AC tests are
stricter. Follow-up: a sentence added against the rule passes the checks (Q3's rest).
Corrections to Round 2: the checklist results and the diff scan were gathered by the implementer, not the reviewer; the reviewer rated Q7 a follow-up, not a merge blocker;
the closing push does not start two runs here: the workflow's `push` filter `*` does not match a branch name with a slash, so only the pull request starts it.
