# spec-kit-test — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## Log before fix
ALWAYS write the bug to `bugs.md` first, then HALT. Do not fix, plan or read source code; the
user says `bugfix [feature]` to start the loop.

## Bug entry
The fields and their order: `spec-kit/templates/bugs-template.md` (with `compliance: baseline` also
`Security: yes | no` — `spec-kit/references/compliance.md` §5). Append at the end of the log;
confirm each entry with the user. A bugs.md written before the summary table was dropped still has
`## Summary` after a `---`: insert before that separator and keep its row and counts true — lint
checks them while the table exists.
Status vocabulary and the oracle rule: `spec-kit/references/evidence.md`.

## Accept mode — what `acceptance.md` §5–6 leaves to this skill
PREREQ: every task `[X]`; the spec has ACs; lint shows no "has no [TEST] [AC-###] task" error.
N = rounds in acceptance.md + 1. A bug logged by the loop: Severity major (critical for a security
or data AC), Source: acceptance round N. Loop-fixed bugs stay `claimed`
(`Evidence: output:evidence/acceptance-r<N>.txt`) until an oracle.

## Verify
Oracle required: the user's quoted words, a green `ci:<run-id>` on that commit, or
`review:<other-agent>`. The implementing agent's claim → refuse. Set `Status: verified` +
`Verified-by:`. All verified and (no ACs or latest round PASS) → "run `final review [feature]`".

## Commit
`mcp_spec_kit_lint_artifacts` → 0 errors; messages: `spec-kit/references/commits.md`.
