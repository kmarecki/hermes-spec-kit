# portfolio — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-19 by 003-loop-report
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

Everything that looks at more than one feature. `speckit/project.py` (96 lines) builds the
answer of `project_status`; `speckit/epics.py` (83 lines) reads epic files — a feature's
defaults, an epic's progress and its follow-ups; `speckit/loop.py` (295 lines) answers
`loop_report` — what each closed feature cost, read from its folder and git.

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
| Loop report | `loop.py:282` | per closed feature (or one) and in total: rounds, bugs, commits by kind, lines by class, declared against measured size, each figure with its source or the reason it has none |
| Commit kinds | `loop.py:14`, `loop.py:43` | the kind by the subject's prefix (first rule wins, `other` for the rest); a commit is the feature's when the first word after the prefix names it |
| Landings | `loop.py:149` | the base's first-parent commits that add the feature's `spec.md` or add or change a close document; merge, squash or direct |
| Lines by class | `loop.py:108`, `loop.py:196` | paperwork (`specs/`), workflow documentation (`adr_dir`, `design_dir`, agents file, changelog), test, product; measured size by product and test files |
| Close facts line | `loop.py:95`, `loop.py:81` | writes `- Commits by kind: …` for `close_feature`, leaving out a commit that landed an earlier cycle; reads the lines back, one per close |
| Tools | `server.py:85`, `server.py:93`, `server.py:357` | `project_status`, `project_set_constitution`, `loop_report` |

## Data flow

`project_status()` → `project_report` lists the directories under `specs/` (`project.py:14`),
reads the conventions, and collects hints: a design directory without `system.md`
(`project.py:32`), three specs naming one epic with no `epics_dir` (`project.py:23`), a closed
epic with an open follow-up (`project.py:56`), ADR files sharing a number (`project.py:67`), a
constitution that answers fewer than 11 principles (`project.py:70`). For each epic directory
it counts progress from the folders the feature table names (`epics.py:73`).

`loop_report(feature)` → `loop.loop_report` lists the folders with a close document, reads every
non-merge commit of every ref once (`loop.py:59`), finds the base (the push remote's branch when
the clone has it, `loop.py:141`) and per feature: rounds, acceptance rounds and bugs from the
files and their archives (`loop.py:239`); the landing commits (`loop.py:149`) and their
`diff --numstat` sorted into classes, else the branch against its merge base (`loop.py:196`);
the commits by kind from git, or from the close facts' line when git no longer holds them or a
squash landing left fewer (`loop.py:222`). Totals sum the features that have each figure.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Agent → `project_status` | MCP tool | one JSON object; `hints` is a list of sentences | portfolio |
| Epic files → `epics.py` | file format | `**Feature defaults**:`, `**Status**:`, a table with `Feature` and `Spec dir` columns, `## Follow-ups` with `FU-n` rows | [artifacts](artifacts.md) (templates) |
| portfolio → settings | Python import | `_constitution_state`, `_delivery`, `_profile`, `_compliance`, `_adr_dir` | [settings](settings.md) |
| epics → workflow-state, integrity | Python import | `_epic_defaults` feeds the history setting (`state.py:34`) and the epic lint rule | portfolio |
| Agent → `loop_report` | MCP tool | `{features, totals, rules}`; each figure carries `source` or `missing` | portfolio |
| git → `loop.py` | git CLI through `core._git` | `log --all --no-merges`, `log --first-parent -- specs/<f>/`, `diff --numstat --no-renames`, `merge-base`, `for-each-ref`. Traps: a squash message need not name the feature — landings are found by what they change; without `--no-renames` a moved file is one row under its new name; `--all` holds copies of one commit on other refs — counted once by (author time, subject). `probe: specs/003-loop-report/evidence/T001-probe-git.txt` | portfolio |
| loop → workflow-state | Python import | `_code_rounds(fd, every_cycle=True)`, `_round_facts`; `server.py` passes `_close_line` to the facts block | portfolio |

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
- **The loop report writes nothing** — no file, no git ref; every figure names its source or the
  reason it has none (`loop.py:196`–`loop.py:236`), never a silent zero.
- **`loop` sits on top:** no `speckit` module imports it, only `server.py` (`server.py:50`), so
  the derived state stays free of git log reads.
- **A feature id reaches git only after `--`** (`loop.py:154`, `loop.py:161`) — never as an option.
- Authorization boundary: none. Personal data: none; commit authors are not read.

## Testing

`test_units.py`: epic files (`:181`), duplicate ADR numbers (`:660`). `test_workflow.py`:
the project tools (`:197`), epics and design docs (`:420`). The loop report: `test_units.py:1116`
(kinds, classes, the facts line, rounds across cycles, base and branch lookup, 30 features under
10 s), `test_workflow.py:1700` (merge, squash and unmerged landings, deleted branches, a reopen,
the close facts).

## Known debt

- `project_report` is one 85-line function mixing five kinds of hint. No ticket.
- The `auto_detect_features` tool reports the constitution on its own (`server.py:375`) rather
  than through `project_report`.
- **Landings by a changed close document:** every commit on the base that changes the feature's
  close document counts with its whole diff — a later edit with other files, or one merge that
  carries several features, adds lines that are not the feature's. Stated in the report's rules
  text (003 Q4, documented by the owner's choice D-009).
- **Unsupported histories are not named:** a fast-forward or rebase landing and a shallow clone
  give figures without saying so. Epic `001-leaner-loop` FU-001.
- Epic parsing matches table headers by name (`Feature`, `Spec dir`) — a renamed column reads
  as an empty epic, without a warning.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0001](../adr/0001-no-stored-state.md) | The server keeps no state; the files under specs/ are the only truth | Accepted (retroactive) |
| [0012](../adr/0012-loop-cost-read-from-files-and-git.md) | What the loop costs is read from the files and git, each figure with its source; only the commit counts are written down | Accepted |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
- 2026-12-19 003-loop-report — `loop.py` and the `loop_report` tool.
