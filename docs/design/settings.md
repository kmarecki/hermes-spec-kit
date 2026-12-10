# settings — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-10 by design map
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

`spec-kit-mcp-server/speckit/settings.py` (417 lines) reads what a project decided once:
`specs/git-conventions.md`, `specs/merge-checklist.md` and `specs/constitution.md`. From them
it answers: which rigor, which compliance profile, which process level for this feature, which
profile keys are written and with what value.

It owns `KEY_SPECS` — the list of keys the server understands, the file each is read from and
the value an absent key keeps. It does not act on a key: [workflow-state](workflow-state.md)
and [integrity](integrity.md) do. The meaning of each key for the agent is written in
`src/references/rigor.md` ([process-rules](process-rules.md)).

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Conventions reader | `settings.py:12` | `key: value` pairs of `git-conventions.md`; first occurrence wins |
| ADR directory | `settings.py:25`, `settings.py:38` | `adr_dir`, else the first existing candidate; ADR numbers held by two files |
| Rigor | `settings.py:62`–`settings.py:101` | project rigor, a spec's own `**Rigor**:`, and the ruling that lowering it needs |
| Compliance | `settings.py:104`, `settings.py:119`, `settings.py:397` | `baseline` or `none`; the spec's `**Security**:` level |
| Process level | `settings.py:124`, `settings.py:129`, `settings.py:407` | size × rigor → P1–P3; which pre-implement review a feature gets |
| Key registry | `settings.py:151` | `KEY_SPECS`: key → (file, allowed values, value when absent) |
| Profile | `settings.py:184`, `settings.py:238` | what the constitution writes per rigor; what a project left unset or wrote differently |
| Constitution state | `settings.py:205`, `settings.py:222` | which principles have a heading; which delivery questions are unanswered |
| Checklist reader | `settings.py:263` | `merge-checklist.md` → values and indented blocks |
| Key resolver | `settings.py:300` | every key at its written or absent value, plus `lanes`, `trigger_paths`, `checks`, `set`, `invalid` |

## Data flow

`get_next_actions("003-x")` needs the phase card. `_rigor` reads `rigor: standard` from
`git-conventions.md` and finds no override in the spec (`settings.py:75`); `_parse_size` reads
`**Size**: M`; `_process` looks the pair up and returns 2 (`settings.py:126`). `_keys` reads
`merge-checklist.md`, finds `test_freeze: diff` written and `final_review` absent, and returns
both — the written one listed in `set` (`settings.py:300`). The card prints only what is set.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Consumer config → settings | file | `key: value` at the start of a line; a comment line or a `[placeholder]` is not a value | settings; the layout comes from the two templates ([artifacts](artifacts.md)) |
| `KEY_SPECS` ↔ `rigor.md` | documented contract | every key is documented exactly once in the references (`test_skills.py`) | settings + [process-rules](process-rules.md) |
| settings → the rest of the server | Python import | `_keys()` dict, `_rigor(fd)`, `_process(fd)`, `_compliance(fd)`; imports only `core` | settings |
| settings → `project_status` | tool result | `constitution_state`, `delivery`, `profile` | [portfolio](portfolio.md) |

## Invariants and security

- **An absent key keeps the old behaviour.** The third field of each `KEY_SPECS` entry is that
  behaviour (`settings.py:149`), so adding a key never changes an existing project.
- **Each key has one home.** A key written in the other file is reported as invalid and not
  read from there (`settings.py:308`–`settings.py:315`).
- **A bad value is absent, not fatal.** It lands in `invalid` and the key keeps its absent
  value (`settings.py:329`); lint reports it.
- **Rigor can be raised by a spec, lowered only with a ruling.** A lower `**Rigor**:` without a
  `ruling` row naming Rigor in `decisions.md` is ignored (`settings.py:80`).
- **Regulated carries the security profile** unless the project wrote `compliance: none`
  (`settings.py:114`).
- **A `checks:` command is parsed, never run, by the server** — the agent runs it. Only the
  first arrow separates the moment from the command (`settings.py:356`).
- Authorization boundary: none — it reads files of the repository it runs in. Personal data: none.

## Testing

`test_units.py:88`–`test_units.py:125` pins the checklist parser, the key resolver, the
absent values and the profile templates; `test_units.py:191`–`test_units.py:204` pins the
fail-closed header reads. `test_workflow.py` covers each key's effect through the tools.

## Known debt

- `_conventions`, `_checklist` and `_keys` re-read and re-parse the files on every call, several
  times per tool call — accepted under the constitution's Principle 8 (no budget until slow).
- `_keys` is one 80-line function resolving plain keys, lanes, triggers and checks. No ticket.
- `review_run` is read by its own pattern (`settings.py:138`) and is not in `KEY_SPECS`.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0005](../adr/0005-ceremony-is-rigor-times-size.md) | Ceremony is rigor × size; an absent key keeps the old behaviour | Accepted (retroactive) |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
