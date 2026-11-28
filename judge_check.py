"""Rebuild in a fresh directory using Git and the standard library. Run all upstream tests."""
import argparse
import json
import platform
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT=Path(__file__).resolve().parent


def check(out, backend):
    start=monotonic()
    out.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory(prefix="repo-duty-clean-") as name:
        clean=Path(name)
        for src in ["examples.py","fixtures.py","sandbox.py","workspace.py","oncall.py",
                    "examples/replace/base.pack","examples/replace/ticket.md","examples/replace/reported.py",
                    "evidence/generic/replace/trace.jsonl"]:
            target=clean/src;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/src,target)
        subprocess.run([sys.executable,"-S","examples.py","replace","--isolation",backend,"--out",str(out.resolve())],cwd=clean,check=True)
    incident=out/"replace"
    summary=json.loads((incident/"result.json").read_bytes())
    oracle=json.loads((ROOT/"evidence/generic/replace/result.json").read_bytes())
    assert summary["completed"] and summary["head"]==oracle["head"] and summary["tree"]==oracle["tree"]
    assert not summary["status"] and (incident/"change.diff").read_bytes()==(ROOT/"evidence/generic/replace/change.diff").read_bytes()
    events=[json.loads(s) for s in (incident/"trace.jsonl").read_text(encoding="utf8").splitlines()]
    suites=[x for x in events if x["type"]=="test_comparison"]
    assert len(suites)==3 and all(x["matched"] for x in suites)
    receipt={"seconds":round(monotonic()-start,2),"host":platform.platform(),"python":platform.python_version(),
             "git":subprocess.check_output(["git","--version"],text=True).strip(),"isolation":summary["isolation"],
             "model_calls":0,"network_downloads":0,"head":summary["head"],"test_comparisons":suites}
    (out/"timing.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(json.dumps(receipt),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    p.add_argument("--isolation",choices=["auto","strong","portable"],default="auto")
    a=p.parse_args();check(a.out,a.isolation)
