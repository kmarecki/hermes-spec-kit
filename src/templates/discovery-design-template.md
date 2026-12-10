# [DISCOVERY NAME] — Design

> **Status**: PROPOSED | RECONCILED ([date]) — high-level design only: components, responsibilities,
> boundaries, contracts as prose or data shapes. No functions, classes, algorithms or file lists.
> One living document: patched, never rewritten — until the hand-off, where it is distilled to what is to be built
> and the annotated text moves to `design-history.md` (then: `**Distilled**: [date] from design-history.md — checked by [agent · model]`).
> Spike consequences are written into the section they change.

## 1. Purpose, goals, non-goals
[Goals for the first version · explicit non-goals]

## 2. Scope by version
**The thinnest end-to-end slice**: [what runs first, start to finish, with everything else stubbed or done by hand — the epic's first feature]

| ID | In 1.0 | Priority | Origin | Cost | Later (2.0 / 3.0) |
|---|---|---|---|---|---|
| SC-01 | | must / could | brief / F## / DD-### | [days] | |

> `must` rows count against the brief's **1.0 scope cap** (`discovery_status` errors above it); a `could` row is the first to go and the epic may leave it out without a word.
> A row added after the first design names its **origin** and what it **displaces** — or the ruling that raised the cap.

> Each 1.0 row keeps its `SC-##` for good: the epic's `features.md` names it in the feature that delivers it
> (`discovery_status` reports a row no feature picked up).

## 3. Design
[Components and their responsibilities · boundaries · contracts (prose or a data shape) · who decides what]

## 4. How a user experiences it
[A walkthrough with the exact commands and where each is typed — only when the design has a user-facing surface]

## 5. Risks and hazards
| Risk | Handling | Status |
|---|---|---|
| | mitigated by … / accepted — DD-###, [owner], [date] | |

## 6. Prior art — build or adopt
[What exists, what it lacks, why build / adopt / drop — with sources]

## 7. Acceptance criteria for 1.0
- **DAC-01** [Behaviour demonstrated end to end — the epic's `EAC-###` cite these ids; `discovery_status` reports one the epic does not carry]

## Appendix — Spike results
| Spike | Question | Result | Sections changed |
|---|---|---|---|
| SP-001 | | confirmed / refuted / partial | §… |

## After hand-off
[Findings from the epic that contradict this design — date, ED-### reference]
