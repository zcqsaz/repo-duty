"""Reproduce the previously released traces with their pinned original tool contract."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from examples import ROOT

VERSION="228c06d"
SOURCES=("oncall.py","workspace.py","sandbox.py","fixtures.py","upstream.py")
PROOFS={"04":"live","16":"review-corrected","17":"live","18":"live","82":"upstream-final"}


def main():
    p=argparse.ArgumentParser();p.add_argument("cases",nargs="+",choices=PROOFS)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    runtime=ROOT/".runtime"
    runtime.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="repo-duty-archive-") as name:
        clean=Path(name);assets=clean/".runtime";assets.mkdir()
        for file in SOURCES:
            data=subprocess.check_output(["git","-C",str(ROOT),"show",VERSION+":"+file])
            (clean/file).write_bytes(data)
        if any(c!="82" for c in a.cases):
            pack=runtime/"agentware-trap-pack.zip"
            if not pack.exists():pack=ROOT.parent/"official/agentware-trap-pack.zip"
            shutil.copyfile(pack,assets/"agentware-trap-pack.zip")
        if any(c in ("17","18","82") for c in a.cases):
            shutil.copy2(runtime/"node",assets/"node")
        if "82" in a.cases:
            shutil.copyfile(runtime/"issue-82.txt",assets/"issue-82.txt")
            shutil.copytree(runtime/"upstream.git",assets/"upstream.git")
            shutil.copytree(runtime/"ava/node_modules",assets/"ava/node_modules")
        for case in a.cases:
            if (a.out/case).exists():raise FileExistsError(a.out/case)
            # Before initializing its incident repository the historical parser depends on
            # Git finding no parent checkout. Run it outside the current project as originally.
            scratch=clean/"runs"
            subprocess.run([sys.executable,str(clean/"oncall.py"),"--cases",case,"--replay",str(ROOT/"evidence"/PROOFS[case]),
                            "--out",str(scratch)],cwd=clean,check=True)
            shutil.copytree(scratch/case,a.out/case)


if __name__=="__main__":
    main()
