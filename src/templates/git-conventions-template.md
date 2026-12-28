# Git Conventions for this project
# Conventions version: 1
#
# A new version prompts projects to re-copy.

Copy to `specs/git-conventions.md` and edit; absent → the defaults shown.

---

## Branch naming

```
feature_prefix: feat          # e.g. feat/011-user-auth
bugfix_prefix: bug            # e.g. bug/011-login-crash
reopen_suffix: -bugfixing     # e.g. feat/011-user-auth-bugfixing
branch_source: main           # source branch for reopen (main, master, develop)
blocked_branches: main, master   # rigor mvp + trunk: none (commits on main allowed)
```

### Generated branch patterns

| Operation | Pattern |
|-----------|---------|
| New feature | `{feature_prefix}/{NNN}-{short-name}` |
| Bugfix | `{bugfix_prefix}/{NNN}-{short-name}` |
| Reopen (from closed) | `{original_prefix}/{NNN}-{short-name}{reopen_suffix}` |

---

## Commit messages

```
style: conventional-commits    # conventional-commits | custom
```

### Messages

The message per operation is in `spec-kit/references/commits.md` — the one table. List here only
what this project overrides:

| Operation | Message |
|-----------|---------|
| [e.g. Implement phase] | [e.g. `[{feature}] Phase {N}: {Phase Name}`] |


---

## Documentation locations

Used by the close (ADRs, AGENTS.md) and by the final review (merge checklist). Omit a key to
use the default.

```
# adr_dir: docs/adr             # set by the constitution (scale = platform); default: first existing of docs/adr, docs/decisions, doc/adr, adr · none = asked at a close and declined, not asked again
# adr_index: docs/adr/README.md # the ADR list to update; default: README.md / index.md in adr_dir
agents_file: AGENTS.md          # the agent context file kept current at close (also CLAUDE.md if it restates it)
merge_checklist: specs/merge-checklist.md
# rigor: standard             # mvp | standard | regulated — set by the constitution (Level 0); absent = standard; lean / strict are read as mvp / regulated (spec-kit/references/rigor.md)
# history: large              # always | large | never — keep specs/<feature>/history.md; absent → process level P3 only (rigor.md); spec.md `**History**: on|off` overrides
# design_dir: docs/design       # living module design docs (design-doc-template.md); ABSENT → plan.md's Current Design is the only design, nothing else is created
# epics_dir: specs/epics        # epics as specs/epics/NNN-name/{epic,plan,features,review}.md (NNN = tracker epic id, e.g. ADO); ABSENT → every feature is its own epic
# epics_index: on               # on | off — keep [epics_dir]/README.md, the roadmap table (one row per epic), maintained by spec-kit-epic
# discovery_dir: specs/discovery  # discoveries as specs/discovery/NNN-name/{brief,design,review,decisions,spikes}.md + spikes/SP-###-name.md (spec-kit-discovery); ABSENT → no discovery workflow
# discovery_da: other-model      # fresh | other-model | other-family | other-agent — who attacks a discovery design as devil's advocate; absent → by rigor (mvp fresh · standard other-model · regulated other-family)
# changelog: CHANGELOG.md       # Keep-a-Changelog file the close adds an Unreleased line to; ABSENT → no changelog step
# runbooks_dir: docs/runbooks   # operational docs the close checks for statements the diff made wrong; ABSENT → skipped
# compliance: none            # none | baseline — rigor regulated means baseline unless this line says none (security profile off, change control stays regulated); baseline: per-feature security level, [SEC] tasks, security scans, human approver for high (spec-kit/references/compliance.md)
```

The commented keys are written by the constitution's scale question (small: none · platform: adr /
design / epics). Without `design_dir` / `epics_dir` nothing is created unprompted. `discovery_dir` is opt-in at any scale
(asked by `spec-kit-discovery` on first use).

---

## Merge behaviour

```
always_push: true             # true | until-pr | false — until-pr: after each commit until a pull request is open, then once, with the closing commit; no line: the push is the owner's (spec-kit/references/commits.md § Pushing)
push_remote: origin
# deploy: on-merge              # none | on-merge | on-tag | manual | store | registry — how a merged change reaches users (spec-kit/references/acceptance.md §2)
# environments: dev, staging, prod   # the shared environments, in promotion order; omit when there are none
# sync_before_review: merge     # none | merge | rebase — implement ends by taking in branch_source; drift is not a bug — absent: none
# ci_before_pr: required        # optional | required — the pipeline passes on the branch before the PR is opened — absent: optional
```

---

## Customising

Edit the values; the skills follow them. Custom commit format: `style: custom` +
`commit_phase: "[{feature}] Phase {N}: {Phase Name}"`.
