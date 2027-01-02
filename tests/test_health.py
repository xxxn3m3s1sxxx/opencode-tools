"""Test suite for health.py CLI."""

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
    py = os.path.join(SRC_DIR, "health.py")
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


class TestHealthCLI(unittest.TestCase):
    def test_json_missing_root_returns_json_error(self):
        missing = os.path.join(tempfile.gettempdir(), "health-definitely-missing-dir-xyz")
        if os.path.exists(missing):
            self.skipTest("unexpected existing path")
        r = _run("--json", "--root", missing)
        self.assertEqual(1, r.returncode)
        self.assertNotIn("Traceback", r.stderr)
        data = json.loads(r.stdout)
        self.assertIn("Directory not found", data.get("error", ""))
        self.assertEqual(missing, data.get("root"))

    def test_missing_root_plain_error(self):
        missing = os.path.join(tempfile.gettempdir(), "health-definitely-missing-dir-xyz")
        if os.path.exists(missing):
            self.skipTest("unexpected existing path")
        r = _run("--root", missing)
        self.assertEqual(1, r.returncode)
        self.assertIn("Directory not found", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_unknown_arg_returns_nonzero_usage(self):
        r = _run("--quick", "--bogus")
        self.assertNotEqual(0, r.returncode)
        out = (r.stdout + r.stderr).lower()
        self.assertTrue("usage" in out or "unknown" in out or "invalid" in out)

    def test_missing_root_value_returns_nonzero_usage(self):
        r = _run("--quick", "--root")
        self.assertNotEqual(0, r.returncode)
        out = (r.stdout + r.stderr).lower()
        self.assertTrue("usage" in out or "missing" in out or "root" in out)
        self.assertNotIn("traceback", out)

    def test_quick_flag_still_runs(self):
        r = _run("--quick", "--root", BASE_DIR)
        self.assertEqual(0, r.returncode, msg=r.stderr[-500:])
        self.assertNotIn("Traceback", r.stderr)

    def test_root_with_value_still_runs(self):
        r = _run("--quick", "--root", SRC_DIR)
        self.assertEqual(0, r.returncode, msg=r.stderr[-500:])
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
