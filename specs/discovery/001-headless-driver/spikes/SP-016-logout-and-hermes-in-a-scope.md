# SP-016 — SP-015's untried cases: Hermes inside a scope, and a logout without lingering (2026-12-10)

**Result**: partial · **Confidence**: almost certain for Hermes inside a scope (cgroup members, process table); the logout case is not run — it needs the owner to log out (recipe below)

## Question
SP-015 confirmed the user systemd scope with a synthetic worker and a real Claude Code turn, on a machine with lingering on. The owner asked to spike its untried cases again (DD-042): does a Hermes runner behave the same inside a scope, and what does a logout do to a background run without lingering?

## Set-up
Hermes Agent 0.20.5 on `spark3` (`deepseek-v4.1-flash`), headless (`hermes chat -Q -q`), started with `systemd-run --user --scope`, asked to run a script that sleeps through its terminal tool; the scope's members read from its `cgroup.procs`; then `kill -9` of `hermes`, then the scope stopped.

## Results
| Case | Result |
|---|---|
| Hermes's processes | `hermes`, its two MCP server processes (each in a session of its own) and the tool's `bash` + `sleep` (a session of their own) — all inside the scope |
| `kill -9` of `hermes` (a crash) | the MCP servers ended by themselves; the tool's `sleep` stayed alive; the scope stayed active |
| stopping the scope | the `sleep` gone; the scope inactive |
| a logout without lingering | **not run** — it requires ending every session of the owner (the desktop included) and switching lingering off |

## Findings
- **Hermes behaves as Claude Code did in SP-015**: every process it starts, whatever session it creates, stays in the scope; a crash leaves the running command alive in it; stopping the scope ends it. The scope is runtime-independent, as expected.
- **The logout case** rests on systemd's documented behaviour (`loginctl enable-linger`: without lingering the user manager is not kept after the last logout). To measure it, the owner runs once, at a convenient time:
  1. `loginctl disable-linger` (this machine has it on);
  2. `systemd-run --user --scope --unit=speckit-logout-test sleep 3600 &`;
  3. log out of **every** session (desktop and ssh), log back in;
  4. `systemctl --user status speckit-logout-test.scope` and `pgrep -f "sleep 3600"` — expected: gone;
  5. `loginctl enable-linger` to restore the setting.
  The result goes into this file. Until then `speckit run --bg` warns about the case (SP-015).

## Consequence
None to the design: § Hazard 4 already treats the scope as runtime-independent and `run --bg` already warns. The risks row for SP-015's untried cases is narrowed to the logout case.

## Not covered
- The logout case (owner step above).

## Found on the way
- None.
