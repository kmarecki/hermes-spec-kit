# distribution — design

> **Status:** current · **Owner:** Krzysztof Marecki · **Last patched:** 2026-12-10 by design map
> System view: [system.md](system.md) · module map: [README.md](README.md)

## Purpose and boundary

How the repository becomes something an agent can use: `scripts/` (two installers, an
uninstaller, a config editor), `src/scripts/` (two helper scripts that are installed with the
skills) and `.github/workflows/mcp-tests.yml`. There is no package and no release — a user
clones the repository and runs an installer.

It owns the installed trees under `~/.hermes/skills/` and `~/.claude/skills/`, the `spec-kit`
entry in the agent's MCP configuration, and the table that translates a Hermes skill into a
Claude Code one. It does not own the content it copies.

## Components

| Component | Path | Responsibility |
|-----------|------|----------------|
| Hermes installer | `scripts/install.sh` | cleans old layouts, copies skills, templates, references, helper scripts and the server; finds or creates a Python with the SDK; writes the MCP entry |
| Claude installer | `scripts/install-claude.sh` | generates each `SKILL.md` through the transform; links or copies the shared files; registers the server |
| Transform | `scripts/install-claude.sh:96` | frontmatter reduced to `name`, `description`, `argument-hint`; the `subs` table (`:134`); the generated-file note (`:174`) |
| Parity guard | `scripts/install-claude.sh:74` | refuses when the installed Hermes tree differs from `src/` |
| Config editor | `scripts/hermes-mcp-config.py` | adds or removes the `spec-kit` block under `mcp_servers:` by indentation, text only |
| Uninstaller | `scripts/uninstall.sh` | removes the skill directories, the server copy and the config entry |
| History appender | `src/scripts/spec-kit-log.sh` | one `history.md` entry with the real time — the fallback for `append_history` |
| Git timeline | `src/scripts/spec-kit-history.sh` | a feature's commits as `date \| author \| subject` for the change record |
| CI | `.github/workflows/mcp-tests.yml` | on every push and PR: install the requirements, run `test_skills.py` and `test_workflow.py` |

## Data flow

`./scripts/install.sh` → each `src/skills/<name>.md` becomes
`~/.hermes/skills/<name>/SKILL.md` (`install.sh:54`); templates, references and full procedures
are copied under `~/.hermes/skills/spec-kit/` (`install.sh:73`–`install.sh:134`); the server and
the whole `speckit/` package are replaced (`install.sh:179`–`install.sh:183`); a Python that can
import `mcp` is found, or a venv is created at `~/.hermes-venv` and the requirements installed
(`install.sh:190`–`install.sh:200`); the config is backed up and the entry written
(`install.sh:226`–`install.sh:227`).

`./scripts/install-claude.sh` then checks parity, transforms every skill, links
`references/`, `templates/`, `mcp-server/` and `scripts/` to the Hermes tree
(`install-claude.sh:226`–`install-claude.sh:229`) and runs `claude mcp add -s user spec-kit`
(`install-claude.sh:259`) unless the server is already registered.

## Seams and contracts

| Seam | Kind | Contract | Owner |
|------|------|----------|-------|
| Skill source → Claude edition | generated file | only the translation differs; no untranslated Hermes name survives; references byte-identical (`test_skills.py:536`–`:569`) | distribution |
| Installer → Hermes config | text file | the `  spec-kit:` block under a single `mcp_servers:` key; other servers and comments kept | distribution |
| Installer → Claude Code | CLI | `claude mcp add -s user spec-kit -- <python> <server.py>`; `claude mcp get` to detect an existing entry | Claude Code |
| Installer → PyPI | network | `pip install -r requirements.txt` — `mcp<2`, `pyyaml` | third party |
| Helper scripts ↔ server tools | file format | `spec-kit-log.sh` writes the same entry shape `append_history` does (`server.py:750`) | distribution + [workflow-state](workflow-state.md) |

## Invariants and security

- **One source, two editions.** Both agents run the same workflow because both are produced
  from `src/skills/`; a generated file is never edited by hand.
- **A stale Hermes tree is refused** rather than linked (`install-claude.sh:87`), unless
  `--from-src` copies from the checkout.
- **Superseded references are moved aside, not deleted** (`install.sh:100`–`install.sh:110`);
  the server package is replaced whole so a removed module does not linger (`install.sh:182`).
- **The Hermes config is backed up before every edit** (`install.sh:226`) and edited by
  indentation, never by line count (`hermes-mcp-config.py:9`).
- **What the installers touch outside the repository:** they delete directories under the
  user's skills folders (`install.sh:20`, `install.sh:46`, `install-claude.sh:216`,
  `uninstall.sh:19`–`uninstall.sh:62`), create a venv, edit one config file and register an
  MCP server at user scope. They run with the user's rights and ask nothing first.
- **Supply chain:** the venv step installs from PyPI with a range pin (`mcp<2`) and an
  unpinned `pyyaml`; there is no lock file and no hash check — the constitution's stated
  exception to Principle 4.
- **An existing Claude registration is left as it is** (`install-claude.sh:242`), so it can
  keep pointing at an older Python or server path.
- Authorization boundary: none. Personal data: `spec-kit-history.sh` prints commit author
  names from the consumer's git log (`src/scripts/spec-kit-history.sh:16`).

## Testing

`test_skills.py:536` runs `install-claude.sh` into a temporary directory and checks the
generated edition, including the refusal of a stale tree (`:577`). Nothing tests
`install.sh`, `uninstall.sh` or `hermes-mcp-config.py`. CI runs two of the three suites.

## Known debt

- **CI does not run `test_units.py`.** No ticket.
- **`install.sh`, `uninstall.sh` and the config editor have no test** although they delete and
  rewrite files in the user's home. No ticket.
- **Dead code:** the SOUL.md prompt (`install.sh:136`–`install.sh:170`) tests for a template
  the same script deletes at `install.sh:78`.
- **An installed server can lag the checkout** without notice: the installers copy, and Claude's
  registration is not refreshed. Seen on 2026-12-10 — the installed `project_status` returned
  no `delivery` or `profile` fields although `project.py:80` builds them.
- A header comment in `install-claude.sh:17` still mentions `specs/.spec-kit/state.json`.
- No Windows installer (open PR #2), no version number, no release.

## Decisions

| ADR | Title | Status |
|-----|-------|--------|
| [0007](../adr/0007-one-source-two-editions.md) | One skill source, two editions; the Claude Code edition is generated | Accepted (retroactive) |
| [0009](../adr/0009-minimal-dependencies-plain-tests.md) | Minimal dependencies and plain-script tests | Accepted (retroactive) |
| [0010](../adr/0010-install-by-script.md) | Distribution by clone and install script; no package, no release | Accepted (retroactive) |

## Change log

- 2026-12-10 design map — first version, recovered from the code.
