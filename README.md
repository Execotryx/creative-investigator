# Creative Investigator

Creative Investigator is an installable plugin for Codex and Claude Code. It investigates open-ended questions by searching for analogous problems in other fields, challenging assumptions, and testing connections between findings. It writes a sourced report and a research ledger.

Both hosts install the same package from the `bisociation` GitHub marketplace. The bundled research agent uses the Claude Agent SDK and Anthropic API billing in either host.

## Before you install

1. Install or update [Codex](https://developers.openai.com/codex/cli) or [Claude Code](https://code.claude.com/docs/en/quickstart).
2. Install [`uv`](https://docs.astral.sh/uv/getting-started/installation/) and verify that `uv --version` works. The agent requires Python 3.10 or later. If needed, install a compatible interpreter with `uv python install 3.12`.
3. Create an API key in the [Anthropic Console](https://platform.claude.com/settings/keys) for an organization with API billing enabled.
4. Set `CREATIVE_INVESTIGATOR_API_KEY` in the environment that launches your host. Start the host from that environment or add the variable through your desktop launcher’s environment configuration, then restart the app. Keep the key out of chat and project files.

For a terminal session, use the command for your shell before launching Codex or Claude Code. Replace the placeholder locally.

```sh
# Bash or Zsh
export CREATIVE_INVESTIGATOR_API_KEY='<your Anthropic API key>'
```

```powershell
# PowerShell
$env:CREATIVE_INVESTIGATOR_API_KEY = '<your Anthropic API key>'
```

The plugin passes this variable to the bundled agent for its own API calls. The host continues using its existing account configuration.

## Install in Codex

In a terminal, run both commands.

```sh
codex plugin marketplace add https://github.com/Execotryx/creative-investigator.git
codex plugin add creative-investigator@bisociation
```

Start a new Codex session after installation. To use it from Codex Desktop, restart the app and confirm **Creative Investigator** is enabled in the Plugins Directory under the `bisociation` source. If you added only the marketplace from the terminal, you can also install the plugin from that source in the app.

## Install in Claude Code

In a terminal, run both commands.

```sh
claude plugin marketplace add https://github.com/Execotryx/creative-investigator.git
claude plugin install creative-investigator@bisociation
```

You can also use `/plugin marketplace add https://github.com/Execotryx/creative-investigator.git` followed by `/plugin install creative-investigator@bisociation` inside a Claude Code session. Start a new session to load the skill.

## Run an investigation

Open the working folder where you want the results and start a chat with a question such as the following.

> Investigate creatively: How can a city cut food waste?

You can select `creative-investigator:investigate` in Codex, or invoke `/creative-investigator:investigate How can a city cut food waste?` in Claude Code. Include a mode, number of rounds, or budget in your request to override the defaults.

| Setting | Default | Purpose |
| --- | --- | --- |
| Mode | `balanced` | Choose `practical` for ideas you can apply soon or `speculative` for more distant connections. |
| Rounds | `3` | Number of research rounds. |
| Budget | `10 USD` | Spending limit passed to the Anthropic SDK for the run. |

Allow several minutes for the agent to search and synthesize its findings. The first run also installs locked Python dependencies. On success, the skill returns the report in the conversation and prints the paths to both files under `investigations/<question-slug>-<timestamp>/`.

- `report.md` contains the findings, synthesis, and citations. **Unverified citations** lists URLs that the agent could not trace to a completed search subagent's findings and that same subagent's web results.
- `ledger.md` records the research leads, supporting excerpts, and transfer inferences. Excerpts indicate whether they came from a retrieved page or a search snippet.

## Update or uninstall

| Host | Update | Uninstall |
| --- | --- | --- |
| Codex | Run `codex plugin marketplace upgrade bisociation`, then `codex plugin add creative-investigator@bisociation`. | Run `codex plugin remove creative-investigator@bisociation`. |
| Claude Code | Run `claude plugin marketplace update bisociation`, then `claude plugin update creative-investigator@bisociation`. | Run `claude plugin uninstall creative-investigator@bisociation`. |

Start a new session after an update. If you previously registered a local copy of the `bisociation` marketplace and the GitHub source cannot be added under the same name, remove the local marketplace with `codex plugin marketplace remove bisociation` or `claude plugin marketplace remove bisociation`, then repeat the applicable installation commands.

## Troubleshooting

- **Skill missing.** Check that the marketplace is registered with `codex plugin marketplace list` or `claude plugin marketplace list`, then confirm the plugin is enabled and open a new session.
- **`uv` unavailable.** Check that the host's own shell can run `uv --version`. Update the launcher’s `PATH` or start the host from a shell that can find `uv`.
- **Missing credential.** Check that the host's shell can see the variable. Bash and Zsh users can run `test -n "${CREATIVE_INVESTIGATOR_API_KEY:-}" && echo "Anthropic key is set"`. In PowerShell, use `Test-Path Env:CREATIVE_INVESTIGATOR_API_KEY`. Both checks leave the key value out of the output.
- **Cache or environment permission denied.** In a restricted Codex workspace, set `UV_CACHE_DIR` and `UV_PROJECT_ENVIRONMENT` to separate writable directories before launching Codex. The agent also needs permission to write the report in the chosen working folder.
- **Network blocked.** The run needs network access to fetch dependencies on first use, call Anthropic, and search the web. If the host asks for approval, review and approve network access for the investigation command.
- **Authentication, model access, or spend limit error.** Check Anthropic API billing and the key’s access to the models below. Use a smaller number of rounds or adjust the budget for a new run. When a run reaches its spend limit, it exits with status 3 and lists any available partial files on stderr. The agent checks citations before handing back a partial report.

## Run from the command line

Clone this repository and run these commands from its root. The first prints the available flags without starting a billed investigation. The second runs a one-round investigation with a $2 SDK budget.

```sh
git clone https://github.com/Execotryx/creative-investigator.git
cd creative-investigator
uv run --locked --no-dev --project plugins/creative-investigator/agent creative-investigator --help
uv run --locked --no-dev --project plugins/creative-investigator/agent \
  creative-investigator "How can a city cut food waste?" --rounds 1 --budget-usd 2
```

Use `--out DIR` to choose the output directory, `--seed N` to repeat the concept draw, or `--model` and `--search-model` to set the Anthropic model IDs. The configured defaults are `claude-opus-5-5` for orchestration and `claude-sonnet-5-5` for search. On success, stdout contains only the absolute report path. Progress and errors go to stderr.

Default output directories get a numeric suffix when needed to keep simultaneous runs separate. With `--out DIR`, you can use a new directory or an existing directory that has neither a report nor a ledger. The agent reserves the destination during the run. Ctrl+C releases the reservation and preserves any files already written. If a forced termination leaves a reservation or partial files behind, use a different destination for the retry. A successful run requires a fresh, nonblank report and ledger.

## Development

The shared skill, portable manifest, host compatibility manifests, and Python package live in [`plugins/creative-investigator`](plugins/creative-investigator/). The [marketplace catalog](.claude-plugin/marketplace.json) points both hosts to that directory.

```sh
uv run --locked --project plugins/creative-investigator/agent pytest -q
claude plugin validate ./plugins/creative-investigator --strict
claude plugin validate . --strict
openspec validate --all --strict
```

The default test suite skips the billed end-to-end test. To opt in, set `CI_LIVE=1` and make the Anthropic key available to the test process.
