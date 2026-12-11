"""Discovery folders (spec-kit-discovery): the cycle and the stage derived from the files, and their lint.

A discovery lives in <discovery_dir>/<NNN-name>/: brief.md, design.md, review.md, decisions.md,
spikes.md and spikes/SP-###-name.md — and, from the hand-off on, design-history.md: the annotated
design as it stood, kept cold, while design.md is distilled to what is to be built. It may loop: every row of the brief's `## Refinements` table
opens a new cycle, and review rounds and spike plans name the cycle they belong to."""

import re
from pathlib import Path

from .settings import _conventions, _project_rigor

DISCOVERY_DA_VALUES = ("fresh", "other-model", "other-family", "other-agent")
_DA_BY_RIGOR = {"mvp": "fresh", "standard": "other-model", "regulated": "other-family"}
_SPIKE_OPEN = ("planned", "running")
_SPIKE_DONE = ("confirmed", "refuted", "partial")
_SPIKE_STATUSES = _SPIKE_OPEN + _SPIKE_DONE + ("blocked", "deferred", "invalidated", "dropped")
_COMMIT_REF_RE = re.compile(r"\b[0-9a-f]{7,40}\.\.\.?[0-9a-f]{7,40}\b|\bcommit `[0-9a-f]{7,40}`|`(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}`")
_ALLOWED_FENCES = ("", "text", "txt", "plaintext", "json", "yaml", "yml", "mermaid", "markdown", "md")

_STATUS_RE = re.compile(r"\*\*Status\*\*:\s*\[?([a-z-]+)", re.I)
_ROUND_RE = re.compile(r"^## Round (\d+)\s*—[^\n]*?(?:—\s*cycle (\d+)\s*)?—\s*(D2 design|D2 cut|D5 readiness)[^\n]*$", re.M | re.I)
_VERDICT_RE = re.compile(r"^\*\*Verdict\*\*:\s*(READY-FOR-EPIC|READY-WITH-RISKS|NOT-READY)\s*$", re.M)
_APPROVED_RE = re.compile(r"^\*\*Approved-by\*\*:[ \t]*(\S[^\n]*)$", re.M)
_CYCLE_RE = re.compile(r"^## Cycle (\d+)\b[^\n]*$", re.M)
_DISTILLED_RE = re.compile(r"\*\*Distilled\*\*:[^\n]*checked by[ \t]*(\S[^\n]*)")
_FINDING_REF_RE = re.compile(r"\bF\d{1,3}\b")
_SUPERSEDED_PASSIVE = re.compile(r"\b(?:reversed|superseded)\b", re.I)
_SUPERSEDED_ACTIVE = re.compile(r"\b(?:revers(?:ing|es)|supersed(?:ing|es))\b", re.I)


def _discovery_dir():
    d = _conventions().get("discovery_dir")
    return Path(d) if d else None


def _read(p):
    return p.read_text(errors="replace") if p.exists() else ""


def _rows(text, first_cell):
    """Table rows whose first cell matches `first_cell` (a regex), as lists of stripped cells."""
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and re.fullmatch(first_cell, cells[0]):
                out.append(cells)
    return out


def _filled(cell):
    """A cell a person filled in: not empty, not a dash, not a template placeholder."""
    c = (cell or "").strip()
    return bool(c) and c not in ("—", "-") and not c.startswith("[")


def _sections(text, rx):
    """[(match, body)] for each header matched by `rx`, the body running to the next such header."""
    ms = list(rx.finditer(text))
    return [(m, text[m.end():(ms[i + 1].start() if i + 1 < len(ms) else len(text))]) for i, m in enumerate(ms)]


def _cycle(brief):
    """The current cycle: 1, or the highest cycle a `## Refinements` row opened."""
    section = brief.split("## Refinements", 1)[1].split("\n## ", 1)[0] if "## Refinements" in brief else ""
    nums = [int(r[0]) for r in _rows(section, r"\d+") if len(r) > 2 and _filled(r[2])]
    return max([1] + nums)


def _rounds(review):
    """Review rounds: [{n, cycle, kind, verdict, approved, findings}] — a round without `cycle N` is cycle 1."""
    out = []
    for m, body in _sections(review, _ROUND_RE):
        if "[YYYY" in m.group(0):               # the template's own example round
            continue
        v, a = _VERDICT_RE.search(body), _APPROVED_RE.search(body)
        findings = [{"id": c[0], "severity": c[1].lower(), "outcome": c[5] if len(c) > 5 else "", "applied": c[6] if len(c) > 6 else ""}
                    for c in _rows(body, r"F\d+") if len(c) > 1 and "/" not in c[1]]
        out.append({"n": int(m.group(1)), "cycle": int(m.group(2) or 1), "kind": m.group(3).upper()[:2], "cut": m.group(3).lower().endswith("cut"),
                    "verdict": v.group(1) if v else None, "approved": bool(a and _filled(a.group(1))), "findings": findings})
    return out


def _spikes(text):
    """Spike rows by cycle: ([{id, cycle, status, result}], {cycle: approved}). Rows before any `## Cycle N` are cycle 1."""
    parts = _sections(text, _CYCLE_RE)
    blocks = [(int(m.group(1)), body) for m, body in parts] or ([(1, text)] if text.strip() else [])
    spikes, approved = [], {}
    for cycle, body in blocks:
        a = _APPROVED_RE.search(body)
        approved[cycle] = bool(a and _filled(a.group(1)))
        header = next((c for c in _rows(body, r"ID") if "Status" in c), None)
        si = header.index("Status") if header else 6
        for c in _rows(body, r"SP-\d+"):
            status = c[si].lower() if len(c) > si else ""
            if "/" in status:                      # the template's own example row
                continue
            spikes.append({"id": c[0], "cycle": cycle, "status": status, "result": c[si + 1] if len(c) > si + 1 else ""})
    return spikes, approved


def _finding_open(f):
    """A finding stays open until it has an outcome and — when that outcome changes the design
    (accept, or an owner ruling) — until `Applied in` names where it was applied."""
    out = f["outcome"].lower()
    if not _filled(f["outcome"]) or "awaiting" in out:
        return True
    # reject, defer and accept-risk leave the design as it is; only an accept or a ruling must be applied
    return not out.startswith(("reject", "defer", "accept-risk")) and not _filled(f["applied"])


def devils_advocate():
    """Who attacks a discovery design: `discovery_da`, else by rigor."""
    v = (_conventions().get("discovery_da") or "").lower()
    return v if v in DISCOVERY_DA_VALUES else _DA_BY_RIGOR.get(_project_rigor(), "other-model")


def next_discovery_id():
    d = _discovery_dir()
    nums = [int(m.group(1)) for p in (d.glob("*") if d and d.is_dir() else []) for m in [re.match(r"(\d{2,6})-", p.name)] if m and p.is_dir()]
    return f"{(max(nums) + 1) if nums else 1:03d}"


def list_discoveries():
    d = _discovery_dir()
    return sorted(p.name for p in d.iterdir() if p.is_dir() and not p.name.startswith(".")) if d and d.is_dir() else []


_CAP_RE = re.compile(r"\*\*(?:1\.0|V1) scope cap\*\*:\s*(\d+)")   # V1: the spelling before 1.0 / 2.0 / 3.0
_IN_FIRST = ("In 1.0", "In V1")
CUT_ROUND_FROM_CYCLE = 3


def _scope(brief, design):
    """1.0 scope rows against the brief's appetite: {must, could, cap, over} and the must ids.
    A row is `could` when the table has a Priority column that says so; without the column every row is must."""
    header = next((c for c in _rows(design, r"ID") if any(k in c for k in _IN_FIRST)), None)
    pi = header.index("Priority") if header and "Priority" in header else None
    must, could = [], []
    for c in _rows(design, r"SC-\d+"):
        if len(c) > 1 and _filled(c[1]):
            (could if pi is not None and len(c) > pi and c[pi].lower().startswith("could") else must).append(c[0])
    m = _CAP_RE.search(brief)
    cap = int(m.group(1)) if m else None
    return {"must": len(must), "could": len(could), "cap": cap, "over": cap is not None and len(must) > cap}, sorted(set(must))


def epic_of(discovery):
    """The epic directory whose epic.md names this discovery in `**Discovery**:` — or None."""
    epics_dir = _conventions().get("epics_dir")
    if not epics_dir or not Path(epics_dir).is_dir():
        return None
    rx = re.compile(rf"\*\*Discovery\*\*:\s*`?{re.escape(discovery)}(?![\w-])")
    return next((p.parent for p in sorted(Path(epics_dir).glob("*/epic.md")) if rx.search(_read(p))), None)


def superseded(decisions):
    """Rulings a later ruling reversed or replaced: (declared, named). `declared` are the first cells of the
    table under `## Superseded` in decisions.md; `named` are {ruling: by} read from the rulings' own words —
    "DD-040 reversed", "DD-048 is superseded by …" (the ids before the word), "reversing DD-040" (after it)."""
    section = decisions.split("## Superseded", 1)[1].split("\n## ", 1)[0] if "## Superseded" in decisions else ""
    declared = {c[0] for c in _rows(section, r"DD-\d+")}
    named = {}
    for c in _rows(decisions.split("## Superseded", 1)[0], r"DD-\d+"):
        for clause in re.split(r"[,;.]", c[5] if len(c) > 5 else ""):
            for rx, before in ((_SUPERSEDED_PASSIVE, True), (_SUPERSEDED_ACTIVE, False)):
                m = rx.search(clause)
                if m:
                    for i in re.findall(r"DD-\d+", clause[:m.start()] if before else clause[m.end():]):
                        if i != c[0]:
                            named.setdefault(i, c[0])
    return declared, named


def _distilled(design, history, decisions):
    """The hand-off's distillation, once design-history.md exists: (errors, warnings). design.md is then what is
    to be built — every scope row and criterion of the annotated design still in it, no finding ids, a named
    checker — and decisions.md lists the rulings a later one reversed."""
    errors, warnings = [], []
    ids = lambda text: set(re.findall(r"\b(?:SC|DAC)-\d+", text))
    lost = sorted(ids(history) - ids(design))
    if lost:
        errors.append(f"design.md lost {', '.join(lost)} in the distillation — design-history.md holds them; a row or criterion leaves by a ruling, not by a rewrite")
    cited = sorted(set(_FINDING_REF_RE.findall(design.split("## After hand-off", 1)[0])), key=lambda f: int(f[1:]))
    if cited:
        warnings.append(f"design.md is distilled but still cites finding(s) {', '.join(cited[:6])}{' …' if len(cited) > 6 else ''} — it says what is to be built; "
                        "the findings stay in design-history.md and review.md")
    m = _DISTILLED_RE.search(design)
    if not m or not _filled(m.group(1)):
        warnings.append("design.md is distilled but names no checker — `**Distilled**: [date] from design-history.md — checked by [agent · model]`: "
                        "a reader other than the author compares the two files (nothing of 1.0 lost, changed or added)")
    declared, named = superseded(decisions)
    for old, by in sorted(named.items()):
        if old not in declared:
            warnings.append(f"decisions.md: {by} reverses or supersedes {old}, which `## Superseded` does not list — add the row (ruling, by, what still stands) "
                            "so a reader of one ruling is not misled")
    return errors, warnings


def _handoff(discovery, design, decisions, spikes, late, must_rows, brief_text=""):
    """What the design promised against the epic that names it: (report | None, errors, warnings).
    Acceptance criteria (DAC-##) must appear in epic.md; 1.0 scope rows (SC-##) and deferred spikes in
    features.md — or be dropped by name in epic.md; rulings (DD-###) should be cited in the epic plan.
    Each check starts when the epic file it reads exists."""
    errors, warnings = [], []
    dacs = sorted(set(re.findall(r"\bDAC-\d+", design)))
    scope = must_rows                      # `could` rows may be left out by the epic without a word
    if late and not _CAP_RE.search(brief_text):
        warnings.append("brief.md sets no appetite (`**1.0 scope cap**: N rows`) — nothing bounds what the design may add")
    if late and not (dacs and scope):
        warnings.append("design.md has no DAC-## acceptance criteria or no SC-## scope rows — the hand-off to an epic cannot be checked for coverage")
    ed = epic_of(discovery)
    if ed is None:
        return None, errors, warnings
    epic, plan, features = _read(ed / "epic.md"), _read(ed / "plan.md"), _read(ed / "features.md")
    has = lambda i, text: re.search(rf"\b{i}\b", text) is not None
    uncovered = [d for d in dacs if not has(d, epic)]
    for d in uncovered:
        errors.append(f"hand-off: acceptance criterion {d} of design.md is not carried by {ed.name}/epic.md — cite it in an EAC, or drop it there by name with the owner's words")
    if features:
        deferred = [x["id"] for x in spikes if x["status"] == "deferred"]
        for i in scope + deferred:
            if not has(i, features) and not has(i, epic):
                uncovered.append(i)
                what = "deferred spike" if i.startswith("SP-") else "1.0 scope row"
                errors.append(f"hand-off: {what} {i} reaches no row of {ed.name}/features.md — name it in the feature that delivers it, or drop it by name in epic.md")
    if plan:
        gone = superseded(decisions)[0]        # a ruling a later one reversed is not the epic's to carry
        for c in _rows(decisions.split("## Superseded", 1)[0], r"DD-\d+"):
            if "ruling" in " ".join(c).lower() and c[0] not in gone and not has(c[0], plan) and not has(c[0], epic):
                warnings.append(f"hand-off: ruling {c[0]} is not cited in {ed.name}/plan.md — the epic should carry it as an ED-### and not decide it again")
    return {"epic": ed.name, "acceptance_criteria": len(dacs), "scope_rows": len(scope), "uncovered": uncovered}, errors, warnings


def _lint(rd, brief, design, rounds, decisions, spikes, cycle, status):
    errors, warnings = [], []
    history = _read(rd / "design-history.md")
    if history:
        errors, warnings = _distilled(design, history, decisions)
    elif status == "accepted":
        warnings.append("handed off without a distilled design — design.md still carries its history (findings, rounds, what was cut); "
                        "distil it: design-history.md keeps the annotated text, design.md says what is to be built")
    for r in rounds:
        for f in r["findings"]:
            if not _filled(f["outcome"]):
                errors.append(f"review.md round {r['n']}: finding {f['id']} has no outcome — accept, reject with the evidence, or an owner ruling (DD-###)")
            for rd_id in re.findall(r"DD-\d+", f["outcome"]):
                if not re.search(rf"\|\s*{rd_id}\s*\|", decisions):
                    errors.append(f"review.md round {r['n']}: finding {f['id']} cites {rd_id}, which decisions.md does not hold")
    for c in _rows(decisions.split("## Superseded", 1)[0], r"DD-\d+"):
        row = " | ".join(c)
        if "ruling" in row.lower() and not re.search(r"[\"“][^\"”]{2,}[\"”]", row):
            errors.append(f"decisions.md: ruling {c[0]} does not quote the owner's words")
    # a discovery's record must read the same after a squash merge: it cites rounds, findings, rulings and
    # sections, never a commit (spike write-ups may name the versions of the tools they measured)
    for name in ("brief.md", "design.md", "design-history.md", "review.md", "decisions.md", "spikes.md"):
        hit = _COMMIT_REF_RE.search(_read(rd / name))
        if hit:
            warnings.append(f"{name}: cites a commit ({hit.group(0).strip()}) — a merge may squash it away; name the round, finding, ruling or section instead")
    writeups = {m.group(1) for p in (rd / "spikes").glob("SP-*.md") for m in [re.match(r"(SP-\d+)", p.name)] if m} if (rd / "spikes").is_dir() else set()
    for s in spikes:
        if s["status"] not in _SPIKE_STATUSES:
            errors.append(f"spikes.md: {s['id']} has status '{s['status']}' — one of {', '.join(_SPIKE_STATUSES)}")
        if s["status"] in _SPIKE_DONE:
            if s["id"] not in writeups:
                errors.append(f"spikes.md: {s['id']} is {s['status']} but has no write-up spikes/{s['id']}-name.md")
            if not _filled(s["result"]):
                errors.append(f"spikes.md: {s['id']} is {s['status']} but names no consequence — the design.md sections it changed, or 'none: the design holds'")
        if s["status"] == "invalidated" and not re.search(r"SP-\d+|dropped", s["result"], re.I):
            errors.append(f"spikes.md: {s['id']} is invalidated — name the spike that re-runs it (→ SP-###) or 'dropped' with the ruling")
    for lang in re.findall(r"^```([A-Za-z0-9_+-]*)[ \t]*$", design, re.M)[::2]:
        if lang.lower() not in _ALLOWED_FENCES:
            warnings.append(f"design.md holds a `{lang}` code block — a discovery design is high-level (prose, data shapes, diagrams); code belongs to a feature's plan")
    ready = next((r for r in reversed(rounds) if r["kind"] == "D5" and r["cycle"] == cycle and (r["verdict"] or "").startswith("READY")), None)
    if status == "accepted" and not ready:
        errors.append(f"brief.md says accepted, but cycle {cycle} has no READY readiness round in review.md")
    if ready and _project_rigor() == "regulated" and not ready["approved"]:
        errors.append(f"review.md round {ready['n']}: rigor regulated — a READY verdict needs **Approved-by**: a named human, quoted")
    return errors, warnings


def discovery_report(discovery):
    """One discovery: cycle, stage, what comes next, spike counts, lint — derived from its files."""
    d = _discovery_dir()
    if d is None:
        return {"error": "git-conventions.md sets no discovery_dir — discoveries are not kept in this project (spec-kit discovery asks for it on first use)"}
    rd = d / discovery
    if not rd.is_dir():
        return {"error": f"no discovery '{discovery}' in {d}", "available": list_discoveries(), "next_discovery_id": next_discovery_id()}
    brief, design, review = _read(rd / "brief.md"), _read(rd / "design.md"), _read(rd / "review.md")
    decisions, spikes_text = _read(rd / "decisions.md"), _read(rd / "spikes.md")
    sm = _STATUS_RE.search(brief)
    status = sm.group(1).lower() if sm else None
    cycle, rounds = _cycle(brief), _rounds(review)
    spikes, approved = _spikes(spikes_text)
    errors, warnings = _lint(rd, brief, design, rounds, decisions, spikes, cycle, status)
    mine = [r for r in rounds if r["cycle"] == cycle]
    design_rounds = [r for r in mine if r["kind"] == "D2"]
    scope, must_rows = _scope(brief, design)
    if scope["over"]:
        errors.append(f"1.0 scope: {scope['must']} must rows against the appetite's cap of {scope['cap']} (brief.md) — move rows to `could` or a later version, "
                      "or raise the cap by an owner ruling")
    cut_due = cycle >= CUT_ROUND_FROM_CYCLE and not any(r["cut"] for r in mine)
    blocking = [f["id"] for r in design_rounds for f in r["findings"] if f["severity"] == "blocking" and _finding_open(f)]
    readiness = next((r for r in reversed(mine) if r["kind"] == "D5" and r["verdict"]), None)
    # a verdict speaks for the design it read: a design round recorded after it (a pasted review, new findings)
    # makes it stale — the files give rounds an order, and nothing else
    stale = readiness and next((r["n"] for r in design_rounds if r["n"] > readiness["n"]), None)
    stale_verdict, readiness = (readiness, None) if stale else (None, readiness)
    open_spikes = [s["id"] for s in spikes if s["status"] in _SPIKE_OPEN]
    blocked = [s["id"] for s in spikes if s["status"] == "blocked"]
    da = devils_advocate()
    if status == "dropped":
        stage, nxt = "dropped", "nothing — the discovery was dropped"
    elif not brief:
        stage, nxt = "D1 frame", "write brief.md; WAIT for the owner"
    elif not design:
        stage, nxt = "D2 design", "draft design.md with the owner"
    elif not design_rounds:
        stage, nxt = "D2 design", f"cycle {cycle}: run a devil's advocate round ({da}) on {'the changes since the last cycle' if cycle > 1 else 'the design'}"
    elif blocking:
        stage, nxt = "D2 design", f"blocking finding(s) open: {', '.join(blocking)} — settle each, then the next round reviews the delta"
    elif cut_due:
        stage, nxt = "D2 design", (f"cycle {cycle}: a cut round is due (`D2 cut`) — the devil's advocate names what can leave 1.0 or be simplified "
                                   "for the brief's goal, before anything more is added")
    elif cycle not in approved:
        stage, nxt = "D3 spike plan", f"add `## Cycle {cycle}` to spikes.md: sort the gaps, plan the spikes (or state that none are needed); WAIT for the owner"
    elif not approved[cycle]:
        stage, nxt = "D3 spike plan", f"the cycle {cycle} spike plan waits for the owner's approval (**Approved-by**:)"
    elif open_spikes:
        stage, nxt = "D4 spikes", f"run {open_spikes[0]} ({len(open_spikes)} spike(s) open)"
    elif blocked:
        stage, nxt = "D4 spikes", f"blocked spike(s): {', '.join(blocked)} — the owner unblocks, defers or drops each"
    elif stale_verdict:
        stage, nxt = "D5 reconcile", (f"round {stale} came after the readiness round {stale_verdict['n']} ({stale_verdict['verdict']}) — that verdict no longer "
                                      f"covers the design: run the readiness round ({da}) on the delta; WAIT for the owner")
    elif not readiness:
        stage, nxt = "D5 reconcile", f"reconcile design.md, then the readiness round ({da}); WAIT for the owner"
    elif readiness["verdict"] == "NOT-READY":
        stage, nxt = "reopen", f"round {readiness['n']} says NOT-READY — record why as a row in brief.md `## Refinements` (cycle {cycle + 1}), which opens the next cycle"
    elif status == "accepted":
        stage, nxt = "accepted", "handed off — a later refinement opens a new cycle (brief.md `## Refinements`)"
    else:
        distil = "" if (rd / "design-history.md").exists() else "distil design.md (design-history.md keeps the annotated text) and list the superseded rulings; then "
        stage, nxt = "D6 hand-off", distil + "set brief.md Status to accepted and start the epic with **Discovery**: " + discovery
    handoff, h_err, h_warn = _handoff(discovery, design, decisions, spikes, stage in ("D5 reconcile", "D6 hand-off", "accepted"), must_rows, brief)
    errors, warnings = errors + h_err, warnings + h_warn
    counts = {k: sum(1 for s in spikes if s["status"] == k) for k in _SPIKE_STATUSES}
    nums = [int(s["id"].split("-")[1]) for s in spikes]
    return {"discovery": discovery, "status": status, "cycle": cycle, "stage": stage, "next": nxt,
            "verdict": readiness["verdict"] if readiness else None, "devils_advocate": da,
            "rounds": len(rounds), "spikes": counts, "next_spike": open_spikes[0] if open_spikes else None,
            "next_spike_id": f"SP-{(max(nums) + 1) if nums else 1:03d}", "scope": scope, "handoff": handoff, "errors": errors, "warnings": warnings,
            "note": "derived from the files on every call; a new row in brief.md `## Refinements` opens the next cycle"}
