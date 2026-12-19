# Decisions and Assumptions: Evidence capture

> Every question the workflow could not put to a human is an **assumption**, not a ruling.
> Record it here with the alternative not taken; a reviewer reads this file first. A real
> ruling quotes the user's words. Append only; close lists the assumptions still unconfirmed.

| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |
|----|------------|------|-------|----------|-------|------------------------|--------|------------|
| D-001 | 2026-12-19T22:44:23Z | ruling | Phase 1 | Size for 004-evidence-capture? | M | S; L | user: "M (Recommended)" | — |
| D-002 | 2026-12-19T22:44:23Z | assumption | Phase 1 | Does the server read the new lines (commit, start time, oracle) of an evidence file? | No — the gate, lint and the acceptance tools keep reading the first line; a check's pass does not go stale by its commit line. The epic's plan gives the file the new lines and keeps the old form valid; staleness by commit belonged to row #8, dropped | A check goes stale when a later commit touches the code it covered | agent:claude | final-review |
| D-003 | 2026-12-19T22:44:23Z | assumption | Phase 1 | Which pipeline answers can the script read? | The answer of the merge checklist's `ci_status` command as this repository writes it (`gh run list … --json databaseId,headSha,conclusion`): a run id, its commit and its result; any other answer is recorded as unreadable, never PASS | A per-project parser setting; reading Azure DevOps and GitLab answers too | agent:claude | final-review |
