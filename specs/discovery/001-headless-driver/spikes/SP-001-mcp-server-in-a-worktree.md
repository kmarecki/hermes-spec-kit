# SP-001 — the MCP server in a worktree (2026-12-09)

**Result**: confirmed · **Confidence**: almost certain — the server's working directory was read from the kernel in every run and the tool results agree

> Moved here from Appendix C of the design document when the discovery folder was created (2026-12-10). The text is the
> original write-up; "§" references are to `../design.md`. **Consequence**: §3 Step 1 (launch rule), Appendix C — patched when the spike ran.

**Question**: when a runtime runs in a feature's worktree, does the spec-kit MCP server read that worktree's `specs/` and git state? Both runtimes register the server globally (`~/.hermes/config.yaml`, Claude Code user scope) with no working directory, and the server reads `specs/` relative to its own (`speckit/core.py`).

**Set-up**: a throwaway repository with `specs/001-main-only` committed on `main`, and a worktree on `feat/002-wt-only` holding `specs/002-wt-only`, which exists only there. The server's working directory was read from the kernel (`/proc/<pid>/cwd`) while each runtime ran. Versions: Claude Code 2.1.340, Hermes Agent 0.20.5.

| Launch | Server's working directory | Result |
|---|---|---|
| `claude -p` started in the worktree | the worktree | `list_features` returned `002-wt-only` — correct |
| `claude -p --resume <worktree session>` started in the main checkout | **the main checkout** | only `001-main-only` — wrong checkout, no error |
| `hermes -z` started in the worktree | the worktree | `list_features` returned `002-wt-only` — correct |
| `hermes --in <worktree> -z` started in the main checkout | **the main checkout** | only `001-main-only` — wrong checkout, no error |
| `hermes --resume <worktree session> -z` started in the main checkout | **the main checkout** | only `001-main-only` — wrong checkout, no error |

Hermes ran on the `spark3` provider (`deepseek-v4.1-flash`; `~/.hermes/config.yaml` still names `RadixArk/Qwen3.8-27B-NVFP4` for it, which that server no longer serves, so the model was passed with `-m`).

- **Why `--in` and resume fail**: Hermes starts its MCP servers at CLI startup (`hermes_cli/main.py`, `discover_mcp_tools()`); `--in` and the recorded-directory restore of a resume change directory later, in `cmd_chat`. Claude Code resumes a session from any directory but starts the server in the launch directory. The failure is **silent** in every case: the tools answer, from the wrong checkout.
- **Git inside a worktree** (where `.git` is a file): `get_feature_state`, `diff_scan` (merge base, changed files, secrets on added lines), `history_guard` and `next_id` gave correct results with the worktree as the working directory.
- **Consequence** (written into §3, Step 1): the driver starts every runner process with `cwd=` the worktree. No change to the server or to the global registration is needed.
- **Guard in the driver**: because the failure is silent, the adapter checks it — before a turn, the run's worktree must be the runner process's working directory, and the driver refuses to pass `--in` or `--worktree`.
- **For spike 4**: `hermes --resume <id> -z` recorded a new session id under the launch directory. Whether that continues the conversation or forks it is still open.

**Found on the way**:
- A failed Hermes turn exits `0`: `hermes -z` printed `API call failed after 3 retries: Connection error.` and returned exit code 0 (seen while both local model servers were down). The adapter cannot use the exit code to detect a failed turn; the no-progress check (§5.3) catches it, and the adapter should also recognise the error line so the run reports a provider failure, not a stalled agent.
- `diff_scan`'s `secret-assignment` pattern does not match `AWS_SECRET_ACCESS_KEY="…"`: `\bsecret` needs a word boundary, and `_` is a word character. An `AKIA…` key id and a plain `secret = "…"` are caught.
