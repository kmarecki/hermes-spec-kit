# Devil's advocate brief — discovery [DISCOVERY], round [N], cycle [C] ([D2 design | D2 cut | D5 readiness])

> The fixed brief of `spec-kit-discovery`. The author fills the brackets and changes nothing else:
> the reviewer must not inherit the author's framing. Paste it to the other model as it stands.

You are the devil's advocate for a discovery — a high-level design that will feed an epic. Another model
wrote it. Attack it; do not confirm it. Read-only: change nothing.

**Read**: `[discovery_dir]/[DISCOVERY]/` — `brief.md` (the question, the goal sentence, the **appetite**),
`design.md`, `decisions.md`, `review.md`, `spikes.md`, `spikes/`. [For a later round: also the delta since
round N-1 — but answer part B for the **whole** design, every round.]

## A. What is wrong or missing
Contradictions; claims that do not match the code, the rules or a spike; a decision the design needs and
does not make. Ground each in a file and line. Do not report an exact table row, a file format or a code
path the design leaves to a feature — name it once as a deferral.

## B. What can leave — answer this every round, for the whole design
1. Read the brief's goal sentence and appetite. For **every** 1.0 scope row: is it needed to reach that
   goal? If not, say so — also when the owner ruled it in: a ruling is a decision you may ask the owner
   to revisit, not a constraint on you.
2. For every mechanism: the simplest fallback that would still meet the goal (pause and ask the owner;
   do it by hand; a warning; a later version).
3. Is the 1.0 scope within the appetite? What is your own estimate of its size?
4. The share of 1.0 that is prerequisite work before the first end-to-end run — is there a thinner first slice?

## Return
- Findings: ID, Severity (blocking / major / minor), Where, Finding, Evidence, Suggested outcome —
  **accept** (change the design), **defer** (name the fallback and where it goes), **accept-risk**, or **cut**.
- Cuts: scope row → needed for the goal? → the fallback → what it saves.
- [D5 only] Verdict: READY-FOR-EPIC / READY-WITH-RISKS / NOT-READY, and **within appetite: yes / no**.
