"""Test suite for graph.py JSON error contract."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(TOOLS_DIR)
SRC_DIR = os.path.join(BASE_DIR, "src")


def _run(*args: str, cwd: str | None = None) -> subprocess.CompletedProcess[str]:
    py = os.path.join(SRC_DIR, "graph.py")
    return subprocess.run(
        [sys.executable, py, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=cwd or SRC_DIR,
        timeout=60,
        check=False,
    )


class TestGraphJsonErrors(unittest.TestCase):
    def test_json_missing_root_returns_json_error(self):
        missing = os.path.join(tempfile.gettempdir(), "graph-definitely-missing-dir-xyz")
        if os.path.exists(missing):
            self.skipTest("unexpected existing path")
        r = _run("--json", "--root", missing)
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("Root directory not found", data.get("error", ""))
        self.assertEqual(missing, data.get("root"))

    def test_json_missing_file_arg_returns_json_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = _run("--json", "nope_missing_file.py", "--root", tmp)
            self.assertEqual(1, r.returncode)
            data = json.loads(r.stdout)
            self.assertIn("File not found", data.get("error", ""))
            self.assertEqual("nope_missing_file.py", data.get("file"))

    def test_missing_root_plain_error(self):
        missing = os.path.join(tempfile.gettempdir(), "graph-definitely-missing-dir-xyz")
        if os.path.exists(missing):
            self.skipTest("unexpected existing path")
        r = _run("--root", missing)
        self.assertEqual(1, r.returncode)
        self.assertIn("Root directory not found", r.stderr)
        self.assertEqual("", r.stdout.strip())


if __name__ == "__main__":
    unittest.main()
