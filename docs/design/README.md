# Design docs — module map

> **Status:** current · maintained by `spec-kit-design` (map / create) and every feature close
> `system.md` is the one-page system view; each module below has its own page. The plan names
> `**Modules**:` from the **Paths** column; the close patches the pages it names.

| Module | Paths | Doc | Status | Owner |
|--------|-------|-----|--------|-------|
| system | — | [system.md](system.md) | current | Krzysztof Marecki |
| skills | `src/skills/`, `src/references/skills/` | [skills.md](skills.md) | planned | Krzysztof Marecki |
| process-rules | `src/references/*.md` | [process-rules.md](process-rules.md) | planned | Krzysztof Marecki |
| artifacts | `src/templates/`, `spec-kit-mcp-server/speckit/artifacts.py` | [artifacts.md](artifacts.md) | planned | Krzysztof Marecki |
| core | `spec-kit-mcp-server/speckit/core.py` | [core.md](core.md) | planned | Krzysztof Marecki |
| settings | `spec-kit-mcp-server/speckit/settings.py` | [settings.md](settings.md) | planned | Krzysztof Marecki |
| workflow-state | `spec-kit-mcp-server/server.py`, `speckit/state.py`, `speckit/review.py` | [workflow-state.md](workflow-state.md) | planned | Krzysztof Marecki |
| integrity | `spec-kit-mcp-server/speckit/lint.py`, `scan.py`, `freeze.py`, `gitstate.py` | [integrity.md](integrity.md) | planned | Krzysztof Marecki |
| portfolio | `spec-kit-mcp-server/speckit/project.py`, `epics.py` | [portfolio.md](portfolio.md) | planned | Krzysztof Marecki |
| distribution | `scripts/`, `src/scripts/`, `.github/workflows/` | [distribution.md](distribution.md) | planned | Krzysztof Marecki |

A row says `planned` until its page is written and approved; the code it describes exists.
The three test suites (`spec-kit-mcp-server/test_*.py`) are not a module — each page names the
suite that covers it.

## Other documents in this repository

| File | Kind (deep-dive / analysis / superseded) | Relates to |
|------|------------------------------------------|------------|
| [../../design.md](../../design.md) | deep-dive — the original three-layer design, written before the MCP server | system, skills |
| [../../automation.md](../../automation.md) | deep-dive — cron and delegation patterns | skills |
| [../../migration.md](../../migration.md) | deep-dive — moving from OpenCode / Cline to Hermes Agent | distribution |
| [../compliance.md](../compliance.md) | deep-dive — the security compliance profile (ISO/IEC 27001, NIS2) | process-rules |
