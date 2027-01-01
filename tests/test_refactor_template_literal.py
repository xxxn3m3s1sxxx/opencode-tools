"""Regression tests for refactor.py template literal stripping."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(TOOLS_DIR)
SRC_DIR = os.path.join(BASE_DIR, "src")


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    py = os.path.join(SRC_DIR, "refactor.py")
    return subprocess.run(
        [sys.executable, py, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


class TestRefactorTemplateLiteral(unittest.TestCase):
    def test_template_text_after_expression_not_renamed(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.js")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(
                    "const foo = 1;\n"
                    "const s = `prefix ${x} foo suffix`;\n"
                    "console.log(foo);\n"
                )

            r = _run("foo", "bar", "--file", path, "--dry-run", "--json")
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            lines = [item["line"] for item in data["details"]]

            self.assertIn(1, lines)
            self.assertNotIn(2, lines)
            self.assertIn(3, lines)
            self.assertEqual(2, data["occurrences"])

    def test_template_expression_reference_still_renamed(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.js")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(
                    "const foo = 1;\n"
                    "const s = `hello ${foo} world`;\n"
                    "console.log(foo);\n"
                )

            r = _run("foo", "bar", "--file", path, "--dry-run", "--json")
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            lines = [item["line"] for item in data["details"]]

            self.assertEqual([1, 2, 3], lines)
            self.assertEqual(3, data["occurrences"])


if __name__ == "__main__":
    unittest.main()
