import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from repo_duty.__main__ import inspect_incident


class IncidentStatusTest(unittest.TestCase):
    def test_finished_repair_shows_tests_in_order(self):
        incident = Path(__file__).resolve().parents[1] / "evidence/generic/replace"
        output = inspect_incident(incident)
        self.assertEqual(output.splitlines()[0], "committed")
        tests = [line.split()[:2] for line in output.splitlines() if line.startswith(("FAIL", "PASS"))]
        self.assertEqual(tests, [["FAIL", "reported"], ["PASS", "original"], ["PASS", "reported"]])
        self.assertIn("9f7875d88e0c358b3b8974f7d68319d72752cdd5", output)

    def test_unfinished_event_and_stop_request(self):
        with TemporaryDirectory() as temp:
            incident = Path(temp)
            trigger = {"type": "trigger", "assignment": "docs", "mode": "live", "file": "ticket.md"}
            (incident / "trace.jsonl").write_bytes(json.dumps(trigger).encode() + b'\n{"type":')
            self.assertIn("no final result recorded", inspect_incident(incident))
            (incident / "STOP").touch()
            self.assertIn("stop requested", inspect_incident(incident))

    def test_non_incident_directory(self):
        with TemporaryDirectory() as temp, self.assertRaisesRegex(ValueError, "No Repo Duty trace"):
            inspect_incident(Path(temp))
