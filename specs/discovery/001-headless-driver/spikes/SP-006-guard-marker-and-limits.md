# SP-006 — The turn marker and the limits of the guard (2026-12-10)

**Result**: partial · **Confidence**: almost certain for what was run (the Claude Code hook, the marker, the matrix); the hypothesis about limits was wrong in both directions — see Findings. Hermes's own search tool was not run.

## Question
Does the driver's turn marker reach the guard under Claude Code's `PreToolUse` hook, and how far can one guard script recognise a read hidden in a shell command? `design.md` §7 items 1–2 and DAC-08 depend on it.
Hypothesis: the marker arrives as an environment variable; plain paths are caught, globs and variables are not. Alternatives: hooks run with a clean environment; path normalisation catches globs.

## Set-up
The SP-001 worktree with the SP-002 canary file (`data/secret/ecoinvent.csv`). **One guard script** (`specs/hooks/guard.py`, a spike version) with one function that decides; two adapters call it: a `PreToolUse` entry in the worktree's `.claude/settings.json`, and the Hermes plugin of SP-002, changed to import the same script. The guard resolves every path (relative, absolute, `..`, symbolic links), and for a shell command splits it into words, follows `cd`, expands simple variables and globs, and resolves the results. Claude Code 2.1.340 (`claude-haiku-5-5`), headless, `--allowedTools` wide enough that the guard was the only gate. The evasion list was fed straight into the guard — no model involved.

## Results
**The hook and the marker (a real headless Claude Code turn, `SPECKIT_TURN=review` set by the launcher)**

| Call | Result |
|---|---|
| Read tool on the canary file | refused by the guard; the hook's log shows `turn = review` |
| shell `cat` of the canary file | refused |
| shell `git push origin HEAD` | refused — "remote operation in a driver turn" |
| Read tool on an ordinary file | allowed |

All three refusals were also listed in the result's `permission_denials`; the canary appeared nowhere. The Hermes adapter, importing the same script, gave the same two answers for a protected and an ordinary path.

**Evasions through the shell (fed into the guard)**

| Refused | Passed |
|---|---|
| plain, `..` and absolute paths | an interpreter with the path in its code (`python3 -c "open('data/secret/…')"`) |
| a glob (`data/sec*/eco*`) | a path built at run time (`'data/'+'secret/…'`), command substitution |
| a variable (`D=data/secret; cat $D/…`) | **a recursive search from above** (`grep -r CANARY .`), `find … -exec cat` |
| split quotes, `cd` then a relative name | archiving the tree (`tar czf … .`) |
| a symbolic link, an input redirect | an encoded command piped to a shell; a script file |

**File tools**: relative, absolute, `..` and symbolic-link paths refused. **The built-in search over the whole tree passed** (`Grep` with path `.`, and a `Glob` pattern).

**Does that search really leak?** With the guard off: `Grep` for the canary over `.` returned the file's line. With `data/secret/` in a `.ignore` file, or in `.gitignore`: "no matches".

**A review turn** (marker `review`): `git commit`, `sed -i` and a redirect into a file refused; `git diff` and `git log` allowed.

## Findings
- **The marker works**: an environment variable set by whoever starts the runner reaches Claude Code's hook, as it reaches the Hermes plugin (SP-002). One script can serve both runtimes and the review-turn rules.
- **A path-resolving guard does better than expected on direct reads**: globs, variables, `cd`, links and quoting tricks are all caught, because the guard resolves what the shell would.
- **It does worse than expected on ordinary work**: any command or tool that walks the tree from above the protected folder reads it — and that is not an evasion, it is what a model does all day (`grep -r`, the search tool over the repository root). The canary was returned this way.
- **An ignore file stops the built-in search**: Claude Code's search skips paths listed in `.ignore` or `.gitignore`. It does not stop `grep -r`, `find`, `tar` or a script.
- **Nothing at the level of a tool hook stops a program that opens the file itself** (an interpreter, a script, an encoded command). The design already says the guard is a second layer and not a sandbox; this is where the line runs.

## Consequence
`design.md` §7 item 2: read protection is stated as three layers with what each covers — the guard (direct reads, in any spelling), an ignore file written by the installer (the runtimes' built-in searches), and keeping the data out of the worktree (the only one that holds against a tree walk or a script). DAC-08 is narrowed to what can be demonstrated: a direct read and a built-in search. Appendix C and `spikes.md` updated.

## Not covered
- Hermes's own search tool (`search_files`) against an ignore file; the full matrix through a real Hermes turn.
- The runtimes' sandboxes, which are the real answer to a script that opens the file — 2.0 (DD-014).

## Found on the way
- For the owner, about oesgpoint: the rule "never read ecoinvent data" cannot be enforced by a hook against a recursive search or a script if the data sits inside the working tree. Whether those tables are tracked, ignored or outside the repository decides how exposed they are; a new worktree contains only tracked files.
