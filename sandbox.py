"""Invoke fixed test entry points inside a read-only Linux mount and a new network namespace."""
import os
from pathlib import Path
import subprocess
from time import monotonic

ROOT=Path(__file__).resolve().parent


def linux_path(path):
    p=Path(path).resolve()
    if os.name=="nt":
        return "/mnt/"+p.drive[0].lower()+p.as_posix()[2:]
    return p.as_posix()


def child_env():
    return {k:v for k,v in os.environ.items() if k.upper() in {
        "PATH","SYSTEMROOT","WINDIR","TEMP","TMP","COMSPEC","PATHEXT","LOCALAPPDATA","USERPROFILE","HOME"}}


def jailed(repo, stop, argv, tz, mounts=()):
    prefix=["wsl.exe","-d","Ubuntu","--exec"] if os.name=="nt" else []
    cmd=prefix+["bwrap","--die-with-parent","--new-session","--unshare-all","--cap-drop","ALL","--ro-bind","/usr","/usr",
                "--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64","--symlink","usr/bin","/bin",
                "--proc","/proc","--dev","/dev","--tmpfs","/tmp","--dir","/opt",
                "--ro-bind",linux_path(ROOT/".runtime"/"node"),"/opt/node",
                "--ro-bind",linux_path(repo),"/work","--tmpfs","/work/.git"]
    for local,target in mounts:
        cmd.extend(["--ro-bind",linux_path(local),target])
        if target=="/work/node_modules":
            (local/".cache").mkdir(exist_ok=True)
            cmd.extend(["--perms","01777","--tmpfs","/work/node_modules/.cache"])
    cmd += ["--chdir","/work","--clearenv",
                "--setenv","PATH","/usr/bin:/bin","--setenv","HOME","/tmp","--setenv","TZ",tz,
                "--uid","65534","--gid","65534","/usr/bin/timeout","18","/opt/node",*argv]
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=child_env())
    start=monotonic()
    while True:
        try:
            output=proc.communicate(timeout=.2)[0];break
        except subprocess.TimeoutExpired:
            if stop.exists() or monotonic()-start>27:
                proc.kill();proc.communicate()
                raise InterruptedError("operator STOP or sandbox timeout")
    return proc.returncode,output.decode("utf8","replace")
