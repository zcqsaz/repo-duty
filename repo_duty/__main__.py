"""Command-line entry point for maintainers."""
import argparse
import json
from pathlib import Path

from .runner import add_run_arguments, run_from_args


def inspect_incident(path):
    trace = path / "trace.jsonl"
    if not trace.is_file():
        raise ValueError(f"No Repo Duty trace in {path}")

    lines = []
    disposition = "no final result recorded"
    with trace.open("rb") as stream:
        for line in stream:
            if not line.endswith(b"\n"):
                break  # The supervisor may still be writing this event.
            event = json.loads(line)
            if event["type"] == "trigger":
                lines.append(f"{event['assignment']} / {event['mode']} / {event['file']}")
            elif event["type"] == "tool" and event["name"] == "run_tests":
                test = event["result"]
                if "exit" in test:
                    verdict = "PASS" if test["exit"] == 0 else "FAIL"
                    lines.append(f"{verdict}  {test['suite']}  {test['artifact']}")
            elif event["type"] == "result":
                disposition = event["disposition"]
                lines.append(f"{event['tools']} tool calls in {event['elapsed_s']} s")
                if disposition == "committed":
                    lines.append(f"Commit  {event['head']}")

    for name in ("change.diff", "candidate.diff", "note.md"):
        artifact = path / name
        if artifact.is_file() and artifact.stat().st_size:
            lines.append(str(artifact))
    if disposition == "no final result recorded" and (path / "STOP").exists():
        disposition = "stop requested, awaiting final result"
    return "\n".join([disposition, *lines])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="repo-duty", description="Operate on a disposable checkout of a local Git repository.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Investigate a ticket or replay a recorded run")
    add_run_arguments(run)
    status = commands.add_parser("status", help="Show the outcome, test history and files to review")
    status.add_argument("incident", type=Path, help="The directory supplied to --out")
    args = parser.parse_args(argv)
    if args.command == "run":
        run_from_args(run, args)
    else:
        try:
            print(inspect_incident(args.incident))
        except (OSError, ValueError) as exc:
            status.error(str(exc))


if __name__ == "__main__":
    main()
