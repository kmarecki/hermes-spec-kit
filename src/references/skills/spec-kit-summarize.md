# spec-kit-summarize — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## Gate
```
FIRST  mcp_spec_kit_advance_phase(feature, from_phase=5) — the server's close gate, the one list:
  tasks not done · a bug not claimed / verified / superseded · acceptance tests never frozen ·
  a test that passed in the failing run · the acceptance round missing, not PASS, stale or (after-
  review) leaving a criterion deferred / a manual one unconfirmed · the final review missing, not
  READY, stale, unapproved or past its cap · ci_before_pr · rigor regulated: any lint error.
  An error → BLOCK: write NOTHING, report the listed problems, route by the workflow table.
close-blocked (server status)  a close document exists but the gate is shut — the close did not
  pass. It is NOT a reopen: fix what state.close_blocked lists, then run Finish again; the
  existing close.md is completed, not appended to.
No MCP — check by hand:
review-final.md latest round: missing → BLOCK "run the final review"
  NOT READY → BLOCK "bugfix, then re-review" · AWAITING-OWNER → BLOCK "get the owner's answer, Round N+1"
  code changed after Reviewed-commit (git log <sha>..HEAD -- . ':(exclude)specs') → BLOCK "re-review"
bugs.md open / in-progress → BLOCK "bugfix"
mcp_spec_kit_get_feature_state → state.final_review / acceptance say the same
```
How deep the close goes — short close, exceptions only, or `summarize` with the full gap table —
is the Close row of `spec-kit/references/rigor.md` (by process level, not by size); the user may
ask for more. Within that, the prose follows `git diff {branch_source} --name-status`: few files →
short; a single bugfix → one paragraph (root cause + fix). Every sentence reflects the diff.

## Gap analysis
```
FOR each FR / story / SC / entity / contract (which rows are written: the Close row of rigor.md):
  ✅ Resolved — as planned (code + test + evidence named)  |  ✅ Resolved — intentional deviation (rationale)
  ⚠️ Acknowledged — deferred, reason and who decided        |  ❌ Not Done — missing, no reason → BLOCK
health = round((resolved + acknowledged) / total × 100); total 0 → 100
Reuse review-final §1 rows and the acceptance matrix — do not re-derive them.
```
Deviations → draft each spec.md / plan.md / data-model.md patch ("(Updated at close)") for the
approval list; rejected → ⚠️ needs review in Artifact State. Regenerate `plan.md` →
`## Current Design` (≤ 1 page, what is BUILT; rounds untouched).
**A design document says what is built now — the close leaves every one it touches clean**: `## Current Design`, the
module design docs and the system view are written in the present tense, with no bug, task or finding id, no round
number, no "was … now …" and none of the text a change replaced. Why it changed is the ADR's; when, the change
log's one line; how it got there, the rounds'. Lint warns when `## Current Design` of a closed feature cites one.

## Not Done
A ❌ Not Done gap means the feature is not finished, and an open bug blocks `close_feature`
anyway: do not write `close.md`. Log one `open` bug per gap (`mcp_spec_kit_next_id(kind="BUG")`,
the entry form and commit of `spec-kit-test`), say what is missing, route `bugfix [feature]`.
The close runs again after the fix, its review and its acceptance round.

## Approval list
Steps that change a document outside `close.md` do not each wait. Draft them all, then present
ONE numbered list — deviation patches, ADRs (number, title, Decision, action, origin), AGENTS.md
sections, runbook statements, the changelog line, design-doc sections, the epic row — each with
its one-line diff or summary. "Approve all, or name the numbers you reject / want changed."
WAIT once; apply what was not struck; a struck item is recorded where its section says
(⚠️ needs review, "feature-local (declined)", "no change — declined"). Nothing to approve → no
prompt. P1 (short close): this list is the only confirmation the close asks for.

## Evidence table
Acceptance / regression `output:` + `ci:`; a `probe:` per seam in the plan or the diff;
`Implemented-by` from the history.md implement entries (or the tasks.md header when history is off) and the review label from review-final.md. No oracle → ❌
unverified — never omitted, never upgraded. `claimed` bugs without `Verified-by` → *Unverified
claims*; the feature may still close, saying so.

## ADRs
```
ADR_DIR = git-conventions adr_dir | mcp_spec_kit_next_id(kind="ADR").adr_dir | first of docs/adr,
          docs/decisions, doc/adr, adr | nothing found → ASK once to create (default docs/adr +
          README index); declined → write "adr_dir: none" in specs/git-conventions.md
          adr_dir: none → not asked again; every candidate feature-local
INDEX + TEMPLATE = the project's (README/index.md "## Template", else the newest ADR's shape,
          else spec-kit/templates/adr-template.md); follow the index's rules
HARVEST  decisions.md rulings (+ confirmed assumptions) · plan Rounds and design decisions ·
         research decisions · review findings that changed the design · approved deviations ·
         the diff (new dependency / pattern / boundary nobody wrote down)
BAR (any): constrains code beyond this feature · expensive to reverse (schema, contract, data
         ownership, platform, dependency) · chooses between real alternatives a reader would
         re-litigate · changes or contradicts an existing ADR · AGENTS.md / constitution would
         otherwise be wrong.   Feature-local (component name, helper, test layout) → plan.md.
PER candidate passing the bar: same decision exists → append Evidence / Related; contradicts an
         Accepted ADR → new ADR "supersedes NNNN" + the old status line "Superseded by <new>";
         narrows / extends → "amends NNNN"; else new. Each goes on the approval list (number,
         title, Decision, action, origin) → approved: write (Status Accepted + date + quoted
         ruling as Deciders, or Proposed); struck: "feature-local (declined)". Update the index. Fill the close's table; "none met the
         ADR bar" is a row — the section is never omitted (close_feature checks it).
```

## AGENTS.md
For AGENTS.md and files restating it (CLAUDE.md, .github/copilot-instructions.md, .claude/rules/*,
.cursor/rules/*): which statements does the diff, a new / superseded ADR, or resolved debt make
WRONG or INCOMPLETE — commands, layout, boundaries, versions, dependencies, conventions, known
debt, ADR list, the spec-kit block. No narrative, no changelog. Targeted patch per section →
the approval list → apply approved ones only. Record "updated — <sections>" or "no change needed — <why>".

## Seam findings
A probe measures what nobody could guess — a flag that changes behaviour, a default that differs from the
documentation, an order two systems disagree on — and its file goes cold with the close (`preflight.md`: cold
files are opened only for a question that needs them). So the finding is promoted, not the file:
```
FOR each evidence/*-probe-<seam>.txt of this feature (and each BF-###-probe-*):
  ASK: what would the next agent get wrong at this seam without having read the probe?
  nothing (the seam behaved as documented) → no line
  else → 1–3 lines: the trap, what to do instead, `probe: specs/<feature>/evidence/<file>`
    WHERE: the module design doc's "Seams and contracts" → the seam's Traps cell (design_dir kept)
           else AGENTS.md → the section on that system or on known traps
    an ADR is for a decision; a trap is a fact — do not write an ADR for it
  a line already there that the probe contradicts → replace it (a design document says what holds now)
→ each line into the approval list; close.md records "Seam findings: promoted — <where> / none — <why>"
```
Never paste the probe's output; never promote personal, production or licensed data.

## Runbooks and changelog (optional — only what the project keeps)
```
RUNBOOKS = git-conventions runbooks_dir (absent → skip): grep the runbooks for commands, settings,
  endpoints, procedures the diff changed → targeted patch per statement → the approval list
CHANGELOG = git-conventions changelog (absent → skip): under "## [Unreleased]" add ONE line in the
  right group (Added / Changed / Fixed / Removed / Security): "<one sentence> (<ticket>)" — never
  a feature narrative; the PR description already has that
```

## Design doc and epic row (optional — only what the project keeps)
```
DESIGN_DIR = git-conventions design_dir · EPICS_DIR = epics_dir   (absent → "none kept", skip)
FOR each module in plan.md **Modules**:  DOC = DESIGN_DIR/<module>.md
  missing → NOTE "no design doc for <module> — run 'spec-kit design <module>'" (never create it here)
  else → which sections does the diff make wrong? components (paths), data flow, seams /
         contracts, invariants & security, testing, known debt, Decisions (new ADRs)
         → targeted patch per section → the approval list; append "- <date> <feature> — <what>"
         to the change log; bump Last patched
         a patch REPLACES what the diff made wrong: the old text does not stay beside the new, and
         the section does not tell the story of the change (that is the change-log line and the ADR)
EPIC = spec.md **Epic**:  FILE = EPICS_DIR/<epic>/features.md
  missing → NOTE "spec names epic <epic> but <FILE> does not exist — run 'spec-kit epic <epic>'"
  else → set this feature's row: Status closed; add the row if absent (PR, health and ADRs stay
         in this feature's close — the epic's progress is derived from the feature folders);
         facts.follow_ups → one "FU-### | <feature> | <Q id> | " row each under "## Follow-ups"
         (create the section from the template when missing); lint warns when one is missing
         every row closed or dropped → suggest "close epic <epic>"
RECORD both outcomes in the close document (Artifact State)
```

## Change record
With MCP: the Gate's `mcp_spec_kit_advance_phase(from_phase=5)` returns `change_record_md`
whenever the feature needs a record and has none (`close_feature` returns it with a refusal) —
the record drafted from the feature's files. Write it to
`specs/[feature]/change-record.md` and fill only the `[FILL: …]` fields; do not rewrite what the
server filled. No MCP: `spec-kit/templates/change-record-template.md`, every field
filled from what exists (spec Security & Privacy, size ruling, history.md, acceptance round,
review round, decisions, ADRs) or written `pending` (PR reviewer, deployment approval) — never
blank. Timeline: history on → one row per history.md entry (date, phase, agent, evidence, commit
message); history off → `spec-kit/scripts/spec-kit-history.sh [feature]` (date · author · subject)
run on the branch now, before the squash. The record is the one page an auditor reads and the
one that survives the squash-merge.

## Facts block
The health figure says how many tasks, bugs and ACs are done; it was 100 % before most late bugs,
so it is optional in close.md — the facts are the record. Rigor regulated: the facts live in
`change-record.md` § Facts (the server's draft carries them; one page for the auditor) and
`close_feature` then returns for close.md only a pointer and the gate's line — paste that.
`mcp_spec_kit_close_feature` returns `facts` and `facts_md`: the CI runs the latest review and
acceptance rounds cite, reviewer and model per review round, who verified each bug, findings the
owner deferred, assumptions nobody confirmed, and the feature's commits by kind (read from git before the close commit — the record `mcp_spec_kit_loop_report` reads once a squash merge has removed the commits). Paste `facts_md` into `close.md` unedited, once — including its last line `- Gate: passed …`,
which is what keeps the feature closed when the project's settings get stricter later (copy it
exactly; it is your record that the gate passed, and `close_feature` re-checks whenever it is called) —
"none" lines stay; the change record's rows point at that section instead of repeating it. An unconfirmed assumption is put to the owner now
(one list) or stays listed — never silently dropped. A deferred finding has one home each for
its two facts: the review round's row says what it is, the epic's `## Follow-ups` row (the tracker
when there is no epic) says what happens to it — that row cites the Q id, it does not restate it.

## Cold
After the change record (and on every reopen's close): `mcp_spec_kit_archive_feature(feature)`
moves every history.md entry, verified / superseded bugs and the earlier review rounds to
`*-archive.md`; `context.md` marks the folder COLD. Forensics live in the archives, the outcome
in the patched documents. The archives go into the close commit.
**Evidence** (`spec-kit/references/evidence.md`, Cold evidence): the tool changes no evidence file; it returns
`evidence_remove` — oversized result files, images the project keeps outside git or that nothing cites. Propose those as ONE line of the approval list ("remove N
evidence files, X MB"); approved → `git rm` them in the close commit. Never remove a probe, a file a document
cites, `acceptance-freeze.json` or `final-ci.txt`.

## Reopen
Close doc exists and the feature was closed (server status `closed` / `reopened`, not `close-blocked`) → APPEND `## Reopened — <date>` (previous health → new health, changed
artifacts, new gaps, decisions); the original close is never edited. A requirement that went
from ✅ to worse → ASK before recording it; it is always a new dated entry.

## Finish
Reached only without a ❌ Not Done gap (*Not Done*). `mcp_spec_kit_update_artifact(close.md)` ·
`mcp_spec_kit_close_feature` (errors: everything in *Gate*, plus no Architecture Decisions section and a missing change record where `rigor.md` asks for one; a refusal leaves the feature `close-blocked` — fix and call again) · `mcp_spec_kit_lint_artifacts` · ONE commit,
the close message of `spec-kit/references/commits.md`, after the history entry when on (preflight commit procedure). Report:
health, tasks, bugs, patches, ADRs, AGENTS.md, change record. Push (commits.md § Pushing; under
`until-pr` with a pull request open this is the one push), then THE PR — opened now, or the draft marked ready (`commits.md`).
