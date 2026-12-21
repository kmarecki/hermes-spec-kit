"""Parsers of a feature's artifact files: bugs, tasks, acceptance criteria, decisions, test results."""

import re
import xml.etree.ElementTree as ET

from .core import (
    LEGACY_BUG_STATUSES, _AC_LINE_RE, _AC_TAG_RE, _AC_VERIFY_RE, _BUG_HEADER_RE, _EPIC_RE,
    _BLOCKED_RE, _HISTORY_ENTRY_RE, _IMPLEMENTED_BY_RE, _INLINE_CODE_RE, _MODULES_RE, _PATH_TOKEN_RE, _TASK_RE, _git,
)


def _parse_bugs(text):
    """Return list of {id, num, status, raw_status, verified_by} from bugs.md text."""
    bugs = []
    headers = list(_BUG_HEADER_RE.finditer(text))
    for i, m in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        body = text[m.end():end]
        # the Summary table may follow the last bug — cut at the separator
        body = body.split("\n---", 1)[0]
        sm = re.search(r"\*\*Status(?::\*\*|\*\*:)[ \t]*([^\n|]*)", body)
        # decoration (backticks, bold, an emoji) is not part of the word; "in progress" is in-progress
        words = re.findall(r"[a-z]+", sm.group(1).lower().replace("in progress", "in-progress").replace("in-progress", "inprogress")) if sm else []
        raw = "in-progress" if words[:1] == ["inprogress"] else (words[0] if words else "")
        status = LEGACY_BUG_STATUSES.get(raw, raw)
        vm = re.search(r"\*\*Verified-by\*\*:\s*([^\n]*)", body)
        verified_by = vm.group(1).strip() if vm else ""
        if verified_by.startswith("[") or verified_by in ("", "—", "-"):
            verified_by = ""
        bugs.append({"id": m.group(1), "num": int(m.group(2)), "status": status,
                     "raw_status": raw, "verified_by": verified_by})
    return bugs


def _task_mark(m):
    """The checkbox of a _TASK_RE match ('x', 'X', ' '), or None when the line has none."""
    return m.group("pre") if m.group("pre") is not None else m.group("post")


def _parse_tasks(text):
    tasks = []
    for m in _TASK_RE.finditer(text):
        mark = _task_mark(m)
        if mark is None:
            continue
        done = mark in "xX"
        end = text.find("\n", m.start())
        tasks.append({"id": m.group("id"), "done": done,
                      "kind": "BF" if m.group("id").startswith("BF") else "T",
                      "num": int(m.group("num")),
                      "blocked": None if done else _blocked_ref(text[m.start():end if end != -1 else len(text)])})
    return tasks


def _task_label(t):
    """'T002', or 'T002 (blocked on BUG-003)' — how a message names an open task."""
    return f"{t['id']} (blocked on {t['blocked']})" if t.get("blocked") else t["id"]


def _blocked_ref(line):
    """What an open task waits on — `BUG-<n>`, `D-<n>` or `env` — from its `[BLOCKED: …]` tag;
    None without one. A tag quoted in backticks is text, not a tag; the first tag wins."""
    m = _BLOCKED_RE.search(_INLINE_CODE_RE.sub("", line))
    return m.group(1) if m else None


def _ref_key(ref):
    """('BUG', 3) for 'BUG-003' and 'BUG-3' alike; ('env', 0) for env."""
    kind, _, num = ref.partition("-")
    return (kind, int(num)) if num.isdigit() else (ref, 0)


def _asks(fd):
    """The `ask` rows of decisions.md — blocking questions put to the owner (preflight.md 6):
    {id, num, open, unruled, bugs, nothing, cells_ok}. A question is open until the LAST cell of
    its row reads `answered D-<n>` and D-<n> is a `ruling` row of the same table — the word
    alone closes nothing (`unruled`: it says answered and names no ruling). The last cell, not
    the column name, so a table without `Confirm at` still closes one. `bugs`: the BUG numbers
    the row names — a bug named by an open question is not for the bugfix chain. `nothing`: the
    row says `blocks: nothing`. `cells_ok`: as many cells as the header."""
    f = fd / "decisions.md"
    if not f.exists():
        return []
    header, rows = None, []
    for line in f.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None and cells and cells[0].lower() == "id":
            header = [c.lower() for c in cells]
            continue
        m = re.match(r"D-(\d+)$", cells[0]) if header else None
        kind_at = header.index("kind") if header and "kind" in header else 2
        if m and len(cells) > kind_at:
            rows.append((int(m.group(1)), cells[kind_at].strip("`* ").lower(), cells, line))
    rulings = {num for num, kind, _, _ in rows if kind == "ruling"}
    out = []
    for num, kind, cells, line in rows:
        if kind != "ask":
            continue
        last = cells[-1].replace("`", "").replace("*", "").strip().lower()
        says = last.startswith("answered")
        ruled = says and any(int(n) in rulings for n in re.findall(r"\bd-(\d+)", last))
        out.append({"id": cells[0], "num": num, "open": not ruled, "unruled": says and not ruled,
                    "bugs": sorted({int(n) for n in re.findall(r"\bBUG-(\d+)", line)}),
                    "nothing": re.search(r"blocks:?\s+nothing", line, re.I) is not None,
                    "cells_ok": len(cells) == len(header)})
    return out


def _held_bugs(fd, bugs):
    """Ids of the open bugs an open question names: whether the feature fixes them is the
    owner's answer, so the bugfix chain leaves them (spec-kit-implement.md, Blocked tasks)."""
    named = {n for a in _asks(fd) if a["open"] for n in a["bugs"]}
    return [b["id"] for b in bugs if b["status"] in ("open", "in-progress") and b["num"] in named]


def _decision_nums(fd):
    """The numbers of every decisions.md row (D-###), whatever its kind."""
    return {int(r["id"].split("-")[1]) for r in _decisions(fd)[0]}


def _waiting(fd, tasks, bugs):
    """What the feature waits on: one entry per blocked task — {task, on, settled} — and one per
    open question — {ask, tasks}. A reference is settled when its bug is no longer open or
    in-progress (or is not in bugs.md at all: archived, or never there), or its decisions row is
    not an open ask; a task on a settled reference is taken up again."""
    open_bugs = {b["num"] for b in bugs if b["status"] in ("open", "in-progress")}
    open_asks = [a for a in _asks(fd) if a["open"]]
    ask_nums = {a["num"] for a in open_asks}
    out = []
    for t in tasks:
        if t.get("blocked"):
            kind, num = _ref_key(t["blocked"])
            settled = kind == "BUG" and num not in open_bugs or kind == "D" and num not in ask_nums
            out.append({"task": t["id"], "on": t["blocked"], "settled": settled})
    for a in open_asks:
        out.append({"ask": a["id"], "tasks": [t["id"] for t in tasks if t.get("blocked") and _ref_key(t["blocked"]) == ("D", a["num"])]})
    return out


def _implemented_by(fd):
    """Every agent that implemented the feature (references/evidence.md): the <agent> of the
    history.md implement entries plus the tasks.md `**Implemented-by**:` list. Sorted, lower-case."""
    agents = set()
    for h in (fd / "history.md", fd / "history-archive.md"):
        if not h.exists():
            continue
        for m in _HISTORY_ENTRY_RE.finditer(h.read_text(errors="replace")):
            parts = [x.strip() for x in m.group(2).split("|")]
            if len(parts) >= 3 and ("implement" in parts[1].lower() or parts[0].lower().startswith("phase 4")):
                agents.add(parts[2].lower())
    tf = fd / "tasks.md"
    if tf.exists():
        m = _IMPLEMENTED_BY_RE.search(tf.read_text(errors="replace"))
        if m and not m.group(1).strip().startswith("<"):
            # "claude, hermes" · "claude (Phase 1); hermes (Phase 2)" · "`claude`" — the first word of each item
            for item in re.split(r"[,;]", m.group(1)):
                w = re.match(r"\s*`?([A-Za-z][\w.-]*)", item)
                if w:
                    agents.add(w.group(1).lower())
    # implementation commits touching the feature: `Spec-Kit-Agent:` / `Co-Authored-By:` trailers (commits.md)
    rc, out = _git("log", "--format=%s%x1f%(trailers:key=Spec-Kit-Agent,key=Co-Authored-By,valueonly,separator=%x1f)%x1e", "--", str(fd))
    for rec in out.split("\x1e") if rc == 0 else []:
        subject, *values = rec.strip().split("\x1f")
        if re.match(r"(feat|fix)\b", subject):
            for v in values:
                w = re.match(r"\s*([A-Za-z][\w.-]*)", v)
                if w:
                    agents.add(w.group(1).lower())
    return sorted(agents)


_IMPLEMENTED_MODELS_RE = re.compile(r"^\*\*Implemented-models\*\*:\s*(.+)$", re.M)


def _model_id(text):
    """A model name as an id: 'Claude Opus 5.5 <noreply@…>' → 'claude-opus-5-5'; '`claude-opus-5-5`' unchanged."""
    name = re.sub(r"<[^>]*>", "", text).strip().strip("`").lower()
    return re.sub(r"[\s._]+", "-", name).strip("-")


def _implementing_models(fd):
    """Every model that implemented the feature (references/evidence.md): the tasks.md
    `**Implemented-models**:` list plus the Co-Authored-By trailers of the feature's feat:/fix:
    commits, as ids. `final_review: other-model` asks for a reviewer on none of them. Sorted."""
    models = set()
    tf = fd / "tasks.md"
    if tf.exists():
        m = _IMPLEMENTED_MODELS_RE.search(tf.read_text(errors="replace"))
        if m and not m.group(1).strip().startswith(("<", "[")):
            models.update(_model_id(x) for x in re.split(r"[,;]", m.group(1)) if _model_id(x))
    rc, out = _git("log", "--format=%s%x1f%(trailers:key=Co-Authored-By,valueonly,separator=%x1f)%x1e", "--", str(fd))
    for rec in out.split("\x1e") if rc == 0 else []:
        subject, *values = rec.strip().split("\x1f")
        if re.match(r"(feat|fix)\b", subject):
            models.update(_model_id(v) for v in values if _model_id(v))
    return sorted(models)


def _epic_of(fd):
    """The epic short-name from spec.md `**Epic**: name`; None when absent or a template placeholder."""
    f = fd / "spec.md"
    if not f.exists():
        return None
    m = _EPIC_RE.search(f.read_text(errors="replace"))
    return m.group(1) if m and m.group(1).lower() not in ("epic", "none") else None


def _modules_of(fd):
    """Module names from plan.md `**Modules**: a, b`; [] when absent or a template placeholder."""
    f = fd / "plan.md"
    if not f.exists():
        return []
    m = _MODULES_RE.search(f.read_text(errors="replace"))
    if not m or m.group(1).lstrip().startswith("["):
        return []
    # "a, b — why" / "none — why": the list ends at the first dash separator
    names = re.split(r"\s+[—–-]\s+", m.group(1), maxsplit=1)[0]
    if names.strip().strip("`").lower() in ("none", "n/a", "-", "—"):
        return []
    return [x.strip().strip("`") for x in names.split(",") if x.strip()]


def _parse_acs(fd):
    """Acceptance criteria from spec.md: [{id, num, frs, level, reason}] in file order."""
    spec = fd / "spec.md"
    if not spec.exists():
        return []
    acs = []
    for m in _AC_LINE_RE.finditer(spec.read_text(errors="replace")):
        line = m.group(0)
        vm = _AC_VERIFY_RE.search(line)
        acs.append({"id": f"AC-{m.group(1)}", "num": int(m.group(1)),
                    "frs": sorted(set(re.findall(r"FR-\d{3}", line))),
                    "level": vm.group(1).lower() if vm else None,
                    "reason": (vm.group(2) or "").strip() if vm else ""})
    return acs


def _ac_test_tasks(fd):
    """{AC id: [task line, …]} for tasks.md lines carrying [TEST] and [AC-###]."""
    tasks = fd / "tasks.md"
    found = {}
    if not tasks.exists():
        return found
    for line in tasks.read_text(errors="replace").splitlines():
        if "[TEST]" in line:
            for n in _AC_TAG_RE.findall(line):
                found.setdefault(f"AC-{n}", []).append(line)
    return found


def _parse_results(paths):
    """Test cases from JUnit XML and TRX files: [{name, outcome: pass|fail|skip, file, owner}].
    `owner` is where the test lives — JUnit classname + its testsuite's name/file, TRX the
    TestMethod className — used to keep AC matching inside the feature's own test files."""
    cases = []
    for path in paths:
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError):
            continue
        trx_class = {}
        for el in root.iter():
            if el.tag.rsplit("}", 1)[-1] == "UnitTest":
                tm = next((c for c in el if c.tag.rsplit("}", 1)[-1] == "TestMethod"), None)
                if tm is not None:
                    trx_class[el.get("id")] = tm.get("className") or ""
        suites = [el for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "testsuite"]
        suite_of = {id(tc): su for su in suites for tc in su if tc.tag.rsplit("}", 1)[-1] == "testcase"}
        for el in root.iter():
            tag = el.tag.rsplit("}", 1)[-1]
            if tag == "testcase":                                 # JUnit (Vitest, Cypress, jest, pytest)
                name = " ".join(filter(None, [el.get("classname"), el.get("name")]))
                kids = {c.tag.rsplit("}", 1)[-1] for c in el}
                outcome = "fail" if kids & {"failure", "error"} else "skip" if "skipped" in kids else "pass"
                su = suite_of.get(id(el))
                owner = " ".join(filter(None, [el.get("classname"), el.get("file"),
                                               su.get("name") if su is not None else None,
                                               su.get("file") if su is not None else None]))
                cases.append({"name": name, "outcome": outcome, "file": str(path), "owner": owner})
            elif tag == "UnitTestResult":                         # TRX (dotnet test --logger trx)
                o = (el.get("outcome") or "").lower()
                outcome = "pass" if o == "passed" else "fail" if o in ("failed", "error", "timeout", "aborted") else "skip"
                name = el.get("testName") or ""
                owner = " ".join(filter(None, [trx_class.get(el.get("testId")), name]))
                cases.append({"name": name, "outcome": outcome, "file": str(path), "owner": owner})
    return cases


_FIXTURE_RE = re.compile(r"fixture|testdata|golden", re.I)

_PROBE_NAME_RE = re.compile(r"[\w.-]+-probe-[\w.-]+\.txt")

_NOT_TEST_EXT = {"txt", "md", "json", "xml", "yml", "yaml", "sh", "ps1", "net", "com", "io", "org", "eu"}


def _test_file_stems(fd):
    """Stems of the files named on [TEST] [AC-###] tasks ('tests/api/FooTests.cs' → 'FooTests',
    'cypress/e2e/a-b.cy.js' → 'a-b'): a test result belongs to this feature when its owner
    (class / spec file) carries one of them. Empty → no scoping (match AC ids repo-wide)."""
    stems = set()
    for lines in _ac_test_tasks(fd).values():
        for line in lines:
            for tok in _PATH_TOKEN_RE.findall(line):
                base = tok.rsplit("/", 1)[-1]
                if "evidence/" in tok or base.rsplit(".", 1)[-1].lower() in _NOT_TEST_EXT:
                    continue                                # evidence files, docs, scripts, host names
                stem = base.split(".", 1)[0]
                if len(stem) >= 4:
                    stems.add(stem)
    return stems


def _decisions(fd):
    """Rows of the decisions.md table as dicts keyed by the lower-cased header; ([], False) when
    the file or table is absent. The bool says whether the table has a `Confirm at` column."""
    f = fd / "decisions.md"
    if not f.exists():
        return [], False
    header, rows = None, []
    for line in f.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None and cells and cells[0].lower() == "id":
            header = [c.lower() for c in cells]
        elif header and re.match(r"D-\d+", cells[0]):
            rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows, bool(header and "confirm at" in header)


_WAIVER_RULE_RE = re.compile(r"rule:\s*`?([A-Za-z0-9_-]+)`?(?:\s*·\s*`?([A-Za-z0-9_./-]+)`?)?")
_QUOTED_RE = re.compile(r"\"([^\"]+)\"|“([^”]+)”")


def _waivers(fd):
    """decisions.md rows of kind `waiver`: the rule (and subject) named in Taken as
    `rule: <id>[ · <subject>]`, and the human's quoted words in Source (`user …: "<words>"`).
    A row without a rule, from an agent or without quoted words is listed but not valid."""
    out = []
    for row in _decisions(fd)[0]:
        if row.get("kind", "").strip("`* ").lower() != "waiver":
            continue
        taken = row.get("taken", "")
        m = _WAIVER_RULE_RE.search(taken)
        source = row.get("source", "").strip("`* ")
        q = _QUOTED_RE.search(source)
        why = ("names no rule (Taken: 'rule: <id>[ · <subject>]')" if not m else
               "has text after 'rule: <id>[ · <subject>]' in Taken — a subject is written after ' · ', and nothing follows it" if taken[m.end():].strip(" `*") else
               "is not a human's (Source must be user: \"<quoted words>\")" if not source.lower().startswith("user") else
               "quotes no words (Source: user: \"<quoted words>\")" if not q else None)
        out.append({"id": row["id"], "rule": m.group(1) if m else None, "subject": m.group(2) if m else None,
                    "words": (q.group(1) or q.group(2)) if q and not why else None, "valid": why is None, "why": why})
    return out


def _subject_covers(subject, finding):
    """A waiver's subject narrows it to the findings that name it. An id subject (AC-001, T004)
    leaves a finding that names no id of its kind covered — it is feature-wide."""
    if not subject:
        return True
    text = f"{finding.get('file') or ''} {finding.get('msg', '')}"
    m = re.fullmatch(r"([A-Z]+)(-?)\d+", subject)
    if m:
        named = re.findall(rf"\b{m.group(1)}{m.group(2)}\d+\b", text)
        return not named or subject in named
    return subject in text


def _apply_waivers(findings, waivers, key, not_waivable=()):
    """Turn each error a valid waiver names (finding[key] = its rule) into a warning naming the
    row. Findings marked waivable False, and ids in not_waivable, keep their severity."""
    valid = [w for w in waivers if w["valid"] and w["rule"] not in not_waivable]
    for f in findings:
        if f["severity"] != "error" or f.get("waivable") is False:
            continue
        w = next((w for w in valid if w["rule"] == f.get(key) and _subject_covers(w["subject"], f)), None)
        if w:
            f.update(severity="warning", waived_by=w["id"], msg=f"waived by {w['id']} (user: \"{w['words']}\") — {f['msg']}")
    return findings


def _assumptions(fd):
    """Assumptions still waiting for a human, by the checkpoint that confirms them
    (decisions.md `Confirm at`: demo | final-review; `confirmed …` / `reversed …` = settled)."""
    out = {"demo": [], "final-review": [], "unset": []}
    for row in _decisions(fd)[0]:
        if row.get("kind", "").lower() != "assumption":
            continue
        at = row.get("confirm at", "").lower().strip("` ")
        if at.startswith(("confirmed", "reversed")):
            continue
        out["demo" if at.startswith("demo") else "final-review" if at.startswith("final") else "unset"].append(row["id"])
    return out
