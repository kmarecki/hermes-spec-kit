# Epic: [EPIC NAME]

**Id**: [NNN-short-name — NNN = the tracker's epic number (ADO / Jira) when one exists, else the next free number] · **Discovery**: [discovery id — when this epic comes from `spec-kit-discovery`; delete otherwise]
**Tracker**: [ADO Epic #NNN / link / none] · **Status**: specified | planned | broken-down | reviewed | building | closed · **Owner**: [name] · **Opened**: [DATE]
**Goal**: [one sentence — the outcome, not the feature list]
**Feature defaults**: [optional — size ≤ M · security ≥ low · history: on — what every feature of this epic starts from; delete otherwise]

> Stage E1 of `spec-kit-epic`. An epic is a body of work in *time*: many single-spec features
> towards one goal. This file is the epic's spec: WHAT and WHY. HOW across features is
> `plan.md`; the ordered features are `features.md`; reviews append to `review.md`.

## Problem and users *(why now)*

[Who has the problem, what it costs them today, why this programme now. 3–6 lines; a reader
should be able to say "no" to it.]

## Success metrics *(post-launch, lagging — measured after the epic closes)*

| Metric | Today | Target | Measured how / when |
|--------|-------|--------|---------------------|

## Alternatives considered

| Alternative | Why not (or: why not yet) |
|-------------|---------------------------|
| Do nothing | |
| [smaller / different approach] | |

## Scope

- **Appetite**: [what this epic is worth — time, people; from the discovery's brief when there is one] — a feature added later displaces a row or needs an `ED-###` that raises it

- **In**: [bounded list] · **Out (non-goals)**: [explicit — what a reader would assume is in, but is not]
- Stakeholders / owners of a ruling: [who decides scope, who accepts]

## Epic acceptance criteria *(the done-when — measurable, verifiable at the end)*

- *(from a discovery: each EAC cites the `DAC-##` it carries, e.g. "… (DAC-01)"; a criterion or scope row left out is dropped here by name, with the owner's words)*
- **EAC-001** [outcome, e.g. "every Analyze tab serves from the reader; no V2 request reaches a V1 reporting SP"] — Verify: [feature ACs AC-… of NNN / probe / command / user]
- **EAC-002** [outcome] — Verify: […]

## Cross-feature rules

Rules every feature in this epic must obey — the reviews check them like constitution MUSTs.

- [e.g. "No new reader rollup without a golden file"] · [e.g. "V1 is frozen — ADR 0012"]

## Security & Privacy at epic level *("None — because …" is valid; with `compliance: baseline` no answer may stay empty — ISO/IEC 27001 A.5.8)*

| Question | Answer |
|----------|--------|
| New trust boundary, tenant path or external surface the epic introduces | |
| Personal data the epic starts to collect, display, export or log | |
| Secrets, dependencies, infrastructure the epic adds | |

## Assumptions and open questions

- [assumption — to be confirmed by …] · [NEEDS CLARIFICATION: …] *(max 3)*
