import json
import tempfile
import unittest
from pathlib import Path

import tool


class AdversarialInputTests(unittest.TestCase):
    def write(self, directory, name, text):
        path = Path(directory) / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_empty_answer_reports_all_sources_unreferenced(self):
        report = tool.analyze("", ["S1", "S2"])
        self.assertFalse(report["ok"])
        self.assertEqual(report["summary"]["citation_count"], 0)
        self.assertEqual(report["summary"]["unreferenced_count"], 2)
        self.assertEqual(report["unreferenced"], ["S1", "S2"])

    def test_boundary_citations_keep_exact_spans(self):
        report = tool.analyze("[S1] middle [MISSING]", ["S1"])
        self.assertEqual(report["summary"]["missing_count"], 1)
        missing = report["missing"][0]
        self.assertEqual((missing["start"], missing["end"]), (12, 21))
        self.assertIn("[MISSING]", missing["context"])

    def test_empty_manifest_file_is_useful_cli_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            answer = self.write(tmp, "answer.txt", "Uses [S1]")
            manifest = self.write(tmp, "manifest.json", "  \n")
            code = tool.main([answer, manifest])
        self.assertEqual(code, 2)

    def test_rejects_malformed_and_duplicate_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_json = self.write(tmp, "bad.json", "{not json")
            dupes = self.write(tmp, "dupes.json", json.dumps(["S1", "S1"]))
            with self.assertRaisesRegex(tool.InputError, "not valid JSON"):
                tool.load_manifest(bad_json)
            with self.assertRaisesRegex(tool.InputError, "duplicate source IDs: S1"):
                tool.load_manifest(dupes)

    def test_rejects_empty_or_unsupported_source_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = self.write(tmp, "empty.json", json.dumps({"sources": [{"id": " "}]}))
            odd = self.write(tmp, "odd.json", json.dumps(["S 1"]))
            with self.assertRaisesRegex(tool.InputError, "non-empty string"):
                tool.load_manifest(empty)
            with self.assertRaisesRegex(tool.InputError, "unsupported characters"):
                tool.load_manifest(odd)


if __name__ == "__main__":
    unittest.main()
