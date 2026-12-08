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

## The size question
```
SCORE spec-kit/references/sizing.md signals → RECOMMENDED = highest tier triggered
ASK "Size for [feature]?"  1. <RECOMMENDED> (Recommended) — <signals>   2./3. the other tiers, one line each
  (Claude Code: AskUserQuestion, recommended option first)
WRITE **Size**: <answer> — <reason>   RECORD the ruling in decisions.md (quote); unattended → assumption
```
Size S and M, after the user confirms the spec: run `spec-kit-plan` (S: short) and `spec-kit-tasks`
(S: flat) without a prompt, ONE commit `spec(phase-1-3): [feature] spec, plan, tasks`. While a
`[NEEDS CLARIFICATION]` marker remains the chain stops at `spec-kit-clarify` and resumes after it.
The pre-implement review stays its own step after the commit. L: one commit per phase.

## Questions — blocking or confirmed later
Ask now only a blocking question — the list is `spec-kit/references/preflight.md` 6, nowhere else.
Every other open point is taken as the recommended option and recorded in `decisions.md` as an
`assumption` with `Confirm at: demo` (anything the user can see in the running slice) or
`final-review` (the rest) — confirmed in bulk at that checkpoint, not one prompt at a time. Never
ask about process logistics (branch names, commit granularity, which file) — the conventions answer those.
