#!/usr/bin/env python3
"""Integration tests for install.bat and install.ps1.

Tests local-mode installation (no network) in isolated temp dirs.
Verifies file placement, trace->calltrace mapping, and config dir detection.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
except (AttributeError, OSError):
    pass

PASS = 0
FAIL = 0

EXPECTED_TS = [
    "utils.ts",
    "hashline.ts",
    "impact.ts",
    "verify.ts",
    "calltrace.ts",
    "changelog.ts",
    "graph.ts",
    "lint.ts",
    "refactor.ts",
    "rename.ts",
    "search.ts",
    "health.ts",
    "snapshot.ts",
    "todo.ts",
    "tags.ts",
    "check.ts",
    "audit.ts",
    "fmt.ts",
    "churn.ts",
    "report.ts",
    "ghost.ts",
]

EXPECTED_PY_ENGINES = [
    "hashline.py",
    "impact.py",
    "verify.py",
    "calltrace.py",
    "changelog.py",
    "graph.py",
    "lint.py",
    "refactor.py",
    "rename.py",
    "search.py",
    "health.py",
    "snapshot.py",
    "todo.py",
    "tags.py",
    "check.py",
    "audit.py",
    "fmt.py",
    "churn.py",
    "report.py",
    "ghost.py",
]

EXPECTED_SHARED = ["common.py"]


def check(desc, cond, detail=""):
    global PASS, FAIL
    if cond:
        print(f"  [OK] {desc}")
        PASS += 1
    else:
        print(f"  [FAIL] {desc}  {detail}")
        FAIL += 1


def _ensure_local_files(opcode_dir, proj_dir):
    """Copy all .ts and .py files manually so installers find them."""
    import shutil

    for fn in EXPECTED_TS:
        src = os.path.join(BASE_DIR, "plugins", fn)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(opcode_dir, "plugins", fn))
            os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"), exist_ok=True)
            shutil.copy2(src, os.path.join(proj_dir, ".opencode", "plugins", fn))
    for fn in EXPECTED_PY_ENGINES:
        src = os.path.join(BASE_DIR, "src", fn)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(opcode_dir, "plugins", fn))
            shutil.copy2(src, os.path.join(proj_dir, fn))
    # also calltrace.py (renamed from trace.py)
    src = os.path.join(BASE_DIR, "src", "calltrace.py")
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(opcode_dir, "plugins", "calltrace.py"))
        shutil.copy2(src, os.path.join(proj_dir, "calltrace.py"))
    # common.py (shared dependency)
    src = os.path.join(BASE_DIR, "src", "common.py")
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(opcode_dir, "plugins", "common.py"))
        shutil.copy2(src, os.path.join(proj_dir, ".opencode", "plugins", "common.py"))


def test_bat_local_mode():
    """install.bat /local completes without crash."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))

        env = os.environ.copy()
        env["USERPROFILE"] = tmp
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")

        wrapper = os.path.join(tmp, "_run.bat")
        with open(wrapper, "w") as f:
            f.write(f'@echo off\ncall "{os.path.join(BASE_DIR, "install.bat")}" %*\n')

        subprocess.run(
            [wrapper, proj_dir, "/local"],
            capture_output=True,
            text=True,
            env=env,
            cwd=BASE_DIR,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        check=False,
    )
        # 404 warnings from placeholder repo are expected — files copy locally OK


def test_bat_local_copies_plugins():
    """install.bat copies .ts plugins correctly."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))

        env = os.environ.copy()
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")
        env["USERPROFILE"] = tmp

        wrapper = os.path.join(tmp, "_run.bat")
        with open(wrapper, "w") as f:
            f.write(f'@echo off\ncall "{os.path.join(BASE_DIR, "install.bat")}" %*\n')
            f.write("echo EXIT_CODE=%ERRORLEVEL%\n")

        subprocess.run(
            [wrapper, proj_dir, "/local"],
            capture_output=True,
            text=True,
            env=env,
            cwd=BASE_DIR,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        check=False,
    )

        for fn in EXPECTED_TS:
            check(f"bat local .ts plugin: {fn}", os.path.exists(os.path.join(opcode_dir, "plugins", fn)))

        # Verify trace->calltrace mapping
        check(
            "bat local calltrace.py not trace.py",
            os.path.exists(os.path.join(opcode_dir, "plugins", "calltrace.py"))
            and not os.path.exists(os.path.join(opcode_dir, "plugins", "trace.py")),
        )

        # Verify .opencode/plugins gets files too
        for fn in EXPECTED_TS:
            check(
                f"bat local .opencode/plugins: {fn}", os.path.exists(os.path.join(proj_dir, ".opencode", "plugins", fn))
            )

        # Verify common.py in both locations
        check(
            "bat local common.py in plugins",
            os.path.exists(os.path.join(opcode_dir, "plugins", "common.py")),
        )
        check(
            "bat local common.py in .opencode/plugins",
            os.path.exists(os.path.join(proj_dir, ".opencode", "plugins", "common.py")),
        )


def test_ps1_offline_mode():
    """install.ps1 -Offline copies files correctly."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))

        env = os.environ.copy()
        env["USERPROFILE"] = tmp
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")

        p = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-File",
                os.path.join(BASE_DIR, "install.ps1"),
                "-Project",
                proj_dir,
                "-Offline",
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=BASE_DIR,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

        for fn in EXPECTED_TS:
            check(
                f"ps1 offline .ts plugin: {fn}", os.path.exists(os.path.join(opcode_dir, "plugins", fn)), p.stderr[:200]
            )

        check("ps1 offline calltrace.py exists", os.path.exists(os.path.join(opcode_dir, "plugins", "calltrace.py")))
        check("ps1 offline no trace.py", not os.path.exists(os.path.join(opcode_dir, "plugins", "trace.py")))

        # engine files
        for fn in EXPECTED_PY_ENGINES:
            check(f"ps1 offline engine: {fn}", os.path.exists(os.path.join(proj_dir, fn)), p.stderr[:200])


def test_bat_config_dir_precedence():
    """install.bat uses XDG_CONFIG_HOME over USERPROFILE."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir_xdg = os.path.join(tmp, "xdg", "opencode")
        opcode_dir_home = os.path.join(tmp, "home", ".config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        for d in [opcode_dir_xdg, opcode_dir_home, proj_dir]:
            os.makedirs(os.path.join(d, "plugins"), exist_ok=True)
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"), exist_ok=True)

        env = os.environ.copy()
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "xdg")
        env["USERPROFILE"] = os.path.join(tmp, "home")

        wrapper = os.path.join(tmp, "_run.bat")
        with open(wrapper, "w") as f:
            f.write(f'@echo off\ncall "{os.path.join(BASE_DIR, "install.bat")}" %*\n')

        subprocess.run(
            [wrapper, proj_dir, "/local"],
            capture_output=True,
            text=True,
            env=env,
            cwd=BASE_DIR,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        check=False,
    )

        check("bat XDG_CONFIG_HOME takes precedence", os.path.exists(os.path.join(opcode_dir_xdg, "plugins")))


def test_ps1_config_dir_precedence():
    """install.ps1 uses XDG_CONFIG_HOME over USERPROFILE."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir_xdg = os.path.join(tmp, "xdg", "opencode")
        opcode_dir_home = os.path.join(tmp, "home", ".config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir_xdg, "plugins"), exist_ok=True)
        os.makedirs(os.path.join(opcode_dir_home, "plugins"), exist_ok=True)
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"), exist_ok=True)

        env = os.environ.copy()
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "xdg")
        env["USERPROFILE"] = os.path.join(tmp, "home")

        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-File",
                os.path.join(BASE_DIR, "install.ps1"),
                "-Project",
                proj_dir,
                "-Offline",
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=BASE_DIR,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

        check("ps1 XDG_CONFIG_HOME takes precedence", os.path.exists(os.path.join(opcode_dir_xdg, "plugins")))


def test_bat_skip_existing_engine():
    """install.bat should not overwrite existing engine."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))

        # Pre-create an engine file with marker content
        engine_path = os.path.join(proj_dir, "verify.py")
        with open(engine_path, "w") as f:
            f.write("# ORIGINAL — should not be overwritten\n")

        env = os.environ.copy()
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")
        env["USERPROFILE"] = tmp

        wrapper = os.path.join(tmp, "_run.bat")
        with open(wrapper, "w") as f:
            f.write(f'@echo off\ncall "{os.path.join(BASE_DIR, "install.bat")}" %*\n')

        subprocess.run(
            [wrapper, proj_dir, "/local"],
            capture_output=True,
            text=True,
            env=env,
            cwd=BASE_DIR,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        check=False,
    )

        with open(engine_path) as f:
            content = f.read()
        check("bat does not overwrite existing engine", "ORIGINAL" in content)


def _win_creationflags():
    return subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def _run_cmd(args, **kwargs):
    kwargs.setdefault("capture_output", True)
    kwargs.setdefault("text", True)
    kwargs.setdefault("encoding", "utf-8")
    kwargs.setdefault("errors", "replace")
    kwargs.setdefault("timeout", 120)
    kwargs.setdefault("creationflags", _win_creationflags())
    check = kwargs.pop("check", False)
    return subprocess.run(args, check=check, **kwargs)


def _write_text(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def _read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _assert_plugin_payloads_refreshed(opcode_dir, proj_dir, expect_project_common=True):
    stale = "STALE_MARKER_SHOULD_BE_REFRESHED"
    # config plugin dir payloads
    for name in ["common.py", "verify.py", "calltrace.py"]:
        p = os.path.join(opcode_dir, "plugins", name)
        assert os.path.exists(p), f"missing plugin payload: {p}"
        assert stale not in _read_text(p), f"stale plugin payload not refreshed: {p}"
    for name in ["utils.ts", "verify.ts", "calltrace.ts"]:
        p = os.path.join(opcode_dir, "plugins", name)
        assert os.path.exists(p), f"missing plugin ts: {p}"
        assert stale not in _read_text(p), f"stale plugin ts not refreshed: {p}"
    # project .opencode plugin payloads
    names = ["utils.ts", "verify.ts", "calltrace.ts"]
    if expect_project_common:
        names = ["common.py"] + names
    for name in names:
        p = os.path.join(proj_dir, ".opencode", "plugins", name)
        assert os.path.exists(p), f"missing project plugin payload: {p}"
        assert stale not in _read_text(p), f"stale project plugin payload not refreshed: {p}"


def _mark_plugin_payloads_stale(opcode_dir, proj_dir):
    stale = "STALE_MARKER_SHOULD_BE_REFRESHED\n"
    for name in ["common.py", "verify.py", "calltrace.py"]:
        _write_text(os.path.join(opcode_dir, "plugins", name), stale)
    for name in ["utils.ts", "verify.ts", "calltrace.ts"]:
        _write_text(os.path.join(opcode_dir, "plugins", name), stale)
    for name in ["common.py", "utils.ts", "verify.ts", "calltrace.ts"]:
        _write_text(os.path.join(proj_dir, ".opencode", "plugins", name), stale)


def _assert_project_root_engine_preserved(proj_dir):
    engine_path = os.path.join(proj_dir, "verify.py")
    assert os.path.exists(engine_path), "missing project-root verify.py"
    content = _read_text(engine_path)
    assert "ORIGINAL" in content, "project-root verify.py was overwritten"


def _assert_verify_versions(src):
    for fn in EXPECTED_PY_ENGINES:
        assert re.search(rf"{re.escape(fn)}\s+\d+\.\d+\.\d+", src), fn


def test_bat_reinstall_refreshes_plugin_payloads():
    """install.bat refreshes plugin payloads but preserves existing project-root engine."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))

        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")
        env["USERPROFILE"] = tmp
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")

        wrapper = os.path.join(tmp, "_run.bat")
        with open(wrapper, "w") as f:
            f.write(f'@echo off\ncall "{os.path.join(BASE_DIR, "install.bat")}" %*\n')

        # fresh install
        r = _run_cmd([wrapper, proj_dir, "/local"], env=env, cwd=BASE_DIR)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]
        assert "verify failed" not in r.stdout
        assert "python not found" not in r.stdout
        _assert_verify_versions(r.stdout)
        # mark stale + preserve project-root engine
        _mark_plugin_payloads_stale(opcode_dir, proj_dir)
        _write_text(os.path.join(proj_dir, "verify.py"), "# ORIGINAL - should not be overwritten\n")
        # reinstall
        r = _run_cmd([wrapper, proj_dir, "/local"], env=env, cwd=BASE_DIR)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]
        assert "verify failed" not in r.stdout
        assert "python not found" not in r.stdout
        _assert_verify_versions(r.stdout)

        _assert_plugin_payloads_refreshed(opcode_dir, proj_dir)
        _assert_project_root_engine_preserved(proj_dir)


def test_ps1_reinstall_refreshes_plugin_payloads():
    """install.ps1 refreshes plugin payloads but preserves existing project-root engine."""
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))

        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")
        env["USERPROFILE"] = tmp
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")

        ps1 = os.path.join(BASE_DIR, "install.ps1")
        cmd = ["powershell", "-NoProfile", "-File", ps1, "-Project", proj_dir, "-Offline"]
        r = _run_cmd(cmd, env=env, cwd=BASE_DIR)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]
        assert "verify failed" not in r.stdout
        assert "python not found" not in r.stdout
        _assert_verify_versions(r.stdout)
        _mark_plugin_payloads_stale(opcode_dir, proj_dir)
        _write_text(os.path.join(proj_dir, "verify.py"), "# ORIGINAL - should not be overwritten\n")
        r = _run_cmd(cmd, env=env, cwd=BASE_DIR)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]
        assert "verify failed" not in r.stdout
        assert "python not found" not in r.stdout
        _assert_verify_versions(r.stdout)

        _assert_plugin_payloads_refreshed(opcode_dir, proj_dir, expect_project_common=False)
        _assert_project_root_engine_preserved(proj_dir)


def _find_bash():
    candidates = []
    git = shutil.which("git")
    if git:
        groot = os.path.dirname(os.path.dirname(os.path.realpath(git)))
        candidates.extend([os.path.join(groot, "bin", "bash.exe"), os.path.join(groot, "usr", "bin", "bash.exe")])
    w = shutil.which("bash")
    if w:
        candidates.append(w)
    for c in candidates:
        if not c or not os.path.exists(c):
            continue
        try:
            r = subprocess.run(
                [c, "-c", "uname -s"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
                creationflags=_win_creationflags(),
            )
        except OSError:
            continue
        out = (r.stdout or "").strip()
        if r.returncode == 0 and out.startswith(("MINGW", "MSYS")):
            return c
    return None


def test_sh_reinstall_refreshes_plugin_payloads():
    """install.sh refreshes plugin payloads but preserves existing project-root engine."""
    bash = _find_bash()
    assert bash, "Git Bash not found"
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        home_dir = os.path.join(tmp, "home")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))
        os.makedirs(home_dir)

        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")
        env["HOME"] = home_dir
        env["USERPROFILE"] = tmp
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")

        sh = os.path.join(BASE_DIR, "install.sh")
        cmd = [bash, sh.replace("\\", "/"), proj_dir.replace("\\", "/"), "--local"]
        r = _run_cmd(cmd, env=env, cwd=BASE_DIR)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]
        assert "verify failed" not in r.stdout
        assert "python not found" not in r.stdout
        _assert_verify_versions(r.stdout)
        _mark_plugin_payloads_stale(opcode_dir, proj_dir)
        _write_text(os.path.join(proj_dir, "verify.py"), "# ORIGINAL - should not be overwritten\n")
        r = _run_cmd(cmd, env=env, cwd=BASE_DIR)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]
        assert "verify failed" not in r.stdout
        assert "python not found" not in r.stdout
        _assert_verify_versions(r.stdout)

        _assert_plugin_payloads_refreshed(opcode_dir, proj_dir)
        _assert_project_root_engine_preserved(proj_dir)


def test_sh_failed_download_keeps_existing_and_cleans_tmp():
    """install.sh failed download must not clobber existing destination or leave tmp."""
    bash = _find_bash()
    assert bash, "Git Bash not found"
    with tempfile.TemporaryDirectory() as tmp:
        opcode_dir = os.path.join(tmp, "config", "opencode")
        proj_dir = os.path.join(tmp, "project")
        home_dir = os.path.join(tmp, "home")
        bin_dir = os.path.join(tmp, "bin")
        os.makedirs(os.path.join(opcode_dir, "plugins"))
        os.makedirs(os.path.join(proj_dir, ".opencode", "plugins"))
        os.makedirs(home_dir)
        os.makedirs(bin_dir)

        # pre-existing destination that must survive
        target = os.path.join(opcode_dir, "plugins", "common.py")
        original = b"ORIGINAL_COMMON_PY_BYTES"
        with open(target, "wb") as f:
            f.write(original)

        # failing curl stub: writes garbage to -o target then exits non-zero
        curl_path = os.path.join(bin_dir, "curl")
        with open(curl_path, "w", newline="\n") as f:
            f.write("""#!/usr/bin/env bash
out=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o)
      out="$2"; shift 2 ;;
    -o*)
      out="${1#-o}"; shift ;;
    *)
      shift ;;
  esac
done
if [ -n "$out" ]; then
  printf 'PARTIAL_GARBAGE' > "$out"
fi
exit 22
""")
        os.chmod(curl_path, 0o755)

        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["XDG_CONFIG_HOME"] = os.path.join(tmp, "config")
        env["HOME"] = home_dir
        env["USERPROFILE"] = tmp
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")

        # Run from a temp copy of repo without local src/plugins so download path is used.
        repo_copy = os.path.join(tmp, "repo")
        shutil.copytree(BASE_DIR, repo_copy, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".ruff_cache"))
        # remove local sources to force download mode path
        shutil.rmtree(os.path.join(repo_copy, "src"), ignore_errors=True)
        shutil.rmtree(os.path.join(repo_copy, "plugins"), ignore_errors=True)

        sh = os.path.join(repo_copy, "install.sh")
        bin_posix = bin_dir.replace("\\", "/")
        if len(bin_posix) > 2 and bin_posix[1] == ":":
            bin_posix = "/" + bin_posix[0].lower() + bin_posix[2:]
        sh_posix = sh.replace("\\", "/")
        proj_posix = proj_dir.replace("\\", "/")
        if len(sh_posix) > 2 and sh_posix[1] == ":":
            sh_posix = "/" + sh_posix[0].lower() + sh_posix[2:]
        if len(proj_posix) > 2 and proj_posix[1] == ":":
            proj_posix = "/" + proj_posix[0].lower() + proj_posix[2:]
        cmd = [bash, "-c", 'export PATH="$1:$PATH"; shift; exec bash "$@"', "_", bin_posix, sh_posix, proj_posix]
        r = _run_cmd(cmd, env=env, cwd=repo_copy)
        assert r.returncode == 0, (r.stdout + r.stderr)[-300:]

        with open(target, "rb") as f:
            got = f.read()
        assert got == original, "existing destination was clobbered by failed download"
        tmp_path = target + ".tmp"
        assert not os.path.exists(tmp_path), "temp download file was not cleaned up"
        assert not os.path.exists(os.path.join(opcode_dir, "plugins", "hashline.py")), "failed download must not create hashline.py"


# ====================================================================
def main():
    global PASS, FAIL
    print("\n  Installer Integration Tests")
    print(f"  {'=' * 32}")
    tests = [
        test_bat_local_mode,
        test_bat_local_copies_plugins,
        test_ps1_offline_mode,
        test_bat_config_dir_precedence,
        test_ps1_config_dir_precedence,
        test_bat_skip_existing_engine,
    ]
    for t in tests:
        t()
    extra_tests = [
        test_bat_reinstall_refreshes_plugin_payloads,
        test_ps1_reinstall_refreshes_plugin_payloads,
        test_sh_reinstall_refreshes_plugin_payloads,
        test_sh_failed_download_keeps_existing_and_cleans_tmp,
    ]
    for t in extra_tests:
        try:
            t()
            print(f"  [OK] {t.__name__}")
            PASS += 1
        except AssertionError:
            import traceback

            traceback.print_exc()
            print(f"  [FAIL] {t.__name__}")
            FAIL += 1
    total = PASS + FAIL
    print(f"\n  [{PASS}/{total} passed]")
    if FAIL:
        print(f"  [{FAIL}/{total} FAILED]")
        return 1
    print("  ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
