# Change Record: [FEATURE NAME]

> One page, written at close, kept with the feature. The auditor reads this file first: what
> changed, why, who decided, how it was verified, who approved, how to roll it back
> (ISO/IEC 27001 A.8.25/A.8.26/A.8.29/A.8.32). Pending fields are written as `pending`, never left blank.

| Field | Value |
|-------|-------|
| **Feature / ticket** | specs/[###-feature-name]/ · [ADO/Jira id] |
| **Branch → base** | [feat/NNN-name] → [dev] · PR [link / pending] |
| **Size / security level** | spec.md header (`**Size**:`, `**Security**:`) — not repeated here |
| **What changed** | [2–3 sentences; layers touched; the seams] |
| **Why** | [the requirement, in one line] |
| **Security & Privacy impact** | [from spec.md § Security & Privacy — authorization, personal data, new surface, secrets; "none — because …"] |
| **Security scans / approval** | [`compliance: baseline`: `final-security_*` results · approver: the latest review round's `**Approved-by**:` — else delete the row] |
| **Data / schema / config changes** | [migrations, settings, infra; reversible?] |
| **Implemented by** | `close.md` § Facts (agents) · humans: [names / none] |
| **Reviewed by** | agent rounds, models and CI runs: `close.md` § Facts (not repeated here) · human PR reviewer: [name / pending] |
| **Verification** | acceptance round N PASS @ <sha> · probes: [n] · manual checks: [who, what, quoted] |
| **Decisions** | rulings D-… (by [user]) · ADRs: [NNNN / none] · unconfirmed assumptions: `close.md` § Facts |
| **Deployment approval** | [who / pipeline run / pending] |
| **Rollback** | [revert PR / redeploy previous artefact / data rollback steps; "forward-only because …"] |
| **Known follow-ups** | deferred findings: `close.md` § Facts, tracked in the epic's `## Follow-ups` or [tracker ids] · deferred ACs, open bugs: [ids / none] |

## Facts

[rigor regulated only — the facts block (`facts_md`: CI runs, who implemented, reviewer and model per round, who verified each bug, deferred findings, unconfirmed assumptions) lives HERE, so this is the one page an auditor reads; `close.md` § Facts then holds a pointer and the gate's line. Other rigors: delete this section — the facts stay in `close.md`.]

## Timeline

History on: one row per `history.md` entry. History off: `spec-kit/scripts/spec-kit-history.sh [feature]` on the branch before the squash (date · author · subject) — this page is what survives:

| Date | Phase | By | Commit | Evidence |
|------|-------|----|--------|----------|
| | | | | |
