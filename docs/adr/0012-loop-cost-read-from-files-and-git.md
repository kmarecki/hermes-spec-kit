# 0012 — What the loop costs is read from the files and git, each figure with its source; only the commit counts are written down

> **Status:** ADR — Accepted · **Date:** 2026-12-19 · **Deciders:** Krzysztof Marecki (owner) — "it shoudl onlu caount documentation produced by spec-kit workflow" (D-006), "Drop active time" (D-008)
> **Origin:** feature `003-loop-report` — rulings D-006, D-008, D-009; assumptions D-004, D-007 confirmed by the owner; epic `001-leaner-loop` ED-012

## Context

The epic `001-leaner-loop` sets out to make the feature loop cheaper, and needs to know what each feature cost: review and acceptance rounds, bugs, commits, and how many lines of paperwork came with each line of product. The server keeps no state (ADR 0001), so the figures have to come from what a closed feature leaves behind — its folder under `specs/` and git. In a project that squash-merges, the feature branch and its commits are gone after the merge.

## Decision

1. One read-only tool, `loop_report`, computes every figure on each call, per closed feature and in total. Nothing is stored for it.
2. Every figure names its source (`files`, `git`, `merge commit <sha>`, `squash commit <sha>`, `branch <name>, not merged`, `close facts …`). A figure with no source is given the reason instead (`no git`, `branch gone`, `no commits found`), never a zero.
3. The one figure written down is the commits by kind: `close_feature` puts a `- Commits by kind: …` line into the close facts, so a squash-merging project keeps it after the branch is deleted. The report reads git first and the line when git no longer holds the commits.
4. A feature's lines come from the commit that landed it on the base branch, found by what it changes (it adds the feature's `spec.md`, or adds or changes a close document), never by its message; an unmerged feature is read from its branch against the merge base.
5. Lines are sorted into four classes: paperwork (`specs/`), workflow documentation (only what the workflow writes outside `specs/`: `adr_dir`, `design_dir`, the agents file, the changelog — D-006), test (a file a `[TEST]` task names, or test naming — D-004), product (the rest). The measured size counts product and test files.
6. No active time: commit gaps measure it badly (D-008).

## Alternatives considered

- Active time per stage from the gaps between commits — 11 minutes for the whole of feature 001, zero for a one-commit design, parallel features counted twice (rejected by the owner, D-008).
- Every Markdown file as documentation — in this repository the skills are Markdown, and the product would read as nearly empty (rejected by the owner, D-006).
- Landing commits found by their message — a squash message need not name the feature or its branch.
- A metrics file written at each close — a second record that can drift from the files it summarises.

## Consequences

- + Any closed feature can be measured, also ones closed before the tool existed; every figure can be checked against its source.
- + An epic's metrics at its close come from one call.
- − Histories the report does not support (fast-forward or rebase landings, shallow clones) give figures without saying so (follow-up, feature 003 Q5).
- − Every commit on the base that changes a close document counts as a landing with its whole diff: a later edit of that document, or one merge that carries several features, adds lines that are not the feature's. The limit is stated in the report's rules text (feature 003 Q4, D-009).
- Follow-ups: the ones listed in the feature's close.

## Evidence

`spec-kit-mcp-server/speckit/loop.py` (`loop_report`, `_landings`, `_path_class`, `_close_line`), `server.py` (`close_feature`, the `loop_report` tool), `specs/003-loop-report/evidence/acceptance-r1-AC-007.txt` (the report on this repository matches the figures fixed before the code).

## Related

ADR 0001 (no stored state) — the report keeps to it; the commits line is part of the close document, not server state.
