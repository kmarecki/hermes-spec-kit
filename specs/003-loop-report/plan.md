# Implementation Plan: Loop report

**Branch**: feat/003-loop-report | **Date**: 2026-12-18 | **Spec**: spec.md (size and security level are read there)
**Modules**: portfolio, workflow-state, skills

## Summary

A new read-only tool, `loop_report`, lists every closed feature (or one) with its rounds and bugs read from the feature's files, its commits by kind read from git (or, once the commits are gone, from the close facts), and its lines by class read from the commit that landed it on the base branch. Every figure carries its source, and a figure with no source carries the reason instead. The close facts gain one line — commits by kind — so a squash-merging project keeps them. The skills suite's size limit goes to 400,000 bytes.

## Current Design

`speckit/loop.py` answers the read-only tool `loop_report(feature=None)`: every folder under `specs/` with a close document (or the one named), its figures and the totals, plus a `rules` text saying how each figure is read. It sits on top of the package — only `server.py` imports it — and writes nothing.

- **Rounds and bugs** come from the files: final-review rounds (all, and those whose reviewed commit differs from the round before, across every cycle), acceptance rounds and bugs, archives included; `closes` counts the gate stamps.
- **Commits by kind** come from git: every non-merge commit of every ref, once per (author time, subject), whose subject is `<type>[(<scope>)]: <feature> …`, sorted by the subject's prefix into design, pre-implement review, implement, final review, fix, bug log, acceptance, close, ruling, other. A commit that landed the feature is not counted. When git holds none of them, or a squash landing left fewer than the close facts record, the figure comes from the close facts' `- Commits by kind:` lines (close document or change record), summed over the closes.
- **Lines by class** come from the commits that landed the feature: the base's first-parent commits (the push remote's base branch when present) that add the feature's `spec.md` or add or change a close document, labelled merge, squash or direct by their parents and what they add. A feature never merged is read from its branch (feature or bugfix prefix, with or without the reopen suffix, local or remote) against the merge base. `diff --numstat --no-renames` rows are sorted into paperwork (`specs/`), workflow documentation (`adr_dir`, `design_dir`, the agents file, the changelog), test (files a `[TEST]` task names, or test naming) and product; the ratio is paperwork over product lines added.
- **Size**: declared (`**Size**:`) beside measured — product and test files, ≤ 6 S, 7–25 M, more L.
- **No source** → the figure is replaced by its reason: `no git`, `branch gone`, `no commits found`.
- **Known limits**: every base commit that changes the close document counts as a landing with its whole diff; fast-forward or rebase landings and shallow clones give figures without saying so.

The close: `loop._close_line(feature)` counts the feature's commits on HEAD by kind, leaving out a commit that landed an earlier cycle (one that carries a close document), and `close_feature` and the change-record draft of `advance_phase` add the line to the `## Facts` block before the gate's line (under rigor regulated the facts live in the change record).

## Technical Context

Python 3.12, the `speckit` package and `server.py`; git CLI only (`log`, `diff --numstat`, `merge-base`, `rev-parse`). No new dependency, setting or key. One new module, `speckit/loop.py`; `speckit/review.py` gains an optional argument on `_facts_md` and `_change_record_md`. Tests: `test_units.py`, `test_workflow.py`, `test_skills.py`. Performance: a fixed number of git calls per feature (SC-003: 30 features under 10 s).

## Constitution Check *(advisory gate)*

Principle 3 (modules import downwards; `server.py` holds no rule): `loop.py` imports `core`, `settings`, `artifacts`, `review`; nothing imports `loop.py` except `server.py`, so `review.py` stays free of git calls and no cycle appears. The tool body is a call to `loop_report(feature)` and `_json`. Principle 4: no dependency. Principle 6: every document listing the tools is updated in this feature (AGENTS.md tool table and count, the umbrella SKILL.md tool list, `spec-kit-mcp-server/README.md`). No violation.

## External Seams

| Seam | Kind (DB function / HTTP contract / message / file / service) | Probe (what to query before writing the fixture) |
|------|------|------|
| git CLI — first-parent log limited to a path | service (local CLI output) | `git log --first-parent --format='%h %p %s' initial-design -- specs/002-blocked-tasks-and-stop-rule/` lists the merge commit `e7a8942` with two parents (probed 2026-12-18 while planning: it does, and `97c2dac` for 001) |
| git CLI — `diff --numstat --no-renames A B` | service | on `97c2dac^1 97c2dac`: tab-separated `added removed path`, `-` for a binary file |
| git CLI — `log --all --no-merges --format=%H%x09%at%x09%s` | service | one line per commit with author time and subject |
| a squash commit as the consumer project's host writes it | service (git history of a squash-merging project) | the subject and body of a real squash landing: on the consumer project it reads `Merged PR 198: feat(445): …` and names neither the feature folder nor the branch (probed 2026-12-18) — so a landing is found by what it changes, never by its message |
| close facts lines | file (the toolkit's own `## Facts` block) | additive: one new line; a close document without them reads as before (`_closed_before_gate`, `_gate_stamped` read other lines) |

## Acceptance Test Strategy

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | `test_workflow.py` `test_loop_report` — a temp git project with a closed feature on a branch merged by a merge commit; checks named `AC-001 …` (figures equal the hand-built counts; `git status --porcelain` empty after the call) | spec-kit-mcp-server/test_workflow.py | the mcp Python, git | `evidence/acceptance-r1-AC-001.txt` |
| AC-002 | command | same test, a second feature landed by one squash commit; checks `AC-002 …` (`source` names `merge commit <sha>` / `squash commit <sha>`) | spec-kit-mcp-server/test_workflow.py | same | `evidence/acceptance-r1-AC-002.txt` |
| AC-003 | command | same test — `close_feature` on a feature whose branch holds commits of known kinds; checks `AC-003 …` on `facts_md`, and on the change-record draft under rigor regulated | spec-kit-mcp-server/test_workflow.py | same | `evidence/acceptance-r1-AC-003.txt` |
| AC-004 | command | same test — the squash feature's branch deleted, one close doc with the new lines and one without; checks `AC-004 …` | spec-kit-mcp-server/test_workflow.py | same | `evidence/acceptance-r1-AC-004.txt` |
| AC-005 | command | `test_units.py` — `loop._measured_tier` and the report figure for a feature declared S with 30 product and test files changed; checks `AC-005 …` (and the feature's derived state and lint unchanged) | spec-kit-mcp-server/test_units.py | system Python | `evidence/acceptance-r1-AC-005.txt` |
| AC-006 | command | `test_skills.py` — the size check reads 400,000; check named `AC-006 …` | spec-kit-mcp-server/test_skills.py | the mcp Python | `evidence/acceptance-r1-AC-006.txt` |
| AC-007 | command | the tool run on this repository after the implementation, through `server.py` from source; its JSON saved; compared with the expected figures of SC-001, which were fixed in the spec before the code | — | git, this repository | `evidence/acceptance-r1-AC-007-report.json`, `evidence/acceptance-r1-AC-007.txt` |

## Design *(M / L)*

**Where it lives.** `speckit/loop.py` holds the commit kinds, the feature's commits, the line counter, the path classes and `loop_report(feature=None)`. `server.py` registers `loop_report(feature: str = None)` (no feature → every closed feature; `None`, as `auto_detect_features`, because the tool guard refuses an empty string). Features listed: every directory under `specs/` (not `epics_dir`, `discovery_dir`, hidden) with a close document (`CLOSE_DOCS`); a named feature that does not exist → `_not_found`.

**Commits of a feature.** One `git log --all --no-merges --format=%H%x09%at%x09%s` call per report (not per feature), then per feature the commits whose subject is `<type>(<scope>): <feature>` or `<type>: <feature>` — the feature id is the first word after the prefix's colon (`commits.md`: the subject's prefix), compared exactly, so `chore: 002-… sync with feat/001-…` is not a commit of 001 and `spec(epic): 001-leaner-loop …` is no feature's. Commits are deduplicated by author time and subject (a copy of a commit on another ref has another sha). A squash landing (below) is never counted as a commit of the feature. Source: `git` when at least one is found. No git → `no git`.

**Kinds** (first match, on the subject):

| Kind | Subject |
|------|---------|
| fix | `spec(phase-2): … bugfix plan`, `spec(phase-3): … bugfix tasks` (matched before the design row) |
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

**No stages, no active time** (D-008). The report counts commits by kind only.

**Close facts** (FR-004). `loop._close_line(feature)` reads the commits on `HEAD` only (`git log HEAD --no-merges …`, the same filter), so the line describes the branch being closed. `_facts_md(facts, extra)` and through it `_change_record_md` take the line at both call sites — the change-record draft of `advance_phase(5 → 6)` and `close_feature` — so under rigor regulated, where the facts live in the change record, the line is there too:
```
- Commits by kind: design 1 · pre-implement review 1 · implement 2 · final review 3 · fix 2 · bug log 0 · acceptance 1 · close 0 · ruling 1 · other 1 (before the close commit)
```
The close commit comes after the facts, so the line says so and the report adds nothing to it. `_derive` never calls git for this line (the phase card stays git-free). `_facts_md` without the argument is unchanged.

**The report reads commits from:** git (above) → else the `- Commits by kind:` lines of the close documents and `change-record.md`, summed — one per close, so a reopened feature in a squash project adds its cycles; source `close facts (before the close commit)` → else the reason: `branch gone` when a landing commit exists (the feature was merged), `no commits found` when none does. When the feature has a squash landing and git finds fewer commits than the facts record, the facts win.

**Lines** (FR-003). Base ref: `<push_remote>/<branch_source>` when that ref exists, else the local `branch_source`, else `main`; the ref is named in the source, and a base that does not exist gives `no commits found`. Candidates: `git log --first-parent --format=%H%x09%P <base> -- specs/<feature>/`. A candidate is a **landing** when its diff against its first parent (`git diff --name-status --no-renames <c>^1 <c> -- specs/<feature>/`) adds `spec.md` or adds or changes a close document — found by what it changes, never by its message, because a squash message need not name the feature (the seam above). A later commit that only edits other files of the folder is not one. Each landing: `git diff --numstat --no-renames <c>^1 <c>`; source `merge commit <sha>` (two parents), `squash commit <sha>` (one parent, and it adds both `spec.md` and a close document), `direct commit <sha>` (one parent otherwise); several landings (a reopen) are summed and all named. No landing → the branch (`{feature_prefix}/<feature>`, `{bugfix_prefix}/<feature>`, each with and without `reopen_suffix`, local then `<push_remote>/…`) diffed against `git merge-base <base> <branch>`; source `branch <name>, not merged`. Neither → `no commits found`. A commit whose parent is missing (a shallow clone) → `no commits found`. Rebase merges are not supported (spec, Edge Cases).

**Classes** (D-004, D-006). Paperwork: under `specs/`. Documentation: under `adr_dir`, under `design_dir`, exactly `agents_file` (default `AGENTS.md`) or exactly `changelog`, as `_conventions()` gives them; a key not set names nothing. Test: a path a `[TEST]` task line of the feature's tasks.md names (`_PATH_TOKEN_RE`), or a path with a segment `test`, `tests` or ending in `.Tests` / `Tests` (any case for the first two), or whose file name is `test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, or whose stem ends in `Test` / `Tests`. Product: the rest. Per class: files, added, removed. Ratio: paperwork added / product added (null when product added is 0).

**Size** (FR-008). Declared: `_parse_size`. Measured: the number of distinct product and test files in the landing diffs (or the branch diff) — not paperwork, not documentation, which the close writes at every size — against the file-count row of `sizing.md`: ≤ 6 S, 7–25 M, > 25 L. A figure only; nothing reads it.

**From the files** (source `files`): final-review rounds (`_round_facts` length) and code rounds (`_code_rounds`), acceptance rounds (`## Round` headings of `acceptance.md` and `acceptance-archive.md`), bugs (entries of `bugs.md` and `bugs-archive.md`), closes (the `- Gate: passed` lines of the close docs; 1 for a close document without one).

**Output** (one additive contract):
```
{"features": [{"feature", "closes", "size": {"declared", "measured", "files", "source"},
   "rounds": {"final_review", "reviewed_code", "acceptance", "source": "files"}, "bugs": {"count", "source": "files"},
   "commits": {"by_kind": {...}, "total", "source"} | {"missing": "<reason>"},
   "lines": {"by_class": {"paperwork": {"files", "added", "removed"}, "documentation": …, "test": …, "product": …},
             "paperwork_to_product", "source"} | {"missing": "<reason>"}}],
 "totals": {<each figure summed over the features that have it>, "features": n, "counted": {"commits": n, "lines": n}},
 "rules": "<one line: kinds by subject prefix, classes>"}
```

**Read-only** (FR-007). Only `git log`, `git diff`, `git merge-base`, `git rev-parse`, `git show-ref`; no file is opened for writing. The test asserts `git status --porcelain` is empty after the call.

**Security & Privacy answers.** Authors' names and e-mails are never read: the log formats carry sha, time, parents and message only. The feature id passes the tool guard (`_FEATURE_ID_RE`: one directory name, no separator) and must be an existing directory (`_not_found`); it reaches git only after `--` as `specs/<feature>/` and is matched in Python as a literal (`re.escape`), never through `--grep`.

**Documents.** "20 tools" → 21 and the tool row: AGENTS.md, `README.md` (two places), `docs/design/system.md`. The tool in the lists: `src/skills/spec-kit/SKILL.md`, `spec-kit-mcp-server/README.md`. The size limit 350 KB → 400 KB: `test_skills.py` (the check and its label), AGENTS.md, `docs/design/skills.md`, `docs/adr/0006-one-screen-skills.md` where it names the figure. `src/references/skills/spec-kit-epic.md` E6 Close: the metrics come from `loop_report`. The design docs named under Modules are patched at the close.

## Pre-implement review — 2026-12-18 (lite, with a devil's advocate by a separate sub-agent)

No CRITICAL left open. Ten objections, each verified against this repository where it could be, each answered:

| # | Severity | Finding | Answer |
|---|----------|---------|--------|
| 1 | CRITICAL | `loop_report(feature: str = "")`: the tool guard refuses an empty string, so the report over every feature never runs (reproduced) | accepted — `feature: str = None` |
| 2 | HIGH | Active time from commit gaps: 001 totals 11 minutes, design reads 0 for a one-commit design, parallel features are double-counted, equal timestamps make the order undefined (verified) | the owner, 2026-12-18: "Drop active time" — D-008; FR-002, FR-004, AC-001, AC-003 patched; the epic's EAC-014 amended |
| 3 | HIGH | Under rigor regulated the facts live in `change-record.md`: the new line reached neither the draft of `advance_phase` nor the report | accepted — both call sites pass the line; the report reads the change record; AC-003's test has a regulated case |
| 4 | HIGH | A squash message need not name the feature: the consumer project's reads `Merged PR 198: feat(445): …` (probed), so a landing found by message is never found | accepted — a landing is found by what it changes; a squash landing is never counted as a commit; the facts win over a smaller git count |
| 5 | HIGH | A local base branch behind its remote reports merged features as not merged; a rebase merge copies every commit | accepted — the remote base ref is preferred and named; commits deduplicated by author time and subject; rebase merges stated as not supported |
| 6 | MEDIUM | Measured size counted the close's documentation: 002 (declared M) measured L with 36 files, 18 of them documentation (verified) | accepted — product and test files only |
| 7 | MEDIUM | `bugfix plan` / `bugfix tasks` commits counted as design; the close commit is in git's count and not in the facts' | accepted — both are kind fix; the facts line and its source say "before the close commit" |
| 8 | MEDIUM | .NET test layouts (`Foo.Tests/BarTests.cs`) matched no test pattern | accepted — segments ending in `Tests`, stems ending in `Test` / `Tests` |
| 9 | MEDIUM | Coverage: "20 tools" in `README.md` and `docs/design/system.md`, the 350 KB figure in `docs/design/skills.md` and ADR 0006; the fixture directories have no close document; no reason for a missing git, base or parent; SC-003 untested | accepted — T011 / T012 name the files; the edge cases corrected and extended; T008 times 30 features |
| 10 | — | The 80 % alternative: drop active time, the size figure and the history fallback | active time and the history fallback dropped (D-008); the size figure stays — the owner asked for it as a report figure when the size rule was dropped (epic, rulings after round 3) — corrected by 6 |

D-007 holds; its weak spot was AC-007's hand count made by the implementing agent with the same commands — the expected figures for 002 are now fixed in SC-001, before the code.

Coverage: every FR and AC has a task (FR-001/2/7 → T002, T009; FR-003 → T003; FR-004 → T004, T010; FR-005/6 → T005, T008; FR-008 → T006; FR-009 → T007, T011; AC-007 → T013); every Security & Privacy row has its answer in Design. Codebase fit: `loop.py` sits above `review.py`, `server.py` holds no rule, `_facts_md` keeps its one-argument form.

## Rounds (ADR log)
