"""Epic files: feature defaults and follow-ups."""

import re
from pathlib import Path

from .artifacts import _epic_of
from .core import CLOSE_DOCS, SPECS_DIR
from .settings import _conventions


def _epic_features_file(epics_dir, epic):
    """The epic's feature table: <epics_dir>/<epic>/features.md (legacy: <epics_dir>/<epic>.md); None when neither exists."""
    for cand in (Path(epics_dir) / epic / "features.md", Path(epics_dir) / f"{epic}.md"):
        if cand.exists():
            return cand
    return None


_FEATURE_DEFAULTS_RE = re.compile(r"^\*\*Feature defaults\*\*:\s*(.+)$", re.M)

_EPIC_STATUS_RE = re.compile(r"\*\*Status\*\*:\s*\[?([a-z-]+)", re.I)

_FOLLOWUP_ROW_RE = re.compile(r"^\|\s*(FU-\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", re.M)

SECURITY_LEVELS = ("none", "low", "medium", "high")


def _epic_defaults(fd):
    """The feature's epic defaults — epic.md `**Feature defaults**: size ≤ M · security ≥ low ·
    history: on` (any subset): {size, security, history}. {} without an epic or the line."""
    epic, epics_dir = _epic_of(fd), _conventions().get("epics_dir")
    f = Path(epics_dir) / epic / "epic.md" if epic and epics_dir else None
    m = _FEATURE_DEFAULTS_RE.search(f.read_text(errors="replace")) if f and f.exists() else None
    if not m or m.group(1).lstrip().startswith("["):
        return {}
    line, out = m.group(1), {}
    for key, rx in (("size", r"size\s*(?:≤|<=)\s*([SML])\b"), ("security", r"security\s*(?:≥|>=)\s*(none|low|medium|high)\b"), ("history", r"history:?\s*(on|off)\b")):
        hit = re.search(rx, line, re.I)
        if hit:
            out[key] = hit.group(1).upper() if key == "size" else hit.group(1).lower()
    return out


def _epic_followups(features_file):
    """Rows of the epic's `## Follow-ups` table: [{id, from, finding, target, open}]. A row is
    open until its Target names a feature row or says dropped."""
    text = Path(features_file).read_text(errors="replace") if features_file and Path(features_file).exists() else ""
    section = text.split("## Follow-ups", 1)[1].split("\n## ", 1)[0] if "## Follow-ups" in text else ""
    rows = []
    for m in _FOLLOWUP_ROW_RE.finditer(section):
        target = m.group(4).strip()
        rows.append({"id": m.group(1), "from": m.group(2).strip(), "finding": m.group(3).strip(), "target": target,
                     "open": target in ("", "—", "-") or target.startswith("[")})
    return rows


def _epic_progress(features_file):
    """How far an epic is, counted from the feature folders rather than from hand-kept cells:
    {rows, closed, in_progress, planned, dropped}. A row is closed when the folder its Spec dir
    names has a close document, in progress when that folder has a spec, dropped when its Status
    cell says so, planned otherwise."""
    out = {"rows": 0, "closed": 0, "in_progress": 0, "planned": 0, "dropped": 0}
    text = Path(features_file).read_text(errors="replace") if Path(features_file).exists() else ""
    header = None
    for line in text.split("## Follow-ups", 1)[0].splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None and "Feature" in cells:
            header = [c.lower() for c in cells]
        elif header and cells and cells[0].isdigit():
            row = dict(zip(header, cells))
            fd = SPECS_DIR / row.get("spec dir", "").strip("` ")
            out["rows"] += 1
            if "dropped" in row.get("status", "").lower():
                out["dropped"] += 1
            elif row.get("spec dir", "").strip("` —-") and fd.is_dir() and any((fd / c).exists() for c in CLOSE_DOCS):
                out["closed"] += 1
            elif row.get("spec dir", "").strip("` —-") and (fd / "spec.md").exists():
                out["in_progress"] += 1
            else:
                out["planned"] += 1
    return out
