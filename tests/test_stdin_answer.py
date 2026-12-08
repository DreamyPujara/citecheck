import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import tool


class StdinAnswerTests(unittest.TestCase):
    def test_dash_reads_answer_from_stdin(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            manifest.write_text('["S1"]', encoding="utf-8")
            old_stdin = sys.stdin
            sys.stdin = io.StringIO("A piped answer cites [S1].\n")
            out = io.StringIO()
            try:
                with redirect_stdout(out):
                    code = tool.main(["-", str(manifest)])
            finally:
                sys.stdin = old_stdin

        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertTrue(report["ok"])
        self.assertEqual(report["summary"]["citation_count"], 1)
        self.assertEqual(report["unreferenced"], [])


if __name__ == "__main__":
    unittest.main()
