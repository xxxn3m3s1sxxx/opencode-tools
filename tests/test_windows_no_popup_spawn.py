"""Regression test: no console-window popups on Windows subprocess spawns.

Covers Issue #50 acceptance criteria:
- all plugin spawnSync() calls pass windowsHide: true
- all listed production subprocess.run() calls pass platform-safe creationflags
- POSIX path is safe (no AttributeError, creationflags == 0)
- Windows path passes CREATE_NO_WINDOW (creationflags != 0) without real subprocesses
"""

from __future__ import annotations

import ast
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
PLUGINS = BASE / "plugins"
SRC = BASE / "src"

sys.path.insert(0, str(SRC))

PY_FILES_WITH_SUBPROCESS_RUN = [
    "changelog.py",
    "check.py",
    "churn.py",
    "fmt.py",
    "health.py",
    "impact.py",
    "lint.py",
    "report.py",
    "search.py",
    "snapshot.py",
    "verify.py",
]


def _ts_spawn_calls_without_windowshide(text: str) -> list[str]:
    """Return spawnSync call snippets that do not include windowsHide: true."""
    missing: list[str] = []
    i = 0
    needle = "spawnSync("
    while True:
        start = text.find(needle, i)
        if start == -1:
            break
        # skip import lines/comments by looking backward on the same line
        line_start = text.rfind("\n", 0, start) + 1
        prefix = text[line_start:start].strip()
        if prefix.startswith("import ") or prefix.startswith("//"):
            i = start + len(needle)
            continue
        depth = 0
        end = start
        for j in range(start, len(text)):
            ch = text[j]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    end = j + 1
                    break
        snippet = text[start:end]
        if "windowsHide" not in snippet:
            missing.append(snippet[:200])
        i = end or (start + len(needle))
    return missing


def _subprocess_run_calls_missing_creationflags(text: str) -> list[tuple[int, str]]:
    tree = ast.parse(text)
    missing: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        is_run = (
            (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "subprocess" and func.attr == "run")
            or (isinstance(func, ast.Name) and func.id == "run")
        )
        if not is_run:
            continue
        has_creationflags = any(kw.arg == "creationflags" for kw in node.keywords)
        if not has_creationflags:
            missing.append((getattr(node, "lineno", -1), "subprocess.run"))
    return missing


class TestNoPopupSpawnFlags(unittest.TestCase):
    def test_all_plugin_spawnSync_calls_have_windowsHide(self):
        missing: dict[str, list[str]] = {}
        for path in sorted(PLUGINS.glob("*.ts")):
            text = path.read_text(encoding="utf-8")
            bad = _ts_spawn_calls_without_windowshide(text)
            if bad:
                missing[path.name] = bad
        self.assertEqual({}, missing, f"spawnSync calls without windowsHide: {missing}")

    def test_spawnSync_call_count_is_22(self):
        # Guard against accidental duplication/removal while fixing flags.
        total = 0
        for path in sorted(PLUGINS.glob("*.ts")):
            text = path.read_text(encoding="utf-8")
            i = 0
            while True:
                start = text.find("spawnSync(", i)
                if start == -1:
                    break
                line_start = text.rfind("\n", 0, start) + 1
                prefix = text[line_start:start].strip()
                if not (prefix.startswith("import ") or prefix.startswith("//")):
                    total += 1
                i = start + len("spawnSync(")
        self.assertEqual(22, total)

    def test_listed_python_subprocess_run_calls_have_creationflags(self):
        missing: dict[str, list[tuple[int, str]]] = {}
        for name in PY_FILES_WITH_SUBPROCESS_RUN:
            text = (SRC / name).read_text(encoding="utf-8")
            bad = _subprocess_run_calls_missing_creationflags(text)
            if bad:
                missing[name] = bad
        self.assertEqual({}, missing, f"subprocess.run without creationflags: {missing}")

    def test_creationflags_uses_safe_windows_ternary(self):
        # No unguarded subprocess.CREATE_NO_WINDOW access.
        for name in PY_FILES_WITH_SUBPROCESS_RUN:
            text = (SRC / name).read_text(encoding="utf-8")
            self.assertNotIn("creationflags=subprocess.CREATE_NO_WINDOW", text.replace(" ", ""), name)
            self.assertIn('creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)', text, name)

    def test_runtime_creationflags_non_nt_is_zero_no_real_subprocess(self):
        # Simulated POSIX: no AttributeError, creationflags == 0, no real process started.
        import subprocess
        import churn

        fake = subprocess.CompletedProcess(args=["git"], returncode=0, stdout="ok\n", stderr="")
        with mock.patch.object(subprocess, "run", return_value=fake) as run_mock:
            with mock.patch.object(churn.os, "name", "posix"):
                out = churn._run(["git", "status"], cwd=".")
        self.assertEqual("ok\n", out)
        self.assertTrue(run_mock.called)
        kwargs = run_mock.call_args.kwargs
        self.assertIn("creationflags", kwargs)
        self.assertEqual(0, kwargs["creationflags"])

    def test_runtime_creationflags_nt_is_nonzero_no_real_subprocess(self):
        # Simulated Windows: creationflags != 0, no real process started.
        import subprocess
        import churn

        fake = subprocess.CompletedProcess(args=["git"], returncode=0, stdout="ok\n", stderr="")
        sentinel = 0x08000000  # CREATE_NO_WINDOW
        with mock.patch.object(subprocess, "run", return_value=fake) as run_mock:
            with mock.patch.object(churn.os, "name", "nt"):
                with mock.patch.object(subprocess, "CREATE_NO_WINDOW", sentinel, create=True):
                    out = churn._run(["git", "status"], cwd=".")
        self.assertEqual("ok\n", out)
        self.assertTrue(run_mock.called)
        kwargs = run_mock.call_args.kwargs
        self.assertIn("creationflags", kwargs)
        self.assertEqual(sentinel, kwargs["creationflags"])
        self.assertNotEqual(0, kwargs["creationflags"])


if __name__ == "__main__":
    unittest.main()
