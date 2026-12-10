# Evidence of Done

**Rule**: a statement by the agent that produced a change is never evidence that it works.
The same model writes the code, the tests, the fixtures and the review; its fixtures encode
its own misunderstanding. Every gate needs an **oracle** the agent did not author.

## Oracles

| Oracle | Form | Counts as |
|--------|------|-----------|
| `user` | A human ran or inspected it and said so (quote the words) | verification |
| `ci:<run-id>` | A CI run on the exact commit, with its result | verification |
| `review:<agent>` | A review by a **different** agent than `Implemented-by` | verification |
| `probe:<path>` | Read-only query/call against the real system, saved under `evidence/` | evidence — required for every `[SEAM]` (rigor mvp: recommended) |
| `output:<path>` | Saved output of a test/build command under `evidence/` | evidence |

`probe:` and `output:` support a **claim**; `verified` needs `user`, `ci:` or `review:<other-agent>`.

## Files — which ones a feature needs is the process level's call (`rigor.md`)

`specs/[feature]/evidence/`, one file per item: line 1 the command, line 2 the UTC time. Result
files a tool reads (`acceptance-r<N>-AC-###.txt`, `<TASK>-demo-e2e.txt`, `*-check-<name>.txt`) put `RESULT: PASS | FAIL`
on line 1, before those two.

**Three rules keep evidence small — the record is what was run and what it showed, not the log:**
1. **A result file is read, not committed.** Where the runner writes JUnit XML or TRX, pass its
   path to the server — `acceptance_freeze(red_results=…)` for the failing run,
   `acceptance_status(results=…)` for the round — which records the outcome per criterion; that
   record and a summary are the evidence. Only this feature's own filtered run may be kept as
   `<phase>-red.xml` / `-green.xml`; a full-suite result file never is (lint warns above 100 KB).
   With a pipeline (`review_run` ci | pr) the committed `final-ci.txt` stands for the passing
   run. Lint reads a RED file, text or result: no
   failing test in it is reported (rigor regulated: an error). A RED file may instead say in words why
   it holds no failing run — it names the `*-red*` file that does, or the test is a
   characterisation that is green by design.
2. **Sizes S and M: one RED and one GREEN for the whole feature** (`feature-red.*`,
   `feature-green.*`), not one pair per phase; size L keeps the pair per phase.
3. **A text evidence file is a summary**: the command, its exit code, the totals, the names of
   failing tests — a screenful. The full output stays in CI or the runner's report; lint warns
   above 20 KB (probes are data and exempt). The same for traces, videos and screenshots of an
   e2e run (`evidence_images`).

| File | When |
|------|------|
| `<TASK>-probe-<seam>.txt` — read-only probe before a `[SEAM]` fixture; for an HTTP / JSON seam the sanitised capture is itself the fixture, otherwise the fixture names this file (lint) and holds no personal, production or licensed data | every `[SEAM]` task |
| `<phase>-red.txt` — the phase's `[TEST]` tasks failing for the right reason: run before the implementation, or with it reverted (implement procedure, "The failing run"); lint reads it — no failing test in it is reported (regulated: error) | P3: every phase · P2: a phase with an `[AC-###]` test or a `[SEAM]` · P1 / test-after: none, except a `[TEST] [SEC]` task — always, by revert under test-after (`rigor.md`) |
| `<phase>-green.txt` — the phase's tests passing | every implement phase |
| `<TASK>-characterisation.txt` — legacy code pinned before change | when it applies |
| `acceptance-r<N>.txt` (+ `-AC-###.txt` per command/probe AC) | every acceptance round |
| `<phase>-check-<name>.txt` · `final-check-<name>.txt` — a project check's output, first line `RESULT: PASS` or `RESULT: FAIL` | every check of the merge checklist's `checks:` block, at its moment (`rigor.md`) |
| `acceptance-freeze.json` — digests of the AC tests after RED, and the failing run's result per AC | every feature with ACs; `test_freeze: off`: only when a failing run was recorded |
| `tail-<lane>.txt` — the changed lanes' local checks + format check after sync / regen | end of implement (`rigor.md` keys) |
| `final-<check>.txt` — diff scan, build, test, lint, format; `final-security_<check>.txt` (`compliance: baseline`); `final-AC-###.txt` (a deferred e2e AC run at the review) | every final review |
| `BF-###-green.txt` (+ `BF-###-probe-<seam>.txt`) — the fix's reproducing test passing | every bugfix task |
| `<TASK>-demo-e2e.txt` — the e2e walk of the slice | `demo_walk: e2e` |
| `regression-<date>.txt` — the full suite | a spec without ACs |
| `final-ci.txt` — run id, source commit, result per job | when the project has a pipeline (`review_run` is `ci` or `pr`) — rigor regulated: lint error when missing |
| screenshots | `evidence_images: commit` (regulated: only what a manual AC cites) · `external`: linked, not committed |

The history entry's `Evidence:` field (history on) or the commit body (history off) names these files. `lint_artifacts` warns about a done `[TEST]`
task without a RED file (P3; P2 for `[AC-###]` tests) and a done `[SEAM]` without a probe (rigor standard / regulated).

## Cold evidence — what a closed feature keeps (every rigor, regulated included)

The gate judged the evidence and stamped the commit; after the close nothing reads a log again. What the record
needs is in the documents (`change-record.md` `## Facts`, `acceptance.md`, the last review round) and in a few
small files. `archive_feature`, run by the close, makes the rest cold:

| Evidence | After the close | Why it is safe |
|---|---|---|
| `acceptance-freeze.json` and probes | kept whole | the gate, a reopen and the fixtures read them |
| `final-ci.txt`, `*-check-*.txt`, `acceptance-r<N>*.txt` | kept; one over 20 KB is cut like any other log | the tools read their first lines (`RESULT:`, the command, the time), which stay |
| a `.txt` / `.log` over 20 KB (RED, GREEN, tail, final, console output) | cut to its first and last 40 lines, with the full file's size and SHA-256 on the line between | the command, the time, the `RESULT:` line, the totals and the failing names are in those lines; the digest proves a copy kept in CI or elsewhere |
| a result file (`.xml`, `.trx`) over 100 KB | listed for removal | its outcome per criterion is in `acceptance-freeze.json` / `acceptance.md` |
| images and videos — `evidence_images: external`, or under rigor regulated not cited by any document of the feature | listed for removal | a manual criterion's proof is the owner's quoted words; a cited image stays |
| `history.md` | moved to `history-archive.md` | its timeline is in `change-record.md`; the archive still names the implementers on a reopen |

The tool deletes nothing: removals are one line of the close's approval list. **What is never trimmed**: the failing
run's record per criterion, the passing run's result line and totals, the CI run id and its source commit, the
owner's quoted words, the review rounds' verdicts. A pipeline's logs expire; the committed summary and the run id
are what an audit finds later — which is why they stay and the log does not. Removing a file from the tree does
not shrink the repository's history: it shrinks the checkout and what an agent reads.

## Acceptance criteria are always documented

Every feature ends with an acceptance round (`acceptance.md`, at every process level; P1: one round, no loop) listing every AC with
its outcome; `manual` only where no tool can judge, with the user's quoted confirmation — an
unconfirmed manual AC is 👤 pending, never ✅.

## Status vocabulary (bugs.md)

`open` → `in-progress` → `claimed` (agent believes fixed; **Evidence:** lists files) →
`verified` (only with **Verified-by:** `user` / `ci:<id>` / `review:<other-agent>`) ·
`superseded` (replaced by another entry). Legacy `resolved`/`fixed` read as `claimed`. The
implementing agent never sets `verified`.

## Author / reviewer split

`Implemented-by` = **every** `<agent>` of the history.md implement entries, or — history off —
the comma-separated `**Implemented-by**:` line in the tasks.md header (each implement phase adds
its agent: a feature Claude starts and Hermes continues is `claude, hermes`), plus the agent
trailers of the feature's `feat:`/`fix:` commits (commits.md). The review reads
it: an agent in none of them → `review:<agent>`; an agent in any of them → **self-review**
(a fresh-context sub-agent where one is available), which opens the merge gate but never verifies a bug. Lint warns
when a round labelled `review:<agent>` names an implementing agent.

## Gates

| Gate | Minimum evidence |
|------|------------------|
| Implement phase commit | `output:` GREEN of the phase, RED by process level; probe per seam (rigor mvp: recommended) |
| Acceptance round | `acceptance.md` round with Result + Commit; `output:`; frozen tests unchanged |
| Bug `claimed` | `output:` of the reproducing test green; `probe:` per seam touched |
| Bug `verified` | `Verified-by:` oracle |
| Final review | round with Verdict + Reviewed-commit; `output:` of diff_scan, build, test, lint; `ci:` when a pipeline exists |
| Close | final review READY / READY-WITH-FOLLOWUPS, fresh; no open bug — a `claimed` bug may close, listed as unverified; change record where `rigor.md` asks for it; every task done |

A gate without evidence is **unverified**, never done.
