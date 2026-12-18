# Implementation Plan: Loop report

**Branch**: feat/003-loop-report | **Date**: 2026-12-18 | **Spec**: spec.md (size and security level are read there)
**Modules**: portfolio, workflow-state, skills

## Summary

A new read-only tool, `loop_report`, lists every closed feature (or one) with its rounds and bugs read from the feature's files, its commits by kind and active time per stage read from git (or, once the commits are gone, from the close facts), and its lines by class read from the commit that landed it on the base branch. Every figure carries its source, and a figure with no source carries the reason instead. `close_feature` adds two lines to the close facts — commits by kind and active time per stage — so a squash-merging project keeps them. The skills suite's size limit goes to 400,000 bytes.

## Current Design

Not yet built — see the sections below.

## Technical Context

Python 3.12, the `speckit` package and `server.py`; git CLI only (`log`, `diff --numstat`, `merge-base`, `rev-parse`). No new dependency, setting or key. One new module, `speckit/loop.py`; `speckit/review.py` gains an optional argument on `_facts_md` and `_change_record_md`. Tests: `test_units.py`, `test_workflow.py`, `test_skills.py`. Performance: a fixed number of git calls per feature (SC-003: 30 features under 10 s).

## Constitution Check *(advisory gate)*

Principle 3 (modules import downwards; `server.py` holds no rule): `loop.py` imports `core`, `settings`, `artifacts`, `review`; nothing imports `loop.py` except `server.py`, so `review.py` stays free of git calls and no cycle appears. The tool body is a call to `loop_report(feature)` and `_json`. Principle 4: no dependency. Principle 6: every document listing the tools is updated in this feature (AGENTS.md tool table and count, the umbrella SKILL.md tool list, `spec-kit-mcp-server/README.md`). No violation.

## External Seams

| Seam | Kind (DB function / HTTP contract / message / file / service) | Probe (what to query before writing the fixture) |
|------|------|------|
| git CLI — first-parent log limited to a path | service (local CLI output) | `git log --first-parent --format='%h %p %s' initial-design -- specs/002-blocked-tasks-and-stop-rule/` lists the merge commit `e7a8942` with two parents (probed 2026-12-18 while planning: it does, and `97c2dac` for 001) |
| git CLI — `diff --numstat --no-renames A B` | service | on `97c2dac^1 97c2dac`: tab-separated `added removed path`, `-` for a binary file |
| git CLI — `log --all --format=%H%x09%at%x09%P%x09%s` | service | one line per commit with author time and parent list; a merge has two parents |
| close facts lines | file (the toolkit's own `## Facts` block) | additive: two new lines; a close document without them reads as before (`_closed_before_gate`, `_gate_stamped` read other lines) |

## Acceptance Test Strategy

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | `test_workflow.py` `test_loop_report` — a temp git project with a closed feature on a branch merged by a merge commit; checks named `AC-001 …` (figures equal the hand-built counts; `git status --porcelain` empty after the call) | spec-kit-mcp-server/test_workflow.py | the mcp Python, git | `evidence/acceptance-r1-AC-001.txt` |
| AC-002 | command | same test, a second feature landed by one squash commit; checks `AC-002 …` (`source` names `merge commit <sha>` / `squash commit <sha>`) | spec-kit-mcp-server/test_workflow.py | same | `evidence/acceptance-r1-AC-002.txt` |
| AC-003 | command | same test — `close_feature` on a feature whose branch holds commits of known kinds and times (`GIT_AUTHOR_DATE` set per commit); checks `AC-003 …` on `facts_md` | spec-kit-mcp-server/test_workflow.py | same | `evidence/acceptance-r1-AC-003.txt` |
| AC-004 | command | same test — the squash feature's branch deleted, one close doc with the new lines and one without; checks `AC-004 …` | spec-kit-mcp-server/test_workflow.py | same | `evidence/acceptance-r1-AC-004.txt` |
| AC-005 | command | `test_units.py` — `loop._measured_tier` and the report figure for a feature declared S with 30 files changed outside `specs/`; checks `AC-005 …` (and the feature's derived state and lint unchanged) | spec-kit-mcp-server/test_units.py | system Python | `evidence/acceptance-r1-AC-005.txt` |
| AC-006 | command | `test_skills.py` — the size check reads 400,000; check named `AC-006 …` | spec-kit-mcp-server/test_skills.py | the mcp Python | `evidence/acceptance-r1-AC-006.txt` |
| AC-007 | command | the tool run on this repository after the implementation, through `server.py` from source; its JSON saved; a hand count of 002 from `git log` / `git diff --numstat` saved beside it | — | git, this repository | `evidence/acceptance-r1-AC-007-report.json`, `evidence/acceptance-r1-AC-007-hand-count.txt` |

## Design *(M / L)*

**Where it lives.** `speckit/loop.py` holds the commit kinds, the feature's commits, active time, the line counter, the path classes and `loop_report(feature=None)`. `server.py` registers `loop_report(feature: str = "")` (feature empty → every closed feature). Features listed: every directory under `specs/` (not `epics_dir`, `discovery_dir`, hidden) with a close document (`CLOSE_DOCS`); a named feature that does not exist → `_not_found`.

**Commits of a feature.** One `git log --all --no-merges --format=%H%x09%at%x09%s` call per report (not per feature), then per feature the commits whose subject is `<type>(<scope>): <feature>` or `<type>: <feature>` — the feature id is the first word after the prefix's colon (`commits.md`: the subject's prefix), compared exactly, so `chore: 002-… sync with feat/001-…` is not a commit of 001 and `spec(epic): 001-leaner-loop …` is no feature's. Commits are deduplicated by sha. Source: `git` when at least one is found.

**Kinds** (first match, on the subject):

| Kind | Subject |
|------|---------|
| design | `spec(phase-1…)`, `spec(phase-1.5)`, `spec(phase-2)`, `spec(phase-3)`, `spec(phase-1-3)` |
| final review | `spec(review): … final review` |
| pre-implement review | any other `spec(review)` |
| implement | `feat` |
| fix | `fix` |
| acceptance | `spec(phase-5): … acceptance round` |
| bug log | `spec(phase-5): … bug log` |
| ruling | any other `spec(phase-5)` (the owner's answers, confirmed assumptions) |
| close | `spec(phase-6)` |
| other | anything else (`chore:` sync or regenerate, `spec(refresh)`, `docs:`) — counted, never dropped |

**Stages and active time** (D-002). Stage of a kind: design → design; pre-implement review → pre-implement review; implement → implement; final review, fix, bug log, ruling → review and fix loop; acceptance, close → acceptance and close; other → the stage of the commit before it (design when it is the first). Commits sorted by author time; each gap under 7,200 s between two consecutive commits goes to the stage of the commit that ends it; whole minutes, rounded down at the end. The first commit adds nothing.

**Close facts** (FR-004, D-003). `close_feature` calls `loop._close_lines(feature)` — the commits on `HEAD` only (`git log HEAD --no-merges …`, the same filter), so the facts describe the branch being closed — and passes the two lines to `_facts_md(facts, extra)` and `_change_record_md(fd, facts_md)`:
```
- Commits by kind: design 1 · pre-implement review 1 · implement 2 · final review 3 · fix 2 · bug log 0 · acceptance 1 · close 0 · ruling 1 · other 1
- Active time per stage (gaps under 2 h): design 12 min · pre-implement review 6 min · implement 41 min · review and fix loop 58 min · acceptance and close 3 min
```
The close commit itself comes after the facts, so `close` reads 0 there; the report reading git later counts it. `_derive` never calls git for these lines (the phase card stays git-free). `_facts_md` without the argument is unchanged.

**The report reads commits from:** git (above) → else the close document's lines (every `- Commits by kind:` line of the close docs summed — one per close, so a reopened feature in a squash project adds its cycles) → else the history entries for active time only (`history.md`, `history-archive.md`; phase label → stage by the same table, the phase number read from the label) → else the reason: `branch gone` when a landing commit exists (the feature was merged), `no commits found` when none does. Active time with commits from the facts but no time line → `no timeline`.

**Lines** (FR-003). The landing commits: `git log --first-parent --format=%H%x09%P%x09%B%x00 <base> -- specs/<feature>/` (base = `branch_source`, else `main`), kept when the message names the feature (the branch name in `Merge pull request … from …/feat/<feature>`, the subject, or the squash body listing the commits) — a later commit that only edits the folder does not count. Each landing: `git diff --numstat --no-renames <c>^1 <c>`; source `merge commit <sha>` (two parents), `direct commit <sha>` (one parent, subject names the feature), `squash commit <sha>` (one parent otherwise); several landings (a reopen) are summed and all named. No landing → the branch (`{feature_prefix}/<feature>`, `{bugfix_prefix}/<feature>`, each with and without `reopen_suffix`, local then `<push_remote>/…`) diffed against `git merge-base <base> <branch>`; source `branch <name>, not merged`. Neither → `no commits found`.

**Classes** (D-004, D-006). Paperwork: under `specs/`. Documentation: under `adr_dir`, under `design_dir`, exactly `agents_file` (default `AGENTS.md`) or exactly `changelog`, as `_conventions()` gives them; a key not set names nothing. Test: a path a `[TEST]` task line of the feature's tasks.md names (`_PATH_TOKEN_RE`), or a path whose segment is `test`/`tests`, or whose file name is `test_*`, `*_test.*`, `*.test.*`, `*.spec.*`. Product: the rest. Per class: files, added, removed. Ratio: paperwork added / product added (null when product added is 0).

**Size** (FR-008). Declared: `_parse_size`. Measured: the number of distinct files outside `specs/` in the landing diffs (or the branch diff), against the file-count row of `sizing.md`: ≤ 6 S, 7–25 M, > 25 L. A figure only; nothing reads it.

**From the files** (source `files`): final-review rounds (`_round_facts` length) and code rounds (`_code_rounds`), acceptance rounds (`## Round` headings of `acceptance.md` and `acceptance-archive.md`), bugs (entries of `bugs.md` and `bugs-archive.md`), closes (the `- Gate: passed` lines of the close docs; 1 for a close document without one).

**Output** (one additive contract):
```
{"features": [{"feature", "closes", "size": {"declared", "measured", "files", "source"},
   "rounds": {"final_review", "reviewed_code", "acceptance", "source": "files"}, "bugs": {"count", "source": "files"},
   "commits": {"by_kind": {...}, "total", "source"} | {"missing": "<reason>"},
   "lines": {"by_class": {"paperwork": {"files", "added", "removed"}, "documentation": …, "test": …, "product": …},
             "paperwork_to_product", "source"} | {"missing": "<reason>"},
   "active_minutes": {"by_stage": {...}, "total", "source"} | {"missing": "<reason>"}}],
 "totals": {<each figure summed over the features that have it>, "features": n, "counted": {"commits": n, "lines": n, "active_minutes": n}},
 "rules": "<one line: kinds by subject prefix, gaps under 2 h, classes>"}
```

**Read-only** (FR-007). Only `git log`, `git diff`, `git merge-base`, `git rev-parse`, `git show-ref`; no file is opened for writing. The test asserts `git status --porcelain` is empty after the call.

**Security & Privacy answers.** Authors' names and e-mails are never read: the log formats carry sha, time, parents and message only. The feature id passes the tool guard (`_FEATURE_ID_RE`: one directory name, no separator) and must be an existing directory (`_not_found`); it reaches git only after `--` as `specs/<feature>/` and is matched in Python as a literal (`re.escape`), never through `--grep`.

**Documents.** AGENTS.md: the tool row, "20 tools" → 21, the size limit line (350 KB → 400 KB). `src/skills/spec-kit/SKILL.md`: the tool in the MCP list. `spec-kit-mcp-server/README.md`: the tool. `src/references/skills/spec-kit-epic.md` E6 Close: the metrics come from `loop_report`. `test_skills.py`: 400,000. The design docs named under Modules are patched at the close.

## Rounds (ADR log)
