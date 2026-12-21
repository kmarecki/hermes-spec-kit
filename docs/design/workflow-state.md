# workflow-state — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-20 by 004-owner-waivers
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

Where a feature stands and whether it may move. `spec-kit-mcp-server/server.py` (the tool
surface and the lifecycle tools), `speckit/state.py` (265 lines: derivation, phase card,
`context.md`) and `speckit/review.py` (465 lines: acceptance and final-review rounds, the close
gate, close facts, the change-record draft, health).

It owns the derived state of a feature, the one list of reasons a feature cannot close, and
the files the server generates: `context.md`, history entries, the archive files. It does not
own the lint rules, the diff scan or the test freeze — it calls them ([integrity](integrity.md)).

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Tool guard | `server.py:62` | registers every tool; refuses a feature id that is a path; turns any exception into `{"error", "hint"}` |
| Derivation | `state.py:41` | phase 1–6 and status (`new`, `active`, `reopened`, `close-blocked`, `closed`) from which files exist and what they say |
| Phase card | `state.py:195` | ten lines to re-read after context compaction: allowed writes, next gate, counts, rules |
| Context file | `state.py:280`, `state.py:324` | `specs/<feature>/context.md`, at most 2 KB, rewritten only when its text changes |
| Waiting and stop | `artifacts.py:123`, `state.py:140` | what each blocked task and open question waits on; one answer to "may the agent stop?" from phase 4 on, computed from the state alone |
| Phase validation | `state.py:350` | prerequisites on disk; before phase 5 every task done — with a `bugs.md`, every planned task (`_open_planned`, `state.py:344`); the gate before phase 6 |
| Lifecycle tools | `server.py:115`–`server.py:353` | `init_feature`, `get_feature_state`, `get_next_actions`, `advance_phase`, `list_features`, `reopen_feature`, `close_feature`, `update_artifact` |
| Id allocation | `server.py:381` | next `BUG` / `T` / `BF` / `AC` / `ADR` / `EPIC` number, archives included |
| History | `server.py:718`, `server.py:755` | append one fixed-field entry with the real time; the before-commit guard |
| Archive | `server.py:649` | moves history entries, closed bugs and earlier review rounds to `*-archive.md` |
| Acceptance round | `review.py:94`, `review.py:126` | latest round's result, commit, staleness; why it does not open the gate |
| Final review | `review.py:163`, `review.py:190`, `review.py:220` | latest verdict, reviewed commit, staleness, required approval, the review cap; the rounds that reviewed code count this cycle for the cap, every cycle for the loop report (`every_cycle`) |
| Close gate | `review.py:392` | `_gate_problems`: everything that keeps a feature from closing |
| Gate stamp | `review.py:253` | a close that passed stays closed when settings change later |
| Close documents | `review.py:333`, `review.py:443`, `review.py:453` | change-record draft (with a **Waivers** row); when one is required; what the close document lacks |
| Facts and health | `review.py:52`, `review.py:78`, `review.py:456` | CI runs cited, reviewers, verifiers, the honoured waivers (`facts.waivers`, the `- Waivers:` line; `review.py:97`); the commits-by-kind line `close_feature` and the change-record draft pass in from `loop._close_line` (`server.py:271`, `server.py:340`); a 0–100 figure from tasks, bugs and ACs |

## Data flow

**A phase card.** `get_next_actions("003-x")` → `_derive` lists the tracked artifacts present,
parses bugs and tasks, and walks the ladder at `state.py:59`: no spec → phase 1; no plan → 2;
no tasks → 3; a close document → 6 unless a bug is open (`reopened`) or the gate is shut
(`close-blocked`); a planned task (`T###`) open → 4, with or without a `bugs.md`; every task
done, or a `bugs.md` (the tasks left open are bugfix tasks) → 5; otherwise 4. The tool refreshes
`context.md` with a `waiting:` line when a task is blocked (`server.py:161`), lists the available actions and returns the card.

**A close.** `close_feature` requires a close document (`server.py:314`), then collects
`_close_doc_problems` + `_gate_problems` + the lint errors under rigor regulated
(`server.py:317`). No problems → it returns the facts block ending in `- Gate: passed <time> at
<commit>`; the agent pastes that into `close.md`. The tool itself writes nothing.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Agent → tools | MCP over stdio | JSON string out; `{"error": …}` on refusal; names checked against the docs by `test_skills.py` | workflow-state |
| Skills → phase card | text | the card's line order is read by `_context_md` by index (`state.py:292`) | workflow-state |
| workflow-state → integrity | Python import | `_stale_since`, `_freeze`, `_never_failed`; `run_lint` imported inside a function (`state.py:338`) | [integrity](integrity.md) |
| Agent → `close.md` | file | the gate stamp line, exactly as handed out (`review.py:250`) | workflow-state |
| workflow-state → git | subprocess | HEAD for the stamp (`server.py:320`); last commit touching the feature (`server.py:776`) | [core](core.md) |

## Invariants and security

- **Nothing is stored.** `advance_phase`, `close_feature`, `reopen_feature` and
  `update_artifact` check and report; the artifacts are the state (`server.py:218`).
- **One gate, four readers.** `advance_phase` 5 → 6, `close_feature`, `get_next_actions` and the
  derived status all read `_gate_problems` (`review.py:392`).
- **Unknown is not closed.** A bug status the parser does not know blocks the gate
  (`review.py:405`); a verified bug needs an oracle — `user`, `ci:…` or `review:…` (`review.py:413`).
- **A round is only as fresh as its commit.** Code changed after the reviewed or accepted
  commit reopens the gate (`review.py:144`, `review.py:235`).
- **The review cap escalates, it never passes** (`review.py:213`); regulated needs the named
  human who allowed another round (`review.py:239`).
- **A human approval cannot be a placeholder** (`review.py:211` with `core.py:96`).
- **Path safety.** A feature id with a separator or a leading dot is refused before any tool
  body runs (`server.py:59`, `server.py:72`).
- Authorization boundary: none beyond that guard — the server acts as the user in one
  repository. Personal data: none.

## Testing

`test_workflow.py` drives every tool over stdio against temporary git projects — derivation
(`:90`), advance (`:120`), close and reopen (`:146`), ids and lint (`:211`), history (`:271`),
context and archive (`:735`), the review cap (`:970`). `test_units.py` covers the gate
(`:233`), the tool guard (`:281`), the stamp on existing projects (`:394`) and the change
record draft (`:499`).

## Known debt

- **`state` and `lint` depend on each other.** The import sits inside a function to keep the
  module graph acyclic (`state.py:338`); the layering test sees only top-level imports. No ticket.
- **`server.py` holds more than registration:** `archive_feature`, `next_id`, `history_guard`
  and both acceptance tools carry their logic there, about 780 lines. No ticket.
- **`get_next_actions` writes** `context.md` although its name reads as a query (`server.py:161`).
- `history_guard` starts git itself instead of using `_git` (`server.py:776`).
- `_context_md` picks card lines by position (`state.py:292`) — reordering the card breaks it silently.
- The module docstring says the server never edits `bugs.md`; `archive_feature` does (`server.py:695`).

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0001](../adr/0001-no-stored-state.md) | The server keeps no state; the files under specs/ are the only truth | Accepted (retroactive) |
| [0002](../adr/0002-one-close-gate.md) | One close gate | Accepted (retroactive) |
| [0003](../adr/0003-evidence-needs-an-oracle.md) | Evidence needs an oracle other than the implementing agent | Accepted (retroactive) |
| [0008](../adr/0008-rules-are-registries.md) | Lint rules and diff checks are registries of functions; server.py registers tools | Accepted (retroactive) |
| [0011](../adr/0011-blocked-tasks-and-the-stop-answer.md) | A task that cannot complete is tagged, and the server answers whether the agent may stop | Accepted |
| [0013](../adr/0013-owner-waivers.md) | The owner lifts one rule for one feature by a quoted waiver; never silent, never for record integrity | Accepted |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
- 2026-12-12 001-phase-holds-with-bugs — an open planned task keeps the feature in phase 4 whether or not `bugs.md` exists; the advance to phase 5 checks the same.
- 2026-12-12 002-blocked-tasks-and-stop-rule — the derived state lists open tasks as ready or blocked and what is waited on; `get_next_actions` returns `stop` and `waiting`; the open-task messages name a blocked task's reference.
- 2026-12-19 003-loop-report — the close facts carry the commits by kind; the code-round counter can count every cycle.
- 2026-12-20 004-owner-waivers — the close facts and the change-record draft list every honoured waiver; under regulated a waived lint finding no longer blocks the close.
