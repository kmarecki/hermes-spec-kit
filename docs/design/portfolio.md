# portfolio — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-10 by design map
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

Everything that looks at more than one feature. `speckit/project.py` (96 lines) builds the
answer of `project_status`; `speckit/epics.py` (83 lines) reads epic files — a feature's
defaults, an epic's progress and its follow-ups.

It is read-only and owns no file. The epic and design documents themselves are written by the
agent from the scale templates ([artifacts](artifacts.md)) following the epic and design skills
([skills](skills.md)); which directories exist is a setting ([settings](settings.md)).

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Project report | `project.py:12` | one dict: constitution state, delivery answers, profile, epics, directories, hints |
| Hints | `project.py:17`–`project.py:77` | what is missing or inconsistent, each as one sentence naming the fix |
| Epic file lookup | `epics.py:11` | `<epics_dir>/<epic>/features.md`, or the legacy `<epics_dir>/<epic>.md` |
| Feature defaults | `epics.py:28` | `**Feature defaults**: size ≤ M · security ≥ low · history: on` from `epic.md` |
| Follow-ups | `epics.py:44` | rows of `## Follow-ups`; open until a target is named or it says dropped |
| Progress | `epics.py:57` | rows closed, in progress, planned, dropped — counted from the feature folders |
| Tools | `server.py:85`, `server.py:93` | `project_status`, `project_set_constitution` |

## Data flow

`project_status()` → `project_report` lists the directories under `specs/` (`project.py:14`),
reads the conventions, and collects hints: a design directory without `system.md`
(`project.py:32`), three specs naming one epic with no `epics_dir` (`project.py:23`), a closed
epic with an open follow-up (`project.py:56`), ADR files sharing a number (`project.py:67`), a
constitution that answers fewer than 11 principles (`project.py:70`). For each epic directory
it counts progress from the folders the feature table names (`epics.py:73`).

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Agent → `project_status` | MCP tool | one JSON object; `hints` is a list of sentences | portfolio |
| Epic files → `epics.py` | file format | `**Feature defaults**:`, `**Status**:`, a table with `Feature` and `Spec dir` columns, `## Follow-ups` with `FU-n` rows | [artifacts](artifacts.md) (templates) |
| portfolio → settings | Python import | `_constitution_state`, `_delivery`, `_profile`, `_compliance`, `_adr_dir` | [settings](settings.md) |
| epics → workflow-state, integrity | Python import | `_epic_defaults` feeds the history setting (`state.py:34`) and the epic lint rule | portfolio |

## Invariants and security

- **Progress is counted, not typed.** A row is closed when the folder it names has a close
  document — whatever its status cell says, unless that says dropped (`epics.py:75`–`epics.py:79`).
- **A placeholder is no default:** a bracketed `**Feature defaults**:` line yields nothing
  (`epics.py:34`).
- **Hints never block.** Nothing in this module refuses a call; it only reports.
- **`project_set_constitution` stores nothing** — it checks that the file on disk matches the
  status it was given (`server.py:93`).
- **Paths come from the project's own configuration:** `epics_dir` and `design_dir` are read
  from `git-conventions.md` and used as given, relative to the working directory
  (`project.py:20`, `project.py:33`). A value pointing outside the repository would be read from
  there; nothing is written.
- Authorization boundary: none. Personal data: none.

## Testing

`test_units.py`: epic files (`:181`), duplicate ADR numbers (`:660`). `test_workflow.py`:
the project tools (`:197`), epics and design docs (`:420`).

## Known debt

- `project_report` is one 85-line function mixing five kinds of hint. No ticket.
- The `auto_detect_features` tool reports the constitution on its own (`server.py:375`) rather
  than through `project_report`.
- Epic parsing matches table headers by name (`Feature`, `Spec dir`) — a renamed column reads
  as an empty epic, without a warning.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0001](../adr/0001-no-stored-state.md) | The server keeps no state; the files under specs/ are the only truth | Accepted (retroactive) |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
