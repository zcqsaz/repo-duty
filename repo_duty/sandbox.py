"""Run operator-selected commands in an expendable tree. Linux uses a network namespace."""
from functools import lru_cache
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parent.parent


def linux_path(path):
    path = Path(path).resolve()
    return "/mnt/" + path.drive[0].lower() + path.as_posix()[2:] if os.name == "nt" else path.as_posix()


def child_env():
    # Needed by Git and the WSL launcher only. Tests get a separate environment.
    return {k: v for k, v in os.environ.items() if k.upper() in
            {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT", "LOCALAPPDATA", "USERPROFILE", "HOME"}}


@lru_cache
def isolation(preference="auto"):
    system = platform.system()
    wsl = system == "Windows" and shutil.which("wsl.exe")
    prefix = ["wsl.exe", "-d", "Ubuntu", "--exec"] if wsl else []
    if preference != "portable" and (wsl or system == "Linux" and shutil.which("bwrap")):
        try:
            probe = subprocess.run(prefix + ["bwrap", "--unshare-all", "--ro-bind", "/", "/", "/bin/true"],
                                   capture_output=True, timeout=12)
            if probe.returncode == 0:
                return "wsl-bwrap" if wsl else "linux-bwrap"
        except (OSError, subprocess.TimeoutExpired):
            pass
    if preference == "strong":
        raise ValueError("No functioning Bubblewrap isolation available")
    if system == "Darwin" and shutil.which("sandbox-exec"):
        probe=subprocess.run(["sandbox-exec","-p","(version 1)(allow default)(deny network*)","/usr/bin/true"],capture_output=True)
        if probe.returncode==0:
            return "macos-seatbelt-temp"
    return "portable-temp"


def execute(repo, files, cmd, mode, stop, env, assets, timeout, scratch=()):
    with TemporaryDirectory(prefix="repo-duty-") as temp:
        area = Path(temp).resolve()
        work = area/"work"
        work.mkdir()
        for name in files:
            src = repo/name
            if not src.is_file() or src.is_symlink():
                continue
            dst = work/name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        for name, src in assets.items():
            dst = work/name
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                raise ValueError("Test asset would overlay a repository file")
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
        for name in scratch:
            dest=work/name
            if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
                raise ValueError("Scratch directories must be new or empty")
            dest.mkdir(parents=True,exist_ok=True)
        isolated = mode.endswith("bwrap")
        home = area/"home"
        home.mkdir()
        if isolated:
            prefix = ["wsl.exe", "-d", "Ubuntu", "--exec"] if mode == "wsl-bwrap" else []
            argv = prefix + ["bwrap", "--die-with-parent", "--new-session", "--unshare-all", "--cap-drop", "ALL",
                    "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                    "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
                    "--ro-bind", linux_path(work), "/work", "--chdir", "/work", "--clearenv", "--setenv", "HOME", "/tmp",
                    "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
                    "--setenv", "PYTHONUTF8", "1", "--setenv", "LC_ALL", "C.UTF-8"]
            executable = "python3" if cmd[0] in ("python", "python3") else cmd[0]
            if cmd[0] == "node" and (ROOT/".runtime/node").is_file():
                argv.extend(["--dir", "/opt", "--ro-bind", linux_path(ROOT/".runtime/node"), "/opt/node"])
                executable = "/opt/node"
            for name in scratch:
                argv.extend(["--perms","01777","--tmpfs","/work/"+name])
            for key, value in env.items():
                argv.extend(["--setenv", key, value])
            argv += ["--uid", "65534", "--gid", "65534", "/usr/bin/timeout", str(timeout), executable, *cmd[1:]]
            process_env = child_env()
        else:
            exe = sys.executable if cmd[0] in ("python", "python3") else shutil.which(cmd[0])
            if not exe:
                raise ValueError("Trusted test executable is missing: " + cmd[0])
            argv = [exe, *cmd[1:]]
            process_env = {k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","WINDIR","COMSPEC","PATHEXT"}}
            process_env.update(PATH=os.pathsep.join(dict.fromkeys([str(Path(exe).parent), *os.defpath.split(os.pathsep)])),
                               HOME=str(home), USERPROFILE=str(home), TMP=str(home), TEMP=str(home), TMPDIR=str(home),
                               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONNOUSERSITE="1", **env)
            if mode == "macos-seatbelt-temp":
                # sandbox-exec parameters avoid interpolating file names into the profile.
                policy = ('(version 1)(deny default)(allow process*)(allow sysctl-read)(allow mach-lookup)'
                          '(allow file-read*)(allow file-write* (subpath (param "TMPROOT")) (literal "/dev/null"))'
                          '(deny network*)')
                argv = ["sandbox-exec", "-D", "TMPROOT="+str(area), "-p", policy, *argv]
        logfile = area/"output"
        with logfile.open("wb") as output:
            proc = subprocess.Popen(argv, cwd=work, env=process_env, stdin=subprocess.DEVNULL, stdout=output,
                                    stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
            began = monotonic()
            while True:
                try:
                    rc = proc.wait(timeout=.15)
                    break
                except subprocess.TimeoutExpired:
                    if stop.exists() or monotonic()-began > timeout+5:
                        if os.name == "nt":
                            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
                        else:
                            os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait()
                        raise InterruptedError("Operator STOP or test timeout")
        return rc, logfile.read_text(encoding="utf8", errors="replace")
