"""F701-wiring P1 · prokaryon opencode 兼容别名层（additive）HTTP 级验证。

RED 语义（改动前）：以下路径全部不存在 -> 404
    /api/health · POST /session/{id}/prompt_async · POST /session/{id}/abort ·
    GET /session/{id} · GET /session/status · GET /event ·
    POST /permission/{rid}/reply · POST /question/{rid}/reply
GREEN 语义（改动后）：200 / 204 / 501（reply 显式 fail-closed）；既有
    `/healthz` 与 `/api/event` 行为不变。

判据非恒真自证（区分力）：
- `GET /session/{不存在的 id}` 必须 404 —— 存在性判据不是「有路径就 2xx」；
- `prompt_async` 空 parts 必须 400 —— 提取/校验判据不是恒真；
- 未知路径（含错误 method 的 reply 路径）仍 404 —— 未把 404 洗成 2xx。

映射依据（只读）：
- `compat/proposed_schemas/prokaryon/http_api.schema.json`（§prompt_request /
  §sse_frame / §state_frame）与 `event_envelope.schema.json`（事件信封字段）。
- `模块0_核适配层/u0_kernel_adapter.py`：`fetch_busy_session_ids`（`type != "idle"`
  即 busy）、`create_session`（读响应 `id`）、`send_prompt`（`parts`）、
  `interrupt_session`（abort 返对象）、`_normalize_event`（`properties` -> `data`）。

器械自检：每个用例断言前均读取真实 HTTP 响应（status/headers/body 可读）。
时间墙：`session/conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from errors import ExecutionError  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_session_id  # noqa: E402


# ---------------------------------------------------------------------------
# fake service（只承载别名映射要用的既有 service 面；不复制业务逻辑）
# ---------------------------------------------------------------------------


class _FakeService:
    def __init__(self) -> None:
        self.sessions: dict[str, dict] = {}
        self.prompts: list[tuple[str, dict]] = []
        self.created_models: list[Any] = []
        self.adopted_models: list[Any] = []
        self.rejections = 0
        self.sse_drops = 0
        self.events: list[dict] = []

    def create_session(self, body):
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        agent = body.get("agent")
        model = body.get("model")
        if not isinstance(agent, str) or not agent.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错")
        # 与真实 service 同口径：provider/model_id 必须为非空字符串（execution.py:196-203）
        provider = model.get("provider") if isinstance(model, dict) else None
        model_id = model.get("model_id") if isinstance(model, dict) else None
        if not isinstance(provider, str) or not provider.strip() \
                or not isinstance(model_id, str) or not model_id.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "model 缺失或类型错")
        self.created_models.append(dict(model))
        sid = body.get("session_id") or new_session_id()
        if sid not in self.sessions:
            self.sessions[sid] = {
                "session_id": sid, "created_at_ms": int(time.time() * 1000),
                "state": "idle", "version": 0, "seq": -1, "fencing_token": 1,
                "executor_shard_id": "shard-0", "executor_pid": os.getpid(),
            }
        return 201, dict(self.sessions[sid])

    def adopt_session(self, body):
        """adopt 的兼容输入落点（真实 service 的 adopt 不校验 model；此处记录投影结果）。"""
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        session_id = body.get("session_id")
        if not isinstance(session_id, str) or not session_id:
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 缺失")
        self.adopted_models.append(body.get("model"))
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id, "created_at_ms": int(time.time() * 1000),
                "state": "idle", "version": 0, "seq": -1, "fencing_token": 1,
                "executor_shard_id": "shard-0", "executor_pid": os.getpid(),
            }
        return 200, dict(self.sessions[session_id])

    def prompt(self, session_id, body):
        meta = self._require(session_id)
        text = body.get("text") if isinstance(body, dict) else None
        parts = body.get("parts") if isinstance(body, dict) else None
        has_text = isinstance(text, str) and text != ""
        has_parts = isinstance(parts, list) and len(parts) > 0
        if has_text == has_parts:
            raise ExecutionError("EUREKA_BAD_REQUEST", "text 与 parts 恰好一个非空",
                                 session_id, {"field": "text|parts"})
        if has_parts:
            for item in parts:
                if not isinstance(item, dict) or item.get("type") != "text" \
                        or not isinstance(item.get("text"), str):
                    raise ExecutionError("EUREKA_BAD_REQUEST",
                                         "parts 只支持 {type:'text', text:string}", session_id)
        self.prompts.append((session_id, dict(body)))
        meta["state"] = "busy"
        meta["version"] += 1
        return 202, {"session_id": session_id, "message_id": "msg_" + "0" * 26,
                     "admitted_seq": 0, "delivery": "steer",
                     "admitted_at_ms": int(time.time() * 1000),
                     "state": "busy", "version": meta["version"]}

    def interrupt(self, session_id, body):
        meta = self._require(session_id)
        state_at_accept = meta["state"]
        meta["state"] = "idle"
        return 202, {"session_id": session_id, "interrupt_id": "int_" + "0" * 26,
                     "accepted_at_ms": int(time.time() * 1000),
                     "state_at_accept": state_at_accept, "original_state": state_at_accept,
                     "fencing_token": meta["fencing_token"]}

    def state(self, session_id):
        return dict(self._require(session_id))

    def list_sessions(self, cursor=None, limit=50, state_filter=None):
        rows = [{
            "session_id": sid, "state": meta["state"], "version": meta["version"],
            "seq": meta["seq"], "created_at_ms": meta["created_at_ms"],
            "updated_at_ms": meta["created_at_ms"], "agent": "eureka",
            "executor_shard_id": meta["executor_shard_id"], "terminal_reason": None,
        } for sid, meta in self.sessions.items()]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        return {"sessions": rows[:limit], "next_cursor": None}

    def messages(self, session_id, after_seq=-1, limit=50):
        self._require(session_id)
        return {"session_id": session_id, "messages": [], "next_cursor": None}

    def healthz(self):
        return {"ok": True, "role": "executor", "instance_id": "compat-fake",
                "pid": os.getpid(), "uptime_ms": 1, "ready": True,
                "now_ms": int(time.time() * 1000), "pool": {}, "counters": {},
                "instance": {"offset": 0, "http_port": 0, "pid": os.getpid()}}

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        return list(self.events)[:limit]

    def exists(self, session_id):
        return session_id in self.sessions

    def note_rejection(self):
        self.rejections += 1

    def emit_question_event(self, session, event_type, data):
        """W3：question_runtime 的 durable 发射面替身（记录事件）。"""
        self.events.append({"type": event_type, "data": dict(data)})
        return {"ok": True}

    def note_sse_drop(self):
        self.sse_drops += 1

    def shutdown(self):
        return None

    def _require(self, session_id):
        meta = self.sessions.get(session_id)
        if meta is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return meta


class _Cfg:
    instance_id = "compat-test"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


def _start(app) -> dict:
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return {"app": app, "server": server, "thread": thread,
            "host": "127.0.0.1", "port": int(server.server_address[1])}


def _stop(stack) -> None:
    try:
        stack["app"].stop()
    finally:
        stack["server"].shutdown()
        stack["server"].server_close()
        stack["thread"].join(timeout=5)


@pytest.fixture
def stack():
    service = _FakeService()
    app = ExecutionApp(service=service, config=_Cfg())
    started = _start(app)
    started["service"] = service
    try:
        yield started
    finally:
        _stop(started)


# ---------------------------------------------------------------------------
# HTTP 工具（204 无响应体）
# ---------------------------------------------------------------------------


def _maybe_json(raw: bytes):
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        return {"__raw__": raw.decode("utf-8", "replace")}


def _request(stack, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://{stack['host']}:{stack['port']}{path}",
        data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            return int(response.status), _maybe_json(raw), raw
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), _maybe_json(raw), raw


def _create(stack) -> str:
    sid = new_session_id()
    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "probe", "model_id": "probe"},
    })
    assert status == 201, body
    return sid


def _read_sse_frames(response, want: int = 1, timeout_s: float = 6.0) -> list[dict]:
    """读取前 want 个 data 帧（注释/event/id 行忽略）；有界，不无界等待。"""
    frames: list[dict] = []
    data_lines: list[str] = []
    deadline = time.monotonic() + timeout_s
    while len(frames) < want:
        assert time.monotonic() < deadline, f"SSE 未在 {timeout_s}s 内收到 {want} 帧"
        line = response.readline()
        if not line:
            break
        text = line.decode("utf-8", "replace").rstrip("\r\n")
        if text == "":
            if data_lines:
                frames.append(json.loads("\n".join(data_lines)))
                data_lines = []
            continue
        if text.startswith("data:"):
            data_lines.append(text[len("data:"):].lstrip())
    return frames


# ---------------------------------------------------------------------------
# 1) /api/health（就绪 200 / 未就绪 503）；/healthz 行为不变
# ---------------------------------------------------------------------------


def test_api_health_ready_and_healthz_unchanged(stack):
    status, body, _ = _request(stack, "GET", "/api/health")
    assert status == 200, body
    assert body.get("healthy") is True, body
    assert body.get("ok") is True, body

    status, body, _ = _request(stack, "GET", "/healthz")
    assert status == 200, body
    assert body.get("ok") is True, body
    assert body.get("ready") is True, body


def test_api_health_unready_503_and_healthz_unchanged():
    unready = _start(ExecutionApp(config=_Cfg(), not_ready_reason="probe-not-ready"))
    try:
        status, body, _ = _request(unready, "GET", "/api/health")
        assert status == 503, body
        assert body.get("healthy") is False, body
        assert body.get("ok") is False, body
        assert body.get("reason"), body

        status, body, _ = _request(unready, "GET", "/healthz")
        assert status == 503, body
        assert body.get("ok") is False, body
        assert body.get("code") == "EUREKA_NOT_READY", body
    finally:
        _stop(unready)


# ---------------------------------------------------------------------------
# 2) POST /session 响应含 opencode `id`（既有 session_id 字段不变）
# ---------------------------------------------------------------------------


def test_create_session_projects_id(stack):
    sid = new_session_id()
    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "probe", "model_id": "probe"},
    })
    assert status == 201, body
    assert body.get("id") == sid, body
    assert body.get("session_id") == sid, body


# ---------------------------------------------------------------------------
# 3) POST /session/{id}/prompt_async -> prompt，成功 204；非法输入 400/404
# ---------------------------------------------------------------------------


def test_prompt_async_alias_maps_parts_to_prompt(stack):
    sid = _create(stack)
    status, body, raw = _request(stack, "POST", f"/session/{sid}/prompt_async",
                                 {"parts": [{"type": "text", "text": "hello"}]})
    assert status == 204, (status, body)
    assert raw == b"", raw
    assert stack["service"].prompts[-1] == (sid, {"text": "hello"}), stack["service"].prompts


def test_prompt_async_rejects_empty_parts(stack):
    sid = _create(stack)
    status, body, _ = _request(stack, "POST", f"/session/{sid}/prompt_async", {"parts": []})
    assert status == 400, body
    assert body.get("code") == "EUREKA_BAD_REQUEST", body

    status, body, _ = _request(stack, "POST", f"/session/{sid}/prompt_async",
                               {"parts": [{"type": "image", "text": "x"}]})
    assert status == 400, body


def test_prompt_async_unknown_session_404(stack):
    status, body, _ = _request(stack, "POST", f"/session/{new_session_id()}/prompt_async",
                               {"parts": [{"type": "text", "text": "x"}]})
    assert status == 404, body
    assert body.get("code") == "EUREKA_SESSION_NOT_FOUND", body


# ---------------------------------------------------------------------------
# 4) POST /session/{id}/abort -> interrupt，opencode `{success,...}`
# ---------------------------------------------------------------------------


def test_abort_alias_maps_to_interrupt(stack):
    sid = _create(stack)
    assert _request(stack, "POST", f"/session/{sid}/prompt_async",
                    {"parts": [{"type": "text", "text": "run"}]})[0] == 204
    status, body, _ = _request(stack, "POST", f"/session/{sid}/abort", {})
    assert status == 200, body
    assert body.get("success") is True, body
    assert body.get("affectedSessionIds") == [sid], body
    assert body.get("targetSessionId") == sid, body
    assert _request(stack, "GET", f"/session/{sid}")[1].get("state") == "idle"


def test_abort_unknown_session_404(stack):
    status, body, _ = _request(stack, "POST", f"/session/{new_session_id()}/abort", {})
    assert status == 404, body


# ---------------------------------------------------------------------------
# 5) GET /session/{id} -> state（存在 200 / 不存在 404）
# ---------------------------------------------------------------------------


def test_get_session_alias_reads_state(stack):
    sid = _create(stack)
    status, body, _ = _request(stack, "GET", f"/session/{sid}")
    assert status == 200, body
    assert body.get("id") == sid, body
    assert body.get("session_id") == sid, body
    assert body.get("state") == "idle", body


def test_get_session_unknown_404(stack):
    status, body, _ = _request(stack, "GET", f"/session/{new_session_id()}")
    assert status == 404, body
    assert body.get("code") == "EUREKA_SESSION_NOT_FOUND", body


# ---------------------------------------------------------------------------
# 6) GET /session/status -> {sessionID: {"type": "busy"|"idle"}}（U0 解析口径）
# ---------------------------------------------------------------------------


def test_session_status_alias_matches_u0_busy_predicate(stack):
    busy_sid = _create(stack)
    idle_sid = _create(stack)
    assert _request(stack, "POST", f"/session/{busy_sid}/prompt_async",
                    {"parts": [{"type": "text", "text": "run"}]})[0] == 204

    status, body, _ = _request(stack, "GET", "/session/status")
    assert status == 200, body
    assert isinstance(body, dict), body
    assert body.get(busy_sid) == {"type": "busy"}, body
    assert body.get(idle_sid) == {"type": "idle"}, body

    # u0_kernel_adapter.fetch_busy_session_ids 的判读谓词（type != "idle"）
    busy_ids = [sid for sid, info in body.items()
                if isinstance(info, dict) and info.get("type") != "idle"]
    assert busy_ids == [busy_sid], busy_ids


# ---------------------------------------------------------------------------
# 7) GET /event -> SSE {id,type,properties}；server.connected + 未知事件不崩
# ---------------------------------------------------------------------------


def test_event_alias_sse_envelope(stack):
    sid = _create(stack)
    stack["service"].events = [
        {"event_id": "evt_" + "a" * 26, "aggregate_id": sid, "seq": 0,
         "type": "session.created", "data": {"session_id": sid, "agent": "eureka"},
         "appended_at_ms": 1},
        {"event_id": "evt_" + "b" * 26, "aggregate_id": sid, "seq": 1,
         "type": "vendor.unknown.event", "data": {"x": 1}, "appended_at_ms": 2},
    ]
    response = urllib.request.urlopen(
        f"http://{stack['host']}:{stack['port']}/event", timeout=6)
    try:
        assert response.status == 200
        assert response.headers.get("Content-Type", "").startswith("text/event-stream")
        frames = _read_sse_frames(response, want=3)
    finally:
        response.close()

    assert frames[0].get("type") == "server.connected", frames
    assert frames[0].get("properties") == {}, frames
    created = frames[1]
    assert created.get("id") == "evt_" + "a" * 26, created
    assert created.get("type") == "session.created", created
    assert "properties" in created and "data" not in created, created
    assert created["properties"].get("session_id") == sid, created
    assert created["properties"].get("sessionID") == sid, created
    # add-only：顶层透传 appended_at_ms / seq（properties 内既有字段不变）。
    assert created.get("appended_at_ms") == 1, created
    assert created.get("seq") == 0, created
    unknown = frames[2]
    assert unknown.get("type") == "vendor.unknown.event", unknown
    assert unknown.get("properties") == {"x": 1, "sessionID": sid}, unknown
    assert unknown.get("appended_at_ms") == 2, unknown
    assert unknown.get("seq") == 1, unknown


# ---------------------------------------------------------------------------
# 8) permission reply 显式 fail-closed（501）；question reply/reject 原生端点（W3）
# ---------------------------------------------------------------------------


def test_permission_501_question_unknown_404(stack):
    before = stack["service"].rejections
    status, body, _ = _request(stack, "POST", "/permission/req-1/reply", {"reply": "once"})
    assert status == 501, body
    assert body.get("code") == "EUREKA_CAPABILITY_MISSING", body
    assert "does not implement" in str(body.get("message", "")), body

    # W3：question 端点已实现；未知 request_id -> 404（闭集码），不再 501。
    status, body, _ = _request(stack, "POST", "/question/req-2/reply", {"answers": [["a"]]})
    assert status == 404, body
    assert body.get("code") == "EUREKA_SESSION_NOT_FOUND", body
    status, body, _ = _request(stack, "POST", "/question/req-2/reject", {})
    assert status == 404, body
    assert body.get("code") == "EUREKA_SESSION_NOT_FOUND", body

    assert stack["service"].rejections == before + 3, stack["service"].rejections


def test_question_http_roundtrip_reaches_runtime(stack):
    """W3：核 HTTP /question/:rid/reply 驱动 question_runtime，答复回填等待方。"""
    import threading as _threading
    from types import SimpleNamespace

    import question_runtime as qr

    qr.clear()
    service = stack["service"]
    session = SimpleNamespace(
        session_id="ses_httpquestion0123456789",
        state="busy",
        halt=_threading.Event(),
        cancel_event=_threading.Event(),
    )
    out: dict = {}

    def _ask() -> None:
        try:
            out["result"] = qr.ask(
                {"service": service, "session": session, "tool_call_id": "call_http"},
                [{"question": "继续？", "options": [{"label": "是"}]}])
        except qr.QuestionError as exc:  # noqa: BLE001 - 断言用
            out["error"] = exc

    thread = _threading.Thread(target=_ask, daemon=True)
    thread.start()
    deadline = time.monotonic() + 3.0
    rid = ""
    while time.monotonic() < deadline:
        asked = [e for e in service.events if e.get("type") == "question.v2.asked"]
        if asked:
            rid = asked[0]["data"]["id"]
            break
        time.sleep(0.01)
    assert rid, "question.v2.asked 未发射"

    status, body, _ = _request(stack, "POST", f"/question/{rid}/reply",
                               {"answers": [["是"]]})
    assert status == 200, body
    thread.join(timeout=3.0)
    assert not thread.is_alive()
    assert out["result"] == {"answers": [["是"]]}
    assert any(e.get("type") == "question.v2.replied" for e in service.events)
    qr.clear()


def test_question_http_roundtrip_session_scoped_local_execution(stack):
    """2026-12-08：shard 进程内 session-scoped question reply 命中本地 registry。

    ExecutionService（shard 侧）无 ``route_question_action`` → session-scoped 端点复用既有
    ``_dispatch_question_action`` 在本进程执行，答复回填 ask 等待方（与 router 转发目标一致）。
    """
    import threading as _threading
    from types import SimpleNamespace

    import question_runtime as qr

    qr.clear()
    service = stack["service"]
    session = SimpleNamespace(
        session_id="ses_httpquestion0123456789",
        state="busy",
        halt=_threading.Event(),
        cancel_event=_threading.Event(),
    )
    out: dict = {}

    def _ask() -> None:
        try:
            out["result"] = qr.ask(
                {"service": service, "session": session, "tool_call_id": "call_http"},
                [{"question": "继续？", "options": [{"label": "是"}]}])
        except qr.QuestionError as exc:  # noqa: BLE001 - 断言用
            out["error"] = exc

    thread = _threading.Thread(target=_ask, daemon=True)
    thread.start()
    deadline = time.monotonic() + 3.0
    rid = ""
    while time.monotonic() < deadline:
        asked = [e for e in service.events if e.get("type") == "question.v2.asked"]
        if asked:
            rid = asked[0]["data"]["id"]
            break
        time.sleep(0.01)
    assert rid, "question.v2.asked 未发射"

    status, body, _ = _request(
        stack, "POST", f"/session/{session.session_id}/question/{rid}/reply",
        {"answers": [["是"]]})
    assert status == 200, body
    thread.join(timeout=3.0)
    assert not thread.is_alive()
    assert out["result"] == {"answers": [["是"]]}
    assert any(e.get("type") == "question.v2.replied" for e in service.events)
    qr.clear()


def test_unknown_paths_still_404(stack):
    for method, path in (("GET", "/permission/req-1/reply"),
                         ("POST", "/permission/req-1/reject"),
                         ("GET", "/api/nope")):
        status, body, _ = _request(stack, method, path, {} if method == "POST" else None)
        assert status == 404, (method, path, status, body)


# ---------------------------------------------------------------------------
# 9) 既有 /api/event 行为不变（仍可订阅；不因别名改造而改动）
# ---------------------------------------------------------------------------


def test_api_event_unchanged(stack):
    response = urllib.request.urlopen(
        f"http://{stack['host']}:{stack['port']}/api/event", timeout=6)
    try:
        assert response.status == 200
        assert response.headers.get("Content-Type", "").startswith("text/event-stream")
    finally:
        response.close()


# ---------------------------------------------------------------------------
# 10) POST /session · /session/adopt 的 model 输入兼容（opencode `{id,providerID}`）
#
# 真源：`session/execution.py:196-203`（原生要求 model.provider/model.model_id）；
# cherry/U0 发来的是 opencode Model.Ref `{id, providerID[, variant]}`。
# 兼容口径（additive 输入投影）：原生形状原样；仅 opencode 形状 -> {provider,model_id}；
# 两者都缺 -> 仍由既有校验 400（不伪造、不放宽）。
# ---------------------------------------------------------------------------


def test_create_session_accepts_opencode_model_shape(stack):
    sid = new_session_id()
    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": sid, "agent": "eureka",
        "model": {"id": "claude-x", "providerID": "anthropic", "variant": "high"},
    })
    assert status == 201, body
    assert body.get("id") == sid, body
    # f45 P2：opencode Model.Ref 的 variant 现按契约保留（不再丢弃）。
    assert stack["service"].created_models[-1] == {
        "provider": "anthropic", "model_id": "claude-x", "variant": "high"}, \
        stack["service"].created_models


def test_create_session_still_accepts_native_model_shape(stack):
    sid = new_session_id()
    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "probe", "model_id": "probe"},
    })
    assert status == 201, body
    assert body.get("id") == sid, body
    captured = stack["service"].created_models[-1]
    assert captured.get("provider") == "probe", captured
    assert captured.get("model_id") == "probe", captured

    # 两种形状同时在场：原生优先、原样透传（不得被 opencode 字段覆盖）
    sid2 = new_session_id()
    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": sid2, "agent": "eureka",
        "model": {"provider": "native-p", "model_id": "native-m",
                  "providerID": "open-p", "id": "open-m"},
    })
    assert status == 201, body
    captured = stack["service"].created_models[-1]
    assert captured.get("provider") == "native-p", captured
    assert captured.get("model_id") == "native-m", captured


def test_create_session_missing_both_model_shapes_still_400(stack):
    for model in ({}, {"foo": "bar"}, {"providerID": "only-provider"},
                  {"id": "only-id"}, {"provider": "", "model_id": ""}):
        status, body, _ = _request(stack, "POST", "/session", {
            "session_id": new_session_id(), "agent": "eureka", "model": model})
        assert status == 400, (model, status, body)
        assert body.get("code") == "EUREKA_BAD_REQUEST", (model, body)

    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": new_session_id(), "agent": "eureka"})
    assert status == 400, body


def test_adopt_accepts_opencode_model_shape(stack):
    sid = new_session_id()
    status, body, _ = _request(stack, "POST", "/session/adopt", {
        "session_id": sid, "agent": "eureka",
        "model": {"id": "claude-x", "providerID": "anthropic"},
    })
    assert status == 200, body
    assert body.get("session_id") == sid, body
    assert stack["service"].adopted_models[-1] == {
        "provider": "anthropic", "model_id": "claude-x"}, stack["service"].adopted_models
