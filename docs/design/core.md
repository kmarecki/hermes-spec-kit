# core — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-10 by design map
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

`spec-kit-mcp-server/speckit/core.py` (162 lines) is the bottom of the server: the vocabulary
every other module shares and the three helpers that touch the outside world. It owns the
phase table, the names of the artifact files, the value sets (sizes, verdicts, bug statuses,
rigor levels) and the patterns that read a header line.

It holds no rule and reads no file. What a pattern's match *means* belongs to the module that
uses it: [artifacts](artifacts.md) turns matches into records, [settings](settings.md) into
levels, [workflow-state](workflow-state.md) into a phase.

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Phase table | `core.py:15`, `core.py:26` | `PHASES` 0–6 with the artifact each produces; `PREREQUISITES` — the files that must be on disk before a feature may stand in a phase |
| File names | `core.py:11`–`core.py:48` | `SPECS_DIR`, close documents, `review-final.md`, `acceptance.md`, the freeze file, the tracked artifacts |
| Value sets | `core.py:42`–`core.py:64`, `core.py:102` | AC verify levels, sizes, verdicts, ADR directory candidates, bug statuses and their legacy names, rigor levels and aliases |
| Process level | `core.py:107`, `core.py:109` | `PROCESS_LEVEL`: size × rigor → P1–P3; `REVIEW_LINE_CAP` per level |
| Header patterns | `core.py:68`–`core.py:141` | one compiled pattern per header line or row shape: task lines, `**Size**`, `**Rigor**`, `**Security**`, `**Approved-by**`, verdict, AC lines, history entries |
| Placeholder guard | `core.py:94` | `_NOT_A_VALUE`: an empty, bracketed or "pending" value is the same as no line |
| Helpers | `core.py:144`–`core.py:165` | `_now` (UTC, second precision), `_feature_dir`, `_git`, `_json`, `_not_found` |

## Data flow

There is none of its own. A typical use: `server.py` receives `get_feature_state("003-x")`,
`_feature_dir` gives `specs/003-x`, a module reads `spec.md` there and applies `_SIZE_RE`, and
the answer leaves through `_json`. When git is needed, `_git("rev-parse", …)` returns
`(returncode, stdout)`.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Every `speckit` module → core | Python import | constants and patterns by name; core imports nothing from the package | core |
| core → git | subprocess | argument list, never a shell string; `(-1, "")` when git is not installed (`core.py:152`) | core |
| core → working directory | relative path | `specs/` is resolved against the directory the server was started in (`core.py:11`) | core |
| Patterns ↔ templates | file format | a header line the templates write must match its pattern here | shared with [artifacts](artifacts.md) |

## Invariants and security

- **Header keys fail closed.** A line still holding the template's placeholder is not a value
  (`core.py:94`), so an unfilled `**Approved-by**:` never counts as an approval (`core.py:96`).
- **Two task-line shapes are both tasks:** `- [X] T001 …` and `- T001 [X] …` (`core.py:71`).
- **Old names are still read:** `resolved` / `fixed` as `claimed` (`core.py:64`), `lean` /
  `strict` as `mvp` / `regulated` (`core.py:104`).
- **git is called without a shell** and with `core.quotepath=false`, so a path with unusual
  characters comes back unescaped rather than being interpreted (`core.py:155`).
- Authorization boundary: none — a local process acting as the user. Personal data: none.

## Testing

`test_units.py` checks that the module graph has no cycle and that core depends on nothing
(`test_units.py:61`–`test_units.py:62`), and that placeholder values are refused
(`test_units.py:191` onwards). The patterns are otherwise exercised through the parsers.

## Known debt

- The patterns of every artifact live here, away from the parser that uses them — a format
  change touches `core.py`, `artifacts.py` and a template. No ticket.
- Names are underscore-prefixed (`_git`, `_json`) yet imported across modules; nothing marks
  what is the package's public surface. No ticket.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0008](../adr/0008-rules-are-registries.md) | Lint rules and diff checks are registries of functions; server.py registers tools | Accepted (retroactive) |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
