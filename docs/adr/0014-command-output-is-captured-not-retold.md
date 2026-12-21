# 0014 — A command's output is captured by a script, never retold; the review round is the only copy of the reviewer's report

> **Status:** ADR — Accepted · **Date:** 2026-12-20 · **Deciders:** Krzysztof Marecki (owner) — "why i need this in a first place", then "yes drop it and apply all fixes" (D-004); "Confirm" (D-005)
> **Origin:** feature `004-evidence-capture` — rulings D-004, D-006, D-007; assumption D-005 confirmed by the owner; epic `001-leaner-loop` ED-006, EAC-009, EAC-022

## Context

Every phase saves the output of commands as evidence: failing and passing runs, probes, project checks, acceptance criteria, the review's mechanical checks. The agent read each output and wrote the file itself — a result line, a time, an excerpt — which cost tokens and turns, and nothing showed that the file matched what ran. In a consumer project, evidence averaged 131 files and 6,900 lines per feature, about 85% of it machine output the model trimmed and annotated. Review prose was also written twice: in the round and again in evidence reports.

## Decision

1. A command's output is saved through one script, `src/scripts/spec-kit-capture.sh <feature> <name> -- '<command>'`, never retold. It writes `evidence/<name>.txt`: `RESULT: PASS | FAIL` from the exit code, the command, `exit · commit (+ uncommitted paths outside the feature) · started · took`, a `---` line, then the output — whole under 16 KB, else the failure lines lint reads, then as much of the start and the end as fits, with counts of what was left out.
2. The file form is described once (`src/references/evidence.md`); every step that saves a command's output names the script.
3. The server still runs no command. Its readers keep reading line 1, except one: lint's failing-run check judges a captured file by its output — a failing-run file whose command passed, could not run or did not finish is reported, and the header's own words never count as a failing test (D-005).
4. What is not a command's output stays written by the agent: a server tool's answer (`final-diff-scan.txt`), a pipeline summary (`tail-ci.txt`, `final-ci.txt` — D-004), a probe made by reading files.
5. The final-review round is the only copy of the reviewer's report; a round's evidence files hold command output only.

## Alternatives considered

- A server tool that runs commands — the server runs no command and stores no state (epic cross-feature rule, ED-006).
- A pipeline mode reading the status command's JSON, fixed or configurable per project — dropped by the owner (D-004): two small files per feature, against a new setting and readers that cannot be tested here for most pipelines.
- A `--grep` option to scope one criterion's checks — a plain pipe does the same; the scope is the caller's.
- Leaving lint to read the whole file — the script's own `RESULT: FAIL` and exit line would count as failing tests.

## Consequences

- + The agent writes no excerpt of machine output; the file states the commit and time it ran on.
- + A failing run that passed, or never ran, is caught by lint.
- − One more script whose output handling depends on `python3`; without it the shell fallback can exceed the size limit (feature 004 Q6, deferred).
- − Two captures to one name at the same moment can mix their files (feature 004 Q7, deferred).
- Follow-ups: the ones listed in the feature's close.

## Evidence

`src/scripts/spec-kit-capture.sh`, `spec-kit-mcp-server/speckit/lint.py` (`_captured`), `src/references/evidence.md`; this feature's own evidence after the script existed was written by it (`specs/004-evidence-capture/evidence/`).

## Related

ADR 0003 (evidence needs an oracle) — a captured file is `output:` evidence; it supports a claim and verifies nothing by itself.
