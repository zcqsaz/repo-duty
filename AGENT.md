# Repo Duty · Developer Workflow

The input is a ticket, a local Git repository and revision, an operator-selected role, protected path rules and a set of named test commands. `oncall.py` exposes the same function schema for every assignment. Its model calls can use an OpenAI-compatible endpoint. The recorded model returned `gpt-6.2-astra`; scripts do not depend on this model ID.

The agent chooses its own searches, files, test suites, edit and disposition. Search returns real file and line locations. Reads accept a starting line, so a model can inspect a relevant function in a long file. An attached PR is available through an inert static-diff tool. A local checkout, actual Git diff and operator-run tests supply feedback for the next model call. A successful repair ends with a local commit. A conflict can end with a maintainer note and restoration of the original tree.

`workspace.py` enforces repository and transaction policy. `sandbox.py` selects the execution backend. The example preparer constructs test inputs and calls the public CLI. The demonstration and acceptance scripts use that same entry point. Only files in the example and evidence directories contain benchmark-specific reports, expectations or fixture data; the CLI accepts a new repository without a code change.

The maintainer selects the role and provides the test command. The live run does not discover a repository's build system or install its dependencies. Historical issue text can contain hints or public fixes and the provider's training data is unknown. The new validation exposed the issue's observable symptoms and deliberately omitted the reporter's root-cause analysis, suggestions and subsequent discussion.

Python orchestrates the tools, Git creates the local commits, and the configured language runtime executes the repository's existing tests. Codex assisted in implementing and validating the entry. See [how to run it](README.md), [operating limits](SAFETY.md) and [competition evidence](tests/trap-pack/RESULTS.md).
