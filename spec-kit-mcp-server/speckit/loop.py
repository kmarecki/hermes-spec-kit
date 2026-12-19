"""The loop report: what each closed feature cost — rounds, bugs, commits by kind, lines by class."""

import re

from .artifacts import _parse_bugs
from .core import ACCEPTANCE, CLOSE_DOCS, SPECS_DIR, _PATH_TOKEN_RE, _ROUND_RE, _git
from .review import _code_rounds, _round_facts
from .settings import _conventions, _parse_size


KINDS = ("design", "pre-implement review", "implement", "final review", "fix", "bug log", "acceptance", "close", "ruling", "other")

# first match wins (references/commits.md fixes the subject's prefix)
_KIND_RULES = (
    (r"spec\(phase-[23]\):.*\bbugfix (plan|tasks)\b", "fix"),
    (r"spec\(phase-(1|1\.5|2|3|1-3)\):", "design"),
    (r"spec\(review\):.*\bfinal review\b", "final review"),
    (r"spec\(review\):", "pre-implement review"),
    (r"feat(\([^)]*\))?:", "implement"),
    (r"fix(\([^)]*\))?:", "fix"),
    (r"spec\(phase-5\):.*\bacceptance round\b", "acceptance"),
    (r"spec\(phase-5\):.*\bbug log\b", "bug log"),
    (r"spec\(phase-5\):", "ruling"),
    (r"spec\(phase-6\):", "close"),
)

RULES = ("commits: the subject's first word after the prefix names the feature; kind by the prefix (references/commits.md), "
         "'other' for the rest · lines: the commit that landed the feature (it adds spec.md or a close document), else the branch "
         "against its merge base · classes: paperwork under specs/, documentation = adr_dir, design_dir, agents_file, changelog, "
         "test = files a [TEST] task names or test naming, product = the rest · measured size: product and test files · "
         "a known limit: every commit on the base that changes the feature's close document counts as a landing with its whole diff — "
         "a later edit of that document, or one merge that carries several features, adds lines that are not the feature's")

_FACTS_LINE_RE = re.compile(r"^- Commits by kind: (.+?)(?: \(before the close commit\))?[ \t]*$", re.M)

_TEST_NAME_RE = re.compile(r"^(test_.*|.*_test\.[^.]+|.+\.(test|spec)\.[^.]+|.*Tests?\.[^.]+)$")


def _kind(subject):
    return next((k for rx, k in _KIND_RULES if re.match(rx, subject)), "other")


def _names_feature(subject, feature):
    """True when the subject is `<type>[(<scope>)]: <feature> …` — the first word after the colon."""
    m = re.match(r"^[a-z]+(?:\([^)]*\))?!?:\s*\[?([^\s\]]+)", subject)
    return bool(m) and m.group(1) == feature


def _dedup(commits):
    """(sha, author time, subject) once per (time, subject): a copy on another ref has another sha."""
    seen, out = set(), []
    for c in commits:
        if (c[1], c[2]) not in seen:
            seen.add((c[1], c[2]))
            out.append(c)
    return out


def _all_commits():
    """Every non-merge commit of every ref as (sha, author time, subject); None outside git."""
    if _git("rev-parse", "--git-dir")[0] != 0:
        return None
    rc, out = _git("log", "--all", "--no-merges", "--format=%H%x09%at%x09%s")
    if rc != 0:
        return []
    rows = [l.split("\t", 2) for l in out.splitlines() if l.count("\t") >= 2]
    return [(sha, int(at), subj) for sha, at, subj in rows]


def _counts(commits):
    counts = {k: 0 for k in KINDS}
    for _, _, subject in commits:
        counts[_kind(subject)] += 1
    return counts


def _facts_line(counts):
    return "- Commits by kind: " + " · ".join(f"{k} {counts.get(k, 0)}" for k in KINDS) + " (before the close commit)"


def _facts_counts(text):
    """Every `- Commits by kind:` line of the text, summed (one per close); None when there is none."""
    lines = _FACTS_LINE_RE.findall(re.sub(r"^```.*?^```", "", text, flags=re.M | re.S))
    if not lines:
        return None
    counts = {k: 0 for k in KINDS}
    for line in lines:
        for part in line.split(" · "):
            m = re.match(r"^(.+?) (\d+)$", part.strip())
            if m and m.group(1) in counts:
                counts[m.group(1)] += int(m.group(2))
    return counts


def _close_line(feature):
    """The close facts' line: the feature's commits on HEAD by kind, without a commit that landed an
    earlier cycle on the base (a squash commit may name the feature); '' outside git or without one."""
    if _git("rev-parse", "--git-dir")[0] != 0:
        return ""
    rc, out = _git("log", "HEAD", "--no-merges", "--format=%H%x09%at%x09%s")
    rows = [l.split("\t", 2) for l in out.splitlines() if l.count("\t") >= 2] if rc == 0 else []
    base = _base_ref(_conventions(), _refs())
    landed = {sha for sha, _ in _landings(feature, base, closing_only=True)} if base else set()
    mine = _dedup([(s, int(a), subj) for s, a, subj in rows if s not in landed and _names_feature(subj, feature)])
    return _facts_line(_counts(mine)) if mine else ""


def _path_class(path, conv, test_paths):
    """paperwork · documentation (what the workflow writes outside specs/: D-006) · test · product."""
    if path.startswith(f"{SPECS_DIR.as_posix()}/"):
        return "paperwork"
    for key in ("adr_dir", "design_dir"):
        d = (conv.get(key) or "").strip("/")
        if d and (path == d or path.startswith(d + "/")):
            return "documentation"
    if path in {conv.get("agents_file") or "AGENTS.md", conv.get("changelog") or ""}:
        return "documentation"
    segments = path.split("/")
    if path in test_paths or _TEST_NAME_RE.match(segments[-1]) \
            or any(s.lower() in ("test", "tests") or s.endswith("Tests") for s in segments[:-1]):
        return "test"
    return "product"


def _test_paths(fd):
    f = fd / "tasks.md"
    text = f.read_text(errors="replace") if f.exists() else ""
    return {p for line in text.splitlines() if "[TEST]" in line for p in _PATH_TOKEN_RE.findall(line)}


def _measured_tier(files):
    """The file-count row of references/sizing.md: ≤ 6 S, 7–25 M, more L."""
    return "S" if files <= 6 else "M" if files <= 25 else "L"


def _refs():
    rc, out = _git("for-each-ref", "--format=%(refname)")
    return set(out.split()) if rc == 0 else set()


def _base_ref(conv, refs):
    """The remote's base branch when the clone has it (a local base may lag behind), else the local one."""
    base, remote = conv.get("branch_source") or "main", conv.get("push_remote") or "origin"
    if f"refs/remotes/{remote}/{base}" in refs:
        return f"{remote}/{base}"
    return base if f"refs/heads/{base}" in refs else None


def _landings(feature, base, closing_only=False):
    """The base's first-parent commits that landed the feature: they add its spec.md, or add or change a
    close document — found by what they change, never by the message. [(sha, how)]. `closing_only`:
    those that carry a close document — a cycle that ended."""
    folder = f"{SPECS_DIR.as_posix()}/{feature}/"
    rc, out = _git("log", "--first-parent", "--format=%H%x09%P", base, "--", folder)
    found = []
    for line in out.splitlines() if rc == 0 else []:
        sha, _, parents = line.partition("\t")
        parents = parents.split()
        if not parents:
            continue
        rc2, changed = _git("diff", "--name-status", "--no-renames", f"{sha}^1", sha, "--", folder)
        rows = [l.split("\t") for l in changed.splitlines() if "\t" in l] if rc2 == 0 else []
        adds_spec = any(st == "A" and p == folder + "spec.md" for st, p in rows)
        closes = any(st in ("A", "M") and p in {folder + c for c in CLOSE_DOCS} for st, p in rows)
        if closes or (adds_spec and not closing_only):
            how = "merge commit" if len(parents) > 1 else "squash commit" if adds_spec and closes else "direct commit"
            found.append((sha, how))
    return found


def _numstat(a, b):
    rc, out = _git("diff", "--numstat", "--no-renames", a, b)
    rows = []
    for line in out.splitlines() if rc == 0 else []:
        parts = line.split("\t", 2)
        if len(parts) == 3:
            rows.append((0 if parts[0] == "-" else int(parts[0]), 0 if parts[1] == "-" else int(parts[1]), parts[2]))
    return rows


def _branch(feature, conv, refs):
    prefixes = [conv.get("feature_prefix") or "feat", conv.get("bugfix_prefix") or "bug"]
    suffix, remote = conv.get("reopen_suffix") or "-bugfixing", conv.get("push_remote") or "origin"
    for name in [f"{p}/{feature}{s}" for s in ("", suffix) for p in prefixes]:
        if f"refs/heads/{name}" in refs:
            return name
        if f"refs/remotes/{remote}/{name}" in refs:
            return f"{remote}/{name}"
    return None


def _short(sha):
    return _git("rev-parse", "--short", sha)[1].strip() or sha[:7]


def _lines(fd, feature, conv, refs, base, landings):
    """Lines by class and the measured size, or the reason there is no source."""
    if landings:
        rows = [r for sha, _ in landings for r in _numstat(f"{sha}^1", sha)]
        source = ", ".join(f"{how} {_short(sha)}" for sha, how in landings)
    else:
        branch = _branch(feature, conv, refs)
        rc, mb = _git("merge-base", base, branch) if branch and base else (1, "")
        if rc != 0 or not mb.strip():
            return {"missing": "no commits found"}, None
        rows, source = _numstat(mb.strip(), branch), f"branch {branch}, not merged"
    tests = _test_paths(fd)
    by_class = {c: {"files": 0, "added": 0, "removed": 0} for c in ("paperwork", "documentation", "test", "product")}
    measured = set()
    for added, removed, path in rows:
        c = _path_class(path, conv, tests)
        by_class[c]["files"] += 1
        by_class[c]["added"] += added
        by_class[c]["removed"] += removed
        if c in ("test", "product"):
            measured.add(path)
    product = by_class["product"]["added"]
    ratio = round(by_class["paperwork"]["added"] / product, 2) if product else None
    return {"by_class": by_class, "paperwork_to_product": ratio, "source": source}, (len(measured), source)


def _commits(fd, feature, all_commits, landings):
    """Commits by kind from git, else from the close facts, else the reason."""
    if all_commits is None:
        return {"missing": "no git"}
    landed = {sha for sha, _ in landings}
    mine = _dedup([c for c in all_commits if c[0] not in landed and _names_feature(c[2], feature)])
    text = "".join((fd / n).read_text(errors="replace") for n in (*CLOSE_DOCS, "change-record.md") if (fd / n).exists())
    facts = _facts_counts(text)
    squashed = any(how == "squash commit" for _, how in landings)
    if facts and (not mine or (squashed and sum(facts.values()) > len(mine))):
        return {"by_kind": facts, "total": sum(facts.values()), "source": "close facts (before the close commit)"}
    if mine:
        counts = _counts(mine)
        return {"by_kind": counts, "total": len(mine), "source": "git"}
    return {"missing": "branch gone" if landings else "no commits found"}


def _from_files(fd):
    acc = sum(len(_ROUND_RE.findall((fd / n).read_text(errors="replace"))) for n in (ACCEPTANCE, "acceptance-archive.md") if (fd / n).exists())
    bugs = sum(len(_parse_bugs((fd / n).read_text(errors="replace"))) for n in ("bugs.md", "bugs-archive.md") if (fd / n).exists())
    stamps = sum(len(re.findall(r"^- Gate: passed ", (fd / c).read_text(errors="replace"), re.M)) for c in CLOSE_DOCS if (fd / c).exists())
    return ({"final_review": len(_round_facts(fd)), "reviewed_code": _code_rounds(fd, every_cycle=True), "acceptance": acc, "source": "files"},
            {"count": bugs, "source": "files"}, max(stamps, 1))


def _figures(fd, all_commits, conv, refs, base):
    feature = fd.name
    git = all_commits is not None
    landings = _landings(feature, base) if git and base else []
    rounds, bugs, closes = _from_files(fd)
    lines, measured = _lines(fd, feature, conv, refs, base, landings) if git else ({"missing": "no git"}, None)
    size = {"declared": _parse_size(fd), "measured": _measured_tier(measured[0]) if measured else None,
            "files": measured[0] if measured else None, "source": measured[1] if measured else lines.get("missing")}
    return {"feature": feature, "closes": closes, "size": size, "rounds": rounds, "bugs": bugs,
            "commits": _commits(fd, feature, all_commits, landings), "lines": lines}


def _totals(features):
    t = {"features": len(features), "counted": {"commits": 0, "lines": 0}, "final_review_rounds": 0, "reviewed_code_rounds": 0,
         "acceptance_rounds": 0, "bugs": 0, "commits": {k: 0 for k in KINDS},
         "lines": {c: {"files": 0, "added": 0, "removed": 0} for c in ("paperwork", "documentation", "test", "product")}}
    for f in features:
        t["final_review_rounds"] += f["rounds"]["final_review"]
        t["reviewed_code_rounds"] += f["rounds"]["reviewed_code"]
        t["acceptance_rounds"] += f["rounds"]["acceptance"]
        t["bugs"] += f["bugs"]["count"]
        if "by_kind" in f["commits"]:
            t["counted"]["commits"] += 1
            for k, v in f["commits"]["by_kind"].items():
                t["commits"][k] += v
        if "by_class" in f["lines"]:
            t["counted"]["lines"] += 1
            for c, v in f["lines"]["by_class"].items():
                for k in v:
                    t["lines"][c][k] += v[k]
    product = t["lines"]["product"]["added"]
    t["paperwork_to_product"] = round(t["lines"]["paperwork"]["added"] / product, 2) if product else None
    return t


def loop_report(feature=None):
    """Every closed feature (a close document under specs/), or the one named, with its figures and
    their sources, and the totals. Reads the files and git; writes nothing."""
    if feature:
        dirs = [SPECS_DIR / feature]
    else:
        dirs = sorted(d for d in SPECS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")
                      and any((d / c).exists() for c in CLOSE_DOCS)) if SPECS_DIR.is_dir() else []
    all_commits = _all_commits()
    conv = _conventions()
    refs = _refs() if all_commits is not None else set()
    base = _base_ref(conv, refs)
    features = [_figures(d, all_commits, conv, refs, base) for d in dirs]
    return {"features": features, "totals": _totals(features), "rules": RULES}
