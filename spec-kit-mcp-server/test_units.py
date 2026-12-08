#!/usr/bin/env python3
"""Unit tests of the speckit package — the logic behind the MCP tools, imported directly.

No server process and no mcp SDK: these run in well under a second with the system Python and
pin the pure parts (globs, the settings parser, digests, artifact parsers, the rule registries).
Behaviour through the tools is covered by test_workflow.py.

Run:  python3 spec-kit-mcp-server/test_units.py
"""

import ast, os, sys, tempfile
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
    docs = ["README.md", "docs/guide/x.png", "LICENSE", "notes.txt", "doc/a.rst"]
    code = ["src/a.py", "Dockerfile", "docsite/app.ts", "a.mdx.py"]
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
    check("the facts block says 'none' rather than leaving a line out", md.count("\n- ") == 6 and "none cited" in md and "Health" not in md, md)


def test_epic_files():
    print("\n═══ epic files ═══")
    feats = "# F\n\n## Follow-ups\n\n| ID | From feature | Finding | Target |\n|---|---|---|---|\n| FU-001 | 010-a | Q2 | |\n| FU-002 | 010-a | Q3 | row 4 |\n| FU-003 | 011-b | Q1 | [row # / dropped — …] |\n\n## EAC coverage\n| FU-009 | x | y | |\n"
    with project({"e/features.md": feats}):
        rows = epics._epic_followups("e/features.md")
        check("follow-ups: only the section's rows; open until a target is written (a placeholder is not one)", [(r["id"], r["open"]) for r in rows] == [("FU-001", True), ("FU-002", False), ("FU-003", True)], str(rows))
    with project({"specs/git-conventions.md": "epics_dir: ep\n", "ep/010-x/epic.md": "**Feature defaults**: size ≤ M · security >= low · history: on\n", "specs/f/spec.md": "**Epic**: 010-x\n"}):
        check("feature defaults: any subset, ≤ / <= and ≥ / >=", epics._epic_defaults(Path("specs/f")) == {"size": "M", "security": "low", "history": "on"})


def main():
    print("═" * 55 + "\n  spec-kit — unit tests of the speckit package\n" + "═" * 55)
    for t in (test_package_shape, test_globs, test_settings_parser, test_freeze_digest, test_artifact_parsers, test_review_rounds, test_epic_files):
        try:
            t()
        except Exception as e:                                   # a crash is a failure, with its trace
            import traceback; traceback.print_exc()
            check(f"{t.__name__} crashed: {e}", False)
    print("\n" + "═" * 55 + f"\n  {'FAILURES: ' + str(failures) + ' check(s) failed' if failures else 'All unit tests passed!'}\n" + "═" * 55)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
