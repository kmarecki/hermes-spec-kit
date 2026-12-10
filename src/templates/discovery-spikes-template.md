# Spikes: [DISCOVERY NAME]

> The readiness pass (D3): every gap sorted, every spike planned before it is run. Status and result
> are filled by D4; the write-up is `spikes/SP-###-name.md`. One `## Cycle N` section per cycle.

## Cycle 1 — [YYYY-MM-DD]

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| | design-changing unknown | SP-### |
| | implementation-shaping unknown | SP-### / deferred to a `[SEAM]` probe in [feature] |
| | paper exercise | written into design.md §… |
| | contradiction / leftover | fixed in §… |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-001 | | H: … · A1: … · A2: … | definitive: … | | ½ day | planned / running / confirmed / refuted / partial / blocked / deferred / invalidated / dropped | §… changed |

**Approved-by**: [owner — "<quoted words>" — date]

<!-- A later cycle appends `## Cycle N — [date]` with its own Gaps, Spikes (numbers continue) and Approved-by.
     Earlier spikes the refinement touches: set Status to `invalidated` and name the spike that re-runs it
     (→ SP-###) or `dropped` in the last cell; the others stay as they are. "No new spikes" is a valid plan. -->
