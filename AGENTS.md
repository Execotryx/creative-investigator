# Creative investigator

An agent that investigates a question creatively (distant domains, assumption reversal, trisociation, variation, crossover) and builds its answer only from what web-search subagents return.

## Layout

- `creative-investigator.system-prompt.md`: the original prompt. **Read-only: never edit it.** Changes go into the copy under `prompts/`.
- `plugins/creative-investigator/agent/`: the Python agent on the Claude Agent SDK.
  - `src/creative_investigator/prompts/orchestrator.md`: the adapted system prompt; `deep-search.md`: the search subagent's prompt.
  - `concepts.txt`: the list `random_concepts` draws from.
- `plugins/creative-investigator/`: the shared plugin package with a portable `plugin.json`, Codex and Claude Code compatibility manifests, and `skills/investigate/SKILL.md`.
- `.claude-plugin/marketplace.json`: the marketplace both Claude and Codex read.
- `openspec/changes/`: the specs for the agent and for the Claude/Codex plugin.

## Install the plugin

See [README.md](README.md) for installation from GitHub, environment setup and troubleshooting. For local Claude Code development, run `claude --plugin-dir ./plugins/creative-investigator`. Use a clean source tree or a Git URL for marketplace install testing so the plugin cache receives only distributable files.

## Run

Needs `uv` and an Anthropic API key in `CREATIVE_INVESTIGATOR_API_KEY`. The agent hands it to its SDK as `ANTHROPIC_API_KEY` for the run only, so Claude Code and other apps never see it and keep using your subscription. `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` also work if already set. A run makes 10–20 billed subagent calls and takes many minutes.

```bash
uv run --locked --no-dev --project plugins/creative-investigator/agent creative-investigator "How can a city cut food waste?"
```

Flags: `--out DIR`, `--rounds N` (3), `--mode practical|balanced|speculative` (balanced), `--budget-usd X` (10), `--model` (claude-opus-5-5), `--search-model` (claude-sonnet-5-5), `--seed N`.

Output: `ledger.md` and `report.md` in `./investigations/<slug>-<time>/`. Standard output holds only the report path; progress goes to standard error. Exit status 0 on success, 1 on failure, 2 on bad arguments or a missing credential, 3 when the spend limit is reached. Report URLs that no search subagent returned are listed under "Unverified citations".

## Test

```bash
uv run --project plugins/creative-investigator/agent pytest
```

One billed end-to-end test is skipped unless `CI_LIVE=1` is set.

## Specs

```bash
openspec validate --all --strict
```
