"""What changed since a commit: path globs, lanes, staleness of a round."""

import re

from .core import _git
from .settings import _keys


def _code_changed_since(commit):
    """True when a commit after `commit` touches code outside specs/ (or `commit` is unknown);
    None outside a git repository."""
    if _git("rev-parse", "--git-dir")[0] != 0:
        return None
    if _git("merge-base", "--is-ancestor", commit, "HEAD")[0] != 0:
        return True  # gone (rebased/amended) or not in HEAD's history — it does not name this code
    rc, out = _git("log", "--format=%h", f"{commit}..HEAD", "--", ".", ":(exclude)specs")
    return bool(out.strip()) if rc == 0 else True


# Documentation by what the file is, not where it lies: requirements.txt, CMakeLists.txt and
# code under a docs/ directory are code.
_DOC_PATH_RE = re.compile(r"(?i)\.(md|mdx|rst|adoc)$|(^|/)(docs?|documentation)/.*\.(png|jpe?g|gif|svg|webp|pdf|drawio|mmd|puml|txt)$|(^|/)(LICENSE|NOTICE|CHANGELOG|AUTHORS)[\w.-]*$")


def _glob_re(pattern):
    """A path glob as a regex: `**` any depth, `*` within one segment, a trailing `/` = the tree."""
    p = pattern.strip()
    while p.startswith("./"):
        p = p[2:]
    if p.endswith("/"):
        p += "**"
    elif not any(ch in p for ch in "*?"):
        p += "/**" if "/" in p else ""   # a bare directory names its tree (a file path still matches below)
    bare = pattern.strip().rstrip("/")
    anywhere = "/" not in bare           # no slash: the name or pattern at any depth, like .gitignore
    out, i = "(?:.*/)?" if anywhere else "", 0
    while i < len(p):
        if p.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif p.startswith("**", i):
            out, i = out + ".*", i + 2
        elif p[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif p[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(p[i]), i + 1
    if not any(ch in bare for ch in "*?"):
        # a literal path: itself (a file) or everything under it (a directory)
        return re.compile(("(?:.*/)?" if anywhere else "") + re.escape(bare) + r"(?:/.*)?\Z")
    return re.compile(out + (r"(?:/.*)?" if anywhere else "") + r"\Z")


def _matching(paths, globs):
    """The paths any of the globs matches, in order."""
    rxs = [_glob_re(g) for g in globs]
    return [p for p in paths if any(rx.match(p) for rx in rxs)]


def _stale_since(commit):
    """(stale, stale_lanes) for a round recorded at `commit`. Without `lanes` (merge-checklist):
    any commit touching code outside specs/ stales it — as before. With `lanes`: only a commit
    touching a lane's paths does, and the lanes touched are named (their commands are what the
    next round re-runs). Docs in no lane never stale a round; code in no lane stales every lane."""
    lanes = _keys()["lanes"]
    if not lanes:
        return _code_changed_since(commit), []
    if _git("rev-parse", "--git-dir")[0] != 0:
        return None, []
    rc, out = _git("log", "--name-only", "--format=", f"{commit}..HEAD", "--", ".", ":(exclude)specs")
    if rc != 0 or _git("merge-base", "--is-ancestor", commit, "HEAD")[0] != 0:
        return True, list(lanes)   # the commit is gone (rebased/amended)
    paths = sorted({l.strip() for l in out.splitlines() if l.strip()})
    touched = [name for name, lane in lanes.items() if _matching(paths, lane["paths"])]
    in_a_lane = {p for lane in lanes.values() for p in _matching(paths, lane["paths"])}
    if any(not _DOC_PATH_RE.search(p) for p in paths if p not in in_a_lane):
        return True, list(lanes)   # code no lane claims: nobody can say which checks cover it — every lane re-runs
    return bool(touched), touched


def _lanes_hint(names):
    """' — lanes: web (`npm test`)' for the lanes a stale round must re-run; '' when none."""
    lanes = _keys()["lanes"]
    parts = [f"{n} (`{lanes[n]['command']}`)" if lanes.get(n, {}).get("command") else n for n in names]
    return f" — lanes: {', '.join(parts)}; re-run only these" if parts else ""
