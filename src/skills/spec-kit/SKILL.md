---
name: spec-kit
description: Spec-Driven Development (SDD) for Hermes Agent — the overview, conventions and project layout. Load for "how does spec-kit work", "spec-kit conventions", "spec-kit help". Phase commands ('spec-kit specify|plan|tasks|implement|test|review|close [feature]', 'speckit …', "implement [feature]", "plan [feature]") load their own phase skill; routing commands (bugfix, quickfix, reopen, accept, status) load spec-kit-workflow.
version: 2.1.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec-kit, sdd, overview]
    related_skills: [spec-kit-workflow, spec-kit-constitution, spec-kit-specify, spec-kit-clarify, spec-kit-plan, spec-kit-tasks, spec-kit-review, spec-kit-implement, spec-kit-test, spec-kit-summarize, spec-kit-refresh]
---

# Spec-Driven Development (SDD)

Specifications drive code. Every phase is a one-screen skill with a full procedure under
`spec-kit/references/skills/<skill>.md`, loaded on demand. Routing (bugfix, quickfix, reopen,
accept, status) is `spec-kit-workflow`; phase skills trigger themselves.

```text
Constitution → Specify (size S/M/L, ACs, Security & Privacy) → [Clarify] → Plan → Tasks → [Review 3.5]
  → Implement (RED/GREEN + probes; test-after when Principle 1 = C) → Accept loop → Test → Final review 5.5 (+ devil's advocate)
  → Close (close.md + change-record.md, ADRs, AGENTS.md)            bugfix loop: Plan → Tasks → Implement → Accept
```

| Phase | Skill | Produces |
|-------|-------|----------|
| 0 | `spec-kit-constitution` | `specs/constitution.md` (brownfield / free-text / wizard) |
| 1 · 1.5 | `spec-kit-specify` · `spec-kit-clarify` | `spec.md` (FR, AC, Security & Privacy, size), `clarify.md`, `decisions.md` |
| 2 · 3 | `spec-kit-plan` · `spec-kit-tasks` | `plan.md` (+ research / data-model / contracts / quickstart by tier), `tasks.md` |
| 3.5 · 5.5 | `spec-kit-review` | pre-implement report (skip / lite / full by process level) · `review-final.md` — the merge gate |
| 4 | `spec-kit-implement` | code, `evidence/` (RED/GREEN/probes), one commit per phase |
| 5 | `spec-kit-test` | `bugs.md`; accept mode → `acceptance.md` rounds |
| 6 | `spec-kit-summarize` | `close.md`, **`change-record.md`**, ADRs, AGENTS.md patches |
| — | `spec-kit-refresh` | spec/plan reconciled with the code mid-stream |
| — | `spec-kit-discovery` | optional, only when `discovery_dir` is set: before an epic — a high-level design document worked out with another model as devil's advocate (D2), its risky assumptions tested by spikes (D3–D4), reconciled (D5) and handed to `spec-kit-epic` (D6); no code-level design |
| — | `spec-kit-epic` · `spec-kit-design` | optional, only when `epics_dir` / `design_dir` are set: an epic (many features, one goal — **time**) run as E1 specify → E2 plan → E3 breakdown into features → E3.5 review + devil's advocate → build → E6 close · a living module design doc (how a part works now — **space**); feature closes patch both |

**Mandatory**: constitution once per project; a size set at specify (when it is asked: `spec-kit/references/sizing.md`); the final review; the close.

## Conventions
- **Record** (`spec-kit/references/history-tracking.md`): by process level — P3 (`rigor.md`) keeps `history.md` (one fixed-field entry per phase, appended before every commit via `mcp_spec_kit_append_history` / `spec-kit/scripts/spec-kit-log.sh`, guarded by `mcp_spec_kit_history_guard`); P1 / P2 do not, and the close builds the timeline from git (`spec-kit/scripts/spec-kit-history.sh`). `**History**: on|off` in a spec overrides. Either way `change-record.md` carries the timeline that survives the squash-merge. Messages: `spec-kit/references/commits.md`.
- **Evidence** (`spec-kit/references/evidence.md`): the agent's word is never evidence; probes per seam, GREEN files every level (RED by process level; test-after: GREEN), `ci:`/`user`/`review:<other-agent>` verify.
- **Rigor** (`spec-kit/references/rigor.md`): project-wide `mvp` / `standard` / `regulated` from the constitution's Level 0 (`lean` / `strict` in older files read as mvp / regulated) — mvp: trunk, test-after when Principle 1 = C, short review; regulated: the strictest column of each table there (RED evidence by process level, another agent reviews), always with `compliance: baseline`. `ceremony = rigor × size` → process level P1 / P2 / P3 (evidence files, devil's advocate, commits, review length, history, archive); the floor never moves.
- **Size** (`spec-kit/references/sizing.md`): S / M / L — leaner workflow and shorter artifacts (S = a bugfix or small enhancement: a few-line spec, 1–2 ACs, one commit for spec+plan+tasks); evidence and the acceptance round never shrink.
- **Compliance** (`spec-kit/references/compliance.md`, opt-in `compliance: baseline`): per-feature `**Security**:` level (none skips the assessment), `[SEC]` tasks, threat model + human approver for high, security scans in the merge checklist.
- **Additive only**: no spec artifact is ever rewritten (`spec-kit/references/preflight.md`).
- **Decisions**: questions the user would want to decide → `decisions.md` (ruling quotes them; assumption otherwise); design choices stay in plan.md. A rule not truthfully met → a `waiver` row quoting the owner (`spec-kit/references/rigor.md`, Waivers).
- Templates: `spec-kit/templates/<name>-template.md`. Git: `specs/git-conventions.md` (`feat/NNN-name`, `bug/NNN-name`, reopen suffix `-bugfixing`).
- AGENTS.md carries: available skills, active spec dirs, build commands, project conventions — not routing tables or phase mechanics.
- **Scale**: a small project keeps no `design_dir` / `epics_dir` / `adr_dir` and the close has nothing to patch; a platform sets all three. Document roles: spec = one feature · epic = what and in what order · design doc = how it works now · ADR = why · AGENTS.md = where things are and what never to do.

## MCP server (optional, stateless)
`spec-kit-mcp-server/server.py` derives the phase from `specs/<feature>/` on every call and validates: `mcp_spec_kit_get_next_actions` (phase card — re-read after compaction), `mcp_spec_kit_advance_phase` (only from the owning phase skill), `mcp_spec_kit_next_id`, `mcp_spec_kit_lint_artifacts` (before every commit), `mcp_spec_kit_acceptance_freeze` / `mcp_spec_kit_acceptance_status`, `mcp_spec_kit_diff_scan`, `mcp_spec_kit_close_feature`, `mcp_spec_kit_archive_feature`, `mcp_spec_kit_timestamp`, `mcp_spec_kit_append_history`, `mcp_spec_kit_history_guard`, `mcp_spec_kit_init_feature`, `mcp_spec_kit_get_feature_state`, `mcp_spec_kit_list_features`, `mcp_spec_kit_project_status`, `mcp_spec_kit_project_set_constitution`, `mcp_spec_kit_reopen_feature`, `mcp_spec_kit_update_artifact`, `mcp_spec_kit_auto_detect_features`, `mcp_spec_kit_loop_report` (what the loop cost, per closed feature). Bugs are file-based (`bugs.md`) — no bug tools. Setup: `spec-kit-mcp-server/README.md`; enable by adding to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  spec-kit:
    command: <python-with-mcp-sdk>
    args: ["~/.hermes/skills/spec-kit/mcp-server/server.py"]
```
