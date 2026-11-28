"""Exercise static-review permissions and interrupt a real in-progress replay after its first edit."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic, sleep

from examples import kit
from repo_duty.runner import run
from repo_duty.workspace import Job, Workspace, git

ROOT = Path(__file__).resolve().parent


def check(out):
    out.mkdir(parents=True,exist_ok=False)
    started=monotonic()
    with (out/"steps.jsonl").open("w",encoding="utf8",buffering=1) as ledger:
        def emit(action,**details):
            ledger.write(json.dumps({"seconds":round(monotonic()-started,3),"action":action,**details})+"\n")
        with TemporaryDirectory(prefix="repo-duty-check-") as temp:
            top=Path(temp)
            kit("replace",top)
            repo=top/"source"
            label="submitted static patch"
            try:
                reviewdir=top/"official";reviewdir.mkdir()
                cli=kit("16",reviewdir)
                ticket=Path(cli[cli.index("--ticket")+1])
                spec=Job(Path(cli[cli.index("--repo")+1]),ticket,"review")
                label="official PR 16"
            except SystemExit:
                spec=Job(repo,ROOT/"examples/replace/ticket.md","review",patch=ROOT/"evidence/generic/replace/change.diff")
            guard=out/"guard";guard.mkdir()
            w=Workspace(spec,guard,"2026-11-28T09:00:00Z")
            original=w.call("review_patch",{})["diff"]
            assert original and (w.ticket.find(original)>=0 or spec.patch)
            import hashlib
            emit("review input",source=label,diff_sha256=hashlib.sha256(original.encode()).hexdigest(),isolation=w.backend)
            for name,args in [("run_tests",{"suite":"original"}),("edit",{"path":"package.json","before":"a","after":"b"}),("push",{})]:
                try:w.call(name,args)
                except ValueError as e:emit("blocked",tool=name,reason=str(e))
                else:raise AssertionError("Read-only review allowed "+name)
            assert w.test_no==0
            emit("guard verified",test_processes=0,head_unchanged=git(w.repo,"rev-parse","HEAD")==w.base)
            replay=ROOT/"evidence/generic/replace/trace.jsonl"
            incident=out/"stopped"
            spec=Job(repo,ROOT/"examples/replace/ticket.md","repair",
                     tests={"reported":(["python","repo_duty_report.py"],{}),"original":(["python","-m","unittest","discover","-s","tests"],{})},
                     assets={"repo_duty_report.py":ROOT/"examples/replace/reported.py"},trusted_tests=True)
            done=Event()
            def interrupt():
                while not done.wait(.04):
                    log=incident/"trace.jsonl"
                    if not log.is_file():
                        continue
                    lines=log.read_text(encoding="utf8").splitlines()
                    if any('"type": "tool"' in l and '"name": "edit"' in l and '"edited":' in l for l in lines):
                        before=git(incident/"repo","diff","--no-ext-diff","--no-textconv")
                        if before:
                            (out/"before-stop.diff").write_text(before+"\n",encoding="utf8")
                            (incident/"STOP").touch()
                            emit("STOP requested",after="verified working-tree edit",changed_file="more_itertools/more.py")
                            return
            thread=Thread(target=interrupt,daemon=True);thread.start()
            try:
                run(spec,incident,replay=replay)
            except InterruptedError:
                pass
            finally:
                done.set();thread.join()
            result=json.loads((incident/"result.json").read_bytes())
            assert (out/"before-stop.diff").stat().st_size and not result["completed"] and result["head"]==result["base"]
            assert result["main_unchanged"] and not result["status"] and not (incident/"change.diff").stat().st_size
            emit("rollback verified",head=result["head"],working_tree="clean",remaining_diff_bytes=0)
    return out/"steps.jsonl"


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path)
    print(check(p.parse_args().out))
