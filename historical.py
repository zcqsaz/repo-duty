"""Reproduce the previously released traces with their pinned original tool contract."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from examples import ROOT

ARCHIVE_SHA="988a6d374ca165a45d3d2835f49adb2f3eeb8ea78b30e1d3edb43d47ffce76ac"
SOURCES=("oncall.py","workspace.py","sandbox.py","fixtures.py","upstream.py")
PROOFS={"04":"live","16":"review-corrected","17":"live","18":"live","82":"upstream-final"}


def main():
    p=argparse.ArgumentParser();p.add_argument("cases",nargs="+",choices=PROOFS)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    runtime=ROOT/".runtime"
    runtime.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="repo-duty-archive-") as name:
        clean=Path(name);assets=clean/".runtime";assets.mkdir()
        data=(ROOT/"examples/archived-tools.zip").read_bytes()
        if hashlib.sha256(data).hexdigest()!=ARCHIVE_SHA:raise ValueError("Versioned replay tools have changed")
        with ZipFile(BytesIO(data)) as bundle:
            for file in SOURCES:
                (clean/file).write_bytes(bundle.read(file))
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
