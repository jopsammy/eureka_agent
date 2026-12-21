# -*- coding: utf-8 -*-
"""F702：「未测」补测 —— F2 kernel-recv 打点（KRN-052）+ SSE 入口饱和墙（KRN-086）。

KRN-052 语义：abort 真落点（execution.interrupt / router.interrupt）打一行
`[eureka-timing] hop=kernel-recv sid=... recv_epoch_ms=... own_ms=... status=...`；
        测试隔离实例（EUREKA_TRUTH_DB 命中 runtime/instances/dev-*）额外追加
`kernel_recv_timing.log`；纯观测，不改控制流、异常全吞。

KRN-086 语义：SSE 入口达预算 -> 503 + `Retry-After`（原子占槽，防并发竞态）；
未饱和不得拒绝；`EUREKA_SSE_ENTRY_GUARD=0` 逐字节旧行为（无墙）。

只读产品行为；不改 session/*.py。
"""

from __future__ import annotations

import json
import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import execution as ex  # noqa: E402
import http_api  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService  # noqa: E402


def _make_service(env: dict | None = None):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    base = {"EUREKA_AEP_CONTROL": "1", "EUREKA_INSTANCE_ID": "inst-test"}
    if env:
        base.update(env)
    cfg = ExecConfig.from_env(env=base)
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=cfg)
    return service, event_port


def _no_truth_db(monkeypatch) -> None:
    monkeypatch.delenv("EUREKA_TRUTH_DB", raising=False)


# =========================================================== KRN-052 kernel-recv
class TestKernelRecvTimingEmit:
    def test_emit_line_format(self, capsys, monkeypatch) -> None:
        _no_truth_db(monkeypatch)
        ex._emit_kernel_recv_timing("ses_abc", 1234.5, 6.25, 202)
        err = capsys.readouterr().err
        assert "hop=kernel-recv" in err
        assert "sid=ses_abc" in err
        assert "recv_epoch_ms=1234.500" in err
        assert "own_ms=6.250" in err
        assert "status=202" in err

    def test_emit_red_green(self, capsys, monkeypatch) -> None:
        """红先证：消融打点 -> 断言缺席（红臂）；复原 -> 到场（绿臂）。"""
        _no_truth_db(monkeypatch)
        monkeypatch.setattr("builtins.print", lambda *a, **k: None)
        ex._emit_kernel_recv_timing("ses_r", 1.0, 1.0, 200)
        assert "hop=kernel-recv" not in capsys.readouterr().err

        monkeypatch.undo()
        ex._emit_kernel_recv_timing("ses_r", 1.0, 1.0, 200)
        assert "hop=kernel-recv" in capsys.readouterr().err

    def test_emit_never_raises_when_stderr_broken(self, monkeypatch) -> None:
        _no_truth_db(monkeypatch)

        class _Broken:
            def write(self, *a, **k):
                raise RuntimeError("stderr gone")

            def flush(self, *a, **k):
                raise RuntimeError("stderr gone")

        monkeypatch.setattr(ex.sys, "stderr", _Broken())
        # 观测面故障不得影响中断控制流
        ex._emit_kernel_recv_timing("ses_broken", 1.0, 1.0, 200)

    def test_emit_file_sink_for_test_isolated_instance(self, tmp_path, monkeypatch, capsys) -> None:
        dev_dir = tmp_path / "runtime" / "instances" / "dev-7"
        dev_dir.mkdir(parents=True)
        tdb = dev_dir / "truth.db"
        monkeypatch.setenv("EUREKA_TRUTH_DB", str(tdb))
        ex._emit_kernel_recv_timing("ses_sink", 10.0, 2.0, 202)
        sink = dev_dir / "kernel_recv_timing.log"
        assert sink.exists(), "测试隔离实例必须追加 kernel_recv_timing.log"
        content = sink.read_text(encoding="utf-8")
        assert "hop=kernel-recv" in content
        assert "sid=ses_sink" in content
        assert "status=202" in content

    def test_no_file_sink_for_prod_path(self, tmp_path, monkeypatch, capsys) -> None:
        prod_dir = tmp_path / "data"
        prod_dir.mkdir()
        tdb = prod_dir / "truth.db"
        monkeypatch.setenv("EUREKA_TRUTH_DB", str(tdb))
        ex._emit_kernel_recv_timing("ses_prod", 1.0, 1.0, 200)
        assert not (prod_dir / "kernel_recv_timing.log").exists()


class TestKernelRecvInterruptIntegration:
    def test_interrupt_idle_emits_status_200(self, capsys, monkeypatch) -> None:
        _no_truth_db(monkeypatch)
        service, _ = _make_service()
        _, frame = service.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
        sid = frame["session_id"]
        code, payload = service.interrupt(sid, None)
        assert code == 200 and payload["noop"] is True
        err = capsys.readouterr().err
        assert "hop=kernel-recv" in err
        assert f"sid={sid}" in err
        assert "status=200" in err

    def test_interrupt_busy_emits_status_202(self, capsys, monkeypatch) -> None:
        _no_truth_db(monkeypatch)
        service, _ = _make_service()
        _, frame = service.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
        sid = frame["session_id"]
        sess = service._get(sid)
        with sess.lock:
            sess.state = "busy"
            sess.active_message_id = "msg-busy"
        code, payload = service.interrupt(sid, None)
        assert code == 202
        err = capsys.readouterr().err
        assert "hop=kernel-recv" in err
        assert "status=202" in err

    def test_router_interrupt_emits_kernel_recv(self, capsys) -> None:
        """router 侧（分片入口）同格式 kernel-recv 打点。"""
        fake = object.__new__(RouterService)
        meta = SimpleNamespace(shard_id="shard-1", recovered_from=None,
                               terminal_reason=None, updated_at_ms=0, fencing_token=1)
        fake._lock = threading.Lock()
        fake._counters = {"interrupts_total": 0}
        fake._meta_of = lambda sid: meta
        fake._shard_dead = lambda m: False
        fake._http = lambda shard, method, path, body: (
            202, {"accepted_at_ms": 111, "fencing_token": 2})
        fake._refresh_state = lambda m: None
        fake.notify_event_activity = lambda: None
        status, _payload = RouterService.interrupt(fake, "ses_router", None)
        assert status == 202
        err = capsys.readouterr().err
        assert "hop=kernel-recv" in err
        assert "sid=ses_router" in err
        assert "status=202" in err


# =========================================================== KRN-086 SSE 入口饱和墙
class TestSseEntryGuardConfig:
    def test_guard_flag_default_on(self, monkeypatch) -> None:
        monkeypatch.delenv("EUREKA_SSE_ENTRY_GUARD", raising=False)
        assert http_api._sse_entry_guard_enabled() is True

    @pytest.mark.parametrize("value", ["0", "false", "off", "no", ""])
    def test_guard_flag_off_values(self, monkeypatch, value) -> None:
        monkeypatch.setenv("EUREKA_SSE_ENTRY_GUARD", value)
        assert http_api._sse_entry_guard_enabled() is False

    def _clear_budget_env(self, monkeypatch) -> None:
        for name in ("EUREKA_SSE_ENTRY_MAX", "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS",
                     "U0_SSE_MAX_CONNECTIONS"):
            monkeypatch.delenv(name, raising=False)

    def test_budget_default_is_two_workers(self, monkeypatch) -> None:
        self._clear_budget_env(monkeypatch)
        monkeypatch.delenv("EUREKA_SSE_ENTRY_GUARD", raising=False)
        monkeypatch.setenv("EUREKA_BRIDGE_MAX_WORKERS", "24")
        assert http_api._sse_entry_budget() == 48

    def test_budget_explicit_override(self, monkeypatch) -> None:
        self._clear_budget_env(monkeypatch)
        monkeypatch.delenv("EUREKA_SSE_ENTRY_GUARD", raising=False)
        monkeypatch.setenv("EUREKA_SSE_ENTRY_MAX", "5")
        assert http_api._sse_entry_budget() == 5

    def test_budget_zero_when_guard_disabled(self, monkeypatch) -> None:
        self._clear_budget_env(monkeypatch)
        monkeypatch.setenv("EUREKA_SSE_ENTRY_GUARD", "0")
        monkeypatch.setenv("EUREKA_SSE_ENTRY_MAX", "5")
        assert http_api._sse_entry_budget() == 0

    def test_retry_after_bounded(self) -> None:
        value = http_api._sse_retry_after_s()
        assert 1 <= value <= 30


class TestSseEntryGuardAtomicSlot:
    def test_atomic_enter_rejects_at_budget(self) -> None:
        app = ExecutionApp()
        assert app.sse_active_streams == 0
        assert app.try_sse_active_enter(2) is True
        assert app.try_sse_active_enter(2) is True
        # 达预算：拒绝且不占槽（原子）
        assert app.try_sse_active_enter(2) is False
        assert app.sse_active_streams == 2

    def test_leave_frees_slot(self) -> None:
        app = ExecutionApp()
        assert app.try_sse_active_enter(1) is True
        assert app.try_sse_active_enter(1) is False
        app.sse_active_leave()
        assert app.sse_active_streams == 0
        assert app.try_sse_active_enter(1) is True

    def test_budget_zero_means_no_wall(self) -> None:
        """RED 对照：无墙（budget=0）永不满 -> 从未 503；有墙（budget=2）则第 3 次拒。"""
        app = ExecutionApp()
        for _ in range(5):
            assert app.try_sse_active_enter(0) is True
        assert app.sse_active_streams == 5

        app2 = ExecutionApp()
        results = [app2.try_sse_active_enter(2) for _ in range(3)]
        assert results == [True, True, False]


class TestSseSaturatedResponse:
    def test_send_503_with_retry_after(self, monkeypatch) -> None:
        monkeypatch.delenv("EUREKA_SSE_ENTRY_GUARD", raising=False)
        monkeypatch.setenv("EUREKA_SSE_ENTRY_MAX", "2")
        app = ExecutionApp()

        class _Wfile:
            def __init__(self) -> None:
                self.data = b""

            def write(self, payload: bytes) -> int:
                self.data += payload
                return len(payload)

            def flush(self) -> None:
                pass

        fake = object.__new__(http_api._Handler)
        fake.server = SimpleNamespace(app=app)
        fake.wfile = _Wfile()
        fake.close_connection = False
        sent: dict = {}
        fake.send_response = lambda code: sent.__setitem__("status", code)
        fake.send_header = lambda k, v: sent.setdefault("headers", {}).__setitem__(k, v)
        fake.end_headers = lambda: sent.__setitem__("ended", True)

        http_api._Handler._send_sse_saturated(fake, 3)

        assert sent["status"] == 503
        assert sent["headers"]["Retry-After"] == "3"
        assert sent.get("ended") is True
        body = json.loads(fake.wfile.data.decode("utf-8"))
        assert body["details"]["retry_after_s"] == 3
        assert body["code"] == "EUREKA_NOT_READY"

    def test_send_saturated_tolerates_write_error(self, monkeypatch) -> None:
        monkeypatch.delenv("EUREKA_SSE_ENTRY_GUARD", raising=False)
        app = ExecutionApp()

        class _BadWfile:
            def write(self, payload):
                raise BrokenPipeError("client gone")

            def flush(self):
                raise BrokenPipeError("client gone")

        fake = object.__new__(http_api._Handler)
        fake.server = SimpleNamespace(app=app)
        fake.wfile = _BadWfile()
        fake.close_connection = False
        fake.send_response = lambda code: None
        fake.send_header = lambda k, v: None
        fake.end_headers = lambda: None

        # 客户端已断：不得抛穿（close_connection 置位）
        http_api._Handler._send_sse_saturated(fake, 1)
        assert fake.close_connection is True
