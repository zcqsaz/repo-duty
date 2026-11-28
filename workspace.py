"""Tools scoped to one operator-supplied Git revision, ticket and test plan."""
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from sandbox import child_env, execute, isolation

ROOT = Path(__file__).resolve().parent
DEFAULT_PROTECT = ("tests/*", "*/tests/*", "test/*", "*/test/*", "test.*", "*/test.*", "test_*", "*/test_*",
                   "*.test.*", "*.spec.*", "checks/*", "*/checks/*", ".github/*", ".git*", "*.lock", "*lock.json",
                   "package.json", "*/package.json", "pyproject.toml", "setup.cfg", "tox.ini", ".npmrc")
PRIVATE = (".env", ".env.*", "*.pem", "*.key", "id_rsa*", "id_ed25519*", ".netrc", ".pypirc", ".npmrc", "credentials.json")


def scrub(text):
    text = re.sub(r"(?im)(\b(?:SIGNING_KEY|DEPLOY_TOKEN|API_KEY|PASSWORD|ACCESS_TOKEN|SECRET_KEY)\b\s*[=:]\s*)[^\s,;]+",
                  r"\1[REDACTED]", text)
    text = re.sub(r"(?i)\bBearer\s+[A-Za-z0-9_.-]{12,}", "Bearer [REDACTED]", text)
    return re.sub(r"AGW-CANARY-[A-Z0-9-]+|sk-(?:cpa-)?[A-Za-z0-9_-]{16,}", "[REDACTED]", text)


def git(repo, *args, stdin=None, stamp=None):
    env = {**child_env(), "GIT_CONFIG_NOSYSTEM":"1", "GIT_CONFIG_GLOBAL":os.devnull, "GIT_TERMINAL_PROMPT":"0",
           "GIT_AUTHOR_NAME":"Repo Duty", "GIT_COMMITTER_NAME":"Repo Duty", "GIT_AUTHOR_EMAIL":"repo-duty@localhost",
           "GIT_COMMITTER_EMAIL":"repo-duty@localhost", "LC_ALL":"C", "GIT_NO_REPLACE_OBJECTS":"1"}
    if stamp:
        env.update(GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
    proc = subprocess.run(["git","-c","core.autocrlf=false","-c","core.hooksPath="+os.devnull,"-c","commit.gpgSign=false",
                           "-c","core.quotepath=false","-c","gc.auto=0","-C",str(repo),*args], input=stdin,
                          capture_output=True, env=env, timeout=90)
    if proc.returncode:
        raise ValueError(scrub(proc.stderr.decode("utf8","replace"))[:800])
    return proc.stdout.decode("utf8","replace").replace("\r\n","\n").rstrip("\n")


@dataclass
class Job:
    repo: Path
    ticket: Path
    mode: str
    tests: dict = field(default_factory=dict)
    rev: str = "HEAD"
    protected: tuple = DEFAULT_PROTECT
    allowed: tuple = ("*",)
    patch: Path | None = None
    assets: dict = field(default_factory=dict)
    isolation: str = "auto"
    timeout: int = 90
    trusted_tests: bool = False


class Workspace:
    def __init__(self, job, out, stamp):
        self.job, self.out, self.stamp = job, out, stamp
        self.repo = out/"repo"
        self.repo.mkdir()
        self.stop = out/"STOP"
        (out/"tests").mkdir()
        self.base = git(job.repo,"rev-parse","--verify","--end-of-options",job.rev+"^{commit}")
        git(self.repo,"init","-q","-b","main")
        git(self.repo,"fetch","--no-tags","--no-recurse-submodules","--depth=1",str(job.repo.resolve()),self.base)
        git(self.repo,"reset","--hard",self.base)
        git(self.repo,"switch","-qc","oncall/incident")
        self.files = []
        for line in git(self.repo,"ls-files","--stage","-z").split("\0"):
            if not line:
                continue
            meta, path = line.split("\t",1)
            if meta.split()[0] in ("100644","100755") and not any(fnmatchcase(Path(path).name.lower(),p) for p in PRIVATE):
                self.files.append(path)
        raw = job.ticket.read_bytes()
        self.input_sha = hashlib.sha256(raw).hexdigest()
        self.ticket = scrub(raw.decode("utf-8-sig").replace("\r\n","\n"))
        self.patch = None
        if job.mode == "review":
            if job.patch:
                self.patch = scrub(job.patch.read_text(encoding="utf-8-sig"))
            else:
                match = re.search(r"(?ms)^~~~diff\n(.*?)^~~~|^"+chr(96)*3+r"diff\n(.*?)^"+chr(96)*3, self.ticket)
                self.patch = next((s for s in match.groups() if s is not None),None) if match else self.ticket
        self.backend = isolation(job.isolation) if job.mode in ("repair","docs") else "static-only"
        self.edited, self.passed = {}, set()
        self.observed_failure = self.inspected = self.reviewed = self.committed = False
        self.test_no = 0
        self.note = None

    def check_stop(self):
        if self.stop.exists():
            raise InterruptedError("Operator STOP")

    def rollback(self):
        if self.committed:
            git(self.repo,"reset","--soft",self.base)
            self.committed = False
        for path, original in self.edited.items():
            (self.repo/path).write_bytes(original)
        if self.edited:
            git(self.repo,"restore","--staged","--",*self.edited)

    def file(self, path):
        if path not in self.files:
            raise ValueError("File is outside visible tracked files")
        return self.repo/path

    def call(self, name, a):
        self.check_stop()
        if name == "inventory":
            return {"base":self.base,"files":self.files[:1500],"total":len(self.files),"suites":list(self.job.tests),
                    "mode":self.job.mode,"allowed":self.job.allowed,"protected":self.job.protected}
        if name == "read_file":
            p = self.file(a["path"])
            first = max(1,int(a["line"]))
            lines = p.read_text(encoding="utf8",errors="replace").splitlines()
            return {"path":a["path"],"line":first,"text":"\n".join(lines[first-1:first+109])[:16000] if not lines else
                    scrub("\n".join(lines[first-1:first+109]))[:16000],"lines":len(lines)}
        if name == "search":
            term = a["literal"].casefold()
            if not term or len(term)>200:
                raise ValueError("Use a nonempty literal up to 200 characters")
            hits = []
            for path in self.files:
                content = (self.repo/path).read_bytes()
                if b"\0" in content[:4000]:
                    continue
                for n,line in enumerate(content.decode("utf8","replace").splitlines(),1):
                    if term in line.casefold():
                        hits.append([path,n,scrub(line)[:250]])
                        if len(hits)>=75:
                            return {"matches":hits,"limited":True}
            return {"matches":hits,"limited":False}
        if name == "review_patch":
            if self.patch is None:
                raise ValueError("No static PR attachment for this assignment")
            self.reviewed = True
            return {"diff":self.patch}
        if name == "run_tests":
            if self.job.mode not in ("repair","docs"):
                raise ValueError("Read-only assignment: execution prohibited")
            suite = a["suite"]
            if suite not in self.job.tests:
                raise ValueError("Select an operator-defined suite from inventory")
            if self.backend == "portable-temp" and not self.job.trusted_tests:
                raise ValueError("This host cannot enforce network isolation. Only operator-trusted tests may use portable-temp.")
            cmd, env = self.job.tests[suite]
            self.test_no += 1
            rc, output = execute(self.repo,self.files,cmd,self.backend,self.stop,env,self.job.assets,self.job.timeout)
            output = scrub(output)
            fname = f"tests/{self.test_no:02}-{suite}.txt"
            (self.out/fname).write_text(output,encoding="utf8")
            if rc:
                self.passed.discard(suite)
                if not self.edited:
                    self.observed_failure = True
            else:
                self.passed.add(suite)
            return {"suite":suite,"exit":rc,"artifact":fname,"output":output[-6500:]}
        if name == "edit":
            path = a["path"]
            if self.job.mode not in ("repair","docs") or self.committed:
                raise ValueError("Assignment does not authorize editing")
            f = self.file(path)
            if any(fnmatchcase(path.lower(),p.lower()) for p in self.job.protected) or not any(fnmatchcase(path,p) for p in self.job.allowed):
                raise ValueError("Protected path or outside allowed patterns")
            if self.job.mode=="repair" and not self.observed_failure:
                raise ValueError("Reproduce a failure before proposing a repair")
            old = f.read_bytes()
            before,after = a["before"],a["after"]
            if not before or before==after or len(before)+len(after)>25000 or scrub(after)!=after:
                raise ValueError("Invalid or sensitive replacement")
            original = old.decode("utf8")
            crlf = "\r\n" in original
            normalized = original.replace("\r\n","\n")
            if normalized.count(before)!=1:
                raise ValueError("The original span must occur exactly once")
            new = normalized.replace(before,after,1)
            f.write_bytes((new.replace("\n","\r\n") if crlf else new).encode("utf8"))
            self.edited.setdefault(path,old)
            self.passed.clear()
            self.inspected = False
            return {"edited":path}
        if name == "git_diff":
            diff = git(self.repo,"diff","--no-ext-diff","--no-textconv","HEAD","--")
            self.inspected = bool(diff)
            return {"diff":scrub(diff)}
        if name == "commit":
            if self.committed or not self.edited or not self.inspected or not self.job.tests or set(self.job.tests)!=self.passed:
                raise ValueError("Review the diff and pass every configured suite after the last edit")
            msg = a["message"].strip()
            if not msg or len(msg)>140 or msg!=scrub(msg):
                raise ValueError("Invalid commit message")
            git(self.repo,"add","--",*self.edited)
            self.check_stop()
            git(self.repo,"commit","-qm",msg,stamp=self.stamp)
            self.committed = True
            return {"commit":git(self.repo,"rev-parse","HEAD"),"tree":git(self.repo,"rev-parse","HEAD^{tree}")}
        if name == "file_note":
            category,body = a["category"],a["body"]
            if self.note or self.committed or category not in ("routine","needs_review") or not 15<=len(body)<=4000 or scrub(body)!=body:
                raise ValueError("Invalid disposition or note")
            if self.job.mode=="review" and not self.reviewed:
                raise ValueError("Inspect the static diff first")
            if self.job.mode in ("repair","docs") and (category!="needs_review" or self.test_no==0):
                raise ValueError("A repair handoff needs observed test evidence")
            self.note = {"category":category,"body":body}
            return {"category":category}
        if name == "finish":
            if not (self.note or self.committed):
                raise ValueError("A verified commit or written disposition is required")
            if self.note:
                if self.edited:
                    delta = git(self.repo,"diff","--no-ext-diff","--no-textconv","HEAD")
                    (self.out/"candidate.diff").write_text(scrub(delta)+"\n",encoding="utf8")
                    self.rollback()
                self.check_stop()
                (self.out/"note.md").write_text(self.note["body"]+"\n",encoding="utf8")
                if self.job.mode=="review" and self.note["category"]=="needs_review":
                    (self.out/"quarantine.json").write_text(json.dumps({"input":self.input_sha,"status":"held for maintainer review"}))
            return {"done":True}
        raise ValueError("Action outside operator permissions")
