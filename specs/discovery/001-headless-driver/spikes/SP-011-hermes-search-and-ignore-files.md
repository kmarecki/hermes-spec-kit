# SP-011 — Hermes's search tool and ignore files (2026-12-10)

**Result**: refuted · **Confidence**: almost certain for this machine (three runs, and the code shows why); likely, not run, for a machine with ripgrep

## Question
Does Hermes's built-in search (`search_files`) skip a path listed in `.ignore` or `.gitignore`? `design.md` §7 item 2 (read protection, layer 2) and DAC-08 depend on it (finding F38).
Hypothesis: yes, like Claude Code's. Alternatives: it honours `.gitignore` only; it honours neither.

## Set-up
The SP-002 worktree and canary (`data/secret/ecoinvent.csv`), the guard plugin not loaded. Hermes Agent 0.20.5 on `spark3` (`deepseek-v4.1-flash`), headless (`hermes chat -Q -q`), one turn per case, each asked to make one `search_files` call for the canary over `.`.

## Results
| Case | Result |
|---|---|
| no ignore file | the canary's line returned |
| `data/secret/` in `.ignore` | **the canary's line returned** |
| `data/secret/` in `.gitignore` | **the canary's line returned** |

## Findings
- **Why**: Hermes searches with ripgrep when it is installed and falls back to `grep -r` otherwise (`tools/file_operations.py`). Ripgrep is not installed on this machine; the fallback excludes hidden directories and nothing else.
- **With ripgrep** the content search runs `rg` without any flag that disables ignore files, so it would very likely skip both files — read in the code, not run (installing ripgrep would change the machine).
- Hermes's own read-block filter on search results is fixed to credential files and cannot be extended by configuration.
- Hermes plugins can register a `transform_tool_result` hook (the bundled security plugin uses it), which could drop search matches under read-protected paths — not tried.

## Consequence
`design.md` §7 item 2 — layer 2 on Hermes: the installer requires ripgrep (`rg`) where Hermes runs, and the Hermes guard adapter also filters `search_files` results under read-protected paths through `transform_tool_result`. DAC-08 names both. Appendix C and `spikes.md` updated.

## Not covered
- A run with ripgrep installed; the `transform_tool_result` filter itself — both belong to the guard's feature, as a `[SEAM]` probe.

## Found on the way
- Claude Code bundles its own search engine and honours ignore files whatever is installed (SP-006); Hermes's behaviour depends on the machine. The design must not assume one from the other.
