# Migration Guide: OpenCode/Cline to Hermes Agent

This guide covers migrating from the OpenCode/Cline spec kit workflow to Hermes Agent's skill-based system.

## What Changed

### OpenCode/Cline Architecture

```
OpenCode/Cline Project
├── .clinerules/
│   └── workflows/
│       ├── constitution.md
│       ├── specify.md
│       ├── clarify.md
│       ├── plan.md
│       ├── tasks.md
│       └── implement.md
├── .specify/
│   ├── scripts/
│   │   └── bash/
│   │       ├── create-new-feature.sh
│   │       ├── setup-plan.sh
│   │       ├── check-prerequisites.sh
│   │       └── update-agent-context.sh
│   ├── templates/
│   │   ├── spec-template.md
│   │   ├── plan-template.md
│   │   └── checklist-template.md
│   └── memory/
│       └── constitution.md
└── specs/
    └── NNN-feature-name/
```

### Hermes Agent Architecture

```
Hermes Agent Setup
├── ~/.hermes/
│   ├── skills/
│   │   ├── spec-kit-workflow.md
│   │   ├── spec-kit-constitution.md
│   │   ├── spec-kit-specify.md
│   │   ├── spec-kit-clarify.md
│   │   ├── spec-kit-plan.md
│   │   ├── spec-kit-tasks.md
│   │   └── spec-kit-implement.md
│   ├── memory/
│   │   └── [persistent project knowledge]
│   └── cron/
│       └── [automation jobs]
└── Project/
    ├── AGENTS.md
    └── specs/
        └── NNN-feature-name/
```

## Key Differences

### 1. Workflow Definition

| Aspect | OpenCode/Cline | Hermes Agent |
|--------|----------------|--------------|
| Location | `.clinerules/workflows/` | `~/.hermes/skills/` |
| Format | Markdown with YAML frontmatter | Markdown with YAML frontmatter |
| Invocation | `/speckit.specify` command | Natural language prompt |
| Scope | Project-specific | Global (shared across projects) |
| Persistence | Project files | Skill files + memory |

### 2. Script Execution

| Aspect | OpenCode/Cline | Hermes Agent |
|--------|----------------|--------------|
| Setup scripts | `.specify/scripts/bash/*.sh` | Skill instructions |
| Feature creation | `create-new-feature.sh --json` | Skill generates directory |
| Context update | `update-agent-context.sh` | AGENTS.md auto-update |
| Prerequisites | `check-prerequisites.sh` | Skill validation logic |

### 3. Template System

| Aspect | OpenCode/Cline | Hermes Agent |
|--------|----------------|--------------|
| Templates | `.specify/templates/` | Embedded in skills |
| Customization | Edit template files | Customize skill content |
| Versioning | Git-tracked | Skill versioning |

### 4. Memory & State

| Aspect | OpenCode/Cline | Hermes Agent |
|--------|----------------|--------------|
| Constitution | `.specify/memory/constitution.md` | `specs/constitution.md` + memory |
| Project context | CLAUDE.md | AGENTS.md |
| Cross-session | Context window only | Persistent memory |
| Workflow state | File artifacts | File artifacts + memory |

### 5. Multi-Agent Capabilities

| Aspect | OpenCode/Cline | Hermes Agent |
|--------|----------------|--------------|
| Parallel work | Single agent | `delegate_task()` |
| Research | Sequential | Parallel subagents |
| Implementation | Linear | Parallel user stories |
| Orchestration | Manual | Automated delegation |

## Migration Steps

### Step 1: Analyze Current Setup

```bash
# Check current spec kit structure
find . -path "*/.clinerules/*" -o -path "*/.specify/*" | head -20

# List existing specs
ls -la specs/

# Check AGENTS.md for spec references
grep -A 20 "SPECKIT" AGENTS.md
```

### Step 2: Create Hermes Agent Skills

Create the skill files as defined in `skills.md`. Each skill replaces a workflow file:

```bash
# Create skills directory if needed
mkdir -p ~/.hermes/skills/

# Skills map 1:1 with workflow files
.clinerules/workflows/specify.md    → ~/.hermes/skills/spec-kit-specify.md
.clinerules/workflows/plan.md       → ~/.hermes/skills/spec-kit-plan.md
.clinerules/workflows/implement.md  → ~/.hermes/skills/spec-kit-implement.md
# etc.
```

### Step 3: Migrate Templates

OpenCode uses templates in `.specify/templates/`. In Hermes Agent, templates are embedded in skills. Extract key templates:

```bash
# View existing templates
cat .specify/templates/spec-template.md
cat .specify/templates/plan-template.md
cat .specify/templates/checklist-template.md
```

Copy template structures into the corresponding skill definitions.

### Step 4: Migrate Scripts

OpenCode uses bash scripts for automation. In Hermes Agent, this logic is handled by skills:

| Script | Hermes Agent Equivalent |
|--------|------------------------|
| `create-new-feature.sh` | spec-kit-specify skill creates directory |
| `setup-plan.sh` | spec-kit-plan skill loads context |
| `check-prerequisites.sh` | spec-kit-implement skill validates |
| `update-agent-context.sh` | Skills update AGENTS.md |

### Step 5: Update AGENTS.md

Replace Cline-specific references with Hermes Agent instructions:

**Before (Cline)**:
```markdown
# Agent Instructions

Use the spec kit workflow for all features:
1. /speckit.specify [description]
2. /speckit.plan
3. /speckit.tasks
4. /speckit.implement
```

**After (Hermes Agent)**:
```markdown
# Spec Kit Workflow

This project uses spec-driven development via Hermes Agent skills.

## Workflow Phases

1. "Create a spec for [feature description]"
2. "Plan the implementation for [feature]"
3. "Generate tasks for [feature]"
4. "Implement [feature]"

## Current Specs

<!-- SPECKIT START -->
- specs/006-multi-layered-visualizer/plan.md
- specs/006-multi-layered-visualizer/spec.md
<!-- SPECKIT END -->
```

### Step 6: Preserve Existing Specs

Your existing specs/ directory structure is compatible. No changes needed:

```
specs/
  002-llm-world-generation/     ← Keep as-is
  003-procedural-world-generation/ ← Keep as-is
  004-scenario-location-quality/  ← Keep as-is
  005-scene-cluster-backbone/   ← Keep as-is
  006-multi-layered-visualizer/ ← Keep as-is
```

The Hermes Agent skills will work with your existing spec artifacts.

### Step 7: Test the Migration

```bash
# Start a new Hermes Agent session
hermes

# Test workflow
> "What phase is 006-multi-layered-visualizer in?"
> "Create a spec for [test feature]"
> "Plan the implementation for [test feature]"
```

### Step 8: Set Up Automation (Optional)

Replace OpenCode's script-based automation with Hermes Agent cron jobs:

```python
# Spec completeness check
cronjob(action='create', name='spec-check', schedule='every 24h',
  prompt='Check all spec directories for completeness. Report missing files.')

# AGENTS.md update
cronjob(action='create', name='agents-update', schedule='every 12h',
  prompt='Update AGENTS.md SPECKIT section with current spec references.')
```

## Feature Comparison

### What You Gain

1. **Persistent Memory**: Project conventions survive across sessions
2. **Multi-Agent Delegation**: Parallel research and implementation
3. **Global Skills**: Share workflow across projects
4. **Natural Language**: No special commands needed
5. **Automation**: Cron jobs for maintenance tasks
6. **Flexibility**: Customize skills per project

### What You Lose

1. **Script Precision**: Bash scripts are explicit; skills are LLM-driven
2. **Template Separation**: Templates embedded in skills, not separate files
3. **Command Syntax**: `/speckit.specify` → natural language

### Workarounds

**For script precision**: Use `terminal()` tool in skills for exact commands.

**For template separation**: Store templates in `templates/` directory, reference from skills.

**For command syntax**: Create skill triggers that respond to command-like phrases.

## Project-Specific Migration

### For AI MUD Visualizer Project

Your project already has a well-structured spec kit setup. Migration is straightforward:

1. **No spec changes needed** - Your specs/ directory is compatible
2. **Update AGENTS.md** - Add Hermes Agent workflow instructions
3. **Create skills** - Install the spec-kit-* skills
4. **Test workflow** - Verify skills work with existing specs

### Existing Spec Analysis

```
specs/002-llm-world-generation/
  - spec.md ✓
  - research.md ✓
  - data-model.md ✓
  - quickstart.md ✓
  - checklists/spec-quality.md ✓

specs/003-procedural-world-generation/
  - spec.md ✓
  - plan.md ✓
  - research.md ✓
  - data-model.md ✓
  - tasks.md ✓
  - quickstart.md ✓
  - checklists/ ✓
  - contracts/ ✓

specs/004-scenario-location-quality/
  - spec.md ✓
  - plan.md ✓
  - research.md ✓
  - data-model.md ✓
  - tasks.md ✓
  - quickstart.md ✓
  - checklists/ ✓
  - contracts/ ✓

specs/005-scene-cluster-backbone/
  - plan.md ✓
  - research.md ✓
  - data-model.md ✓

specs/006-multi-layered-visualizer/
  - spec.md ✓
  - plan.md ✓
  - research.md ✓
  - data-model.md ✓
  - tasks.md ✓
  - quickstart.md ✓
  - checklists/ ✓
```

All existing specs are compatible with Hermes Agent skills.

## Moving a project to the profiles (mvp / standard / regulated)

`rigor: lean` and `rigor: strict` are read as `mvp` and `regulated`, and every new key is
optional. Features that are already closed stay closed and are not held to the newer rules.
A feature still **in flight** meets a stricter close gate, with or without a key:

| What now blocks the close (`advance_phase` 5 → 6, `close_feature`) | What to do |
|---|---|
| A task that is not ticked | finish it; a dropped task is ticked with `dropped — D-###` naming its ruling |
| A bug whose status is not `claimed`, `verified` or `superseded` (also `closed`, `done`, `wontfix`) | write one of the known statuses |
| Acceptance criteria and no `acceptance.md` round — also at the lightest level, which used to close on the user's word | run `accept [feature]` once |
| Done `[TEST] [AC-###]` tasks that were never frozen (an absent `test_freeze` means `hash`) | call `acceptance_freeze` once, or write `test_freeze: off` |
| `acceptance_run: after-review` and a round with a `deferred` criterion, or a `manual` one without `user: "…"` in its row | run it, or ask the user, and append a round |
| Rigor `regulated`: any lint **error** | run `lint_artifacts` and fix them |

New lint findings on a feature in flight:

- a `*-red*` evidence file that shows no failing test — warning; `regulated`: error. A file that points at the run's own file, or says the test is a characterisation that is green by design, is accepted. Closed features are not re-judged;
- a done `[TEST]` task without a `*-green*` file — warning; `regulated`: error;
- `regulated`: no `**Security**:` line, requirements without any `**AC-###**`, a review round
  that is not another agent's or names no model, `final_review` below `other-model`,
  `ci_before_pr` written weaker than the regulated value, `test_freeze: off` — errors. A feature closed before the
  upgrade and reopened later gets these as warnings;
- a spec that lowers the project's rigor (`**Rigor**: mvp` under `regulated`) is ignored until
  `decisions.md` has a `ruling` row naming Rigor — the feature runs at the project's level.

`diff_scan` also reports skip markers added to test files, test files deleted, and files where
more tests are removed than added (warnings; `regulated`: errors). Quote the owner's ruling
beside such a finding in the review when the change is intended.

A close that passes gets a `- Gate: passed …` line in the `## Facts` block of `close.md`; keep
it — it is what keeps the feature closed when the project's settings get stricter later. A
`close.md` written while the gate is shut shows the status `close-blocked`, which is not a
reopen: fix what is listed and close again.

Three things also change in how the phases run, without a key:

- `rigor: strict` (now `regulated`) always means `compliance: baseline`. Specs without a
  `**Security**:` line get a lint warning; add `none | low | medium | high — reason`.
- Sizes S **and** M commit spec + plan + tasks once (`spec(phase-1-3)`); only L commits per phase.
- A done `[SEAM]` task that names a fixture file is asked (lint warning; regulated: error) to
  name the probe file the fixture was built from.

To adopt the rest, run `spec-kit constitution` on the existing project. It reads
`project_status`: how many of the 12 principles the constitution answers, whether `rigor:` is
set, and which profile keys are unset — and offers an amendment that asks only those. Existing
text is never rewritten; a constitution that predates the principles keeps its own rules and
gains the missing sections. Then confirm the proposed keys (one table):

| Where | Keys |
|---|---|
| `specs/git-conventions.md` | `rigor: mvp \| standard \| regulated` · `sync_before_review` · `ci_before_pr` |
| `specs/merge-checklist.md` | `acceptance_run` · `review_max_rounds` · `final_review` · `premerge_findings` · `test_freeze` · `demo_checkpoint` · `evidence_images` · `regen` · `lanes` · `trigger_paths` |

Older artifacts keep working: a `bugs.md` that still has its `## Summary` table is linted for it
until the table is gone (new files have none); epic index and feature tables with the former
Status / PR / Health / ADRs columns are simply no longer updated — progress is read from
`project_status`.

Features already in flight: a key applies from the next phase gate. Switching
`acceptance_run` to `after-review` mid-feature only changes the order of the remaining steps;
existing acceptance and review rounds stay valid. An existing `acceptance-freeze.json` keeps its
byte hashes; files frozen after `test_freeze` is written use the hash that ignores spacing but
keeps indentation. Each key is read from one file only; lint warns when it sits in the other.
`decisions.md` files without the `Confirm at` column are not linted for it.

## Rollback Plan

If migration doesn't work:

1. **Keep .clinerules/ and .specify/** - Don't delete originals
2. **Test incrementally** - Migrate one feature at a time
3. **Fallback to OpenCode** - Original workflow still works
4. **Hybrid approach** - Use both systems during transition

## Support

- **Hermes Agent Docs**: https://hermes-agent.nousresearch.com/docs
- **Skill Authoring**: Use `skill_view(name='hermes-agent-skill-authoring')`
- **Original Spec Kit**: https://github.com/JRedeker/cline-spec-kit-workflows
