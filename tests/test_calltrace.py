"""Test suite for calltrace.py CLI JSON error contract."""

import json
import os
import subprocess
import sys
import unittest

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(TOOLS_DIR)
SRC_DIR = os.path.join(BASE_DIR, "src")


def _run(*args: str, cwd: str | None = None) -> subprocess.CompletedProcess[str]:
    py = os.path.join(SRC_DIR, "calltrace.py")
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


class TestCalltraceCLI(unittest.TestCase):
    def test_json_unknown_flag_returns_json_error(self):
        r = _run("--json", "--nope")
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("Unknown flag", data.get("error", ""))

    def test_json_invalid_depth_returns_json_error(self):
        r = _run("--json", "-d", "abc", "foo")
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("Invalid --depth value", data.get("error", ""))

    def test_json_missing_symbol_returns_json_error(self):
        r = _run("--json")
        self.assertEqual(1, r.returncode)
        data = json.loads(r.stdout)
        self.assertIn("Usage:", data.get("error", ""))


if __name__ == "__main__":
    unittest.main()
