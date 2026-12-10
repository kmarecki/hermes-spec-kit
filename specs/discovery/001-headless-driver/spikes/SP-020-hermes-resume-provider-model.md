# SP-020 — Provider and model on a Hermes resume (2026-12-10)

**Result**: confirmed (the command line wins) — and without the flags a resume sends the wrong model · **Confidence**: high for the flags being used (the server's own answer); n = 1 per case

## Question
Does `hermes chat -Q --resume <id>` use the provider and model given on its command line, or the session's own (round 18, F157; DD-054 says the driver always passes them)?
Hypothesis: the command line wins. Alternatives: the session's stored model wins; the flags are refused on a resume.

## Set-up
Hermes Agent 0.20.5, headless (`hermes chat -Q -q`), the `spark3` provider, which serves one model (`deepseek-v4.1-flash`). One session started with `--provider spark3 -m deepseek-v4.1-flash`, then resumed three times. Evidence: the server's answer, and the session's row in `state.db` (read-only).

## Results
| Resume with | What happened | Session record |
|---|---|---|
| no provider, no model | Hermes printed "Model restored from session: deepseek-v4.1-flash" — and the request failed: `HTTP 404: The model nvidia/GLM-5.3-NVFP4 does not exist` (the default model of the user's config) | `api_call_count` unchanged |
| `--provider spark3 -m no-such-model-xyz` | `HTTP 404: The model no-such-model-xyz does not exist` | unchanged |
| `--provider spark3 -m deepseek-v4.1-flash` | answered, with the whole history | `api_call_count` 1 → 2 |

## Findings
- **The command line is used on a resume**: the model name that does not exist reached the server.
- **A resume without the flags is not safe**: Hermes announces the session's model and sends the configured default. The driver must pass provider and model on every turn, the first and every resume — which DD-054 already rules.
- **A failed turn leaves its prompt in the session**: asked afterwards which words it had been asked for, the model named all three, the two from the failed turns included. A retry after a failed turn is therefore a second copy of the prompt in the history.
- **The session record's `model` stayed the first model throughout** — here it could not differ, the provider serves one model. Whether it follows a resume on another model was not seen.

## Consequence
`design.md` §3 Step 1: provider and model on every turn including a resume, with this measurement; a retry after a failed Hermes turn says that it repeats. §2.4: the reported model of a resumed Hermes session is read per turn where the runner states it, and the session record alone is not taken as proof of the model after a resume — left to the Hermes adapter's feature as a probe with two models.

## Not covered
- A resume on a second **real** model (one model is served here): whether the session record, the usage figures and the context survive the change.
- The exit code of the failed turns (known from SP-003 to be `0` whatever happens).
