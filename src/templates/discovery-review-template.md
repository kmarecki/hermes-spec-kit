# Discovery review: [DISCOVERY NAME]

> One `## Round N` per devil's advocate pass, appended. D2 rounds attack the design; the D5 round gives
> the readiness verdict; a `D2 cut` round (due from the third cycle) only removes. Every round uses the skill's fixed brief (`discovery-da-brief-template.md`). A later cycle (brief.md `## Refinements`) appends its own rounds — `cycle 2`, … — on the delta only. Every finding is verified against its source before it gets an outcome.

## Round 1 — [YYYY-MM-DD] — cycle 1 — D2 design — devil's advocate: [review:<agent> · model: <model> | pasted by the owner from <model>]

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F1 | blocking / major / minor | §… | | [file, setting or source — true / false / partly] | accept / defer → [fallback; where it goes] / accept-risk → DD-### / reject (evidence) / owner ruling → DD-### | §… |

**The author's own corrections this round**: [earlier claims found wrong, and where they were fixed — or none]
**Scope sweep**: [what moved between versions, and the leftovers removed — or n/a]
**Cuts proposed** (the brief's part B — every round): [scope row → needed for the goal? → the fallback → the outcome: cut / moved to `could` / kept by ruling DD-###] · **1.0 scope**: [N must rows of a cap of M — within appetite: yes / no]
**Open after this round**: [blocking findings still open — none → the loop ends]

<!-- `Applied in` stays empty until the change is made: an accepted or ruled blocking finding with an empty
     `Applied in` keeps the discovery at D2 (discovery_status). A rejected finding needs none. -->

## Round N — [YYYY-MM-DD] — cycle 1 — D5 readiness — devil's advocate: [review:<agent> · model: <model>]

**Verdict**: READY-FOR-EPIC | READY-WITH-RISKS | NOT-READY · **Within appetite**: yes | no
**Approved-by**: [rigor regulated — <owner> — "<quoted words>"; delete otherwise]

Is this enough to start an epic — what would the first feature have to invent? [answer]
Spike consequences in their sections: [all / which not] · contradictions and leftovers: [none / list] ·
accepted risks with owner and date: [all / which not] · code-level design in design.md: [none / where] ·
risks the epic inherits: [list]
