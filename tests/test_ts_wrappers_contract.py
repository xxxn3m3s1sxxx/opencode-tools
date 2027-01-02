import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"


def _node():
    node = shutil.which("node")
    assert node, "node not found"
    return node


def _run_node(code, cwd=None, env=None, timeout=60):
    e = os.environ.copy()
    if env:
        e.update(env)
    return subprocess.run(
        [_node(), "--input-type=module", "--experimental-strip-types", "-e", code],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=e,
        check=False,
    )


def test_no_spawn_sync_in_plugin_execution_path():
    # positive: async spawn helpers exist
    utils = (PLUGINS / "utils.ts").read_text(encoding="utf-8")
    assert "spawn(" in utils
    assert "async function detectPython" in utils or "export async function detectPython" in utils
    assert "runToolPy" in utils
    # negative: no spawnSync usage remains in plugins
    for p in sorted(PLUGINS.glob("*.ts")):
        txt = p.read_text(encoding="utf-8")
        assert "spawnSync" not in txt, p.name


def test_detect_python_and_resolve_cwd_contract():
    code = r"""
import { detectPython, resolveToolCwd } from './plugins/utils.ts';
const py = await detectPython();
const ok = typeof py === 'string' && py.length > 0;
let missing = '';
try { resolveToolCwd({}); } catch (e) { missing = e.message; }
const got = resolveToolCwd({ cwd: process.cwd() });
console.log(JSON.stringify({ok, missing, got}));
"""
    r = _run_node(code)
    assert r.returncode == 0, r.stderr + r.stdout
    data = json.loads(r.stdout.strip().splitlines()[-1])
    assert data["ok"] is True
    assert "cwd missing" in data["missing"]
    assert data["got"]


def test_run_tool_py_success_and_cwd_injection():
    with tempfile.TemporaryDirectory() as tmp:
        # positive: runs in provided cwd and returns stdout
        code = r"""
import { runToolPy } from './plugins/utils.ts';
const out = await runToolPy({ pyName: 'health.py', command: '--version', toolName: 'health', cwd: process.argv[1], timeout: 30000, prefix: 'health' });
console.log(JSON.stringify({out}));
"""
        r = subprocess.run(
            [_node(), "--input-type=module", "--experimental-strip-types", "-e", code, tmp],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        assert r.returncode == 0, r.stderr + r.stdout
        data = json.loads(r.stdout.strip().splitlines()[-1])
        assert "health.py" in data["out"].lower() or "0." in data["out"]


def test_run_tool_py_nonzero_and_missing_cwd_throw():
    # missing cwd -> real error
    code = r"""
import { runToolPy } from './plugins/utils.ts';
try {
  await runToolPy({ pyName: 'health.py', command: '--version', toolName: 'health', cwd: '' });
  console.log('NO_THROW');
} catch (e) {
  console.log('ERR:' + e.message);
}
"""
    r = _run_node(code)
    assert r.returncode == 0, r.stderr + r.stdout
    assert "ERR:" in r.stdout
    assert "cwd missing" in r.stdout

    # non-zero exit -> real error
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "bad.py"
        bad.write_text("import sys; print('bad-out'); print('bad-err', file=sys.stderr); sys.exit(2)\n", encoding="utf-8")
        code2 = r"""
import { runToolPy } from './plugins/utils.ts';
try {
  await runToolPy({ pyName: 'bad.py', command: '', toolName: 'bad', cwd: process.argv[1], timeout: 30000, prefix: 'bad' });
  console.log('NO_THROW');
} catch (e) {
  console.log('ERR:' + e.message);
}
"""
        r = subprocess.run(
            [_node(), "--input-type=module", "--experimental-strip-types", "-e", code2, tmp],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        assert r.returncode == 0, r.stderr + r.stdout
        assert "ERR:" in r.stdout
        assert "bad-err" in r.stdout or "bad-out" in r.stdout or "exit 2" in r.stdout
        assert "NO_THROW" not in r.stdout


def test_run_tool_py_missing_binary_throws():
    with tempfile.TemporaryDirectory() as tmp:
        # positive control: node can execute our module
        ok = _run_node("import { detectPython } from './plugins/utils.ts'; const p=await detectPython(); console.log(typeof p);")
        assert ok.returncode == 0, ok.stderr + ok.stdout
        assert "string" in ok.stdout
        # missing binary: no python candidates on PATH -> spawn fails
        empty = Path(tmp) / "empty"
        empty.mkdir()
        code = """
import { runToolPy } from './plugins/utils.ts';
try {
  await runToolPy({ pyName: 'health.py', command: '--version', toolName: 'health', cwd: process.argv[1], timeout: 3000, prefix: 'health' });
  console.log('NO_THROW');
} catch (e) {
  console.log('ERR:' + String(e && e.message || e));
}
"""
        env = os.environ.copy()
        env["PATH"] = str(empty)
        # keep node executable resolvable by using absolute node path; on Windows also keep SystemRoot for process startup
        if os.name == "nt" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        r = subprocess.run(
            [_node(), "--input-type=module", "--experimental-strip-types", "-e", code, tmp],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env=env,
            check=False,
        )
        assert r.returncode == 0, r.stderr + r.stdout
        assert "ERR:" in r.stdout
        assert "NO_THROW" not in r.stdout


def test_run_tool_py_timeout_throws():
    with tempfile.TemporaryDirectory() as tmp:
        sleeper = Path(tmp) / "sleepy.py"
        sleeper.write_text("import time\ntime.sleep(5)\nprint('done')\n", encoding="utf-8")
        code = r"""
import { runToolPy } from './plugins/utils.ts';
try {
  await runToolPy({ pyName: 'sleepy.py', command: '', toolName: 'sleepy', cwd: process.argv[1], timeout: 200, prefix: 'sleepy' });
  console.log('NO_THROW');
} catch (e) {
  console.log('ERR:' + e.message);
}
"""
        r = subprocess.run(
            [_node(), "--input-type=module", "--experimental-strip-types", "-e", code, tmp],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        assert r.returncode == 0, r.stderr + r.stdout
        assert "ERR:" in r.stdout
        assert "timed out" in r.stdout.lower()
        assert "NO_THROW" not in r.stdout


def test_register_tool_error_is_not_false_green():
    code = r"""
import { registerTool } from './plugins/utils.ts';
let captured;
const ctx = { tool: { async transform(fn){ const editor = { add(spec){ captured = spec; } }; await fn(editor); } } };
await registerTool(ctx, { name: 'x', description: 'x', input: {type:'object',properties:{}}, async run(){ throw new Error('boom'); } });
try {
  await captured.execute({}, { cwd: process.cwd() });
  console.log('NO_THROW');
} catch (e) {
  console.log('ERR:' + e.message);
}
"""
    r = _run_node(code)
    assert r.returncode == 0, r.stderr + r.stdout
    assert "ERR:boom" in r.stdout
    assert "NO_THROW" not in r.stdout
