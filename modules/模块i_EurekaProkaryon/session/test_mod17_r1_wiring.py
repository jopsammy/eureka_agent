# -*- coding: utf-8 -*-
"""模块17 R-1（启动孤儿对账接线）+ #2（/healthz comm 块）+ SSE 续读首窗连续性（补测）。

上位契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §三 P2（after_seq/Last-Event-ID 续读）/ §六-4 never-orphan / §八 #1/#2。

红先证：
  - R-1：RED=启动路径无 reconcile 调用（POST 端点 404 / 计数 0 / 孤儿残留）；
         GREEN=内核端点、router 扇出、server 启动 daemon 线程三处接线均调通。
  - #2：RED=/healthz 无 ``comm`` 键；GREEN=add-only 注入且为纯缓存读结果。
窗口标定：全部 fake service / 短连接；无长阻塞；单案 ≪ 30s（conftest 代码级墙）。
"""
from __future__ import annotations

import contextlib
import json
import os
import sys
import threading
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _p in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config as config_mod  # noqa: E402
import http_api as http_api_mod  # noqa: E402
from config import ExecConfig  # noqa: E402
from errors import ExecutionError  # noqa: E402
from http_api import ExecutionApp, _Handler, make_server  # noqa: E402
from router import RouterService  # noqa: E402


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------
class _FakeService:
    def __init__(self) -> None:
        self.reconcile_calls = 0
        self.healthz_calls = 0

    def healthz(self) -> dict:
        self.healthz_calls += 1
        return {"ok": True, "ready": True, "shards": {"ok": 1, "total": 1}}

    def reconcile_startup_orphans(self, session_ids=None):
        self.reconcile_calls += 1
        return {"scanned": 0, "interrupted": 0, "skipped": 0, "blocked": 0,
                "scan_limit": 256, "sessions": []}

    def note_rejection(self) -> None:
        pass

    def shutdown(self) -> None:
        pass


def _http(method, port, path, data=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:  # 4xx/5xx 也取 body
        raw = exc.read().decode("utf-8") or "{}"
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        return exc.code, body


@contextlib.contextmanager
def _serve(app):
    server = make_server(app, "127.0.0.1", 0)
    port = int(server.server_address[1])
    t = threading.Thread(target=server.serve_forever,
                         kwargs={"poll_interval": 0.05}, daemon=True)
    t.start()
    try:
        yield port
    finally:
        server.shutdown()
        server.server_close()
        t.join(timeout=2.0)


# ---------------------------------------------------------------------------
# #2 /healthz 增 comm 块（add-only，纯缓存读）
# ---------------------------------------------------------------------------
def test_healthz_adds_comm_block():
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    block = {"threshold_version": "comm-health/1", "asOfMs": 123,
             "channels": {"guardian_to_kernel": {"state": "normal"}},
             "transport_health": {"channel_id": "bridge_to_kernel",
                                  "state": "abnormal", "reason": "no_transport_sample",
                                  "channels": {"bridge_to_kernel": "abnormal"}}}
    app.comm_health_block_fn = lambda: block  # 纯缓存读替身（不触发探测）
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    comm = body.get("comm")
    assert isinstance(comm, dict), "RED：改前 /healthz 无 comm 键"
    # 既有字段与值不变（add-only，不改 transport_health 值/语义）
    for key in ("threshold_version", "asOfMs", "channels", "transport_health"):
        assert comm.get(key) == block[key], f"comm 既有字段 {key} 被改变"
    # 作用域说明字段（add-only）
    scope = comm.get("transport_health_scope")
    assert isinstance(scope, dict), "comm 缺 transport_health_scope 作用域说明"
    assert scope.get("channel_id") == "bridge_to_kernel"
    assert scope.get("kernel_comm_registry") == "process_local"
    assert scope.get("sampled_by") == "bridge_process"
    note = str(scope.get("note") or "")
    assert "no_transport_sample" in note and "bridge_to_kernel" in note
    assert "anyaforger" in note
    # 不修改 provider 原 dict（注入副本）
    assert "transport_health_scope" not in block
    assert fake.healthz_calls >= 1


def test_healthz_comm_scope_without_transport_health():
    """comm 仅有基础字段（无 transport_health）仍注入 scope，且原字段保真。"""
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    block = {"threshold_version": "comm-health/1", "asOfMs": 1, "channels": {}}
    app.comm_health_block_fn = lambda: block
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    assert "transport_health" not in body["comm"]  # 不凭空改写/伪造既有字段
    assert body["comm"]["transport_health_scope"]["channel_id"] == "bridge_to_kernel"


def test_healthz_adds_anyforger_block():
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    anya = body.get("anyforger")
    assert isinstance(anya, dict), "RED：改前 /healthz 无 anyforger 键"
    required = ("public_api_loaded", "provider_ready", "version",
                "threshold_version", "threshold_source", "import_error")
    for key in required:
        assert key in anya, f"anyforger 缺字段 {key}"
    assert anya["public_api_loaded"] is True
    assert anya["provider_ready"] is True
    assert anya["import_error"] is None
    pub = config_mod._load_anyaforger_public()
    assert anya["version"] == str(pub.__version__)
    assert anya["threshold_version"] == config_mod.THRESHOLD_VERSION
    assert anya["threshold_version"] == str(pub.DEFAULT_THRESHOLD_VERSION)
    assert anya["threshold_source"] == ExecConfig().threshold_source
    # 既有字段 / 激活握手字段不丢
    assert body.get("ok") is True and body.get("ready") is True
    for key in ("contract_version", "contracts", "build"):
        assert key in body, f"activation 字段 {key} 丢失"


def test_healthz_anyforger_threshold_source_sees_env_override(monkeypatch):
    fake = _FakeService()
    cfg = ExecConfig.from_env(env={"EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "123"})
    app = ExecutionApp(service=fake, config=cfg)
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    source = body["anyforger"]["threshold_source"]
    assert source != ExecConfig().threshold_source
    assert "env_override" in source
    assert "EUREKA_SAFETY_PROGRESS_TIMEOUT_S" in source

    # 真实 env 路径（app.config=None → ExecConfig.from_env() 读 os.environ；monkeypatch 自动恢复）
    fake2 = _FakeService()
    app2 = ExecutionApp(service=fake2)
    monkeypatch.setenv("EUREKA_SAFETY_RSS_LIMIT_MB", "777")
    with _serve(app2) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    source2 = body["anyforger"]["threshold_source"]
    assert "env_override" in source2
    assert "EUREKA_SAFETY_RSS_LIMIT_MB" in source2
    assert body["anyforger"]["threshold_version"] == config_mod.THRESHOLD_VERSION


def test_healthz_anyforger_fail_soft_on_public_import_failure(monkeypatch):
    def _boom():
        raise RuntimeError("anyaforger_public_import_boom")

    monkeypatch.setattr(config_mod, "_load_anyaforger_public", _boom)
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    anya = body.get("anyforger")
    assert isinstance(anya, dict)
    assert anya["public_api_loaded"] is False
    assert anya["provider_ready"] is False
    assert anya["version"] is None
    assert "anyaforger_public_import_boom" in str(anya["import_error"])
    assert anya["threshold_version"] == config_mod.THRESHOLD_VERSION
    assert anya["threshold_source"] == ExecConfig().threshold_source
    # /healthz 既有字段 / 激活握手字段不丢
    assert body.get("ok") is True and body.get("ready") is True
    for key in ("contract_version", "contracts", "build"):
        assert key in body


def test_healthz_anyforger_fail_soft_on_status_exception(monkeypatch):
    def _boom(_cfg=None):
        raise ValueError("anyaforger_status_boom")

    monkeypatch.setattr(http_api_mod, "anyaforger_status", _boom)
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    anya = body.get("anyforger")
    assert isinstance(anya, dict)
    assert anya["public_api_loaded"] is False
    assert anya["provider_ready"] is False
    assert "anyaforger_status_boom" in str(anya["import_error"])
    assert body.get("ok") is True and body.get("ready") is True


def test_anyforger_status_is_readonly_idempotent():
    cfg = ExecConfig.from_env(env={"EUREKA_SAFETY_CHECK_INTERVAL_S": "2.5"})
    before_env = dict(os.environ)
    first = config_mod.anyaforger_status(cfg)
    second = config_mod.anyaforger_status(cfg)
    assert first == second
    assert first["public_api_loaded"] is True and first["provider_ready"] is True
    assert first["threshold_version"] == config_mod.THRESHOLD_VERSION
    assert "EUREKA_SAFETY_CHECK_INTERVAL_S" in first["threshold_source"]
    assert dict(os.environ) == before_env


def test_healthz_anyforger_does_not_override_existing_field():
    class _ExistingAnyaService(_FakeService):
        def healthz(self) -> dict:
            return {"ok": True, "ready": True, "shards": {"ok": 1, "total": 1},
                    "anyforger": {"sentinel": "keep"}}

    fake = _ExistingAnyaService()
    app = ExecutionApp(service=fake)
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200, body
    assert body.get("anyforger") == {"sentinel": "keep"}


def test_healthz_comm_absent_when_provider_none():
    """provider None ⇒ add-only 降级（不加 comm 键），不阻断 /healthz。"""
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    app.comm_health_block_fn = lambda: None
    with _serve(app) as port:
        status, body = _http("GET", port, "/healthz")
    assert status == 200
    assert "comm" not in body


# ---------------------------------------------------------------------------
# R-1：内核端点调用 ExecutionService.reconcile_startup_orphans
# ---------------------------------------------------------------------------
def test_reconcile_orphans_endpoint_invokes_service():
    fake = _FakeService()
    app = ExecutionApp(service=fake)
    with _serve(app) as port:
        # RED：改前该路由不存在 → 404（EUREKA_SESSION_NOT_FOUND），计数 0。
        status, body = _http("POST", port, "/session/reconcile-orphans", data=b"{}")
    assert status == 200, body
    assert body.get("ok") is True
    assert fake.reconcile_calls == 1
    assert body["summary"]["scan_limit"] == 256


# ---------------------------------------------------------------------------
# R-1：router 扇出（每 shard 有界、失败隔离、不 mark_dead）
# ---------------------------------------------------------------------------
class _FakePool:
    def __init__(self, mapping):
        self._m = dict(mapping)

    def alive_shards(self):
        return list(self._m)

    def shard_port(self, shard_id):
        return self._m[shard_id]


class _FakeHttpPool:
    def __init__(self, raise_for=None, result=None):
        self.calls = []
        self.raise_for = set(int(p) for p in (raise_for or ()))
        self.result = result or (200, b'{"ok":true,"summary":{"interrupted":1}}')

    def request(self, host, port, method, path, body=None, timeout=None):
        self.calls.append((host, int(port), method, path))
        if int(port) in self.raise_for:
            raise RuntimeError("injected_transport_failure")
        return self.result


def _new_router(pool_map, http_pool):
    r = RouterService.__new__(RouterService)  # 免重型 __init__
    r.pool = _FakePool(pool_map)
    r._http_pool = http_pool
    return r


def test_router_reconcile_fanout_posts_to_each_shard():
    hp = _FakeHttpPool()
    r = _new_router({"s1": 11111, "s2": 22222}, hp)
    out = r.reconcile_startup_orphans()
    assert out["shard_count"] == 2
    assert {c[1] for c in hp.calls} == {11111, 22222}
    assert all(c[3] == "/session/reconcile-orphans" for c in hp.calls)
    assert out["shards"]["s1"]["ok"] is True
    assert out["shards"]["s2"]["summary"] == {"interrupted": 1}


def test_router_reconcile_failure_isolated_no_raise():
    hp = _FakeHttpPool(raise_for={22222})
    r = _new_router({"s1": 11111, "s2": 22222}, hp)
    out = r.reconcile_startup_orphans()  # 不抛
    assert out["shards"]["s1"]["ok"] is True
    assert out["shards"]["s2"]["ok"] is False
    assert "error" in out["shards"]["s2"]


# ---------------------------------------------------------------------------
# R-1：server 启动 daemon 线程触发 router 对账
# ---------------------------------------------------------------------------
def test_server_kick_triggers_router_reconcile():
    import server as server_mod

    called = threading.Event()
    seen = {"n": 0}

    class _Router:
        def reconcile_startup_orphans(self):
            seen["n"] += 1
            called.set()
            return {"shard_count": 0}

    server_mod._kick_startup_orphan_reconcile(_Router())
    assert called.wait(2.0), "启动路径必须触发孤儿对账"
    assert seen["n"] == 1


def test_server_kick_none_router_is_noop():
    import server as server_mod

    server_mod._kick_startup_orphan_reconcile(None)  # 不抛、不建线程


# ---------------------------------------------------------------------------
# SSE 续读首窗连续性（after_seq/Last-Event-ID 的核心断言；补测实现完整性）
# ---------------------------------------------------------------------------
class _CursorService:
    def __init__(self, rows):
        self._rows = rows

    def fetch_events(self, session_id=None, after_seq=-1, limit=None):
        return list(self._rows)


def test_sse_cursor_contiguous_ok():
    svc = _CursorService([{"seq": 4}])
    # 无异常 = 连续（after_seq=3 → 首帧 seq=4）
    _Handler._assert_replay_window(svc, "sid", 3)


def test_sse_cursor_gap_rejected():
    svc = _CursorService([{"seq": 7}])
    with pytest.raises(ExecutionError) as ei:
        _Handler._assert_replay_window(svc, "sid", 3)
    assert ei.value.code == "EUREKA_SEQ_GAP"
    details = ei.value.details or {}
    assert details.get("expected_seq") == 4 and details.get("actual_seq") == 7


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
