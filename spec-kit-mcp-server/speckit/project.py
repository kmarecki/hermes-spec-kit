"""project_status: what the project has set up, what is still unanswered, and hints."""

import re
from pathlib import Path

from .artifacts import _epic_of, _modules_of
from .core import CLOSE_DOCS, LEGACY_STATE_FILE, SPECS_DIR
from .discovery import _discovery_dir, list_discoveries, discovery_report
from .epics import _EPIC_STATUS_RE, _epic_followups, _epic_progress
from .settings import _adr_dir, _duplicate_adr_msg, _compliance, _security_off, _constitution_state, _conventions, _delivery, _profile, _project_rigor


def project_report():
    """Constitution, conventions, profile keys, delivery answers, epics and hints — as a dict."""
    features = sorted(d.name for d in SPECS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")) if SPECS_DIR.is_dir() else []
    conv = _conventions()
    hints = []
    if _security_off():
        hints.append("rigor: regulated with compliance: none — the security profile is switched off by the project (no **Security** level, threat model, [SEC] tasks, "
                     "security scans or security approver); change control stays regulated. Delete the compliance line to switch it back on")
    if conv.get("epics_dir") and (conv.get("epics_index") or "on").lower() == "on" and Path(conv["epics_dir"]).is_dir() \
            and not (Path(conv["epics_dir"]) / "README.md").exists() and any(Path(conv["epics_dir"]).glob("*/epic.md")):
        hints.append(f"epics_index is on but {conv['epics_dir']}/README.md is missing — create it from epics-index-template.md (spec-kit epic status)")
    if not conv.get("epics_dir"):
        by_epic = {}
        for f in features:
            e = _epic_of(SPECS_DIR / f)
            if e:
                by_epic.setdefault(e, []).append(f)
        for e, fs in by_epic.items():
            if len(fs) >= 3:
                hints.append(f"{len(fs)} specs name epic '{e}' but no epics_dir is set — consider an epic plan (spec-kit epic {e})")
    if conv.get("design_dir"):
        dd = Path(conv["design_dir"])
        missing = [n for n in ("system.md", "README.md") if not (dd / n).exists()]
        if missing:
            hints.append(f"design_dir {dd} has no {' / '.join(missing)} — run 'spec-kit design map' (system view, module map, module docs, ADRs)")
    if not conv.get("design_dir"):
        by_module = {}
        for f in features:
            fd = SPECS_DIR / f
            if any((fd / c).exists() for c in CLOSE_DOCS):
                for m in _modules_of(fd):
                    by_module.setdefault(m, []).append(f)
        for m, fs in by_module.items():
            if len(fs) >= 3:
                hints.append(f"{len(fs)} closed features name module '{m}' but no design_dir is set — consider a module design doc (spec-kit design {m})")
    epics = []
    if conv.get("epics_dir") and Path(conv["epics_dir"]).is_dir():
        for d in sorted(p for p in Path(conv["epics_dir"]).iterdir() if p.is_dir() and ((p / "epic.md").exists() or (p / "features.md").exists())):
            etext = (d / "epic.md").read_text(errors="replace") if (d / "epic.md").exists() else ""
            ftext = (d / "features.md").read_text(errors="replace") if (d / "features.md").exists() else ""
            sm = _EPIC_STATUS_RE.search(etext)
            status = sm.group(1).lower() if sm else None
            open_fu = [r["id"] for r in _epic_followups(d / "features.md") if r["open"]]
            epics.append({"epic": d.name, "status": status, "features": _epic_progress(d / "features.md"), "follow_ups_open": open_fu})
            if status == "closed" and open_fu:
                hints.append(f"epic {d.name} is closed with unresolved follow-up(s) {', '.join(open_fu)} — E6 cannot close with one open: give each a target row or 'dropped' with the owner's words")
            if _compliance() == "baseline":
                header = next((l for l in ftext.splitlines() if l.lstrip().startswith("|") and "Feature" in l), "")
                if ftext and "security" not in header.lower():
                    hints.append(f"compliance: baseline — {d.name}/features.md has no Security column (each row carries its expected security level)")
                section = etext.split("## Security & Privacy", 1)[1].split("\n## ", 1)[0] if "## Security & Privacy" in etext else ""
                answers = [l.strip().strip("|").split("|")[-1].strip() for l in section.splitlines()
                           if l.lstrip().startswith("|") and not re.match(r"\s*\|[\s|:-]+\|\s*$", l) and "Question" not in l]
                if etext and not any(answers):
                    hints.append(f"compliance: baseline — {d.name}/epic.md Security & Privacy table is empty; 'None — because …' is an answer, an empty cell is not")
    discoveries = []
    for r in list_discoveries():
        st = discovery_report(r)
        discoveries.append({k: st[k] for k in ("discovery", "status", "cycle", "stage", "verdict", "next_spike")} | {"errors": len(st["errors"])})
        if st["stage"] == "D6 hand-off":
            epics_dir = conv.get("epics_dir")
            named = epics_dir and Path(epics_dir).is_dir() and any(re.search(rf"\*\*Discovery\*\*:\s*`?{re.escape(r)}\b", p.read_text(errors="replace")) for p in Path(epics_dir).glob("*/epic.md"))
            if not named:
                hints.append(f"discovery {r} is {st['verdict']} but no epic names it — hand it off: set its brief to accepted and start 'spec-kit epic' with **Discovery**: {r}")
        if st["errors"]:
            hints.append(f"discovery {r} has {len(st['errors'])} lint error(s) — discovery_status('{r}') lists them")
    if _duplicate_adr_msg():
        hints.append(_duplicate_adr_msg())
    cstate = _constitution_state()
    if cstate and (cstate["principles"] < 11 or not cstate["rigor_key"]):
        hints.append(f"specs/constitution.md answers {cstate['principles']} of 12 principles{'' if cstate['rigor_key'] else ' and git-conventions has no rigor: key'} — "
                     f"'spec-kit constitution' can amend it, asking only what is missing ({', '.join(cstate['missing'][:12]) or 'the rigor'}); nothing is rewritten")
    if cstate and _project_rigor() == "mvp" and cstate["rigor_key"] and not cstate["graduation"]:
        hints.append("rigor mvp — record 'Graduation:' in the constitution: what moves the project to standard (paying users, production data); the change applies to features specified after it")
    delivery = _delivery()
    if cstate and delivery["unanswered"]:
        hints.append(f"delivery questions unanswered ({', '.join(delivery['unanswered'])}) — 'spec-kit constitution' asks them once (pipeline, base branch and merge, deployment, how the running product is tested end to end) so no feature has to")
    return {
        "version": 3,
        "delivery": delivery,
        "constitution_state": cstate,
        "profile": _profile(),
        "epics": epics,
        "discoveries": discoveries,
        "discovery_dir": str(_discovery_dir()) if _discovery_dir() else None,
        "epics_dir": conv.get("epics_dir"),
        "design_dir": conv.get("design_dir"),
        "rigor": _project_rigor(),
        "compliance": _compliance(),
        "hints": hints,
        "constitution": "present" if (SPECS_DIR / "constitution.md").exists() else "absent",
        "git_conventions": "present" if (SPECS_DIR / "git-conventions.md").exists() else "absent",
        "merge_checklist": "present" if (SPECS_DIR / "merge-checklist.md").exists() else "absent",
        "adr_dir": str(_adr_dir()) if _adr_dir() else None,
        "features": len(features),
        "legacy_state_file": LEGACY_STATE_FILE.exists(),
        "note": "state is derived from files on every call; nothing is persisted by this server",
    }
