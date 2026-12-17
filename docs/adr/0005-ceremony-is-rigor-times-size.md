# 0005 — Ceremony is rigor × size; an absent key keeps the old behaviour

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-10-26 (`6cf1156`, sizes) · 2026-11-03 (`ccec607`, process level) · 2026-12-07 (`7693c85`, profile keys)
> **Origin:** design map — recovered from the code, not from a feature

## Context

One process for every change is too heavy for a small fix in a hobby project and too light for a large change under audit. Projects that already use the kit must not change behaviour when the kit gains an option.

## Decision

The project sets a rigor (`mvp`, `standard`, `regulated`); each feature declares a size (S, M, L). The pair gives a process level P1–P3 (`speckit/core.py:107`) that scales evidence, review and commits. Risk is not size: a seam or a security level fires its own gates. Every optional key is registered in `KEY_SPECS` with the value it has when absent, which is the behaviour before the key existed (`speckit/settings.py:149`).

## Alternatives considered

- Not recorded. `lean` / `strict` were the earlier names and are still read as aliases.

## Consequences

- + An existing project changes only when it writes a key.
- + One table (`src/references/rigor.md`) states every level; the server's copy is tested against it.
- − Three dimensions (rigor, size, keys) to understand before reading a phase card.
- − A floor that never moves has to be stated and defended separately.

## Evidence

`speckit/core.py:107`, `speckit/settings.py:151`, `src/references/rigor.md`, `src/references/sizing.md`, `test_skills.py:486`.

## Related

[settings](../design/settings.md) · [process-rules](../design/process-rules.md)
