"""f48 C3：`start_dev.py --stop --exclude-pid` 单测 + 静态「无按名 kill」断言。

承载判据（`spec.md` FC6/FC7/FC8/FC13；`checklist.md` C3 行；`tasks.md §6.1` C3 行）：
1. `--exclude-pid` 参数解析（单个 / 可重复 / 缺省 None）。
2. `_stop_instance` 排除集命中直接根 PID 时不终止该 PID（从终止集剔除）。
3. 排除 PID 位于待终止子树内 → 逐 PID（不带 /T）精确终止，排除 PID 及其自身子树存活。
4. 无 `--exclude-pid` → 行为不变（全部 PID 仍按精确 PID 终止）。
5. 静态断言：`start_dev.py` + 三 standalone（+ kill 底层模块）无按名 kill 形态
   （AST 取可执行字符串，天然排除注释 / 文档字符串误报）。
6. kill 调用点携带精确 PID / `--stop`（正向证明）。

红先证（两跑制）：
- RED：设 `F48_C3_RED=1` 运行 `-k red` → 反事实断言（「应存在按名 kill」/
  「排除 PID 仍被终止」）必须失败（RED.log）。
- GREEN：不带 env 运行 → 反事实用例 skip，正向用例全绿（GREEN.log）。

唯一入口纪律（§4.13）：本文件为通道 A 机械化的判据承载；正式执行经适配器。
"""
from __future__ import annotations

import ast
import importlib.util
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]  # .../test_reports/gui-tray-lifecycle/tests -> repo root
START_DEV = ROOT / "start_dev.py"
STANDALONES = [
    ROOT / "modules" / "模块0_核适配层" / "u0_kernel_standalone.py",
    ROOT / "modules" / "模块0_核适配层" / "u0_bridge_standalone.py",
    ROOT / "modules" / "模块0_核适配层" / "f34_eureka_guard_standalone.py",
]
# 静态 kill 审计面：启动栈 + 三 standalone + 其精确 kill 底层（stop_pid / terminate_pid）。
KILL_SOURCE_FILES = [START_DEV] + STANDALONES + [
    ROOT / "modules" / "模块0_核适配层" / "kernel_guardian.py",
    ROOT / "modules" / "模块0_核适配层" / "f34_hang_guard.py",
]
RED = os.environ.get("F48_C3_RED") == "1"

# ---------------------------------------------------------------------------
# 载入被测模块（start_dev.py 非包；importlib 直载，等价 `import start_dev`）
# ---------------------------------------------------------------------------


def _load_start_dev():
    if "start_dev_under_test" in sys.modules:
        return sys.modules["start_dev_under_test"]
    spec = importlib.util.spec_from_file_location("start_dev_under_test", str(START_DEV))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["start_dev_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def sd():
    return _load_start_dev()


# ---------------------------------------------------------------------------
# 静态分析辅助：仅取「可执行字符串」，排除注释（不在 AST）与文档字符串
# ---------------------------------------------------------------------------


def _executable_strings(tree: ast.AST):
    docstring_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", None)
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                docstring_ids.add(id(body[0].value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in docstring_ids:
            yield node.value
        elif isinstance(node, ast.JoinedStr):
            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    yield value.value


_NAME_KILL_STRING_PATTERNS = {
    "taskkill /IM": re.compile(r"taskkill[^\n]*?/IM\b", re.I),
    "Stop-Process -Name": re.compile(r"Stop-Process[^\n]*?-Name\b", re.I),
    "pkill -f": re.compile(r"\bpkill\b[^\n]*?-f\b", re.I),
    "wmic process where name=": re.compile(
        r"wmic[^\n]*?process[^\n]*?where[^\n]*?name\s*=", re.I),
    "Get-Process | Stop-Process": re.compile(r"Get-Process[^\n]*?Stop-Process", re.I),
}


def _name_kill_string_hits(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    hits = {}
    for text in _executable_strings(tree):
        for name, pat in _NAME_KILL_STRING_PATTERNS.items():
            if pat.search(text):
                hits.setdefault(name, []).append(text[:120])
    return hits


def _psutil_name_compare_hits(path: Path):
    """psutil 进程名匹配用于 kill 的形态：`.name()` / `.get('name')` 参与比较。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))

    def is_process_name(operand):
        if (isinstance(operand, ast.Call) and isinstance(operand.func, ast.Attribute)
                and operand.func.attr == "name"):
            return True
        if (isinstance(operand, ast.Call) and isinstance(operand.func, ast.Attribute)
                and operand.func.attr == "get" and operand.args
                and isinstance(operand.args[0], ast.Constant)
                and operand.args[0].value == "name"):
            return True
        return False

    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for operand in [node.left, *node.comparators]:
                if is_process_name(operand):
                    hits.append(node.lineno)
    return hits


def _has_name_kill(path: Path) -> bool:
    return bool(_name_kill_string_hits(path) or _psutil_name_compare_hits(path))


def _taskkill_arg_lists(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("run", "Popen", "call", "check_call", "check_output")):
            for arg in node.args:
                if isinstance(arg, (ast.List, ast.Tuple)):
                    consts = [e.value for e in arg.elts
                              if isinstance(e, ast.Constant) and isinstance(e.value, str)]
                    if any("taskkill" in c.lower() for c in consts):
                        out.append((node.lineno, consts))
    return out


# ---------------------------------------------------------------------------
# 1) 参数解析
# ---------------------------------------------------------------------------


def test_exclude_pid_parses_single(sd):
    args = sd.build_arg_parser().parse_args(["--stop", "--exclude-pid", "12345"])
    assert args.stop is True
    assert args.exclude_pid == [12345]


def test_exclude_pid_parses_repeatable(sd):
    args = sd.build_arg_parser().parse_args(
        ["--stop", "--exclude-pid", "111", "--exclude-pid", "222"])
    assert args.exclude_pid == [111, 222]


def test_exclude_pid_absent_is_none(sd):
    args = sd.build_arg_parser().parse_args(["--stop"])
    assert args.exclude_pid is None


# ---------------------------------------------------------------------------
# _stop_instance 行为桩
# ---------------------------------------------------------------------------


class _FakeProc:
    def __init__(self, pid, childmap):
        self.pid = pid
        self._childmap = childmap

    def children(self, recursive=True):  # noqa: ARG002
        return [_FakeProc(c, self._childmap) for c in self._childmap.get(self.pid, [])]


class _FakePsutil:
    def __init__(self, childmap):
        self._childmap = childmap

    def Process(self, pid):
        pid = int(pid)
        if pid not in self._childmap:
            raise RuntimeError("no such process")
        return _FakeProc(pid, self._childmap)


def _install_stubs(monkeypatch, sd, *, verified_pids, tree_map,
                   taskkill_recorder=None, psutil_childmap=None):
    """把 _stop_instance 依赖全部桩掉；返回 _terminate_pid_tree 调用记录。"""
    monkeypatch.setattr(sd, "_isolation_or_shared", lambda: "shared", raising=False)
    monkeypatch.setattr(sd, "_pid_verified_instance",
                        lambda pid, tag=None: int(pid) in verified_pids, raising=False)
    monkeypatch.setattr(sd, "_pid_alive", lambda pid: True, raising=False)
    monkeypatch.setattr(sd, "_process_cmdline", lambda pid: ["start_dev.py"], raising=False)
    monkeypatch.setattr(sd, "_record_pid_reuse_guard", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(sd, "_child_tree_pids",
                        lambda pid: set(tree_map.get(int(pid), {int(pid)})), raising=False)
    monkeypatch.setattr(sd, "_stop_wait_ports", lambda *a, **k: [], raising=False)
    monkeypatch.setattr(sd, "port_listening", lambda p: False, raising=False)
    monkeypatch.setattr(sd, "atomic_write_json", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(sd, "state_path", lambda tag: "state.json", raising=False)
    monkeypatch.setattr(sd, "hsg_state_path", lambda port: "hsg.json", raising=False)
    monkeypatch.setattr(sd, "read_json_file", lambda p: {}, raising=False)
    monkeypatch.setattr(sd, "unlink_own_runtime_ports", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(sd, "runtime_ports_path_for_tag", lambda *a, **k: "rp.json", raising=False)
    monkeypatch.setattr(sd, "log", lambda *a, **k: None, raising=False)

    calls = []

    def _fake_terminate(pid, label):
        calls.append((label, int(pid)))
        return True

    monkeypatch.setattr(sd, "_terminate_pid_tree", _fake_terminate, raising=False)

    if psutil_childmap is not None:
        monkeypatch.setitem(sys.modules, "psutil", _FakePsutil(psutil_childmap))

    if taskkill_recorder is not None:
        def _fake_run(argv, *a, **k):  # noqa: ARG001
            taskkill_recorder.append(list(argv))

            class _R:
                returncode = 0

            return _R()

        monkeypatch.setattr(sd.subprocess, "run", _fake_run, raising=False)

    return calls


def _state(pid, dev_pid=None, bridge_pid=None):
    return {
        "pid": pid,
        "isolation": "shared",
        "dev": {"pid": dev_pid} if dev_pid is not None else {},
        "bridge": {"pid": bridge_pid, "owned": True} if bridge_pid is not None else {},
        "hsg": {},
        "ports": {},
    }


# ---------------------------------------------------------------------------
# 2) 排除集命中直接根 PID → 不终止
# ---------------------------------------------------------------------------


def test_excluded_direct_root_not_terminated(monkeypatch, sd):
    state = _state(pid=1000, dev_pid=2000, bridge_pid=3000)
    calls = _install_stubs(
        monkeypatch, sd,
        verified_pids={1000, 2000, 3000},
        tree_map={1000: {1000}, 2000: {2000}, 3000: {3000}})
    sd._stop_instance("dev-test", state, exclude_pids=[2000])
    terminated = {pid for _, pid in calls}
    assert terminated == {1000, 3000}
    assert 2000 not in terminated


# ---------------------------------------------------------------------------
# 3) 排除 PID 位于待终止子树内 → 逐 PID 精确终止，排除 PID 及其自身子树存活
# ---------------------------------------------------------------------------


def test_excluded_in_child_tree_preserved(monkeypatch, sd):
    excluded = 990002
    excluded_child = 990003
    # child(1000) 的树含 excluded(990002) 及其子 990003；excluded 自身子树由 psutil 描述。
    tree_map = {1000: {1000, 1001, excluded, excluded_child}}
    state = _state(pid=1000)
    taskkills = []
    calls = _install_stubs(
        monkeypatch, sd,
        verified_pids={1000, 1001, excluded, excluded_child},
        tree_map=tree_map,
        taskkill_recorder=taskkills,
        psutil_childmap={excluded: [excluded_child]})
    sd._stop_instance("dev-test", state, exclude_pids=[excluded])

    # 树含 excluded → 不得用 _terminate_pid_tree 的 /T 连带杀
    assert all(pid != 1000 for _, pid in calls)

    killed = set()
    for argv in taskkills:
        assert "/T" not in argv, f"逐 PID 精确终止不应带 /T: {argv}"
        assert "/IM" not in argv, f"不应按名终止: {argv}"
        if "/PID" in argv:
            killed.add(int(argv[argv.index("/PID") + 1]))
    assert killed == {1000, 1001}
    assert excluded not in killed
    assert excluded_child not in killed


# ---------------------------------------------------------------------------
# 4) 无 --exclude-pid → 行为不变（全部精确终止）
# ---------------------------------------------------------------------------


def test_no_exclude_terminates_all(monkeypatch, sd):
    state = _state(pid=1000, dev_pid=2000, bridge_pid=3000)
    calls = _install_stubs(
        monkeypatch, sd,
        verified_pids={1000, 2000, 3000},
        tree_map={1000: {1000}, 2000: {2000}, 3000: {3000}})
    sd._stop_instance("dev-test", state)
    assert {pid for _, pid in calls} == {1000, 2000, 3000}


# ---------------------------------------------------------------------------
# 5) 静态断言：无按名 kill 形态
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", KILL_SOURCE_FILES, ids=lambda p: p.name)
def test_no_name_kill_forms(path):
    assert path.exists(), f"missing source: {path}"
    assert _name_kill_string_hits(path) == {}, f"按名 kill 字符串命中: {path}"
    assert _psutil_name_compare_hits(path) == [], f"psutil 按名匹配命中: {path}"


# ---------------------------------------------------------------------------
# 6) kill 调用点携带精确 PID / --stop（正向证明）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", KILL_SOURCE_FILES, ids=lambda p: p.name)
def test_taskkill_uses_pid_not_image_name(path):
    for lineno, consts in _taskkill_arg_lists(path):
        lowered = [c.lower() for c in consts]
        assert "/pid" in lowered, (
            f"{path.name}:{lineno} taskkill 缺 /PID（精确 PID）: {consts}")
        assert "/im" not in lowered, (
            f"{path.name}:{lineno} taskkill 使用 /IM（按名）: {consts}")


@pytest.mark.parametrize("path", [START_DEV] + STANDALONES, ids=lambda p: p.name)
def test_stop_entrypoint_present(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    strings = list(_executable_strings(tree))
    assert any("--stop" in s for s in strings), f"{path.name} 缺 --stop 入口"


def test_start_dev_guard_stops_use_stop_flag(sd):
    import inspect

    src = inspect.getsource(sd._full_isolation_guard_stops)
    assert src.count("--stop") >= 3, "kernel/bridge/f34 三条守护停止命令均须带 --stop"


def test_terminate_pid_tree_precise(sd):
    import inspect

    src = inspect.getsource(sd._terminate_pid_tree)
    assert "/PID" in src
    assert "/IM" not in src


# ---------------------------------------------------------------------------
# 红先证（反事实；仅 F48_C3_RED=1 时运行，必须失败 → 证明判据可红）
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not RED, reason="RED counterfactual probe; run with F48_C3_RED=1")
def test_red_counterfactual_name_kill_present():
    # 反事实：断言「应存在按名 kill」→ 代码干净时必须失败。
    present = any(_has_name_kill(p) for p in KILL_SOURCE_FILES)
    assert present is True, (
        "RED counterfactual: expected a name-kill to exist (must fail on clean code)")


@pytest.mark.skipif(not RED, reason="RED counterfactual probe; run with F48_C3_RED=1")
def test_red_counterfactual_excluded_still_terminated(monkeypatch, sd):
    # 反事实：断言「排除 PID 仍被终止」→ 正确实现下必须失败。
    state = _state(pid=1000, dev_pid=2000, bridge_pid=3000)
    calls = _install_stubs(
        monkeypatch, sd,
        verified_pids={1000, 2000, 3000},
        tree_map={1000: {1000}, 2000: {2000}, 3000: {3000}})
    sd._stop_instance("dev-test", state, exclude_pids=[2000])
    terminated = {pid for _, pid in calls}
    assert 2000 in terminated, (
        "RED counterfactual: expected excluded PID to still be terminated "
        "(must fail on correct implementation)")
