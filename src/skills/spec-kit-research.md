---
name: spec-kit-research
description: >
  Load when the user says 'spec-kit research [name]', 'speckit research [name]', "research [topic]", "start a research for [idea]", "design document for [idea]", "spike [question]", "plan the spikes for [research]", "run spike [SP-###]", "reconcile research [name]", "research status [name]", or "is [research] ready for an epic" — a research: a high-level design document worked out with another model as devil's advocate, its risky assumptions tested by spikes, reconciled and handed to an epic. Only for projects that keep `research_dir` in specs/git-conventions.md.
version: 1.0.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec-kit, research, design, spike, devils-advocate]
    related_skills: [spec-kit-epic, spec-kit-specify, spec-kit-design, spec-kit-workflow]
---

# spec-kit-research

**Phase**: before an epic (standalone) · **Persona**: architect and sceptic — one question, the design that answers it, the assumptions that could sink it tested before anyone builds; never code-level design.
**Purpose**: run a research in `[research_dir]/[research]/`: **R1 frame** `brief.md` → **R2 design ⇄ devil's advocate** `design.md` + `review.md` + `decisions.md` → **R3 spike plan** `spikes.md` → **R4 spikes** `spikes/SP-###-name.md` → **R5 reconcile** (readiness verdict) → **R6 hand-off** to `spec-kit-epic`. It may **loop**: the owner refines the design or adds a constraint at any time, and that opens the next cycle (R2 → R5 on the delta). A research is **whether and how**; an epic is **what, in what order**.
**Not for**: projects without `research_dir` (say so, stop); a feature whose design is obvious (→ `spec-kit-specify`); a known goal and architecture (→ `spec-kit-epic`); how a module works today (→ `spec-kit-design`).
**The boundary**: high-level design only — components, responsibilities, boundaries, contracts as prose or data shapes, alternatives, scope by version, risks, rulings. No functions, classes, algorithms or file-by-file plans; spike code is thrown away, only its findings are committed.
**Full procedure**: `spec-kit/references/skills/spec-kit-research.md` — one section per stage; read the stage you are in.

## Before writing
- Preflight checks 1 and 4 (`spec-kit/references/preflight.md`). `research_dir` from `specs/git-conventions.md`; absent → **ASK** once (default `specs/research`); declined → stop. **Cycle and stage** = `mcp_spec_kit_research_status(research)` (derived from the files; no MCP: the first missing file, then the first open item in it); an existing file is patched, never rewritten. A new research takes `next_research_id` from the same tool.
- Load the constitution, the ADR index, AGENTS.md and the module design docs (`design_dir`) the research touches.
- How the stages run at this project's rigor, and who the devil's advocate is (`research_da`) [Rigor].

## Stages
1. **R1 Frame** → `brief.md` [R1 Frame]: the question, why now, the decision the research must enable, constraints, non-goals; **WAIT** for the owner.
2. **R2 Design ⇄ devil's advocate** → `design.md`, `review.md`, `decisions.md` [R2 Design]: draft with the owner; another model attacks it; every finding is verified against its source, then accepted, rejected with evidence, or ruled by the owner (quoted); round N+1 reviews the delta; a scope sweep after every scope ruling.
3. **R3 Spike plan** → `spikes.md` [R3 Spike plan]: the readiness pass — every gap is a design-changing unknown (spike, first), an implementation-shaping unknown (spike, or a `[SEAM]` probe later), or a paper exercise (written into the design); each spike has a question, alternatives, the evidence that settles it, a timebox; **WAIT** for the owner.
4. **R4 Spikes** → `spikes/SP-###-name.md` [R4 Spikes]: one at a time, in a throwaway environment, measured directly; the write-up names the design sections it changed, patched in the same commit; what is found on the way is reported, not fixed; a result that breaks the design → back to R2.
5. **R5 Reconcile** → `design.md`, a readiness round in `review.md` [R5 Reconcile]: every consequence in its section, contradictions and leftovers swept, accepted risks with owner and date, the scope table final; verdict READY-FOR-EPIC / READY-WITH-RISKS / NOT-READY; **WAIT** for the owner.
6. **Refine — a new cycle** [Cycles]: the owner refines or constrains the design (also after a READY verdict, also after hand-off), or the verdict is NOT-READY → one row in `brief.md` `## Refinements` and a ruling in `decisions.md`; the next cycle runs R2 → R5 on the delta only — earlier spikes are kept, each marked still valid or `invalidated`.
7. **R6 Hand-off** [R6 Hand-off]: Status → accepted; `spec-kit epic [name]` with `**Research**: [research]` reads the brief, the design, the rulings and the open spikes — and decides none of them again.
- Each stage and each spike ends in its own commit (`spec-kit/references/commits.md`), after `mcp_spec_kit_research_status` shows no error.

## Done when
- [ ] Stage file written, patched not rewritten; every finding has an outcome; the owner's rulings quoted with name and date; every finished spike names its consequence; `design.md` holds no code-level design.

## Next
R1 → R2 → R3 → R4 (per spike) → R5 → (refine → R2 … R5, as often as needed) → R6 → `spec-kit-epic` E1 with `**Research**: [research]`.
