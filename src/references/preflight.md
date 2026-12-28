# Pre-Action Self-Check

Run before any action in any spec-kit skill; stop and report on a failure. After a context
compaction re-run 1–5 and re-read the phase card. Keep this file and the one-screen SKILL.md
in context; open `spec-kit/references/skills/<skill>.md` only for the step you are on.

```
1. BRANCH   git rev-parse --abbrev-ref HEAD ∈ blocked_branches (git-conventions.md)
            → BLOCK "feature branch required: git checkout -b {feature_prefix}/NNN-name"
            `blocked_branches: none` (rigor mvp, trunk) → commits on main are allowed
2. MODE     specs/[feature]/bugs.md has Status: open | in-progress
            → bugfix mode: code only through 'bugfix [feature]' (plan → tasks → implement)
            planned tasks open (phase 4) → those first; one needing the fix: [BLOCKED: BUG-NNN]
3. LOG BEFORE FIX   the user reports a bug with no BUG-NNN entry
            → BLOCK, route spec-kit-test, HALT
4. CONVENTIONS      specs/git-conventions.md missing → create from
            spec-kit/templates/git-conventions-template.md; `Conventions version:` < 1 → say so
5. CONTEXT FIRST    mcp_spec_kit_get_next_actions(feature): read the card (rigor, PROCESS LEVEL
            P1 | P2 | P3); it refreshes specs/[feature]/context.md (≤ 2 KB: state, FR/AC status,
            open rulings, "Read next"). Open other artifacts only as that line and the phase need
            them; cold files (archives, history.md, evidence/) only for a question that needs them;
            a CLOSED feature's folder never. Code outside Implement → BLOCK
            history ON for this feature (phase card; history-tracking.md) and history.md missing
            → create it (spec-kit/templates/history-template.md)
6. QUESTIONS        BLOCKING — ask now, WAIT: the data model · an external contract · the security
            model · a destructive operation · scope nobody asked for · deferring a HIGH or
            security objection of a devil's advocate. EVERYTHING ELSE the user would want to
            decide (behaviour, user-visible trade-offs): take the recommended option, record an
            `assumption` in decisions.md (question, taken, alternative, `Confirm at: demo |
            final-review`) and go on — it is confirmed in bulk at the [DEMO] task or in the final
            review's owner round. No human at an ASK → an `assumption`, never an invented
            "ruling"; a human answer → `ruling` quoting them. Process logistics are never asked;
            a design choice inside the plan's remit is plan.md content, not an assumption.
            A BLOCKING question holds only what depends on it: ask ONCE, record it as kind
            `ask` in decisions.md, tag the tasks that depend on it or read what it may change
            [BLOCKED: D-###]; everything else goes on. What it is about is NOT done meanwhile;
            nothing depends on it → "blocks: nothing" in the row. Answered → a `ruling` row,
            the ask's last cell "answered D-###". A rule not truthfully met → `waiver` (rigor.md).
7. STOP     finishing a step is never a reason to stop. After every commit
            mcp_spec_kit_get_next_actions → `stop`: false → do `next` (load `skill`) ·
            true → stop, report `why` and `waiting` · null → the skill's Next line. It
            overrides no BLOCK / STOP / ASK / WAIT of checks 1–6 or of the skill in hand.
            No MCP: an unblocked task, an open bug, a due review or round → go on.
```

## Commit procedure (every skill that writes artifacts)

```
1. history ON (phase card) → APPEND the history.md entry (history-tracking.md — fixed fields,
   real time, ≤ 60 words): mcp_spec_kit_append_history(feature, phase, skill, agent, artifacts,
   tests, evidence, commit, note)  |  no MCP: spec-kit/scripts/spec-kit-log.sh …
   history OFF → nothing to append (implement keeps **Implemented-by** in tasks.md instead)
2. mcp_spec_kit_history_guard(feature, phase) → ok · mcp_spec_kit_lint_artifacts → 0 errors
3. git add <scope>; git commit -m "<message from spec-kit/references/commits.md>"
   Hooks run — never --no-verify.
4. push only when spec-kit/references/commits.md § Pushing allows it: a push to a branch with an
   open pull request starts the pipeline
```
When on, `history.md` is the record that survives the squash-merge; a commit without its entry
is a gap an auditor will find. When off, the change record's timeline is built from git at close.

## No complete overwrite — every phase

Spec artifacts (`spec.md`, `plan.md`, `tasks.md`, `bugs.md`, `clarify.md`, `decisions.md`,
`acceptance.md`, `review-final.md`, close documents) are never rewritten: append sections,
insert entries, patch fields, flip status markers. Before any write, read the file. Forbidden:
copying a template over an existing file, deleting ids, reformatting, rewriting ≥ 50 % of the
lines. First creation is the only exception. Ids (`BUG-NNN`, `T###`, `BF-###`, `AC-###`, `D-###`)
are ascending and never reused.
