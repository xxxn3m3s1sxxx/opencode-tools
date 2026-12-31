#!/usr/bin/env python3
"""Test suite for search.py — grep wrapper with rich output formatting."""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from search import _match_glob, _parse_rg_output, main

TEST_FILES = {
    "main.py": """\
def greet(name):
    print(f"Hello, {name}!")
    return True

def main():
    greet("world")

class Runner:
    def run(self):
        return main()
""",
    "utils.py": """\
import os
import sys

def helper():
    return 42

# TODO: optimize this
""",
    "data.json": """\
{"key": "value", "hello": "world"}
""",
    "sub/mod.py": """\
def sub_func():
    pass
""",
}


def _run(args):
    old_argv = sys.argv
    old_stdout = sys.stdout
    try:
        sys.argv = ["search"] + args
        from io import StringIO

        sys.stdout = StringIO()
        try:
            exit_code = main()
        except SystemExit as e:
            exit_code = e.code or 0
        output = sys.stdout.getvalue()
        return exit_code, output
    finally:
        sys.stdout = old_stdout
        sys.argv = old_argv


class TestMatchGlob(unittest.TestCase):
    def test_exact_extension(self):
        self.assertTrue(_match_glob("main.py", "*.py"))
        self.assertFalse(_match_glob("main.ts", "*.py"))

    def test_wildcard(self):
        self.assertTrue(_match_glob("test_main.py", "test_*"))
        self.assertTrue(_match_glob("test_main.py", "*main*"))

    def test_no_wildcard(self):
        self.assertTrue(_match_glob("main.py", ".py"))
        self.assertFalse(_match_glob("main.ts", ".py"))


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        for name, content in TEST_FILES.items():
            fpath = os.path.join(self.tmpdir, name)
            os.makedirs(os.path.dirname(fpath), exist_ok=True)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_simple_pattern(self):
        code, out = _run(["def", self.tmpdir])
        self.assertEqual(code, 0)
        self.assertIn("match", out.lower())

    def test_nonexistent_path(self):
        code, _out = _run(["foo", "/nonexistent/path"])
        self.assertEqual(code, 1)

    def test_no_matches(self):
        code, _out = _run(["XYZZYX_NONEXISTENT_12345", self.tmpdir])
        self.assertEqual(code, 1)

    def test_json(self):
        code, out = _run(["--json", "def", self.tmpdir])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertIn("results", data)
        self.assertGreaterEqual(data["count"], 1)

    def test_json_no_matches(self):
        code, out = _run(["--json", "XYZZYX_NONEXISTENT", self.tmpdir])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["count"], 0)

    def test_include_filter(self):
        code, out = _run(["--include", "*.py", "def", self.tmpdir])
        self.assertEqual(code, 0)
        self.assertNotIn("data.json", out)

    def test_multiple_matches(self):
        code, out = _run(["def", self.tmpdir])
        self.assertEqual(code, 0)
        # Should find def in main.py and sub/mod.py
        self.assertIn("main.py", out)

    def test_help(self):
        _code, out = _run(["--help"])
        self.assertIn("search", out.lower())

    def test_version(self):
        code, out = _run(["--version"])
        self.assertEqual(code, 0)
        self.assertIn("0.5.3", out)

    def test_unknown_flag(self):
        code, _out = _run(["--bogus"])
        self.assertEqual(code, 1)

    def test_no_args(self):
        code, _out = _run([])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()


class TestSearchRgAndSchema(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        for name, content in TEST_FILES.items():
            fpath = os.path.join(self.tmpdir, name)
            os.makedirs(os.path.dirname(fpath), exist_ok=True)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
        self.single = os.path.join(self.tmpdir, "main.py")

    def tearDown(self):
        import shutil as _shutil

        _shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _run_capture(self, args):
        old_argv = sys.argv
        out = io.StringIO()
        err = io.StringIO()
        try:
            sys.argv = ["search"] + args
            with redirect_stdout(out), redirect_stderr(err):
                try:
                    code = main()
                except SystemExit as e:
                    code = e.code or 0
            return code, out.getvalue(), err.getvalue()
        finally:
            sys.argv = old_argv

    def test_parse_rg_output_match_and_context(self):
        # Single-file match line (rg -H format)
        out = "C:\\foo\\bar.py:33:def _has_rg() -> bool:\n"
        rows = _parse_rg_output(out, 0)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["file"], "C:\\foo\\bar.py")
        self.assertEqual(rows[0]["line"], 33)
        self.assertEqual(rows[0]["match"], "def _has_rg() -> bool:")
        self.assertEqual(rows[0]["context_before"], [])
        self.assertEqual(rows[0]["context_after"], [])
        self.assertFalse(rows[0]["is_context"])

        # Context lines and separator
        out2 = (
            "src/search.py-31-\n"
            "src/search.py-32-\n"
            "src/search.py:33:def _has_rg() -> bool:\n"
            "src/search.py-34-    try:\n"
            "--\n"
            "src/search.py:50:    return _has_rg()\n"
        )
        rows2 = _parse_rg_output(out2, 2)
        self.assertEqual(len(rows2), 2)
        self.assertEqual(rows2[0]["line"], 33)
        self.assertEqual(rows2[0]["context_before"], ["", ""])  # lines 31,32 stripped only by parser? keep content
        self.assertEqual(rows2[0]["context_after"], ["    try:"])
        self.assertEqual(rows2[1]["line"], 50)
        self.assertEqual(rows2[1]["match"], "    return _has_rg()")

    def test_rg_path_single_file_mock(self):
        fake = mock.Mock()
        fake.returncode = 0
        fake.stdout = f"{self.single}:2:    print(f\"Hello, {{name}}!\")\n"
        fake.stderr = ""
        with mock.patch("search._has_rg", return_value=True), mock.patch("search.subprocess.run", return_value=fake) as run_mock:
            code, out, _err = self._run_capture(["--json", "Hello", self.single])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertGreaterEqual(data["count"], 1)
        cmd = run_mock.call_args[0][0]
        self.assertIn("-H", cmd)
        self.assertIn("-e", cmd)
        self.assertIn("Hello", cmd)
        self.assertIn("--", cmd)
        # path after --
        dash_idx = cmd.index("--")
        self.assertEqual(cmd[dash_idx + 1], self.single)
        # pattern after -e
        e_idx = cmd.index("-e")
        self.assertEqual(cmd[e_idx + 1], "Hello")
        r = data["results"][0]
        self.assertEqual(set(r.keys()), {"file", "line", "match", "context_before", "context_after", "is_context"})

    @unittest.skipUnless(shutil.which("rg"), "rg not installed")
    def test_single_file_rg_end_to_end(self):
        with mock.patch("search._has_rg", return_value=True):
            code, out, _err = self._run_capture(["--json", "def greet", self.single])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertGreaterEqual(data["count"], 1)
        self.assertTrue(any("def greet" in r["match"] for r in data["results"]))
        for r in data["results"]:
            self.assertEqual(set(r.keys()), {"file", "line", "match", "context_before", "context_after", "is_context"})

    def test_single_file_py_fallback_schema_and_parity(self):
        # python fallback on same single file
        with mock.patch("search._has_rg", return_value=False):
            code_py, out_py, _err_py = self._run_capture(["--json", "def greet", self.single])
        self.assertEqual(code_py, 0)
        data_py = json.loads(out_py)
        self.assertGreaterEqual(data_py["count"], 1)
        for r in data_py["results"]:
            self.assertEqual(set(r.keys()), {"file", "line", "match", "context_before", "context_after", "is_context"})
            self.assertNotIn("context", r)
            self.assertIn(os.path.basename(self.single), r["file"])
            self.assertIsInstance(r["match"], str)

        # compare with rg path when available
        if shutil.which("rg"):
            with mock.patch("search._has_rg", return_value=True):
                code_rg, out_rg, _err_rg = self._run_capture(["--json", "def greet", self.single])
            self.assertEqual(code_rg, 0)
            data_rg = json.loads(out_rg)
            self.assertEqual(data_rg["count"], data_py["count"])
            rg_tuples = sorted((r["line"], r["match"]) for r in data_rg["results"])
            py_tuples = sorted((r["line"], r["match"]) for r in data_py["results"])
            self.assertEqual(rg_tuples, py_tuples)
            for r in data_rg["results"]:
                self.assertEqual(set(r.keys()), {"file", "line", "match", "context_before", "context_after", "is_context"})

    def test_dash_pattern_with_double_dash(self):
        fpath = os.path.join(self.tmpdir, "cmake.txt")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write("-DCMAKE_BUILD_TYPE=Release\n")
        code, out, err = self._run_capture(["--json", "--", "-DCMAKE", fpath])
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual(data["count"], 1)
        self.assertIn("-DCMAKE_BUILD_TYPE=Release", data["results"][0]["match"])

        # unknown flag without -- must still fail
        code2, _out2, _err2 = self._run_capture(["--bogus"])
        self.assertEqual(code2, 1)

    def test_rg_error_rc2_not_silenced(self):
        fake = mock.Mock()
        fake.returncode = 2
        fake.stdout = ""
        fake.stderr = "regex parse error: unclosed group"
        with mock.patch("search._has_rg", return_value=True), mock.patch("search.subprocess.run", return_value=fake):
            code, out, err = self._run_capture(["--json", "(", self.single])
        self.assertEqual(code, 1)
        self.assertNotIn('"count": 0', out)
        self.assertIn("regex", (err + out).lower())

    def test_directory_rg_and_py_parity(self):
        # python fallback
        with mock.patch("search._has_rg", return_value=False):
            code_py, out_py, _ = self._run_capture(["--json", "def", self.tmpdir])
        self.assertEqual(code_py, 0)
        data_py = json.loads(out_py)
        py_files = sorted({os.path.basename(r["file"]) for r in data_py["results"]})
        self.assertIn("main.py", py_files)
        self.assertIn("mod.py", py_files)

        # rg path (real rg if present, else mocked realistic output is not needed for dir)
        if shutil.which("rg"):
            with mock.patch("search._has_rg", return_value=True):
                code_rg, out_rg, _ = self._run_capture(["--json", "def", self.tmpdir])
            self.assertEqual(code_rg, 0)
            data_rg = json.loads(out_rg)
            rg_files = sorted({os.path.basename(r["file"]) for r in data_rg["results"]})
            self.assertEqual(rg_files, py_files)
