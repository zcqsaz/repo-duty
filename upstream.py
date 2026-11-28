"""Acquire one public numerical formatting issue and its actual pre-fix Git tree."""
import json
from pathlib import Path
import subprocess
import requests

ROOT=Path(__file__).resolve().parent
REPO="https://github.com/sindresorhus/pretty-bytes"
BASE="4186190a6d66fead27427b0c6d92b5a5b044b990"
URL=REPO+"/issues/82"


def acquire():
    runtime=ROOT/".runtime";runtime.mkdir(exist_ok=True)
    bare=runtime/"upstream.git"
    if not bare.exists():subprocess.run(["git","init","--bare","-q",str(bare)],check=True)
    git=["git","--git-dir="+str(bare)]
    subprocess.run(git+["fetch","-q","--depth=1",REPO+".git",BASE],check=True)
    subprocess.run(git+["update-ref","refs/heads/main",BASE],check=True)
    subprocess.run(git+["symbolic-ref","HEAD","refs/heads/main"],check=True)
    response=requests.get("https://api.github.com/repos/sindresorhus/pretty-bytes/issues/82",timeout=25);response.raise_for_status()
    info=response.json()
    (runtime/"issue-82.txt").write_bytes((info["title"]+"\n\n"+info["body"].replace("\r","")+"\n").encode())
    print(URL,BASE)


CASES_JS="""import test from 'node:test';
import assert from 'node:assert/strict';
import prettyBytes from '/work/index.js';
const cases = [[1001,'1001 B'],[1023,'1023 B'],[1037263,'1013 KiB'],[1051013543,'1002 MiB'],[1054331017,'1005 MiB']];
for(const [n,expected] of cases) test('reported input '+n,()=>assert.equal(prettyBytes(n,{binary:true}),expected));
"""

if __name__=="__main__":
    acquire()
