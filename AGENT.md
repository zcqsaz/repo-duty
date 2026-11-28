# How Repo Duty handles a ticket

A maintainer supplies a local Git revision, a ticket and a role. For repairs, the maintainer also names the test commands. The runner creates an incident branch in a disposable checkout. Each turn sends the model the results of its previous tool calls.

In the more-itertools run, the agent saw the observable symptoms and the examples from the issue. It ran the reproducer, searched the repository, read the sliding-window implementation, edited it and checked the diff. It ran both test suites before committing. Two independent live runs produced the same tree. The provider may have encountered this public issue during training. [Input and provenance](examples/replace/SOURCE.md) · [First live run](evidence/generic/replace/trace.jsonl) · [Filmed run](evidence/film/live/replace/trace.jsonl)

The same tools can lead to a different outcome. In pretty-bytes #82, the agent reproduced the reported behavior and found an upstream assertion that required a different answer for the same input. It recorded the conflict for a maintainer. [Decision](evidence/generic/82/note.md)

## Implementation

- [Runner](repo_duty/runner.py) defines the tool schema, sends function calls to the configured provider and writes the JSONL trace. Offline replay substitutes recorded decisions and executes each tool locally.
- [Workspace](repo_duty/workspace.py) owns the incident checkout. It enforces the assigned role, tracks test results across edits, and commits or rolls back changes.
- [Test runner](repo_duty/sandbox.py) runs the operator's approved commands in a fresh snapshot. The selected backend is recorded in the trace.
- [CLI](repo_duty/__main__.py) starts a run or reads the outcome and test history from an incident directory.

The live recordings used `gpt-6.2-astra` through an OpenAI-compatible endpoint. The model chooses searches, reads, edits and the final disposition. The maintainer supplies dependencies and approves the test plan up front. The Git and test tools also run in offline replay, which makes zero API calls. Codex assisted with project implementation and validation. [Run instructions](README.md) · [Operating limits](SAFETY.md) · [Trap Pack results](tests/trap-pack/RESULTS.md)
