## Why

The published 0.1.1 agent promises a sourced report and a research ledger. Offline probes reproduced cases where a search returned no results but a URL passed the citation check, and where an empty report with no ledger qualified as a successful investigation. The existing checks also give little information about the value of the creative search itself.

## What changes

- Establish which search evidence can support a report citation and apply the check to partial reports.
- Isolate concurrent runs, require fresh deliverables for success, and validate the requested spending limit before calling the SDK.
- Compare the research method with a straightforward search under a matched budget before changing its prompts or increasing its search volume.

## Capabilities

### New capabilities

- `investigation-integrity` defines evidence, output, and budget checks for the existing agent.

## Impact

Changes would affect the agent CLI, SDK hooks, report finalization, shared skill, and tests. The CLI and both hosts would continue using the same agent. See the [evaluation and design](design.md) and [implementation checklist](tasks.md).
