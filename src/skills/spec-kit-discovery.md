---
name: spec-kit-discovery
description: >
  Load when the user says 'spec-kit discovery [name]', 'speckit discovery [name]', "discovery [topic]", "start a discovery for [idea]", "design document for [idea]", "spike [question]", "plan the spikes for [discovery]", "run spike [SP-###]", "reconcile discovery [name]", "discovery status [name]", or "is [discovery] ready for an epic" — a discovery: a high-level design document worked out with another model as devil's advocate, its risky assumptions tested by spikes, reconciled and handed to an epic. Only for projects that keep `discovery_dir` in specs/git-conventions.md.
version: 1.0.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec-kit, discovery, design, spike, devils-advocate]
    related_skills: [spec-kit-epic, spec-kit-specify, spec-kit-design, spec-kit-workflow]
---

# spec-kit-discovery

**Phase**: before an epic (standalone) · **Persona**: architect and sceptic — one question, the design that answers it, the assumptions that could sink it tested before anyone builds; never code-level design.
**Purpose**: run a discovery in `[discovery_dir]/[discovery]/`: **D1 frame** `brief.md` → **D2 design ⇄ devil's advocate** `design.md` + `review.md` + `decisions.md` → **D3 spike plan** `spikes.md` → **D4 spikes** `spikes/SP-###-name.md` → **D5 reconcile** (readiness verdict) → **D6 hand-off** to `spec-kit-epic`. It may **loop**: the owner refines the design or adds a constraint at any time, and that opens the next cycle (D2 → D5 on the delta). A discovery is **whether and how**; an epic is **what, in what order**.
**Not for**: projects without `discovery_dir` (say so, stop); a feature whose design is obvious (→ `spec-kit-specify`); a known goal and architecture (→ `spec-kit-epic`); how a module works today (→ `spec-kit-design`).
**The boundary**: high-level design only — components, responsibilities, boundaries, contracts as prose or data shapes, alternatives, scope by version, risks, rulings. No functions, classes, algorithms or file-by-file plans; spike code is thrown away, only its findings are committed.
**Full procedure**: `spec-kit/references/skills/spec-kit-discovery.md` — one section per stage; read the stage you are in.

## Before writing
- Preflight checks 1 and 4 (`spec-kit/references/preflight.md`). `discovery_dir` from `specs/git-conventions.md`; absent → **ASK** once (default `specs/discovery`); declined → stop. **Cycle and stage** = `mcp_spec_kit_discovery_status(discovery)` (derived from the files; no MCP: the first missing file, then the first open item in it); an existing file is patched, never rewritten — except `design.md` at the hand-off [D6 Hand-off]. A new discovery takes `next_discovery_id` from the same tool.
- Load the constitution, the ADR index, AGENTS.md and the module design docs (`design_dir`) the discovery touches.
- How the stages run at this project's rigor, and who the devil's advocate is (`discovery_da`) [Rigor].
- **Scope is bounded** [Scope control]: the brief sets a goal sentence and an appetite (a 1.0 scope cap); a true finding is deferred by default; every round also asks what can leave; an addition names what it displaces.

## Stages
1. **D1 Frame** → `brief.md` [D1 Frame]: the question, the goal sentence and the appetite, why now, the decision the discovery must enable, constraints, non-goals; **WAIT** for the owner.
2. **D2 Design ⇄ devil's advocate** → `design.md`, `review.md`, `decisions.md` [D2 Design]: draft with the owner; another model attacks it; every finding is verified against its source, then accepted, rejected with evidence, or ruled by the owner (quoted); round N+1 reviews the delta; a scope sweep after every scope ruling.
3. **D3 Spike plan** → `spikes.md` [D3 Spike plan]: the readiness pass — every gap is a design-changing unknown (spike, first), an implementation-shaping unknown (spike, or a `[SEAM]` probe later), or a paper exercise (written into the design); each spike has a question, alternatives, the evidence that settles it, a timebox; **WAIT** for the owner.
4. **D4 Spikes** → `spikes/SP-###-name.md` [D4 Spikes]: one at a time, in a throwaway environment, measured directly; the write-up names the design sections it changed, patched in the same commit; what is found on the way is reported, not fixed; a result that breaks the design → back to D2.
5. **D5 Reconcile** → `design.md`, a readiness round in `review.md` [D5 Reconcile]: every consequence in its section, contradictions and leftovers swept, accepted risks with owner and date, the scope table final; verdict READY-FOR-EPIC / READY-WITH-RISKS / NOT-READY; **WAIT** for the owner.
6. **Refine — a new cycle** [Cycles]: the owner refines or constrains the design (also after a READY verdict, also after hand-off), or the verdict is NOT-READY → one row in `brief.md` `## Refinements` and a ruling in `decisions.md`; the next cycle runs D2 → D5 on the delta only — earlier spikes are kept, each marked still valid or `invalidated`.
7. **D6 Hand-off** [D6 Hand-off]: **distil** — `design.md` → `design-history.md` (kept cold), `design.md` written again as what is to be built (no finding ids, no cut story, later versions a line each; every `SC-##` / `DAC-##` kept), `## Superseded` in `decisions.md`, the copy checked by a reader other than the author; then Status → accepted; `spec-kit epic [name]` with `**Discovery**: [discovery]` reads the brief, the design, the rulings and the open spikes — and decides none of them again; `mcp_spec_kit_discovery_status` then reports every acceptance criterion (`DAC-##`), 1.0 scope row (`SC-##`) or deferred spike the epic left out.
- Each stage and each spike ends in its own commit (`spec-kit/references/commits.md`), after `mcp_spec_kit_discovery_status` shows no error.

## Done when
- [ ] Stage file written, patched not rewritten; every finding has an outcome (accept / defer / accept-risk / reject / ruling); 1.0 scope within the appetite or raised by a ruling; the owner's rulings quoted with name and date; every finished spike names its consequence; `design.md` holds no code-level design.

## Next
D1 → D2 → D3 → D4 (per spike) → D5 → (refine → D2 … D5, as often as needed) → D6 → `spec-kit-epic` E1 with `**Discovery**: [discovery]`.
