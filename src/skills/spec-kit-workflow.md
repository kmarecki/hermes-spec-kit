---
name: spec-kit-workflow
description: >
  Load when the user says 'spec-kit bugfix [feature]', 'speckit bugfix [feature]', 'spec-kit fix [feature]', 'speckit fix [feature]', 'spec-kit reopen [feature]', 'speckit reopen [feature]', 'spec-kit implement [feature]', 'speckit implement [feature]', 'spec-kit plan [feature]', 'speckit plan [feature]', 'spec-kit close [feature]', 'speckit close [feature]', 'spec-kit specify [feature]', 'speckit specify [feature]', 'spec-kit status [feature]', 'speckit status [feature]', or any 'spec-kit ...' or 'speckit ...' workflow routing command. Also triggers on natural phrases: "fix bugs in [feature]", "bugfix [feature]", "bugfixing [feature]", "continue bugfixing", "reopen [feature]", "implement [feature]", "plan [feature]", "close [feature]", "create a spec", "specify [feature]", "what phase is [feature] in". Routes to the correct phase skill.
version: 1.1.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec-kit, workflow, orchestrator, routing]
    related_skills: [spec-kit-constitution, spec-kit-specify, spec-kit-clarify, spec-kit-plan, spec-kit-tasks, spec-kit-review, spec-kit-implement, spec-kit-test, spec-kit-summarize, spec-kit-refresh]
---

# Spec Kit Workflow Orchestrator

**Persona**: router, not executor — check prerequisites, derive the phase, dispatch, enforce guardrails.
**Load for**: `bugfix`, `quickfix`, `reopen`, `accept`, `status` / "what phase is X in", and any `spec-kit …` command whose phase is unclear. Phase skills (`spec-kit-specify`, `spec-kit-clarify`, `spec-kit-plan`, `spec-kit-tasks`, `spec-kit-review`, `spec-kit-implement`, `spec-kit-test`, `spec-kit-summarize`, `spec-kit-refresh`, `spec-kit-constitution`) trigger themselves — do not load this skill for them.
**Full procedure**: `spec-kit/references/skills/spec-kit-workflow.md` (bugfix / quickfix / reopen rules, guardrail table).

## Before routing
- Preflight checks 1 and 4 (`spec-kit/references/preflight.md`). Feature named but `specs/[feature]/` missing → **BLOCK**, list specs. `specs/constitution.md` missing → route `spec-kit-constitution`, stop (once per session).
- State and route come from the server: `mcp_spec_kit_get_next_actions(feature)` → `available_actions`, `stop` (preflight 7) and the phase card (`mcp_spec_kit_list_features()` for all). Do not derive the phase yourself when the server answers. No MCP → the table in the full procedure [Bootstrap and phase detection].

## Routes
| Server answer | Route |
|---|---|
| `phase_name` specify / plan / tasks / implement, none of the actions below | that phase's skill: `spec-kit-specify` (markers → `spec-kit-clarify`), `spec-kit-plan`, `spec-kit-tasks`, `spec-kit-implement` |
| `bugfix` · `verify` | the bugfix loop below · `spec-kit-test` (verify needs an oracle) |
| `accept` | `spec-kit-test` (accept mode) |
| `final_review` | `spec-kit-review` |
| `owner_decision` | **ASK** the owner — the review cap is reached; never route another review first |
| `advance_to_close`, not blocked | **must close** → `spec-kit-summarize` |
| `advance_to_close` blocked by "tasks not done" (review findings as `BF-###` tasks) | `spec-kit-implement` (bugfix mode), then the review's delta round |
| status `close-blocked` | the close did not pass: fix what the blocked reason lists, then `spec-kit-summarize` again — not a reopen |
| `reopen_feature` | the feature is closed → `reopen` below |

A close doc with ⚠️ / ❌ artifact rows → warn "drift — run refresh". Inject constitution principles as guidance (not gates) when routing.

## Loops [Bugfix, Reopen]
- `bugfix [feature]`: closed → "use `reopen`"; a bug flagged *Requires Clarification* → `spec-kit-clarify` first; then **auto-chain**, no prompt: `spec-kit-plan` (it writes each Plan Ref) → `spec-kit-tasks` → `spec-kit-implement`. `quickfix [feature]` only on explicit request.
- `accept [feature]`: rounds per `spec-kit/references/acceptance.md` §6; stop conditions → **ASK**. Never auto-close.
- `reopen [feature]`: needs a close doc; the close appends.

## Guardrails [Guardrails]
- Code-editing tools only in Implement (incl. bugfix); spec artifacts only in their phase. Unknown phase → **ASK**. Code requested outside Implement → refuse, name the phase. Not done without a close doc.
