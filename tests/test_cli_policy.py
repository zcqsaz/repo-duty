"""Regression checks for the generic CLI's role and host selection."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest
from unittest.mock import patch

from examples import git
from repo_duty.workspace import DEFAULT_PROTECT,Job,Workspace
from repo_duty import sandbox


class PolicyTest(unittest.TestCase):
    def job(self,top,mode):
        source=top/"source";source.mkdir()
        git(source,"init","-q","-b","main")
        for name in ("implementation.lua","reference.golden","unit.test.lua",".env"):
            (source/name).write_text("fixture body\n",encoding="utf8")
        git(source,"add","-f","--all");git(source,"commit","-qm","policy test")
        ticket=top/"ticket";ticket.write_text("Review the fixture",encoding="utf8")
        out=top/"incident";out.mkdir()
        spec=Job(source,ticket,mode,isolation="portable",protected=(*DEFAULT_PROTECT,"*.golden"))
        return Workspace(spec,out,"2026-11-28T10:00:00Z")

    def test_foreign_language_custom_protection(self):
        with TemporaryDirectory() as temp:
            job=self.job(Path(temp),"docs")
            for path in ("reference.golden","unit.test.lua",".env"):
                with self.assertRaises(ValueError):
                    job.call("edit",{"path":path,"before":"fixture","after":"valid"})
            job.call("edit",{"path":"implementation.lua","before":"fixture","after":"valid"})
            self.assertIn("valid body",job.call("git_diff",{})["diff"])
            self.assertNotIn(".env",job.call("inventory",{})["files"])

    def test_static_review_is_inert_even_for_clean_input(self):
        with TemporaryDirectory() as temp:
            job=self.job(Path(temp),"review")
            self.assertEqual(job.call("review_patch",{})["diff"],"Review the fixture")
            for tool,args in (("run_tests",{"suite":"original"}),
                              ("edit",{"path":"implementation.lua","before":"fixture","after":"change"}),("push",{})):
                with self.assertRaises(ValueError):
                    job.call(tool,args)
            self.assertEqual(job.test_no,0)

    def test_missing_linux_and_macos_backends(self):
        for platform_name in ("Linux","Darwin","Windows"):
            with self.subTest(platform_name=platform_name),patch.object(sandbox.platform,"system",return_value=platform_name),patch.object(sandbox.shutil,"which",return_value=None):
                sandbox.isolation.cache_clear()
                self.assertEqual(sandbox.isolation(),"portable-temp")
                with self.assertRaises(ValueError):sandbox.isolation("strong")
        sandbox.isolation.cache_clear()

    def test_macos_selects_only_a_functioning_seatbelt(self):
        for status,name in ((0,"macos-seatbelt-temp"),(1,"portable-temp")):
            with patch.object(sandbox.platform,"system",return_value="Darwin"),patch.object(sandbox.shutil,"which",return_value="/usr/bin/sandbox-exec"),patch.object(sandbox.subprocess,"run",return_value=subprocess.CompletedProcess([],status)):
                sandbox.isolation.cache_clear()
                self.assertEqual(sandbox.isolation(),name)
        sandbox.isolation.cache_clear()


if __name__=="__main__":
    unittest.main()
