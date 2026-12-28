#!/usr/bin/env python3
"""Unit tests of the speckit package — the logic behind the MCP tools, imported directly.

No server process and no mcp SDK: these run in well under a second with the system Python and
pin the pure parts (globs, the settings parser, digests, artifact parsers, the rule registries).
Behaviour through the tools is covered by test_workflow.py.

Run:  python3 spec-kit-mcp-server/test_units.py
"""

import ast, os, re, sys, tempfile
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from speckit import artifacts, epics, freeze, gitstate, lint, review, scan, settings  # noqa: E402

failures = 0


def check(label, ok, detail=""):
    global failures
    print(f"  {'✓' if ok else '✗'} {label}" + ("" if ok else f"  {detail}"))
    failures += 0 if ok else 1


@contextmanager
def project(files=None):
    """A temporary project root as the working directory (the package reads specs/ relative to it)."""
    old = os.getcwd()
    with tempfile.TemporaryDirectory(prefix="spec-kit-unit-") as root:
        os.chdir(root)
        try:
            for path, text in (files or {}).items():
                p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
            yield Path(root)
        finally:
            os.chdir(old)


def test_package_shape():
    print("\n═══ package: layering, no mcp import, registries ═══")
    graph, imports_mcp = {}, []
    for f in sorted((HERE / "speckit").glob("*.py")):
        tree = ast.parse(f.read_text())
        deps = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.level == 1:
                deps.add(n.module)
            if isinstance(n, (ast.Import, ast.ImportFrom)) and "mcp" in (getattr(n, "module", "") or "") + "".join(a.name for a in n.names):
                imports_mcp.append(f.name)
        graph[f.stem] = deps
    check("no speckit module imports the mcp SDK (the tools file alone does)", not imports_mcp, str(imports_mcp))

    def cycle(m, stack):
        if m in stack:
            return stack[stack.index(m):] + [m]
        return next((c for d in graph.get(m, ()) if (c := cycle(d, stack + [m]))), None)
    check("module imports are acyclic", not any(cycle(m, []) for m in graph), str(next((cycle(m, []) for m in graph if cycle(m, [])), "")))
    check("core depends on nothing; settings and artifacts only on core", graph["core"] == set() and graph["settings"] <= {"core"} and graph["artifacts"] <= {"core"}, str(graph))
    check("lint rules and scan checks are registries of distinct functions", len(set(lint.RULES)) == len(lint.RULES) >= 20 and len(set(scan.CHECKS)) == len(scan.CHECKS) >= 6)
    check("every rule and check documents what it checks", all(r.__doc__ for r in lint.RULES + scan.CHECKS))
    tools = (HERE / "server.py").read_text()
    check("the tools file holds no rule: it calls run_lint / run_scan / project_report", all(c in tools for c in ("run_lint(", "run_scan(", "project_report(")) and "findings.append" not in tools)


def test_globs():
    print("\n═══ path globs ═══")
    cases = [
        ("src/api/**", "src/api/a/b.py", True), ("src/api/**", "src/apix/b.py", False),
        ("src/api", "src/api/deep/b.py", True), ("src/api", "src/api.py", False),
        ("src/api/", "src/api/b.py", True), (".github/**", ".github/workflows/ci.yml", True),
        ("./web/**", "web/app.ts", True), ("*.cs", "tools/gen/Model.cs", True), ("*.cs", "Model.cs", True),
        ("*.cs", "Model.css", False), ("**/Policies/**", "src/a/Policies/P.cs", True), ("**/Policies/**", "Policies/P.cs", True),
        ("web/src/*.ts", "web/src/a.ts", True), ("web/src/*.ts", "web/src/x/a.ts", False), ("db/migrations/00?.sql", "db/migrations/004.sql", True),
        ("Dockerfile", "Dockerfile", True), ("Dockerfile", "docker/Dockerfile", True),
    ]
    bad = [(g, p) for g, p, want in cases if bool(gitstate._glob_re(g).match(p)) != want]
    check(f"{len(cases)} glob cases", not bad, str(bad))
    check("_matching keeps the order of the paths", gitstate._matching(["b/x.py", "a/y.py", "c.md"], ["a/**", "b/**"]) == ["b/x.py", "a/y.py"])
    docs = ["README.md", "docs/guide/x.png", "LICENSE", "doc/a.rst"]
    code = ["src/a.py", "Dockerfile", "docsite/app.ts", "a.mdx.py", "notes.txt"]
    check("doc paths are recognised, code is not", all(gitstate._DOC_PATH_RE.search(p) for p in docs) and not any(gitstate._DOC_PATH_RE.search(p) for p in code))


def test_settings_parser():
    print("\n═══ merge-checklist / git-conventions parser ═══")
    mc = """# Merge Checklist
```
build: make            # the build
review_run:    ci
test_freeze: [hash | diff | off]
# acceptance_run: after-review
acceptance_e2e: npx playwright test {specs}
lanes:                 # name: globs → command
  api:  src/api/**, tests/api/**  →  make test-api   # fast
  web:  web/**  ->  npm test
  - broken line
trigger_paths:
  security: src/auth/**
  colour: x/**
review_max_rounds: 0
```
"""
    with project({"specs/merge-checklist.md": mc, "specs/git-conventions.md": "rigor: strict\nci_before_pr: required\nacceptance_run: after-review\n"}):
        values, blocks = settings._checklist()
        check("values: comment after the value dropped, a key with a digit read", values["build"] == "make" and values["acceptance_e2e"] == "npx playwright test {specs}")
        check("a placeholder and a commented key are absent", "test_freeze" not in values and "acceptance_run" not in values)
        k = settings._keys()
        check("lanes block: a comment after the colon opens it; → and -> both split paths from the command",
              k["lanes"] == {"api": {"paths": ["src/api/**", "tests/api/**"], "command": "make test-api"}, "web": {"paths": ["web/**"], "command": "npm test"}}, str(k["lanes"]))
        check("an unreadable entry and an unknown trigger kind are reported, the rest is kept",
              k["trigger_paths"] == {"security": ["src/auth/**"]} and any("broken line" in b for b in k["invalid"]) and any("colour" in b for b in k["invalid"]), str(k["invalid"]))
        check("a number below 1 is invalid and reads as absent", k["review_max_rounds"] is None and any(b.startswith("review_max_rounds") for b in k["invalid"]))
        check("a key written in the other file is reported and not applied", k["acceptance_run"] == "before-review" and any("acceptance_run" in b and "merge-checklist" in b for b in k["invalid"]))
        check("set lists only what was read", sorted(k["set"]) == ["ci_before_pr", "lanes", "trigger_paths"], str(k["set"]))
        check("rigor alias and forced compliance", settings._project_rigor() == "regulated" and settings._compliance() == "baseline")
    with project():
        k = settings._keys()
        check("no files: every key at its absent value", k["set"] == [] and k["invalid"] == [] and all(k[key] == spec[2] for key, spec in settings.KEY_SPECS.items()))
    check("every profile template uses only known keys and allowed values",
          all(key in settings.KEY_SPECS and (settings.KEY_SPECS[key][1] is int or v in settings.KEY_SPECS[key][1])
              for tmpl in settings.PROFILE_TEMPLATE.values() for key, v in tmpl.items()))


def test_freeze_digest():
    print("\n═══ acceptance-test digest ═══")
    with project({"t.py": "def test_a():\n    if x:\n        assert f(1) == 2\n"}):
        base = freeze._ws_sha("t.py")
        Path("t.py").write_text("def test_a():   \r\n\r\n    if x:\n        assert f(1)   ==   2\n\n")
        check("spacing, blank lines and line ends do not change it", freeze._ws_sha("t.py") == base)
        Path("t.py").write_text("def test_a():\n    if x:\n    assert f(1) == 2\n")
        check("indentation does", freeze._ws_sha("t.py") != base)
        Path("t.py").write_text("def test_a():\n\tif x:\n\t\tassert f(1) == 2\n")
        check("a tab reads as four spaces", freeze._ws_sha("t.py") == base)
        Path("t.py").write_text("def test_a():\n    if x:\n        assert f(1) == 3\n")
        check("a changed token does", freeze._ws_sha("t.py") != base)
        check("a byte digest and a ws: digest are each compared in their own kind", freeze._digest_matches("t.py", freeze._sha("t.py")) and not freeze._digest_matches("t.py", "ws:" + base))


def test_artifact_parsers():
    print("\n═══ artifact parsers ═══")
    bugs = artifacts._parse_bugs("# Bugs\n\n### BUG-001: a\n- **Status**: resolved\n\n### BUG-002: b\n**Status**: verified\n**Verified-by**: ci:9\n\n---\n\n## Summary\n| BUG-001 | x |\n")
    check("bugs: legacy status mapped, Verified-by read, the summary is not part of an entry",
          [(b["id"], b["status"], b["verified_by"]) for b in bugs] == [("BUG-001", "claimed", ""), ("BUG-002", "verified", "ci:9")], str(bugs))
    tasks = artifacts._parse_tasks("- [x] T001 a\n- T002 [ ] b\n- [X] BF-003 c\n- T004 no box\n")
    check("tasks: both checkbox positions, BF kind, a line without a box is not a task",
          [(t["id"], t["done"], t["kind"]) for t in tasks] == [("T001", True, "T"), ("T002", False, "T"), ("BF-003", True, "BF")], str(tasks))
    head = "| ID | Date | Kind | Phase | Question | Taken | Alt | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n"
    with project({"specs/f/decisions.md": head + "| D-001 | d | assumption | P2 | q | a | b | agent | demo |\n| D-002 | d | assumption | P2 | q | a | b | agent | Final-review |\n"
                  "| D-003 | d | assumption | P2 | q | a | b | agent | confirmed 2026-12-08 — user: \"ok\" |\n| D-004 | d | ruling | P1 | q | a | — | user | — |\n| D-005 | d | assumption | P2 | q | a | b | agent | |\n"}):
        fd = Path("specs/f")
        rows, has = artifacts._decisions(fd)
        check("decisions: rows keyed by header, the Confirm at column detected", has and len(rows) == 5 and rows[0]["confirm at"] == "demo")
        check("assumptions sorted by checkpoint; confirmed ones and rulings are settled", artifacts._assumptions(fd) == {"demo": ["D-001"], "final-review": ["D-002"], "unset": ["D-005"]}, str(artifacts._assumptions(fd)))
    with project({"specs/f/spec.md": "- **AC-001** (FR-001, FR-002) Given a — Verify: e2e (needs login)\n- **AC-002** (FR-001) x — Verify: `unit`\n- **AC-003** y\n"}):
        acs = artifacts._parse_acs(Path("specs/f"))
        check("ACs: level, reason, FRs; a missing Verify is None", [(a["id"], a["level"], a["reason"]) for a in acs] == [("AC-001", "e2e", "needs login"), ("AC-002", "unit", ""), ("AC-003", None, "")] and acs[0]["frs"] == ["FR-001", "FR-002"], str(acs))


def test_review_rounds():
    print("\n═══ review rounds: the cap's count, the facts ═══")
    rnd = lambda n, v, c, label="review:codex · model: m-1": f"\n## Round {n} — 2026-12-08 — {label}\n\n**Verdict**: {v}\n**Reviewed-commit**: {c}\n"
    with project({"specs/f/review-final.md": "# R\n" + rnd(1, "NOT READY", "aaa1111") + rnd(2, "AWAITING-OWNER", "bbb2222") + rnd(3, "READY", "bbb2222")}):
        fd = Path("specs/f")
        check("a specs-only round (same commit) is not a code round", review._code_rounds(fd) == 2)
        Path("specs/f/review-archive.md").write_text("# A\n" + rnd(1, "NOT READY", "aaa1111"))
        Path("specs/f/review-final.md").write_text("# R\n" + rnd(2, "READY", "bbb2222") + rnd(3, "NOT READY", "ccc3333") + rnd(4, "READY", "ddd4444"))
        check("open feature: the archive counts too", review._code_rounds(fd) == 4)
        Path("specs/f/close.md").write_text("# Close\n")
        check("after a close only the rounds of the current cycle count", review._code_rounds(fd) == 2)
        facts = review._round_facts(fd)
        check("round facts: number, reviewer, model, verdict, commit — archive first", [(r["round"], r["verdict"]) for r in facts] == [(1, "NOT READY"), (2, "READY"), (3, "NOT READY"), (4, "READY")] and facts[0]["reviewer"] == "review:codex" and facts[0]["model"] == "m-1")
    md = review._facts_md({"ci": [], "implemented_by": ["claude"], "rounds": [], "bugs_verified_by": {}, "claimed_unverified": [], "follow_ups": [], "unconfirmed_assumptions": [], "health": 100})
    check("the facts block says 'none' rather than leaving a line out", md.count("\n- ") == 7 and "none cited" in md and "- Waivers: none" in md and "Health" not in md, md)


def test_epic_files():
    print("\n═══ epic files ═══")
    feats = "# F\n\n## Follow-ups\n\n| ID | From feature | Finding | Target |\n|---|---|---|---|\n| FU-001 | 010-a | Q2 | |\n| FU-002 | 010-a | Q3 | row 4 |\n| FU-003 | 011-b | Q1 | [row # / dropped — …] |\n\n## EAC coverage\n| FU-009 | x | y | |\n"
    with project({"e/features.md": feats}):
        rows = epics._epic_followups("e/features.md")
        check("follow-ups: only the section's rows; open until a target is written (a placeholder is not one)", [(r["id"], r["open"]) for r in rows] == [("FU-001", True), ("FU-002", False), ("FU-003", True)], str(rows))
    with project({"specs/git-conventions.md": "epics_dir: ep\n", "ep/010-x/epic.md": "**Feature defaults**: size ≤ M · security >= low · history: on\n", "specs/f/spec.md": "**Epic**: 010-x\n"}):
        check("feature defaults: any subset, ≤ / <= and ≥ / >=", epics._epic_defaults(Path("specs/f")) == {"size": "M", "security": "low", "history": "on"})


def test_fail_closed_parsing():
    print("\n═══ header keys and settings fail closed ═══")
    from speckit import core
    with project({"specs/git-conventions.md": "adr_dir:\nrigor: regulated\n"}):
        check("an empty key above does not swallow `rigor:`", settings._project_rigor() == "regulated", str(settings._conventions()))
    with project({"specs/git-conventions.md": 'rigor: "regulated"\n'}):
        check("a quoted rigor value is read", settings._project_rigor() == "regulated")
    with project({"specs/git-conventions.md": "rigor: regulated\n", "specs/f/spec.md": "**Size:** L\n**Security:** high\n"}):
        fd = Path("specs/f")
        check("`**Size:** L` (colon inside the bold) is read", settings._parse_size(fd) == "L")
        check("`**Security:** high` is read", settings._security_of(fd) == "high")
    with project({"specs/git-conventions.md": "rigor: regulated\n", "specs/f/spec.md": "**Size**: [S | M | L]\n**Security**: [none | low | medium | high — reason]\n"}):
        fd = Path("specs/f")
        check("an unfilled template Size line is absent, not S", settings._parse_size(fd) is None)
        check("an unfilled template Security line is missing, not none", settings._security_of(fd) == "missing")
    for bad in ("**Approved-by**:\n\nlater text", "**Approved-by**: <human> — \"<quoted words>\"", "**Approved-by**: n/a", "**Approved-by**: TBD"):
        check(f"approval refused: {bad.splitlines()[0]!r}", not core._APPROVED_BY_RE.search(bad))
    check("approval accepted: a name and quoted words", bool(core._APPROVED_BY_RE.search('**Approved-by**: Ana — "ship it"')))
    check("an empty Cap-decision is not a decision", not review._CAP_DECISION_RE.search("**Cap-decision**:\n\nmore"))
    check("the template's verdict line is not a verdict", not core._VERDICT_RE.search("**Verdict**: READY | READY-WITH-FOLLOWUPS | NOT READY"))
    check("a real verdict still reads", core._VERDICT_RE.search("**Verdict**: READY").group(1) == "READY")
    check("finding rows: bold and mixed-case severities are findings", len(core._FINDING_ROW_RE.findall("| Q1 | **CRITICAL** | x |\n| Q2 | High | y |\n")) == 2)
    check("the bare word 'user' is not an oracle", not core._ORACLE_RE.search("No user-visible change."))
    check("a quoted user confirmation is an oracle", bool(core._ORACLE_RE.search('user: "works for me"')))


def test_rigor_cannot_be_lowered_silently():
    print("\n═══ a spec cannot lower the project's rigor without a ruling ═══")
    conv = {"specs/git-conventions.md": "rigor: regulated\n"}
    with project({**conv, "specs/f/spec.md": "**Rigor**: mvp\n**Size**: S\n"}):
        fd = Path("specs/f")
        check("no ruling → the project's rigor stands", settings._rigor(fd)[0] == "regulated", str(settings._rigor(fd)))
        check("…and so does the process level", settings._process(fd) == 2)
        Path("specs/f/decisions.md").write_text("| D-001 | d | assumption | P1 | a rigorous approach | x | y | agent | |\n")
        check("an assumption that mentions the word does not lower it", settings._rigor(fd)[0] == "regulated")
        Path("specs/f/decisions.md").write_text('| D-001 | d | ruling | P1 | Rigor for this spike | mvp | regulated | user: "prototype only" | — |\n')
        check("a ruling row naming Rigor lowers it", settings._rigor(fd)[0] == "mvp")
    with project({"specs/git-conventions.md": "rigor: mvp\n", "specs/f/spec.md": "**Rigor**: regulated\n"}):
        check("raising needs no ruling", settings._rigor(Path("specs/f"))[0] == "regulated")
    with project({**conv, "specs/f/spec.md": "# Spec\n\n## Notes\n```\n**Rigor**: mvp\n```\n"}):
        check("a Rigor line below the header block is not an override", settings._rigor(Path("specs/f"))[1] != "spec override")


def test_close_gate():
    print("\n═══ the close gate: tasks, bugs, change record ═══")
    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n"
    base = {"specs/git-conventions.md": "rigor: regulated\n", "specs/f/spec.md": "**Size**: S\n**Security**: none\n", "specs/f/review-final.md": rnd}
    with project({**base, "specs/f/tasks.md": "- [x] T001 a\n- [ ] T002 b\n- [ ] BF-001 fix\n"}):
        probs, _ = review._gate_problems(Path("specs/f"))
        check("open tasks block the close", any("T002" in p and "BF-001" in p for p in probs), str(probs))
    with project({**base, "specs/f/tasks.md": "- [x] T001 a\n", "specs/f/bugs.md": "### BUG-001: a\n**Status**: in progress\n\n### BUG-002: b\n**Status**: `open`\n\n### BUG-003: c\n**Status**: verified\n**Verified-by**: user\n"}):
        probs, _ = review._gate_problems(Path("specs/f"))
        check("a bug whose status is not a closed one blocks", any("BUG-001" in p for p in probs) and any("BUG-002" in p for p in probs) and not any("BUG-003" in p for p in probs), str(probs))
    with project({**base, "specs/f/tasks.md": "- [x] T001 a\n", "specs/f/close.md": "## Architecture Decisions\nnone\n"}):
        probs = review._close_doc_problems(Path("specs/f"))
        check("rigor regulated: change record required at size S", any("change-record.md" in p for p in probs), str(probs))


def test_phase_holds_with_bugs():
    """Feature 001: a bugs.md logged during implement does not end the implement phase."""
    from speckit import state
    print("\n═══ phase 4 holds while a planned task is open ═══")
    bug = "# Bugs\n\n### BUG-001: met on the way\n- **Status**: open\n"
    base = {"specs/f/spec.md": "# S\n**Size**: M\n", "specs/f/plan.md": "# P\n"}
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 b — b.py\n", "specs/f/bugs.md": bug}):
        s = state._derive("f")
        check("AC-001 an open planned task and a bugs.md → phase 4", s["current_phase"] == 4 and s["status"] == "active", str(s["current_phase"]))
        ok, why = state._validate_phase(s, 5)
        check("AC-001 the advance to 5 is refused and names the open task", not ok and "T002" in why and "T001" not in why, str(why))
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 b — b.py\n- [ ] BF-001 fix — c.py\n", "specs/f/bugs.md": bug}):
        ok, why = state._validate_phase(state._derive("f"), 5)
        check("AC-001 an open bugfix task is not what holds the phase", not ok and "T002" in why and "BF-001" not in why, str(why))
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [X] T002 b — b.py\n- [ ] BF-001 fix — c.py\n", "specs/f/bugs.md": bug}):
        s = state._derive("f")
        check("AC-002 planned tasks done, an open bug and an open bugfix task → phase 5", s["current_phase"] == 5 and s["status"] == "active", str(s["current_phase"]))
        check("AC-002 the advance to 5 passes for it", state._validate_phase(s, 5)[0])
    with project({**base, "specs/f/tasks.md": "# T\n", "specs/f/bugs.md": bug}):
        check("AC-002 a tasks.md with no task and a bugs.md → phase 5, as before", state._derive("f")["current_phase"] == 5)
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 b — b.py\n"}):
        s = state._derive("f")
        check("without a bugs.md nothing changes: phase 4, the advance refused", s["current_phase"] == 4 and not state._validate_phase(s, 5)[0])


def test_blocked_and_stop():
    """Feature 002: blocked tasks, open questions, the stop answer."""
    print("\n═══ blocked tasks, open questions, the stop answer ═══")
    from speckit import artifacts, lint, review, state
    spec = "# S\n**Size**: M\n\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: command\n- **AC-002** (FR-001) Given a, When b, Then c — Verify: manual (a person judges the wording)\n\n- **FR-001**: x\n"
    base = {"specs/f/spec.md": spec, "specs/f/plan.md": "# P\n", "specs/merge-checklist.md": "test_freeze: off\n"}
    dec = "# D\n\n| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|----|---|---|---|---|---|---|---|---|\n"
    ask = "| D-002 | t | ask | Phase 4 | drop the seeded row? | waiting | — | agent:claude | — |\n"
    bug = "# Bugs\n\n### BUG-003: grid\n- **Status**: {}\n"

    def lints(files):
        with project(files):
            return [(f["severity"], f["msg"]) for f in lint.run_lint("f", state._derive("f"))]

    def has(found, sev, word):
        return any(s == sev and word in m for s, m in found)

    # ── AC-001: the tag is read, counted, listed, shown ─────────────────────────────────────
    t = artifacts._parse_tasks("- [ ] T001 [BLOCKED: BUG-003] a — a.py\n- [X] T002 [BLOCKED: env] b — b.py\n- [ ] T003 describe `[BLOCKED: env]` — c.md\n- [ ] T004 [TEST] [BLOCKED:D-2] d — d.py\n- [ ] T005 [BLOCKED: env] [BLOCKED: D-002] e — e.py\n")
    check("AC-001 the tag is parsed from an open task", [x.get("blocked") for x in t] == ["BUG-003", None, None, "D-2", "env"], str([x.get("blocked") for x in t]))
    check("AC-001 a done task is not blocked, and a tag quoted in backticks is not a tag", t[1].get("blocked") is None and t[2].get("blocked") is None)
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: BUG-003] b — b.py\n- [ ] T003 c — c.py\n", "specs/f/bugs.md": bug.format("open")}):
        s = state._derive("f")
        check("AC-001 the state counts the blocked task and lists what it waits on", s["open_tasks"] == {"ready": ["T003"], "blocked": ["T002"]} and {"task": "T002", "on": "BUG-003", "settled": False} in s["waiting"], str((s.get("open_tasks"), s.get("waiting"))))
        card = state._phase_card(s).splitlines()
        check("AC-001 the card's task line says how many are blocked and keeps its place", len(card) == 10 and card[4].startswith("tasks: 1/3 done (0 BF) · 1 blocked · implemented by"), card[4] if len(card) > 4 else str(card))
        check("AC-001 context.md says what is waited on", "waiting: T002 on BUG-003" in state._context_md(Path("specs/f"), s))
        probs, _ = review._gate_problems(Path("specs/f"))
        check("AC-001 the gate's message names what a blocked task waits on", any("T002 (blocked on BUG-003)" in p and "dropped" in p for p in probs), str(probs))
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 b — b.py\n"}):
        s = state._derive("f")
        check("AC-001 without a tag the card and the lists are as before", s["open_tasks"] == {"ready": ["T002"], "blocked": []} and s["waiting"] == [] and "blocked" not in state._phase_card(s).splitlines()[4])

    # ── AC-002: lint ────────────────────────────────────────────────────────────────────────
    tasks1 = "# T\n- [X] T001 a — a.py\n- [ ] T002 {} b — b.py\n"
    f = lints({**base, "specs/f/tasks.md": tasks1.format("[BLOCKED: BUG-009]"), "specs/f/bugs.md": bug.format("open")})
    check("AC-002 a reference to a bug that does not exist is an error", has(f, "error", "T002") and has(f, "error", "BUG-009"), str(f))
    f = lints({**base, "specs/f/tasks.md": tasks1.format("[BLOCKED: D-007]"), "specs/f/decisions.md": dec + ask})
    check("AC-002 a reference to a decisions row that does not exist is an error", has(f, "error", "D-007"), str(f))
    for bad in ("[BLOCKED: stack down]", "[blocked: env]", "[BLOCKED env]", "[BLOCKED: env] [BLOCKED: BUG-003]"):
        f = lints({**base, "specs/f/tasks.md": tasks1.format(bad), "specs/f/bugs.md": bug.format("open")})
        check(f"AC-002 a malformed tag is an error: {bad}", has(f, "error", "T002") and has(f, "error", "BLOCKED"), str(f))
    f = lints({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] [BLOCKED: env] T002 b — b.py\n  continues [BLOCKED: env]\n"})
    check("AC-002 a tag on a line that is not read as a task is an error", sum(s == "error" and "not read as a task" in m for s, m in f) == 2, str(f))
    f = lints({**base, "specs/f/tasks.md": "# T\n- [X] T001 [BLOCKED: env] a — a.py\n- [ ] T002 b — b.py\n"})
    check("AC-002 the tag left on a done task is a warning", has(f, "warning", "T001") and not has(f, "error", "T001"), str(f))
    f = lints({**base, "specs/f/tasks.md": tasks1.format("[BLOCKED: BUG-003]"), "specs/f/bugs.md": bug.format("claimed") + "- **Evidence**: output:evidence/x.txt\n"})
    check("AC-002 a reference to a bug that is no longer open is a warning", has(f, "warning", "settled") and not has(f, "error", "T002"), str(f))
    f = lints({**base, "specs/f/tasks.md": tasks1.format("[BLOCKED: BUG-3]"), "specs/f/bugs-archive.md": bug.format("verified") + "- **Verified-by**: user\n"})
    check("AC-002 a bug only in the archive is settled, and ids compare by number", has(f, "warning", "settled") and not has(f, "error", "T002"), str(f))
    f = lints({**base, "specs/f/tasks.md": tasks1.format("[BLOCKED: env]")})
    check("AC-002 env without the saved output of the readiness check is a warning", has(f, "warning", "T002-env.txt"), str(f))
    f = lints({**base, "specs/f/tasks.md": tasks1.format("[BLOCKED: env]"), "specs/f/evidence/T002-env.txt": "RESULT: FAIL\n"})
    check("AC-002 env with its evidence file, and a tag quoted in backticks, lint clean", not [m for s, m in f if "BLOCKED" in m or "T002" in m], str(f))
    f = lints({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 write `[BLOCKED: <ref>]` into the template — b.md\n"})
    check("AC-002 a task that only quotes the tag is not linted as blocked", not [m for s, m in f if "BLOCKED" in m], str(f))

    # ── AC-003: the stop answer in phase 4 ──────────────────────────────────────────────────
    def stop(files):
        with project(files):
            s = state._derive("f")
            return state._stop_answer(s), s

    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [ ] T001 a — a.py\n- [ ] T002 b — b.py\n"})
    check("AC-003 no task done yet: no answer", a is None, str(a))
    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] b — b.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": dec + ask})
    check("AC-003 an unblocked task open: go on, implement it, the blocked one left out", a and a["stop"] is False and a["skill"] == "spec-kit-implement" and a["tasks"] == ["T003"], str(a))
    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] b — b.py\n- [ ] T003 [BLOCKED: env] c — c.py\n", "specs/f/decisions.md": dec + ask})
    check("AC-003 every open task waits on a question or the environment: stop, each with its reason", a and a["stop"] is True and "T002" in a["why"] and "D-002" in a["why"] and "T003" in a["why"] and "env" in a["why"], str(a))
    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: BUG-003] b — b.py\n", "specs/f/bugs.md": bug.format("open")})
    check("AC-003 blocked on an open bug: go on with the bugfix chain, never stop", a and a["stop"] is False and "bugfix" in a["next"] and a["skill"] == "spec-kit-workflow", str(a))
    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: BUG-003] b — b.py\n", "specs/f/bugs.md": bug.format("claimed")})
    check("AC-003 blocked on a bug already fixed: go on, take the task up", a and a["stop"] is False and a["skill"] == "spec-kit-implement" and a["tasks"] == ["T002"] and "tag" in a["next"], str(a))
    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] b — b.py\n", "specs/f/decisions.md": dec + ask.replace("| — |\n", "| answered D-003 |\n") + "| D-003 | t | ruling | Phase 4 | drop it? | yes | — | user: \"yes\" | — |\n"})
    check("AC-003 blocked on an answered question: go on, take the task up", a and a["stop"] is False and a["tasks"] == ["T002"], str(a))
    a, _ = stop({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 b — b.py\n- [ ] T003 [BLOCKED: BUG-003] c — c.py\n", "specs/f/bugs.md": bug.format("open")})
    check("AC-003 planned tasks come before the bugfix chain", a and a["stop"] is False and a["skill"] == "spec-kit-implement" and a["tasks"] == ["T002"], str(a))

    ask_bug = "| D-002 | t | ask | Phase 4 | BUG-003 is in the shared grid: fix it here, or elsewhere? | waiting | — | agent:claude | — |\n"
    held = {**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] b — b.py\n", "specs/f/bugs.md": bug.format("open"), "specs/f/decisions.md": dec + ask_bug}
    a, s_ = stop(held)
    check("AC-003 a bug an open question names is not for the bugfix chain: stop, task and bug listed", a and a["stop"] is True and "T002 on D-002" in a["why"] and "BUG-003" in a["why"] and s_["held_bugs"] == ["BUG-003"], str(a))
    a, _ = stop({**held, "specs/f/bugs.md": bug.format("open") + "\n### BUG-004: other\n- **Status**: open\n"})
    check("AC-003 … while another open bug still goes to the bugfix chain", a and a["stop"] is False and "bugfix" in a["next"] and "1 open bug" in a["next"], str(a))
    a, _ = stop({**held, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [X] T002 b — b.py\n"})
    check("AC-003 … and a held bug alone, every task done, is still a stop", a and a["stop"] is True and "BUG-003" in a["why"], str(a))
    a, _ = stop({**held, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [X] T002 b — b.py\n", "specs/f/decisions.md": dec + ask_bug.replace("| — |\n", "| answered D-003 |\n") + "| D-003 | t | ruling | Phase 4 | here? | here | — | user: \"fix it here\" | — |\n"})
    check("AC-003 the question answered: the bug goes to the bugfix chain", a and a["stop"] is False and "bugfix" in a["next"], str(a))

    # ── AC-004: the open question ───────────────────────────────────────────────────────────
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] b — b.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": dec + ask}):
        s = state._derive("f")
        check("AC-004 an open question is listed with the tasks blocked on it", {"ask": "D-002", "tasks": ["T002"]} in s["waiting"], str(s["waiting"]))
        check("AC-004 … and is not warned about", not [m for f_ in lint.run_lint("f", s) if "D-002" in (m := f_["msg"])])
    f = lints({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": dec + ask})
    check("AC-004 an open question no task is blocked on is a warning", has(f, "warning", "D-002"), str(f))
    f = lints({**base, "specs/git-conventions.md": "rigor: regulated\n", "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": dec + ask})
    check("AC-004 … an error under rigor regulated", has(f, "error", "D-002"), str([x for x in f if "D-002" in x[1]]))
    f = lints({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": dec + ask.replace("| waiting |", "| waiting — blocks: nothing, only the tail's rebase |")})
    check("AC-004 … unless the row says it blocks nothing", not [m for s_, m in f if "D-002" in m], str(f))
    for answered in ("answered D-003", "`Answered` D-003 — user: \"yes\""):
        with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": dec + ask.upper().replace("| — |\n", f"| {answered} |\n") + "| D-003 | t | ruling | Phase 4 | drop it? | yes | — | user: \"yes\" | — |\n"}):
            s = state._derive("f")
            check(f"AC-004 an answered question is neither listed nor warned about ({answered[:10]})", not [w for w in s["waiting"] if w.get("ask")] and not [m for f_ in lint.run_lint("f", s) if "D-002" in (m := f_["msg"])], str(s["waiting"]))
    short = "# D\n\n| ID | Date | Kind | Phase | Question | Taken | Alternative | Source |\n|---|---|---|---|---|---|---|---|\n| D-002 | t | ask | Phase 4 | drop? | waiting | — | answered D-003 |\n| D-003 | t | ruling | Phase 4 | drop? | yes | — | user: \"yes\" |\n"
    with project({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T003 c — c.py\n", "specs/f/decisions.md": short}):
        check("AC-004 a table without the Confirm-at column still closes a question (the last cell)", not [w for w in state._derive("f")["waiting"] if w.get("ask")])
    for word in ("answered", "answered — see chat", "answered D-099", "answered D-004"):
        files = {**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] b — b.py\n", "specs/f/decisions.md": dec + ask.replace("| — |\n", f"| {word} |\n") + "| D-004 | t | assumption | Phase 4 | q | t | a | agent:claude | final-review |\n"}
        with project(files):
            s = state._derive("f")
            f = [(x["severity"], x["msg"]) for x in lint.run_lint("f", s)]
            check(f"AC-004 '{word}' without a ruling row closes nothing: the task stays blocked, lint says why", s["open_tasks"]["blocked"] == ["T002"] and has(f, "warning", "names no `ruling` row"), str((s["open_tasks"], f)))
    f = lints({**base, "specs/f/tasks.md": "# T\n- [X] T001 a — a.py\n- [ ] T002 [BLOCKED: D-002] c — c.py\n", "specs/f/decisions.md": dec + "| D-002 | t | ask | Phase 4 | a | b or c | waiting | — | agent:claude | — |\n"})
    check("AC-004 an ask row with more cells than the header is a warning", has(f, "warning", "cells"), str(f))

    # ── AC-005: the stop answer in phase 5 ──────────────────────────────────────────────────
    done = "# T\n- [X] T001 a — a.py\n- [X] T002 b — b.py\n"
    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: {}\n**Reviewed-commit**: abc1234\n"
    acc = "# A\n\n## Round 1 — d\n\n**Result**: PASS\n**Commit**: abc1234\n\n| AC | FRs | Level | Outcome | Test | Evidence |\n|---|---|---|---|---|---|\n| AC-001 | FR-001 | command | ✅ pass | x | — |\n"
    after = {**base, "specs/merge-checklist.md": "test_freeze: off\nacceptance_run: after-review\nreview_max_rounds: 1\n", "specs/f/tasks.md": done}
    a, _ = stop(after)
    check("AC-005 after-review, no review yet: go on with the final review", a and a["stop"] is False and a["skill"] == "spec-kit-review", str(a))
    a, _ = stop({**base, "specs/f/tasks.md": done})
    check("AC-005 default order, no round yet: go on with the acceptance round", a and a["stop"] is False and a["skill"] == "spec-kit-test", str(a))
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("AWAITING-OWNER")})
    check("AC-005 the review awaits the owner: stop", a and a["stop"] is True and "AWAITING-OWNER" in a["why"], str(a))
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("NOT READY"), "specs/f/bugs.md": bug.format("open")})
    check("AC-005 the review at its cap stops even with a bug open", a and a["stop"] is True and "cap" in a["why"], str(a))
    a, _ = stop({**after, "specs/f/spec.md": spec.replace("**Size**: M", "**Size**: M\n**Security**: high"), "specs/git-conventions.md": "compliance: baseline\n", "specs/f/review-final.md": rnd.format("READY")})
    check("AC-005 a required approval missing: stop", a and a["stop"] is True and "Approved-by" in a["why"], str(a))
    two = rnd.format("NOT READY") + "\n## Round 2 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: def5678\n"
    a, _ = stop({**after, "specs/git-conventions.md": "rigor: regulated\ncompliance: none\n", "specs/f/review-final.md": two, "specs/f/change-record.md": "# CR\n"})
    check("AC-005 rigor regulated, a round past the cap without the owner's cap decision: stop", a and a["stop"] is True and "Cap-decision" in a["why"], str(a))
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("READY"), "specs/f/bugs.md": bug.format("open")})
    check("AC-005 an open bug: go on with the bugfix chain", a and a["stop"] is False and "bugfix" in a["next"], str(a))
    a, _ = stop({**after, "specs/f/tasks.md": done + "- [ ] BF-001 fix Q1 — a.py\n", "specs/f/review-final.md": rnd.format("NOT READY").replace("review_max", "x"), "specs/merge-checklist.md": "test_freeze: off\nacceptance_run: after-review\n", "specs/f/bugs.md": bug.format("claimed")})
    check("AC-005 an open bugfix task is implemented before any review", a and a["stop"] is False and a["skill"] == "spec-kit-implement" and a["tasks"] == ["BF-001"], str(a))
    a, _ = stop({**after, "specs/f/tasks.md": done + "- [ ] BF-001 [BLOCKED: env] fix — a.py\n", "specs/f/bugs.md": bug.format("claimed")})
    check("AC-005 every open bugfix task blocked on the environment: stop", a and a["stop"] is True and "BF-001" in a["why"], str(a))
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("READY")})
    check("AC-005 the review passed, no round yet: go on with the acceptance round", a and a["stop"] is False and a["skill"] == "spec-kit-test", str(a))
    manual = "| AC-002 | FR-001 | manual | 👤 manual | — | — |\n"
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("READY"), "specs/f/acceptance.md": acc + manual})
    check("AC-005 the round waits only for the user's words on a manual criterion: stop", a and a["stop"] is True and "AC-002" in a["why"], str(a))
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("READY"), "specs/f/acceptance.md": acc + manual + "| AC-003 | FR-001 | e2e | ⏸ deferred | — | — |\n"})
    check("AC-005 a deferred criterion beside it: go on with the round", a and a["stop"] is False and a["skill"] == "spec-kit-test", str(a))
    quoted = "| AC-002 | FR-001 | manual | 👤 manual | — | user: \"reads well\" |\n"
    a, _ = stop({**after, "specs/f/review-final.md": rnd.format("READY"), "specs/f/acceptance.md": acc + quoted})
    check("AC-005 the gate open: go on with the close", a and a["stop"] is False and a["skill"] == "spec-kit-summarize", str(a))
    ci = {**after, "specs/git-conventions.md": "ci_before_pr: required\n", "specs/merge-checklist.md": "test_freeze: off\nacceptance_run: after-review\nreview_run: ci\n", "specs/f/review-final.md": rnd.format("READY"), "specs/f/acceptance.md": acc + quoted}
    a, s = stop(ci)
    check("AC-005 the gate shut only by the pipeline, no leave to push: stop", a and a["stop"] is True and "push" in a["why"], str(a))
    a, _ = stop({**ci, "specs/git-conventions.md": "ci_before_pr: required\nalways_push: true\n"})
    check("AC-005 … with always_push: go on and clear the gate", a and a["stop"] is False and "ci_before_pr" in a["next"], str(a))
    a, _ = stop({**ci, "specs/git-conventions.md": "ci_before_pr: required\nalways_push: until-pr   # one push while a PR is open\n"})
    check("AC-005 (006) until-pr is leave to push: go on and clear the gate", a and a["stop"] is False and "ci_before_pr" in a["next"], str(a))
    for line in ("", "always_push: false\n", "always_push: until_pr\n"):
        a, _ = stop({**ci, "specs/git-conventions.md": "ci_before_pr: required\n" + line})
        check(f"AC-006 (006) {line.strip() or 'no always_push line'}: stop, the push is the owner's",
              a and a["stop"] is True and "the push is the owner's" in a["why"] and "gives no leave" in a["why"], str(a))
    with project({**after, "specs/f/review-final.md": rnd.format("READY"), "specs/f/acceptance.md": acc + quoted, "specs/f/close.md": "# Close\n\n## Architecture Decisions\nnone\n"}):
        check("AC-005 a closed feature has no answer", state._stop_answer(state._derive("f")) is None)


def test_cold_evidence():
    print("\n═══ cold evidence: what a close may list for removal — it changes nothing ═══")
    import tempfile
    from speckit import lint as L
    with tempfile.TemporaryDirectory() as t:
        fd = Path(t); (fd / "evidence").mkdir()
        (fd / "acceptance.md").write_text("AC-002 manual — see evidence/cited.png\n")
        for n in ("cited.png", "loose.png"):
            (fd / "evidence" / n).write_bytes(b"x" * 100)
        (fd / "evidence" / "big.txt").write_text("x" * 50_000)
        check("no key, not regulated: images are the project's business", L.cold_evidence(fd, None, False) == [])
        check("a text log over the budget is left as it is", (fd / "evidence" / "big.txt").stat().st_size == 50_000)
        check("regulated, commit: only the image no document cites is listed", [x["file"] for x in L.cold_evidence(fd, "commit", True)] == ["evidence/loose.png"])
        r = L.cold_evidence(fd, "external", True)
        check("external: every committed image is listed, none deleted", len(r) == 2 and (fd / "evidence" / "cited.png").exists(), str(r))


def test_scan_and_staleness():
    print("\n═══ diff scan and staleness ═══")
    check("requirements.txt is not documentation", not gitstate._DOC_PATH_RE.search("requirements.txt"))
    check("CMakeLists.txt is not documentation", not gitstate._DOC_PATH_RE.search("CMakeLists.txt"))
    check("code under a docs directory is not documentation", not gitstate._DOC_PATH_RE.search("src/docs/handler.py"))
    check("a markdown file is documentation", bool(gitstate._DOC_PATH_RE.search("docs/guide.md")) and bool(gitstate._DOC_PATH_RE.search("README.md")))
    check(".env.example is not a forbidden file", not scan._SCAN_FORBIDDEN_FILES.search("src/.env.example"))
    check(".env and .env.production are", bool(scan._SCAN_FORBIDDEN_FILES.search(".env")) and bool(scan._SCAN_FORBIDDEN_FILES.search("a/.env.production")))
    diff = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -0,0 +1,3 @@\n+a = 1\n+++ b\n+-----BEGIN RSA PRIVATE KEY-----\n"
    hits = scan._scan_added_lines(diff)
    check("an added line starting with '++ ' does not end the scan of its file", any(h["check"] == "private-key" for h in hits), str(hits))


def test_regulated_lint():
    print("\n═══ lint: what rigor regulated refuses ═══")
    from speckit import state
    rnd = "# R\n\n## Round 1 — d — self-review by claude\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n"
    def errors(files):
        with project(files):
            return [f["msg"] for f in lint.run_lint("f", state._derive("f")) if f["severity"] == "error"]
    conv = {"specs/git-conventions.md": "rigor: regulated\n"}
    e = errors({**conv, "specs/f/spec.md": "# S\n**Size**: S\n- **FR-001** x\n"})
    check("no Security line → error", any("**Security**" in m for m in e), str(e))
    check("requirements without any acceptance criterion → error", any("acceptance criterion" in m for m in e), str(e))
    e = errors({**conv, "specs/merge-checklist.md": "final_review: self-check\ntest_freeze: off\n", "specs/f/spec.md": "# S\n**Size**: S\n**Security**: none\n"})
    check("final_review weaker than the regulated value → error", any("final_review: self-check" in m for m in e), str(e))
    check("test_freeze weaker than the regulated value → error", any("test_freeze: off" in m for m in e), str(e))
    spec_s = {"specs/f/spec.md": "# S\n**Size**: S\n**Security**: none\n"}
    e = errors({**spec_s, "specs/git-conventions.md": "rigor: regulated\n", "specs/merge-checklist.md": "final_review: other-model\n"})
    check("regulated: final_review: other-model is allowed", not any("weaker" in m for m in e), str(e))
    e = errors({**spec_s, "specs/git-conventions.md": "rigor: regulated\n", "specs/merge-checklist.md": "final_review: fresh\n"})
    check("  final_review: fresh is still refused", any("final_review: fresh" in m for m in e), str(e))
    e = errors({**conv, "specs/f/spec.md": "# S\n**Size**: S\n**Security**: none\n", "specs/f/review-final.md": rnd})
    check("no final_review key: the latest round must still be another agent's", any("another agent" in m for m in e), str(e))
    e = errors({"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "final_review: self-check\ntest_freeze: off\n", "specs/f/spec.md": "# S\n**Size**: S\n- **FR-001** x\n", "specs/f/review-final.md": rnd})
    check("rigor standard: none of these is an error", not e, str(e))


def test_waivers():
    print("\n═══ waivers: the owner lifts one lint rule for one feature ═══")
    from speckit import state
    head = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n"
    row = lambda taken, source, n=1: f"| D-{n:03d} | 2026-12-19 | waiver | Phase 6 | test_author: fresh — AC-001's test came with the fix | {taken} | write a fresh test | {source} | — |\n"
    user = 'user (2026-12-19): "i allowe so close reopen"'
    tasks = "# T\n**Implemented-by**: claude\n**Tests-by**: claude\n- [X] T001 [TEST] [AC-001] x — a.py\n- [X] T002 [TEST] [AC-001] y — b.py\n"
    base = {"specs/git-conventions.md": "rigor: regulated\n", "specs/merge-checklist.md": "test_author: fresh\n",
            "specs/f/spec.md": "# S\n**Size**: S\n**Security**: none\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n", "specs/f/tasks.md": tasks}

    def run(files, feature="f"):
        with project(files):
            return lint.run_lint(feature, state._derive(feature))
    ta = lambda fs: [f for f in fs if "test_author" in f["msg"]]
    fs = run(base)
    check("AC-001 every lint finding names its rule", fs and all(f.get("rule") for f in fs), str([f for f in fs if not f.get("rule")]))
    check("AC-001 regulated + test_author: fresh + Tests-by = implementer → an error of rule test_author", ta(fs) and all(f["severity"] == "error" and f.get("rule") == "test_author" for f in ta(fs)), str(ta(fs)))
    errors_before = sum(f["severity"] == "error" for f in fs)
    fs = run({**base, "specs/f/decisions.md": head + row("rule: test_author · AC-001", user)})
    w = ta(fs)
    check("AC-001 a waiver quoting the user (the brief's form, subject AC-001) turns it into a warning naming D-001",
          w and all(f["severity"] == "warning" and f.get("waived_by") == "D-001" and "waived by D-001" in f["msg"] and "i allowe so close reopen" in f["msg"] for f in w), str(w))
    check("AC-001   one error fewer, nothing else changed", sum(f["severity"] == "error" for f in fs) == errors_before - len(w), str(fs))
    with project({**base, "specs/f/decisions.md": head + row("rule: test_author", user)}):
        probs = state._regulated_lint_problems(state._derive("f"))
    check("AC-001   the regulated close no longer counts it", not any("test_author" in p for p in probs), str(probs))
    for label, source in (("an agent: source", "agent:claude"), ("no quoted words", "user (2026-12-19)")):
        fs = run({**base, "specs/f/decisions.md": head + row("rule: test_author", source)})
        check(f"AC-001 {label} lifts nothing", ta(fs) and all(f["severity"] == "error" for f in ta(fs)), str(ta(fs)))
        check(f"AC-001   and lint warns about the row", any(f.get("rule") == "waivers" and "D-001" in f["msg"] for f in fs), str(fs))
    fs = run({**base, "specs/f/decisions.md": head + row("rule: test_author", user).replace("| waiver |", "| ruling |")})
    check("AC-001 a ruling row is not a waiver", all(f["severity"] == "error" for f in ta(fs)), str(ta(fs)))
    dup = {**base, "specs/merge-checklist.md": "", "specs/f/tasks.md": "# T\n- [ ] T001 a — a.py\n- [ ] T001 b — b.py\n"}
    fs = run({**dup, "specs/f/decisions.md": head + row("rule: tasks", user)})
    d = [f for f in fs if "duplicate" in f["msg"]]
    check("AC-001 duplicate ids are not waivable", d and all(f["severity"] == "error" and not f.get("waived_by") for f in d), str(d))
    fs = run({**base, "specs/f/decisions.md": head + row("rule: review_rounds", user) + row("rule: nonsense", user, 2)})
    msgs = [f["msg"] for f in fs if f.get("rule") == "waivers"]
    check("AC-001 a waiver naming a non-waivable or an unknown rule → a warning about the row", any("D-001" in m for m in msgs) and any("D-002" in m for m in msgs)
          and all(f["severity"] == "warning" for f in fs if f.get("rule") == "waivers"), str(msgs))
    green = lambda fs: [f for f in fs if "-green" in f["msg"]]
    fs = run({**base, "specs/merge-checklist.md": "", "specs/f/decisions.md": head + row("rule: tasks · T009", user)})
    check("AC-001 a subject narrows the waiver: T009 does not lift the finding about T001", green(fs) and all(f["severity"] == "error" for f in green(fs)), str(green(fs)))
    fs = run({**base, "specs/merge-checklist.md": "", "specs/f/decisions.md": head + row("rule: tasks · T001", user)})
    check("AC-001   …T001 does", green(fs) and all(f["severity"] == "warning" for f in green(fs)), str(green(fs)))
    two = {**base, "specs/f/decisions.md": head + row("rule: test_author", user), "specs/g/spec.md": base["specs/f/spec.md"], "specs/g/tasks.md": tasks}
    fs = run(two, "g")
    check("AC-001 another feature of the same project keeps the error", ta(fs) and all(f["severity"] == "error" for f in ta(fs)), str(ta(fs)))
    with project({**base, "specs/f/decisions.md": head + row("rule: test_author · AC-001", user) + row("rule: tasks", "agent:claude", 2)}):
        ws = artifacts._waivers(Path("specs/f")) if hasattr(artifacts, "_waivers") else []
    check("AC-001 the parser reads rule, subject, words and validity",
          [(x["id"], x["rule"], x["subject"], x["words"], x["valid"]) for x in ws] == [("D-001", "test_author", "AC-001", "i allowe so close reopen", True), ("D-002", "tasks", None, None, False)], str(ws))

    for source in ('agent:claude "i allowe so close reopen"', 'agent:claude relaying user: "ok"'):
        fs = run({**base, "specs/f/decisions.md": head + row("rule: test_author", source)})
        check(f"BF-001 an agent source lifts nothing, quoted words or not: {source}", ta(fs) and all(f["severity"] == "error" and not f.get("waived_by") for f in ta(fs)), str(ta(fs)))
    integrity = [
        ("bugs", {"specs/f/bugs.md": "# B\n\n### BUG-002: b\n- **Status**: open\n\n### BUG-001: a\n- **Status**: open\n"}, "BUG ids not strictly ascending"),
        ("tasks", {"specs/f/evidence/acceptance-freeze.json": '{"files": {}, "history": [], "red": {"AC-001": {"failed": 0, "passed": 1}}}'}, "passed in the failing run"),
        ("acceptance_criteria", {"specs/merge-checklist.md": "test_author: fresh\ntest_freeze: hash\n", "a.py": "x\n", "specs/f/evidence/acceptance-freeze.json": '{"files": {"a.py": "' + "0" * 64 + '"}, "history": []}'}, "frozen acceptance tests changed"),
        ("rigor", {"specs/git-conventions.md": "rigor: bogus\n"}, "is not mvp | standard | regulated"),
        ("tasks", {"specs/f/tasks.md": "# T\n- [ ] T002 a — a.py\n- [ ] T001 b — b.py\n"}, "T ids not ascending"),
        ("acceptance_criteria", {"specs/f/spec.md": "# S\n**Size**: S\n**Security**: none\n- **AC-002** (FR-001) Given a, When b, Then c — Verify: unit\n- **AC-001** (FR-001) Given a, When b, Then c — Verify: unit\n"}, "AC ids not strictly ascending"),
        ("review_rounds", {"specs/f/review-final.md": "# R\n\n## Round 1 — d — review:codex\n"}, "**Verdict**"),
        ("acceptance_rounds", {"specs/f/acceptance.md": "# A\n\n## Round 1 — d\n"}, "**Result**"),
        ("adr_numbers", {"specs/git-conventions.md": "rigor: regulated\nadr_dir: docs/adr\n", "docs/adr/0001-a.md": "# a\n", "docs/adr/0001-b.md": "# b\n"}, "share a number"),
    ]
    for rule, extra, needle in integrity:
        fs = run({**base, **extra, "specs/f/decisions.md": head + row(f"rule: {rule}", user)})
        hit = [f for f in fs if needle in f["msg"]]
        check(f"BF-001 a waiver for {rule} leaves its record-integrity finding an error ({needle})", hit and all(f["severity"] == "error" and not f.get("waived_by") for f in hit), str(hit or [f["msg"][:80] for f in fs]))
    with project({**base, "specs/f/decisions.md": head + row("rule: test_author", user) + row("rule: tasks", "agent:claude", 2) + row("rule: nonsense", user, 3)}):
        fw = review._facts(Path("specs/f"), [], [])["waivers"]
    check("BF-001 facts.waivers lists the valid rows only (an unknown rule is still listed: it is the owner's, and lint warns)", [w["id"] for w in fw] == ["D-001", "D-003"], str(fw))
    emitted = set()
    for node in ast.walk(ast.parse((HERE / "speckit" / "scan.py").read_text())):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value == "check":
                    emitted |= {n.value for n in ast.walk(v) if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"[a-z]+(-[a-z]+)+", n.value)}
    emitted |= {name for name, _, _ in scan._SCAN_LINE_PATTERNS}
    check("BF-003 every check id diff_scan emits is in CHECK_IDS (a waiver may name it)", emitted and emitted <= set(scan.CHECK_IDS), str(sorted(emitted - set(scan.CHECK_IDS))))
    for taken in ("rule: tasks, T009", "rule: tasks for T009", "rule: test_author · AC-001 — because the fix came first"):
        with project({**base, "specs/f/decisions.md": head + row(taken, user)}):
            w = artifacts._waivers(Path("specs/f"))[0]
        fs = run({**base, "specs/merge-checklist.md": "", "specs/f/decisions.md": head + row(taken, user)})
        check(f"BF-002 text after the rule or subject makes the row invalid: {taken!r}", not w["valid"] and any(f.get("rule") == "waivers" and "D-001" in f["msg"] for f in fs), str(w))


def test_tool_guard():
    print("\n═══ tools: bad input and crashes come back as an error, not a traceback ═══")
    try:
        import server
    except ImportError:
        print("  - skipped: the mcp SDK is not installed for this Python"); return
    import json
    with project({"specs/f/spec.md": "# S\n"}):
        d = json.loads(server.init_feature("../escaped"))
        check("a feature id with a path in it is refused", "error" in d and not Path("escaped").exists(), str(d))
        Path("specs/my feature").mkdir(); Path("specs/_drafts").mkdir()
        check("a directory that exists under specs/ is a feature, whatever its name", "state" in json.loads(server.get_feature_state("my feature")) and "state" in json.loads(server.get_feature_state("_drafts")))
        Path("specs/g").mkdir(); Path("specs/g/spec.md").mkdir()
        d = json.loads(server.get_feature_state("g"))
        check("a crash inside a tool is reported with a hint", "error" in d and "hint" in d, str(d))
    junit = lambda a, b: f'<testsuites><testsuite name="a_test"><testcase classname="a_test" name="test_ac001">{a}</testcase><testcase classname="a_test" name="test_ac002">{b}</testcase></testsuite></testsuites>'
    spec2 = "# S\n**Size**: M\n- **AC-001** (FR-001) x — Verify: unit\n- **AC-002** (FR-001) y — Verify: unit\n"
    for mode in ("diff", "off"):
        with project({"specs/merge-checklist.md": f"test_freeze: {mode}\n", "specs/f/spec.md": spec2, "specs/f/plan.md": "# P\n",
                      "specs/f/tasks.md": "- [x] T001 [TEST] [AC-001] [AC-002] t — tests/a_test.py\n", "tests/a_test.py": "def test_ac001(): assert 1\n", "red.xml": junit("", "")}):
            d = json.loads(server.acceptance_freeze("f", red_results="red.xml"))
            check(f"test_freeze {mode}: a run in which nothing fails is refused as a failing run", "not a failing run" in d.get("error", ""), str(d))
            Path("red.xml").write_text(junit("", "<failure/>"))
            d = json.loads(server.acceptance_freeze("f", red_results="red.xml"))
            check(f"  a test that passes while others fail is named", d.get("never_failed") == ["AC-001"] and d["red"]["AC-002"]["failed"] == 1, str(d))
            d = json.loads(server.advance_phase("f", 5))
            check("  …and the close is refused for it", "cannot fail" in d.get("error", ""), str(d)[:300])
            Path("red.xml").write_text(junit("<failure/>", "<failure/>"))
            d = json.loads(server.acceptance_freeze("f", red_results="red.xml"))
            check("  a later run in which it fails clears it", d.get("never_failed") == [], str(d))
            d = json.loads(server.acceptance_freeze("f", red_results="nothing.xml"))
            check("  red_results naming no file is an error", "error" in d)


def test_test_integrity():
    print("\n═══ test integrity: skips, removed tests, the failing run, the freeze, who wrote the tests ═══")
    from speckit import state
    diff = ("diff --git a/t/a.test.ts b/t/a.test.ts\n--- a/t/a.test.ts\n+++ b/t/a.test.ts\n@@ -1,3 +1,2 @@\n"
            "-it('AC-001 saves', () => {\n-test('other', () => {\n+it.skip('AC-001 saves', () => {\n+  @pytest.mark.skip\n")
    hits = scan._scan_added_lines(diff)
    check("an added skip marker is reported", sum(h["check"] == "skipped-test" for h in hits) == 2, str(hits))
    removed = scan._removed_tests(diff)
    check("more tests removed than added in a file is reported", removed and removed[0]["file"] == "t/a.test.ts" and "1" in removed[0]["msg"], str(removed))
    check("test paths are recognised", all(scan._is_test_path(p) for p in ("tests/a.py", "src/a.test.ts", "api/FooTests.cs", "pkg/foo_test.go", "cypress/e2e/a.cy.ts"))
          and not any(scan._is_test_path(p) for p in ("src/app.py", "src/contest.py", "latest/x.ts")))

    spec = "# S\n**Size**: M\n- **AC-001** (FR-001) x — Verify: unit\n"
    tasks = "# T\n- [x] T001 [TEST] [AC-001] t — tests/a_test.py\n- [x] T002 impl — src/a.py\n"
    base = {"specs/git-conventions.md": "rigor: standard\n", "specs/f/spec.md": spec, "specs/f/tasks.md": tasks, "tests/a_test.py": "def test_ac001(): assert 1\n"}
    def findings(files):
        with project(files):
            return [(f["severity"], f["msg"]) for f in lint.run_lint("f", state._derive("f"))]
    f = findings({**base, "specs/f/evidence/phase-1-red.txt": "collected 3 items\n3 passed, 0 failed in 0.1s\n"})
    check("a RED file that shows no failing test is reported (error only under regulated)", any(s == "warning" and "no failing test" in m for s, m in f), str(f))
    f = findings({**base, "specs/f/evidence/phase-1-red.txt": "FAILED tests/a_test.py::test_ac001 - AssertionError\n1 failed in 0.1s\n"})
    check("a RED file with a failure is accepted", not any("no failing test" in m or "no *-red*" in m for _, m in f), str(f))
    f = findings({**base, "specs/f/evidence/BF-033-red.txt": "# BF-033 RED evidence\nRecorded together with BF-035 in R4-BUG036-red.txt (one RED run)\n", "specs/f/evidence/R4-BUG036-red.txt": "2 failed\n"})
    check("a RED file that points at the run's own file is not a finding", not any("no failing test" in m for _, m in f), str(f))
    f = findings({**base, "specs/f/evidence/phase-1-red.txt": "# characterisation: green before any change, by design\nPassed: 3\n"})
    check("a characterisation run that says so is not a finding", not any("no failing test" in m for _, m in f), str(f))
    f = findings({**base, "specs/f/plan.md": "# P\n", "specs/f/evidence/phase-1-red.txt": "3 passed\n", "specs/f/close.md": "# Close\n\n## Architecture Decisions\nnone\n"})
    check("a closed feature is not re-judged: no RED-content or green-file finding", not any("no failing test" in m or "-green" in m for _, m in f), str(f))
    f = findings({**base, "specs/f/tasks.md": "> **TDD**: test-after\n- [x] T001 [TEST] [SEC] t — tests/a_test.py\n"})
    check("[TEST] [SEC] needs its failing run under test-after too", any("[SEC]" in m and "red" in m.lower() for _, m in f), str(f))

    junit = lambda outcome: f'<testsuites><testsuite name="a_test"><testcase classname="a_test" name="test_ac001">{outcome}</testcase></testsuite></testsuites>'
    with project({**base, "r.xml": junit("")}):
        fd = Path("specs/f")
        red = freeze._red_outcomes(fd, artifacts._parse_results([Path("r.xml")]))
        check("failing-run results: a test that passes without the implementation is caught", red == {"AC-001": {"failed": 0, "passed": 1}}, str(red))
        Path("r.xml").write_text(junit("<failure/>"))
        check("…and one that fails is the proof", freeze._red_outcomes(fd, artifacts._parse_results([Path("r.xml")])) == {"AC-001": {"failed": 1, "passed": 0}})
    f = findings({**base, "specs/f/evidence/acceptance-freeze.json": '{"files": {}, "history": [], "red": {"AC-001": {"failed": 0, "passed": 1}}}'})
    check("lint: an AC whose test never failed is an error", any(s == "error" and "AC-001" in m and "cannot fail" in m for s, m in f), str(f))

    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n"
    acc = "# A\n\n## Round 1 — d\n\n**Result**: PASS\n**Commit**: abc1234\n\n| AC | FRs | Level | Outcome | Test | Evidence |\n|---|---|---|---|---|---|\n"
    with project({**base, "specs/merge-checklist.md": "test_freeze: diff\n", "specs/f/review-final.md": rnd, "specs/f/acceptance.md": acc}):
        probs, _ = review._gate_problems(Path("specs/f"))
        check("AC tests done and never frozen blocks the close", any("acceptance_freeze" in p for p in probs), str(probs))
        Path("specs/merge-checklist.md").write_text("test_freeze: off\n")
        check("test_freeze: off keeps no guard", not any("acceptance_freeze" in p for p in review._gate_problems(Path("specs/f"))[0]))
        Path("specs/f/evidence").mkdir(); Path("specs/f/evidence/acceptance-freeze.json").write_text("[1]")
        Path("specs/merge-checklist.md").write_text("test_freeze: diff\n")
        check("a damaged freeze file is no freeze", freeze._freeze(Path("specs/f")) is None and any("acceptance_freeze" in p for p in review._gate_problems(Path("specs/f"))[0]))
    with project({"specs/git-conventions.md": "rigor: mvp\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/spec.md": spec.replace("M", "S"), "specs/f/tasks.md": tasks, "specs/f/review-final.md": rnd}):
        probs, _ = review._gate_problems(Path("specs/f"))
        check("the lightest level still needs one recorded acceptance round", any("acceptance.md" in p for p in probs), str(probs))
    rows = "| AC-001 | FR-001 | e2e | ⏸ deferred | — | — |\n| AC-002 | FR-001 | manual | 👤 manual | — | — |\n| AC-003 | FR-001 | manual | 👤 manual | — | user: \"saw it work\" |\n"
    with project({**base, "specs/merge-checklist.md": "test_freeze: off\nacceptance_run: after-review\n", "specs/f/acceptance.md": acc + rows}):
        p = review._acceptance_problem(Path("specs/f"), fresh=False)
        check("after-review: a deferred or unconfirmed manual criterion keeps the round from passing", p and "AC-001" in p and "AC-002" in p and "AC-003" not in p, str(p))
        Path("specs/merge-checklist.md").write_text("test_freeze: off\n")
        check("before-review: the final review settles them, as before", review._acceptance_problem(Path("specs/f"), fresh=False) is None)

    closed = {**base, "specs/f/plan.md": "# P\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/tasks.md": tasks + "- [ ] T003 left\n", "specs/f/review-final.md": rnd, "specs/f/acceptance.md": acc}
    with project({**closed, "specs/f/close.md": "# Close\n\n## Facts\n\n## Architecture Decisions\nnone\n"}):
        s = state._derive("f")
        check("a close document does not close a feature whose gate is shut", s["status"] == "close-blocked" and s["current_phase"] == 5 and s["close_blocked"], str(s["status"]))
    with project({**closed, "specs/f/close.md": "# Close\n\n## Architecture Decisions\nnone\n"}):
        check("a feature closed before the rule (no Facts block) stays closed", state._derive("f")["status"] == "closed")

    ta = {**base, "specs/merge-checklist.md": "test_author: other-agent\n"}
    f = findings(ta)
    check("test_author set: tasks.md must say who wrote the tests", any("Tests-by" in m for _, m in f), str(f))
    f = findings({**ta, "specs/f/tasks.md": "**Implemented-by**: claude\n**Tests-by**: claude\n" + tasks})
    check("test_author: other-agent — the implementer's own tests are refused", any("Tests-by" in m and "implement" in m for _, m in f), str(f))
    f = findings({**ta, "specs/f/tasks.md": "**Implemented-by**: claude\n**Tests-by**: codex\n" + tasks})
    check("…another agent's are accepted", not any("Tests-by" in m for _, m in f), str(f))
    f = findings(base)
    check("without the key nobody is asked", not any("Tests-by" in m for _, m in f))


def test_existing_projects():
    print("\n═══ existing projects: real spellings are read, a passed close stays closed ═══")
    from speckit import core, state
    v = lambda s: (m.group(1) if (m := core._VERDICT_RE.search(s)) else None)
    check("a verdict followed by another field on the line is read", v("**Verdict**: READY | **Reviewed-commit**: abc1234") == "READY")
    check("READY-WITH-FOLLOWUPS is not cut down to READY", v("**Verdict**: READY-WITH-FOLLOWUPS | 2 deferred") == "READY-WITH-FOLLOWUPS")
    check("the template line is still no verdict", v("**Verdict**: READY | READY-WITH-FOLLOWUPS | NOT READY") is None)
    check("a result followed by the commit is read", core._ACC_RESULT_RE.search("**Result**: PASS | **Commit**: abc1234") and not core._ACC_RESULT_RE.search("**Result**: PASS | FAIL | STOPPED"))
    ok = lambda s: bool(core._APPROVED_BY_RE.search(s))
    check("approval: '— pr:123' and a name that starts like a placeholder word", ok("**Approved-by**: — pr:123") and ok("**Approved-by**: None Smith — \"ok\"") and not ok("**Approved-by**: none") and not ok("**Approved-by**: —"))
    with project({"specs/git-conventions.md": "rigor: `regulated`.\nepics_dir: 'docs/epics',\n"}):
        check("settings: quotes and trailing punctuation in any order", settings._project_rigor() == "regulated" and settings._conventions()["epics_dir"] == "docs/epics", str(settings._conventions()))
    bugs = artifacts._parse_bugs("### BUG-001: a\n**Status**: `verified`\n\n### BUG-002: b\n**Status**: ✅ verified\n\n### BUG-003: c\n**Status:** **claimed**\n\n### BUG-004: d\n**Status**: in progress\n\n### BUG-005: e\n**Status**: wontfix\n")
    check("bug statuses: decoration is ignored, 'in progress' is in-progress, an unknown word stays unknown", [b["status"] for b in bugs] == ["verified", "verified", "claimed", "in-progress", "wontfix"], str([b["status"] for b in bugs]))
    with project({"specs/git-conventions.md": "rigor: regulated\n", "specs/f/spec.md": "**Rigor**: mvp\n",
                  "specs/f/decisions.md": '| D-001 | [date] | ruling | P1 | [what was decided — Rigor] | [taken] | [alt] | user: "[quoted words]" | — |\n'}):
        fd = Path("specs/f")
        check("the unfilled template row is not a ruling", settings._rigor(fd)[0] == "regulated")
        Path("specs/f/decisions.md").write_text('| D-001 | d | `ruling` | P1 | Rigor for this spike | mvp | regulated | user: "ok" | — |\n')
        check("a ruling written in backticks is one", settings._rigor(fd)[0] == "mvp")
    with project({"specs/git-conventions.md": "rigor: standard\n", "specs/f/spec.md": "# S\n\n## Metadata\n\n**Rigor**: regulated\n"}):
        check("a Rigor line under a later heading is still read (only code fences are skipped)", settings._rigor(Path("specs/f"))[0] == "regulated")
    check("evidence names: a probe of redis is not a RED file", not lint._is_red_file("T001-probe-redis.txt") and not lint._is_red_file("T009-reduced-payload.log") and lint._is_red_file("phase-1-red.txt") and lint._is_red_file("BF-002-red-2.txt"))
    fails = lambda s: bool(lint._FAIL_SIGNAL_RE.search(lint._ZERO_FAIL_RE.sub("", s)))
    red = ["FAILED tests/a.py::test_x - AssertionError", "Tests: 1 failed, 2 passed", "--- FAIL: TestX (0.00s)", "test result: FAILED. 0 passed; 1 failed", "Failed!  - Failed: 1, Passed: 2",
           "  1 failing", "Tests run: 3, Failures: 1, Errors: 0", "3 examples, 1 failure", "src/a.ts(3,1): error TS2304: Cannot find name", "3 tests red as expected — NotImplementedError"]
    green = ["3 passed in 0.1s", "Tests: 3 passed, 3 total\n ✓ shows an error when the name is empty\n ✓ fails gracefully", "OK (3 tests, 5 assertions)", "5 runs, 5 assertions, 0 failures, 0 errors",
             "Passed!  - Failed:     0, Passed:     3", "ERROR    app:log.py:3 could not reach cache\n1 passed", "ok  \tpkg/a\t0.01s"]
    red += ["--- GET /api/x\nHTTP 500\n{\"title\":\"boom\"}", "checked=1 mismatch=1 download_failed=0\nexit=1", "# The spec fails at compile: TS2307 './overdue-section' does not exist — the feature is missing"]
    bad = [s for s in red if not fails(s)] + [s for s in green if fails(s)]
    check(f"failing-run detector: {len(red)} failing and {len(green)} passing outputs of common runners", not bad, str(bad))
    acc = "# A\n\n## Round 1 — d\n\n**Result**: PASS\n**Commit**: abc1234\n\n| AC | FRs | Level | Outcome | Tests | Bug |\n|---|---|---|---|---|---|\n"
    rows = ("| AC-001 | FR-001 | e2e | ✅ pass (was deferred in round 1) | t | — |\n| **AC-002** | FR-001 | e2e | ⏸ deferred | — | — |\n"
            "| AC-003 | FR-001 | manual | 👤 manual | user: 'looks right' | — |\n| AC-004 | FR-001 | manual | 👤 manual | user: „wygląda dobrze” | — |\n")
    with project({"specs/merge-checklist.md": "acceptance_run: after-review\n", "specs/f/spec.md": "- **AC-001** (FR-001) x — Verify: e2e (r)\n", "specs/f/acceptance.md": acc + rows}):
        open_acs = review._unsettled_acs(Path("specs/f"))
        check("acceptance rows: a passed row that mentions 'deferred' is settled; a bold id is read; any quote style confirms", open_acs == ["AC-002 deferred"], str(open_acs))
    check("test paths: only source files", not any(scan._is_test_path(p) for p in ("tests/README.md", "tests/fixtures/users.json", "openapi/spec/api.yaml", "docs/tests/overview.md"))
          and all(scan._is_test_path(p) for p in ("src/app/tests.py", "web/login.e2e.ts")))
    d = lambda path, line: [h["check"] for h in scan._scan_added_lines(f"--- a/{path}\n+++ b/{path}\n@@ -0,0 +1 @@\n+{line}\n")]
    check("skip markers are looked for in test files only", "skipped-test" not in d("web/index.html", '<a href="#main">[Skip to content]</a>') and "skipped-test" not in d("src/q.cs", "var rest = t.Skip(1).ToList();")
          and "skipped-test" in d("tests/a.test.ts", "it.skip('x', () => {})") and "skipped-test" in d("tests/a_test.rs", '#[ignore = "slow"]') and "skipped-test" in d("e2e/a.spec.ts", "test.fixme('x', async () => {})"))
    check("documentation: diagrams and PDFs under docs/, licence variants", all(gitstate._DOC_PATH_RE.search(p) for p in ("docs/arch.drawio", "docs/api.pdf", "docs/diagram.mmd", "LICENSE-MIT", "docs/notes.txt"))
          and not gitstate._DOC_PATH_RE.search("requirements.txt"))

    spec = "# S\n**Size**: M\n- **AC-001** (FR-001) x — Verify: unit\n"
    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n"
    files = {"specs/git-conventions.md": "rigor: mvp\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/spec.md": spec, "specs/f/plan.md": "# P\n",
             "specs/f/tasks.md": "- [x] T001 [TEST] [AC-001] t — tests/a_test.py\n", "tests/a_test.py": "def test_ac001(): assert 1\n",
             "specs/f/review-final.md": rnd, "specs/f/acceptance.md": acc,
             "specs/f/close.md": "# Close\n\n## Facts\n- Gate: passed 2026-12-08T10:00:00+00:00 at abc1234\n\n## Architecture Decisions\nnone\n"}
    with project(files):
        check("closed with the gate's stamp → closed", state._derive("f")["status"] == "closed")
        Path("specs/merge-checklist.md").write_text("test_freeze: diff\n"); Path("specs/git-conventions.md").write_text("rigor: standard\nci_before_pr: required\n")
        s = state._derive("f")
        check("…and stays closed when the project's settings get stricter later", s["status"] == "closed" and not s["close_blocked"], str(s["close_blocked"]))
    with project({**files, "specs/git-conventions.md": "rigor: regulated\n", "specs/merge-checklist.md": "test_freeze: off\nfinal_review: other-agent\n", "specs/f/close.md": "x"}):
        Path("specs/f/close.md").unlink()
        s = state._derive("f")
        ok_, why = state._validate_phase(s, 6)
        check("rigor regulated: a lint error keeps the close gate shut — in the one place every tool asks", not ok_ and "lint" in (why or "") and "**Security**" in why, str(why))
    f_ta = {"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "test_author: other-agent\n", "specs/f/spec.md": spec,
            "specs/f/tasks.md": "**Implemented-by**: claude\n**Tests-by**: `claude`\n- [x] T001 [TEST] [AC-001] t — tests/a_test.py\n"}
    with project(f_ta):
        msgs = [f["msg"] for f in lint.run_lint("f", state._derive("f"))]
        check("Tests-by in backticks is still compared with the implementers", any("Tests-by" in m and "implement" in m for m in msgs), str(msgs))


def test_project_checks():
    print("\n═══ project checks: any command, at the moment and strictness the project sets ═══")
    from speckit import state
    mc = ("```\nchecks:\n  types:  phase → mypy src\n  format: phase, review → ruff format --check . → warn\n"
          "  arch:   review → pytest tests/arch → block → paths=src/domain/**, src/app/**\n  bad:    sometimes → x\n  empty:  phase →\n```\n")
    spec = "# S\n**Size**: M\n"
    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n"
    base = {"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": mc, "specs/f/spec.md": spec, "specs/f/plan.md": "# P\n",
            "specs/f/tasks.md": "- [x] T001 impl — src/a.py\n", "specs/f/review-final.md": rnd}
    with project(base):
        k = settings._keys()
        check("the block is read: when, command, level, paths", k["checks"] == {
            "types": {"when": ["phase"], "command": "mypy src", "level": "block", "paths": []},
            "format": {"when": ["phase", "review"], "command": "ruff format --check .", "level": "warn", "paths": []},
            "arch": {"when": ["review"], "command": "pytest tests/arch", "level": "block", "paths": ["src/domain/**", "src/app/**"]}}, str(k["checks"]))
        check("an unknown moment and a missing command are reported, not guessed", sum("checks:" in i for i in k["invalid"]) == 2 and "checks" in k["set"], str(k["invalid"]))
        fd = Path("specs/f")
        probs = review._gate_problems(fd)[0]
        check("a blocking check that never ran keeps the gate shut and says how to run it", any("types" in p and "mypy src" in p and "check-types" in p for p in probs), str(probs))
        check("a warn-level check never blocks; a path-scoped one is left to the diff scan", not any("format" in p or "arch" in p for p in probs), str(probs))
        Path("specs/f/evidence").mkdir()
        Path("specs/f/evidence/core-check-types.txt").write_text("RESULT: FAIL\nsrc/a.py:3: error\n")
        check("a failed run blocks", any("types" in p and "FAIL" in p for p in review._gate_problems(fd)[0]))
        Path("specs/f/evidence/core-check-types.txt").write_text("RESULT: PASS\nSuccess: no issues found\n")
        check("a passed run opens it", not any("types" in p for p in review._gate_problems(fd)[0]), str(review._gate_problems(fd)[0]))
        Path("specs/f/evidence/final-check-format.txt").write_text("RESULT: FAIL\nwould reformat a.py\n")
        msgs = [(f["severity"], f["msg"]) for f in lint.run_lint("f", state._derive("f"))]
        check("lint: a failing warn-level check is a warning", any(s == "warning" and "format" in m for s, m in msgs) and not any(s == "error" and "format" in m for s, m in msgs), str(msgs))
        missing = scan._checks_for_paths(fd, ["src/domain/order.py", "README.md"])
        check("diff scan: a path-scoped check is asked for when the diff touches its paths", [f["check"] for f in missing] == ["check-not-run"] and "arch" in missing[0]["msg"] and missing[0]["severity"] == "error", str(missing))
        check("…and not when it does not", scan._checks_for_paths(fd, ["src/web/a.py"]) == [])
        card = state._phase_card(state._derive("f"))
        check("the phase card names the checks and their moments", "types (phase)" in card and "arch (review)" in card, card)
    with project({k: v for k, v in base.items() if k != "specs/merge-checklist.md"}):
        check("no checks block: nothing is asked", settings._keys()["checks"] == {} and not any("check" in p for p in review._gate_problems(Path("specs/f"))[0]))


def test_change_record_draft():
    print("\n═══ the change record is drafted from the files ═══")
    acc = "# A\n\n## Round 2 — d\n\n**Result**: PASS\n**Commit**: abc1234\n"
    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n**Approved-by**: K. Owner — \"ok\"\n"
    with project({"specs/git-conventions.md": "rigor: regulated\nbranch_source: dev\n", "specs/f/spec.md": "# Feature Specification: Export\n**Size**: S\n**Security**: low — x\n- **AC-001** (FR-001) x — Verify: manual (r)\n",
                  "specs/f/acceptance.md": acc, "specs/f/review-final.md": rnd, "specs/f/evidence/T001-probe-db.txt": "x", "specs/f/evidence/final-security_deps.txt": "ok",
                  "specs/f/decisions.md": '| D-001 | d | ruling | P1 | q | a | b | user: "x" | — |\n| D-002 | d | assumption | P1 | q | a | b | agent | |\n',
                  "specs/f/history.md": "# H\n\n## 2026-12-08T10:00:00+00:00 | Phase 4 | spec-kit-implement | claude\n\ncommit: abc1234\n"}):
        md = review._change_record_md(Path("specs/f"))
        check("known fields are filled: base, acceptance round, probes, rulings, approver, scans", all(s in md for s in ("→ dev", "round 2 PASS @ abc1234", "probes: 1", "D-001", "K. Owner", "final-security_deps.txt")) and "D-002" not in md.split("Decisions")[1].split("\n")[0], md)
        check("what needs judgement is left as a marked blank, never invented", md.count("[FILL:") >= 4 and "**What changed** | [FILL:" in md and "**Rollback** | [FILL:" in md)
        check("the timeline comes from history.md", "| 2026-12-08T10:00:00+00:00 | Phase 4 | claude |" in md, md[-300:])


def test_lean_evidence_and_ui_acceptance():
    print("\n═══ lean evidence; UI criteria by e2e ═══")
    from speckit import state
    junit = lambda o: f'<testsuites><testsuite name="a_test"><testcase classname="a_test" name="test_ac001">{o}</testcase></testsuite></testsuites>'
    spec = "# S\n**Size**: M\n- **AC-001** (FR-001) x — Verify: unit\n"
    base = {"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/spec.md": spec,
            "specs/f/tasks.md": "- [x] T001 [TEST] [AC-001] t — tests/a_test.py\n", "tests/a_test.py": "def test_ac001(): assert 1\n"}
    def findings(files):
        with project(files):
            return [(f["severity"], f["msg"]) for f in lint.run_lint("f", state._derive("f"))]
    f = findings({**base, "specs/f/evidence/feature-red.xml": junit("<failure/>"), "specs/f/evidence/feature-green.xml": junit("")})
    check("result files are the proof: no text log is asked for beside them", not any("red" in m.lower() or "green" in m.lower() for _, m in f), str(f))
    f = findings({**base, "specs/f/evidence/feature-red.xml": junit(""), "specs/f/evidence/feature-green.xml": junit("")})
    check("a RED result file in which nothing fails is reported", any("no failing test" in m for s, m in f), str(f))
    f = findings({**base, "specs/f/evidence/feature-red.txt": "1 failed\n", "specs/f/evidence/feature-green.txt": "x\n" * 30000})
    check("an evidence log over the size budget is reported: keep the summary, not the log", any(s == "warning" and "feature-green.txt" in m and "summary" in m for s, m in f), str(f))
    reg = {**base, "specs/git-conventions.md": "rigor: regulated\n"}
    f = findings({**reg, "specs/f/evidence/feature-red.txt": "1 failed\n", "specs/f/evidence/feature-green.txt": "x\n" * 30000})
    check("…under rigor regulated it is an error: the log is summarised before it is committed", any(s == "error" and "feature-green.txt" in m and "summary" in m for s, m in f), str(f))
    f = findings({**reg, "specs/f/evidence/feature-red.txt": "1 failed\n", "specs/f/evidence/feature-green.txt": "$ pytest\n1 passed\n", "specs/f/evidence/T001-probe-db.txt": "x\n" * 30000})
    check("…regulated too: a small summary passes and a probe is exempt", not any("summary" in m for _, m in f), str(f))
    f = findings({**base, "specs/f/evidence/feature-red.txt": "1 failed\n", "specs/f/evidence/feature-green.txt": "$ pytest\n1 passed\n", "specs/f/evidence/T001-probe-db.txt": "x\n" * 30000})
    check("…a small summary is not, and a probe (data, not a log) is exempt", not any("summary" in m for _, m in f), str(f))

    ui = "# S\n**Size**: M\n- **AC-001** (FR-001) the list shows — Verify: manual (visual)\n- **AC-002** (FR-001) saves — Verify: e2e\n- **AC-003** (FR-001) a — Verify: e2e\n- **AC-004** (FR-001) b — Verify: e2e\n"
    mc = "ui_acceptance: e2e\nacceptance_e2e: npx playwright test {specs} --reporter=junit\ne2e_env: local\n"
    f = findings({"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": mc, "specs/f/spec.md": ui})
    check("ui_acceptance: e2e — an e2e criterion needs no written reason", not any("AC-002" in m and "reason" in m for _, m in f), str(f))
    check("…and a manual one is asked what no tool can judge", any("AC-001" in m and "ui_acceptance" in m for _, m in f) is False, str(f))
    f = findings({"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": mc, "specs/f/spec.md": ui.replace("Verify: manual (visual)", "Verify: manual")})
    check("a manual criterion without a reason is still an error", any(s == "error" and "AC-001" in m for s, m in f), str(f))
    f = findings({"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "ui_acceptance: e2e\ne2e_env: none\n", "specs/f/spec.md": ui})
    check("ui_acceptance: e2e without an e2e harness is reported", any("ui_acceptance" in m and "acceptance_e2e" in m for _, m in f), str(f))
    f = findings({"specs/git-conventions.md": "rigor: standard\n", "specs/f/spec.md": ui})
    check("without the key an e2e criterion still needs its reason", any(s == "error" and "AC-002" in m and "reason" in m for s, m in f), str(f))


def test_final_review_round():
    print("\n═══ final pre-merge review: the stamp, checks on closed features, approval words, check parsing ═══")
    from speckit import core, state
    spec = "# S\n**Size**: M\n"
    rnd = lambda n, v: f"\n## Round {n} — d — review:codex · model: m\n\n**Verdict**: {v}\n**Reviewed-commit**: abc1234\n"
    stamp = "- Gate: passed 2026-12-08T10:00:00+00:00 at abc1234"
    close = lambda facts: f"# Close\n\n## Facts\n{facts}\n\n## Architecture Decisions\nnone\n"
    base = {"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/spec.md": spec, "specs/f/plan.md": "# P\n",
            "specs/f/tasks.md": "- [x] T001 a — src/a.py\n", "specs/f/review-final.md": "# R\n" + rnd(1, "READY")}
    with project({**base, "specs/f/close.md": close(stamp), "specs/f/bugs.md": "### BUG-001: x\n**Status**: claimed\n", "specs/f/review-final.md": "# R\n" + rnd(1, "READY") + rnd(2, "NOT READY")}):
        s = state._derive("f")
        check("a stamped close that was reopened and re-reviewed NOT READY is not closed", s["status"] == "close-blocked" and any("NOT READY" in p for p in s["close_blocked"]), str((s["status"], s["close_blocked"])))
    for forged in ("- Gate: passed", "**Gate**: passed by me", "Gate:\npassed", "- Gate: passed? no", "```\n- Gate: passed <time> at <commit>\n```"):
        with project({**base, "specs/f/tasks.md": "- [x] T001 a\n- [ ] T002 b\n", "specs/f/close.md": close(forged)}):
            check(f"only the full line close_feature hands out is a stamp: {forged.splitlines()[0][:28]!r}", state._derive("f")["status"] == "close-blocked")
    with project({**base, "specs/f/close.md": close("- none")}):
        check("a close from before the stamp is closed while its gate holds", state._derive("f")["status"] == "closed")
        Path("specs/merge-checklist.md").write_text("test_freeze: off\nchecks:\n  types: phase → mypy src\n")
        s = state._derive("f")
        check("…and adding checks: later does not un-close it", s["status"] == "closed", str(s["close_blocked"]))
        check("…nor does lint ask a closed feature for the check", not any("types" in f["msg"] for f in lint.run_lint("f", s)))
    ok = lambda s: bool(core._APPROVED_BY_RE.search(s))
    refused = ["pending review by Anna", "none yet", "tbd (ask Jan)", "N/A for size M", "todo: find approver", "none", "—"]
    check("placeholder words are not an approval, whatever follows them", not any(ok(f"**Approved-by**: {v}") for v in refused), str([v for v in refused if ok(f"**Approved-by**: {v}")]))
    check("a person named like one is", ok('**Approved-by**: None Smith — "ok"') and ok("**Approved-by**: — pr:123") and ok('**Approved-by**: K. Owner — "ok"'))
    mc = ('checks:\n  todo:   phase → grep -rn "TODO #" src; test $? -eq 1\n\n  changed: phase → eslint `git diff --name-only`  # only changed files\n'
          "  json:   review → psql -c \"select data->>'a'\" → warn\n  arrow:  tail -> node -e \"x => x\" -> block -> paths=src/**\n  types:  phase → [e.g. mypy src | tsc --noEmit]\n  quoted: tail → `ruff check .`\n")
    with project({"specs/merge-checklist.md": mc}):
        k = settings._keys()
        c = k["checks"]
        check("a command keeps its '#', its backticks and its arrows", c.get("todo", {}).get("command") == 'grep -rn "TODO #" src; test $? -eq 1' and c.get("changed", {}).get("command") == "eslint `git diff --name-only`"
              and c.get("json", {}).get("command") == "psql -c \"select data->>'a'\"" and c["json"]["level"] == "warn", str(c))
        check("'->' separators and trailing options are read; a wrapped command loses only its wrapping backticks", c.get("arrow") == {"when": ["tail"], "command": 'node -e "x => x"', "level": "block", "paths": ["src/**"]} and c.get("quoted", {}).get("command") == "ruff check .", str(c))
        check("a blank line does not end the block; the template's bracketed example is not a command", "changed" in c and "types" not in c and any("types" in i for i in k["invalid"]), str(k["invalid"]))
    chk = {**base, "specs/merge-checklist.md": "test_freeze: off\nchecks:\n  types: phase → mypy src\n  lint: tail → ruff check .\n  be-check-lint: tail → x\n", "specs/f/tasks.md": "- [x] T001 a\n- [ ] T002 b\n"}
    with project(chk):
        msgs = [f["msg"] for f in lint.run_lint("f", state._derive("f"))]
        check("mid-implement lint asks for phase checks only; tail and review checks wait for the last task", any("'types'" in m for m in msgs) and not any("'lint'" in m for m in msgs), str(msgs))
        Path("specs/f/evidence").mkdir(); Path("specs/f/evidence/final-check-be-check-lint.txt").write_text("RESULT: PASS\n")
        check("one check's evidence is not read as another's", review._check_runs(Path("specs/f"), "lint") == [] and len(review._check_runs(Path("specs/f"), "be-check-lint")) == 1)
    with project({**base, "specs/f/tasks.md": "- [x] T001 [TEST] t — tests/a_test.py\n", "specs/f/spec.md": "# S\n**Size**: L\n",
                  "specs/f/evidence/feature-red.txt": "pytest -q | tee specs/f/evidence/feature-red.txt\n5 passed\n", "specs/f/evidence/feature-green.txt": "ok\n"}):
        msgs = [f["msg"] for f in lint.run_lint("f", state._derive("f"))]
        check("a RED file naming itself on its command line is not a pointer", any("no failing test" in m for m in msgs), str(msgs))
    with project({"specs/git-conventions.md": "rigor: regulated\n", "specs/f/spec.md": "```\n# not the title\n```\n## Sub heading\n**Size**: S\n", "specs/f/acceptance.md": "# A\n",
                  "specs/f/review-final.md": "# R\n\n## Round 1 — d\n", "specs/f/decisions.md": "| D-001 | d | assumption | P1 | which ruling applies | a | b | agent | |\n",
                  "specs/f/history.md": "# H\n\n## 2026-12-08T10:00:00+00:00 | Phase 4 | spec-kit-implement | claude\n\n- Evidence: regression-20261201.txt; build 1234567 ok\n"}):
        md = review._change_record_md(Path("specs/f"))
        check("the draft invents nothing: no sha guessed from the text, no 'None', no ruling that is not one, no title from a fence", "20261201 |" not in md.split("Timeline")[1] and "1234567 |" not in md and "None" not in md and "D-001" not in md and "not the title" not in md, md)
    with project({"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "ui_acceptance: e2e\ne2e_env: none\n", "specs/f/spec.md": "# S\n**Size**: M\n- **AC-001** (FR-001) x — Verify: unit\n"}):
        check("ui_acceptance without a harness is only reported where a criterion needs the UI", not any("ui_acceptance" in f["msg"] for f in lint.run_lint("f", state._derive("f"))))


def test_recheck_round():
    print("\n═══ re-check of the fixes ═══")
    from speckit import core, state
    with project({"specs/merge-checklist.md": "lanes:\n  api: src/api/** # backend\ntrigger_paths:\n  security: src/**/Auth/** # auth code\nchecks:\n  a: tail → cmd → strict\n  b: phase → [ -f x ] && echo ok\n  c: phase → [e.g. mypy]\n"}):
        k = settings._keys()
        check("lanes and trigger_paths keep their one-space comments out of the globs", k["lanes"]["api"]["paths"] == ["src/api/**"] and k["trigger_paths"]["security"] == ["src/**/Auth/**"], str((k["lanes"], k["trigger_paths"])))
        check("a mistyped option is reported, a shell test in brackets is a command, the template example is not", "a" not in k["checks"] and k["checks"].get("b", {}).get("command") == "[ -f x ] && echo ok" and "c" not in k["checks"], str((k["checks"], k["invalid"])))
    ok = lambda s: bool(core._APPROVED_BY_RE.search(s))
    check("'none yet — will ask' is not an approval; 'None Smith — \"ok\"' is", not ok("**Approved-by**: none yet — will ask") and not ok("**Approved-by**: none required — size M") and ok('**Approved-by**: None Smith — "ok"') and ok("**Approved-by**: None Smith — pr:12"))
    rnd = "# R\n\n## Round 1 — d — review:codex · model: m\n\n**Verdict**: READY\n**Reviewed-commit**: abc1234\n"
    close = "# Close\n\n## Facts\n- Gate: passed 2026-12-08T10:00:00+00:00 at abc1234\n\n## Architecture Decisions\nnone\n"
    base = {"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/spec.md": "# S\n**Size**: M\n- **AC-001** (FR-001) x — Verify: unit\n", "specs/f/plan.md": "# P\n",
            "specs/f/tasks.md": "- [x] T001 a\n", "specs/f/review-final.md": rnd, "specs/f/close.md": close,
            "specs/f/acceptance.md": "# A\n\n## Round 1 — d\n\n**Result**: PASS\n**Commit**: abc1234\n"}
    with project({**base, "specs/f/tasks.md": "- [x] T001 a\n- [ ] T002 added after the close\n"}):
        check("a stamped close with a task added and not done is not closed", state._derive("f")["status"] == "close-blocked")
    with project({**base, "specs/f/acceptance.md": base["specs/f/acceptance.md"] + "\n## Round 2 — d\n\n**Result**: FAIL\n**Commit**: abc1235\n"}):
        check("a stamped close with a later failing acceptance round is not closed", state._derive("f")["status"] == "close-blocked")
    with project(base):
        check("a stamped close with nothing reopened is closed", state._derive("f")["status"] == "closed")
    unstamped = {**base, "specs/f/close.md": "# Close\n\n## Facts\n- none\n\n## Architecture Decisions\nnone\n", "specs/merge-checklist.md": "test_freeze: off\nchecks:\n  types: phase → mypy src\n",
                 "specs/f/evidence/phase-1-check-types.txt": "RESULT: FAIL\n"}
    with project(unstamped):
        s = state._derive("f")
        check("a close refused for a FAILED check is close-blocked (a failed file proves the check was there)", s["status"] == "close-blocked" and any("types" in p for p in s["close_blocked"]), str(s["close_blocked"]))
    with project({"specs/f/spec.md": "# S\n", "specs/f/decisions.md": "| D-004 | 2026-12-01 | ruling | Phase 2 | use list[int] or tuple? | list | tuple | user: \"list\" | — |\n"}):
        check("a ruling whose text holds a bracket is still a ruling", "D-004" in review._change_record_md(Path("specs/f")))

def test_five_gaps():
    print("\n═══ five gaps: freeze under regulated, result files, regulated M, one page for the auditor ═══")
    from speckit import core, state
    spec = "# S\n**Size**: M\n**Security**: low — x\n- **AC-001** (FR-001) x — Verify: unit\n"
    reg = {"specs/git-conventions.md": "rigor: regulated\n", "specs/f/spec.md": spec}
    def errors(files):
        with project(files):
            return [f["msg"] for f in lint.run_lint("f", state._derive("f")) if f["severity"] == "error"]
    check("regulated: test_freeze: diff is allowed", not any("test_freeze" in m for m in errors({**reg, "specs/merge-checklist.md": "test_freeze: diff\n"})))
    check("regulated: test_freeze: off is still refused", any("test_freeze: off" in m for m in errors({**reg, "specs/merge-checklist.md": "test_freeze: off\n"})))
    with project(reg):
        fd = Path("specs/f")
        check("regulated × M is the normal level", settings._process(fd) == 2 and core.PROCESS_LEVEL["L"]["regulated"] == 3 and core.PROCESS_LEVEL["S"]["regulated"] == 2)
        check("…with the lite pre-implement review at Security low", settings._pre_review(fd)[0] == "lite")
        Path("specs/f/spec.md").write_text(spec.replace("low", "medium"))
        check("…and the full one when the security level is medium or high", settings._pre_review(fd)[0] == "full", str(settings._pre_review(fd)))
    with project({"specs/git-conventions.md": "rigor: standard\n", "specs/f/spec.md": spec.replace("low", "medium")}):
        check("standard × M with Security medium keeps the lite review", settings._pre_review(Path("specs/f"))[0] == "lite")
    base = {"specs/git-conventions.md": "rigor: standard\n", "specs/merge-checklist.md": "test_freeze: off\n", "specs/f/spec.md": spec, "specs/f/tasks.md": "- [x] T001 [TEST] [AC-001] t — tests/a_test.py\n"}
    with project({**base, "specs/f/evidence/feature-green.trx": "x" * 150_000, "specs/f/evidence/feature-red.txt": "1 failed\n"}):
        msgs = [f["msg"] for f in lint.run_lint("f", state._derive("f"))]
        check("a large result file in evidence/ is reported: the run is read, not committed", any("feature-green.trx" in m and "not committed" in m for m in msgs), str(msgs))
    with project({**base, "specs/f/evidence/feature-red.txt": "1 failed\n", "specs/f/evidence/final-ci.txt": "job unit: passed @ abc1234\n"}):
        msgs = [f["msg"] for f in lint.run_lint("f", state._derive("f"))]
        check("the committed CI summary stands for the passing run", not any("-green" in m for m in msgs), str(msgs))
    facts = "## Facts\n- CI runs: ci:816\n- Implemented by: claude"
    with project({**reg, "specs/f/review-final.md": "# R\n"}):
        md = review._change_record_md(Path("specs/f"), facts)
        check("regulated: the change-record draft carries the facts — one page for the auditor", "## Facts" in md and "ci:816" in md and "`close.md` § Facts" not in md, md)
    with project({"specs/git-conventions.md": "rigor: standard\n", "specs/f/spec.md": spec}):
        md = review._change_record_md(Path("specs/f"), facts)
        check("other rigors: the facts stay in close.md and the record points at them", "## Facts" not in md and "`close.md` § Facts" in md)


def test_duplicate_adr_numbers():
    print("\n═══ ADR numbers: two files with one number (parallel worktrees) are caught ═══")
    from speckit import project as proj, state
    base = {"specs/git-conventions.md": "rigor: standard\nadr_dir: docs/adr\n", "specs/f/spec.md": "# S\n**Size**: M\n",
            "docs/adr/README.md": "# index\n", "docs/adr/0030-a.md": "# a\n", "docs/adr/0031-task-cache.md": "# b\n"}
    with project(base):
        check("distinct numbers: nothing reported", settings._duplicate_adr_numbers() == {})
        check("distinct numbers: no lint finding", not [f for f in lint.run_lint("f", state._derive("f")) if "share a number" in f["msg"]])
    with project({**base, "docs/adr/0031-board-layout.md": "# c\n"}):
        check("the duplicate is named with both files", settings._duplicate_adr_numbers() == {"0031": ["0031-board-layout.md", "0031-task-cache.md"]})
        found = [f for f in lint.run_lint("f", state._derive("f")) if "share a number" in f["msg"]]
        check("an open feature gets a lint error", len(found) == 1 and found[0]["severity"] == "error" and "0031-board-layout.md" in found[0]["msg"], str(found))
        check("project status hints at it", any("share a number" in h for h in proj.project_report()["hints"]))
    with project({**base, "docs/adr/0031-board-layout.md": "# c\n", "specs/f/close.md": "# C\n\n## Facts\n"}):
        check("a closed feature is not asked to renumber", not [f for f in lint.run_lint("f", state._derive("f")) if "share a number" in f["msg"]])
    with project({"specs/git-conventions.md": "rigor: standard\nadr_dir: none\n", "specs/f/spec.md": "# S\n"}):
        check("no ADR directory: nothing to check", settings._duplicate_adr_numbers() == {})


def discovery_report_stage(rs):
    return rs.discovery_report("001-driver")["stage"]


def test_discovery_state():
    print("\n═══ Discovery: stage and cycle derived from the files, lint of findings / rulings / spikes ═══")
    import json, server
    from speckit import project as proj, discovery as rs
    conv = {"specs/git-conventions.md": "rigor: standard\ndiscovery_dir: specs/discovery\n"}
    R = "specs/discovery/001-driver/"
    brief = "# Discovery: driver\n\n**Id**: 001-driver · **Status**: design · **Owner**: K\n\n## Question\nq\n"
    design = "# Driver — Design\n\n## 3. Design\nprose\n\n```text\n{ \"step\": \"plan\" }\n```\n"
    def review(*rounds):
        return "# Discovery review\n\n" + "\n".join(rounds)
    def rnd(n, cycle, kind, body):
        return f"## Round {n} — 2026-12-0{n} — cycle {cycle} — {kind} — devil's advocate: review:hermes · model: gpt\n\n{body}\n"
    FH = "| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |\n|----|----|----|----|----|----|----|\n"
    ok_round = rnd(1, 1, "D2 design", FH + "| F1 | blocking | §3 | wrong key | merge-checklist.md — true | accept | §3 |\n| F2 | major | §5 | risk | — | owner ruling → DD-001 | §5 |\n")
    decisions = "| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |\n|---|---|---|---|---|---|---|---|---|\n| DD-001 | 2026-12-09 | ruling | D2 | shared numbers? | accepted risk | lock | user: \"first commit wins\" | — |\n"
    SH = "| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |\n|----|----|----|----|----|----|----|----|\n"
    def spikes(*cycles):
        return "# Spikes\n\n" + "\n".join(cycles)
    def cyc(n, rows, approved='K — "go" — 2026-12-09'):
        return f"## Cycle {n} — 2026-12-09\n\n{SH}{rows}\n**Approved-by**: {approved}\n"

    with project({"specs/git-conventions.md": "rigor: standard\n"}):
        check("no discovery_dir: the tool says so", "error" in rs.discovery_report("001-driver") and rs.list_discoveries() == [])
    with project({**conv, R + "notes.txt": "x"}):
        st = rs.discovery_report("001-driver")
        check("no brief: D1 frame", st["stage"] == "D1 frame" and st["cycle"] == 1, str(st))
        check("next discovery id counts the folders", rs.next_discovery_id() == "002")
    with project({**conv, R + "brief.md": brief}):
        check("brief only: D2 design (draft)", rs.discovery_report("001-driver")["stage"] == "D2 design")
    with project({**conv, R + "brief.md": brief, R + "design.md": design}):
        st = rs.discovery_report("001-driver")
        check("design without a devil's advocate round: still D2", st["stage"] == "D2 design" and "devil" in st["next"], str(st))
        check("devil's advocate by rigor: standard → other-model", st["devils_advocate"] == "other-model")
    open_round = rnd(1, 1, "D2 design", FH + "| F1 | blocking | §3 | wrong key | | | |\n")
    with project({**conv, R + "brief.md": brief, R + "design.md": design, R + "review.md": review(open_round)}):
        st = rs.discovery_report("001-driver")
        check("a blocking finding without an outcome keeps D2 and is a lint error", st["stage"] == "D2 design" and any("F1" in e and "outcome" in e for e in st["errors"]), str(st))
    accepted_not_applied = rnd(1, 1, "D2 design", FH + "| F1 | blocking | §3 | wrong key | merge-checklist.md — true | accept | |\n")
    with project({**conv, R + "brief.md": brief, R + "design.md": design, R + "review.md": review(accepted_not_applied)}):
        st = rs.discovery_report("001-driver")
        check("a blocking finding accepted but not yet applied (Applied in empty) keeps D2", st["stage"] == "D2 design" and "F1" in st["next"], str(st))
    rejected = rnd(1, 1, "D2 design", FH + "| F1 | blocking | §3 | wrong key | merge-checklist.md — false | reject: the file says otherwise | |\n")
    with project({**conv, R + "brief.md": brief, R + "design.md": design, R + "review.md": review(rejected)}):
        check("a rejected blocking finding needs no Applied in", discovery_report_stage(rs) == "D3 spike plan")
    base = {**conv, R + "brief.md": brief, R + "design.md": design, R + "review.md": review(ok_round), R + "decisions.md": decisions}
    with project(base):
        st = rs.discovery_report("001-driver")
        check("findings settled, no spike plan: D3", st["stage"] == "D3 spike plan" and not st["errors"], str(st))
    with project({**base, R + "decisions.md": "# none\n"}):
        check("a finding that cites a ruling the decisions file does not hold is an error", any("DD-001" in e for e in rs.discovery_report("001-driver")["errors"]))
    with project({**base, R + "decisions.md": decisions.replace('user: "first commit wins"', "user")}):
        check("a ruling without the owner's quoted words is an error", any("DD-001" in e and "quote" in e for e in rs.discovery_report("001-driver")["errors"]))
    with project({**base, R + "spikes.md": spikes(cyc(1, "| SP-001 | cwd? | H · A | /proc | probe | ½ day | planned | |\n", approved="[owner]"))}):
        check("a spike plan the owner has not approved: still D3", rs.discovery_report("001-driver")["stage"] == "D3 spike plan")
    plan = spikes(cyc(1, "| SP-001 | cwd? | H · A | /proc | probe | ½ day | confirmed | §3 changed |\n| SP-002 | guard? | H · A | run | plugin | ½ day | planned | |\n"))
    with project({**base, R + "spikes.md": plan, R + "spikes/SP-001-cwd.md": "# SP-001\n"}):
        st = rs.discovery_report("001-driver")
        check("a planned spike: D4, and it is named", st["stage"] == "D4 spikes" and st["next_spike"] == "SP-002" and st["next_spike_id"] == "SP-003", str(st))
        check("spike counts", st["spikes"]["confirmed"] == 1 and st["spikes"]["planned"] == 1)
    with project({**base, R + "spikes.md": plan}):
        check("a finished spike without its write-up is an error", any("SP-001" in e and "write-up" in e for e in rs.discovery_report("001-driver")["errors"]))
    done = spikes(cyc(1, "| SP-001 | cwd? | H · A | /proc | probe | ½ day | confirmed | §3 changed |\n| SP-002 | guard? | H · A | run | plugin | ½ day | refuted | |\n"))
    files = {R + "spikes/SP-001-cwd.md": "# SP-001\n", R + "spikes/SP-002-guard.md": "# SP-002\n"}
    with project({**base, **files, R + "spikes.md": done}):
        st = rs.discovery_report("001-driver")
        check("all spikes finished: D5 reconcile", st["stage"] == "D5 reconcile", str(st))
        check("a finished spike without a consequence is an error", any("SP-002" in e and "consequence" in e for e in st["errors"]))
    done = done.replace("| refuted | |", "| refuted | §7 rewritten |")
    ready = rnd(2, 1, "D5 readiness", "**Verdict**: READY-WITH-RISKS\n")
    with project({**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready)}):
        st = rs.discovery_report("001-driver")
        check("a READY verdict: D6 hand-off", st["stage"] == "D6 hand-off" and st["verdict"] == "READY-WITH-RISKS" and not st["errors"], str(st))
        rep = proj.project_report()
        check("project status lists the discovery and hints at the hand-off", rep["discoveries"][0]["stage"] == "D6 hand-off" and any("001-driver" in h and "epic" in h for h in rep["hints"]), str(rep["hints"]))
    with project({**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready, rnd(3, 1, "D2 design", ""))}):
        st = rs.discovery_report("001-driver")
        check("a design round after the readiness round makes the verdict stale: back to D5", st["stage"] == "D5 reconcile" and st["verdict"] is None and "round 3" in st["next"], str(st))
    with project({**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready, rnd(3, 1, "D2 design", ""), rnd(4, 1, "D5 readiness", "**Verdict**: READY-FOR-EPIC\n"))}):
        check("a new readiness round after it counts again", rs.discovery_report("001-driver")["stage"] == "D6 hand-off")
    with project({**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, rnd(2, 1, "D5 readiness", "**Verdict**: NOT-READY\n"))}):
        st = rs.discovery_report("001-driver")
        check("NOT-READY: a new cycle must be opened", st["stage"] == "reopen" and "Refinements" in st["next"], str(st))
    accepted = brief.replace("**Status**: design", "**Status**: accepted")
    with project({**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready), R + "brief.md": accepted}):
        check("accepted after a READY verdict: done", rs.discovery_report("001-driver")["stage"] == "accepted")
    with project({**base, **files, R + "spikes.md": done, R + "brief.md": accepted}):
        check("accepted without a READY verdict is an error", any("accepted" in e for e in rs.discovery_report("001-driver")["errors"]))
    # a second cycle: the owner refines after the spikes
    refined = brief + "\n## Refinements\n| Cycle | Date | Refinement or new constraint | Ruling |\n|---|---|---|---|\n| 2 | 2026-12-11 | must run offline | DD-001 |\n"
    c1 = {**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready), R + "brief.md": refined}
    with project(c1):
        st = rs.discovery_report("001-driver")
        check("a refinement row opens cycle 2 at D2 — the old verdict no longer counts", st["cycle"] == 2 and st["stage"] == "D2 design" and st["verdict"] is None, str(st))
    r3 = rnd(3, 2, "D2 design", FH + "| F3 | major | §4 | offline path | — | accept | §4 |\n")
    with project({**c1, R + "review.md": review(ok_round, ready, r3)}):
        check("cycle 2 reviewed, no cycle 2 spike plan: D3", rs.discovery_report("001-driver")["stage"] == "D3 spike plan")
    inval = done.replace("| confirmed | §3 changed |", "| invalidated | |")
    c2 = spikes(inval.split("# Spikes\n\n", 1)[1], cyc(2, "| SP-003 | offline? | H · A | run | probe | ½ day | planned | |\n"))
    with project({**c1, R + "review.md": review(ok_round, ready, r3), R + "spikes.md": c2}):
        st = rs.discovery_report("001-driver")
        check("cycle 2 spike planned: D4 with SP-003", st["stage"] == "D4 spikes" and st["next_spike"] == "SP-003", str(st))
        check("an invalidated spike must be re-run or dropped", any("SP-001" in e and "invalidated" in e for e in st["errors"]))
    with project({**base, R + "design.md": design + "\n```python\ndef run(): pass\n```\n"}):
        check("code in design.md is a warning", any("python" in w for w in rs.discovery_report("001-driver")["warnings"]))
    for cited in ("reviewing 2b3527a..ef1c42f", "applied in `687cb53`", "(commit `1d73b25`)"):
        with project({**base, R + "review.md": review(ok_round) + "\n" + cited + "\n"}):
            check(f"a commit cited in the record is a warning: {cited}", any("cites a commit" in w for w in rs.discovery_report("001-driver")["warnings"]))
    with project({**base, R + "review.md": review(ok_round) + "\nsee round 3, F12, DD-004 and `decided` in §2.4\n"}):
        check("rounds, findings, rulings and plain words are not commits", not any("cites a commit" in w for w in rs.discovery_report("001-driver")["warnings"]))
    # the hand-off distils design.md; design-history.md keeps the annotated text
    handed = {**base, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready)}
    with project(handed):
        st = rs.discovery_report("001-driver")
        check("D6 without a distilled design: the next step says to distil", "distil" in st["next"] and not any("distil" in w for w in st["warnings"]), str(st))
    with project({**handed, R + "brief.md": accepted}):
        check("accepted without a distilled design is a warning", any("without a distilled design" in w for w in rs.discovery_report("001-driver")["warnings"]))
    annotated = design + "\n| ID | In 1.0 |\n|---|---|\n| SC-01 | the loop (F12) |\n| SC-02 | the adapters |\n\n- **DAC-01** it runs\n"
    clean = "# Design\n> **Distilled**: 2026-12-11 from design-history.md — checked by claude · claude-opus-5-5\n\n| ID | In 1.0 |\n|---|---|\n| SC-01 | the loop |\n| SC-02 | the adapters |\n\n- **DAC-01** it runs\n"
    dist = {**handed, R + "design-history.md": annotated, R + "design.md": clean}
    with project(dist):
        st = rs.discovery_report("001-driver")
        check("a distilled design with every row, no finding id and a checker is clean", st["stage"] == "D6 hand-off" and "distil" not in st["next"] and not st["errors"] and all("appetite" in w for w in st["warnings"]), str(st))
    with project({**dist, R + "design.md": clean.replace("| SC-02 | the adapters |\n", "")}):
        check("a scope row lost in the distillation is an error", any("SC-02" in e and "distillation" in e for e in rs.discovery_report("001-driver")["errors"]))
    with project({**dist, R + "design.md": clean.replace("the loop", "the loop (F12)")}):
        check("a finding id left in the distilled design is a warning", any("F12" in w for w in rs.discovery_report("001-driver")["warnings"]))
    with project({**dist, R + "design.md": clean.replace("checked by claude · claude-opus-5-5", "checked by [agent · model]")}):
        check("a distilled design without a named checker is a warning", any("names no checker" in w for w in rs.discovery_report("001-driver")["warnings"]))
    row2 = '| DD-002 | 2026-12-10 | ruling | D2 | keep it? | Cut: DD-001 reversed, the risk of DD-009 accepted again | keep | user: "cut it" | — |\n'
    with project({**dist, R + "decisions.md": decisions + row2}):
        ws = rs.discovery_report("001-driver")["warnings"]
        check("a reversed ruling not listed under Superseded is a warning — only the reversed one", any("DD-001" in w and "Superseded" in w for w in ws) and not any("DD-009" in w for w in ws), str(ws))
    sup = "\n## Superseded\n\n| Ruling | By | What still stands |\n|---|---|---|\n| DD-001 | DD-002 | nothing |\n"
    with project({**dist, R + "decisions.md": decisions + row2 + sup}):
        st = rs.discovery_report("001-driver")
        check("listed under Superseded: no warning, and the table's rows are not rulings to quote", all("appetite" in w for w in st["warnings"]) and not st["errors"], str(st))
    d_, n_ = rs.superseded("| DD-005 | d | ruling | D2 | q | No. DD-003 is superseded by DD-004, reversing DD-002 | a | s | — |\n")
    check("superseded(): ids before a passive word, after an active one", n_ == {"DD-003": "DD-005", "DD-002": "DD-005"}, str(n_))
    with project({"specs/git-conventions.md": "rigor: regulated\ndiscovery_dir: specs/discovery\n", **{k: v for k, v in base.items() if k != "specs/git-conventions.md"}, **files, R + "spikes.md": done, R + "review.md": review(ok_round, ready)}):
        st = rs.discovery_report("001-driver")
        check("regulated: a READY verdict needs a named approver; devil's advocate other-family", any("Approved-by" in e for e in st["errors"]) and st["devils_advocate"] == "other-family", str(st))
    with project({**conv.copy(), "specs/git-conventions.md": "discovery_dir: specs/discovery\ndiscovery_da: other-agent\n", R + "brief.md": brief.replace("design ·", "dropped ·")}):
        st = rs.discovery_report("001-driver")
        check("discovery_da is read; a dropped discovery is dropped", st["devils_advocate"] == "other-agent" and st["stage"] == "dropped", str(st))
    # hand-off coverage: what the design promised must reach the epic that names it
    # dz keeps the earlier spelling (`In V1`) on purpose: both spellings are read
    dz = ("# Driver — Design\n\n## 2. Scope by version\n| ID | In V1 | Later |\n|---|---|---|\n| SC-01 | run loop | caps |\n| SC-02 | hooks | |\n\n"
          "## 7. Acceptance criteria for V1\n- **DAC-01** parallel isolation\n- **DAC-02** named locking\n")
    dec2 = decisions + "| DD-002 | 2026-12-09 | ruling | D2 | sync? | merge only | rebase | user: \"merge only\" | — |\n"
    sp = spikes(cyc(1, "| SP-001 | cwd? | H · A | /proc | probe | ½ day | confirmed | §3 changed |\n| SP-002 | limit? | H · A | run | wait | ½ day | deferred | probe in the adapter feature |\n"))
    handed = {**base, R + "design.md": dz, R + "decisions.md": dec2, R + "spikes.md": sp, R + "spikes/SP-001-cwd.md": "# SP-001\n",
              R + "review.md": review(ok_round, ready), R + "brief.md": accepted, "specs/git-conventions.md": "rigor: standard\ndiscovery_dir: specs/discovery\nepics_dir: specs/epics\n"}
    E = "specs/epics/010-driver/"
    with project(handed):
        st = rs.discovery_report("001-driver")
        check("accepted with no epic yet: no hand-off errors", st["stage"] == "accepted" and st["handoff"] is None and not st["errors"], str(st))
    with project({**handed, E + "epic.md": "# Epic\n**Discovery**: 001-driver\n- **EAC-001** isolation (DAC-01)\n"}):
        st = rs.discovery_report("001-driver")
        check("the epic is found by its **Discovery**: line", st["handoff"]["epic"] == "010-driver", str(st["handoff"]))
        check("an acceptance criterion the epic does not carry is an error", any("DAC-02" in e for e in st["errors"]) and not any("DAC-01" in e for e in st["errors"]), str(st["errors"]))
        check("scope rows, rulings and deferred spikes wait for the epic's plan and features", not any(x in e for e in st["errors"] + st["warnings"] for x in ("SC-0", "DD-00", "SP-002")))
    full = {**handed, E + "epic.md": "# Epic\n**Discovery**: 001-driver\n- **EAC-001** isolation (DAC-01)\n- **EAC-002** locking (DAC-02)\n",
            E + "plan.md": "# Plan\nED-001 accepted risk (DD-001)\n", E + "features.md": "| # | Feature |\n|---|---|\n| 1 | run loop (SC-01) |\n"}
    with project(full):
        st = rs.discovery_report("001-driver")
        check("a 1.0 scope row with no feature is an error", any("SC-02" in e for e in st["errors"]) and not any("SC-01" in e for e in st["errors"]), str(st["errors"]))
        check("a deferred spike no feature picks up is an error", any("SP-002" in e for e in st["errors"]))
        check("a ruling the epic plan does not cite is a warning", any("DD-002" in w for w in st["warnings"]) and not any("DD-001" in w for w in st["warnings"]), str(st["warnings"]))
    with project({**full, E + "features.md": "| # | Feature |\n|---|---|\n| 1 | run loop (SC-01) |\n| 2 | adapters — probe SP-002 |\n", E + "epic.md": full[E + "epic.md"] + "\nOut of scope: SC-02 dropped — owner: \"later\"\n", E + "plan.md": "DD-001 DD-002\n"}):
        st = rs.discovery_report("001-driver")
        check("covered, or dropped in the epic by name: clean (only the missing appetite and the undistilled design are warned about)", not st["errors"] and all("appetite" in w or "distilled" in w for w in st["warnings"]) and st["handoff"]["uncovered"] == [], str(st))
    with project({**handed, R + "design.md": design, R + "brief.md": brief}):
        st = rs.discovery_report("001-driver")
        check("a design without DAC / SC ids at hand-off: a warning that coverage cannot be checked", any("DAC" in w for w in st["warnings"]), str(st["warnings"]))
    # scope control: appetite, must / could, defer and accept-risk, the cut round
    capped = brief.replace("## Question", "**Appetite**: 3 weeks · **1.0 scope cap**: 2 rows\n\n## Question")
    dscope = ("# D\n\n## 2. Scope by version\n| ID | In 1.0 | Priority | Origin | Cost | Later |\n|---|---|---|---|---|---|\n"
              "| SC-01 | run loop | must | brief | 1 w | |\n| SC-02 | hooks | must | brief | 1 w | |\n| SC-03 | FIFO locks | {p3} | DD-040 | 3 d | |\n\n## 7. Acceptance criteria for 1.0\n- **DAC-01** x\n")
    with project({**conv, R + "brief.md": capped, R + "design.md": dscope.format(p3="must")}):
        st = rs.discovery_report("001-driver")
        check("three must rows against a cap of two is an error", st["scope"] == {"must": 3, "could": 1 - 1, "cap": 2, "over": True} and any("appetite" in e for e in st["errors"]), str(st.get("scope")) + str(st["errors"]))
    with project({**conv, R + "brief.md": capped, R + "design.md": dscope.format(p3="could")}):
        st = rs.discovery_report("001-driver")
        check("a could row does not count against the cap", st["scope"] == {"must": 2, "could": 1, "cap": 2, "over": False} and not any("appetite" in e for e in st["errors"]), str(st.get("scope")))
    with project({**conv, R + "brief.md": brief, R + "design.md": design}):
        check("no appetite, no scope table: nothing reported", rs.discovery_report("001-driver")["scope"]["cap"] is None and not rs.discovery_report("001-driver")["errors"])
    for word in ("defer → a [SEAM] probe in the adapter feature; fallback: pause", "accept-risk → DD-001"):
        r1 = rnd(1, 1, "D2 design", FH + f"| F1 | blocking | §3 | true but not needed in 1.0 | code — true | {word} | |\n")
        with project({**conv, R + "brief.md": brief, R + "design.md": design, R + "review.md": review(r1)}):
            check(f"a blocking finding settled as '{word.split()[0]}' needs no Applied in", rs.discovery_report("001-driver")["stage"] == "D3 spike plan")
    three = brief + "\n## Refinements\n| Cycle | Date | Refinement | Ruling |\n|---|---|---|---|\n| 2 | 2026-12-10 | a | DD-001 |\n| 3 | 2026-12-11 | b | DD-001 |\n"
    r3 = rnd(3, 3, "D2 design", FH + "| F9 | minor | §1 | x | — | accept | §1 |\n")
    with project({**base, R + "brief.md": three, R + "review.md": review(ok_round, r3)}):
        st = rs.discovery_report("001-driver")
        check("from the third cycle a cut round is due before anything else", st["stage"] == "D2 design" and "cut round" in st["next"], str(st))
    cut = rnd(4, 3, "D2 cut", FH + "| F10 | major | §2 | SC-03 is not needed for the goal | brief — true | accept | §2 |\n")
    with project({**base, R + "brief.md": three, R + "review.md": review(ok_round, r3, cut)}):
        check("a cut round in the cycle lets it go on", rs.discovery_report("001-driver")["stage"] == "D3 spike plan")
    handed2 = {**handed, R + "design.md": dz.replace("| ID | In V1 | Later |\n|---|---|---|\n| SC-01 | run loop | caps |\n| SC-02 | hooks | |", "| ID | In V1 | Priority | Later |\n|---|---|---|---|\n| SC-01 | run loop | must | caps |\n| SC-02 | hooks | could | |")}
    with project({**handed2, E + "epic.md": full[E + "epic.md"], E + "plan.md": "DD-001 DD-002\n", E + "features.md": "| # | Feature |\n|---|---|\n| 1 | run loop (SC-01) |\n| 2 | adapters — probe SP-002 |\n"}):
        st = rs.discovery_report("001-driver")
        check("the hand-off requires the must rows only — a could row the epic leaves out is not an error", not any("SC-02" in e for e in st["errors"]), str(st["errors"]))
    tpl = Path(__file__).resolve().parent.parent / "src" / "templates"
    raw = {R + f"{n}.md": (tpl / f"discovery-{n}-template.md").read_text() for n in ("brief", "design", "review", "spikes")}
    with project({**conv, **raw}):
        st = rs.discovery_report("001-driver")
        check("untouched templates: the example round and rows count for nothing — D2, no errors", st["stage"] == "D2 design" and not st["errors"] and st["next_spike_id"] == "SP-001", str(st))
    check("the tool rejects a path as an id", "error" in json.loads(server.discovery_status("../x")))


def _g(*args):
    import subprocess
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], check=True, capture_output=True)


def _closed_feature_commit(f, size="S", extra=None, msg=None):
    files = {f"specs/{f}/spec.md": f"# Spec\n\n**Size**: {size} — x\n", f"specs/{f}/close.md": "# Close\n\n## Architecture Decisions\n\nnone\n", **(extra or {})}
    for path, text in files.items():
        p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    _g("add", "-A"); _g("commit", "-q", "-m", msg or f"feat: {f} - all of it")


def test_loop_report():
    print("\n═══ loop report: kinds, the feature's commits, classes, the facts line, sizes ═══")
    import re, time
    from speckit import loop, state
    cases = [("spec(phase-1-3): f spec, plan, tasks", "design"), ("spec(phase-1): f spec", "design"), ("spec(phase-1.5): f clarifications", "design"),
             ("spec(phase-2): f plan", "design"), ("spec(phase-3): f tasks", "design"),
             ("spec(phase-2): f bugfix plan (BUG-001)", "fix"), ("spec(phase-3): f bugfix tasks (BUG-001)", "fix"),
             ("spec(review): f review findings", "pre-implement review"), ("spec(review): f final review (verdict: READY)", "final review"),
             ("feat: f Phase 1 - x", "implement"), ("fix: f BF-001 - x", "fix"), ("spec(phase-5): f acceptance round 2 (PASS 3/3)", "acceptance"),
             ("spec(phase-5): f bug log", "bug log"), ("spec(phase-5): f the owner confirms D-002", "ruling"), ("spec(phase-6): f close (health: 100%)", "close"),
             ("chore: f sync with main", "other"), ("spec(refresh): f reconcile artifacts", "other"), ("docs: f x", "other")]
    bad = [(s, k, loop._kind(s)) for s, k in cases if loop._kind(s) != k]
    check("kinds by subject prefix: every row of the plan's table, bugfix plan / tasks as fix, other for the rest", not bad, str(bad))
    n = loop._names_feature
    check("a commit is the feature's when the feature is the first word after the prefix's colon",
          n("feat: 001-x - y", "001-x") and n("spec(phase-6): 001-x close", "001-x") and n("fix: [001-x] BF-1", "001-x")
          and not n("chore: 002-y sync with feat/001-x", "001-x") and not n("spec(epic): 001-x-epic plan", "001-x")
          and not n("feat: 001-xy - z", "001-x") and not n("Merge pull request #1 from a/feat/001-x", "001-x"))
    check("a copy of a commit on another ref (same author time and subject) is counted once",
          len(loop._dedup([("a", 1, "feat: f - x"), ("b", 1, "feat: f - x"), ("c", 2, "fix: f - y")])) == 2)
    conv = {"adr_dir": "docs/adr", "design_dir": "docs/design", "changelog": "CHANGELOG.md"}
    want = {"specs/f/spec.md": "paperwork", "specs/epics/e/plan.md": "paperwork", "docs/adr/0001-x.md": "documentation", "docs/design/m.md": "documentation",
            "AGENTS.md": "documentation", "CHANGELOG.md": "documentation", "sub/AGENTS.md": "product", "README.md": "product", "docs/notes.md": "product",
            "checks/probe.py": "test", "tests/a.py": "test", "test/a.py": "test", "Tests/a.cs": "test", "src/Foo.Tests/Bar.cs": "test", "src/UnitTests/A.cs": "test",
            "test_x.py": "test", "src/x_test.go": "test", "web/a.test.ts": "test", "web/a.spec.ts": "test", "src/FooTest.java": "test", "src/BarTests.cs": "test",
            "src/contest.py": "product", "src/latest.py": "product", "src/attest/a.py": "product"}
    got = {p: loop._path_class(p, conv, {"checks/probe.py"}) for p in want}
    check("classes: paperwork, workflow documentation by the conventions' keys (agents file default AGENTS.md), test by [TEST] task and by name, product",
          got == want, str({p: (got[p], want[p]) for p in want if got[p] != want[p]}))
    got = {p: loop._path_class(p, {}, set()) for p in ("CHANGELOG.md", "docs/design/m.md", "docs/adr/1.md", "AGENTS.md")}
    check("a documentation key that is not set names nothing (the agents file keeps its default)",
          got == {"CHANGELOG.md": "product", "docs/design/m.md": "product", "docs/adr/1.md": "product", "AGENTS.md": "documentation"}, str(got))
    counts = {k: 0 for k in loop.KINDS}; counts.update({"design": 1, "implement": 2, "fix": 3})
    line = loop._facts_line(counts)
    check("the facts line reads back, and one line per close is summed",
          line.startswith("- Commits by kind: design 1 · pre-implement review 0 · implement 2") and line.endswith("(before the close commit)")
          and loop._facts_counts(line + "\n") == counts and loop._facts_counts(f"x\n{line}\n\n{line}\n")["fix"] == 6 and loop._facts_counts("no line\n") is None, line)
    check("AC-005 the measured tier by file count follows the sizing table",
          [loop._measured_tier(n) for n in (0, 6, 7, 25, 26)] == ["S", "S", "M", "M", "L"])

    with project({"specs/git-conventions.md": "branch_source: main\nadr_dir: docs/adr\n"}):
        _g("init", "-q", "-b", "main"); _g("add", "-A"); _g("commit", "-q", "-m", "base")
        _g("checkout", "-q", "-b", "feat/fx")
        _closed_feature_commit("fx", "S", {**{f"src/m{i}.py": "x\n" for i in range(28)}, "tests/t1.py": "t\n", "web/a.spec.ts": "t\n",
                                           "AGENTS.md": "a\n", "docs/adr/0001-x.md": "d\n"})
        _g("checkout", "-q", "main"); _g("merge", "-q", "--no-ff", "feat/fx", "-m", "Merge feat/fx")
        sha = __import__("subprocess").run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        st0 = {k: v for k, v in state._derive("fx").items() if k != "derived_at"}
        lint0 = lint.run_lint("fx", state._derive("fx"))
        r = loop.loop_report("fx")["features"][0]
        st1 = {k: v for k, v in state._derive("fx").items() if k != "derived_at"}
        check("AC-005 declared S, 30 product and test files changed: measured L; paperwork and documentation not counted",
              r["size"] == {"declared": "S", "measured": "L", "files": 30, "source": f"merge commit {sha}"}, str(r["size"]))
        check("AC-005 the report changes no phase, gate or lint result", st0 == st1 and lint0 == lint.run_lint("fx", state._derive("fx")))
        (Path("specs/git-conventions.md")).write_text("branch_source: nope\n")
        r = loop.loop_report("fx")["features"][0]
        check("a base branch that does not exist: lines 'no commits found', commits still read from git",
              r["lines"] == {"missing": "no commits found"} and r["commits"]["source"] == "git", str(r))
        _g("checkout", "-q", "-b", "trunk")
        Path("specs/git-conventions.md").write_text("branch_source: trunk\n")
        for i in range(30):
            _closed_feature_commit(f"p{i:02}", "M", {f"src/p{i}.py": "x\n"})
        t0 = time.time(); rep = loop.loop_report(); took = time.time() - t0
        check("31 closed features reported in under 10 s", len(rep["features"]) == 31 and took < 10, f"{took:.1f} s, {len(rep['features'])}")
    rnd = "\n## Round {n} — 2026-10-26 — review:hermes · model: m-1\n\n**Verdict**: {v}\n**Reviewed-commit**: {c}\n"
    for label, rows, want_all, want_cap in (
            ("a passing round followed by another", [("NOT READY", "a"), ("READY-WITH-FOLLOWUPS", "b"), ("READY", "c")], 3, 1),
            ("two passing rounds on different commits", [("READY", "a"), ("READY", "b")], 2, 1),
            ("a reopen", [("NOT READY", "a"), ("READY", "b"), ("NOT READY", "c"), ("READY", "d")], 4, 2),
            ("an owner round on the same commit", [("NOT READY", "a"), ("AWAITING-OWNER", "b"), ("READY", "b")], 2, 2)):
        text = "# Final review\n" + "".join(rnd.format(n=i + 1, v=v, c=c * 7) for i, (v, c) in enumerate(rows))
        with project({"specs/fr/spec.md": "# Spec\n", "specs/fr/close.md": "# Close\n", "specs/fr/review-final.md": text}):
            got = loop.loop_report("fr")["features"][0]["rounds"]
            check(f"closed feature, {label}: the report counts the rounds of every cycle that reviewed code ({want_all}); the review cap still counts its own cycle ({want_cap})",
                  got["final_review"] == len(rows) and got["reviewed_code"] == want_all and review._code_rounds(Path("specs/fr")) == want_cap, str(got))
    check("the base is the remote's branch when the clone has it, else the local one, else none",
          [loop._base_ref({"branch_source": "main"}, refs) for refs in ({"refs/remotes/origin/main", "refs/heads/main"}, {"refs/heads/main"}, set())] == ["origin/main", "main", None]
          and loop._base_ref({"branch_source": "dev", "push_remote": "up"}, {"refs/remotes/up/dev"}) == "up/dev")
    check("the feature's branch: by the feature or bugfix prefix, with the reopen suffix, locally or on the push remote",
          [loop._branch("f", {}, refs) for refs in ({"refs/heads/feat/f"}, {"refs/heads/bug/f"}, {"refs/heads/feat/f-bugfixing"}, {"refs/remotes/origin/feat/f"}, {"refs/heads/feat/fx"})]
          == ["feat/f", "bug/f", "feat/f-bugfixing", "origin/feat/f", None]
          and loop._branch("f", {"feature_prefix": "feature", "reopen_suffix": "-again", "push_remote": "up"}, {"refs/remotes/up/feature/f-again"}) == "up/feature/f-again")
    with project({"specs/git-conventions.md": "branch_source: main\n"}):
        _g("init", "-q", "-b", "main"); _g("add", "-A"); _g("commit", "-q", "-m", "base")
        _closed_feature_commit("fz", msg="feat: fz the work (#1)")
        _g("checkout", "-q", "-b", "feat/fz-bugfixing")
        for msg in ("spec(phase-5): fz bug log", "fix: fz BF-001 - x"):
            Path("src/fz.py").parent.mkdir(exist_ok=True); Path("src/fz.py").write_text(msg); _g("add", "-A"); _g("commit", "-q", "-m", msg)
        counts = {k: 0 for k in loop.KINDS}; counts.update({"bug log": 1, "fix": 1})
        check("the close facts' line of a reopen leaves out the squash commit that landed the first cycle, though its subject names the feature",
              loop._close_line("fz") == loop._facts_line(counts), loop._close_line("fz"))
        _g("checkout", "-q", "main")
        for msg in ("spec(phase-1-3): fd spec", "feat: fd - code"):
            Path("specs/fd").mkdir(exist_ok=True); Path("specs/fd/spec.md").write_text(msg); _g("add", "-A"); _g("commit", "-q", "-m", msg)
        counts = {k: 0 for k in loop.KINDS}; counts.update({"design": 1, "implement": 1})
        check("a feature committed on the base itself: the commit that adds its spec stays in the line", loop._close_line("fd") == loop._facts_line(counts), loop._close_line("fd"))
    with project({"specs/fy/spec.md": "# Spec\n", "specs/fy/close.md": "# Close\n", "specs/open/spec.md": "# Spec\n"}):
        rep = loop.loop_report()
        r = rep["features"][0] if rep["features"] else {}
        check("no git: only closed features are listed; the figures read from git carry 'no git', those from the files are reported",
              [x["feature"] for x in rep["features"]] == ["fy"] and r["commits"] == {"missing": "no git"} and r["lines"] == {"missing": "no git"} and r["bugs"]["count"] == 0, str(rep))
    with project():
        check("no closed feature: an empty list and zero totals", loop.loop_report() == {"features": [], "totals": loop.loop_report()["totals"], "rules": loop.RULES}
              and loop.loop_report()["totals"]["features"] == 0)
    importers = [f.name for f in (HERE / "speckit").glob("*.py") if f.stem != "loop" and re.search(r"\bloop\b", "".join(re.findall(r"^\s*(?:from|import) [^\n]+", f.read_text(), re.M)))]
    check("loop sits on top: no speckit module imports it (review stays git-free), the tools file does",
          not importers and "from speckit.loop import" in (HERE / "server.py").read_text(), str(importers))


def main():
    print("═" * 55 + "\n  spec-kit — unit tests of the speckit package\n" + "═" * 55)
    for t in (test_package_shape, test_globs, test_settings_parser, test_freeze_digest, test_artifact_parsers, test_review_rounds, test_epic_files,
              test_fail_closed_parsing, test_rigor_cannot_be_lowered_silently, test_close_gate, test_phase_holds_with_bugs, test_blocked_and_stop, test_cold_evidence, test_scan_and_staleness, test_regulated_lint, test_waivers, test_tool_guard, test_test_integrity, test_existing_projects, test_project_checks, test_change_record_draft, test_lean_evidence_and_ui_acceptance, test_final_review_round, test_recheck_round, test_five_gaps, test_duplicate_adr_numbers, test_discovery_state, test_loop_report):
        try:
            t()
        except Exception as e:                                   # a crash is a failure, with its trace
            import traceback; traceback.print_exc()
            check(f"{t.__name__} crashed: {e}", False)
    print("\n" + "═" * 55 + f"\n  {'FAILURES: ' + str(failures) + ' check(s) failed' if failures else 'All unit tests passed!'}\n" + "═" * 55)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
