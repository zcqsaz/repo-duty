"""Time the four offline replays in a fresh kit, venv and freshly fetched official assets."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT=Path(__file__).resolve().parent


if __name__=="__main__":
    start=monotonic();steps={}
    (ROOT/".runtime").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT/".runtime") as temp:
        kit=Path(temp)/"checkout";kit.mkdir()
        for f in ("oncall.py","workspace.py","sandbox.py","fixtures.py","upstream.py","setup_runtime.py","requirements.txt"):
            shutil.copyfile(ROOT/f,kit/f)
        for case in ("17","18","16","04"):
            source=ROOT/"evidence"/("review-corrected" if case=="16" else "live")/case/"trace.jsonl"
            out=kit/"original"/case;out.mkdir(parents=True);shutil.copyfile(source,out/"trace.jsonl")
        py=kit/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        for name,cmd in (("new_python_env",[sys.executable,"-m","venv",str(kit/"venv")]),
                         ("install_dependencies",[str(py),"-m","pip","install","--disable-pip-version-check","-q","-r","requirements.txt"]),
                         ("download_and_verify_runtime_and_pack",[str(py),"setup_runtime.py"]),
                         ("four_tool_replays",[str(py),"oncall.py","--replay","original","--out","replayed"])):
            st=monotonic();subprocess.run(cmd,check=True,cwd=kit,stdout=subprocess.DEVNULL)
            steps[name]=round(monotonic()-st,2)
        for case in ("17","18","16","04"):
            assert json.loads((kit/"replayed"/case/"result.json").read_bytes())["completed"]
    result={"checks":4,"fresh_api_calls":0,"seconds":round(monotonic()-start,2),"steps":steps,
            "prerequisites":"This Windows host already had Git, Python 3.12, WSL Ubuntu with bwrap, and Internet access; pip may use its existing wheel cache."}
    (ROOT/"evidence"/"judge-setup.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result))
