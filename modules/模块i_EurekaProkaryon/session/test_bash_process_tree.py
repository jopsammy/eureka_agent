"""WP-C：bash 命令进程树（Windows JobObject 主 + taskkill /T 兜底）。

覆盖（对应 f34-product-wiring WP-C C1–C4）：
1. JobObject 分支：超时/取消 → tree_kill / kill_method=job_object / orphan_count=0，
   job 被 terminate + close，直接子进程也被杀。
2. 兜底分支：JobObject 不可用 → taskkill /T（精确 PID）；taskkill 失败 → direct。
3. typed error additive：仍为 ``bash_timeout`` / ``bash_cancelled`` 且保留 ``content.detail``。
4. grant hook 预留：有 grant 用批准时长（单次消费语义由 ledger 侧负责）；无 grant clamp 默认。
5. 正常命令不回归。
6. live：python 起孙进程 sleep(600) → 1s 超时 → root/child/grandchild PID 全消失 +
   orphans=0 + kill_method=job_object。

时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_kill_audit_env(monkeypatch):
    """默认隔离审计 env，避免宿主 EUREKA_INSTANCE_TAG 导致单测写入 repo 路径。"""
    monkeypatch.delenv(bt.ENV_BASH_KILL_AUDIT_PATH, raising=False)
    monkeypatch.delenv(bt.ENV_INSTANCE_TAG, raising=False)


def _ctx(session_id: str = "sess-wpc", halt: threading.Event | None = None) -> dict:
    session = SimpleNamespace(halt=halt or threading.Event(), session_id=session_id)
    return {"service": object(), "session": session}


class FakeProc:
    """最小 Popen 替身：poll 保持运行直到 kill；stdout 为空流（reader 立即收束）。"""

    def __init__(self, pid: int = 424242) -> None:
        self.pid = pid
        self.stdout = io.BytesIO(b"")
        self.returncode: int | None = None
        self.killed = False

    def poll(self) -> int | None:
        return self.returncode

    def kill(self) -> None:
        self.killed = True
        self.returncode = -1

    def wait(self, timeout: float | None = None) -> int | None:
        return self.returncode


class FakeJob:
    def __init__(self, terminate_ok: bool = True) -> None:
        self.terminate_ok = terminate_ok
        self.terminated = False
        self.closed = False

    def terminate(self) -> bool:
        self.terminated = True
        return self.terminate_ok

    def close(self) -> None:
        self.closed = True


def _patch_fake_tree(monkeypatch, proc: FakeProc, job: FakeJob | None,
                     spawn_method: str = "job_object") -> None:
    monkeypatch.setattr(bt, "_spawn_bash_process",
                        lambda command, **kwargs: (proc, job, spawn_method))
    monkeypatch.setattr(bt, "_descendant_pids", lambda pid: [])
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: False)


# --------------------------------------------------------------- JobObject 主路
def test_bash_timeout_uses_job_object_tree_kill(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)

    result = bt.dispatch_tool("bash", {"command": "anything"}, context=_ctx())

    assert result["ok"] is False
    assert result["error_code"] == "bash_timeout"
    content = result["content"]
    assert content["tree_kill"] is True
    assert content["kill_method"] == "job_object"
    assert content["orphan_count"] == 0
    assert "detail" in content  # additive：既有消费方字段仍在
    assert job.terminated and job.closed, "JobObject 未 terminate/close"
    assert proc.killed, "直接子进程未回收"


def test_bash_cancel_mid_run_uses_job_object_tree_kill(monkeypatch):
    halt = threading.Event()
    proc, job = FakeProc(), FakeJob()

    def _spawn(command, **kwargs):
        halt.set()  # spawn 后立即父取消
        return proc, job, "job_object"

    monkeypatch.setattr(bt, "_spawn_bash_process", _spawn)
    monkeypatch.setattr(bt, "_descendant_pids", lambda pid: [])
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: False)

    result = bt.dispatch_tool("bash", {"command": "anything"},
                              context=_ctx(halt=halt))

    assert result["error_code"] == "bash_cancelled"
    content = result["content"]
    assert content["tree_kill"] is True
    assert content["kill_method"] == "job_object"
    assert content["orphan_count"] == 0
    assert job.terminated and job.closed


# ------------------------------------------------------------- taskkill / direct
def test_bash_timeout_falls_back_to_taskkill_tree(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc = FakeProc()
    _patch_fake_tree(monkeypatch, proc, None, spawn_method="direct")
    monkeypatch.setattr(bt, "_taskkill_tree", lambda pid: pid == proc.pid)

    result = bt.dispatch_tool("bash", {"command": "anything"}, context=_ctx())

    assert result["error_code"] == "bash_timeout"
    content = result["content"]
    assert content["tree_kill"] is True
    assert content["kill_method"] == "taskkill_tree"
    assert content["orphan_count"] == 0
    assert proc.killed


def test_bash_timeout_direct_when_taskkill_fails(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc = FakeProc()
    _patch_fake_tree(monkeypatch, proc, None, spawn_method="direct")
    monkeypatch.setattr(bt, "_taskkill_tree", lambda pid: False)

    result = bt.dispatch_tool("bash", {"command": "anything"}, context=_ctx())

    assert result["error_code"] == "bash_timeout"
    content = result["content"]
    assert content["tree_kill"] is False
    assert content["kill_method"] == "direct"
    assert proc.killed, "direct 兜底仍未杀直接子进程"


# --------------------------------------------------------------- grant hook（预留）
class _FakeGrantModule:
    def __init__(self, grant):
        self._grant = grant
        self.calls: list[dict] = []

    def command_digest(self, command: str) -> str:
        return f"digest:{command}"

    def consume_grant(self, *, session_id, wall, command_digest, now_ms=None):
        self.calls.append({"session_id": session_id, "wall": wall,
                           "command_digest": command_digest})
        return self._grant


def test_grant_timeout_overrides_default(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    fake = _FakeGrantModule({"timeout_s": 42.0})
    monkeypatch.setattr(bt, "_load_time_wall_grant", lambda: fake)

    timeout_s = bt._resolve_bash_timeout(_ctx(session_id="sid-g"), "long cmd")

    assert timeout_s == 42.0
    assert fake.calls == [{"session_id": "sid-g", "wall": "bash",
                           "command_digest": "digest:long cmd"}]


def test_no_grant_clamps_to_default(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    monkeypatch.setattr(bt, "_load_time_wall_grant",
                        lambda: _FakeGrantModule(None))
    assert bt._resolve_bash_timeout(_ctx(), "cmd") == pytest.approx(0.2)


def test_missing_grant_module_clamps_to_default(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.3")
    monkeypatch.setattr(bt, "_load_time_wall_grant", lambda: None)
    assert bt._resolve_bash_timeout(_ctx(), "cmd") == pytest.approx(0.3)


def test_grant_module_error_clamps_to_default(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.4")

    class _Broken:
        def command_digest(self, command):
            raise RuntimeError("boom")

    monkeypatch.setattr(bt, "_load_time_wall_grant", lambda: _Broken())
    assert bt._resolve_bash_timeout(_ctx(), "cmd") == pytest.approx(0.4)


def test_no_session_id_skips_grant_lookup(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.5")
    fake = _FakeGrantModule({"timeout_s": 99.0})
    monkeypatch.setattr(bt, "_load_time_wall_grant", lambda: fake)
    assert bt._resolve_bash_timeout(_ctx(session_id=""), "cmd") == pytest.approx(0.5)
    assert fake.calls == []


def test_orphan_count_counts_confirmed_survivor(monkeypatch):
    """存活且创建时间一致 → 计入 orphan_count（真实残留）。"""
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)
    monkeypatch.setattr(bt, "_descendant_pids", lambda pid: [123456])
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: pid == 123456)
    monkeypatch.setattr(bt, "_process_creation_time", lambda pid: 777)

    result = bt.dispatch_tool("bash", {"command": "anything"}, context=_ctx())

    assert result["error_code"] == "bash_timeout"
    assert result["content"]["orphan_count"] == 1


def test_orphan_count_unknown_when_pid_identity_unverifiable(monkeypatch):
    """存活但创建时间不可得 → ``unknown``（不得把复用 PID / live dev 栈计成孤儿）。"""
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)
    monkeypatch.setattr(bt, "_descendant_pids", lambda pid: [123456])
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: pid == 123456)
    monkeypatch.setattr(bt, "_process_creation_time", lambda pid: None)

    result = bt.dispatch_tool("bash", {"command": "anything"}, context=_ctx())

    assert result["error_code"] == "bash_timeout"
    assert result["content"]["orphan_count"] == "unknown"


def test_halt_returns_within_400ms(monkeypatch):
    """halt 快返回：PID 等待 ≤0.3s + reader.join ≤0.1s，整体 ≤400ms（核 500ms join 可过）。"""
    halt = threading.Event()
    proc, job = FakeProc(pid=9001), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: True)  # 强制走满 PID 等待预算
    monkeypatch.setattr(bt, "_process_creation_time", lambda pid: 555)
    monkeypatch.setattr(bt, "_spawn_bash_process",
                        lambda command, **kwargs: (proc, job, "job_object"))
    threading.Timer(0.05, halt.set).start()

    started = time.monotonic()
    result = bt.dispatch_tool("bash", {"command": "anything"},
                              context=_ctx(halt=halt))
    elapsed = time.monotonic() - started

    assert result["error_code"] == "bash_cancelled"
    assert result["content"]["kill_method"] == "job_object"
    assert result["content"]["orphan_count"] == 1
    assert elapsed <= 0.4, f"halt 返回超 400ms: {elapsed:.3f}s"


# --------------------------------------- 真联调：真实 time_wall_grant ledger
def _load_real_grant(monkeypatch, tmp_path):
    """加载真实 `modules/模块0_核适配层/time_wall_grant.py`，索引落 tmp。"""
    monkeypatch.setenv("EUREKA_TIME_WALL_GRANT_PATH", str(tmp_path / "grants.json"))
    monkeypatch.setattr(bt, "_TIME_WALL_GRANT_READY", False)
    monkeypatch.setattr(bt, "_TIME_WALL_GRANT_MODULE", None)
    module = bt._load_time_wall_grant()
    assert module is not None, "真实 time_wall_grant.py 未加载"
    assert getattr(module, "WALL_BASH", None) == "bash"
    return module


def test_real_grant_issue_consume_then_clamp(monkeypatch, tmp_path):
    twg = _load_real_grant(monkeypatch, tmp_path)
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    command = "echo real_grant"
    digest = twg.command_digest(command)
    twg.issue_grant(session_id="sid-real", wall=twg.WALL_BASH, command_digest=digest,
                    timeout_s=33.0, request_id="req-real", ttl_ms=60000,
                    actor="test", reason="unit")

    ctx = _ctx(session_id="sid-real")
    assert bt._resolve_bash_timeout(ctx, command) == pytest.approx(33.0)
    # 单次消费：同一 grant 二次使用命中不到 → clamp 默认
    assert bt._resolve_bash_timeout(ctx, command) == pytest.approx(0.2)


def test_real_grant_digest_mismatch_clamps(monkeypatch, tmp_path):
    twg = _load_real_grant(monkeypatch, tmp_path)
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    approved = "echo approved_command"
    twg.issue_grant(session_id="sid-digest", wall=twg.WALL_BASH,
                    command_digest=twg.command_digest(approved), timeout_s=33.0,
                    request_id="req-digest", ttl_ms=60000, actor="test", reason="unit")
    # 命令不同 → digest 不同 → 命中不到 → clamp（不消耗、不放行）
    assert bt._resolve_bash_timeout(
        _ctx(session_id="sid-digest"), "echo other_command") == pytest.approx(0.2)


def test_real_grant_session_mismatch_clamps(monkeypatch, tmp_path):
    twg = _load_real_grant(monkeypatch, tmp_path)
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    command = "echo session_bound"
    twg.issue_grant(session_id="sid-owner", wall=twg.WALL_BASH,
                    command_digest=twg.command_digest(command), timeout_s=33.0,
                    request_id="req-session", ttl_ms=60000, actor="test", reason="unit")
    assert bt._resolve_bash_timeout(
        _ctx(session_id="sid-intruder"), command) == pytest.approx(0.2)


def test_real_grant_run_bash_uses_approved_timeout_once(monkeypatch, tmp_path):
    """_run_bash 真联调：有 grant 按批准时长；消费后同命令回 clamp 默认。"""
    twg = _load_real_grant(monkeypatch, tmp_path)
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.3")
    command = f'"{sys.executable}" -c "import time; time.sleep(600)"'
    twg.issue_grant(session_id="sid-run", wall=twg.WALL_BASH,
                    command_digest=twg.command_digest(command), timeout_s=1.2,
                    request_id="req-run", ttl_ms=60000, actor="test", reason="unit")

    ctx = _ctx(session_id="sid-run")
    started = time.monotonic()
    first = bt.dispatch_tool("bash", {"command": command}, context=ctx)
    first_elapsed = time.monotonic() - started
    assert first["ok"] is False and first["error_code"] == "bash_timeout", first
    assert first_elapsed >= 1.0, f"未按批准时长执行: {first_elapsed:.2f}s"

    started = time.monotonic()
    second = bt.dispatch_tool("bash", {"command": command}, context=ctx)
    second_elapsed = time.monotonic() - started
    assert second["ok"] is False and second["error_code"] == "bash_timeout", second
    assert second_elapsed < 1.0, f"grant 未单次失效: {second_elapsed:.2f}s"


# ------------------------------------------------------------------- 正常命令
def test_normal_completion_closes_job_handle_without_terminate(monkeypatch):
    """正常结束：不得 terminate，但必须 close 句柄（清残余 + 不泄漏）。"""
    proc = FakeProc()
    proc.returncode = 0
    job = FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)

    result = bt.dispatch_tool("bash", {"command": "echo x"}, context=_ctx())

    assert result["ok"] is True, result
    assert job.closed is True
    assert job.terminated is False


def test_normal_command_not_regressed():
    result = bt.dispatch_tool("bash", {"command": "echo wp_c_ok"}, context=_ctx())
    assert result["ok"] is True, result
    assert "wp_c_ok" in result["content"]["stdout"]
    assert result["content"]["exit_code"] == 0


# ------------------------------------------------------- 独立杀树审计（JSONL）
def test_kill_audit_record_fields(monkeypatch, tmp_path):
    audit = tmp_path / "bash_kills.jsonl"
    monkeypatch.setenv(bt.ENV_BASH_KILL_AUDIT_PATH, str(audit))
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(pid=4242), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)
    monkeypatch.setattr(bt, "_descendant_pids", lambda pid: [5151])
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: False)
    command = "echo audit"

    result = bt.dispatch_tool("bash", {"command": command},
                              context=_ctx(session_id="sid-audit"))

    assert result["error_code"] == "bash_timeout"
    lines = audit.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1, lines
    rec = json.loads(lines[0])
    assert rec["session_id"] == "sid-audit"
    assert rec["command"] == command
    assert rec["command_digest"] == hashlib.sha256(command.encode("utf-8")).hexdigest()
    assert rec["kill_method"] == "job_object"
    assert rec["tree_kill"] is True
    assert rec["orphan_count"] == 0
    assert rec["pids"] == [4242, 5151]
    assert rec["ts"].endswith("Z")
    assert isinstance(rec["ts_ms"], int)


def test_kill_audit_derived_from_instance_tag(monkeypatch, tmp_path):
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    monkeypatch.setenv(bt.ENV_INSTANCE_TAG, "dev-999")
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)

    result = bt.dispatch_tool("bash", {"command": "echo tag"},
                              context=_ctx(session_id="sid-tag"))

    assert result["error_code"] == "bash_timeout"
    path = tmp_path / "runtime" / "instances" / "dev-999" / "bash_kills.jsonl"
    assert path.is_file(), path
    rec = json.loads(path.read_text(encoding="utf-8").strip().splitlines()[0])
    assert rec["kill_method"] == "job_object" and rec["session_id"] == "sid-tag"


def test_kill_audit_skipped_without_path_or_unsafe_tag(monkeypatch, tmp_path):
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)

    # 两 env 均缺失（autouse fixture 已清）→ 跳过，不写任何共享/全局路径
    result = bt.dispatch_tool("bash", {"command": "echo none"}, context=_ctx())
    assert result["error_code"] == "bash_timeout"
    assert not (tmp_path / "runtime").exists()

    # 非法 tag（路径逃逸）→ 跳过
    monkeypatch.setenv(bt.ENV_INSTANCE_TAG, "../escape")
    proc2, job2 = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc2, job2)
    result = bt.dispatch_tool("bash", {"command": "echo unsafe"}, context=_ctx())
    assert result["error_code"] == "bash_timeout"
    assert not (tmp_path / "runtime").exists()


def test_kill_audit_failure_does_not_block_kill(monkeypatch, tmp_path, capsys):
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    audit = blocker / "sub" / "bash_kills.jsonl"  # 父路径是文件 → 追加失败
    monkeypatch.setenv(bt.ENV_BASH_KILL_AUDIT_PATH, str(audit))
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    proc, job = FakeProc(), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)

    result = bt.dispatch_tool("bash", {"command": "echo fail"},
                              context=_ctx(session_id="sid-fail"))

    assert result["error_code"] == "bash_timeout"
    assert result["content"]["kill_method"] == "job_object"
    assert result["content"]["tree_kill"] is True
    assert "bash_kill_audit failed" in capsys.readouterr().err


def test_kill_audit_line_bounded(monkeypatch, tmp_path):
    audit = tmp_path / "bash_kills.jsonl"
    monkeypatch.setenv(bt.ENV_BASH_KILL_AUDIT_PATH, str(audit))
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.2")
    # P0 命令长度预检：本用例故意用 20000 字符命令测审计行截断（非长度语义）→ 抬阈值绕开。
    monkeypatch.setenv(bt.ENV_BASH_MAX_COMMAND_CHARS, "100000")
    proc, job = FakeProc(pid=1), FakeJob()
    _patch_fake_tree(monkeypatch, proc, job)
    monkeypatch.setattr(bt, "_descendant_pids", lambda pid: list(range(1000, 2000)))
    monkeypatch.setattr(bt, "_pid_alive", lambda pid: False)
    command = "x" * 20000

    result = bt.dispatch_tool("bash", {"command": command}, context=_ctx())

    assert result["error_code"] == "bash_timeout"
    line = audit.read_bytes().rstrip(b"\n")
    assert len(line) <= bt._MAX_BASH_KILL_AUDIT_BYTES, len(line)
    rec = json.loads(line.decode("utf-8"))
    assert rec["kill_method"] == "job_object"
    assert len(rec["command"]) < len(command)
    assert len(rec["pids"]) < 1000


# ------------------------------------------------------- live：后代枚举可信
@pytest.mark.skipif(os.name != "nt", reason="Windows Toolhelp 进程枚举")
def test_descendant_pids_finds_real_child(tmp_path):
    """_descendant_pids 必须真枚举到后代（否则 orphan_count 会永远假 0）。"""
    pidfile = tmp_path / "enum_child.txt"
    code = (
        "import subprocess, sys, time\n"
        "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
        "open(sys.argv[1], 'w', encoding='utf-8').write(str(g.pid))\n"
        "time.sleep(30)\n"
    )
    proc = __import__("subprocess").Popen(
        [sys.executable, "-c", code, str(pidfile)],
        creationflags=bt._CREATE_NO_WINDOW)
    try:
        deadline = time.monotonic() + 5.0
        child_pid = 0
        while time.monotonic() < deadline:
            try:
                text = pidfile.read_text(encoding="utf-8").strip()
            except OSError:
                text = ""
            if text.isdigit():
                child_pid = int(text)
                break
            time.sleep(0.05)
        assert child_pid, "子进程 PID 未写出"
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline and child_pid not in bt._descendant_pids(proc.pid):
            time.sleep(0.05)
        assert child_pid in bt._descendant_pids(proc.pid)
    finally:
        bt._taskkill_tree(proc.pid)


# ---------------------------------------------------------------- live 孙进程样本
_LIVE_HELPER = r'''
import os, subprocess, sys, time

pidfile = sys.argv[1]
with open(pidfile, "w", encoding="utf-8") as fh:
    fh.write("root=%d\n" % os.getpid())

child_code = (
    "import subprocess, sys, time\n"
    "pidfile = sys.argv[1]\n"
    "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
    "with open(pidfile, 'a', encoding='utf-8') as fh:\n"
    "    fh.write('grandchild=%d\\n' % g.pid)\n"
    "time.sleep(600)\n"
)
child = subprocess.Popen([sys.executable, "-c", child_code, pidfile])
with open(pidfile, "a", encoding="utf-8") as fh:
    fh.write("child=%d\n" % child.pid)
time.sleep(600)
'''


def _read_pids(path: str) -> dict[str, int]:
    pids: dict[str, int] = {}
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    if "=" not in line:
                        continue
                    key, value = line.strip().split("=", 1)
                    if value.isdigit():
                        pids[key] = int(value)
        except OSError:
            pass
        if {"root", "child", "grandchild"}.issubset(pids):
            return pids
        time.sleep(0.05)
    return pids


@pytest.mark.skipif(os.name != "nt", reason="Windows JobObject 进程树样本")
def test_live_grandchild_tree_killed_on_timeout(tmp_path, monkeypatch):
    helper = tmp_path / "wp_c_tree_helper.py"
    helper.write_text(_LIVE_HELPER, encoding="utf-8")
    pidfile = tmp_path / "wp_c_pids.txt"
    audit = tmp_path / "bash_kills.jsonl"

    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "1.0")
    monkeypatch.setenv(bt.ENV_BASH_KILL_AUDIT_PATH, str(audit))
    command = f'"{sys.executable}" "{helper}" "{pidfile}"'

    result = bt.dispatch_tool("bash", {"command": command}, context=_ctx())

    assert result["ok"] is False, result
    assert result["error_code"] == "bash_timeout", result
    content = result["content"]
    assert content["kill_method"] == "job_object", content
    assert content["tree_kill"] is True, content
    assert content["orphan_count"] == 0, content

    pids = _read_pids(str(pidfile))
    try:
        assert {"root", "child", "grandchild"}.issubset(pids), pids
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if not any(bt._pid_alive(pid) for pid in pids.values()):
                break
            time.sleep(0.05)
        survivors = {name: pid for name, pid in pids.items() if bt._pid_alive(pid)}
        assert survivors == {}, f"进程树未清零: {survivors} (all={pids})"

        # 独立审计：会话 terminate 也不依赖 error content 即可取证
        records = [json.loads(line) for line in
                   audit.read_text(encoding="utf-8").strip().splitlines()]
        assert len(records) == 1, records
        rec = records[0]
        assert rec["session_id"] == "sess-wpc"
        assert rec["kill_method"] == "job_object"
        assert rec["tree_kill"] is True
        assert rec["orphan_count"] == 0
        assert rec["pids"], rec
        assert pids["root"] in rec["pids"], (pids, rec["pids"])
        assert rec["command_digest"] == hashlib.sha256(
            command.encode("utf-8")).hexdigest()
    finally:
        for pid in pids.values():
            if bt._pid_alive(pid):
                bt._taskkill_tree(pid)


@pytest.mark.skipif(os.name != "nt", reason="Windows JobObject 进程树样本")
def test_live_halt_cancels_tree_fast_with_command_only_pids(tmp_path, monkeypatch):
    """长命令 + 会话 halt：快返回 bash_cancelled；orphan=0；审计 pids 只含命令树。"""
    helper = tmp_path / "wp_c_halt_helper.py"
    helper.write_text(_LIVE_HELPER, encoding="utf-8")
    pidfile = tmp_path / "wp_c_halt_pids.txt"
    audit = tmp_path / "bash_kills.jsonl"

    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "300")  # 长墙；只靠 halt
    monkeypatch.setenv(bt.ENV_BASH_KILL_AUDIT_PATH, str(audit))
    command = f'"{sys.executable}" "{helper}" "{pidfile}"'
    halt = threading.Event()
    holder: dict = {}

    def _run() -> None:
        holder["result"] = bt.dispatch_tool(
            "bash", {"command": command},
            context=_ctx(session_id="sid-halt-live", halt=halt))

    worker = threading.Thread(target=_run, daemon=True)
    worker.start()
    pids = _read_pids(str(pidfile))
    try:
        assert {"root", "child", "grandchild"}.issubset(pids), pids
        time.sleep(0.2)  # 让运行期扫描累积孙进程 PID（kill 后不再 BFS）
        halt_at = time.monotonic()
        halt.set()
        worker.join(timeout=5.0)
        elapsed = time.monotonic() - halt_at
        assert not worker.is_alive(), "halt 后 bash 工具未返回"
        # 核 interrupt_join_ms=500ms：worker 必须在该预算内 join 成功
        assert elapsed <= 0.5, f"halt 返回过慢（超 500ms join 预算）: {elapsed:.3f}s"

        result = holder["result"]
        assert result["error_code"] == "bash_cancelled", result
        content = result["content"]
        assert content["kill_method"] == "job_object", content
        assert content["orphan_count"] == 0, content

        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            if not any(bt._pid_alive(pid) for pid in pids.values()):
                break
            time.sleep(0.05)
        survivors = {name: pid for name, pid in pids.items() if bt._pid_alive(pid)}
        assert survivors == {}, f"进程树未清零: {survivors}"

        rec = json.loads(audit.read_text(encoding="utf-8").strip().splitlines()[0])
        audit_pids = {int(p) for p in rec["pids"]}
        assert set(pids.values()).issubset(audit_pids), (pids, audit_pids)
        assert os.getpid() not in audit_pids, "审计混入 pytest 常驻 pid"
        assert rec["kill_method"] == "job_object"
        assert rec["orphan_count"] == 0
    finally:
        for pid in pids.values():
            if bt._pid_alive(pid):
                bt._taskkill_tree(pid)
