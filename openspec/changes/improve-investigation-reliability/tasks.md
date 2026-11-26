## 1. Reproduce and fix independently

- [x] Add offline fixtures for an empty search with a URL in the query, successful and failed fetches, a source seen by a search agent but omitted from its returned findings, and a returned finding with a source passage. Verify the current false positive before replacing the input-accepting test.
- [x] Fix budget parsing in `cli.py`. Verify `nan`, `inf`, overflow, zero, and negatives return usage status 2 before any SDK call. Verify a positive fractional limit reaches the options unchanged.
- [x] Add output regressions for a missing ledger, blank files, pre-existing outputs, simultaneous identical default questions, and competing explicit destinations. Implement exclusive reservation, interruption handling, and final validation. Verify unrelated files are preserved.

## 2. Connect findings to sources

- [x] Implement the evidence rules in the design against the pinned SDK. Replay interleaved subagent events and check that records stay associated with their probes.
- [x] Use the ledger to link claims, excerpts, source URLs and transfer inferences. Test valid Markdown links with parentheses, unknown URLs, repeated finalization and a partial report on status 3.
- [x] Run the locked offline suite and a mocked CLI-to-report run. Check status, stdout, stderr, both output files, and warnings. Exercise an evidence-poor run that legitimately concludes the search found too little.

## 3. Evaluate research quality

Deferred at the user's request.

- [ ] Build the matched-budget question set, scoring sheet and direct-search baseline described in the design. Record the allowed total spend before running an opt-in live comparison.
- [ ] Replace the live smoke test's mandatory random-draw assertion with an assertion covering either permitted source of outside concepts. Keep deterministic draw coverage in the unit tests.
- [ ] Compare the released method and the candidate mode guidance. Record reviewer scores, disagreements, actual costs and examples of failed transfers. Use those results to decide whether to change the adapted prompt.

## 4. Verify delivery

- [x] Update the shared skill and README for output ownership and partial-report handling.
- [x] Exercise install, discovery, success and failure handoff in both Codex and Claude Code.
- [x] Run strict OpenSpec validation and the offline suite.
- [ ] For live acceptance, use an explicitly capped run and inspect the report and ledger received by each host. Requires an Anthropic API credential in the host command environment.

The installed-package smoke tests covered exit 0, audited partial output at exit 3, and missing credentials at exit 2 in both hosts. They used a mocked SDK. The 38 offline tests used fixtures for the web responses and subagent handoffs.
