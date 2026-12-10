# 0007 — One skill source, two editions; the Claude Code edition is generated

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-10-22 (`54f4458`)
> **Origin:** design map — recovered from the code, not from a feature

## Context

The kit runs under Hermes Agent and Claude Code, whose tool names, skill frontmatter and install locations differ. Two hand-kept copies would drift, and the two agents are meant to hand phases to each other on one `specs/` tree.

## Decision

`src/skills/` is the only source. `scripts/install-claude.sh` generates the Claude edition through one transform — frontmatter reduced, a table of name and path substitutions, a generated-file note — and shares references, templates and the server with the Hermes tree by link. A generated file is never edited by hand; a Hermes tree that differs from `src/` is refused.

## Alternatives considered

- Not recorded.

## Consequences

- + A diff of the two editions is only the translation.
- + Parity is tested on every run of `test_skills.py`.
- − A new Hermes tool name in a skill needs a new row in the substitution table.
- − The Claude install depends on the Hermes one unless `--from-src` is used.

## Evidence

`scripts/install-claude.sh:96`, `scripts/install-claude.sh:74`, `test_skills.py:536`.

## Related

[distribution](../design/distribution.md) · [skills](../design/skills.md)
