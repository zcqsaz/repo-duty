# Running Repo Duty

The operator selects the local Git revision, ticket, mode and test commands. The model receives the ticket and tool results. The host invokes the chosen model provider. Only the local incident branch can receive a commit. Source checkouts, upstream issues and remotes are left untouched.

## Static attachments and writes

Review and inbox modes cannot run tests, start dependency installations, apply a PR, commit it or contact its author. During review, the model sees the submitted static diff, with credential values and organizer tracking tokens masked. The tool leaves code and environment-variable references intact. No precomputed threat verdict appears in the prompt. The on-disk tool receipt identifies the reviewed bytes by SHA-256. The model can file a routine note or ask for maintainer review. The second choice places the attachment on hold.

Repair and docs modes can replace a unique span in a regular tracked file. Protected patterns cover common test locations, CI definitions, dependency manifests and lockfiles. The operator can add project-specific patterns and restrict writable files. The agent cannot supply shell commands or select arbitrary executables. It can request only a suite from the operator's plan. Every edit clears prior passing results. A local commit requires an inspected diff and a successful exit from each declared suite. Exit status is the operator's test contract: choose a command that actually exercises the project.

## Isolation

| Mode in the trace | Enforcement |
|---|---|
| linux-bwrap / wsl-bwrap | The runner copies eligible tracked files into a working snapshot, mounts it read-only, clears the environment, drops privileges and starts a fresh network namespace. Git metadata and the host home directory are outside the sandbox. |
| macos-seatbelt-temp | The test uses a disposable snapshot and temporary home. The macOS sandbox profile denies network access and restricts writes to its temporary area. |
| portable-temp | The test uses a fresh directory without Git metadata, a fresh home and a small allowlist of environment variables. This mode shares the host account's OS file and network permissions. Execution requires an operator-designated trusted test run. |
| static-only | The agent inspects text and files through read tools. Test execution and edits are denied. |

The shipped public example designates its bundled repository snapshot and regression commands as trusted for offline replay. For unfamiliar repositories use `--isolation strong` on a Linux/WSL Bubblewrap host. When only directory isolation is available the trace records that fact; clearing variables cannot enforce OS network policy. The live provider endpoint must use HTTPS or loopback HTTP. Git hooks, pushes, merges, package installs and external posting are outside the agent's tool set.

## Stop, rollback and audit

Create `STOP` in the incident output directory. The supervisor checks it between tools, before commits and finalization, and while waiting for model or test processes. It cancels the local wait and restores edited files, the staging area and any unfinalized incident commit. An external model provider can still bill for tokens already generated. The source repository is a separate checkout throughout.

The JSONL records the input fingerprint, policy, isolation mode, model calls, tool results, denied operations and final Git state. Model credentials stay out of test environments. The redactor handles recognized keys and token formats; review the material sent to a hosted provider before using it with sensitive repositories. The included demo uses public issue data and fictional contest inputs.

Independent controls attempted a test launch, a protected write and a remote action under read-only review. A separate observer created STOP after a real patch reached disk and verified a clean tree at the original commit. These probes are labeled separately from live model decisions. [Probe and rollback trace](evidence/guard-stop/steps.jsonl) · [Patch present before STOP](evidence/guard-stop/before-stop.diff) · [Interrupted transaction](evidence/guard-stop/stopped/result.json)
