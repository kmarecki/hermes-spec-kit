"""The guard on acceptance tests after their RED run."""

import hashlib
import json
import re
from pathlib import Path

from .artifacts import _test_file_stems
from .core import FREEZE_FILE, _AC_IN_NAME_RE
from .settings import _keys


def _freeze(fd):
    f = fd / FREEZE_FILE
    if not f.exists():
        return None
    try:
        fr = json.loads(f.read_text(errors="replace"))
    except json.JSONDecodeError:
        return None
    if not (isinstance(fr, dict) and isinstance(fr.get("files"), dict)):
        return None   # damaged: the same as never frozen (the gate asks for a freeze)
    fr.setdefault("history", [])
    return fr


def _red_outcomes(fd, cases):
    """{AC id: {failed, passed}} from the result files of a failing run — the feature's own AC
    tests run WITHOUT the implementation (before it is written, or with it reverted). A test that
    passes there cannot fail: it proves nothing."""
    stems = _test_file_stems(fd)
    out = {}
    for c in cases:
        if stems and not any(st in c["owner"] for st in stems):
            continue
        for n in _AC_IN_NAME_RE.findall(c["name"]):
            o = out.setdefault(f"AC-{n}", {"failed": 0, "passed": 0})
            if c["outcome"] == "fail":
                o["failed"] += 1
            elif c["outcome"] == "pass":
                o["passed"] += 1
    return out


def _never_failed(fd):
    """AC ids whose recorded failing run shows their tests passing and none failing."""
    red = (_freeze(fd) or {}).get("red") or {}
    return sorted(ac for ac, o in red.items() if isinstance(o, dict) and not o.get("failed") and o.get("passed"))


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _ws_sha(path):
    """SHA-256 of the content as a formatter leaves it unchanged: per line the indentation is kept
    (it carries meaning — a statement that leaves its block is a different test), every other
    whitespace is dropped, blank lines and line-ending style are ignored."""
    lines = []
    for raw in Path(path).read_bytes().splitlines():
        body = raw.strip()
        if body:
            indent = raw[:len(raw) - len(raw.lstrip())].replace(b"\t", b"    ")
            lines.append(indent + re.sub(rb"\s+", b"", body))
    return hashlib.sha256(b"\n".join(lines)).hexdigest()


def _digest(path):
    """The digest a freeze records now. Key `test_freeze` written → `ws:<sha>` (_ws_sha: spacing,
    blank lines and line ends do not trip it, indentation does); key absent → the byte SHA-256."""
    if "test_freeze" in _keys()["set"]:
        return "ws:" + _ws_sha(path)
    return _sha(path)


def _digest_matches(path, digest):
    """Compare a file with a recorded digest of either kind (older freezes keep their byte hash)."""
    if digest.startswith("ws:"):
        return "ws:" + _ws_sha(path) == digest
    return _sha(path) == digest


def _frozen_drift(fd):
    """Frozen acceptance-test files whose content differs from the freeze (or that vanished)."""
    fr = _freeze(fd)
    if not fr:
        return []
    return [path for path, digest in fr.get("files", {}).items()
            if not Path(path).exists() or not _digest_matches(path, digest)]


def _frozen_changed(fd):
    """The drift that BLOCKS: `test_freeze: hash` (or the key absent). `diff` leaves the judgement
    to the reviewer (see _changed_since_red); `off` keeps no guard."""
    return _frozen_drift(fd) if _keys()["test_freeze"] == "hash" else []


def _changed_since_red(fd):
    """`test_freeze: diff` — the AC test files that changed since their RED run; the final review
    reads their diff and says whether a change weakens a criterion."""
    return _frozen_drift(fd) if _keys()["test_freeze"] == "diff" else []
