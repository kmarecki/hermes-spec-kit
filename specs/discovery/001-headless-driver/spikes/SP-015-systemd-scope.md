# SP-015 — The user systemd scope as the holder of a run's processes (2026-12-10)

**Result**: confirmed · **Confidence**: almost certain for stop and crash (cgroup member lists, process table and lock attempts read directly, synthetic worker and a real Claude Code turn); the logout case rests on this machine's settings and systemd's documented behaviour, not on a logout

## Question
§ Hazard 4 makes a user `systemd` scope the primary way to hold and stop everything a runner starts (F106), on its availability alone (F110). Does stopping the scope end every descendant — one that started its own session included — and release the locks they hold; what happens when the worker itself is killed; does a background run survive the user's logout?
Hypothesis: stopping ends all and frees the locks; a killed worker leaves its descendants in the scope until it is stopped; a run dies at the last logout unless lingering is on. Alternatives: a descendant that calls `setsid` escapes the scope (A1); the scope ends with its main process and orphans the rest (A2).

## Set-up
systemd 255 (Ubuntu), cgroups v2, the user's own `systemd --user` manager. A throwaway worker started with `systemd-run --user --scope`: an ordinary child, and a grandchild that calls `setsid` and holds a `flock` on a scratch file. Then a real headless turn: `claude -p` (Claude Code 2.1.340, Haiku) in a scope, running a script that sleeps, through its shell tool. Members read from the scope's `cgroup.procs`.

## Results
| Case | What was measured | Result |
|---|---|---|
| the `setsid` grandchild | its cgroup; its session | inside the scope's cgroup, in a session of its own |
| `systemctl --user stop` on the scope | the child, the grandchild, the lock | all gone; the lock free at once |
| `kill -9` of the worker | the child, the grandchild, the lock, the scope | **both alive, the lock still held, the scope still active** |
| … then stopping the scope | the same | all gone; the lock free; the scope inactive |
| a real `claude -p` turn: where its tool shell runs | process groups; cgroup | the tool's `bash` and `sleep` in process groups of their own (as SP-007), **inside the scope** |
| `kill -9` of `claude` (a crash) | the tool's `sleep`; the scope | the `sleep` alive (as SP-007); the scope active |
| … then stopping the scope | the `sleep` | gone |
| logout | `loginctl show-user`; logind's `KillUserProcesses` | this machine: `Linger=yes`, `KillUserProcesses` at its default `no` — the user manager, and every scope under it, outlives the user's sessions; not tried by logging out |

## Findings
- **The scope holds everything**, whatever session or process group a descendant creates (A1 refuted), and stopping it is a complete cleanup: every process ends and every lock it held is released.
- **A crash of the worker or of the runner leaves the scope alive with its descendants** (A2 refuted) — which is what the driver needs: `stop`, `--resume` and `clean` stop the run's scope and the leftover stack goes with it. The recorded-descendants sweep becomes a fallback only.
- **Logout**: with lingering on, as here, a background run is independent of the user's sessions. Without lingering, systemd stops the user manager — and its scopes — when the user's last session ends (systemd's documented behaviour; not run). The driver should check lingering at `speckit run --bg` and say what a logout will do.
- A scope is started by `systemd-run --user --scope` in front of the runner command and named per run, so `ps` and `stop` find it by name.

## Consequence
`design.md` § Hazard 4: the scope is confirmed as the primary mechanism (the *To be measured* note replaced); `speckit run --bg` checks lingering and warns when a logout would end the run. SC-17 and DAC-02 / DAC-16 unchanged in substance. Appendix C and `spikes.md` updated.

## Not covered
- A Hermes runner inside a scope — cgroup membership does not depend on the program, so the result is expected to carry over; the guard feature's live runs can confirm it.
- An actual logout without lingering.

## Found on the way
- Claude Code refuses a long foreground `sleep` in its shell tool and runs it in the background instead, and refuses `tail` on files outside the working directories — both seen while building the test, both reported to the model as refusals. A driver's prompts and probes must not rely on such commands.
