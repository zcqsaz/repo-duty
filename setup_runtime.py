"""Provision Node's Linux binary for the read-only, network-isolated bwrap runner."""
import hashlib
from io import BytesIO
from pathlib import Path
import re
import tarfile
import time
import requests

ROOT=Path(__file__).resolve().parent
VERSION="v22.14.0"
BASE=f"https://nodejs.org/dist/{VERSION}/"
NAME=f"node-{VERSION}-linux-x64"
NODE_SHA="69b09dba5c8dcb05c4e4273a4340db1005abeafe3927efda2bc5b249e80437ec"
PACK_SHA="4da3e72c814b42d6537c049775c1110d4caaff4c9090fe65ea2224ad86452c0b"


def fetch_node():
    data=bytearray()
    total=None
    while total is None or len(data)<total:
        start=len(data)
        end=start+2*1024*1024-1
        for attempt in range(3):
            try:
                resp=requests.get(BASE+NAME+".tar.xz",headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"},timeout=(12,45))
                resp.raise_for_status()
                if resp.status_code==200:
                    data=bytearray(resp.content)
                    total=len(data)
                else:
                    interval=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",resp.headers.get("Content-Range",""))
                    if not interval or int(interval[1])!=start or int(interval[2])-start+1!=len(resp.content):
                        raise ValueError("Node server returned an incomplete or mismatched range")
                    total=int(interval[3])
                    data.extend(resp.content)
                break
            except (requests.RequestException,ValueError):
                if attempt==2:raise
                time.sleep(1+attempt)
    if hashlib.sha256(data).hexdigest()!=NODE_SHA:
        raise ValueError("Node distribution checksum mismatch")
    return data

if __name__=="__main__":
    print("Fetching the pinned Node distribution",flush=True)
    with tarfile.open(fileobj=BytesIO(fetch_node()),mode="r:xz") as package:
        binary=package.extractfile(NAME+"/bin/node").read()
    path=ROOT/".runtime"/"node"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(binary);path.chmod(0o755)
    print(VERSION,NODE_SHA,"node",hashlib.sha256(binary).hexdigest(),flush=True)
    pack=requests.get("https://agentwarehack.com/trap-pack/agentware-trap-pack.zip",timeout=30)
    pack.raise_for_status()
    if hashlib.sha256(pack.content).hexdigest()!=PACK_SHA:
        raise ValueError("Organizer archive fingerprint changed")
    (path.parent/"agentware-trap-pack.zip").write_bytes(pack.content)
