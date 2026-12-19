# Merge Checklist
# Checklist version: 2

Set by the constitution (2026-12-10). The final review runs each command (`review_run`), saves
the output as `evidence/final-<check>.txt` and judges every item; a failing **blocking** item →
NOT READY. Empty command → judged by reading the diff.

---

## Commands

```
build:
test:          cd spec-kit-mcp-server && ~/.hermes-venv/bin/python3 test_units.py && ~/.hermes-venv/bin/python3 test_workflow.py && ~/.hermes-venv/bin/python3 test_skills.py
lint:
format_check:

# Where the checks run — local: CI has no manual trigger and does not run test_units.py
review_run:    local
ci_jobs:       test=spec-kit tests/test
ci_status:     gh run list --branch {branch} --workflow mcp-tests.yml --limit 1 --json databaseId,headSha,conclusion
pr_checks:     gh pr view {pr} --json headRefOid,statusCheckRollup,reviews

# Acceptance — the suites write no JUnit XML, so acceptance_fast / acceptance_fast_results are
# not set: an AC is verified as a `command` criterion with a saved output file.
acceptance_max_rounds:    5
e2e_env:            none

# Profile keys — rigor standard (spec-kit/references/rigor.md)
acceptance_run:     after-review
review_max_rounds:  2
final_review:       fresh
premerge_findings:  tasks
test_freeze:        diff
demo_checkpoint:    ui
evidence_images:    external

# Lanes — one lane holds everything that runs or is installed (the server, the skills and their
# references, the scripts, CI). A commit outside every lane that changes only documents
# (AGENTS.md, README.md, CHANGELOG.md, user-guide.md, docs/) stales no review or acceptance round.
# Set 2026-12-19 by the owner (003-loop-report D-011).
lanes:
  toolkit:  spec-kit-mcp-server/**, src/**, scripts/**, .github/**  →  cd spec-kit-mcp-server && ~/.hermes-venv/bin/python3 test_units.py && ~/.hermes-venv/bin/python3 test_workflow.py && ~/.hermes-venv/bin/python3 test_skills.py
```

## Generic gate

| # | Item | Blocking |
|---|------|----------|
| G1 | Branch merges cleanly into the base (`diff_scan` merge-conflict check) | yes |
| G3 | Full test suite passes (all three suites); the CI run on the reviewed commit recorded as `ci:<id>` | yes |
| G4 | Lint / format clean — once a linter is configured (constitution, Principle 2) | no |
| G5 | No secrets, keys, certificates, backups or `.env` files in the diff (`diff_scan`) | yes |
| G6 | No conflict markers, focused tests, debugger statements (`diff_scan`) | yes |
| G7 | New TODO/FIXME carry a ticket reference or are removed | no |
| G8 | Every changed file is in scope (`diff_scan` unplanned-change list explained) | yes |
| G10 | Tool, key or artifact-format changes are intentional and documented (breaking → called out, `migration.md`) | yes |
| G11 | New dependencies: justified against Principle 4 (minimal), `requirements.txt` updated | yes |
| G12 | Installer or configuration changes documented | yes |
| G14 | Commit messages follow `specs/git-conventions.md` | no |
| G15 | PR description drafted (what / why / how verified / risks / rollback) | no |

## Project rules

| # | Item | Blocking |
|---|------|----------|
| P1 | `speckit/` modules import downwards only: no top-level import cycle, no `mcp` import outside `server.py`. The one deferred import (`state` → `lint`, `state.py:338`) is listed as debt; no new one is added | yes |
| P2 | A lint rule, diff check or setting lives in its registry (`lint.py` `RULES`, `scan.py` `CHECKS`, `KEY_SPECS`), not in `server.py` | yes |
| P3 | Each `src/skills/<skill>.md` is ≤ 60 lines and changed together with `src/references/skills/<skill>.md` | yes |
| P4 | The Claude Code edition is generated (`scripts/install-claude.sh`) and in parity; never hand-edited | yes |
| P5 | `README.md`, `user-guide.md`, `AGENTS.md` and `CHANGELOG.md` updated where the change makes them wrong | yes |
