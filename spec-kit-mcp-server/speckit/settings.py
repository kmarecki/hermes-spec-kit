"""Project settings read from specs/git-conventions.md, specs/merge-checklist.md and the constitution: rigor, compliance, the profile keys, delivery."""

import re
from pathlib import Path

from .core import (
    ADR_DIR_CANDIDATES, PROCESS_LEVEL, RIGOR_ALIASES, RIGOR_LEVELS, SPECS_DIR, _RIGOR_RE,
    _SECURITY_RE, _SIZE_RE,
)


def _conventions():
    """key: value pairs from specs/git-conventions.md (branch_source, adr_dir, …). Empty when absent."""
    f = SPECS_DIR / "git-conventions.md"
    if not f.exists():
        return {}
    # the value is on the key's own line: an empty key must not read the next line as its value
    pairs = re.findall(r"^[ \t]*([a-z_]+):[ \t]*([^\s#]+)", f.read_text(errors="replace"), re.M)
    found = {}
    for k, v in pairs:  # first occurrence wins — the template's "Examples" block repeats keys
        found.setdefault(k, v.strip("`\"'.,;") or v)
    return found


def _adr_dir():
    """The project's ADR directory: git-conventions `adr_dir`, else the first existing candidate."""
    configured = _conventions().get("adr_dir")
    if (configured or "").lower() == "none":
        return None   # the project declined an ADR directory: no detection, nobody asks again
    if configured:
        return Path(configured)
    for c in ADR_DIR_CANDIDATES:
        if Path(c).is_dir():
            return Path(c)
    return None


def _duplicate_adr_numbers():
    """ADR numbers held by more than one file: {number: [file names]}. Two features closed in
    parallel worktrees each take the next number; git merges the two files without a conflict."""
    adr_dir = _adr_dir()
    if adr_dir is None or not adr_dir.is_dir():
        return {}
    by_num = {}
    for p in sorted(adr_dir.glob("*.md")):
        m = re.match(r"(\d{3,4})-", p.name)
        if m:
            by_num.setdefault(f"{int(m.group(1)):04d}", []).append(p.name)
    return {n: names for n, names in by_num.items() if len(names) > 1}


def _duplicate_adr_msg():
    """One sentence naming every duplicated ADR number, or None."""
    dup = _duplicate_adr_numbers()
    if not dup:
        return None
    listed = "; ".join(f"{n}: {', '.join(names)}" for n, names in dup.items())
    return (f"ADR files share a number ({listed}) — two features took the same next number; renumber the later one "
            "and every place that cites it (the ADR index, close.md, change-record.md, plan.md)")


def _rigor_name(value):
    """mvp | standard | regulated from a written value; `lean` / `strict` are read as aliases.
    None when the value is neither."""
    v = (value or "").strip().lower()
    v = RIGOR_ALIASES.get(v, v)
    return v if v in RIGOR_LEVELS else None


def _project_rigor():
    """The project's rigor from git-conventions.md `rigor:`; absent or unknown → standard."""
    return _rigor_name(_conventions().get("rigor")) or "standard"


def _rigor(fd):
    """The feature's rigor (references/rigor.md): spec.md `**Rigor**:` override, else the project's
    `rigor:` (git-conventions.md), else standard. Returns (level, source)."""
    project = _project_rigor()
    written = _spec_rigor(fd)
    if written and (RIGOR_LEVELS.index(written) >= RIGOR_LEVELS.index(project) or _rigor_ruling(fd)):
        return written, "spec override"
    # a lower level without the owner's ruling is not an override: the project's rigor stands
    return project, "project" if _conventions().get("rigor") else "default"


def _spec_rigor(fd):
    """The level a spec's own `**Rigor**:` header line names (anywhere outside
    a code fence); None when it has none."""
    f = fd / "spec.md"
    m = _RIGOR_RE.search(re.sub(r"^```.*?^```", "", f.read_text(errors="replace"), flags=re.M | re.S)) if f.exists() else None
    return _rigor_name(m.group(1)) if m else None


def _rigor_ruling(fd):
    """True when decisions.md has a `ruling` row that names Rigor — what lowering the project's
    rigor for one feature needs (references/rigor.md)."""
    f = fd / "decisions.md"
    if not f.exists():
        return False
    return any(re.search(r"\|\s*[`*]*ruling[`*]*\s*\|", row, re.I) and re.search(r"\brigor\b", row, re.I) and "[" not in row
               for row in f.read_text(errors="replace").splitlines() if row.lstrip().startswith("|"))   # "[" = an unfilled template row


def _compliance(fd=None):
    """`baseline` or `none`. `compliance:` in git-conventions.md. Rigor regulated — the project's,
    or the feature's own `**Rigor**:` — carries baseline unless the project WROTE `compliance:
    none`: the owner's recorded choice to run regulated change control without the security
    profile (references/rigor.md)."""
    written = (_conventions().get("compliance") or "").lower()
    if written == "baseline":
        return "baseline"
    if written == "none":
        return "none"
    if _project_rigor() == "regulated" or (fd is not None and _rigor(fd)[0] == "regulated"):
        return "baseline"
    return "none"


def _security_off():
    """True when a regulated project switched the security profile off (`compliance: none` written)."""
    return _project_rigor() == "regulated" and (_conventions().get("compliance") or "").lower() == "none"


def _process(fd):
    """The feature's process level 1–3 (references/rigor.md: size × rigor)."""
    return PROCESS_LEVEL[_parse_size(fd) or "M"][_rigor(fd)[0]]


def _parse_size(fd):
    """S | M | L from the spec.md header line `**Size**: X`; None when absent (legacy specs = M)."""
    spec = fd / "spec.md"
    if not spec.exists():
        return None
    m = _SIZE_RE.search(spec.read_text(errors="replace"))
    return m.group(1) if m else None


_REVIEW_RUN_RE = re.compile(r"^review_run:\s*(local|ci|pr)\b", re.M | re.I)


def _review_run():
    """Where the final review's checklist checks run: specs/merge-checklist.md `review_run:
    local | ci | pr` (review full procedure, CI RUN); absent → local."""
    f = SPECS_DIR / "merge-checklist.md"
    m = _REVIEW_RUN_RE.search(f.read_text(errors="replace")) if f.exists() else None
    return m.group(1).lower() if m else "local"


# key → (file, allowed values | int | str, value when absent). An absent key keeps the behaviour
# the toolkit had before the key existed.
KEY_SPECS = {
    "acceptance_run":     ("merge-checklist", ("before-review", "after-review"), "before-review"),
    "review_max_rounds":  ("merge-checklist", int, None),
    "final_review":       ("merge-checklist", ("self-check", "fresh", "other-model", "other-agent"), None),
    "premerge_findings":  ("merge-checklist", ("bugs", "tasks"), "bugs"),
    "test_freeze":        ("merge-checklist", ("hash", "diff", "off"), "hash"),
    "test_author":        ("merge-checklist", ("self", "fresh", "other-agent"), "self"),
    "ui_acceptance":      ("merge-checklist", ("manual", "e2e"), "manual"),
    "demo_checkpoint":    ("merge-checklist", ("off", "ui", "always"), "off"),
    "demo_walk":          ("merge-checklist", ("human", "e2e"), "human"),
    "evidence_images":    ("merge-checklist", ("commit", "external"), "commit"),
    "regen":              ("merge-checklist", str, None),
    # delivery — asked once by the constitution (references/acceptance.md §5), any rigor
    "e2e_env":            ("merge-checklist", ("local", "preview", "none"), "local"),
    "run_local":          ("merge-checklist", str, None),
    "deploy":             ("git-conventions", ("none", "on-merge", "on-tag", "manual", "store", "registry"), None),
    "sync_before_review": ("git-conventions", ("none", "merge", "rebase"), "none"),
    "ci_before_pr":       ("git-conventions", ("optional", "pr-gate", "required"), "optional"),
}

TRIGGER_KINDS = ("security", "seam", "ui", "migration")

# `checks:` — the project's own quality commands (references/rigor.md): any tool, at the moment
# and with the strictness the project sets. phase = after each implement phase's GREEN · tail =
# the implement tail, once · review = the final review's mechanical step.
CHECK_MOMENTS = ("phase", "tail", "review")

CHECK_LEVELS = ("block", "warn")

# What the constitution writes for a NEW project of each rigor (references/rigor.md, the keys
# table). project_status reports it beside what the project actually wrote; nothing is enforced.
_PROFILE_COMMON = {"acceptance_run": "after-review", "premerge_findings": "tasks", "demo_checkpoint": "ui", "sync_before_review": "merge"}

PROFILE_TEMPLATE = {
    "mvp":       {**_PROFILE_COMMON, "review_max_rounds": 1, "final_review": "fresh", "test_freeze": "off", "evidence_images": "external", "ci_before_pr": "optional"},
    "standard":  {**_PROFILE_COMMON, "review_max_rounds": 2, "final_review": "fresh", "test_freeze": "diff", "evidence_images": "external", "ci_before_pr": "required"},
    "regulated": {**_PROFILE_COMMON, "review_max_rounds": 2, "final_review": "other-agent", "test_freeze": "hash", "evidence_images": "commit", "ci_before_pr": "required"},
}

PROFILE_ALSO_SET = {"mvp": [], "standard": ["lanes"], "regulated": ["lanes", "trigger_paths"]}

PROFILE_NOTES = {"standard": {"ci_before_pr": "required only when the project has CI; none → optional", "lanes": "when the repository has more than one deployable"},
                 "regulated": {"evidence_images": "commit only what a manual AC cites"}}


PRINCIPLE_NAMES = ("Testing", "Linting", "Architecture", "Dependencies", "Git workflow", "Documentation", "Error handling",
                   "Performance", "Code review", "Database", "Config / secrets", "Dev toolchain")


_PRINCIPLE_HEADING_RE = re.compile(r"^#{2,4}\s*(?:Principle\s+)?(\d{1,2})[.:)]\s+\S", re.M)

_GRADUATION_RE = re.compile(r"^>?\s*\**graduation\**:\s*(.+)$", re.M | re.I)


def _constitution_state():
    """What an existing specs/constitution.md already answers (so an amendment asks only the rest):
    which of the 12 principles have a numbered heading, whether git-conventions carries `rigor:`,
    and the recorded graduation rule. None when there is no constitution."""
    f = SPECS_DIR / "constitution.md"
    if not f.exists():
        return None
    text = f.read_text(errors="replace")
    present = {int(n) for n in _PRINCIPLE_HEADING_RE.findall(text) if 1 <= int(n) <= 12}
    gm = _GRADUATION_RE.search(text)
    grad = gm.group(1).strip() if gm else None
    return {"principles": len(present), "of": 12,
            "missing": [f"{i} {PRINCIPLE_NAMES[i - 1]}" for i in range(1, 13) if i not in present],
            "rigor_key": bool(_rigor_name(_conventions().get("rigor"))),
            "graduation": None if not grad or grad.startswith("[") else grad}


def _delivery():
    """How the project is built, merged, deployed and exercised end to end — answered once, by the
    constitution, so no feature has to ask: the pipeline (`review_run`), the base branch
    (`branch_source`), deployment (`deploy`, `environments`) and e2e (`e2e_env`, `acceptance_e2e`,
    `run_local`). `unanswered` lists what nobody has written yet."""
    values, _ = _checklist()
    conv, keys = _conventions(), _keys()
    out = {"pipeline": values.get("review_run", "").split()[0].lower() if values.get("review_run") else None,
           "base_branch": conv.get("branch_source"), "deploy": keys["deploy"], "environments": bool(conv.get("environments")),
           "e2e_env": keys["e2e_env"] if "e2e_env" in keys["set"] else None,
           "e2e_command": bool(values.get("acceptance_e2e")), "run_local": bool(keys["run_local"])}
    out["unanswered"] = [name for name, ok in (("pipeline", out["pipeline"]), ("base branch", out["base_branch"]), ("deployment", out["deploy"]),
                                               ("e2e", out["e2e_env"] or out["e2e_command"])) if not ok]
    return out


def _profile():
    """The project's rigor, the key values the constitution writes for it, which of them the
    project has not written, and where a written value differs from the template."""
    rigor, keys = _project_rigor(), _keys()
    template, also = PROFILE_TEMPLATE[rigor], PROFILE_ALSO_SET[rigor]
    return {"rigor": rigor, "template": template, "also_set": also, "notes": PROFILE_NOTES.get(rigor, {}),
            "unset": [k for k in list(template) + also if k not in keys["set"]],
            "differs": {k: {"written": keys[k], "template": v} for k, v in template.items() if k in keys["set"] and keys[k] != v}}


_MC_KEY_RE = re.compile(r"^([a-z][a-z0-9_]*):[ \t]*(.*)$")

_MC_SUB_RE = re.compile(r"^[ \t]+([A-Za-z][\w-]*):[ \t]*(.+)$")

_ARROW_RE = re.compile(r"\s*(?:→|->|=>)\s*")

_CHECK_OPTION_RE = re.compile(r"\s+(?:→|->|=>)\s*(block|warn|paths=[^→>]+?)\s*$", re.I)


def _value(raw):
    """A written value without its trailing comment; None for empty or a template placeholder."""
    v = re.sub(r"(^|\s+)#.*$", "", raw or "").strip()
    return None if not v or v.startswith("[") else v


def _checklist():
    """specs/merge-checklist.md → (values, blocks): `key: value` lines (first occurrence wins,
    comment lines skipped) and, for a key with nothing after the colon, its indented
    `name: value` lines (lanes, trigger_paths)."""
    f = SPECS_DIR / "merge-checklist.md"
    values, blocks, current = {}, {}, None
    for line in (f.read_text(errors="replace").splitlines() if f.exists() else []):
        if line.lstrip().startswith("#"):
            continue
        m = _MC_KEY_RE.match(line)
        if m:
            key, val = m.group(1), _value(m.group(2))
            # nothing but a comment after the colon opens the key's block
            current = key if val is None and not m.group(2).strip().startswith("[") and key not in blocks else None
            if current:
                blocks[key] = {}
            elif val is not None:
                values.setdefault(key, val)
            continue
        if not current or not line.strip():
            continue   # a blank line between entries does not end a block
        m = _MC_SUB_RE.match(line)
        if m:
            # a comment starts after two spaces: a command may hold " #" itself (grep "TODO #")
            # (checks only — a glob in lanes / trigger_paths never holds one, so one space ends it there)
            blocks[current].setdefault(m.group(1), re.sub(r"\s{2,}#.*$" if current == "checks" else r"\s+#.*$", "", m.group(2)).strip())
        elif line[:1] in (" ", "\t") and line.strip():
            blocks[current].setdefault("?unreadable", []).append(line.strip())   # reported by _keys(); the block stays open
        else:
            current = None
    return values, blocks


def _globs(text):
    return [g.strip().strip("`") for g in text.split(",") if g.strip()]


def _keys():
    """The project's profile keys: every KEY_SPECS key at its written or absent value, `lanes`
    (name → {paths, command}), `trigger_paths` (kind → globs), `set` (the keys actually written)
    and `invalid` (written values that could not be read — treated as absent, lint warns)."""
    values, blocks = _checklist()
    conv = _conventions()
    out, written, invalid = {}, [], []
    files = {"merge-checklist": "specs/merge-checklist.md", "git-conventions": "specs/git-conventions.md"}
    for key in ("rigor", "compliance", "history"):   # each setting has one home
        if key in values:
            invalid.append(f"{key}: written in {files['merge-checklist']} but read only from {files['git-conventions']}")
    for key, (where, allowed, absent) in KEY_SPECS.items():
        elsewhere = conv.get(key) if where == "merge-checklist" else values.get(key)
        if elsewhere is not None:
            other = "git-conventions" if where == "merge-checklist" else "merge-checklist"
            invalid.append(f"{key}: written in {files[other]} but read only from {files[where]}")
        raw = values.get(key) if where == "merge-checklist" else _value(conv.get(key))
        val = absent
        if raw is not None:
            if allowed is int:
                ok, parsed = raw.isdigit() and int(raw) >= 1, int(raw) if raw.isdigit() else None
            elif allowed is str:
                ok, parsed = True, raw
            else:
                ok, parsed = raw.lower() in allowed, raw.lower()
            if ok:
                val = parsed
                written.append(key)
            else:
                invalid.append(f"{key}: {raw} is not {'a number ≥ 1' if allowed is int else ' | '.join(allowed)}")
        out[key] = val
    for block in ("lanes", "trigger_paths", "checks"):
        if block in values:
            invalid.append(f"{block}: '{values[block]}' on the key's line is not read — put each entry on its own indented line below it")
        elif block in blocks and not [k for k in blocks[block] if k != "?unreadable"]:
            invalid.append(f"{block}: the block has no readable entry")
        for bad in blocks.get(block, {}).pop("?unreadable", []):
            invalid.append(f"{block}: line '{bad[:60]}' is not 'name: value'")
    lanes = {}
    for name, text in blocks.get("lanes", {}).items():
        parts = _ARROW_RE.split(text, maxsplit=1)
        if _globs(parts[0]):
            lanes[name] = {"paths": _globs(parts[0]), "command": parts[1].strip() if len(parts) > 1 and parts[1].strip() else None}
        else:
            invalid.append(f"lanes: {name} names no path")
    triggers = {}
    for kind, text in blocks.get("trigger_paths", {}).items():
        if kind.lower() in TRIGGER_KINDS and _globs(text):
            triggers[kind.lower()] = _globs(text)
        else:
            invalid.append(f"trigger_paths: {kind} is not {' | '.join(TRIGGER_KINDS)} with at least one glob")
    checks = {}
    for name, text in blocks.get("checks", {}).items():
        # name: <moment>[, <moment>] → <command> [→ block | warn] [→ paths=<glob>, <glob>]
        # only the FIRST arrow separates the moments from the command, and only a trailing
        # "→ block | warn" / "→ paths=…" is an option: a command may contain arrows of its own
        head = _ARROW_RE.split(text, maxsplit=1)
        when = [w.strip().lower() for w in head[0].split(",") if w.strip()]
        command = head[1].strip() if len(head) > 1 else ""
        level, paths, bad = "block", [], [w for w in when if w not in CHECK_MOMENTS]
        while (m := _CHECK_OPTION_RE.search(command)):
            opt, command = m.group(1), command[:m.start()].strip()
            if opt.lower() in CHECK_LEVELS:
                level = opt.lower()
            else:
                paths = _globs(opt[6:])
        if len(command) > 1 and command[0] == command[-1] == "`" and "`" not in command[1:-1]:
            command = command[1:-1].strip()   # backticks around the whole command are markdown, inside it they are shell
        if command.lower().startswith("[e.g"):
            bad.append("the command is still the template's [e.g. …] placeholder")
        if re.search(r"(?:^|\s)→\s*\S*$", command):
            bad.append(f"'{command.rsplit('→', 1)[-1].strip() or '→'}' after the last arrow is not block | warn | paths=<globs>")
        if not when or bad or not command:
            invalid.append(f"checks: {name} is not '<{' | '.join(CHECK_MOMENTS)}>[, …] → <command> [→ block | warn] [→ paths=<globs>]'" + (f" (unreadable: {', '.join(bad)})" if bad else ""))
        else:
            checks[name] = {"when": when, "command": command, "level": level, "paths": paths}
    out["lanes"], out["trigger_paths"], out["checks"] = lanes, triggers, checks
    out["set"] = written + [k for k in ("lanes", "trigger_paths", "checks") if out[k] or (k == "checks" and k in blocks)]
    out["invalid"] = invalid
    return out


def _keys_segment(keys):
    """The phase card's ' · keys: …' segment: only what the project wrote; '' when nothing."""
    parts = []
    for k in keys["set"]:
        if k == "checks":
            parts.append("checks " + ", ".join(f"{n} ({', '.join(c['when'])}{'' if c['level'] == 'block' else ', warn'})" for n, c in keys[k].items()))
        elif k in ("lanes", "trigger_paths"):
            parts.append(f"{k} {', '.join(keys[k])}")
        elif KEY_SPECS.get(k, (None, None))[1] is str:
            parts.append(f"{k} set")
        else:
            parts.append(f"{k} {keys[k]}")
    return (" · keys: " + " · ".join(parts)) if parts else ""


def _security_of(fd):
    """Compliance baseline (the key, or rigor regulated) → the spec's `**Security**:` level (none|low|medium|high), or
    "missing" when the line is absent. None when the project keeps no compliance profile."""
    if _compliance(fd) != "baseline":
        return None
    f = fd / "spec.md"
    m = _SECURITY_RE.search(f.read_text(errors="replace")) if f.exists() else None
    return m.group(1).lower() if m else "missing"


def _pre_review(fd):
    """The pre-implement review this feature gets (references/rigor.md): by process level — P1
    skip, P2 lite, P3 full — except that the review follows the risk, not the size: at P1 a
    **Security**: medium / high feature still gets the lite review with its devil's advocate.
    Returns (level, why)."""
    p, sec = _process(fd), _security_of(fd)
    if p == 1:
        return ("lite", f"Security {sec}") if sec in ("medium", "high") else ("skip", "P1")
    if p == 2 and sec in ("medium", "high") and _rigor(fd)[0] == "regulated":
        return "full", f"Security {sec}"   # regulated × M runs at P2; the risk, not the size, brings the full review
    return ("lite", "P2") if p == 2 else ("full", "P3")
