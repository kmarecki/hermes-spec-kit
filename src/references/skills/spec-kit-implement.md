# spec-kit-implement — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## The phase cycle
```
Phase N (Setup → Foundational → stories → Polish; S: the one flat list is one phase)
═══ RED ═══   for each [TEST] task: write it (one behaviour per test; real code, not mocks,
              unless unavoidable; behaviour, not implementation) → run it → it FAILS because
              the feature is missing (not a typo). Capture (the capture script, evidence.md) → evidence/<phase>-red.txt when the
              RED evidence row of rigor.md asks for it at this level (a [TEST] [SEC] always:
              compliance.md §6). Test-after (tasks.md header): no RED — code, then the tests,
              freeze after GREEN.
              test_author fresh | other-agent (rigor.md): the [AC-###] and [SEC] tests are
              written by that agent from spec.md and contracts/ only — hand it those files and
              the test conventions, nothing of the implementation; **Tests-by**: <agent> in the
              tasks.md header — "<agent> (fresh context: yes)" when it is a sub-agent of the
              implementing agent (lint compares the name with the implementers).
              then mcp_spec_kit_acceptance_freeze(feature, red_results=<JUnit / TRX of the
              failing run, when the runner writes one>)   # the guard test_freeze selects
              (acceptance.md §4); the server reads the results: a run in which nothing fails
              is refused (it is not a failing run); in a run where others fail, a test that
              PASSED cannot fail — it blocks the close until it is fixed.
THE FAILING RUN, EITHER WAY  what is proven is that the test can fail, not the order of typing.
              Written first: the run above. Written after (test-after, a refactor, a bugfix on
              legacy code, a [SEC] test under test-after): revert the implementation, run,
              restore — `git stash push --include-untracked -- <implementation paths>` (already
              committed: `git checkout <phase base> -- <paths>`, afterwards `git checkout HEAD -- <paths>`)
              → run the phase's tests →
              capture the run as evidence/<phase>-red.txt (and pass the result file as
              red_results) → `git stash pop`. Lint reads the file: it must show a failing test.
              test_freeze: off freezes no test file, but red_results is still read and recorded
              (acceptance-freeze.json then holds only the failing run).
═══ SEAMS ═══ for each [SEAM] task: read-only probe of the real system/data FIRST
              → evidence/<TASK>-probe-<seam>.txt (a command: captured); the fixture has the SAME
              shape (columns, rows per key, types) and NAMES its probe file — "_probe":
              "specs/<feature>/evidence/<TASK>-probe-<seam>.txt" in the fixture, a comment line,
              or "(probe:evidence/…)" on the task line. A hand-built fixture without a probe is
              how a fix passes green and fails in production. Fixtures hold no personal,
              production or licensed data: reduce the probe's rows to invented values of the
              same shape. Required, or at rigor mvp recommended: rigor.md.
              HTTP / JSON seam: THE PROBE CAPTURE IS THE FIXTURE — save the response (status,
              headers that matter, body), replace real values with invented ones of the same
              type and length, and commit that file as the replayable fixture (static JSON, a
              WireMock / MSW mapping, a recorded cassette). Do not retype a response by hand.
              SQL, binary or streaming seams, where a capture cannot be replayed: a fixture of
              the same shape that names its probe, as above.
═══ DEMO ═══  a [DEMO] task (demo_checkpoint) closes the first phase: run the app, walk the slice
              (run_local) with the user, read out the decisions.md assumptions marked "Confirm
              at: demo" and take their answers in ONE exchange → patch each to "confirmed <date>
              — user: "<words>"" (or add a "reversed" row and name the task it changes). No user
              → leave them and say so; the task stays unticked. The first walk of the running app finds what
              green tests do not; later phases build on a confirmed slice.
              demo_walk: e2e (merge-checklist) → the walk is a machine's: write an e2e spec that
              drives the slice through the real UI the way the user story reads (no mocked
              backend, no calling component methods), start the app, run it with acceptance_e2e,
              capture it as evidence/<TASK>-demo-e2e.txt (evidence.md).
              FAIL → fix before the next phase. Nobody saw the slice, so assumptions marked
              "Confirm at: demo" are re-marked final-review and manual ACs still wait for the
              user's words. The user may always ask for the human walk instead.
═══ GREEN ═══ for each code task: the simplest code that passes (hardcode now, refactor in
              Polish). Then run ONLY this phase's tests (captured → evidence/<phase>-green.*: the result
              file when the runner writes one, else a summary; sizes S / M: one feature-green
              and one feature-red for the whole feature — evidence.md, the three rules);
              run the build — TypeScript MUST compile (Vitest/Jest swallow type errors).
═══ CHECKS ══ the project's `phase` checks (merge-checklist `checks:`; the phase card names
              them; with paths= only when this phase touched them): capture each command as
              evidence/<phase>-check-<name>.txt (the exit code decides, never your reading of
              the output). FAIL on a `block` check → fix now, re-run, overwrite the file; on a
              `warn` check → fix or leave the FAIL file for the review. No `checks:` → skip.
═══ CLOSE ═══ tasks [X] · fixed bugs → claimed + Evidence · history ON: entry
              (mcp_spec_kit_append_history: "Phase 4 — <name>", agent = Implemented-by, evidence files)
              history OFF: "**Implemented-by**: <agent>" in the tasks.md header (each phase adds its agent),
              evidence files named in the commit body
              (add yourself when another agent started the feature — "claude, hermes")
              · mcp_spec_kit_history_guard + mcp_spec_kit_lint_artifacts and the commit, as
              often as the Commits row of rigor.md says for this level (P1: once, one commit);
              messages and the agent trailer: commits.md
```
- A frozen `[AC-###]` test that "needs" editing to go green means the code or the spec is wrong:
  STOP and ASK; a refreeze needs the user's ruling (`acceptance_freeze refreeze=true reason=…`).
- TDD bypassed (`tasks.md` header): implement and verify manually per task; the acceptance tests
  are written after the code and frozen by accept mode before its first round (`acceptance.md` §4).
- Legacy code without tests, or a pure refactor: characterisation test first — it passes on the
  old code (captured, `evidence/<TASK>-characterisation.txt`), stays green through the change, and proves
  it can fail by the failing run with the change reverted to a deliberately broken value. Untestable (visual, race, external) → note beside the task; the close flags it.
- Re-run: find the first incomplete phase, resume at its RED; keep earlier `[X]` marks.
- After compaction or at every sub-phase start: `mcp_spec_kit_get_next_actions` (the phase card).

## Environment — before the first end-to-end test
```
READY  acceptance_e2e_ready exits 0, or e2e_env: preview (the pipeline's) → go on
START  else run_local (the key is the permission to run it), check again
DOWN   still down, or no run_local → the readiness check captured as evidence/<TASK>-env.txt,
       each e2e task tagged [BLOCKED: env]; the rest go on
```

## Blocked tasks — a task that cannot complete
One tag on the task's own line, after the id, and go on:
```
[BLOCKED: BUG-NNN]  needs a bug's fix — log the bug first, never fix inline; the bugfix chain
                    runs when the other planned tasks are done. Never a reason to stop.
[BLOCKED: D-###]    needs the owner's answer — the open `ask` of decisions.md (preflight 6). A
                    defect this feature may not fix: a bug AND an ask that names it (BUG-NNN).
[BLOCKED: env]      the environment stayed down.
```
- The task stays `- [ ]`; phase 4 holds — no tail, review or round for half a feature.
- Reference settled (bug fixed, answered, stack up) → remove the tag, do the task.
- **Halt only when nothing unblocked is left** — `stop` (preflight 7) lists what each task waits on.
- Never to be done → `- [X] T0NN … dropped — D-###` (the owner's ruling); ids stay.

## Bugfix mode (BF-### tasks) — bugs, and final-review findings with `premerge_findings: tasks`
A finding's `BF-###` has no bugs.md entry: step 3 is its row in the round's findings table, filled
by the delta round (fix commit, Verified by). The findings of one round are fixed as ONE batch.
```
0. READ  — the code of the bug area; cross-check the bugs.md Plan Ref against what the code
           really does. Contradiction → STOP, flag it. (Never fix from the report alone.)
1. RED   — a test that reproduces the bug; run → fails
2. GREEN — minimal fix; run → passes; captured as evidence/BF-###-green.txt (all sizes — it is the claim);
           probe per seam touched → evidence/BF-###-probe-<seam>.txt (captured)
3. CLAIM — bugs.md Status: claimed + Evidence: … (never verified)
4. HISTORY entry when on (phase "BF-###") → guard → COMMIT (commits.md)
```
New bug found mid-fix → log it (`mcp_spec_kit_next_id(kind="BUG")`, the entry form of `spec-kit-test`), do not fix inline; say "BUG-NNN logged — address via 'bugfix' after this
round". Trivial test-only fixes (missing assertion, wrong fixture) may be fixed inline.
**Quickfix** (`quickfix [feature]`, explicit opt-in): plan section + task + fix in ONE commit;
the documents still exist; tests still written.

## After the last phase — the tail
Runs before the feature is handed to a reviewer, so the review and CI see what the merge will see.
```
SYNC   sync_before_review (git-conventions): none → skip · merge → git fetch; git merge <base> ·
       rebase → git rebase <base> (only a branch nobody else pulled). Conflicts and whatever the
       base broke are fixed here and committed "chore: [feature] sync with <base>" — no BUG entry,
       no bugfix chain: drift is not a defect of the feature.
REGEN  regen: (merge-checklist) → run it (generated clients, snapshots, lock files); commit the
       result with the sync or as "chore: [feature] regenerate".
CHECKS the project's `tail` checks, captured → evidence/final-check-<name>.txt.
LANES  lanes: set → the commands of the lanes whose paths the branch changed, nothing else ·
       unset → build, test, lint.  Always format_check — a format failure found by CI costs a
       review round. Each lane captured → evidence/tail-<lane>.txt. Red → fix, re-run that lane.
```

### Pipeline — `ci_before_pr: required`
```
PUSH   allowed by `always_push` (commits.md § Pushing) → git push; else the push is the owner's — say so,
       go on to the review
READ   ci_status of the head commit until done → evidence/tail-ci.txt ("RESULT: PASS | FAIL",
       ci:<run>, source commit); red → fix, push that fix, read again
       no run for that commit (it starts with a pull request) → noted for the review; a
       DRAFT PR only by the PR rule of commits.md
```

A commit stales a review or acceptance round only when it touches a lane's paths (no `lanes`: any
code outside `specs/`); specs and docs never do; code that no lane claims stales every lane, so
give shared libraries and build files a lane. A glob without a slash matches at any depth. The phase card names the stale lanes.

- After the tail: `mcp_spec_kit_advance_phase(from_phase=4)`, then the route. No separate build
  step — LANES built and tested. When the review will read a PR (the PR rule of
  `spec-kit/references/commits.md`), the DRAFT PR is opened here.
- Routing after the tail follows `acceptance_run` (`spec-kit/references/acceptance.md` §6); at P1
  the accept is ONE recorded round, no loop — failures → bugs, the user decides.
- Legacy spec without ACs → full suite, captured → `evidence/regression-<date>.txt` + `ci:<run-id>` when a
  pipeline exists (no pipeline → "unverified claim"); failures → classify NEW vs PRE-EXISTING,
  one umbrella `BF-REGRESSION-001` task, fix, re-run, commit (commits.md).

## Guardrail
Code-editing tools (`write_file`, `patch`, `terminal` for builds) are allowed ONLY here
(including bugfix implementation); the phase table is `spec-kit-workflow`'s.
