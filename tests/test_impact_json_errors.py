"""Test suite for impact.py JSON error contract on missing/bad args."""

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
    py = os.path.join(SRC_DIR, "impact.py")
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


class TestImpactJsonErrors(unittest.TestCase):
    def test_json_no_args_returns_json_error(self):
        r = _run("--json")
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("error", data)
        self.assertTrue(data["error"])

    def test_json_def_missing_symbol_returns_json_error(self):
        r = _run("--json", "def")
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("usage: impact def <symbol>", data.get("error", ""))

    def test_json_file_missing_path_returns_json_error(self):
        missing = os.path.join(tempfile.gettempdir(), "nope-impact-missing-xyz.py")
        r = _run("--json", "file", missing)
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("File not found", data.get("error", ""))

    def test_no_args_plain_keeps_usage(self):
        r = _run()
        self.assertEqual(0, r.returncode)
        self.assertIn("impact", (r.stdout + r.stderr).lower())
        self.assertEqual("", r.stderr.strip())


if __name__ == "__main__":
    unittest.main()
