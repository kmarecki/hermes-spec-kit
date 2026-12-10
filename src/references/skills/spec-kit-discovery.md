# spec-kit-discovery — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## Rigor
By `spec-kit/references/rigor.md`. **Who attacks the design** is `discovery_da` in `specs/git-conventions.md`, with the values of `final_review` (`fresh` · `other-model` · `other-family` · `other-agent`); absent → by rigor: **mvp** — `fresh`, ONE round, only design-changing spikes, the owner's word is the readiness verdict · **standard** — `other-model`, rounds until no blocking finding is open (cap `review_max_rounds`, default 2), design-changing spikes required · **regulated** — `other-family` or `other-agent`, every planned spike run, evidence definitive, and on the readiness verdict `**Approved-by**:` a named human, quoted. No second model or sub-agent available when the value asks for one → **STOP and ASK**; a self-review is never relabelled. The devil's advocate's findings may arrive pasted by the owner from another tool — the round header names the model that wrote them.

## Cycles — a discovery may loop
A discovery is not one pass. **A cycle** is D2 → D3 → D4 → D5; the first is cycle 1. The next cycle opens when:
- the **owner refines** the design or adds a constraint — at any time: mid-spikes, after a READY verdict, after the hand-off;
- a spike **refutes** an assumption that more than one section rests on;
- the readiness verdict is **NOT-READY**.
Opening it is one row in `brief.md` → `## Refinements` (cycle number, date, the refinement or new constraint in the owner's words, the `DD-###` ruling that records it). From then on the earlier verdict no longer counts. The new cycle does **the delta only**:
- D2 — the devil's advocate reviews what changed and what the change touches; the round header says `cycle N`;
- D3 — a `## Cycle N` section in `spikes.md`: new gaps, new spikes (numbers continue), and for every earlier spike one word — *still valid*, or status `invalidated` with the spike that re-runs it (`→ SP-###`) or `dropped`; "no new spikes" is a valid plan, and still needs the owner's approval;
- D4, D5 — as in the first cycle.
There is no cap on cycles; each one stays visible in `brief.md`, `review.md` and `spikes.md`, so the reasons the design moved can be read later. After a hand-off, a new cycle sets the brief's Status back from accepted, and the epic records the change as an `ED-###` amendment.

**State and lint** come from `mcp_spec_kit_discovery_status(discovery)`: the cycle, the stage, what comes next, the next spike and the next `SP-###`, and the errors — a finding without an outcome, a cited ruling that `decisions.md` does not hold, a ruling without the owner's quoted words, a finished spike without its write-up or its consequence, an invalidated spike with no successor, accepted without a READY verdict in the current cycle (rigor regulated: without `**Approved-by**:`), and after the hand-off what the epic left out [D6 Hand-off]. A code block in `design.md` other than text, a data shape or a diagram is a warning. Without an id the tool lists the discoveries and the next discovery number. Fix the errors before a commit.

## D1 Frame → `brief.md` (`spec-kit/templates/discovery-brief-template.md`)
Id `NNN-short-name`: `next_discovery_id` from `mcp_spec_kit_discovery_status()` (no MCP: highest in `[discovery_dir]` + 1, three digits), or the tracker's number when the owner names one. The question in one sentence; why now; **the decision this discovery must enable** (build / adopt / drop, which architecture, what V1 holds); constraints (constitution, ADRs, existing modules — paths); non-goals; who owns the decision. ≤ 1 page. **WAIT** for the owner's confirmation. Commit `spec(discovery): [discovery] frame`.

## D2 Design ⇄ devil's advocate → `design.md`, `review.md`, `decisions.md` (`discovery-design-template.md`, `discovery-review-template.md`, `decisions-template.md`)
**Draft** `design.md` with the owner: purpose, goals and non-goals; the design at the level of components, responsibilities, boundaries and contracts (prose or a data shape — never code); the scope table by version, each V1 row with a stable `SC-##`; prior art and build-or-adopt; how a user experiences it (a walkthrough with the exact commands, where the design has a user-facing surface); risks; acceptance criteria for the first version, each a `DAC-##`.
**Attack**: hand the devil's advocate the brief and the design with one instruction — find what is wrong, missing or contradictory, and ground every claim in a file or a source. One `## Round N — [date] — cycle C — D2 design — …` in `review.md` per pass.
**Triage** every finding, in this order:
1. **Verify** the claim against its real source (the file, the setting, the documentation) — a finding may be wrong, and so may the author's own earlier claim; correct either in the open.
2. One **outcome**: *accept* → patch the named section, then fill `Applied in` — a blocking finding stays open until it is filled · *reject* → the evidence · *owner ruling* → options with one recommended, **WAIT**, the answer quoted in `decisions.md` (`DD-###`, owner, date; an accepted risk is a ruling too).
**Round N+1** reviews the delta only. The loop ends when no blocking finding is open, or at the cap — then the owner decides.
**Scope sweep** after every ruling that moves something between versions: search the whole document for what moved (commands, table rows, criteria, states) and mark or remove each leftover.
Commit per round: `spec(discovery): [discovery] design round N`.

## D3 Spike plan → `spikes.md` (`discovery-spikes-template.md`)
The readiness pass asks one question: is the design enough to start an epic? List every gap, then sort it:
- **design-changing unknown** — a wrong assumption would change a section → a spike, run first;
- **implementation-shaping unknown** — it decides how a part is built, not whether the design holds → a spike here, or deferred to a `[SEAM]` probe in the feature that meets it;
- **paper exercise** — answered by writing, not by running anything → patch `design.md` now;
- **contradiction or leftover** → fix now.
Everything goes under `## Cycle C` in `spikes.md`. Each spike row: `SP-###` (`next_spike_id` from the tool), the question, the hypothesis **and its alternatives** (so a result can refute it), the evidence that settles it — *definitive* (a system interface, the source code, a real run) before *circumstantial* (names, paths, output that has more than one cause) — the method, a timebox, the order. **WAIT** for the owner to approve the list. Commit `spec(discovery): [discovery] spike plan`.

## D4 Spikes → `spikes/SP-###-name.md` (`discovery-spike-template.md`), one commit each
- **Throwaway environment**: a scratch directory outside the repository; never change the user's global configuration, credentials or installed tools — copy what is needed into the scratch environment. A real install is the owner's step, after the discovery.
- **Measure, do not infer**: read the state directly; plant a canary to prove a negative; run the control case; when two results conflict, the definitive source wins.
- **Write-up**: question · set-up (versions) · results table · findings · **consequence** — the `design.md` sections changed, patched in the same commit · not covered · confidence.
- **Found on the way** (a bug, an unsafe default, a wrong document) goes into the write-up and to the owner — it is not fixed inside the discovery.
- A result that breaks the design → status `refuted`, back to D2 for those sections; a spike that could not run → `blocked`, with what it needs.
- Spike code stays in the scratch directory and is never committed.
Commit `spec(discovery): [discovery] spike SP-### (confirmed | refuted | partial)`.

## D5 Reconcile → `design.md`, a readiness round in `review.md`
Every spike's consequence stands in the section it affects, and the spike table in `spikes.md` is complete; contradictions and leftovers are swept once more; every accepted risk names its owner and date; the scope table is final; `design.md` still holds no code-level design. The devil's advocate runs the **readiness round**: is this enough to start an epic — what would the first feature have to invent? Verdict **READY-FOR-EPIC / READY-WITH-RISKS** (each risk listed) **/ NOT-READY** (→ a new cycle, [Cycles]). **WAIT** for the owner; quote them. Commit `spec(discovery): [discovery] reconcile (verdict: X)`.

## D6 Hand-off — the discovery becomes the epic's input
`brief.md` Status → accepted, with the epic's name once it exists. `spec-kit-epic` E1 with `**Discovery**: [discovery]` reads, and does not decide again: brief goal and prior art → the epic's goal, problem, alternatives · the design's acceptance criteria → `EAC-###` · `DD-###` rulings → `ED-###` (cited) · architecture and contracts → the epic plan's target architecture and seams · the scope table and its prerequisites → candidate rows for `features.md` (written by the epic) · deferred spikes → `[SEAM]` probes in those features · accepted risks → the epic's risks. **Coverage is checked**: once an epic names the discovery, `mcp_spec_kit_discovery_status` reports — as errors — a `DAC-##` that `epic.md` does not carry, and a V1 `SC-##` or a deferred spike that no row of `features.md` names (unless `epic.md` drops it by name, with the owner's words); a `DD-###` ruling the epic plan does not cite is a warning. Each check starts when the epic file it reads exists. A later finding that contradicts the design is an `ED-###` amendment in the epic, and a note in `design.md` → `## After hand-off`. Commit `spec(discovery): [discovery] hand-off`.
