# process-rules — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-20 by 004-owner-waivers and 004-evidence-capture
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

The rules more than one skill obeys, each written once: the 11 Markdown files directly under
`src/references/`. They answer "how much ceremony", "what counts as proof", "what a commit
looks like" — questions no single phase owns.

It owns the meaning of rigor, size, process level, evidence, acceptance and the profile keys.
It does not own the steps of a phase (→ [skills](skills.md)) or the code that enforces a rule
(→ [settings](settings.md), [workflow-state](workflow-state.md), [integrity](integrity.md)).
Where a rule is enforced, the server and these files must say the same thing.

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Preflight | `src/references/preflight.md` | the seven checks before any action — the sixth scopes a blocking question to the tasks that depend on it, the seventh is the stop rule; the commit procedure; no complete overwrite |
| Rigor | `src/references/rigor.md` | mvp / standard / regulated; Level 0; process levels P1–P3; **the keys table**; the waivers (the owner lifts one rule for one feature); the floor |
| Sizing | `src/references/sizing.md` | size S / M / L and what each commits |
| Acceptance | `src/references/acceptance.md` | AC ids and verify levels, the test strategy, the freeze, the acceptance run, the delivery keys |
| Evidence | `src/references/evidence.md` | what an evidence file holds — a command's output captured by `spec-kit-capture.sh`, never retold; oracles — `user`, `ci:<id>`, `review:<agent>` |
| Commits | `src/references/commits.md` | the message per skill, trailers, one PR per feature, when to push (`always_push`: `true` / `until-pr` / the owner) |
| History | `src/references/history-tracking.md` | the fixed-field `history.md` entry |
| Compliance | `src/references/compliance.md` | the `baseline` security profile: levels, `[SEC]` tasks, scans, approver |
| Constitution data | `src/references/constitution-{detection,greenfield,principles}.md` | detection tables, the wizard's levels, 12 principles × 3 options |

## Data flow

A project is at `rigor: standard` and a spec says `**Size**: M`. `rigor.md`'s process-level
table gives P2; the *Practice* table then says what P2 means in each phase — one RED and one
GREEN for the feature, a lite pre-implement review, commits per phase. The implement skill
reads that row rather than carrying its own copy. The server computes the same P2 from
`PROCESS_LEVEL` (`core.py:107`) and prints it on the phase card, so the agent can check its
reading against the server's.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Keys table ↔ `KEY_SPECS` | documented contract | every server key is documented exactly once — `rigor.md`'s keys table, or `acceptance.md` for the delivery keys — and not in both (`test_skills.py:500`, `:502`) | process-rules + [settings](settings.md) |
| Rigor columns ↔ `PROFILE_TEMPLATE` | documented contract | the values per rigor match (`test_skills.py:513`); level names and aliases match (`:514`) | process-rules + [settings](settings.md) |
| Skills → rules | path in prose | `spec-kit/references/<name>.md`; the set of files is fixed (`test_skills.py:356`) | process-rules |
| Rules → templates | file format | `acceptance.md` and `evidence.md` describe lines the templates lay down and the parsers read | [artifacts](artifacts.md) |
| Compliance → the public description | document | `docs/compliance.md` explains the profile to an auditor; `compliance.md` here instructs the agent | process-rules |

## Invariants and security

- **One home per rule.** A statement shared by several skills is written in one reference and
  pointed at; `rigor.md` marks its single-statement rows as such.
- **The floor never moves.** At any rigor: a spec exists, something not written by the agent
  shows it works, a spec with ACs has one recorded acceptance round, the diff scan runs, the
  close patches the agent file (`src/references/rigor.md`, *Floor*).
- **The agent's own statement is never evidence.** A gate names an oracle
  (`src/references/evidence.md`); the server accepts only `user`, `ci:…` or `review:…` on a
  verified bug (`core.py:66`).
- **A rule not met truthfully is waived by the owner, never recorded falsely.** A `waiver` row in
  the feature's decisions.md quotes the human; integrity findings, conflicts, secrets and the
  close gate's own checks are not waivable (`src/references/rigor.md`, *Waivers*).
- **Questions that block are listed.** The data model, an external contract, the security
  model, a destructive operation, unrequested scope, deferring a high or security objection —
  everything else becomes a recorded assumption (`src/references/preflight.md`, check 6).
- **Artifacts are never rewritten** — append, insert, patch a field (`src/references/preflight.md`).
- **Security profile:** under `compliance: baseline` a feature carries a `**Security**:` level;
  `high` needs a named human approver, which the gate enforces (`review.py:154`).
- Personal data: none handled; `compliance.md` tells the agent how to treat a consumer's.

## Testing

`test_skills.py`: the reference set is exactly the expected one (`:352`), every path a skill
names exists (`:468`), keys and profile values are in sync with the server (`:486`). The rules'
effect is tested through the server in `test_workflow.py` (rigor `:572`, process levels `:715`,
compliance `:777`, keys `:881`).

## Known debt

- **Only the keys and profile values are checked against the server.** The process-level
  table, the floor and the practice rows are prose the server implements separately; drift
  there is found by reading. No ticket.
- `constitution-detection.md` (372 lines) is the largest reference and is data, not rules — it
  sits here because the constitution skill loads it. No ticket.
- Two files are named `compliance.md` (`src/references/` and `docs/`) with different readers.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0003](../adr/0003-evidence-needs-an-oracle.md) | Evidence needs an oracle other than the implementing agent | Accepted (retroactive) |
| [0005](../adr/0005-ceremony-is-rigor-times-size.md) | Ceremony is rigor × size; an absent key keeps the old behaviour | Accepted (retroactive) |
| [0013](../adr/0013-owner-waivers.md) | The owner lifts one rule for one feature by a quoted waiver; never silent, never for record integrity | Accepted |
| [0014](../adr/0014-command-output-is-captured-not-retold.md) | A command's output is captured by a script, never retold; the review round is the only copy of the reviewer's report | Accepted |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
- 2026-12-12 002-blocked-tasks-and-stop-rule — preflight 6 (a blocking question holds only what depends on it) and 7 (the stop rule); lint rule `_rule_blocked` (`lint.py:258`).
- 2026-12-20 004-owner-waivers — rigor.md § Waivers; preflight 6 and evidence.md name the `waiver` kind.
- 2026-12-20 004-evidence-capture — `evidence.md` describes the captured file once; `rigor.md`, `compliance.md` and `acceptance.md` point at it.
- 2026-12-29 006-one-push-while-pr-open — `commits.md` § Pushing: when an agent may push, per value of `always_push`.
