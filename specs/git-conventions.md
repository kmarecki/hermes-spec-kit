# Git Conventions for this project
# Conventions version: 1

Set by the constitution (2026-12-10); absent key → the default in `spec-kit/templates/git-conventions-template.md`.

---

## Branch naming

```
feature_prefix: feat          # e.g. feat/011-user-auth
bugfix_prefix: bug            # e.g. bug/011-login-crash
reopen_suffix: -bugfixing     # e.g. feat/011-user-auth-bugfixing
branch_source: initial-design # the GitHub default branch — there is no main
blocked_branches: initial-design, main, master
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

The message per operation is in `spec-kit/references/commits.md`; this project overrides none.
PRs are merged with a merge commit (not squashed) — constitution, Principle 5.

---

## Documentation locations

```
adr_dir: docs/adr
design_dir: docs/design
epics_dir: specs/epics
epics_index: on
discovery_dir: specs/discovery
agents_file: AGENTS.md
merge_checklist: specs/merge-checklist.md
rigor: standard
changelog: CHANGELOG.md
```

---

## Merge behaviour

```
always_push: true
push_remote: origin
deploy: manual                 # users clone and run scripts/install.sh; no environments
sync_before_review: merge
ci_before_pr: required
```
