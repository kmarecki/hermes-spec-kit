# Decisions and Assumptions: Fix in one step

> Every question the workflow could not put to a human is an **assumption**, not a ruling.
> Record it here with the alternative not taken; a reviewer reads this file first. A real
> ruling quotes the user's words. Append only; close lists the assumptions still unconfirmed.

| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |
|----|------------|------|-------|----------|-------|------------------------|--------|------------|
| D-001 | 2026-12-21T00:38:28Z | ruling | Phase 1 | Size for 005-fix-in-one-step, after the gains were laid out (the bug half saves nothing in this repository; the rounds save about three commits per feature)? | M, the full row | S; a reduced scope (rounds and the failing-run check only, an epic amendment) | user: "size M" | — |
| D-002 | 2026-12-21T00:38:28Z | assumption | Phase 1 | Which value does each rigor propose? | mvp and standard: one commit per fix (records ride); regulated: one commit per step — the auditor reads each step, and a weaker value is a lint error there | One commit at every rigor; per-step everywhere until asked | agent:claude | final-review |
| D-003 | 2026-12-21T00:38:28Z | assumption | Phase 1 | Does one setting cover both the one-commit fix and the rounds that ride along? | Yes — both are "records ride the next commit"; two settings would be asked and documented twice | Two settings | agent:claude | final-review |
