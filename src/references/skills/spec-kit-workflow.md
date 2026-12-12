# spec-kit-workflow — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

Routing only — never execute a phase here. "bugfix" → the Bugfix section, not specify.

## Bootstrap and phase detection — without the MCP server
With the server the state is `get_next_actions` (and its `stop`); this
table is what it computes, for a session that has no server. Features never check the constitution again after the bootstrap.

| Artifacts | Phase |
|-----------|-------|
| spec.md | Specified (1) · clarify.md → clarified |
| plan.md | Planned (2) · tasks.md → tasked (3) · tasks with `[X]` → implementing (4) |
| every planned task done, bugs.md with open bugs (a planned task open → implement, 4) | bugfix loop (5) · only `claimed` → awaiting an oracle |
| all tasks done, ACs, no fresh PASS round | **accept due** |
| no open bug, acceptance PASS (or no ACs), no fresh READY round | **final review due** · AWAITING-OWNER → the owner's answers |
| review-final READY / READY-WITH-FOLLOWUPS, fresh | **must close** |
| `acceptance_run: after-review` (merge-checklist) | the two rows above swap: all tasks done → **final review due**; review passing, no fresh PASS round → **accept due** (one round); both fresh → **must close** |
| `review_max_rounds` reached, latest round NOT READY | **owner decision due** — ask: another fix round, defer, or accept the risk (`**Cap-decision**:`) |
| close.md / implementation-summary.md | complete · + open bugs → reopened |

Fresh = no code commit after the round — with `lanes`, as the `lanes` row of `rigor.md` defines it.

Drift: a close doc with ⚠️ / ❌ artifact rows → "run `refresh [feature]`".

## Prerequisites per skill
specify none · clarify spec · plan spec · tasks spec + plan · review (pre) spec + plan + tasks ·
review (final) every task `[X]`, no open bug, acceptance PASS · implement tasks · test spec ·
summarize tasks + fresh READY final review · refresh spec.

## Bugfix
```
bugfix [feature]:
  close doc exists and status closed → "use reopen [feature]" (close-blocked is not closed: carry on)
  an open bug with Requires Clarification = yes → spec-kit-clarify first
  AUTO-CHAIN spec-kit-plan → spec-kit-tasks → spec-kit-implement (no user choice; review on
    request) — plan is the step that writes each bug's Plan Ref; a missing one is not a precondition
  implement done, spec has ACs → accept [feature] automatically
quickfix [feature]: explicit opt-in only — plan section + task + fix in ONE commit; docs still exist
test [feature]: logs and STOPS; new bugs mid-round wait for the next round
accept [feature]: spec-kit-test accept mode → FAIL → bugfix (auto) → accept again … until PASS
  (acceptance_run: after-review — a FAIL → bugfix → the delta review → accept again)
  or a stop condition (max rounds, no progress, spec / frozen-test change, run cannot execute) → ASK
all bugs verified (oracle each) → suggest the final review, then close — never auto-close
```

## Reopen
Needs a close doc. Branch `{original_prefix}/NNN-name{reopen_suffix}` per `specs/git-conventions.md`
(default `-bugfixing`); `bugs.md` created if missing; the bugfix loop runs; the close APPENDS a
dated section. A requirement that went from ✅ to ❌ → ASK before writing.

## Guardrails
| Phase | May write | Code tools |
|-------|-----------|------------|
| Specify / Clarify | spec.md, clarify.md, decisions.md | no |
| Plan / Tasks | plan artifacts / tasks.md | no |
| Review | report · review-final.md, evidence/final-*, bugs.md entries, tasks.md: BF-### lines only (`premerge_findings: tasks`), merge-checklist.md (first use), approved spec/plan patches | runs build/test/lint only |
| Implement (incl. bugfix) | source, tasks.md `[X]`, bugs.md → claimed, evidence/ | **yes** |
| Test | bugs.md, acceptance.md, evidence/acceptance-* | no |
| Summarize / Close | close.md, change-record.md, spec/plan/data-model patches (approved), ADRs + index, AGENTS.md patches, bugs.md gap bugs (then no close.md), `adr_dir: none` in git-conventions | no |
| Refresh | spec/plan/data-model/contracts patches (per-item approval) | no |

"[feature] is done" without a close doc → BLOCK "run close [feature]".
