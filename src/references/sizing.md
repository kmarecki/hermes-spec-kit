# Size Tiers (S / M / L)

Size × rigor = the process level (`rigor.md`). The size decides the **length of the artifacts** and
how the framing is committed; the evidence does not shrink. Risk is not a size: with
`compliance: baseline` the `**Security**:` level carries it (compliance.md §1) and adds its gates
at any size. `spec-kit-specify` asks the tier before it writes the spec, recommendation first ("(Recommended)")
with its signals — rigor mvp defaults to S and asks only when a signal says M+. The answer is a ruling in
decisions.md and `**Size**: S | M | L — <reason>` in spec.md. Unattended → the recommendation is
recorded as an assumption. A spec without the line is treated as M.

**S is for a single bugfix or a small enhancement** — one layer, a handful of files, nothing
new at the boundary. Anything with a new seam or a second layer is at least M.

## Choosing — the highest tier any row triggers

| Signal | S | M | L |
|--------|---|---|---|
| Layers touched (UI, API, DB, infra, jobs) | 1 | 2 | 3+ |
| Files expected to change | ≤ ~6 | ~7–25 | > 25 |
| New external seam (schema, HTTP contract, message, file format) | none | one, additive | several, or breaking |
| New dependency / new pattern | no | one, conventional | yes |
| Expected tasks | ≤ ~8 | ~9–25 | > 25 |
| Unknowns to research | none | a few | many / spike |
| **Only when `compliance` is none or absent**: security, auth, money, deletion, tenant boundary, personal data | no | — | yes |

Typo, rename, config value → no spec-kit.

## What each tier produces — the artifacts get leaner, the evidence stays

| Step | S | M | L |
|------|---|---|---|
| spec.md | **a few lines**: one sentence of intent, 1–3 FRs, **1–2 ACs**, the Security & Privacy line ("None — because …" allowed), 1 SC | full template | full template |
| Acceptance criteria — the budget | **1–2** — a third means M | **≤ 7** — more means L, or a second feature | no cap; group by story |
| Clarify | only if a marker remains | if markers remain | recommended |
| plan.md | **half a page**: Summary, Current Design (placeholder allowed), the Technical Context lines that matter, External Seams, Acceptance Test Strategy, Rounds; no research / data-model / contracts / quickstart unless the plan cannot be understood without one | + Design section; research / data-model / contracts / quickstart only where the feature needs them (a new entity → data-model; a new endpoint → contracts) | all that apply; research.md with decision → rationale → alternatives per real choice |
| Specify → Plan → Tasks | **chained**, ONE commit `spec(phase-1-3)` | **chained**, ONE commit `spec(phase-1-3)` | one commit per phase |
| tasks.md | one flat list, tests first, ≤ ~8 tasks | phases; every FR and AC maps to a task | same as M |
| Pre-implement review, evidence files, devil's advocate, final review, close, history | **by process level and the project's keys** (`rigor.md`) | | |
| **Acceptance round** (`acceptance.md`) | **every tier**: automated ACs run and recorded; manual ACs carry the user's quoted confirmation (P1: one round, no loop) | same | same |
| ADR / AGENTS.md step | yes ("none met the bar" is fine) | yes | yes |

The chain (S, M): the user confirms the spec, then plan and tasks follow without a prompt and the
three files are one commit. It stops at clarify while a marker remains, and resumes after. The
pre-implement review, when the process level asks for one, stays a separate step after the commit.

**What never shrinks with size** (the process level may: `rigor.md`): the GREEN evidence, the probe per seam, the acceptance round that
documents every AC passing (automated where a harness exists, `manual` with the user's quoted
words where none can), the oracle rule (your word is not evidence), the final-review gate.
A small change still has to prove it works.

## Changing the tier

A bigger change than the tier (new seam, third layer): stop, ask; on approval edit `**Size**:`,
add the missing artifacts additively, record the ruling. No downgrade once higher-tier artifacts exist.
