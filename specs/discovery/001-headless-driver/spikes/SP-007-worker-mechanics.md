# SP-007 — Worker mechanics: stopping, locks, notifications (2026-12-10)

**Result**: confirmed · **Confidence**: almost certain — process tables and lock attempts were read directly, and the owner saw the notifications

## Question
Does stopping a detached worker also stop the runner's children; is a file lock released when the worker is killed; does a desktop notification work from a detached process? `design.md` § Hazard 1, § Hazard 4 and §3 Step 2 depend on it.
Hypothesis: yes with a process group; yes; yes when the session bus address is inherited. Alternative: each fails without it.

## Set-up
Throwaway scripts in the session scratch directory; both real runners (Claude Code 2.1.340 `claude -p`, Hermes 0.20.5 `hermes chat -Q -q` on `spark3`) started in their own session and asked to run `sleep 77` through their shell tool; the process table read from `/proc`; advisory locks with `flock`; `notify-send` as installed.

## Results
| Case | What was measured | Result |
|---|---|---|
| a worker in its own session with ordinary children, terminated as a group | which processes remained | none — except a child that had started its own session |
| Claude Code and Hermes: where their tool shells run | process group of each descendant | **in other process groups** than the runner (Hermes also its MCP servers) |
| both runners, group terminated normally (SIGTERM) | descendants alive after 4 s | none — each runner stops its own children |
| both runners, group killed (SIGKILL — a crash) | descendants alive after 12 s | **the tool shell and its command survived on both**; Hermes's MCP servers ended by themselves |
| lock held by a process that is killed | a second process taking the lock | acquired at once |
| lock holder killed while a child had inherited the lock's file | a second process taking the lock | **still held** by the orphaned child |
| `notify-send` from a detached process, full environment | exit code, error text | 0, no error |
| the same with only `PATH` and `HOME` | exit code, error text | **0, but "Cannot autolaunch D-Bus"** — nothing sent |
| the same plus `XDG_RUNTIME_DIR` | exit code, error text | 0, no error |
| the owner's desktop | how many notifications appeared | **two** — user: "yes there were 2 desktop notification" (2026-12-10); three were sent, and the one without the session bus is the one that reported an error |
| `systemd-run --user --scope` | whether it is available here | yes |

## Findings
- **A normal stop is clean on both runtimes** even though their tool shells live in other process groups: the runner ends them itself.
- **A crash is not clean**: whatever command the agent was running keeps running — a booted stack keeps its ports, a build keeps its CPU. Killing the runner's process group does not reach it. The driver has to find those processes itself: by recording the runner's descendants while it runs, or by starting each runner in its own systemd scope (a control group), which holds every descendant whatever session it starts.
- **A lock lasts as long as any process holds its file.** That is a hazard if it happens by accident, and exactly what a resource lock wants on purpose: when `speckit lock <name> -- <cmd>` hands the lock to the command, a stack that outlives a crashed worker keeps the lock for as long as it keeps the ports.
- **The notification needs the user's session bus** (`DBUS_SESSION_BUS_ADDRESS` or `XDG_RUNTIME_DIR`), and its exit code does not report a failure — the error is only on standard error.

## Consequence
`design.md` § Hazard 1 (the lock is passed to the wrapped command), § Hazard 4 (stop, then sweep the recorded descendants; a systemd scope where available), §3 Step 2 (the worker keeps the session-bus variables and reads the notifier's error output). Appendix C and `spikes.md` updated.

## Not covered
- A worker started from a login without a graphical session (ssh).
- Sweeping with a systemd scope was not run, only its availability.

## Found on the way
- None.
