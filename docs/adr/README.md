# Architecture decisions

> Why the system is the way it is. How it works now: [../design/](../design/README.md). New ADRs are
> written at a feature close (`spec-kit-summarize`) from `src/templates/adr-template.md`; the next
> number comes from `next_id(kind="ADR")`.

| ADR | Decision | Status | Decided |
|-----|----------|--------|---------|
| [0001](0001-no-stored-state.md) | The server keeps no state; the files under specs/ are the only truth | Accepted (retroactive) | 2026-10-22 |
| [0002](0002-one-close-gate.md) | One close gate: a single list of problems behind every tool that asks whether a feature may close | Accepted (retroactive) | 2026-12-08 |
| [0003](0003-evidence-needs-an-oracle.md) | Evidence needs an oracle other than the implementing agent | Accepted (retroactive) | 2026-10-22 |
| [0004](0004-acceptance-tests-are-frozen.md) | Acceptance tests are frozen after their failing run; a test that never failed blocks the close | Accepted (retroactive) | 2026-10-26 |
| [0005](0005-ceremony-is-rigor-times-size.md) | Ceremony is rigor × size; an absent key keeps the old behaviour | Accepted (retroactive) | 2026-10-26 |
| [0006](0006-one-screen-skills.md) | A skill is a one-screen checklist; its full procedure is loaded on demand | Accepted (retroactive) | 2026-10-22 |
| [0007](0007-one-source-two-editions.md) | One skill source, two editions; the Claude Code edition is generated | Accepted (retroactive) | 2026-10-22 |
| [0008](0008-rules-are-registries.md) | Lint rules and diff checks are registries of functions; server.py registers tools | Accepted (retroactive) | 2026-12-08 |
| [0009](0009-minimal-dependencies-plain-tests.md) | Minimal dependencies and plain-script tests | Accepted (retroactive) | 2026-06-25 |
| [0010](0010-install-by-script.md) | Distribution by clone and install script; no package, no release | Accepted (retroactive) | 2026-05-29 |
| [0011](0011-blocked-tasks-and-the-stop-answer.md) | A task that cannot complete is tagged, and the server answers whether the agent may stop | Accepted | 2026-12-15 |
| [0012](0012-loop-cost-read-from-files-and-git.md) | What the loop costs is read from the files and git, each figure with its source; only the commit counts are written down | Accepted | 2026-12-19 |
| [0013](0013-owner-waivers.md) | The owner lifts one rule for one feature by a quoted waiver; never silent, never for record integrity | Accepted | 2026-12-20 |
| [0014](0014-command-output-is-captured-not-retold.md) | A command's output is captured by a script, never retold; the review round is the only copy of the reviewer's report | Accepted | 2026-12-20 |

ADRs 0001–0010 were recorded by the design map on 2026-12-10 from what the code shows; the
original reasoning is quoted where the repository records it and marked "not recorded" where it does not.
