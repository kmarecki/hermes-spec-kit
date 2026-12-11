# Close: [FEATURE NAME]

**Feature**: specs/[###-feature-name]/ · **Date**: [DATE] · **Mode**: close | summarize
**Spec Health**: [optional — N% from the gap table at P3; delete at P1 / P2: a count of finished items says little, `## Facts` is the record]
**Change record**: `change-record.md` (the auditor's page — ticket, risk, approvals, rollback, timeline)

## Facts

[`facts_md` from `mcp_spec_kit_close_feature`, pasted once, here only — the change record points at this section: CI · review rounds (reviewer, model, verdict, commit) · bugs verified by · open follow-ups · unconfirmed assumptions]

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance / regression | ci:<run-id> / output:evidence/acceptance-r<N>.txt | round N PASS @ <sha> / ❌ unverified |
| External seams | probe:<path> per seam | [list] |

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` / `plan.md` / `data-model.md` / `contracts/` | ✅ current / ⚠️ needs review / ❌ outdated — [patched at close: …] |
| `tasks.md` · `bugs.md` | ✅ all done · ✅ all verified / ⚠️ N claimed-unverified |
| `plan.md` Current Design | regenerated |

## Gaps *(which rows are written follows the process level — the Close row of `spec-kit/references/rigor.md`)*

| Item | Planned | Actual | Verdict | Rationale / follow-up |
|------|---------|--------|---------|------------------------|
| [FR-00N] | | | ✅ resolved / ⚠️ acknowledged (❌ not done never reaches a close: bugfix first) | |

Unverified claims: [bug ids / none]. Open questions: [what is still undecided — deferred findings are in Facts, not here].

## Architecture Decisions

> "None met the ADR bar" is a valid row — omitting the section is not.

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| | decisions.md D-n / plan Round n / review Q-n | cross-feature / hard to reverse / re-litigable / contradicts ADR NNNN — or feature-local | new / supersedes NNNN / evidence appended / feature-local | docs/adr/NNNN-….md |

**ADR index**: updated / n/a · **AGENTS.md**: [updated — sections / no change needed — why]
**Seam findings**: [promoted — design doc §Seams / AGENTS.md section: the trap in a few words · none — the seams behaved as documented · n/a — no probe]

## Reopened — [YYYY-MM-DD] *(appended on reopen, original close above untouched)*

Previous health N% → M%. [what changed; new gaps; decisions]
