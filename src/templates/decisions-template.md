# Decisions and Assumptions: [FEATURE NAME]

> Every question the workflow could not put to a human is an **assumption**, not a ruling.
> Record it here with the alternative not taken; a reviewer reads this file first. A real
> ruling quotes the user's words. Append only; close lists the assumptions still unconfirmed.

| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |
|----|------------|------|-------|----------|-------|------------------------|--------|------------|
| D-001 | [timestamp] | assumption | [Phase N] | [a non-blocking question, or an ASK that had no human answer] | [what the agent did] | [what it did not do] | agent:[name] | [demo \| final-review → later: confirmed <date> — user: "<words>"] |
| D-002 | [timestamp] | ruling | [Phase N] | [the question put to the user] | [what was decided] | — | user: "[quoted words]" | — |
| D-003 | [timestamp] | waiver | [Phase N] | [the rule not met, why] | rule: [id] · [subject, optional] | [work not done] | user ([date]): "[words]" | — |

**Confirm at**: where an assumption gets its human answer — `demo` (the `[DEMO]` task: anything visible in the running slice) or `final-review` (the owner round). Blocking questions (`spec-kit/references/preflight.md` 6) are asked at once and never wait here.

**Kinds**: `assumption` (no human answered — to be confirmed or reversed), `ruling` (a human decided; quote them), `reversed` (a later entry overturns an earlier one — name it), `ask` (a blocking question still open — preflight 6: its tasks carry `[BLOCKED: D-###]`; answered by a later `ruling`, its last cell then `answered D-###`), `waiver` (one rule lifted for this feature — `spec-kit/references/rigor.md`, Waivers).
