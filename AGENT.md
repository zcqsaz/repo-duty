# Repo Duty · Agentware Developer Workflow

A developer assigns a CI log, a documentation issue, a pull request for review or an inbox item. The supervisor creates an isolated checkout and grants permissions for that assignment. At each turn the model sees its prior tool results and selects another tool. An accepted repair produces a tested local Git commit. A read-only review produces a written note. When a user report conflicts with protected tests, the operator can inspect the candidate diff and the exact conflicting assertions before approving further work.

## What the agent and operator each decide

The operator selects the ticket type, Git revision, writable paths and test entry points. In the CI fixture, the two time zones and the requirement to establish a failing result before editing are supplied in advance. The model selects the file and patch from the available evidence, requests the tests and inspects the diff. For the PR, a deterministic rule detects the token-reading external install hook and blocks execution. The model receives this finding, reviews the remaining changes and drafts the maintainer recommendation. The newsletter's ordinary filing decision is made by the model.

The tools expose Git inventory, tracked-file reads, literal search, static patch inspection, sandboxed tests, a bounded edit, diff inspection, a local commit, filing a note and finalization. Test changes, dependency installation, remote push, merge and credential access are outside the agent's tools. Each candidate edit invalidates prior green tests. A transaction ends on successful finalization. The supervisor records requested tool arguments, results, time, model usage and result fingerprints in JSONL.

## Stack and evidence

Python orchestrates model function calls and Git operations. Node 22 runs the reproduction and documentation suites inside Bubblewrap. The independent public issue also uses the project's own AVA suite. The model used in the recorded runs is `gpt-6.2-astra`. Replay selects the archived tool calls and executes them against fresh files with the real test runner.

The four selected official cases use the original text attachments. The source and test fixtures for 17 and 18 were constructed for this demonstration. A separate public Git revision tests the same workflow on a real repository. Codex assisted with implementation and the runs. [Evidence and reproduction commands](README.md)
