#!/usr/bin/env python3
"""Test suite for tags.py CLI."""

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
    py = os.path.join(SRC_DIR, "tags.py")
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


class TestTagsCLI(unittest.TestCase):
    def test_json_root_does_not_leak_as_symbol(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as f:
                f.write("def foo():\n    return 1\n")
            r = _run("--json", "--root", tmp, cwd=tmp)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertIsInstance(data, dict)
            self.assertIn("foo", data)

    def test_json_root_equals_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as f:
                f.write("def foo():\n    return 1\n")
            r = _run(f"--root={tmp}", "--json", cwd=tmp)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertIn("foo", data)

    def test_json_missing_symbol_returns_json_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as f:
                f.write("def foo():\n    return 1\n")
            r = _run("nosuch", "--json", "--root", tmp, cwd=tmp)
            self.assertEqual(1, r.returncode)
            data = json.loads(r.stdout)
            self.assertEqual("nosuch", data.get("symbol"))
            self.assertEqual([], data.get("results"))
            self.assertEqual(0, data.get("count"))

    def test_json_lookup_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as f:
                f.write("def foo():\n    return 1\n")
            r = _run("foo", "--json", "--root", tmp, cwd=tmp)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertIsInstance(data, list)
            self.assertTrue(any(item.get("name") == "foo" for item in data))

    def test_max_files_value_not_treated_as_symbol(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as f:
                f.write("def foo():\n    return 1\n")
            r = _run("--json", "--max-files", "5", "--root", tmp, cwd=tmp)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertIn("foo", data)


if __name__ == "__main__":
    unittest.main()
