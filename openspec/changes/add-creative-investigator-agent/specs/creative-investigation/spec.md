# Spec Delta

## Purpose

Runs one creative investigation of a user's question, using search subagents for every fact, and produces a sourced report with a ledger of the leads it followed.

## ADDED Requirements

### Requirement: Command-line inputs
The investigator SHALL take the question as its one positional argument and SHALL accept optional flags for the output directory, the number of rounds, the mode (`practical`, `balanced` or `speculative`), the spend limit in US dollars, the orchestrating model and the search model.

#### Scenario: Defaults apply when only a question is given
- **WHEN** the investigator runs with only a question
- **THEN** it runs 3 rounds in `balanced` mode with a 10 USD limit, orchestrates with `claude-opus-5-5` and searches with `claude-sonnet-5-5`

#### Scenario: Invalid flag value
- **WHEN** the mode is not one of `practical`, `balanced` or `speculative`, or the round count is below 1
- **THEN** the investigator exits with a non-zero status and a usage message, and makes no model call

### Requirement: Credential check before running
The investigator SHALL confirm an Anthropic credential is available before making any model call, and SHALL stop with a message naming what to set when none is found. Its own variable, `CREATIVE_INVESTIGATOR_API_KEY`, SHALL reach only the agent's model calls, so other apps that read `ANTHROPIC_API_KEY` are unaffected.

#### Scenario: No credential
- **WHEN** none of `CREATIVE_INVESTIGATOR_API_KEY`, `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` is set
- **THEN** the investigator exits with a non-zero status, names `CREATIVE_INVESTIGATOR_API_KEY` in its message, and makes no model call

#### Scenario: Own key set
- **WHEN** `CREATIVE_INVESTIGATOR_API_KEY` is set
- **THEN** the run's model calls use that key, and the investigator's own environment is not changed

### Requirement: Output files
A successful run SHALL leave `ledger.md` and `report.md` in the output directory and SHALL print the absolute path of `report.md` as the only line on standard output. Progress messages SHALL go to standard error.

#### Scenario: Successful run
- **WHEN** a run completes
- **THEN** the output directory holds `ledger.md` and `report.md`, standard output holds exactly the path to `report.md`, and the exit status is 0

#### Scenario: Default output directory
- **WHEN** no output directory is given
- **THEN** the investigator writes to a new directory under `./investigations/` named after the question and the start time

### Requirement: Facts come only from search subagents
The orchestrating agent SHALL NOT be able to search or fetch the web. Searches SHALL run only in `deep-search` subagents, which SHALL have web search and web fetch and no other tools.

#### Scenario: Orchestrator tool set
- **WHEN** a run starts
- **THEN** the orchestrator can delegate to subagents, read and write files in the output directory, and call the random-concepts tool, and any web search or fetch it attempts is refused

#### Scenario: Subagent tool set
- **WHEN** the orchestrator delegates a probe
- **THEN** the subagent that runs it can search and fetch web pages, and cannot delegate further, run shell commands or write files

### Requirement: Random concepts tool
The orchestrator SHALL have a tool that returns a requested number of concepts drawn at random from a bundled list that spans unrelated domains, so outside concepts do not come only from the model.

#### Scenario: Concepts requested
- **WHEN** the orchestrator asks for 5 concepts
- **THEN** the tool returns 5 distinct entries from the bundled list

#### Scenario: Reproducible draws
- **WHEN** two runs set the same random seed
- **THEN** the tool returns the same concepts in the same order for the same sequence of requests

### Requirement: Unverified citation check
After the run, the investigator SHALL compare every URL in `report.md` with the URLs that search subagents returned during the run. URLs no subagent returned SHALL be listed in a section titled `Unverified citations` at the end of the report and in a warning on standard error.

#### Scenario: Report cites a URL no subagent returned
- **WHEN** `report.md` contains a URL that appears in no subagent result
- **THEN** the report ends with an `Unverified citations` section listing that URL, and a warning naming it goes to standard error

#### Scenario: All citations sourced
- **WHEN** every URL in `report.md` appears in some subagent result
- **THEN** the report has no `Unverified citations` section and no warning is printed

### Requirement: Run limits
A run SHALL stop at the spend limit, SHALL not let subagents start subagents, SHALL run at most 6 subagents at a time, and SHALL wait for every subagent to report before the orchestrator's turn can end.

#### Scenario: Spend limit reached
- **WHEN** a run's spend reaches the limit before it finishes
- **THEN** the investigator stops, keeps whatever `ledger.md` and `report.md` exist, reports that the limit was reached on standard error, and exits with a non-zero status

### Requirement: Isolation from the user's settings
A run SHALL NOT load the user's or the project's agent settings, instruction files or skills.

#### Scenario: Project has its own instruction file
- **WHEN** the investigator runs in a directory that contains a `CLAUDE.md`
- **THEN** that file's content does not reach the orchestrator or the subagents

### Requirement: Failure reporting
When a run ends with an error, the investigator SHALL print the error on standard error and exit with a non-zero status, and SHALL NOT print a report path on standard output.

#### Scenario: Model error ends the run
- **WHEN** the run ends with an error result
- **THEN** standard output is empty, the error is on standard error, and the exit status is non-zero
