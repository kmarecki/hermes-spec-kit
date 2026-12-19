# Tasks: Owner waivers for lint rules

**Input**: plan.md, spec.md · **TDD**: active (Principle 1 B — Pragmatic TDD: server behaviour test-first, Markdown by `test_skills.py`)

**Format**: `- [ ] T### [TEST] [AC-###] [SEAM] Description — exact/file/path.ext` · size S: one flat list, tests first

- [ ] T001 [SEAM] Probe the two seams read-only: oesgpoint 273's D-008 row as `_decisions()` parses it, and the keys a `lint_artifacts` / `diff_scan` finding carries today — specs/004-owner-waivers/evidence/T001-probe-decisions.txt, specs/004-owner-waivers/evidence/T001-probe-findings.txt
- [ ] T002 [TEST] [AC-001] Checks named `AC-001 …`: every lint finding names its rule; regulated + `test_author: fresh` + Tests-by = implementer is an error; a `waiver` row in the brief's form (`rule: test_author · AC-001`, `user (…): "…"`) makes it a warning "waived by D-###" with `waived_by` and the regulated lint clean; `agent:` source or no quote → still an error; a waiver for duplicate ids lifts nothing; another feature keeps the error; `_rule_waivers` warns on an invalid / unknown / non-waivable row — spec-kit-mcp-server/test_units.py
- [ ] T003 [TEST] [AC-001] Checks named `AC-001 …` over stdio: `diff_scan` under rigor regulated — a `missed-trigger` waiver makes it a warning, a `private-key` waiver does not — spec-kit-mcp-server/test_workflow.py
- [ ] T004 [TEST] [AC-002] Checks named `AC-002 …` over stdio: a regulated feature passing the gate but for the waived test_author error closes; `facts.waivers` and `facts_md` name D-###, the rule, the subject and the words; the drafted change record has a **Waivers** row — spec-kit-mcp-server/test_workflow.py
- [ ] T005 [SEAM] Parse waiver rows and apply them (`_waivers`, `_apply_waivers`, subject rule D-005) — spec-kit-mcp-server/speckit/artifacts.py
- [ ] T006 Rule ids stamped by `run_lint`, waivers applied, `waivable: False` on the record-integrity findings, the non-waivable rule set, `_rule_waivers` in `RULES` — spec-kit-mcp-server/speckit/lint.py
- [ ] T007 `CHECK_IDS`, `NOT_WAIVABLE`, waivers applied in `run_scan` — spec-kit-mcp-server/speckit/scan.py
- [ ] T008 `waivers` in `_facts`, the `- Waivers:` line of `_facts_md`, the **Waivers** row of `_change_record_md`; tool docstrings name the new fields — spec-kit-mcp-server/speckit/review.py, spec-kit-mcp-server/server.py
- [ ] T009 The `waiver` kind and its example row; where a waiver sits beside "a lint error blocks the close"; the kind in the question rules; a waiver is a ruling, not evidence — src/templates/decisions-template.md, src/references/rigor.md, src/references/preflight.md, src/references/evidence.md
- [ ] T010 Documents the change makes wrong (P5): decisions kinds, lint/diff_scan output, `close_feature` facts — AGENTS.md, README.md, user-guide.md, CHANGELOG.md, spec-kit-mcp-server/README.md, src/skills/spec-kit/SKILL.md
- [ ] T011 Reinstall both editions and check parity (P4); run the three suites, save the GREEN summary — scripts/install.sh, scripts/install-claude.sh, specs/004-owner-waivers/evidence/green-suites.txt

## Dependencies & Execution Order

- T001 before T002–T004 (the fixture row takes the probed shape); T002–T004 RED before T005–T008.
- T005 before T006 and T007; T008 after T006. T009–T010 any time after T006; T011 last.
- Design docs (`docs/design/integrity.md`, `artifacts.md`, `workflow-state.md`, `process-rules.md`) are patched by the close (`**Modules**:`).
