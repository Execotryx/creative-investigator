# Tasks

## 1. Package setup

- [x] 1.1 Create `plugins/creative-investigator/agent/pyproject.toml` with the `claude-agent-sdk` dependency, `pytest` as a dev dependency and a `creative-investigator` script entry, and verify `uv sync --project plugins/creative-investigator/agent` succeeds

## 2. Prompts

- [x] 2.1 Add `prompts/orchestrator.md` as a copy of `creative-investigator.system-prompt.md` with the six changes listed in design.md, and verify with `diff` that the original file is unchanged and the copy differs only in those places
- [x] 2.2 Add `prompts/deep-search.md` and verify it asks for source URLs, quoted key claims, a split between stated and inferred, and a plain "found nothing"

## 3. Random concepts tool

- [x] 3.1 Add `concepts.txt` (at least 300 entries across unrelated domains, no duplicates) and `concepts.py` with the `random_concepts` tool and seed support, and verify with unit tests for count, distinctness, bounds and reproducibility

## 4. Agent run

- [x] 4.1 Implement the options builder in `agent.py` (tool sets, `deep-search` definition, URL-recording hook, limits, isolation), and verify with unit tests that the orchestrator has no web tools, the subagent has only web tools, the hook records URLs, and the limits are set
- [x] 4.2 Implement the run loop and `finish()`, which maps the result to files, stderr messages and exit statuses, and verify with unit tests for success, a missing report, the spend limit and error results
- [x] 4.3 Implement the unverified-citation check, and verify with unit tests for a report with an unsourced URL and a fully sourced one

## 5. Command line

- [x] 5.1 Implement `cli.py` (flags, defaults, validation, credential check, default output directory, stdout contract), and verify with unit tests for defaults, invalid values and a missing credential
- [x] 5.2 Run the opt-in live smoke test (`CI_LIVE=1`, one round, 2 USD limit) once; verify both files exist, stderr shows `Agent` and `random_concepts` calls, and stdout holds only the report path

## 6. Docs

- [x] 6.1 Add `AGENTS.md` (and a `CLAUDE.md` that imports it) at the repo root covering what the repo holds, how to run the agent and the tests, and that the original prompt file is read-only; verify the documented commands run as written
