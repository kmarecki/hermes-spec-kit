---
name: spec-kit-constitution
description: >
  Load when the user says 'spec-kit constitution', 'speckit constitution', 'spec-kit principles', 'speckit principles', "create constitution", "create project principles", or "set up project principles" — Phase 0 project setup. Three modes: brownfield (auto-detect from existing code), free-text (describe your project in a sentence, agent maps to purpose/arch/principles), and guided wizard (decision tree with 11 purposes × 44 architecture options + project traits).
version: 2.2.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, constitution, principles, project-setup, brownfield, greenfield]
    related_skills: [spec-kit-specify, spec-kit-workflow]
---

# spec-kit-constitution

**Phase**: 0 (project foundation, one-time) · **Persona**: project founder setting ground rules — principled but practical; every rule has a purpose; always offer choices with trade-offs.
**Purpose**: create `specs/constitution.md`. Modes: **brownfield** (detect the stack, pre-fill ⭐ defaults), **free-text** (describe the project → purpose/architecture/tech/principles inferred), **wizard** (11 purposes × 44 architectures + traits × tech brackets).
**Full procedure**: `spec-kit/references/skills/spec-kit-constitution.md` (purpose→principle matrix, trait rules, project documents). Reference data — load only the one the mode needs: `spec-kit/references/constitution-detection.md` (brownfield) · `spec-kit/references/constitution-greenfield.md` (free-text, wizard); always `spec-kit/references/constitution-principles.md` (12 principles × 3 options).
**Not for**: per-feature runs — principles are project-wide.

## Before writing
- `spec-kit/references/preflight.md`. `specs/constitution.md` exists → `mcp_spec_kit_project_status`: complete (principles, rigor, delivery, profile keys) → report its version and **HALT**; incomplete → offer an **amendment** that asks only what is missing and rewrites nothing [Step 0].

## Steps
0. **Context first** [Step 0.5]: who the project is for and what is at stake → recommend rigor, doc scale, compliance (Level 0 table, `spec-kit/references/rigor.md`); an mvp records what graduates it.
1. **Mode** [Step 1]: project files found → brownfield (detected summary and proposals for the user to correct); none → **ASK**: free-text or wizard.
2. Greenfield only [Step 2a / 2b]: free-text inference table, or the wizard's levels — purpose, traits, architecture, technology; **WAIT** for "all good" or corrections.
3. Pre-fill the 12 principles [Step 2c]: purpose matrix → rigor → traits; the stricter wins.
4. **Principles — ONE table, ONE confirmation** [Step 3]: options from the principles reference [Step 2d]; the recommended option per row, rows the rigor fixes marked and not asked, no database → Principle 10 skipped [Step 4]; then the walk-through — each principle's 3 options with pros and cons, the user picks ("confirm the rest" ends it): standard / regulated every open row, mvp the 4 key ones and the rest on request; regulated fixes 4 rows. Rationale optional, inline.
5. Write `specs/constitution.md` from `spec-kit/templates/constitution-template.md` [Step 5]; version per [Step 6].
6. **Delivery — asked once** [Step 6.5]: pipeline, branches, deployment, how the running product is tested end to end — by purpose, so a game, a library or a firmware image is not given a web shape; brownfield asks only what the repository does not show.
7. **Project documents** [Step 7]: `rigor:`, the profile's keys shown as ONE table and confirmed, the demo walk, the doc scale (small / platform), a light epic offered to an mvp, AGENTS.md.

## Done when
- [ ] Every principle confirmed by the user in the table, fixed by the rigor, or listed as a default — never silently; skipped ones listed with a reason.
- [ ] `mcp_spec_kit_project_status` shows nothing unanswered: `delivery.unanswered` and `profile.unset` empty, or each left open by the user's word.
- [ ] MCP (optional): `mcp_spec_kit_project_set_constitution(status="present")`. Commit directly (`spec-kit/references/commits.md`).

## Next
Report mode, inferred items, chosen options, scale. Platform → `spec-kit-design` **map**, then `spec-kit-specify`; small → `spec-kit-specify`.
