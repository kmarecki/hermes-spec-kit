# skills — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-20 by 004-evidence-capture
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

The procedures an agent follows: 13 skill files and one umbrella under `src/skills/`, and 11
full procedures under `src/references/skills/`. A skill says what one phase does, in what
order, and when it is done. Nothing here is executed by a machine — the agent reads it.

It owns the steps of each phase and the routing between them. It does not own the rules several
skills share (→ [process-rules](process-rules.md)), the file formats (→
[artifacts](artifacts.md)) or the state (→ [workflow-state](workflow-state.md)); it points at them.

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Umbrella | `src/skills/spec-kit/SKILL.md` | overview, conventions, project layout, how to enable the server |
| Router | `src/skills/spec-kit-workflow.md` | maps the server's `available_actions` to a skill; the bugfix, quickfix, accept and reopen loops; guardrails |
| Phase skills | `src/skills/spec-kit-{constitution,specify,clarify,plan,tasks,implement,test,summarize}.md` | phases 0–6, one screen each |
| Review | `src/skills/spec-kit-review.md` | the pre-implement check and the final merge-readiness review |
| Standalone skills | `src/skills/spec-kit-{refresh,epic,design}.md` | reconcile artifacts; an epic's stages; design docs and the design map |
| Full procedures | `src/references/skills/spec-kit-*.md` | the detail behind each step; 11 files — `clarify` and `refresh` are self-contained |
| Frontmatter | each skill, lines 1–12 | `name`, `description` (the trigger phrases), version, tags, related skills |

## Data flow

The user types "plan 003-x". The host agent matches the phrase against the skill descriptions
and loads `spec-kit-plan` (39 lines). *Before writing* sends it to `preflight.md`, which calls
`get_next_actions` for the phase card. Each step is one line; a name in brackets — `[By tier]`
— is the section of `src/references/skills/spec-kit-plan.md` holding that step's detail, read
only when the step is reached. *Done when* lists the server calls and the commit. *Next* names
the following skill. An unclear command goes to the router first, which asks the server and
dispatches (`src/skills/spec-kit-workflow.md:25`).

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| User phrase → skill | frontmatter `description` | the host agent's own matching; every skill names its triggers | skills |
| Skill → full procedure | bracketed pointer | every `[Section]` resolves to a heading in the skill's reference (`test_skills.py:518`) | skills |
| Skill → server | tool names in prose | `mcp_spec_kit_<tool>`; every name mentioned exists and every tool is documented (`test_skills.py:395`) | skills + [workflow-state](workflow-state.md) |
| Skill → shared files | paths in prose | always `spec-kit/references/…` and `spec-kit/templates/…`; every path exists (`test_skills.py:468`) | skills |
| Skill source → Claude edition | generated file | the transform in `scripts/install-claude.sh` | [distribution](distribution.md) |

## Invariants and security

- **One screen.** A skill file is at most 60 lines (`test_skills.py:368`); the whole pack —
  skills, references, templates — stays under 400 KB (`test_skills.py:378`).
- **A skill is the delta.** The one-screen file lists the steps, the reference holds only their
  detail; neither restates the other, and a rule shared by several skills lives once in a
  shared reference.
- **Routing is separate from execution.** The router dispatches and never does phase work;
  phase skills never route (`src/skills/spec-kit-workflow.md:17`).
- **The server decides the phase when it answers.** The router does not derive it itself; the
  file-based table is the fallback without the server (`src/skills/spec-kit-workflow.md:23`).
- **Code only in Implement.** Code requested in any other phase is refused, naming the phase
  (`src/skills/spec-kit-workflow.md:46`).
- **These files are instructions with the agent's full permissions.** A skill commits on its
  own authority ("the skills commit their own artifacts") and tells the agent which commands to
  run. A change here changes what every installed agent does in every consumer repository; it
  is the highest-trust content in the system and the reason for the fresh-agent final review.
- **Never `--no-verify`** — a hook that blocks an artifact is fixed, not bypassed (`commits.md`).
- Personal data: none.

## Testing

`test_skills.py` only — structure, not behaviour: all skills present (`:151`), frontmatter
(`:181`, `:444`), phase coverage (`:201`), references and templates exist (`:225`, `:246`),
cross-skill links (`:271`), trigger descriptions (`:312`), one screen and the size budget
(`:352`), tool names against the server (`:395`), pointers resolve (`:518`). No test runs an
agent through a skill.

## Known debt

- **No behavioural test.** Whether an agent that follows a skill produces the right artifacts
  is checked by hand and by using the kit on real projects. The headless driver research
  (`specs/discovery/001-headless-driver/design.md`) addresses this.
- Frontmatter says `author: Hermes Agent` and carries Hermes-only metadata the Claude edition drops.
- The router's `description` repeats trigger phrases that phase skills also claim (`plan`,
  `implement`, `close`, `specify`) — which skill loads is left to the host agent's matching.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0006](../adr/0006-one-screen-skills.md) | A skill is a one-screen checklist; its full procedure is loaded on demand | Accepted (retroactive) |
| [0007](../adr/0007-one-source-two-editions.md) | One skill source, two editions; the Claude Code edition is generated | Accepted (retroactive) |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
- 2026-12-19 003-loop-report — the skill set's limit is 400 KB; the epic close reads its metrics from `loop_report`.
- 2026-12-20 004-evidence-capture — the steps that save a command's output name the capture script; the review procedure keeps the reviewer's report in the round only.
