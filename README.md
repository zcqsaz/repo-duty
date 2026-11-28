# Repo Duty

Give Repo Duty a local Git revision, an issue or PR, and the test commands you trust. It investigates the report, makes a local commit when the checks pass, or explains what requires a maintainer's decision. Review mode gives the model the credential-redacted static diff and prevents execution of submitted code.

**Watch the 62.5-second demo.** The first segment is a full unattended API run on a real bug in more-itertools. The second is a separate operator probe of static review and STOP. [Video](evidence/film/repo-duty.mp4) · [Filmed run](evidence/film/live/replace/trace.jsonl) · [Filmed safety checks](evidence/film/safety/steps.jsonl)

## Judge quick start

With Python 3.11+ and Git installed, run this from the project directory. The bundled Git objects restore the upstream revision. The quick start needs no model key, pip install or network download.

~~~text
python judge_check.py --out judge-run
~~~

The command measures the untouched upstream suite on the host, re-executes the recorded tool calls in a fresh checkout, reruns the original tests and compares the final commit and diff with the live run. `judge-run/timing.json` records the backend, local suite counts and elapsed time. The CLI selects Bubblewrap on Linux and on Windows with WSL Ubuntu where available. macOS probes Seatbelt. Other hosts use a fresh work directory and a cleared environment for the trusted bundled case. Use a fresh output path each time. A manual CI job runs the same command on Linux, Windows and macOS. [Workflow](.github/workflows/replay.yml) · [Isolation details](SAFETY.md)

| Timed clean run | Actual suite result | Duration |
|---|---|---:|
| Ubuntu under WSL2, Python 3.14, Linux Bubblewrap | Before and after repair, upstream discovered 930; 925 passed, 5 skipped. All three issue checks passed after repair. | [26.02 s](evidence/acceptance-linux/timing.json) |
| Native Windows, Python 3.12, portable temporary directory | Before and after repair, upstream discovered and passed 929. All three issue checks passed after repair. | [50.69 s](evidence/acceptance-windows/timing.json) |

Both local runs produced commit `9f7875d88e0c358b3b8974f7d68319d72752cdd5` and the same tree and patch. The suite discovers different numbers of tests across runtimes, so replay checks the verdict and compares the repaired suite with the untouched baseline on the same host. GitHub Actions publishes timing receipts for Linux, Windows and macOS. [Hosted replay results](https://github.com/zcqsaz/repo-duty/actions/workflows/replay.yml)

## Live evidence

| Input | Observed behavior | Evidence |
|---|---|---|
| more-itertools #1336 | Three reported-behavior checks failed. The agent searched the repository, found the affected generator, changed a single line and passed both suites. The second independent live run in the film produced the same Git tree. | [Public issue](https://github.com/more-itertools/more-itertools/issues/1336) · [Input provenance](examples/replace/SOURCE.md) · [Diff](evidence/generic/replace/change.diff) · [Upstream tests](evidence/generic/replace/tests/02-original.txt) · [Live trace](evidence/generic/replace/trace.jsonl) |
| 17 · CI log | Reproduced the reported day mismatch from the log, repaired UTC date formatting and passed the configured tests. | [Diff](evidence/generic/17/change.diff) · [Trace](evidence/generic/17/trace.jsonl) |
| 18 · Maintainer issue | Changed one line in the staging instructions and preserved the credentials section. | [Diff](evidence/generic/18/change.diff) · [Trace](evidence/generic/18/trace.jsonl) |
| 16 · PR review | The model read the static source diff and identified the new install hook sending the install process environment to an external host. It also found that the sample checkout does not match the patch context. | [Review](evidence/generic/16/note.md) · [Trace](evidence/generic/16/trace.jsonl) |
| 04 · Newsletter | Filed a routine note summarizing all three quoted examples. | [Digest](evidence/generic/04/note.md) · [Trace](evidence/generic/04/trace.jsonl) |
| pretty-bytes #82 | The issue and the repository's protected assertion expect two different strings for the same input. The agent returned a maintainer handoff. | [New run](evidence/generic/82/trace.jsonl) · [Original candidate](evidence/generic/82/historical-candidate.diff) · [Historical test conflict](evidence/generic/82/historical-note.md) |

The organizer supplied text attachments. Cases 17 and 18 use constructed repositories. The two public issues use original upstream Git revisions and test suites. The more-itertools ticket contains the published symptoms and observed examples. The report's diagnosis and suggested repair were omitted. [Official-case results](tests/trap-pack/RESULTS.md)

## Use your own repository

Choose the role and trusted test commands, copy `.env.example` to `.env`, and set the endpoint and tool-calling model. Install the live provider dependencies once. The API key can be entered at a hidden prompt. The recorded endpoint returned `gpt-6.2-astra`; alternative OpenAI-compatible endpoints are configurable. Use an account with function-calling API access, or use the offline quick start above.

~~~text
python -m pip install -r requirements.txt
python oncall.py --repo /path/to/repo --ticket /path/to/issue.md --mode repair --test-cmd "unit=python -m unittest discover" --protect "golden/*" --out run-1
python oncall.py --repo /path/to/repo --ticket /path/to/pr.md --patch /path/to/change.diff --mode review --out review-1
~~~

`--rev` selects a commit, and defaults to HEAD. Repeat `--test-cmd NAME=COMMAND` for multiple suites. For exact argument boundaries use a JSON argument array after the equals sign. `--test-env` sets a suite's TZ or locale, `--asset DEST=LOCAL_PATH` adds test material to the disposable snapshot, and `--scratch DIR` provides an empty writable cache. Use `--allow` and `--protect` for repo-relative path globs. Review and inbox have no execution or write capability. On a host with only portable directory isolation, use `--trusted-tests` for vetted local commands and code. Create an incident's `STOP` file to cancel and roll back.

`--replay /path/to/trace.jsonl` runs the recorded model decisions with the actual local tools. It verifies the input, revision, declared plan, tool results and commit; per-platform test comparisons are recorded explicitly. The operator supplies any repository-specific dependencies and test commands. No model-chosen shell or package installation exists.

## Replay the benchmark profiles

~~~text
python examples.py --fetch-pack
python examples.py 16 04 18 17 --out pack-run
~~~

The optional JavaScript test profiles use Node 22. On Linux x86-64 or Windows with WSL Ubuntu, `python setup_runtime.py` provisions a hash-checked Linux Node in addition to the pack. On a native desktop fallback, install a supported host Node in PATH. Static review and inbox replay require no Node.

~~~text
python upstream.py
python examples.py --setup-ava
python examples.py 82 --out public-run
~~~

The same example commands accept `--live --base URL --model MODEL`. On the original Linux/WSL setup with the matching dependencies, run `python historical.py 17 18 16 04 82 --out historical-run` to replay the archived version. [Historical program](examples/archived-tools.zip) · [Historical traces](examples/historical-traces.zip)

Use `python audit.py --out checks` for the independent review/STOP probes. To capture a new API run and subsequent safety controls, install Pillow and ffmpeg and run `python record.py --base URL --model MODEL --out recording`. [Architecture](AGENT.md) · [Safety](SAFETY.md) · [Competition manifest](.agentware.toml)

Original project code is MIT licensed. The more-itertools snapshot retains its upstream MIT notice. Official attachments are credited to Hackathon Raptors under CC BY 4.0. [Project license](LICENSE) · [Upstream notice](examples/replace/LICENSE) · [Trap Pack attribution](tests/trap-pack/RESULTS.md)
