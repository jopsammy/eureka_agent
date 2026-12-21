# -*- coding: utf-8 -*-
"""F701 / R13.5 叶 P2：U0 显式 kernel backend + 不回落 4096 + A_main_kernel 可观测。

契约来源：`test_reports/f34/r13_5/decision.md` §3（R14 最小接线清单 3/4/8）。

被测语义：
1. `EUREKA_KERNEL_BACKEND=prokaryon` + 显式 `EUREKA_KERNEL_BASE_URL`：
   解析必须走显式 base；**禁止** lease / canonical 4096 回落（即使 lease 存在且 4096 健康）。
2. `prokaryon` 缺 `EUREKA_KERNEL_BASE_URL` / base 不健康（GET /api/health 非 2xx）：
   fail-closed（resolver absent；调用抛 `KernelConnectionError`），绝不静默用 4096。
3. `opencode`（缺省）：保持 lease → 显式 env → canonical 逐字行为。
4. `prokaryon` 下 reply：permission 仍不发起网络调用（fail-closed，
   抛既有异常并带 `error_code="EUREKA_CAPABILITY_MISSING"`）；question reply/reject
   自 W3 起已由核原生运行时实现，不再 fail-closed，真实投递到核端点。
5. `interrupt_session` 记录 A_main_kernel（独立于 F34 `A_main`），
   `kernel_timing_snapshot()` 暴露 last/count/sum；`kernel_backend_info()` 提供读回。

测试工艺（popper-sword-coding）：
- 观测面 = 本地 HTTP stub（ThreadingHTTPServer）逐请求记账；基线 = opencode 路径（lease）
  与 prokaryon 路径（显式 base）的行为差。
- 红先证（两跑制）：本文件先于实现写就并跑 RED（prokaryon 仍解析 lease → AssertionError），
  实现后跑 GREEN；且 `opencode` 路径仍解析 lease（判据非恒真）。
- 器械自检内建于断言：显式 stub 的 /api/health 命中数 ≥1（观测确实发生），
  lease / canonical stub 请求数为 0（确实未回落）。
- 不使用 mock 替代实现：全部走真实 httpx + 本地 HTTP server。

运行：
    python -m pytest modules/模块0_核适配层 -q -k "kernel_backend or r13_5"
"""

import asyncio
import json
import os
import re
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


# ---- 本地 HTTP stub（真实网络面；逐请求记账） --------------------------------------


class _StubState:
    def __init__(self, health_ok: bool = True) -> None:
        self.health_ok = health_ok
        self.session_id = "ses_stub"
        self.calls: list[tuple[str, str]] = []
        self.busy_polls = 0          # 前 N 次 /session/status 报 busy
        self.status_calls = 0
        self.abort_body: dict = {"success": True, "affectedSessionIds": ["ses_stub"]}
        # GET /session/:id/message 响应体（opencode 数组 / prokaryon 对象 / None=404）
        self.message_body = None
        # POST 请求体记账（默认模型注入观测面）：[(path, payload)]
        self.post_bodies: list[tuple[str, object]] = []

    def status_body(self) -> dict:
        self.status_calls += 1
        if self.status_calls <= self.busy_polls:
            return {self.session_id: {"type": "busy"}}
        return {self.session_id: {"type": "idle"}}

    def count(self, method: str, prefix: str = "") -> int:
        return sum(1 for m, p in self.calls if m == method and p.startswith(prefix))


class _StubHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args) -> None:  # noqa: D401 —— 静默测试日志
        return

    def _json(self, status: int, payload) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        state = self.server.stub_state  # type: ignore[attr-defined]
        path = urlsplit(self.path).path
        state.calls.append(("GET", path))
        if path == "/api/health":
            self._json(200 if state.health_ok else 503, {"healthy": state.health_ok})
            return
        if path == "/session/status":
            self._json(200, state.status_body())
            return
        if re.match(r"^/session/[^/]+/message$", path):
            if state.message_body is None:
                self._json(404, {"error": "not found"})
            else:
                self._json(200, state.message_body)
            return
        if re.match(r"^/session/[^/]+$", path):
            self._json(404, {"error": "not found"})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        state = self.server.stub_state  # type: ignore[attr-defined]
        path = urlsplit(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        payload = None
        if length:
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw)
            except ValueError:
                payload = raw.decode("utf-8", "replace")
        state.calls.append(("POST", path))
        state.post_bodies.append((path, payload))
        if path == "/session":
            self._json(200, {"id": "ses_created"})
            return
        if re.match(r"^/session/[^/]+/abort$", path):
            self._json(200, dict(state.abort_body))
            return
        if re.match(r"^/permission/[^/]+/reply$", path):
            self._json(200, True)
            return
        if re.match(r"^/question/[^/]+/(reply|reject)$", path):
            self._json(200, True)
            return
        # 2026-12-08：prokaryon strict question reply/reject 走 session-scoped（registry 在 shard）。
        if re.match(r"^/session/[^/]+/question/[^/]+/(reply|reject)$", path):
            self._json(200, True)
            return
        self._json(404, {"error": "not found"})


class _Stub:
    def __init__(self, health_ok: bool = True) -> None:
        self.state = _StubState(health_ok=health_ok)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _StubHandler)
        self.server.daemon_threads = True  # type: ignore[attr-defined]
        self.server.stub_state = self.state  # type: ignore[attr-defined]
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def port(self) -> int:
        return int(self.server.server_address[1])

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> "_Stub":
        self._thread.start()
        return self

    def stop(self) -> None:
        try:
            self.server.shutdown()
        finally:
            self.server.server_close()
            self._thread.join(timeout=5.0)


@pytest.fixture
def stub():
    s = _Stub().start()
    try:
        yield s
    finally:
        s.stop()


def _clear_backend_runtime_state() -> None:
    """清模块级缓存/快照（缺省容忍缺失——RED 跑在实现之前，fixture 不得先崩）。"""
    cache = getattr(kernel, "_BACKEND_HEALTH", None)
    if isinstance(cache, dict):
        cache.clear()
    state = getattr(kernel, "_KERNEL_TIMING_STATE", None)
    lock = getattr(kernel, "_KERNEL_TIMING_LOCK", None)
    if isinstance(state, dict) and lock is not None:
        with lock:
            state.update({
                "last": None, "count": 0, "sum_ms": 0.0,
                "confirmed_count": 0, "unconfirmed_count": 0,
            })


@pytest.fixture(autouse=True)
def _reset_backend_runtime_state():
    """每案重置健康缓存与计时快照（模块级缓存，非实现细节 mock）。"""
    _clear_backend_runtime_state()
    yield
    _clear_backend_runtime_state()


# ---- 工具 --------------------------------------------------------------------------


def _write_lease(tmp_path, port: int) -> str:
    """写一份「ready + pid 活」的 lease（pid=本进程，保证 lease_kernel_port 采用）。"""
    path = tmp_path / "kernel_instance.json"
    path.write_text(json.dumps({
        "kind": "kernel_lease",
        "state": "ready",
        "pid": os.getpid(),
        "actualPort": port,
        "actualBaseUrl": f"http://127.0.0.1:{port}",
    }), encoding="utf-8")
    return str(path)


def _no_lease(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", str(tmp_path / "absent_lease.json"))


def _require(name: str):
    fn = getattr(kernel, name, None)
    assert fn is not None, f"缺失 {name}（RED：改前未实现该读回/观测面）"
    return fn


def _run(coro):
    return asyncio.run(coro)


# ---- 1. prokaryon：显式 base 优先，绝不回落 lease / canonical 4096（红主断言） ---------


def test_prokaryon_uses_explicit_base_not_lease_or_4096(monkeypatch, tmp_path):
    explicit = _Stub().start()
    lease_stub = _Stub().start()
    canonical_stub = _Stub().start()
    try:
        monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
        monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", explicit.base)
        monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", _write_lease(tmp_path, lease_stub.port))
        monkeypatch.setattr(kernel, "CANONICAL_KERNEL_PORT", canonical_stub.port)

        resolved = kernel.resolve_shared_kernel_endpoint()

        # 红主断言：改前 resolver 无条件先吃 lease（即使 backend=prokaryon），返回
        # (lease_port, "lease") —— 本断言在改前抛 AssertionError。
        assert resolved == (explicit.port, "explicit"), (
            f"prokaryon 必须解析到显式 base；实际 {resolved!r}"
            f"（lease={lease_stub.port}, canonical={canonical_stub.port}）"
        )
        assert resolved[0] != 4096, "绝不静默使用 canonical 4096"
        assert kernel._resolve_initial_kernel_base() == explicit.base

        # 器械自检：观测动作确实发生（显式 base 被探测），且 lease/canonical 未被触碰。
        assert explicit.state.count("GET", "/api/health") >= 1
        assert lease_stub.state.calls == [], "lease 不得被探测（prokaryon 禁止回落）"
        assert canonical_stub.state.calls == [], "canonical 不得被探测（prokaryon 禁止回落）"
    finally:
        explicit.stop()
        lease_stub.stop()
        canonical_stub.stop()


def test_opencode_path_still_resolves_lease(monkeypatch, tmp_path):
    """判据非恒真：同一 resolver 在 opencode 路径仍走 lease（行为逐字不变）。"""
    lease_stub = _Stub().start()
    canonical_stub = _Stub().start()
    try:
        monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
        monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", _write_lease(tmp_path, lease_stub.port))
        monkeypatch.setattr(kernel, "CANONICAL_KERNEL_PORT", canonical_stub.port)

        resolved = kernel.resolve_shared_kernel_endpoint()

        assert resolved == (lease_stub.port, "lease")
        assert lease_stub.state.count("GET", "/api/health") >= 1
        assert canonical_stub.state.calls == []
    finally:
        lease_stub.stop()
        canonical_stub.stop()


def test_opencode_canonical_fallback_unchanged(monkeypatch, tmp_path):
    canonical_stub = _Stub().start()
    try:
        monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
        _no_lease(tmp_path, monkeypatch)
        monkeypatch.setattr(kernel, "CANONICAL_KERNEL_PORT", canonical_stub.port)

        assert kernel.resolve_shared_kernel_endpoint() == (canonical_stub.port, "canonical")
        assert canonical_stub.state.count("GET", "/api/health") >= 1
    finally:
        canonical_stub.stop()


# ---- 2. prokaryon：缺 base / base 不健康 → fail-closed ------------------------------


def test_prokaryon_missing_base_fail_closed(monkeypatch, tmp_path):
    lease_stub = _Stub().start()
    canonical_stub = _Stub().start()
    try:
        monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
        monkeypatch.delenv("EUREKA_KERNEL_BASE_URL", raising=False)
        monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", _write_lease(tmp_path, lease_stub.port))
        monkeypatch.setattr(kernel, "CANONICAL_KERNEL_PORT", canonical_stub.port)
        # 防改前（无 strict 分支）把 create_session 打到真实核：锚点指向本案 stub。
        monkeypatch.setattr(kernel, "KERNEL_BASE_URL", lease_stub.base)

        assert kernel.resolve_shared_kernel_endpoint() == (None, "absent")
        assert kernel._resolve_initial_kernel_base() == ""
        with pytest.raises(kernel.KernelConnectionError) as exc:
            _run(kernel.create_session())
        assert "EUREKA_KERNEL_BASE_URL" in str(exc.value)

        info = _require("kernel_backend_info")()
        assert info["backend"] == "prokaryon" and info["strict"] is True
        assert info["source"] == "absent" and info["health"] is False
        assert info["state"] == "down"

        # 器械自检：缺配置时未发起任何核 HTTP 观测（lease/canonical 均零请求）。
        assert lease_stub.state.calls == []
        assert canonical_stub.state.calls == []
    finally:
        lease_stub.stop()
        canonical_stub.stop()


def test_prokaryon_unhealthy_base_fail_closed(monkeypatch, tmp_path):
    bad = _Stub(health_ok=False).start()
    lease_stub = _Stub().start()
    canonical_stub = _Stub().start()
    try:
        monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
        monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", bad.base)
        monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", _write_lease(tmp_path, lease_stub.port))
        monkeypatch.setattr(kernel, "CANONICAL_KERNEL_PORT", canonical_stub.port)
        # 防改前（无 strict 分支）把 create_session 打到真实核：锚点指向本案不健康 stub。
        monkeypatch.setattr(kernel, "KERNEL_BASE_URL", bad.base)

        assert kernel.resolve_shared_kernel_endpoint() == (None, "absent")
        info = _require("kernel_backend_info")()
        assert info["backend"] == "prokaryon"
        assert info["base_url"] == bad.base
        assert info["source"] == "explicit"
        assert info["health"] is False and info["state"] == "down"

        with pytest.raises(kernel.KernelConnectionError):
            _run(kernel.create_session())

        # 器械自检：健康门确实发生（/api/health 命中 ≥1），且业务请求未发出、
        # 未回落 lease/canonical。
        assert bad.state.count("GET", "/api/health") >= 1
        assert bad.state.count("POST", "/session") == 0
        assert lease_stub.state.calls == []
        assert canonical_stub.state.calls == []
    finally:
        bad.stop()
        lease_stub.stop()
        canonical_stub.stop()


# ---- 3. prokaryon：permission fail-closed / question 原生转发（W3） ----------------


def test_prokaryon_permission_fail_closed_question_forwarded(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    # permission 仍无核实现 → 网络之前 fail-closed（不发起网络调用）。
    with pytest.raises(kernel.PermissionReplyError) as perm_exc:
        _run(kernel.reply_permission("ses_stub", "per_1", "once"))
    assert getattr(perm_exc.value, "error_code", None) == "EUREKA_CAPABILITY_MISSING"
    assert "EUREKA_CAPABILITY_MISSING" in str(perm_exc.value)
    assert stub.state.count("POST", "/permission/") == 0

    # W3：question reply/reject 已由核原生运行时实现 → strict 不再 fail-closed，真实投递。
    # 2026-12-08 跨进程回传修复：prokaryon strict 必须走 session-scoped 端点（registry 在 shard
    # 子进程内）；非 session 端点会命中 router 主进程空 registry → question_not_found。
    _run(kernel.reply_question("ses_stub", "que_1", "是"))
    _run(kernel.reply_question_answers("ses_stub", "que_2", [["是"]]))
    _run(kernel.reject_question("ses_stub", "que_3"))
    assert stub.state.count("POST", "/session/ses_stub/question/que_1/reply") == 1
    assert stub.state.count("POST", "/session/ses_stub/question/que_2/reply") == 1
    assert stub.state.count("POST", "/session/ses_stub/question/que_3/reject") == 1
    # 反事实：strict 不得再打非 session 端点（否则回到空 registry 446 旧缺陷）。
    assert stub.state.count("POST", "/question/que_1/reply") == 0
    assert stub.state.count("POST", "/question/que_2/reply") == 0
    assert stub.state.count("POST", "/question/que_3/reject") == 0


def test_opencode_reply_paths_still_reach_kernel(monkeypatch, stub):
    """判据非恒真：opencode 路径 reply 仍真实投递（不因新 fail-closed 分支误伤）。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    _run(kernel.reply_permission("ses_stub", "per_1", "once"))
    _run(kernel.reply_question("ses_stub", "que_1", "是"))

    assert stub.state.count("POST", "/permission/per_1/reply") == 1
    assert stub.state.count("POST", "/question/que_1/reply") == 1


# ---- 4. A_main_kernel：interrupt 有界确认 + 计时快照 ---------------------------------


def test_a_main_kernel_status_poll_timing(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setenv("U0_A_MAIN_KERNEL_POLL_INTERVAL_S", "0.01")
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.session_id = "ses_t"
    stub.state.busy_polls = 2
    stub.state.abort_body = {"success": True, "affectedSessionIds": ["ses_t"]}

    result = _run(kernel.interrupt_session("ses_t"))

    assert result == {"success": True, "affectedSessionIds": ["ses_t"]}
    snapshot = _require("kernel_timing_snapshot")()
    last = snapshot["last"]
    assert last is not None
    assert snapshot["metric"] == "A_main_kernel"
    assert last["backend"] == "prokaryon"
    assert last["confirmed"] is True and last["confirm_source"] == "status_poll"
    assert isinstance(last["t_interrupt_request"], int)
    assert isinstance(last["t_idle_confirmed"], int)
    assert last["t_idle_confirmed"] >= last["t_interrupt_request"]
    assert isinstance(last["a_main_kernel_ms"], float) and last["a_main_kernel_ms"] >= 0.0
    assert snapshot["count"] == 1
    assert abs(snapshot["sum_ms"] - last["a_main_kernel_ms"]) < 1e-6

    # 器械自检：abort 发出 + status 轮询确实发生（busy 两次后 idle）。
    assert stub.state.count("POST", "/session/ses_t/abort") == 1
    assert stub.state.count("GET", "/session/status") >= 3


def test_a_main_kernel_uses_abort_confirmed_at(monkeypatch, stub):
    """abort 响应带 confirmedAt ⇒ 直接确认，不额外轮询（也保证 opencode 路径逐字不变）。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.session_id = "ses_c"
    stub.state.abort_body = {
        "success": True,
        "affectedSessionIds": ["ses_c"],
        "confirmedAt": "2026-11-13T02:00:00.000Z",
    }

    _run(kernel.interrupt_session("ses_c"))

    snapshot = _require("kernel_timing_snapshot")()
    last = snapshot["last"]
    assert last["confirmed"] is True
    assert last["confirm_source"] == "abort_response"
    assert last["t_idle_confirmed"] == int(
        datetime(2026, 11, 13, 2, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
    assert last["a_main_kernel_ms"] >= 0.0
    assert stub.state.count("GET", "/session/status") == 0


def test_opencode_interrupt_keeps_single_request(monkeypatch, stub):
    """opencode 中断路径不新增请求（逐字兼容；无 confirmedAt 时不做确认轮询）。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.abort_body = {"success": True, "affectedSessionIds": ["ses_stub"]}

    _run(kernel.interrupt_session("ses_stub"))

    assert stub.state.count("POST", "/session/ses_stub/abort") == 1
    assert stub.state.count("GET", "/session/status") == 0
    last = _require("kernel_timing_snapshot")()["last"]
    assert last["confirmed"] is False and last["confirm_source"] is None
    # null_semantics（R13.5 metrics_schema）：缺失 = null，绝不写 0。
    assert last["a_main_kernel_ms"] is None and last["t_idle_confirmed"] is None


# ---- 5. readback 形状 + bridge 语义 ------------------------------------------------


def test_kernel_backend_info_shape_opencode(monkeypatch):
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    info = _require("kernel_backend_info")()
    assert set(info) >= {"backend", "base_url", "source", "health", "strict", "state"}
    assert info["backend"] == "opencode" and info["strict"] is False
    assert info["health"] in (True, False, None)
    assert info["state"] in ("up", "down", "unknown")


def test_bridge_healthz_block_and_capability_status(monkeypatch, stub):
    from 模块0_核适配层 import u0_http_bridge as bridge

    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    block = bridge.kernel_backend_healthz_block()
    assert block["backend"] == "prokaryon" and block["strict"] is True
    assert block["base_url"] == stub.base

    with pytest.raises(kernel.PermissionReplyError) as exc:
        _run(kernel.reply_permission("ses_stub", "per_1", "once"))
    # capability-missing ⇒ 501（语义化 5xx；不得 200）；既有普通异常仍 502。
    assert bridge.error_status(exc.value) == 501
    assert bridge.error_status(kernel.PermissionReplyError("plain")) == 502
    assert bridge.error_status(kernel.QuestionReplyError("plain")) == 502


# ---- 6. 历史消息投影：prokaryon 对象 {messages:[...]} → opencode 数组 ----------------
# 缺陷（R13.5 smoke 缺口）：prokaryon GET /session/:id/message 返回
# {session_id,messages,next_cursor}，而 U0 期望数组 Array({info,parts})；
# 旧解析把对象当非法 → 回退 /api/session/:id/message（prokaryon 无该面）→ 404 抛错。
# 观测面 = 本地 stub 的 /session/:id/message 形状与 legacy /api/session/ 请求计数；
# 基线 = opencode 数组路径（逐字不变）。红先证：实现前本组用例应失败。


def test_prokaryon_message_object_projected_to_array(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.message_body = {
        "session_id": "ses_m",
        "next_cursor": None,
        "messages": [
            {
                "message_id": "m1", "role": "user", "seq": 0, "created_at_ms": 1000,
                "parts": [{
                    "part_id": "p1", "type": "text", "seq": 0,
                    "data": {"text": "hello"},
                }],
            },
            {
                "message_id": "m2", "role": "assistant", "seq": 1, "created_at_ms": 2000,
                "parts": [
                    {"part_id": "p2", "type": "text", "seq": 1, "data": {"text": "world"}},
                    {"part_id": "p3", "type": "tool_call", "seq": 2,
                     "data": {"name": "bash", "tool_call_id": "call_1", "arguments": {"cmd": "ls"}}},
                    {"part_id": "p4", "type": "tool_result", "seq": 3,
                     "data": {"ok": True, "content": "out", "tool_call_id": "call_1"}},
                ],
            },
        ],
    }

    messages = _run(kernel.fetch_session_messages("ses_m"))

    # 红主断言（改前：对象被当非法 -> 回退 legacy -> stub 404 -> KernelConnectionError）
    assert isinstance(messages, list) and len(messages) == 2
    latest = messages[0]
    assert latest["id"] == "m2" and latest["type"] == "assistant"
    assert latest["time"] == {"created": 2000}
    content = latest["content"]
    text_part = [p for p in content if p.get("type") == "text"][0]
    assert text_part["text"] == "world"
    assert text_part["id"] == "p2" and text_part["messageID"] == "m2"
    tool_part = [p for p in content if p.get("type") == "tool"][0]
    assert tool_part["id"] == "call_1" and tool_part["name"] == "bash"
    assert tool_part["partID"] == "p3" and tool_part["messageID"] == "m2"
    assert tool_part["state"] == {"status": "completed", "output": "out"}
    # 最旧消息在后（opencode 倒序契约）
    assert messages[1]["id"] == "m1" and messages[1]["type"] == "user"
    assert messages[1]["content"][0]["text"] == "hello"
    # 器械自检：strict 路径未回退 opencode 旧 API。
    assert stub.state.count("GET", "/session/ses_m/message") == 1
    assert stub.state.count("GET", "/api/session/") == 0


def test_prokaryon_empty_messages_returns_empty_list(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.message_body = {"session_id": "ses_e", "messages": [], "next_cursor": None}

    assert _run(kernel.fetch_session_messages("ses_e")) == []
    assert stub.state.count("GET", "/api/session/") == 0


def test_prokaryon_missing_fields_not_filled_with_zero(monkeypatch, stub):
    """缺字段不伪造：无 created_at_ms / 无 parts → 不写 time/content（更不写 0）。"""
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.message_body = {
        "messages": [{"message_id": "m9", "role": "user", "parts": []}],
    }

    messages = _run(kernel.fetch_session_messages("ses_m9"))

    assert len(messages) == 1
    msg = messages[0]
    assert msg["id"] == "m9" and msg["type"] == "user"
    assert "time" not in msg
    assert "content" not in msg


def test_opencode_message_array_path_unchanged(monkeypatch, stub):
    """opencode 路径逐字不变：数组 {info,parts} 仍走既有投影（不进入 prokaryon 分支）。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.message_body = [{
        "info": {"id": "m1", "role": "assistant", "time": {"created": 5}},
        "parts": [{"type": "text", "text": "hi"}],
    }]

    messages = _run(kernel.fetch_session_messages("ses_o"))

    assert len(messages) == 1
    assert messages[0]["id"] == "m1" and messages[0]["type"] == "assistant"
    assert messages[0]["time"] == {"created": 5}
    assert messages[0]["content"][0]["text"] == "hi"


def test_opencode_object_body_falls_back_to_legacy_unchanged(monkeypatch, stub):
    """opencode 路径逐字不变：对象体仍按既有逻辑忽略并回退 legacy API（stub 404 → 抛）。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    stub.state.message_body = {"session_id": "ses_o", "messages": []}

    with pytest.raises(kernel.KernelConnectionError):
        _run(kernel.fetch_session_messages("ses_o"))
    assert stub.state.count("GET", "/api/session/ses_o/message") == 1


# ---- 7. prokaryon 默认模型注入（EUREKA_KERNEL_DEFAULT_MODEL） ------------------------
# 根因（dev-51 实测）：cherry createKernelSession 未传 model；prokaryon 原生要求
# model={provider,model_id}（session/execution.py create_session），否则 400
# "model 缺失（必填）"。默认模型只在 prokaryon 下注入；opencode 逐字不变。
# 观测面 = stub 收到的 POST /session 请求体；基线 = opencode 路径（不注入）。


def _last_post_body(stub, path: str):
    rows = [body for p, body in stub.state.post_bodies if p == path]
    return rows[-1] if rows else None


def test_prokaryon_injects_default_model_when_missing(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    _run(kernel.create_session())

    body = _last_post_body(stub, "/session")
    assert body is not None
    # 红主断言：改前 create_session 不带 model（prokaryon 400）。
    assert body.get("model") == {"provider": "deepseek", "model_id": "deepseek-flash"}

    info = _require("kernel_backend_info")()
    assert info.get("default_model") == "deepseek:deepseek-flash"


def test_prokaryon_injects_default_model_for_empty_model_dict(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    _run(kernel.create_session(model={}))

    body = _last_post_body(stub, "/session")
    assert body.get("model") == {"provider": "deepseek", "model_id": "deepseek-flash"}


def test_prokaryon_explicit_model_not_overridden(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)
    explicit = {"provider": "other", "model_id": "m1"}

    _run(kernel.create_session(model=explicit))

    assert _last_post_body(stub, "/session").get("model") == explicit


def test_prokaryon_no_default_model_env_does_not_inject(monkeypatch, stub):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_BASE_URL", stub.base)
    monkeypatch.delenv("EUREKA_KERNEL_DEFAULT_MODEL", raising=False)
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    _run(kernel.create_session())

    body = _last_post_body(stub, "/session")
    assert "model" not in body, "未配置默认模型时不得伪造（保留 prokaryon 400 透传）"
    assert _require("kernel_backend_info")().get("default_model") is None


def test_opencode_does_not_inject_default_model(monkeypatch, stub):
    """opencode 行为逐字不变：即使配置了默认模型 env，也不得注入。"""
    monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")
    monkeypatch.setattr(kernel, "KERNEL_BASE_URL", stub.base)

    _run(kernel.create_session())

    body = _last_post_body(stub, "/session")
    assert "model" not in body
