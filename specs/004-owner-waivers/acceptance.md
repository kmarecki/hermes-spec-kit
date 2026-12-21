# Acceptance: Owner waivers for lint rules

> One `## Round N` per acceptance run, appended, never edited. The gate reads the LATEST
> round: `**Result**: PASS` on a commit with no later code change. Procedure:
> `spec-kit/references/acceptance.md`.

## Round 1 — 2026-12-20 13:09 UTC — claude

**Result**: PASS
**Commit**: 236a3a2
**Counts**: pass 2 · fail 0 · missing 0 · deferred 0 · manual 0 · regressions 0
**Runs**: fast — the three suites, `output:evidence/acceptance-r1.txt` (392 / 442 / 362 checks, exit 0 each) and ci:50562528093/test on 2b6423f, the last code commit (specs only since; the pipeline does not run test_units.py) · e2e none (`e2e_env: none`) · command `evidence/acceptance-r1-AC-001.txt`, `evidence/acceptance-r1-AC-002.txt`

| AC | FRs | Level | Outcome | Tests (result) | Bug |
|----|-----|-------|---------|----------------|-----|
| AC-001 | FR-001, FR-002 | command | ✅ pass | `test_units.py` and `test_workflow.py`, section "waivers", 19 checks named `AC-001 …` — `output:evidence/acceptance-r1-AC-001.txt` | — |
| AC-002 | FR-003 | command | ✅ pass | `test_workflow.py`, section "waivers", 5 checks named `AC-002 …` — `output:evidence/acceptance-r1-AC-002.txt` | — |

**Regressions** (failing tests without an AC id): none
**Frozen tests changed**: `spec-kit-mcp-server/test_units.py`, `spec-kit-mcp-server/test_workflow.py` since RED (`test_freeze: diff`). The changes are the sync with initial-design (003's tests), the Facts line count from 6 to 7, and the BF-001 to BF-004 guard tests, all additions. Final review rounds 1–3 read the diffs and found no criterion weakened. AC checks are read only from the "waivers" sections, since AC ids recur across features in the same suites.
**Supplementary (SC-001 groundwork, not an AC)**: oesgpoint 273 linted by this branch's code on a read-only copy. Its one `test_author` error becomes a warning waived by a `waiver` row quoting D-008's words, and the regulated close then has no lint problem left — `output:evidence/acceptance-r1-SC-001-probe.txt`.
**Next**: PASS → close (the final review ran first: `acceptance_run: after-review`)
