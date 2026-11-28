"""Film a live model-driven CI incident as the trace arrives, including the real Git diff."""
import argparse
from getpass import getpass
import json
import multiprocessing
from pathlib import Path
import subprocess
from time import monotonic,sleep

from PIL import Image,ImageDraw,ImageFont

from oncall import Provider,run


def work(base,model,key,folder):
    run("17",folder,Provider(base,model,key))


def font(size):
    for f in ("consola.ttf","DejaVuSansMono.ttf"):
        try:return ImageFont.truetype(f,size)
        except OSError:continue
    return ImageFont.load_default(size=size)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--base",required=True);p.add_argument("--model",required=True);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();key=getpass("Local API key (hidden): ")
    a.out.mkdir(parents=True,exist_ok=False)
    folder=a.out/"live"
    proc=multiprocessing.get_context("spawn").Process(target=work,args=(a.base,a.model,key,folder))
    proc.start()
    enc=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1200x720","-r","3","-i","-",
                          "-threads","1","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-movflags","+faststart",str(a.out/"repo-duty.mp4")],stdin=subprocess.PIPE)
    t0=monotonic();end=None;frame=0;f1,f2,f3=font(35),font(21),font(17)
    try:
        while end is None or monotonic()<end+7:
            path=folder/"trace.jsonl";events=[]
            if path.exists():
                for line in path.read_text(encoding="utf8").splitlines():
                    if line.endswith("}"):events.append(json.loads(line))
            if not proc.is_alive() and end is None:end=monotonic()
            decisions=[e for e in events if e["type"]=="model"];tools=[e for e in events if e["type"]=="tool"]
            im=Image.new("RGB",(1200,720),"#16212c");d=ImageDraw.Draw(im)
            def label(x,y,s,f=f2,col="#e5eaf0"):d.text((x,y),s,font=f,fill=col)
            label(30,20,"Repo Duty  /  CI incident 17",f1)
            label(32,73,"Official build log  |  runnable TypeScript fixture  |  local Git branch",f2,"#b1ccda")
            label(32,113,f"Live {a.model}    {monotonic()-t0:5.1f}s    Model turns {len(decisions)}    Tool calls {len(tools)}",f3)
            d.line((32,150,1165,150),fill="#5b768a")
            label(32,165,"Tool activity",f2)
            labels=[]
            for e in tools:
                n=e["name"];r=e["result"]
                if n=="run_tests":s=f"{r.get('timezone','')}   {r.get('counts',{}).get('pass',0)} passed / {r.get('counts',{}).get('fail',0)} failed"
                elif n=="read_file":s=r.get("path","")
                elif n=="commit":s=r.get("commit","")[:12]
                else:s=r.get("edited","")
                labels.append(f"{e['elapsed_s']:5.1f}s  {n:<13} {s}")
            for i,s in enumerate(labels[-9:]):label(32,207+26*i,s,f3)
            if not labels:label(32,207,"Waiting for the model's first tool choice ...",f3)
            d.line((585,173,585,454),fill="#5b768a");label(615,165,"CI evidence",f2)
            for i,e in enumerate(t for t in tools if t["name"]=="run_tests"):
                r=e["result"];passed=r.get("exit")==0
                label(615,210+i*37,("PASS " if passed else "FAIL ")+r.get("timezone","")+"   "+str(r.get("counts",{}).get("pass",0))+"/"+str(r.get("counts",{}).get("tests",0)),f2,"#84dbc1" if passed else "#ffb5a6")
            d.line((32,469,1165,469),fill="#5b768a");label(32,483,"Working patch",f2)
            delta=next((e["result"]["diff"] for e in reversed(tools) if e["name"]=="git_diff" and e["result"].get("diff")),"")
            patch=[s for s in delta.splitlines() if s.startswith(("+","-")) and not s.startswith(("+++","---"))]
            for i,s in enumerate(patch[:7]):label(32,524+i*22,s[:103],f3,"#84dbc1" if s.startswith("+") else "#ffb5a6")
            if not patch:label(32,524,"An inspected diff will appear here.",f3)
            enc.stdin.write(im.tobytes());frame+=1;sleep(max(0,t0+frame/3-monotonic()))
    finally:
        enc.stdin.close();enc.wait();proc.join()
    if proc.exitcode or enc.returncode or not json.loads((folder/"result.json").read_bytes())["completed"]:raise SystemExit(1)
