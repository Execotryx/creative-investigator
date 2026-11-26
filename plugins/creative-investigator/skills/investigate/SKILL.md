---
name: investigate
description: Run a creative, sourced investigation of a question with the creative-investigator agent. Use when the user asks to investigate a question creatively, look for non-obvious or cross-domain ideas, find what other fields do about a problem, or do bisociation or trisociation research. The agent searches the web through subagents and returns a report built only from what they found.
---

# Investigate a question with the creative-investigator agent

The agent does the research. Your job is to start it, wait for it, and hand its report to the user. Do this even when the question looks simple enough to answer yourself: the point of the agent is that every fact in its report comes from a search it ran, and an answer you write yourself loses that.

## 1. Build the command

The agent is in the `agent` folder two levels above this skill's base directory (the folder holding this file), so `<skill dir>/../../agent`. Use that absolute path as `<agent dir>`.

```bash
uv run --locked --no-dev --project "<agent dir>" creative-investigator "<question>" [--mode practical|balanced|speculative] [--rounds N] [--budget-usd X]
```

- Pass the user's question as written.
- `--mode`: `practical` when they want ideas they can apply soon, `speculative` when they want far-out ideas, otherwise leave the default (`balanced`).
- Leave `--rounds` (3) and `--budget-usd` (10) at their defaults unless the user names a number.
- Run it from the user's working directory. The agent reserves a new output directory under `./investigations/` for each run and may add a suffix on collision. Use the path printed by the agent.

Tell the user, in one line, that the investigation has started, that it uses their Anthropic API key with the selected budget, and that it takes many minutes.

## 2. Run it and wait

- Start the command in the background if you can run commands in the background, otherwise with the longest timeout you have. A run takes 5 to 30 minutes. Do not poll it in a loop; wait for it to finish.
- It needs network access. If a sandbox blocks the network, ask the user to approve running the command with network access. Do not retry inside the sandbox and do not work around it.
- If `uv` reports a filesystem permission error in its cache or virtual environment, tell the user which path was denied. `UV_CACHE_DIR` and `UV_PROJECT_ENVIRONMENT` can point to separate directories that the host permits the command to write to.

## 3. Read the result

The exit status says what happened:

- **0**: standard output is the path to `report.md`. Read that file. Its folder also holds the current run's `ledger.md`.
- **2**: bad arguments or no Anthropic credential. Show the user the error. If it is the credential, explain how to set `CREATIVE_INVESTIGATOR_API_KEY` in the environment that launches the host and restart the host. Use the startup configuration for the user's shell or desktop app. Do not suggest `ANTHROPIC_API_KEY` in a shell profile instead: the apps themselves would pick it up and switch to API billing. Never ask the user to paste the key into the conversation.
- **3**: the spend limit was reached. Report that outcome. If stderr names a `partial report:` path, read and present that report as partial, including its citation warnings. Include the `partial ledger:` path if present.
- **127**, or `uv` not found: tell the user to install `uv` (https://docs.astral.sh/uv/).
- **Any other status**: the run failed. Show the error lines from standard error.

## 4. Hand back the report

Give the user the report as it is written, including any "Unverified citations" section at the end, and the absolute paths of `report.md` and `ledger.md`. The ledger path uses the same directory as the report. You may shorten it if the user asks, but add no facts, links or conclusions of your own.

For other failures, relay the agent's diagnostic. If the output directory is already reserved or contains previous results, explain that a retry needs a fresh destination. Do not answer the question from your own knowledge or with your own searches instead.
