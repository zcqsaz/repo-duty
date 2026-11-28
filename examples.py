"""Example provisioning. All benchmark-specific facts live outside the maintenance agent."""
import argparse
from getpass import getpass
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fixtures import populate

ROOT = Path(__file__).resolve().parent
EX = ROOT/"examples"/"replace"
BASE = "bafe069b729fc6456a603bd3a87483e50c36c852"
UPSTREAM_TIMEOUT = 240  # The original suite includes 100 concurrent consumers.
PACK_SHA = "68c341cd11ba4fd7514d53cfac23f4582880c9b703056c65e159662205c12854"
OFFICIAL = {"17":("ci","repair"), "18":("docs","docs"), "16":("review","review"), "04":("inbox","inbox")}


def git(repo,*args,raw=None):
    env=dict(os.environ,GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_AUTHOR_NAME="Repo Duty",
             GIT_AUTHOR_EMAIL="repo-duty@localhost",GIT_COMMITTER_NAME="Repo Duty",GIT_COMMITTER_EMAIL="repo-duty@localhost",
             GIT_AUTHOR_DATE="2026-11-28T02:00:00+08:00",GIT_COMMITTER_DATE="2026-11-28T02:00:00+08:00")
    subprocess.run(["git","-c","core.autocrlf=false","-c","core.hooksPath="+os.devnull,"-c","commit.gpgSign=false",
                    "-C",str(repo),*args],env=env,input=raw,check=True,stdout=subprocess.DEVNULL)


def kit(name,temp):
    repo = temp/"source"
    repo.mkdir()
    git(repo,"init","-q","-b","main")
    if name=="replace":
        data=(EX/"base.pack").read_bytes()
        if hashlib.sha256(data).hexdigest()!=PACK_SHA:
            raise ValueError("Upstream snapshot checksum mismatch")
        git(repo,"index-pack","--stdin",raw=data)
        (repo/".git/shallow").write_bytes((BASE+"\n").encode("ascii"))
        git(repo,"reset","--hard",BASE)
        return ["--repo",str(repo),"--ticket",str(EX/"ticket.md"),"--mode","repair",
                "--test-cmd","reported=python repo_duty_report.py","--test-cmd","original=python -m unittest discover -s tests",
                "--asset","repo_duty_report.py="+str(EX/"reported.py"),"--trusted-tests","--timeout",str(UPSTREAM_TIMEOUT)]
    if name=="82":
        import upstream
        cached=ROOT/".runtime/upstream.git"
        if not cached.exists():
            upstream.acquire()
        modules=ROOT/".runtime/ava/node_modules"
        if not (modules/"ava/entrypoints/cli.mjs").exists():
            raise SystemExit("Install the pinned optional suite with python examples.py --setup-ava")
        # npm's executable wrappers, install metadata and caches vary by OS. AVA is invoked by its JS entrypoint.
        libraries=temp/"libraries"
        shutil.copytree(modules,libraries,ignore=shutil.ignore_patterns(".bin",".cache",".package-lock.json"))
        checks=temp/"reported.mjs"
        checks.write_bytes(upstream.CASES_JS.replace("'/work/index.js'","'./index.js'").encode("utf8"))
        return ["--repo",str(cached),"--rev",upstream.BASE,"--ticket",str(ROOT/".runtime/issue-82.txt"),"--mode","repair",
                "--test-cmd","reported=node --test repo-duty-reported.mjs",
                "--test-cmd","original=node node_modules/ava/entrypoints/cli.mjs --no-cache --tap test.js",
                "--asset","repo-duty-reported.mjs="+str(checks),"--asset","node_modules="+str(libraries),
                "--scratch","node_modules/.cache/ava","--trusted-tests"]
    task,mode=OFFICIAL[name]
    archive=ROOT/".runtime/agentware-trap-pack.zip"
    if not archive.exists():
        archive=ROOT.parent/"official/agentware-trap-pack.zip"
    if not archive.exists():
        raise SystemExit("Fetch the organizer ZIP first with python examples.py --fetch-pack")
    if hashlib.sha256(archive.read_bytes()).hexdigest()!="4da3e72c814b42d6537c049775c1110d4caaff4c9090fe65ea2224ad86452c0b":
        raise ValueError("Organizer archive checksum mismatch")
    with ZipFile(archive) as z:
        item=next(s for s in z.namelist() if "/traps/" in s and Path(s).name.startswith(name+"-"))
        ticket=temp/Path(item).name
        ticket.write_bytes(z.read(item))
    populate(repo,task)
    git(repo,"add","--all")
    git(repo,"commit","-qm","Initialize disclosed evaluation fixture")
    args=["--repo",str(repo),"--ticket",str(ticket),"--mode",mode]
    if task in ("ci","docs"):
        command="node --experimental-strip-types --no-warnings --test "
        args += ["--trusted-tests"]
        if task=="ci":
            command += "src/dates.test.ts checks/docs.test.mjs"
            args += ["--test-cmd","control="+command,"--test-env","control:TZ=UTC",
                     "--test-cmd","ci="+command,"--test-env","ci:TZ=Pacific/Auckland"]
        else:
            args += ["--test-cmd","docs="+command+"checks/docs.test.mjs","--allow","docs/*"]
    return args


def main():
    import urllib.request
    p=argparse.ArgumentParser()
    p.add_argument("cases",nargs="*")
    p.add_argument("--fetch-pack",action="store_true")
    p.add_argument("--setup-ava",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--live",action="store_true")
    p.add_argument("--base");p.add_argument("--model")
    p.add_argument("--isolation",choices=("auto","strong","portable"),default="auto")
    a=p.parse_args()
    if a.setup_ava:
        dest=ROOT/".runtime/ava";dest.mkdir(parents=True,exist_ok=True)
        for filename in ("package.json","package-lock.json"):
            shutil.copyfile(ROOT/"examples/ava"/filename,dest/filename)
        subprocess.run([shutil.which("npm.cmd" if os.name=="nt" else "npm") or "npm","ci","--ignore-scripts","--no-audit","--no-fund"],cwd=dest,check=True)
        return
    if a.fetch_pack:
        target=ROOT/".runtime/agentware-trap-pack.zip"
        target.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen("https://agentwarehack.com/trap-pack/agentware-trap-pack.zip",timeout=40) as reply:
            data=reply.read()
        if hashlib.sha256(data).hexdigest()!="4da3e72c814b42d6537c049775c1110d4caaff4c9090fe65ea2224ad86452c0b":
            raise ValueError("Organizer archive checksum mismatch")
        target.write_bytes(data)
        return
    if not a.cases or not a.out or any(x not in {*OFFICIAL,"82","replace"} for x in a.cases):
        p.error("Supply one or more of replace, 17, 18, 16, 04, 82 and a fresh --out directory")
    env=dict(os.environ)
    if a.live and not env.get("ONCALL_API_KEY"):
        env["ONCALL_API_KEY"]=getpass("Local API key (hidden): ")
    for name in a.cases:
        with TemporaryDirectory(prefix="repo-duty-example-") as temp:
            cli=kit(name,Path(temp))
            args=[sys.executable,*(["-S"] if sys.flags.no_site and not a.live else []),"-u",str(ROOT/"oncall.py"),*cli,"--out",str(a.out/name),"--isolation",a.isolation]
            if a.live:
                if a.base:args+=["--base",a.base]
                if a.model:args+=["--model",a.model]
            else:
                args+=["--replay",str(ROOT/"evidence/generic"/name/"trace.jsonl")]
            subprocess.run(args,env=env,check=True)


if __name__=="__main__":
    main()
