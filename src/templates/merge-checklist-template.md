# Merge Checklist
# Checklist version: 1

Copy to `specs/merge-checklist.md`; the project owns it — every key, item and table may be
edited or dropped (absent key = the default shown). The final review runs each command
(`review_run`), captures the output as `evidence/final-<check>.txt` (`spec-kit-capture.sh` —
`spec-kit/references/evidence.md`) and judges every item; a
failing **blocking** item → NOT READY. Empty command → judged by reading the diff.

---

## Commands

```
build:         [e.g. dotnet build -warnaserror | npm run build]
test:          [the FULL suite, e.g. dotnet test | npm test -- --watch=false]
lint:          [e.g. npm run lint]
format_check:  [e.g. dotnet format --verify-no-changes | npm run prettier:diff]
extra:         [any other command that must pass, e.g. architecture tests]

# Where the checks run (default local = every command above, on this machine)
review_run:    local                       # local | ci (queue ci_jobs) | pr (the checks of the draft PR implement opens — commits.md)
ci_jobs:       [check=pipeline/job, …, e.g. test=Tests-BuildValidation/BffUnitTests, lint=Web/eslint]
ci_queue:      [e.g. az pipelines run --name {pipeline} --branch {branch} | gh workflow run {pipeline} --ref {branch}]
ci_status:     [per-job results + source commit, e.g. az pipelines runs show --id {run} | gh run view {run} --json headSha,jobs]
pr_checks:     [the PR's checks, their commit + approvals, e.g. az repos pr show --id {pr} | gh pr view {pr} --json headRefOid,statusCheckRollup,reviews]

# Acceptance loop (spec-kit/references/acceptance.md) — results must be JUnit XML or TRX
acceptance_fast:          [the FULL unit + integration + component suites writing results, e.g.
                           dotnet test --logger "trx;LogFileName=acc.trx" && npm test -- --reporter=junit --outputFile=test-results/acc.xml]
acceptance_fast_results:  [comma-separated globs, e.g. **/TestResults/acc.trx, test-results/acc.xml]
acceptance_e2e:           [ONE feature's specs only — {specs} is replaced, e.g.
                           PLAYWRIGHT_JUNIT_OUTPUT_NAME=test-results/e2e.xml npx playwright test {specs} --reporter=junit
                           | npx cypress run --spec {specs} --reporter junit --reporter-options mochaFile=test-results/e2e-[hash].xml]
acceptance_e2e_results:   [e.g. test-results/e2e-*.xml]
acceptance_e2e_ready:     [exit 0 when the stack is up, e.g. curl -sf http://localhost:4200 >/dev/null]
acceptance_max_rounds:    5
# ui_acceptance:      e2e                # manual | e2e — e2e: UI criteria are accepted by the e2e platform (acceptance_e2e), `manual` only for what no tool can judge — absent: manual
# e2e_env:            local              # local | preview | none — where the running product is exercised before merge — absent: local
# run_local:          [the command that starts the product for e2e and the demo, e.g. docker compose up -d --wait | npm run dev | the game in batch / play mode]

# Profile keys — the values per rigor are in spec-kit/references/rigor.md (the one table); the lines
# below only show the format. The constitution uncomments the set for the project's rigor; a commented
# or absent key keeps the behaviour named last on its line. Each key is read from this file only.
# acceptance_run:     after-review       # before-review | after-review — absent: before-review (accept loop, then review)
# review_max_rounds:  2                  # final-review rounds before a human decides — absent: unlimited
# final_review:       fresh              # self-check | fresh | other-model | other-agent — absent: by process level
# premerge_findings:  tasks              # bugs | tasks (BF-### + a findings row) — absent: bugs
# test_freeze:        diff               # hash | diff | off — absent: hash
# test_author:        fresh              # self | fresh | other-agent — who writes the [AC-###] and [SEC] tests (rigor.md) — absent: self
# demo_checkpoint:    ui                 # off | ui | always — a [DEMO] task ends the first implement phase — absent: off
# demo_walk:          e2e                # human | e2e — e2e: the acceptance_e2e platform runs the slice instead of a person — absent: human
# evidence_images:    external           # commit | external — absent: commit
# regen:              [the command that regenerates derived files (clients, snapshots, lock files); run at the implement tail]
# checks:                                # the project's own quality commands — any tool; when it runs and whether it blocks is set per check (rigor.md) — absent: none
#   format:  phase → [e.g. ruff format --check . | prettier --check . | dotnet format --verify-no-changes] → warn
#   types:   phase → [e.g. mypy src | tsc --noEmit | cargo check]
#   lint:    tail → [e.g. ruff check . | npm run lint | golangci-lint run]
#   arch:    review → [e.g. the architecture tests] → block → paths=src/domain/**, src/app/**
# lanes:                                 # name: globs → the lane's local checks; a commit re-runs and stales only the lanes it touches — absent: one lane
#   api:  src/api/**, tests/api/**  →  dotnet test tests/api
#   web:  web/**  →  npm test -- --watch=false && npm run lint
# trigger_paths:                         # diff_scan compares the diff with what the spec declared — absent: no check
#   security:  src/**/Auth/**, **/Policies/**
#   seam:      src/**/Clients/**, **/contracts/**
#   ui:        web/src/**
#   migration: db/migrations/**

# Security scans — only with `compliance: baseline` (spec-kit/references/compliance.md); every final review.
# Exit 0 = pass, non-zero = finding. Check the tool really exits non-zero: `dotnet list package
# --vulnerable` exits 0 even with findings — filter its JSON. Legacy findings → an allowlist with
# reason + expiry (.trivyignore exp:, osv-scanner.toml ignoreUntil, checkov --baseline), or diff mode.
security_deps:     [.NET: dotnet list package --vulnerable --include-transitive --format json | jq -e '[.. | .vulnerabilities? // empty | .[] | select(.severity=="High" or .severity=="Critical")] | length == 0'
                    npm: npm audit --omit=dev --audit-level=high · Python: pip-audit --strict · Go: govulncheck ./...
                    any: trivy fs --scanners vuln --severity HIGH,CRITICAL --exit-code 1 .]
security_secrets:  [gitleaks git --redact --log-opts="<base>..HEAD"   (gitleaks < 8.19: gitleaks detect)]
security_sast:     [semgrep scan --error --config p/default --baseline-commit "$(git merge-base <base> HEAD)" | CodeQL / SonarQube new-code gate]
security_iac:      [checkov -d infra --compact --quiet | trivy config --severity HIGH,CRITICAL --exit-code 1 infra — delete when the project has no IaC]
```

## Generic gate (default — edit, drop or add rows)

| # | Item | Blocking |
|---|------|----------|
| G1 | Branch merges cleanly into the base (`diff_scan` merge-conflict check) | yes |
| G2 | Build passes with no NEW warnings in changed files | yes |
| G3 | Full test suite passes; CI run on the reviewed commit recorded as `ci:<id>` when a pipeline exists | yes |
| G4 | Lint / format clean | yes |
| G5 | No secrets, keys, certificates, backups or `.env` files in the diff (`diff_scan`) | yes |
| G6 | No conflict markers, focused tests, debugger statements (`diff_scan`) | yes |
| G7 | New TODO/FIXME carry a ticket reference or are removed | no |
| G8 | Every changed file is in scope (`diff_scan` unplanned-change list explained) | yes |
| G9 | Schema/data migrations are included, ordered, and reversible or explicitly one-way | yes |
| G10 | Public API / contract changes are intentional and documented (breaking → called out) | yes |
| G11 | New dependencies: licence and version policy respected, lock file updated | yes |
| G12 | Config / infrastructure / environment changes documented for deploy | yes |
| G13 | User-facing docs, runbooks, AGENTS.md touched where the change makes them wrong | no |
| G14 | Commit messages follow `specs/git-conventions.md` | no |
| G15 | PR description drafted (what / why / how verified / risks / rollback) | no |

## Security gate (only with `compliance: baseline`)

| # | Item | Blocking |
|---|------|----------|
| S1 | No known high/critical vulnerability in new or changed dependencies (`security_deps`) | yes |
| S2 | Secret scan clean on the branch range (`security_secrets`) | yes |
| S3 | Static analysis: no new high finding (`security_sast`) | yes |
| S4 | IaC scan: no new high finding (`security_iac`) | yes |
| S5 | Security high: threat model rows mitigated or accepted; `**Approved-by**` a named human | yes |

## Project rules (edit — these are this project's non-negotiables)

| # | Item | Blocking |
|---|------|----------|
| P1 | [e.g. "Module X must not reference module Y"] | yes |
| P2 | [e.g. "No new URLs in the frozen config file"] | yes |
