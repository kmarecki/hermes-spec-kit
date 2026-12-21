---
name: spec-kit-test
description: Load when the user says 'spec-kit accept [feature]', 'speckit accept [feature]', "accept [feature]", "run acceptance for [feature]", 'spec-kit test [feature]', 'speckit test [feature]', 'spec-kit bug [feature]', 'speckit bug [feature]', 'spec-kit log [feature]', 'speckit log [feature]', "test [feature]", "run tests for [feature]", "log bugs for [feature]", or "bug [feature]" — Phase 5 bug tracking and manual testing.
version: 1.2.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, testing, bugs, qa, bug, error, failure, issue, problem]
    related_skills: [spec-kit-implement, spec-kit-workflow]
---

# spec-kit-test

**Phase**: 5 · **Persona**: QA engineer — steps, observed vs expected, severity; a vague bug report is worse than none.
**Purpose**: log user-reported bugs in `bugs.md`; mark bugs verified **only with an oracle**; **accept mode** runs the acceptance criteria and logs every failure for the loop. Log, then STOP — never fix here.
**Full procedure**: `spec-kit/references/skills/spec-kit-test.md` · status rules `spec-kit/references/evidence.md`.

## Before writing
- `spec-kit/references/preflight.md`. **ERROR** if `spec.md` is missing. `bugs.md` missing → `spec-kit/templates/bugs-template.md`; Mode from the request [Mode]: a reported bug → log it · "accept" → accept mode · "verify" → verify; **ASK** only when the request does not say.

## Log a bug [Bug entry]
1. Id `mcp_spec_kit_next_id(kind="BUG")`. Entry in the form of `spec-kit/templates/bugs-template.md`, **Status: open**.
2. Append every reported bug at the end of `## Bug Log`, then show them once ("Logged BUG-NNN, BUG-NNN …") — no per-bug confirmation; the user corrects what is wrong.
3. 0 open → suggest `final review [feature]`; > 0 → `bugfix [feature]`. **Never fix directly.**

## Accept mode — one round (`spec-kit/references/acceptance.md` §5–6 is the procedure)
1. Commands = the merge checklist's `acceptance_*` keys (missing → add from `spec-kit/templates/merge-checklist-template.md`, **ASK** once). COMMIT = HEAD. Acceptance tests not frozen yet (TDD bypassed) → `mcp_spec_kit_acceptance_freeze(feature)` first.
2. Run what §5 lists — fast suites, this feature's e2e (start the product first when it is down), command / probe ACs — each output through the capture script (`spec-kit/references/evidence.md`).
3. `mcp_spec_kit_acceptance_status(feature, results, round=N)` → append `## Round N` to `acceptance.md` (`spec-kit/templates/acceptance-template.md`).
4. FAIL → a bug per failing / missing AC and regression (§6); no per-bug confirmation inside the loop.
5. A stop condition of §6 → **STOP and ASK**; else hand to `bugfix [feature]`; PASS → the next gate on the phase card.
6. Commit: acceptance.md, evidence, bugs.md (`spec-kit/references/commits.md`).

## Verify a bug
Only with an oracle — which ones verify: `spec-kit/references/evidence.md` [Verify]. Else refuse: "claimed, not verified." Set `Status: verified` + `Verified-by:`.

## Done when
- [ ] Logged bugs shown to the user once (loop-logged bugs carry their round); ids ascending (`mcp_spec_kit_lint_artifacts` → 0 errors). history.md entry when history is on, then commit (`spec-kit/references/preflight.md` procedure): `spec(phase-5): [feature] bug log`.
