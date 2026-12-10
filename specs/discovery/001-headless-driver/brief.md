# Discovery: Headless multi-model orchestration driver

**Id**: 001-headless-driver · **Status**: design · **Owner**: Krzysztof Marecki
**Epic**: [filled at hand-off — the epic this discovery feeds]

> Created on 2026-12-10 from work done before the discovery workflow existed: the design, three review
> rounds, the owner's rulings and spikes 1–3 date from 2026-12-08 to 2026-12-10 and are recorded here as
> they happened. From SP-004 on, the work runs under `spec-kit discovery`.

**Goal**: [not set — the author's draft, unconfirmed: "1.0 lets the owner run three or four features in parallel, headless from plan to close preparation, on Claude Code and Hermes, with every spec-kit gate kept"]
**Appetite**: none for now — the owner: size estimates so far are in human, non-LLM measures (DD-072) · **1.0 scope cap**: 20 rows *(raising it is an owner ruling, quoted in decisions.md)*

## Question
Can a thin, deterministic driver run the back half of the spec-kit workflow headless — plan, implement, checks, cross-model final review, fixes, CI, close preparation — across several features and repositories on one machine, with Claude Code and Hermes as runners, while every spec-kit guarantee (the close gate, the evidence, the owner's recorded words) stays intact?

## Why now
The owner is the message bus between sessions today: each phase of each feature is started, watched and handed over by hand, which caps the work at one or two features at a time. Running three or four in parallel by hand is not workable, and review separation between models is kept by convention only.

## The decision this discovery must enable
- Build the driver here or adopt an existing orchestrator — **decided: build** (DD-007).
- What the first version holds and what waits for 2.0 / 3.0 — **decided** (DD-008), the table in `design.md` § 1.0 Scope.
- Whether the design is sound enough to start an epic: the assumptions about both runtimes' headless behaviour are tested by spikes (`spikes.md`) before any feature is specified.

## Constraints
- The server keeps no state; the files under `specs/` are the only truth — ADR 0001 (`docs/adr/0001-no-stored-state.md`).
- One close gate behind every tool — ADR 0002; the driver passes the same gate as a manual close.
- Evidence needs an oracle other than the implementing agent — ADR 0003.
- Minimal dependencies, plain-script tests — ADR 0009; distribution by clone and install script — ADR 0010.
- One skill source, two editions (Hermes, Claude Code) — ADR 0007; both runtimes are first-class runners.
- Constitution (`specs/constitution.md`): rigor `standard`; base branch `initial-design`; `ci_before_pr: required`.
- Linux-native only — no Windows or macOS adoption is planned (DD-036).
- Modules the work touches (`docs/design/`): workflow-state, settings, integrity, skills, distribution.

## Non-goals
- No headless `specify` or `clarify`; no daemon or database; no GUI; no cross-feature dependency scheduling (3.0).
- No code-level design in this discovery: adapters, file layouts and function shapes belong to the features of the epic.

## Refinements
> One row per refinement or new constraint the owner adds after the first design — each opens the next cycle
> (D2 → D5 on the delta). Also the row for a NOT-READY verdict. Empty in cycle 1.

| Cycle | Date | Refinement or new constraint (the owner's words) | Ruling |
|-------|------|--------------------------------------------------|--------|
| 2 | 2026-12-10 | Readiness round 5 said NOT-READY: the rules of the next step read records that do not exist and stall in loops; the scope and criteria tables miss 1.0 work. The owner accepted the verdict — "Yes, open cycle 2" — and ruled on the review rule and four risks. Cycle 2 reworks the next-step rules, §2.4, §2.5, §7 item 1, the SC and DAC tables and the leftovers; the only new spike is Hermes's search against an ignore file | DD-016 |
| 3 | 2026-12-10 | Readiness round 7 said NOT-READY, narrowly: three of the nine invariants are flawed, criteria lack a way to verify them, five risks are unnamed, and the discovery workflow is not merged where the hand-off runs. The owner ruled on ids (DD-024) and locks (DD-025) and will merge PR #5 (DD-023). Cycle 3 is a text-only pass on F65–F78 | DD-023 |
| 4 | 2026-12-10 | At readiness round 9 (READY-WITH-RISKS) the owner accepted seven risks (DD-029 … DD-035) but not yield reliability: "Spike it before hand-off" — measure, over many headless turns per model, whether a model writes a `question` for an owner decision or decides it silently | DD-028 |
| 5 | 2026-12-10 | At readiness round 11 (READY-WITH-RISKS) the owner ruled the yield residual (DD-038: the protocol names the tier and constitution exceptions; assumptions surfaced after every turn) and asked for the systemd scope to be measured before hand-off: "Spike it now" | DD-039 |
| 6 | 2026-12-10 | After readiness round 13 the owner added: first-come locks in 1.0 (DD-040, "add FIFO in 1.0"); vetted runner versions and no automatic update (DD-041); SP-015's untried cases spiked again (DD-042); the requirement to always see inside a running headless session (DD-043), and to jump into one and work inside it (DD-044) | DD-040 |
| 7 | 2026-12-10 | After readiness round 15 the owner brought a critical review from another model that names feature creep and proposes thirteen cuts for 1.0, and asked for the pros and cons of each. The owner then ruled cut by cut: the first-come lock queue, `speckit vet`, the wait for a Claude limit, the sweep fallback and the tokens of interactive phases leave 1.0; the clean environment becomes a pattern deny-list with a strict opt-in; the review turn's save-restore-retry, the bug per failing criterion, `attach --now` with `ATTACHED` and the assumption overrule stay. Cycle 7 is a cut round on that delta — no new spike | DD-046 |
