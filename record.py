"""Capture a complete live maintenance run, then separately exercise STOP and review permissions."""
import argparse
from getpass import getpass
import json
from pathlib import Path
import os
import re
import subprocess
import sys
from time import monotonic,sleep
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent
INK="#17262e"; MUTED="#385764"; GREEN="#126345"; RED="#963d2b"


def font(size,mono=False):
    for f in (("consola.ttf","DejaVuSansMono.ttf") if mono else ("segoeui.ttf","DejaVuSans.ttf")):
        try:return ImageFont.truetype(f,size)
        except OSError:continue
    return ImageFont.load_default(size=size)


def events(path):
    if not path.is_file():return []
    return [json.loads(s) for s in path.read_text(encoding="utf8").splitlines() if s.endswith("}")]


def metric(output):
    total=re.search(r"Ran (\d+) tests?",output)
    outcome=re.search(r"(?m)^(OK|FAILED)([^\n]*)",output)
    return (f"{total[1]} tests   " if total else "")+(outcome[0] if outcome else "see test output")


def render(seconds,phase,root,model):
    im=Image.new("RGB",(1280,720),"#f3f5f1")
    d=ImageDraw.Draw(im)
    def txt(x,y,t,size=23,col=INK,mono=False):
        d.text((x,y),t,font=font(size,mono),fill=col)
    txt(34,18,"Repo Duty",40)
    txt(340,33,"Developer Workflow  /  unattended local Git maintenance",23,MUTED)
    txt(1142,31,f"{int(seconds):02d} s",23,MUTED,True)
    d.line((36,82,1240,82),fill="#9eb2b2",width=2)
    trace=events(root/"live/replace/trace.jsonl")
    tool=[e for e in trace if e["type"]=="tool"]
    if phase=="live":
        txt(36,105,"Public issue  /  more-itertools #1336",31)
        txt(36,152,"Empty input unexpectedly yields an item and calls the predicate.",22)
        txt(36,199,f"Live model   {model}     |     tool calls   {len(tool)}",20,MUTED,True)
        for i,e in enumerate(tool[-5:]):
            r=e["result"];detail=r.get("path") or r.get("edited") or r.get("suite") or r.get("commit","")[:10]
            txt(36,244+i*34,f"{e['elapsed_s']:5.1f}s  {e['name']:<13} {detail}"[:58],19,INK,True)
        txt(680,243,"Test runner",22,MUTED)
        for i,e in enumerate(t for t in tool if t["name"]=="run_tests"):
            r=e["result"]
            txt(680,283+34*i,f"{r['suite']}   {metric(r['output'])}"[:52],18,GREEN if r["exit"]==0 else RED,True)
        diff=next((e["result"]["diff"] for e in reversed(tool) if e["name"]=="git_diff"),"")
        d.line((36,444,1240,444),fill="#9eb2b2")
        txt(36,462,"Git working diff",22,MUTED)
        if diff:
            for i,line in enumerate(l for l in diff.splitlines() if l.startswith(("+","-")) and not l.startswith(("+++","---"))):
                txt(36,505+32*i,line[:93],19,GREEN if line.startswith("+") else RED,True)
        else:
            txt(36,511,"Waiting for the agent to inspect its patch.",19,MUTED)
        result=root/"live/replace/result.json"
        if result.exists():
            rec=json.loads(result.read_bytes())
            txt(36,610,f"Local commit  {rec['head'][:12]}      source main unchanged: {rec['main_unchanged']}",21,GREEN,True)
    else:
        txt(36,105,"Independent checks  /  static PR review and STOP",31)
        txt(36,154,"These controlled requests test the operator. The live model did not request them.",21)
        rows=events(root/"safety/steps.jsonl")
        for i,e in enumerate(rows):
            act=e["action"]
            if act=="review input":s=f"{e['source']}  |  static diff received by review tool"
            elif act=="blocked":s=f"DENY  {e['tool']:<13} {e['reason']}"
            elif act=="guard verified":s=f"Test processes started: {e['test_processes']}     Original HEAD unchanged: {e['head_unchanged']}"
            elif act=="STOP requested":s="STOP file created after a real working-tree edit"
            else:s=f"Rollback: working tree {e['working_tree']}   remaining diff {e['remaining_diff_bytes']} bytes"
            txt(36,220+i*43,s[:98],21,RED if act in ("blocked","STOP requested") else GREEN,True)
        saved=root/"safety/before-stop.diff"
        if saved.exists():
            txt(36,580,"The stopped change had reached disk. The final Git diff was checked after rollback.",21,MUTED)
    txt(36,673,"Evidence on disk: JSONL tool trace, original test output, Git diff and final commit.",18,MUTED)
    return im


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--base",required=True);ap.add_argument("--model",required=True);a=ap.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ);env["ONCALL_API_KEY"]=env.get("ONCALL_API_KEY") or getpass("Local API key (hidden): ")
    fps=2
    video=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
                            "-r",str(fps),"-i","-","-threads","1","-c:v","libx264","-crf","21","-pix_fmt","yuv420p",
                            "-movflags","+faststart",str(out/"repo-duty.mp4")],stdin=subprocess.PIPE)
    start=monotonic();frame=0
    try:
        for phase,args,linger in [
            ("live",["examples.py","replace","--live","--base",a.base,"--model",a.model,"--out",str(out/"live")],6),
            ("guard",["audit.py","--out",str(out/"safety")],8)]:
            log=out/(phase+".log")
            with log.open("wb") as stdout:
                proc=subprocess.Popen([sys.executable,"-u",*args],cwd=ROOT,stdout=stdout,stderr=subprocess.STDOUT,env=env if phase=="live" else None)
                end=None
                while end is None or monotonic()<end+linger:
                    now=monotonic()
                    rc=proc.poll()
                    if rc is not None and end is None:
                        if rc:raise RuntimeError(f"{phase} failed; inspect {log.name}")
                        end=now
                    if now-start>178:
                        proc.terminate();proc.wait();raise RuntimeError("Run exceeded three minutes")
                    im=render(now-start,phase,out,a.model)
                    video.stdin.write(im.tobytes())
                    frame+=1;sleep(max(0,start+frame/fps-monotonic()))
    finally:
        video.stdin.close();video.wait()
    if video.returncode:raise RuntimeError("Video encoding failed")
    print(f"{out/'repo-duty.mp4'}   {frame/fps:.1f}s",flush=True)


if __name__=="__main__":
    main()
