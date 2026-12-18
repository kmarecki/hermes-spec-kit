# 0006 — A skill is a one-screen checklist; its full procedure is loaded on demand

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-10-22 (`3356e53`)
> **Origin:** design map — recovered from the code, not from a feature

## Context

A skill stays in the agent's context for a whole phase. Long skills crowd out the work and are forgotten after context compaction.

## Decision

Each `src/skills/<skill>.md` is at most 60 lines: phase, persona, checks before writing, steps of one line each, done-when, next. A name in brackets on a step points at the section of `src/references/skills/<skill>.md` holding its detail, read when that step is reached. Neither file restates the other; a rule shared by several skills lives once in a shared reference. The whole pack stays under 400 KB (350 KB until 2026-12-18, raised by epic 001-leaner-loop, ED-001).

## Alternatives considered

- Not recorded.

## Consequences

- + The checklist survives compaction; the detail costs context only when used.
- + Pointers and sizes are checked mechanically.
- − Two files to edit for one behaviour change.
- − The split is structural only: no test shows an agent follows it.

## Evidence

`test_skills.py:368`, `test_skills.py:372`, `test_skills.py:518`, `src/skills/`, `src/references/skills/`.

## Related

[skills](../design/skills.md)
