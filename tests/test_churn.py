"""Test suite for churn.py CLI."""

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
    py = os.path.join(SRC_DIR, "churn.py")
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


class TestChurnCLI(unittest.TestCase):
    def test_json_non_git_repo_returns_json_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = _run("--json", "--root", tmp, cwd=tmp)
            self.assertEqual(1, r.returncode)
            data = json.loads(r.stdout)
            self.assertEqual("Not a git repository", data.get("error"))
            self.assertEqual(tmp, data.get("root"))

    def test_json_missing_dir_returns_json_error(self):
        missing = os.path.join(tempfile.gettempdir(), "churn-definitely-missing-dir-xyz")
        if os.path.exists(missing):
            self.skipTest("unexpected existing path")
        r = _run("--json", "--root", missing)
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("Directory not found", data.get("error", ""))
        self.assertEqual(missing, data.get("root"))

    def test_unknown_arg_returns_nonzero_usage(self):
        r = _run("--bogus")
        self.assertNotEqual(0, r.returncode)
        out = (r.stdout + r.stderr).lower()
        self.assertIn("usage", out)

    def test_invalid_numeric_arg_returns_nonzero_usage(self):
        r = _run("-n", "abc")
        self.assertNotEqual(0, r.returncode)
        out = (r.stdout + r.stderr).lower()
        self.assertTrue("usage" in out or "invalid" in out)


if __name__ == "__main__":
    unittest.main()
