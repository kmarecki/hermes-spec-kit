# spec-kit-constitution — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the step you are on.

### Step 0: Check for existing constitution

```
IF specs/constitution.md EXISTS:
  LOAD existing constitution
  mcp_spec_kit_project_status → constitution_state {principles n of 12, missing, rigor_key,
    graduation} and profile {template, unset, differs}
  IF principles ≥ 11 (Database may be skipped) AND rigor_key AND profile.unset is empty
     AND delivery.unanswered is empty:
    NOTE: "Constitution exists at v[VERSION]. Run 'amend constitution' to update."
    HALT — constitution is one-time setup, do not overwrite without user intent
  ELSE (a constitution older than the principles, or than the profiles):
    OFFER an amendment: "Your constitution answers n of 12 principles[, has no rigor][, k profile
      keys are unset]. I will ask only those; nothing already written is changed."
    declined → HALT.  accepted →
      Level 0 (Step 0.5) only if rigor_key is false
      Step 3 for the MISSING principles only — the project's own rules (non-negotiables,
        guidelines) stay where they are and are quoted beside the principle they answer
      Step 6.5 for delivery.unanswered only
      Step 7 for profile.unset only; profile.differs is shown, never overridden
      APPEND the answered principles as new sections and a row in ## Amendments
        (MINOR version); never reorder, renumber or reword existing sections
```

### Step 0.5: Level 0 — context and rigor (both modes, asked first)

ASK who the project is for and what is at stake — hobby / learning · indie or solo product ·
startup or small team · established product or platform · regulated or safety-critical. Recommend
the rigor, doc scale and compliance from the Level 0 table in `spec-kit/references/rigor.md`
(recommendation first); a regulated / safety-critical trait found later forces `regulated`, which carries
`compliance: baseline` unless the owner switches the security profile off (Step 7). RECORD
rigor (written to git-conventions in Step 7). Lifecycle prototype, or a product before launch →
`mvp`, and ASK "what graduates it?" (first paying user, production data, a second team) → the
constitution's `Graduation:` line. A rigor change — at graduation or later — is an amendment; it
applies to features specified after it, and a spec may pin its own `**Rigor**:`. The rigor changes the principle defaults (Step 2c),
how many principles are asked (Step 3) and the engineering guidelines (Step 5).

### Step 1: Detect mode — brownfield vs greenfield

```
SCAN project root for these files to identify the tech stack:

LOAD `spec-kit/references/constitution-detection.md` (brownfield only — greenfield tables are not loaded)

  IF any project files detected:
    MODE = brownfield
    COMPILE a detection summary:
      "Detected [language] project with [framework].
       Test: [test_framework]. CI: [ci_platform]. DB: [database].
       Linting: [linter]. Formatting: [formatter]."

    INFER purpose (A–K), option and traits from the closest detection row; PRESENT them
    with the summary (the user corrects); record "not from the reference tables" when none fits.
    USE the detection to pre-fill ⭐ recommendations:
      - Testing: If pytest/Jest/Vitest/go test detected → ⭐ B (Pragmatic TDD)
                   If no test files found → ⭐ C (Test-After)
      - Linting: If ESLint/Ruff/RuboCop/clippy config exists → ⭐ A or B
                   If no lint config → ⭐ C (Minimal)
      - Git: If .github/workflows exists → ⭐ A (Trunk-Based) or B (Feature Branches)
               If Jenkinsfile → ⭐ C (Git Flow)
      - DB: If migrations detected → ⭐ A (Migration-First)
              If no DB files → SKIP Principle 10

  ELSE:
    MODE = greenfield
    NOTE: "No existing project detected. Would you like to:
           1. Describe your project in a sentence — I'll map it to purpose,
              architecture, tech, and principle defaults automatically
           2. Use the guided wizard — 3 levels of choices with tradeoffs at each step"
    
    ASK: "Which approach do you prefer? (1) Free-text description or (2) Guided wizard"
    
    RECORD: input_mode = [free-text | wizard]
```

### Step 2a / 2b: Greenfield — free-text or wizard

**Only for MODE=greenfield.** LOAD `spec-kit/references/constitution-greenfield.md` and follow
G1 (free-text: description → purpose, option, stack, traits → inference table → WAIT) or G2
(wizard: Level 1 purpose of 11 → monorepo → Level 1.5 traits → Level 2 architecture → Level 3
technology; "Other" when nothing fits). Brownfield never loads that file.

#### Step 2c: Default Mapping — Purpose to Principle Weights

Once purpose + architecture are chosen (or inferred by brownfield detection), pre-fill the 12
principles from this matrix (A/B/C = the option in `constitution-principles.md`; the user confirms
or changes them in Step 3). Architecture is always the Level 2 choice; `—` = skip (no database).

| Principle | A App | B Site | C Client | D Library | E Infra | F Game | G Ext. | H Data/ML | I Embedded | J Systems | K Platform |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Testing | A/B | C | B | A | B | C | C | C (H4/H5: B) | C | A | B |
| 2 Linting | B | B | B | A | A | B | B | C | A | A | B |
| 4 Dependencies | B | B | B | A/B | A | C | A | C | A | A | B |
| 5 Git workflow | B | A | B | B | A | B | B | A | A | B | B |
| 6 Documentation | B | B | B | A | C | B | A | B | A | A | B |
| 7 Error handling | A | C | A | B | C | A | A | C | A | A | B |
| 8 Performance | B | C | B | B | A | A | A | C | A | A | B |
| 9 Code review | A/B | C | A | A | B | B | A | C | A | A | A |
| 10 Database | A (if DB) | — | — | — | — | — | — | A (H4) | — | — | — (vendor) |
| 11 Config/secrets | B | C | B | A | A | C | A | C | B | A | B |
| 12 Dev toolchain | B | B | C | B | C | C | B | A | C | C | B |

**Trait rules** (Level 1.5 / detected) — applied after the matrix, the stricter option wins:
safety-critical → Testing A, Review A, Documentation A, Error handling A, and suggest
`compliance: baseline` · health / finance / AI Act high-risk → Review A, Config A, suggest
`compliance: baseline` · personal data or multi-tenant SaaS → suggest `compliance: baseline`
· local-first → Database notes the sync model (CRDT / replication) · on-prem → versioned releases
and upgrade paths in Git workflow · prototype → Testing C and Documentation C allowed, say what
graduates it · modernization → characterisation tests first (Testing B), a strangler-fig target
on A2, and an ADR for the cut-over plan.

The why, per purpose (say it beside each ⭐): **A** reliability for real users (A5: evals are the
tests) · **B** no business logic, ship content fast · **C** crashes and store reviews are costly ·
**D** the public API is the product (D4: immutable once deployed) · **E** CLI responsiveness, static binaries · **F** frame budget,
playtesting dominates · **G** privileged APIs on every page · **H** exploration first, reproducibility
second · **I** no hotfix once flashed, hard memory limits · **J** memory safety, fuzzing, performance as a gate · **K** the vendor's limits and release cadence decide.

These defaults are not shown on their own: they fill the one table of Step 3.

---

### Step 2d: Load the principles reference (both modes)

```
LOAD spec-kit/references/constitution-principles.md

This reference defines 12 principles, each with 3 options (A/B/C).
Each option has a rule, pros, and cons.

FOR each principle:
  READ the 3 options
  IF MODE == brownfield:
    SELECT the option that best matches detected project artifacts
    TAG it with ⭐ "detected"
  IF MODE == greenfield:
    USE the pre-filled mapping from Step 2c
    TAG the recommended option with ⭐ "recommended for [purpose]"
```

### Step 3: Principles — one table, one confirmation

All principles are shown at once as the overview, each row with its recommended option. Every
principle remains the owner's choice; what is gone is the separate "any rationale?" question
after each one. How much is then walked through one by one: DEFAULT BY RIGOR below.

```
PRESENT ONE table:

  | # | Principle | Choice | Why | Other options |
  |---|-----------|--------|-----|---------------|
  | 1 | Testing | ⭐ B — Pragmatic TDD *(detected)* | [reason] | A — … · C — … |
  | 9 | Code review | A — fixed by rigor regulated | — | not asked |
  | 10 | Database | skipped — no database (Step 4) | — | — |

  ⭐ = detected from the project files (brownfield) or recommended for the purpose (greenfield,
      the Step 2c reason in the Why column).
  FIXED rows — rigor regulated only: Testing, Linting, Git workflow and Code review, the four
      the regulated column of the Principle defaults table (spec-kit/references/rigor.md) names
      outright. They are shown with their rule and "fixed by rigor regulated"; loosening one
      means lowering the rigor. Every other principle — also under regulated, where the default
      is the stricter of the matrix and A — is a choice. mvp and standard fix nothing.
  RIGOR MVP: the other 8 beside Testing, Architecture, Git workflow and Config / secrets are
      rows marked "default (mvp)" unless the user opens them.

DEFAULT BY RIGOR  standard and regulated: after the table, go straight into the WALK THROUGH of
  every row that is not fixed — the table is the overview, and the user may cut it short at any
  point with "confirm the rest". mvp: the WALK THROUGH of Testing, Architecture, Git workflow
  and Config / secrets, then the prompt below for the other 8.
ASK ONCE (for the rows not walked through), offering all three answers: "Confirm · name the rows to change — e.g. '2 → A, 7 → C
  because …' · or say 'walk through' (all, or the rows you name) to see each principle's three
  options with pros and cons before deciding."
  WALK THROUGH — the detailed setup, always available, never skipped when asked for: per
      principle the full table from constitution-principles.md
        | Option | Rule | Pros | Cons |   with the ⭐ row marked and its reason
      the user picks A | B | C (a note written beside the pick is the rationale — no separate
      question); a row fixed by the rigor is shown with its rule and marked fixed, not asked.
  a row the user names without an option → the same full table for that principle; the other
      rows are not reopened
  rationale is optional and inline: what the user writes beside a change is recorded as the
      rationale; otherwise the rationale is the row's Why
RECORD per row: the option, and "confirmed <date>" · "fixed by rigor <level>" · "default (mvp)"
```

### Step 4: Handle principle exceptions

```
IF project has no database (no DB config, no ORM, no schema files):
  SKIP Principle 10 (Database & Schema)
  NOTE: "Skipping Database principle — no database detected."
```

### Step 5: Write the constitution

```
COPY spec-kit/templates/constitution-template.md → specs/constitution.md

ENGINEERING GUIDELINES (the template section) from stack + Level 2 option + rigor:
  mvp       one line — "framework defaults; <formatter> on save"
  standard  layout and boundaries of the option (e.g. A2: modules own their data, no
            cross-module tables), the lint / format config to add, the testing shape of the
            purpose (A integration + Testcontainers · D unit + property · A5 evals · H4 data
            tests · G e2e in the host), coverage on changed core logic; each MUST → a P-item
            in specs/merge-checklist.md (create from the template) — WAIT
  regulated standard + architecture tests (ArchUnitNET / dependency-cruiser / import-linter),
            coverage ≥ 80 %, mutation testing optional

FILL each section with:
  - Chosen option letter and name
  - Full rule text from the reference
  - Recorded rationale
  - Rejected alternatives table with reasons

IF MODE == monorepo:
  FILL the Projects table at the top with each sub-project's:
    - Name, Purpose, Language/Framework, Architecture option
  SHARED principles apply to the PRIMARY sub-project
  NOTE per principle: "Applies to all sub-projects. Project-specific
    variations documented in the Projects section."

ELSE (single project):
  INCLUDE in the Tech Stack section:
    - Detected language/framework (brownfield) or "New project — TBD" (greenfield)
    - Test framework, CI, package manager
```

### Step 6: Version management
A new constitution is **Version 1.0.0**; an amendment bumps it:
- **MAJOR** (1.x.x → 2.0.0): Backward-incompatible governance changes
- **MINOR** (x.1.x → x.2.0): New principles
- **PATCH** (x.x.1 → x.x.2): Clarifications


### Step 6.5: Delivery — pipeline, branches, deployment, end-to-end testing (both modes, asked once)

Every later phase depends on these answers: the final review needs the pipeline, the plan needs
to know where a deployed-environment criterion can be shown, implement and accept need to start
the product and drive it. Asked here they are four questions; left out they are asked in every
feature. Brownfield: propose each answer from `constitution-detection.md` → *Workflow proposals*
and ask only what the repository does not show. Greenfield: ask, recommendation first. An
organisation's existing policy is recorded as it is. `mcp_spec_kit_project_status` → `delivery`
shows what is already written and `unanswered` what is left — an amendment asks only those.

| Ask | Writes (one home each) |
|---|---|
| **Pipeline** — which CI, or none; what runs on a PR, what on merge; required checks and approvals | merge-checklist `review_run`, `ci_jobs`, `ci_queue`, `ci_status`, `pr_checks`; git-conventions `ci_before_pr` |
| **Branches** — base branch, protected branches, merge style (squash / merge / rebase), who may merge | git-conventions `branch_source`, `blocked_branches`, `sync_before_review` |
| **Deployment** — how a merged change reaches users, the shared environments, whether a branch gets a preview | git-conventions `deploy`, `environments` (values: the template's comment); Tech Stack names the platform only |
| **End to end** — what drives the real product from outside, how the product is started for it, where it runs before merge | merge-checklist `e2e_env`, `run_local`, `acceptance_e2e`, `acceptance_e2e_results`, `acceptance_e2e_ready` (`spec-kit/references/acceptance.md` §5); then the `demo_walk` question below |

What "end to end" and "deployed" mean differs by purpose — recommend from this table, never force
a web shape on something else:

| Purpose | Drives the product end to end | Started by (`run_local`) | Typical `deploy` |
|---|---|---|---|
| A app / service, B site | browser automation (Playwright, Cypress); for an API an HTTP suite against the running stack | compose / dev server | `on-merge` or `manual`, environments |
| C native / desktop client | UI automation (XCUITest, Espresso, Maestro, Appium, WinAppDriver) on a simulator | simulator build + launch | `store` |
| D library / SDK | a consumer example or contract suite built against the packed artifact | — (`e2e_env: none` is common) | `registry`, `on-tag` |
| E CLI / infra | the binary in a shell (bats, golden output); IaC: plan against an ephemeral or sandbox account | build the binary | `on-tag`, `registry`; IaC `manual` |
| F game / XR | engine play-mode / automation tests (Unity Test Framework, Unreal Automation, Godot GUT), input replay, a headless smoke run; feel and fun stay `manual` | the game in batch / play mode | `store`; a playable build per branch as `preview` |
| G extension / integration | the host driven with the extension loaded (browser automation, the IDE's test host) | host + extension build | `store` |
| H data / ML | the pipeline on a sample dataset; evals for a model | local runner / container | `manual`, `on-merge` |
| I embedded / IoT | simulator or hardware-in-the-loop (QEMU, Renode, a bench rig) | flash the simulator | `manual` (OTA), often `none` before release |
| J systems | integration and conformance suites, fuzzing as a `command` criterion | build | `on-tag` |
| K business platform | the vendor's test runner in a scratch org / sandbox | scratch org creation | `manual` through the vendor's release |

No harness today → say what it costs (every UI criterion becomes `manual`) and offer a Setup task
in the first feature; `e2e_env: none` is a valid answer and is written, so nobody asks again.

### Step 7: Project documents — scale, conventions, AGENTS.md

The constitution decides the rules; this step decides which living documents the project keeps
(document roles: ADR = why · design doc = how it works now · epic = what, in what order).

```
WRITE rigor: <mvp|standard|regulated>; mvp + Principle 5 = A → blocked_branches: none (trunk);
  regulated implies compliance: baseline — do NOT also write the compliance key (one setting,
  one place). The security profile can be switched off under regulated: ASK once (recommendation:
  keep it) "Keep the security profile — a security level per feature, threat model for high,
  [SEC] tasks, scans, a security approver?" — no → write compliance: none and record the ruling in
  the constitution; an existing "compliance: none" line is the owner's earlier answer: keep it, say so.
PROFILE KEYS  mcp_spec_kit_project_status → profile.template (the values for this rigor; the
  table in spec-kit/references/rigor.md) + profile.also_set (lanes, trigger_paths) + the
  proposals confirmed in Step 1. PRESENT one table — key · value · what changes compared with
  leaving it out — WAIT for "all good" or per-key changes, then uncomment / write exactly those
  lines in specs/merge-checklist.md and specs/git-conventions.md (create both from the templates).
  No CI (Step 6.5) → ci_before_pr: optional and review_run: local whatever the
  rigor; the floor's oracle is then the user's quoted words. regulated without lanes or
  trigger_paths → ask for them now; they are not optional there.
TEST AUTHOR  rigor standard or regulated, and a sub-agent or a second agent is available → ASK once
  (recommendation: fresh for regulated, leave out otherwise): "Should the acceptance and security
  tests be written by an agent that sees only the spec, not the implementation? It costs one
  sub-agent run per phase and stops tests from mirroring the code." yes → test_author: fresh
  (other-agent when a second agent reviews anyway); no, or rigor mvp → the key is not written.
CHECKS  PROPOSE the `checks:` block from what Step 1 detected and what the principles chose —
  formatter, linter, type checker, architecture tests, a schema or licence check, anything the
  project can run as one command — one row each: name · command · when (phase | tail | review)
  · block or warn · optional paths. Defaults: fast and local (format, types) → phase; whole-repo
  (lint, architecture tests) → tail or review; mvp → warn, regulated → block. The owner edits the
  table once (WAIT); nothing detected and nothing wanted → the block is not written.
UI ACCEPTANCE  an e2e harness answered in Step 6.5 and the product has a UI → ASK once
  (recommendation: yes): "Should UI acceptance criteria be accepted by the e2e platform
  (e.g. Playwright) instead of your manual check? Manual stays only for what no tool can judge."
  yes → ui_acceptance: e2e; no, or e2e_env: none → the key is not written.
DEMO WALK  an e2e harness answered in Step 6.5 (e2e_env local | preview) → ASK once: "At the demo checkpoint, should the e2e run stand in for your own walk of
  the running slice?" yes → demo_walk: e2e; no, or e2e_env: none → the key is not written (human walk).
MVP   rigor mvp → OFFER a light epic (spec-kit-epic, epics_dir: specs/epics): the MVP is one
  epic, its EACs are the MVP's success criteria, row #1 is the walking slice — the thinnest
  thing that runs end to end and can be shown. Declined → small scale, no epics_dir.
SCALE follows Level 0 (hobby / indie / small team → small; platform / regulated → platform);
ASK only when Level 0 left it unclear (recommendation first):
  small     — one deployable, one team: no adr_dir / design_dir / epics_dir; the plan's
              Current Design is the design; ADRs only if a close finds one worth it
  ⭐ platform — several deployables, modules or teams (brownfield with > 1 project ⇒ platform):
              adr_dir docs/adr · design_dir docs/design · epics_dir specs/epics (+ epics_index on)
              · runbooks_dir / changelog only if they exist or the user wants them
RECORD in specs/git-conventions.md (create from the template; uncomment the chosen keys only).
AGENTS.md: missing → create from spec-kit/templates/AGENTS-template.md (stack + build commands
  from detection); exists (also CLAUDE.md) → patch only the <!-- SPECKIT --> block, WAIT.
EXISTING ADR / design dirs (brownfield) → point the keys at them; never move or rename files.
platform → NEXT: spec-kit-design map — system.md, the module split, module docs and the
  initial / retroactive ADRs (greenfield: target design + ADRs for the Level 2 / Level 3 picks).
```

### MCP state sync (optional, when MCP server is configured)

After writing the file and before committing, confirm it with the project-level
tool (the server checks that specs/constitution.md exists; it stores nothing):

```text
CALL mcp_spec_kit_project_set_constitution(status="present", principles='{"key": "value", ...}')
# principles is optional — echoed back after JSON validation
```

### Commit

The constitution is project-level: commit directly per `spec-kit/references/commits.md` — `spec(phase-0): constitution for [PROJECT]`.

## Completion
- Report: "Constitution ratified with [N] principles."
- Report mode: brownfield, free-text, or wizard (greenfield)
- If free-text mode: Show which purpose/architecture/tech were inferred from user's description
- List all chosen options (A/B/C per principle)
- List any principles skipped with reason
- Report the scale and the keys written; platform → propose `spec-kit design map` (then `spec-kit-specify`); small → propose `spec-kit-specify`.


## Common Pitfalls
0. **Hiding the options**: the table is the short path, not the only one — always offer the
   walk-through, and give the full options with pros and cons for any principle the user asks about.
1. **Burying detected defaults**: In brownfield mode, show ⭐ clearly but let the
   user override. Detection is guidance, not dictation.
2. **Assuming all 12 principles apply**: Skip Database principle for stateless
   projects. Skip Code Review for solo projects (but mentioning it is still useful).
3. **Overwriting an existing constitution**: Always check first. Constitution is
   one-time setup. If the user wants to amend, offer to add principles with
   version bump.

## Prerequisite Enforcement
**No prerequisites** — this is Phase 0.
