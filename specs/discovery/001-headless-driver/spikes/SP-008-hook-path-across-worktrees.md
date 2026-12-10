# SP-008 — The git hook path across worktrees (2026-12-10)

**Result**: confirmed · **Confidence**: almost certain — each case was run and the hook printed which copy ran

## Question
Does a relative `core.hooksPath` resolve to each worktree's own copy of the hook? `design.md` §7 item 2 makes the git hook the base layer of the guard.
Hypothesis: yes, relative to the worktree's top. Alternative: it resolves to the main checkout.

## Set-up
A throwaway repository in the session scratch directory with a committed `specs/hooks/pre-commit` (it prints its name and refuses a staged path under `protected/`), `core.hooksPath = specs/hooks` set once, and three worktrees. git as installed on this machine.

## Results
| Case | What was measured | Result |
|---|---|---|
| a worktree whose copy of the hook was edited | which hook printed | the worktree's own, edited copy |
| a worktree with the hook unchanged | which hook printed, and from which directory | the committed hook, run in that worktree |
| a commit from a subdirectory of a worktree | whether the hook ran | yes |
| staging a file under `protected/` | the commit | refused |
| a worktree on a branch that has no `specs/hooks/` | a commit of a protected file | **committed — no hook ran, no warning** |
| `git commit --no-verify` | a commit of a protected file | committed |
| where the setting lives | `git config --show-origin` | the main checkout's `.git/config` — one setting for every worktree |

## Findings
- **The hypothesis holds**: one `core.hooksPath` setting serves every worktree, and each worktree runs its own copy of the hook.
- **The hook is a file in the worktree, so an agent can edit it** — the edited copy ran. The hook directory and the two adapters must themselves be write-protected by the guard.
- **A branch without the hook folder commits unguarded and silently** — an old branch, or one cut before the guard was installed.
- `--no-verify` bypasses it, as expected; the project rules forbid it and the guard refuses the flag.

## Consequence
`design.md` §7 item 2: the guard's own files are write-protected; the preflight checks that the hook exists in the run's worktree, not only that the setting is present. Appendix C and `spikes.md` updated.

## Not covered
- A repository that already uses `core.hooksPath` for its own hooks (husky and the like) — the installer would have to chain, not replace.

## Found on the way
- None.
