# spec-kit-specify — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## Parsing the description
Extract actors, actions, data, constraints. Short name = 2–4 word action-noun ("user-auth",
"oauth2-api-integration"). Feature dir `specs/NNN-short-name/` with the next number; MCP
`mcp_spec_kit_init_feature(feature, name)` creates it (and nothing else).

## Writing the spec
- User scenarios P1/P2/P3, each with an *independent test* line and its ACs.
- FR-### testable and technology-agnostic: "System MUST …", "Users MUST be able to …". How short an
  S spec is: `spec-kit/references/sizing.md` — do not force the template.
- Success criteria measurable (time, count, rate), entities domain-only.
- **Security & Privacy table** — answer every row; the honest "None — because [reason]" is
  the expected answer for most UI work; a non-empty row becomes a plan item and a final-review
  §2 verdict.
- `[NEEDS CLARIFICATION: …]` at most 3; more means the scope is too vague — ask first.

## The size question — before the spec is written
Asked first, so an S spec is written short instead of written full and cut down.
```
SCORE spec-kit/references/sizing.md signals from the description → RECOMMENDED = highest tier triggered
WHETHER to ask: sizing.md (rigor mvp: S is the default, asked only when a signal says M or more)
ASK, ONE prompt:  "Size for [feature]?"  1. <RECOMMENDED> (Recommended) — <signals>   2./3. the other tiers, one line each
                  compliance: baseline → "Security level?" in the same prompt, recommendation first (compliance.md §1)
  (Claude Code: one AskUserQuestion with both questions, recommended option first)
WRITE **Size**: <answer> — <reason> (and **Security**:)   RECORD the ruling in decisions.md (quote);
  not asked / unattended → the recommendation, recorded as an assumption
```

## Verify level of a UI criterion
`ui_acceptance: e2e` (merge-checklist) → a criterion about what the user sees or does in the running
product is `Verify: e2e`; `manual` only for what no tool can judge, said in its parentheses
(`spec-kit/references/acceptance.md` §1). Key absent → the level table there, as before.

## Waits — as few as the size allows
- Size S: after the size prompt (when there was one) the short spec is shown ONCE with its
  assumptions and any blocking question in the same message; the user's one answer confirms the
  spec and starts the chain. Where the size was not asked (rigor mvp) that message also shows the
  `**Size**:` / `**Security**:` lines for the user to raise — one wait in total.
- Size M / L: the size prompt, then the spec confirmation. Never a separate prompt per section.

Size S and M, after the user confirms the spec: run `spec-kit-plan` (S: short) and `spec-kit-tasks`
(S: flat) without a prompt; tasks makes the ONE commit (`spec-kit/references/commits.md`). While a
`[NEEDS CLARIFICATION]` marker remains the chain stops at `spec-kit-clarify` and resumes after it.
The pre-implement review stays its own step after the commit. L: one commit per phase.

## Questions — blocking or confirmed later
Ask now only a blocking question — the list is `spec-kit/references/preflight.md` 6, nowhere else.
Every other open point is taken as the recommended option and recorded in `decisions.md` as an
`assumption` with `Confirm at: demo` (anything the user can see in the running slice) or
`final-review` (the rest) — confirmed in bulk at that checkpoint, not one prompt at a time. Never
ask about process logistics (branch names, commit granularity, which file) — the conventions answer those.
