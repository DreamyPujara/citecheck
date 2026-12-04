import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

import tool


class CitationReportTests(unittest.TestCase):
    def test_analyze_reports_missing_duplicate_and_unreferenced_with_spans(self):
        answer = "Alpha is supported [S1]. Beta claims [BAD]. Again [S1]."
        report = tool.analyze(answer, ["S1", "S2"])
        self.assertFalse(report["ok"])
        self.assertEqual(report["summary"]["citation_count"], 3)
        self.assertEqual([m["id"] for m in report["missing"]], ["BAD"])
        self.assertIn("S1", report["duplicates"])
        self.assertEqual(len(report["duplicates"]["S1"]), 2)
        self.assertEqual(report["unreferenced"], ["S2"])
        bad = report["missing"][0]
        self.assertEqual(answer[bad["start"]:bad["end"]], "[BAD]")
        self.assertIn("Beta", bad["context"])

    def test_ok_when_each_manifest_source_is_cited_once(self):
        report = tool.analyze("One [A-1] and two [B_2].", ["A-1", "B_2"])
        self.assertTrue(report["ok"])
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["duplicates"], {})
        self.assertEqual(report["unreferenced"], [])

    def test_cli_outputs_json_and_nonzero_for_issues(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            answer = root / "answer.txt"
            manifest = root / "manifest.json"
            answer.write_text("Uses [S1] and unknown [NOPE].", encoding="utf-8")
            manifest.write_text(json.dumps({"sources": [{"id": "S1"}, {"id": "S2"}]}), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "tool.py", str(answer), str(manifest)],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        self.assertEqual(proc.returncode, 1)
        data = json.loads(proc.stdout)
        self.assertEqual(data["missing"][0]["id"], "NOPE")
        self.assertEqual(data["unreferenced"], ["S2"])
        self.assertEqual(proc.stderr, "")


if __name__ == "__main__":
    unittest.main()
