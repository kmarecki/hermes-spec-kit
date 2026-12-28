#!/usr/bin/env python3
"""Validate all spec-kit skill files for consistency and correctness.

Tests:
  1. Every skill has valid YAML frontmatter with required fields
  2. All 7 phases (0-6) have corresponding skills
  3. Every `spec-kit/references/*` reference in skill content points to an existing file
  4. Every template reference points to an existing template
  5. All cross-skill references point to existing skills
  6. Skills follow correct naming convention
  7. Each skill lists correct trigger phrases
  8. Every phase skill (except workflow) references preflight.md
  9. Phase numbers in skills match expected phases
 10. No orphan references and no missing phases
"""

import os, re, sys, yaml, json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / "src" / "skills"
REFERENCES_DIR = REPO / "src" / "references"
TEMPLATES_DIR = REPO / "src" / "templates"

failures = 0

def check(label, ok, detail=""):
    global failures
    if ok:
        print(f"  ✓ {label}")
    else:
        print(f"  ✗ {label}  {detail}")
        failures += 1

# ── Expected skill inventory ──────────────────────────────────────────────

# Phase -> skill name, expected phase number
PHASE_SKILLS = {
    0:   "spec-kit-constitution",
    1:   "spec-kit-specify",
    1.5: "spec-kit-clarify",
    2:   "spec-kit-plan",
    3:   "spec-kit-tasks",
    3.5: "spec-kit-review",
    4:   "spec-kit-implement",
    5:   "spec-kit-test",
    6:   "spec-kit-summarize",
}

NON_PHASE_SKILLS = {"spec-kit-refresh", "spec-kit-workflow", "spec-kit-epic", "spec-kit-design", "spec-kit-discovery"}
UMBRELLA_DIR = "spec-kit"  # umbrella SKILL.md inside spec-kit/ directory
ALL_SKILLS = set(PHASE_SKILLS.values()) | NON_PHASE_SKILLS | {UMBRELLA_DIR}

EXPECTED_TEMPLATES = {
    "AGENTS-template.md",
    "acceptance-template.md",
    "adr-template.md",
    "merge-checklist-template.md",
    "review-final-template.md",
    "bugs-template.md",
    "close-template.md",
    "constitution-template.md",
    "data-model-template.md",
    "decisions-template.md",
    "git-conventions-template.md",
    "design-index-template.md",
    "gitignore-template.md",
    "change-record-template.md",
    "design-doc-template.md",
    "epic-template.md",
    "epics-index-template.md",
    "epic-plan-template.md",
    "epic-features-template.md",
    "epic-review-template.md",
    "history-template.md",
    "plan-template.md",
    "research-template.md",
    "discovery-brief-template.md",
    "discovery-da-brief-template.md",
    "discovery-design-template.md",
    "discovery-review-template.md",
    "discovery-spikes-template.md",
    "discovery-spike-template.md",
    "spec-template.md",
    "tasks-template.md",
}

EXPECTED_REFERENCES = {
    "acceptance.md",
    "commits.md",
    "compliance.md",
    "constitution-principles.md",
    "constitution-detection.md",
    "constitution-greenfield.md",
    "evidence.md",
    "history-tracking.md",
    "preflight.md",
    "rigor.md",
    "sizing.md",
}

# Skills whose one-screen SKILL.md is the whole procedure (no references/skills/ file).
SELF_CONTAINED_SKILLS = {"spec-kit-clarify", "spec-kit-refresh"}

# ── Helpers ────────────────────────────────────────────────────────────────

def parse_frontmatter(path):
    """Parse YAML frontmatter from a markdown file."""
    content = path.read_text()
    m = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if not m:
        return None, content
    try:
        return yaml.safe_load(m.group(1)), content
    except yaml.YAMLError:
        return None, content


def collect_skill_names():
    """Return set of all skill names (both flat .md files and umbrella dirs)."""
    names = set()
    for p in SKILLS_DIR.rglob("SKILL.md"):
        # umbrella: spec-kit/SKILL.md -> spec-kit
        names.add(p.parent.name)
    for p in SKILLS_DIR.glob("spec-kit-*.md"):
        names.add(p.stem)
    return names


def collect_refs_in_text(text):
    """Find all `spec-kit/references/*` references in text (placeholders like <skill>.md skipped)."""
    return {r for r in re.findall(r'`(?:spec-kit/)?references/([^`]+)`', text) if '<' not in r}


def collect_templates_in_text(text):
    """Find all `spec-kit/templates/*` references in text."""
    # Exclude placeholder patterns like <name>.md
    refs = set()
    for m in re.finditer(r'`(?:spec-kit/)?templates/([^`]+)`', text):
        name = m.group(1)
        if '<' not in name and '>' not in name:  # skip placeholders like <name>.md
            refs.add(name)
    return refs


def collect_skill_refs_in_text(text):
    """Find all `spec-kit-*` skill references in text."""
    refs = set()
    for m in re.finditer(r'`(spec-kit-[a-z-]+)`', text):
        refs.add(m.group(1))
    return refs


# ── Tests ──────────────────────────────────────────────────────────────────


def test_all_skills_present():
    """Every expected skill has a file."""
    print("\n═══ Skill inventory ═══")
    existing = collect_skill_names()

    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        check(f"skill exists: {name}", path.exists(), f"missing: {path}")

    # No unexpected skills
    expected_files = set()
    for name in ALL_SKILLS:
        if name == UMBRELLA_DIR:
            expected_files.add(name)
        else:
            expected_files.add(f"{name}.md")
    unexpected = set()
    for p in SKILLS_DIR.glob("spec-kit-*.md"):
        if p.stem not in ALL_SKILLS:
            unexpected.add(p.stem)
    # Also check for unexpected umbrella dirs
    for d in SKILLS_DIR.iterdir():
        if d.is_dir() and (d / "SKILL.md").exists() and d.name not in ALL_SKILLS:
            unexpected.add(d.name)
    check("no unexpected skills", len(unexpected) == 0, f"unexpected: {unexpected}")


def test_frontmatter():
    """Every skill file has valid YAML frontmatter with required fields."""
    print("\n═══ Frontmatter validation ═══")
    required = {"name", "description"}
    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue

        fm, _ = parse_frontmatter(path)
        check(f"{name}: frontmatter parses", fm is not None)
        if fm:
            for field in required:
                check(f"{name}: has field '{field}'", field in fm, f"missing: {field}")
            check(f"{name}: has description", bool(fm.get("description", "").strip()))


def test_phase_coverage():
    """All 7 phases have a skill, and phase numbers match."""
    print("\n═══ Phase coverage ═══")
    for phase, name in sorted(PHASE_SKILLS.items()):
        path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            check(f"phase {phase} ({name}): file missing", False)
            continue
        fm, content = parse_frontmatter(path)
        if not fm:
            continue

        # Check phase mention in content
        phase_refs = re.findall(r'\*\*Phase\*\*:?\s*([0-9.]+)', content)
        phase_match = False
        for pr in phase_refs:
            expected = str(phase).rstrip('0').rstrip('.')
            actual = str(pr).rstrip('0').rstrip('.')
            if actual == expected:
                phase_match = True
        check(f"phase {phase} ({name}): mentions correct phase", phase_match,
              f"expected Phase {phase}, found: {phase_refs}")


def test_reference_files_exist():
    """Every reference mentioned in skill content exists in references/."""
    print("\n═══ Reference files ═══")
    existing_refs = {str(p.relative_to(REFERENCES_DIR)) for p in REFERENCES_DIR.rglob("*.md")}

    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue
        _, content = parse_frontmatter(path)
        if content is None:
            continue
        refs = collect_refs_in_text(content)
        for ref in refs:
            check(f"{name}: reference '{ref}' exists", ref in existing_refs,
                  f"not found in references/ ({ref})")


def test_templates_exist():
    """Every template mentioned in skill content exists in templates/."""
    print("\n═══ Template files ═══")
    existing_templates = {p.name for p in TEMPLATES_DIR.glob("*.md")}
    check("all expected templates present",
          existing_templates == EXPECTED_TEMPLATES,
          f"missing: {EXPECTED_TEMPLATES - existing_templates}, "
          f"extra: {existing_templates - EXPECTED_TEMPLATES}")

    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue
        _, content = parse_frontmatter(path)
        if content is None:
            continue
        refs = collect_templates_in_text(content)
        for ref in refs:
            check(f"{name}: template '{ref}' exists", ref in existing_templates,
                  f"not found in templates/ ({ref})")


def test_cross_skill_references_exist():
    """Every cross-skill reference points to an existing skill."""
    print("\n═══ Cross-skill references ═══")
    existing = collect_skill_names()

    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue
        _, content = parse_frontmatter(path)
        if content is None:
            continue
        refs = collect_skill_refs_in_text(content)
        for ref in refs:
            check(f"{name}: references '{ref}'", ref in existing,
                  f"not an existing skill")


def test_preflight_reference():
    """Every phase skill references preflight.md for its pre-action checks."""
    print("\n═══ Pre-flight reference ═══")
    skip = {"spec-kit-workflow", "spec-kit-refresh", "spec-kit-review", "spec-kit-epic", "spec-kit-design", "spec-kit-discovery", UMBRELLA_DIR}
    for name in sorted(ALL_SKILLS):
        if name in skip:
            continue
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue
        _, content = parse_frontmatter(path)
        if content is None:
            continue
        has_preflight = "spec-kit/references/preflight.md" in content or "references/preflight.md" in content
        check(f"{name}: references preflight.md", has_preflight)


def test_trigger_descriptions():
    """Skill description mentions correct trigger phrases."""
    print("\n═══ Trigger descriptions ═══")
    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue
        fm, _ = parse_frontmatter(path)
        if not fm:
            continue
        desc = fm.get("description", "")
        # Each skill should mention its own name in the trigger description
        if name.startswith("spec-kit-"):
            short_name = name.replace("spec-kit-", "")
            # Workflow is a router, not a direct-trigger skill
            if short_name == "workflow":
                continue
            check(f"{name}: mentions 'speckit {short_name}' in triggers",
                  f"speckit {short_name}" in desc.lower())


def test_umbrella_coverage():
    """Umbrella SKILL.md mentions all phase skills."""
    print("\n═══ Umbrella coverage ═══")
    path = SKILLS_DIR / UMBRELLA_DIR / "SKILL.md"
    if not path.exists():
        check("umbrella SKILL.md exists", False)
        return
    content = path.read_text()
    for phase, name in sorted(PHASE_SKILLS.items()):
        check(f"umbrella references phase {phase} ({name})", name in content,
              f"missing reference to {name}")
    for name in NON_PHASE_SKILLS:
        check(f"umbrella references {name}", name in content,
              f"missing reference to {name}")


def test_no_loose_reference_files():
    """No extra/missing files in references/ (top level); references/skills/ mirrors the skill set."""
    print("\n═══ Reference inventory ═══")
    existing = {p.name for p in REFERENCES_DIR.glob("*.md")}
    check("no unexpected reference files", existing == EXPECTED_REFERENCES,
          f"extra: {existing - EXPECTED_REFERENCES}, "
          f"missing: {EXPECTED_REFERENCES - existing}")
    full = {p.stem for p in (REFERENCES_DIR / "skills").glob("spec-kit-*.md")}
    expected_full = ALL_SKILLS - {UMBRELLA_DIR} - SELF_CONTAINED_SKILLS
    check("references/skills/ has one full procedure per non-self-contained skill", full == expected_full,
          f"extra: {full - expected_full}, missing: {expected_full - full}")
    for name in sorted(ALL_SKILLS - {UMBRELLA_DIR}):
        skill_text = (SKILLS_DIR / f"{name}.md").read_text()
        if name in expected_full:
            check(f"{name}: SKILL.md points at its full procedure", f"spec-kit/references/skills/{name}.md" in skill_text)
        lines = skill_text.count("\n")
        check(f"{name}: SKILL.md is one screen (<= 60 lines)", lines <= 60, f"{lines} lines")
    budget = sum(p.stat().st_size for p in SKILLS_DIR.rglob("*.md")) + sum(p.stat().st_size for p in REFERENCES_DIR.rglob("*.md")) + sum(p.stat().st_size for p in TEMPLATES_DIR.glob("*.md"))
    mc = (TEMPLATES_DIR / "merge-checklist-template.md").read_text()
    check("merge-checklist default review_run is local; ci keys present", re.search(r"^review_run:\s+local\b", mc, re.M) is not None and all(k in mc for k in ("ci_jobs:", "ci_queue:", "ci_status:")))
    limit = 400_000
    stated = re.search(r"skill set stays under ~\d+k tokens, (\d+) KB", (SKILLS_DIR.parent.parent / "AGENTS.md").read_text())
    check(f"AC-006 skills + references + templates stay under the {limit:,} bytes AGENTS.md states", bool(stated) and int(stated.group(1)) * 1000 == limit and budget <= limit,
          f"{budget:,} bytes; AGENTS.md states {stated.group(1) + ' KB' if stated else 'no limit'}")


def test_workflow_diagram_phases():
    """Workflow skill mentions all phase numbers in its diagram."""
    print("\n═══ Workflow diagram phases ═══")
    path = SKILLS_DIR / "spec-kit-workflow.md"
    if not path.exists():
        return
    content = path.read_text()
    for phase, name in sorted(PHASE_SKILLS.items()):
        check(f"workflow mentions phase {phase} ({name})", name.replace("spec-kit-", "") in content,
              f"missing phase {name} in workflow")


def _server_tool_names():
    """Extract @tool(name=...) names from server.py via regex (no mcp import needed)."""
    server = REPO / "spec-kit-mcp-server" / "server.py"
    if not server.exists():
        return None
    return set(re.findall(r'@tool\(name="([^"]+)"\)', server.read_text()))


def test_mcp_tool_names_match_server():
    """Every mcp_spec_kit_* tool named in a skill/doc must exist in server.py — and vice versa.

    Guards against skill files referencing removed/renamed tools (happened with
    log_bug after adc6b79) and against the server gaining tools the docs never
    mention. The known-removed tools are asserted absent everywhere.
    """
    print("\n═══ MCP tool-name drift ═══")
    server_tools = _server_tool_names()
    if server_tools is None:
        check("server.py found", False, "spec-kit-mcp-server/server.py missing")
        return

    REMOVED_TOOLS = {"log_bug", "set_bug_status", "set_bug_plan_ref"}

    # 1. Removed tools must not exist in the server
    for t in sorted(REMOVED_TOOLS):
        check(f"server has no '{t}' tool (removed)", t not in server_tools)

    # 2. Every mcp_spec_kit_* mention in skills/ + docs maps to a real server tool
    doc_dirs = [
        SKILLS_DIR,
        REPO / "spec-kit-mcp-server",   # README.md, *.py docstrings excluded below
    ]
    doc_files = []
    for d in doc_dirs:
        doc_files.extend(d.rglob("*.md"))
    doc_files.extend([REPO / "README.md", REPO / "AGENTS.md", REPO / "user-guide.md"])

    pattern = re.compile(r'mcp_spec_kit_([a-z_]+)')
    bad = []
    for f in doc_files:
        content = f.read_text()
        for m in pattern.finditer(content):
            tool = m.group(1)
            if tool not in server_tools:
                bad.append(f"{f.relative_to(REPO)}: mcp_spec_kit_{tool}")
    check("all mcp_spec_kit_* doc mentions exist in server", not bad,
          "; ".join(bad[:8]))

    # 3. Every server tool is mentioned somewhere in the docs
    mentioned = set()
    for f in doc_files:
        mentioned.update(pattern.findall(f.read_text()))
    unmentioned = server_tools - mentioned
    check("every server tool is documented", not unmentioned,
          f"undocumented tools: {sorted(unmentioned)}")


def test_skills_yaml_parse():
    """All frontmatter YAML parses correctly (no syntax errors)."""
    print("\n═══ YAML parse check ═══")
    for name in sorted(ALL_SKILLS):
        if name == UMBRELLA_DIR:
            path = SKILLS_DIR / name / "SKILL.md"
        else:
            path = SKILLS_DIR / f"{name}.md"
        if not path.exists():
            continue
        content = path.read_text()
        # Extract all frontmatter blocks
        blocks = re.findall(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
        for i, block in enumerate(blocks):
            try:
                parsed = yaml.safe_load(block)
                check(f"{name}: YAML block {i} parses", parsed is not None or block.strip() == "")
            except yaml.YAMLError as e:
                check(f"{name}: YAML block {i} valid", False, str(e))


# ── Main ───────────────────────────────────────────────────────────────────


def test_hermes_paths_resolve():
    """Every `spec-kit/references|templates/<file>` a Hermes skill or reference names exists in src/."""
    print("\n═══ Hermes edition: shared paths resolve ═══")
    names = re.compile(r"(?<![\w/~.])spec-kit/(references|templates)/([\w./-]+\.md)")
    missing = set()
    for f in list(SKILLS_DIR.rglob("*.md")) + list(REFERENCES_DIR.rglob("*.md")) + list(TEMPLATES_DIR.glob("*.md")):
        for kind, rel in names.findall(f.read_text()):
            if not (REPO / "src" / kind / rel).exists():
                missing.add(f"{f.name} → spec-kit/{kind}/{rel}")
    check("every spec-kit/references|templates path exists", not missing, ", ".join(sorted(missing)))
    # the speckit package never imports the mcp SDK, so the regex is imported, not copied
    sys.path.insert(0, str(REPO / "spec-kit-mcp-server"))
    from speckit.core import _TEST_AFTER_RE as test_after
    tmpl = (TEMPLATES_DIR / "tasks-template.md").read_text()
    check("tasks template example text does not trip the test-after regex", not test_after.search(tmpl))
    check("  a real test-after header does", bool(test_after.search("# T\n> **TDD**: test-after (Principle 1 C)\n")))


def test_profile_keys_in_sync():
    """The server's profile keys, the rigor.md table and the templates name the same keys and values."""
    print("\n═══ Profile keys: server ↔ rigor.md ↔ templates ═══")
    sys.path.insert(0, str(REPO / "spec-kit-mcp-server"))
    from speckit import settings
    ns = {k: getattr(settings, k) for k in ("KEY_SPECS", "PROFILE_TEMPLATE", "TRIGGER_KINDS")}
    rigor = (REFERENCES_DIR / "rigor.md").read_text()
    mc = (TEMPLATES_DIR / "merge-checklist-template.md").read_text()
    gc = (TEMPLATES_DIR / "git-conventions-template.md").read_text()
    keys = list(ns["KEY_SPECS"]) + ["lanes", "trigger_paths", "checks"]
    rows = {m.group(1): [c.strip() for c in m.group(0).strip().strip("|").split("|")]
            for m in re.finditer(r"^\| `([a-z_]+)`[^\n]*$", rigor, re.M)}
    acc = (REFERENCES_DIR / "acceptance.md").read_text()
    missing = [k for k in keys if k not in rows and f"`{k}" not in acc and f"\n{k}:" not in acc]
    check("every server key is documented once: rigor.md's keys table, or acceptance.md for the delivery keys", not missing, f"missing: {missing}")
    both = [k for k in keys if k in rows and (f"\n{k}:" in acc)]
    check("  and not in both", not both, f"in both: {both}")
    for key in keys:
        where = ns["KEY_SPECS"].get(key, ("merge-checklist",))[0]
        tmpl = mc if where == "merge-checklist" else gc
        check(f"{key}: commented line in the {where} template", f"# {key}:" in tmpl)
    bad = []
    for col, name in ((2, "mvp"), (3, "standard"), (4, "regulated")):
        for key, value in ns["PROFILE_TEMPLATE"][name].items():
            cell = rows.get(key, [""] * 5)[col]
            if f"`{value}`" not in cell and not re.match(rf"{re.escape(str(value))}\b", cell):
                bad.append(f"{name}.{key}: server {value!r}, rigor.md {cell[:40]!r}")
    check("PROFILE_TEMPLATE values match the rigor.md columns", not bad, "; ".join(bad))
    check("rigor names: server levels and aliases are the ones rigor.md documents",
          ns.get("TRIGGER_KINDS") == ("security", "seam", "ui", "migration") and all(n in rigor for n in ("mvp", "standard", "regulated", "`lean`", "`strict`")))


def test_skill_pointers_resolve():
    """A skill step names the section of its full procedure in brackets — "[Gate]", "[CI RUN]".
    Every such name must exist in the reference, or the step's detail is in neither file."""
    print("\n═══ Skill → full-procedure section pointers ═══")
    markers = {"TEST", "SEAM", "SEC", "DEMO", "X", "P", "ASK", "WAIT"}
    for name in sorted(ALL_SKILLS - {UMBRELLA_DIR} - SELF_CONTAINED_SKILLS):
        body = (SKILLS_DIR / f"{name}.md").read_text().split("\n---", 1)[-1]
        ref = (REFERENCES_DIR / "skills" / f"{name}.md").read_text().lower()
        missing = []
        for token in re.findall(r"\[([A-Z§][^\]\[`|]{1,50})\]", body):
            if token in markers or "#" in token or token.isupper() and " " not in token and token not in ("VERDICT",):
                continue
            for part in [t.strip() for t in token.split(",")]:
                if part.lower() not in ref:
                    missing.append(part)
        check(f"{name}: every bracketed section exists in its full procedure", not missing, f"missing: {missing}")


def test_blocked_and_stop_rules_in_the_skills():
    """Feature 002: the skills carry what the server reports — a blocked task in place of HALT,
    the environment before the first end-to-end test, the pipeline in the tail, the scoped
    question and the stop rule."""
    print("\n═══ Blocked tasks, the scoped question and the stop rule in the skills ═══")
    screen = (SKILLS_DIR / "spec-kit-implement.md").read_text()
    ref = (REFERENCES_DIR / "skills" / "spec-kit-implement.md").read_text()
    pre = (REFERENCES_DIR / "preflight.md").read_text()
    for block in ("Environment", "Blocked tasks", "Pipeline"):
        check(f"AC-006 the implement screen names [{block}] and its procedure has the block", f"[{block}]" in screen and re.search(rf"^##+ .*{block}", ref, re.M | re.I) is not None)
    check("AC-006 the screen no longer halts on one task that cannot complete", "cannot complete → HALT" not in screen and "[BLOCKED: " in screen)
    check("AC-006 the environment block names the project's two commands and the env tag", all(w in ref for w in ("acceptance_e2e_ready", "run_local", "[BLOCKED: env]", "-env.txt")))
    check("AC-006 the blocked-task block names the three references, the drop and when to halt", all(w in ref for w in ("[BLOCKED: BUG-", "[BLOCKED: D-", "dropped — D-", "nothing unblocked")))
    check("AC-006 the pipeline block names the keys and its evidence file", all(w in ref for w in ("ci_before_pr", "always_push", "ci_status", "tail-ci.txt")))
    check("AC-006 the pre-action checks scope the blocking question to what depends on it", "`ask`" in pre and "[BLOCKED: D-" in pre and "everything else" in pre.lower())
    check("AC-006 the pre-action checks hold the stop rule and keep every BLOCK / STOP / ASK", re.search(r"^7\. STOP", pre, re.M) is not None and "`stop`" in pre and "never a reason to stop" in pre and "overrides no" in pre)
    check("AC-006 the task template shows the tag", "[BLOCKED: " in (TEMPLATES_DIR / "tasks-template.md").read_text())
    check("AC-006 the decisions template names the ask kind and how it is answered", all(w in (TEMPLATES_DIR / "decisions-template.md").read_text() for w in ("`ask`", "answered")))
    wf = (REFERENCES_DIR / "skills" / "spec-kit-workflow.md").read_text() + (SKILLS_DIR / "spec-kit-workflow.md").read_text()
    check("AC-006 the workflow skill routes by the server's stop answer", "`stop`" in wf)


def test_one_push_while_a_pr_is_open():
    """Feature 006: when an agent may push is written once, and every step that pushes points at it.
    The rule is prose, so cells and sentences are compared whole: a word match passes an inverted rule."""
    print("\n═══ When to push: one rule, every value of always_push ═══")
    commits = (REFERENCES_DIR / "commits.md").read_text()
    m = re.search(r"^## Pushing\n(.*?)(?=^## |\Z)", commits, re.M | re.S)
    body = m.group(1) if m else ""
    rule = " ".join(body.split())
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in body.splitlines() if l.startswith("|")]
    cells = {r[0]: r[1:] for r in rows if len(r) == 3}
    check("AC-001 (006) the columns: no open pull request, an open one", cells.get("`always_push`") == ["No open pull request on the branch", "An open one"], str(cells))
    check("AC-001 (006) `true`: after each commit, both columns", cells.get("`true`") == ["push after each commit", "push after each commit — each push starts the pipeline"], str(cells.get("`true`")))
    check("AC-001 (006) `until-pr`: after each commit, then once with the closing commit",
          cells.get("`until-pr`") == ["push after each commit", "commit locally, run the checks locally, push once, with the closing commit"], str(cells.get("`until-pr`")))
    check("AC-001 (006) `false`, an unknown value, no line: the owner's", cells.get("`false`, a value not listed here, or no such line") == ["the push is the owner's — say so and go on", "the push is the owner's — say so and go on"], str(cells))
    for what, sentence in (
        ("a draft counts as open, a merged or closed one does not", "A draft counts as open; a merged or closed one does not."),
        ("not knowing means not pushing", "The command fails or there is none → you do not know → do not push."),
        ("a branch is asked for, not a known pull request", "Ask by branch, before every push under `until-pr`:"),
        ("unpushed commits are reported", "Whenever you stop with commits that are not pushed, say so and how many."),
        ("the push after the closing commit needs the table's leave", "**The closing commit** is the close's (phase 6). Where the table lets you push: push after it, then open the pull request or mark it ready."),
        ("work after the closing commit is one batch, under until-pr only", "Under `until-pr`, work after the closing commit (a reviewer's comment, a fix without a reopen) is one batch: one push when it is done."),
    ):
        check(f"AC-001 (006) {what}", sentence in rule, sentence)
    check("AC-001 (006) the three host commands list open pull requests by branch; pr_checks, which needs a known one, is not named",
          all(w in rule for w in ("`gh pr list --head <branch> --state open`", "`az repos pr list --source-branch <branch> --status active`", "`glab mr list --source-branch <branch>`")) and "pr_checks" not in rule)
    check("AC-002 (006) the pipeline exception: the keys, the commits, one push per batch",
          "Under `until-pr` with an open pull request, `ci_before_pr: required` or `review_run: ci | pr` allows a push before the closing one for exactly these: "
          "the head of the implement tail, the fixes of a red run (together), and a reviewed commit that has no run yet. Without those keys there is no such push." in rule)
    pointers = {
        "preflight.md": "push only when spec-kit/references/commits.md § Pushing allows it",
        "skills/spec-kit-implement.md": "PUSH allowed by `always_push` (commits.md § Pushing) → git push; else the push is the owner's",
        "skills/spec-kit-review.md": "REVIEWED_COMMIT pushed (not → push it as commits.md § Pushing allows, else ASK)",
        "skills/spec-kit-summarize.md": "Push (commits.md § Pushing; under `until-pr` with a pull request open this is the one push), then THE PR",
    }
    for name, sentence in pointers.items():
        check(f"AC-003 (006) {name} points at the rule", sentence in " ".join((REFERENCES_DIR / name).read_text().split()), sentence)
    screen = " ".join((SKILLS_DIR / "spec-kit-summarize.md").read_text().split())
    check("AC-003 (006) the close screen pushes before the pull request", "Push (`spec-kit/references/commits.md` § Pushing), then THE PR" in screen)
    others = [f"{f.relative_to(SKILLS_DIR.parent)}: {l.strip()}" for d in (SKILLS_DIR, REFERENCES_DIR) for f in sorted(d.rglob("*.md")) if f.name != "commits.md"
              for l in f.read_text().splitlines() if re.search(r"always_push:\s*(true|false|until-pr)|git push", l) and "§ Pushing" not in l]
    check("AC-003 (006) no other line of a skill or reference pushes by a rule of its own", not others, str(others))
    template = (TEMPLATES_DIR / "git-conventions-template.md").read_text()
    line = next((l for l in template.splitlines() if l.startswith("always_push:")), "")
    check("AC-004 (006) the template keeps `true` and names the three values", re.match(r"always_push: true\s+# true \| until-pr \| false — ", line) is not None, line)
    check("AC-004 (006) the template says what a missing line means", "no line: the push is the owner's" in line, line)


def test_claude_edition_parity():
    """Generate the Claude Code edition into a temp dir and compare it with the Hermes sources."""
    import subprocess, tempfile
    print("\n═══ Claude Code edition: parity with the Hermes sources ═══")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(tmp), "CLAUDE_SKILLS_DIR": str(tmp / "claude"),
               "HERMES_SKILLS_DIR": str(tmp / "no-hermes")}
        r = subprocess.run(["bash", str(REPO / "scripts/install-claude.sh"), "--no-mcp"], env=env,
                           capture_output=True, text=True)
        check("install-claude.sh runs (no Hermes tree → copies from src/)", r.returncode == 0, r.stderr[-300:])
        out = tmp / "claude"
        src_skills = {p.stem for p in SKILLS_DIR.glob("*.md")} | {"spec-kit"}
        gen = {p.parent.name for p in out.glob("*/SKILL.md")}
        check("one generated SKILL.md per Hermes skill", gen == src_skills, f"missing {src_skills - gen}, extra {gen - src_skills}")
        leftovers, unresolved = [], set()
        ref = re.compile(r"~/\.claude/skills/spec-kit/(references|templates|scripts)/([\w./-]+\.(?:md|sh))")
        for s in out.glob("*/SKILL.md"):
            text = s.read_text()
            body = "\n".join(l for l in text.splitlines() if "`mcp_spec_kit_x` → `mcp__spec-kit__x`" not in l)  # the mapping note
            if "mcp_spec_kit_" in body or "Hermes Agent" in body or re.search(r"(?<![\w/~.])spec-kit/(references|templates|scripts)/", body):
                leftovers.append(s.parent.name)
            for kind, rel in ref.findall(text):
                if not (out / "spec-kit" / kind / rel).exists():
                    unresolved.add(f"{s.parent.name} → {kind}/{rel}")
            src = (SKILLS_DIR / "spec-kit" / "SKILL.md") if s.parent.name == "spec-kit" else SKILLS_DIR / f"{s.parent.name}.md"
            steps = lambda x: len(re.findall(r"^\s*(?:\d+[a-z]?\.|- \[ \]) ", x, re.M))
            if steps(text) != steps(src.read_text()):
                leftovers.append(f"{s.parent.name} (step count differs)")
        check("no untranslated Hermes names, same steps as the source", not leftovers, ", ".join(leftovers))
        check("every path a Claude skill names exists in the generated tree", not unresolved, ", ".join(sorted(unresolved)))
        same = all((out / "spec-kit" / "references" / f.relative_to(REFERENCES_DIR)).read_bytes() == f.read_bytes()
                   for f in REFERENCES_DIR.rglob("*.md"))
        check("references are byte-identical in both editions", same)
        check("design skill advertises map in its argument hint", 'argument-hint: "[module | map]"' in (out / "spec-kit-design" / "SKILL.md").read_text())
        # a stale Hermes tree must be refused, not linked
        stale = tmp / "hermes" / "spec-kit"
        for d in ("references", "templates", "mcp-server"):
            (stale / d).mkdir(parents=True)
        env2 = dict(env, CLAUDE_SKILLS_DIR=str(tmp / "claude2"), HERMES_SKILLS_DIR=str(tmp / "hermes"))
        r = subprocess.run(["bash", str(REPO / "scripts/install-claude.sh"), "--no-mcp"], env=env2, capture_output=True, text=True)
        check("stale Hermes tree → install-claude.sh refuses (parity guard)", r.returncode != 0 and "out of date" in r.stderr, r.stderr[-200:])


def test_evidence_capture_in_the_skills():
    """Feature 004: the capture script, where the steps name it, and one copy of the reviewer's report."""
    print("\n═══ evidence capture: the script in the steps, one copy of the review report ═══")
    script = REPO / "src/scripts/spec-kit-capture.sh"
    check("AC-007 the capture script is in src/scripts/ (both installers copy that folder) and is executable",
          script.exists() and os.access(script, os.X_OK))
    ev = (REFERENCES_DIR / "evidence.md").read_text()
    check("AC-007 evidence.md describes the script once, with its absolute path in both editions",
          "spec-kit-capture.sh" in ev and "~/.hermes/skills/spec-kit/scripts/spec-kit-capture.sh" in ev and "~/.claude/skills/spec-kit/scripts/spec-kit-capture.sh" in ev)
    steps = {"skills/spec-kit-implement.md": ("-red", "-probe-", "-demo-e2e", "-green", "-check-", "tail-"),
             "acceptance.md": ("acceptance-r<N>-AC-###.txt", "acceptance-r<N>.txt"),
             "skills/spec-kit-review.md": ("final-<name>.txt", "final-check-<name>.txt"),
             "skills/spec-kit-test.md": ("acceptance-r<N>.txt",)}
    missing = []
    for rel, files in steps.items():
        text = (REFERENCES_DIR / rel).read_text()
        for name in files:
            lines = [l for l in text.splitlines() if name in l]
            if lines and not any("capture" in l for l in lines):
                missing.append(f"{rel}: {name}")
    check("AC-007 each step that saves a command's output names the capture script on its line", not missing, ", ".join(missing))
    for rel in ("spec-kit-test.md", "spec-kit-review.md"):
        check(f"AC-007 the one-screen {rel} names the capture script where it saves output", "capture" in (SKILLS_DIR / rel).read_text())
    restating = [f for f in (REFERENCES_DIR / "rigor.md", REFERENCES_DIR / "compliance.md", TEMPLATES_DIR / "merge-checklist-template.md")
                 if "evidence.md" not in f.read_text() or "spec-kit-capture" not in f.read_text()]
    check("AC-007 rigor.md, compliance.md and the merge-checklist template point at evidence.md and the script instead of restating the form",
          not restating, ", ".join(f.name for f in restating))
    rv = (REPO / "spec-kit-mcp-server/speckit/review.py").read_text()
    check("AC-007 the server's check messages name the capture script", rv.count("spec-kit-capture.sh") >= 2)
    names = re.compile(r"~/\.(?:hermes|claude)/skills/spec-kit/scripts/([\w.-]+\.sh)")
    bad = {n for f in list(SKILLS_DIR.rglob("*.md")) + list(REFERENCES_DIR.rglob("*.md")) + list(TEMPLATES_DIR.glob("*.md"))
           for n in names.findall(f.read_text()) if not (REPO / "src/scripts" / n).exists()}
    check("AC-007 every scripts path the skills, references and templates name exists in src/scripts/", not bad, ", ".join(sorted(bad)))
    rev, tmpl = (REFERENCES_DIR / "skills/spec-kit-review.md").read_text(), (TEMPLATES_DIR / "review-final-template.md").read_text()
    for label, text in (("the review procedure", rev), ("the final-review template", tmpl)):
        check(f"AC-006 {label}: the round is the only copy of the reviewer's report", "only copy of the reviewer's report" in text)
        check(f"AC-006 {label}: a round's evidence files hold command output only", "command output only" in text)
    check("AC-006 no step asks for a report file beside the round", not re.search(r"(?i)(report|notes|break-attempts)[\w-]*\.(txt|md)", rev + tmpl))


def main():
    print("═" * 55)
    print("  spec-kit Skills — Validation Tests")
    print("═" * 55)

    tests = [
        test_all_skills_present,
        test_frontmatter,
        test_skills_yaml_parse,
        test_phase_coverage,
        test_trigger_descriptions,
        test_reference_files_exist,
        test_templates_exist,
        test_cross_skill_references_exist,
        test_preflight_reference,
        test_umbrella_coverage,
        test_no_loose_reference_files,
        test_workflow_diagram_phases,
        test_mcp_tool_names_match_server,
        test_hermes_paths_resolve,
        test_profile_keys_in_sync,
        test_skill_pointers_resolve,
        test_blocked_and_stop_rules_in_the_skills,
        test_one_push_while_a_pr_is_open,
        test_claude_edition_parity,
        test_evidence_capture_in_the_skills,
    ]

    for t in tests:
        try:
            t()
        except Exception as e:
            print(f"  ✗ {t.__name__} crashed: {e}")
            import traceback
            traceback.print_exc()
            global failures
            failures += 1

    print(f"\n{'═' * 55}")
    if failures:
        print(f"  FAILURES: {failures} check(s) failed")
    else:
        print(f"  All checks passed!")
    print(f"{'═' * 55}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
