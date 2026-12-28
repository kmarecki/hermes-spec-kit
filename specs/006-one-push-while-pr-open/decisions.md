# Decisions and Assumptions: One push while a pull request is open

> Every question the workflow could not put to a human is an **assumption**, not a ruling. Append only.

| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |
|----|------------|------|-------|----------|-------|------------------------|--------|------------|
| D-001 | 2026-12-28T22:57:37Z | ruling | Phase 1 | When may an agent push? | No pull request open: after each commit. One open: commit locally, run the local acceptance, push once with the closing commit. A third value of `always_push`, on its own branch | `always_push: false`; a hook | user: "yes, add until-pr to hermes-spec-kit on its own branch using spec-kit workflow there" | — |
| D-002 | 2026-12-28T22:57:37Z | ruling | Phase 1 | Is this branch pushed? (this repository says `always_push: true` and `ci_before_pr: required`) | No: the work stays local until the owner says so. The close waits for it, because its gate needs a pipeline run | push and open the pull request | user: "yes …" to "add the until-pr option …, on its own branch and without pushing?" | — |
| D-003 | 2026-12-28T22:57:37Z | assumption | Phase 1 | Size? | M: two layers, about 12 files, 6 criteria | S; L | agent:claude (the signals of sizing.md) | final-review |
| D-004 | 2026-12-28T22:57:37Z | assumption | Phase 1 | A gate or review that reads the pipeline needs a push before the close, although the pull request is open. Allow it? | Yes, one push per commit that pipeline must run on (FR-003); a project with local checks and `ci_before_pr` optional never needs it | refuse; such a project could then never close | agent:claude | final-review |
| D-005 | 2026-12-28T22:57:37Z | assumption | Phase 1 | Does a draft pull request count as open, and what if the agent cannot find out? | Both count as open: a push too few is harmless, one too many starts a pipeline | a draft does not count | agent:claude | final-review |
