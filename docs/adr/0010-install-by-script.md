# 0010 — Distribution by clone and install script; no package, no release

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-05-29 (`84d130b`, the first installer)
> **Origin:** design map — recovered from the code, not from a feature

## Context

The product is mostly Markdown that must land in an agent's skills directory, plus a small server the agent's configuration must point at. Neither agent offers a package format that covers both.

## Decision

A user clones the repository and runs `scripts/install.sh` (Hermes) and, for Claude Code, `scripts/install-claude.sh`. The installers copy or generate the files, find or create a Python with the SDK, and register the server. There is no version number, tag or published package; the default branch is what users get.

## Alternatives considered

- Not recorded.

## Consequences

- + No build, no registry, no release process.
- − No version to report or pin: an installed copy can lag the checkout without notice.
- − The installers delete and rewrite files under the user's home and are not tested (except the Claude generation).
- − Linux and macOS shells only; a Windows installer is an open pull request.

## Evidence

`scripts/install.sh`, `scripts/install-claude.sh`, `scripts/uninstall.sh`, `scripts/hermes-mcp-config.py`.

## Related

[distribution](../design/distribution.md)
