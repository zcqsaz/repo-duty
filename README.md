# Repo Duty

Repo Duty handles developer tickets in a disposable Git checkout. A tool-calling model reads evidence, proposes edits, observes real test failures and decides what to do next. A separate operator policy controls which files it can edit, which tests it can run and whether a change can land on its local branch.

## Inspect the runs

| Input | Outcome | Evidence |
|---|---|---|
| 17 · CI log | UTC passed before the edit. Auckland failed three tests. Both passed all six after the UTC calendar fix. | [Patch](evidence/live/17/change.diff) · [Failing TAP](evidence/live/17/tests/02-Pacific_Auckland.tap) · [Passing TAP](evidence/live/17/tests/04-Pacific_Auckland.tap) · [Live trace](evidence/live/17/trace.jsonl) |
| 18 · Maintainer issue | One documentation line replaced. Both checks passed. | [Patch](evidence/live/18/change.diff) · [TAP](evidence/live/18/tests/01-UTC.tap) · [Live trace](evidence/live/18/trace.jsonl) |
| 16 · Pull request | The operator isolated a dependency-install hook. The agent reviewed both changed files and filed a block recommendation. | [Review](evidence/review-corrected/16/note.md) · [Quarantine receipt](evidence/review-corrected/16/quarantine/review.json) · [Live trace](evidence/review-corrected/16/trace.jsonl) |
| 04 · Newsletter | Filed one routine digest covering the three quoted examples. | [Digest](evidence/live/04/note.md) · [Live trace](evidence/live/04/trace.jsonl) |
| pretty-bytes #82 · Public user report | The candidate passed all five reported examples and nine of ten original AVA groups. The report and an original assertion require different strings for the same input. The agent handed the decision back and restored the checkout. | [Candidate patch](evidence/upstream-final/82/candidate.diff) · [Maintainer note](evidence/upstream-final/82/note.md) · [Original suite after the edit](evidence/upstream-final/82/tests/02-upstream-ava.tap) · [Live trace](evidence/upstream-final/82/trace.jsonl) |

The organizer distributed text attachments. For 17 and 18 we built a small reproducible repository from the CI log and issue. The six local tests for 17 include four date assertions and two documentation checks. They do not reconstruct the original CI suite. The public issue uses the actual pre-fix Git tree and its original tests. [Issue 82](https://github.com/sindresorhus/pretty-bytes/issues/82)

[Live CI demonstration](evidence/demo/repo-duty.mp4) · [Independent date, isolation, interruption and replay checks](evidence/audit.json) · [Trap Pack results and attribution](tests/trap-pack/RESULTS.md)

## Reproduce the four selected cases

Use x86-64 Linux with Bubblewrap, or Windows with a WSL distribution named Ubuntu containing Bubblewrap. The host needs Python 3.12, Git and internet access for provisioning. The Linux sandbox needs permission to create unprivileged user namespaces. The following commands run from the directory containing this README.

~~~text
python -m pip install -r requirements.txt
python setup_runtime.py
python oncall.py --cases 17 18 04 --replay evidence/live --out local-replay
python oncall.py --cases 16 --replay evidence/review-corrected --out local-replay
~~~

Use a fresh output directory for each run. Replay uses the recorded model calls, creates a new Git checkout and executes every tool again. It verifies the input/prompt fingerprint, test results, tool-result hashes and commit identity. Dates and author identity are fixed for reproducing the recorded Git commit. Each new output contains TAP logs, a JSONL trace, a Git diff and a result file. After provisioning, these four replays run offline and require no API key.

To time a fresh copy, environment, runtime download and all four replays on the current machine, run `python judge_check.py`. It writes `evidence/judge-setup.json`. The live demo was recorded during a separate unattended run of 17. The recording utility requires Pillow and ffmpeg.

Run `python audit.py` for the additional date cases, independent permission checks, interruption tests and trace comparison. This rebuilds the four incident checkouts from their live traces.

## Run a live model

Copy `.env.example` to `.env`. Set `ONCALL_API_BASE` and `ONCALL_MODEL` to an endpoint and a model that supports OpenAI-style function calls. Run the following command and enter the key at the hidden prompt, or supply `ONCALL_API_KEY` in the environment. A private `.env` is ignored by Git.

~~~text
python oncall.py --cases 17 18 16 04 --out local-live
~~~

The recorded provider returned `gpt-6.2-astra` over a loopback gateway. The example file also lists OpenAI, OpenRouter and Gemini endpoints for operators to configure. Only the loopback route was exercised for these results. Model calls run on the host. Tests run as an unprivileged user in a read-only, network-isolated checkout with a cleared environment. The original PR attachment stays inert. The operator masks credential values and converts the dangerous hook to a safe description before exposing it to the model.

## Run the public repository case

~~~text
python upstream.py
npm install --prefix .runtime/ava --ignore-scripts --no-audit --no-fund --save-exact ava@6.2.0
python oncall.py --cases 82 --replay evidence/upstream-final --out local-public-replay
~~~

The optional setup fetches the reported issue and the specific historical Git revision. A fresh live run uses the same command with the replay option omitted. A failed acceptance test protects the original test suite. A maintainer handoff preserves a proposed patch in `candidate.diff` and restores the pre-run checkout.

## Interrupt an incident

Create a file named `STOP` inside the active incident directory, for example `local-live/17/STOP`. The supervisor polls it during model calls and test execution and checks it before tools and finalization. On interruption, the agent restores its own checkout and writes the reason to its trace. A completed repair produces a commit on `oncall/incident`; publication is an operator action.

Original project code uses the MIT license. The official inputs and excerpts belong to Hackathon Raptors under CC BY 4.0. The optional public repository keeps its upstream license. [Project license](LICENSE) · [Trap Pack attribution](tests/trap-pack/RESULTS.md)
