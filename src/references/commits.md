# Commits

Size S and M (`sizing.md`): spec + plan + tasks (and clarify, when it ran) in one commit `spec(phase-1-3)`, made by the tasks skill — specify, clarify and plan do not commit; history on → ONE entry labelled `Phase 1-3` precedes it, not one per phase. Bugfix rounds commit per phase at every size. Process level P1 (`rigor.md`): the implementation in one `feat: [feature] - [summary]`, on `main` when `blocked_branches: none`. Otherwise every phase ends in ONE commit, preceded by its `history.md` entry when history is on for the
feature (`history-tracking.md`). Project overrides: `specs/git-conventions.md`.

## Per-skill messages

| Skill | Scope | Message |
|-------|-------|---------|
| constitution | `specs/constitution.md` | `spec(phase-0): constitution for [PROJECT]` |
| specify | `spec.md`, `decisions.md`, `history.md` | size L: `spec(phase-1): [feature] spec` — size S / M: no commit here (the tasks row) |
| clarify | `clarify.md`, `spec.md` | `spec(phase-1.5): [feature] clarifications` — size S / M: no commit here |
| plan | plan artifacts | `spec(phase-2): [feature] plan` — size S / M: no commit here · bugfix: `spec(phase-2): [feature] bugfix plan (BUG-NNN, …)` |
| tasks | `tasks.md` (S / M: + spec, clarify, plan artifacts) | size L: `spec(phase-3): [feature] tasks` — size S / M: `spec(phase-1-3): [feature] spec, plan, tasks` · bugfix: `spec(phase-3): [feature] bugfix tasks (BUG-NNN, …)` |
| review (pre) | review report | `spec(review): [feature] review findings` |
| implement | code + `tasks.md` `[X]` + evidence + history | `feat: [feature] Phase N - [name]` · tail: `chore: [feature] sync with <base>` / `chore: [feature] regenerate` · bugfix: `fix: [feature] BF-### - description` · quickfix: `fix: [feature] BF-### - description (plan+tasks+fix)` · regression: `fix: [feature] BF-REGRESSION-001 - fix regressions` |
| test | `bugs.md` | `spec(phase-5): [feature] bug log` |
| test (accept) | `acceptance.md`, evidence, `bugs.md` | `spec(phase-5): [feature] acceptance round N (RESULT a/b)` |
| review (final) | `review-final.md`, evidence, `bugs.md` | `spec(review): [feature] final review (verdict: X)` |
| summarize / close | close doc, change record, patched spec/plan, ADRs, AGENTS.md | `spec(phase-6): [feature] close (health: N%)` |
| refresh | patched artifacts | `spec(refresh): [feature] reconcile artifacts` |
| epic | the epic's stage file | `spec(epic): [epic] specify` · `… plan` · `… breakdown` · `… review (verdict: X)` · `… close` — rigor mvp: `spec(epic): [epic] specify, plan, breakdown` |
| design | design docs, ADRs | `docs(design): [module] design doc` · map: `docs(design): system view and module map` · `docs(design): <module>[, …] design docs` · `docs(adr): NNNN–NNNN retroactive decisions` (greenfield: `initial decisions`) |

## What a message contains

The table fixes only the **subject's prefix** — `type(scope): [feature]` — so people and tools can
find a feature's commits. Everything after it is written by the agent that did the work, from what
it knows at that moment; nothing generates it, and the server never returns a message.

- **Subject**: the prefix, then what this commit actually did in the feature's own words
  ("Phase 2 - tenant filter on the overdue query", not "Phase 2 - implementation").
- **Body** — required on every `feat:` / `fix:` commit and whenever a spec commit changes intent:
  what changed and why; the decision taken and the alternative rejected, when there was one; what
  was verified and how (the evidence files, `ci:<id>`); what is knowingly left for later. A reader
  with only `git log` should understand the change without opening the spec.
- Never a body that restates the subject, and never a generic one that would fit any commit.

## Pushing

`always_push` in git-conventions says when an agent may push. Each push to a branch with an open pull
request starts the pipeline, so the value decides how often it runs.

| `always_push` | No open pull request on the branch | An open one |
|---|---|---|
| `true` | push after each commit | push after each commit — each push starts the pipeline |
| `until-pr` | push after each commit | commit locally, run the checks locally, push once, with the closing commit |
| `false`, a value not listed here, or no such line | the push is the owner's — say so and go on | the push is the owner's — say so and go on |

- **Is one open?** Ask by branch, before every push under `until-pr`: `gh pr list --head <branch> --state open` ·
  `az repos pr list --source-branch <branch> --status active` · `glab mr list --source-branch <branch>`.
  A draft counts as open; a merged or closed one does not. The command fails or there is none → you do not know → do not push.
- **A pipeline run the workflow needs.** Under `until-pr` with an open pull request, `ci_before_pr: required` or
  `review_run: ci | pr` allows a push before the closing one for exactly these: the head of the implement tail, the fixes of
  a red run (together), and a reviewed commit that has no run yet. Without those keys there is no such push.
- **The closing commit** is the close's (phase 6). Where the table lets you push: push after it, then open the pull request
  or mark it ready. Under `until-pr`, work after the closing commit (a reviewer's comment, a fix without a reopen) is one
  batch: one push when it is done.
- Whenever you stop with commits that are not pushed, say so and how many.

## Rules

- **History first (when on).** The entry is appended (`mcp_spec_kit_append_history` or
  `spec-kit/scripts/spec-kit-log.sh`) and `mcp_spec_kit_history_guard` says ok before `git commit`;
  when off the guard answers ok and the close reads `spec-kit/scripts/spec-kit-history.sh`.
- **Intent before code.** A change to requirements or design intent (spec FRs, plan decisions)
  is committed before the code that follows it. Status-only edits (task `[X]`, bug status,
  evidence files, history entry, context.md) ride the phase's code commit — one commit per phase boundary.
- **Agent trailer.** Every commit names its agent: `git commit --trailer "Spec-Kit-Agent: <agent>"`
  (`hermes`, `claude`, …). Hermes adds `--trailer "Co-Authored-By: Hermes Agent <noreply@nousresearch.com>"`
  (`coauthor:` in git-conventions overrides); Claude Code keeps its own line. Implemented-by reads both.
- **One PR per feature** (an early merge = a 2nd PR). When the review needs the PR — `review_run: pr`,
  or a required approval that is the PR's (`Approved-by: <name> — pr:<id>`) — a DRAFT PR is opened at
  the end of implement, after the tail, and marked ready after the close. Otherwise the PR opens after
  the close. `ci_before_pr: required` (git-conventions) → the pipeline has passed on the branch before
  the PR is opened or marked ready; `close_feature` checks the `ci:<run>`.
- **Never `--no-verify`.** A hook that blocks a spec artifact is a hook to fix.
- Never commit a red suite during implement; no commits inside a RED sub-phase.
- No commit hashes in history entries (squash-merge kills them); the commit *message* is the link.
- Not a git repo → skip silently.
- `mcp_spec_kit_lint_artifacts` → 0 errors before a commit, as often as the Commits row of `rigor.md` says (no MCP: re-read ids and statuses).
