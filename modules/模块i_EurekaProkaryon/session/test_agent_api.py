"""f45 P2 / FC2：核 REST 自定义 agent 管理面 + 会话绑定 HTTP 契约测试（通道 A）。

覆盖：
- ``GET /api/agent`` → ``{agents:[summary], errors:[{id,file,code,message,field}]}``
- ``GET /api/agent/:id`` → 完整 doc（含 prompt）；未知 404
- ``POST /api/agent`` → 201 / 400 / 409（exists / reserved）
- ``PUT /api/agent/:id`` → 200 / 400 / 404
- ``DELETE /api/agent/:id`` → 204 / 404 / 403（保留名）
- ``GET /api/agent/tools`` → ``{tools:[{name,description}]}``（来自 builtin_tools）
- ``POST /api/session/:id/agent`` → 200 / 400（未知 agent）/ 404 / 409（busy）/ 503（未就绪）
- ``_project_model_body`` 保留 ``variant``（opencode Model.Ref → ``{provider,model_id,variant}``）
- 管理面位于 ``not_ready`` 闸门之前（未就绪仍可 CRUD/tools）

错误信封统一为 ``{error:{code,message,field?,details?}}``。
时间墙：``session/conftest.py``（单例 ≤30s / 整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from typing import Any

import pytest
import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from agent_registry import AgentRegistry  # noqa: E402
from builtin_tools import ALLOWED_TOOL_NAMES  # noqa: E402
from errors import ExecutionError  # noqa: E402
from http_api import ExecutionApp, _project_model_body, make_server  # noqa: E402


# --------------------------------------------------------------------- helpers
def _md(description: str = "A test agent", body: str = "You are a test agent.",
        **fields) -> str:
    meta = {"description": description}
    meta.update(fields)
    front = yaml.safe_dump(meta, sort_keys=False).strip()
    return f"---\n{front}\n---\n{body}"


class _Cfg:
    def __init__(self, repo_root: str = "") -> None:
        self.instance_id = "agent-api-test"
        self.instance_offset = 0
        self.port = 0
        self.aep_control = False
        self.sse_heartbeat_ms = 120
        self.sse_max_backlog = 64
        self.repo_root = repo_root
        self.agents_dir = ""


class _FakeService:
    """只承载本组端点需要的 service 面；不复制业务逻辑。"""

    def __init__(self) -> None:
        self.sessions: dict[str, str] = {}
        self.created_models: list[Any] = []
        self.bound: list[tuple] = []
        self.bind_error: ExecutionError | None = None
        self.rejections = 0
        self.sse_drops = 0

    def create_session(self, body):
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        model = body.get("model")
        self.created_models.append(dict(model) if isinstance(model, dict) else model)
        sid = body.get("session_id") or "ses_fake"
        self.sessions.setdefault(sid, "idle")
        return 201, {"session_id": sid, "state": "idle"}

    def state(self, session_id):
        if session_id not in self.sessions:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return {"session_id": session_id, "state": self.sessions[session_id]}

    def exists(self, session_id):
        return session_id in self.sessions

    def bind_agent(self, session_id, agent, model, variant):
        # 与 P6 execution.bind_agent 同形：成功返回 (status, frame)；失败 raise。
        if self.bind_error is not None:
            raise self.bind_error
        if session_id not in self.sessions:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        self.bound.append((session_id, agent, model, variant))
        self.sessions[session_id] = "busy"
        return 200, {"session_id": session_id, "agent": agent, "model": model,
                     "variant": variant, "state": "busy"}

    def note_rejection(self):
        self.rejections += 1

    def note_sse_drop(self):
        self.sse_drops += 1

    def shutdown(self):
        return None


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


def _agents_dir(tmp_path):
    return tmp_path / ".eureka" / "agents"


@pytest.fixture
def stack(tmp_path):
    service = _FakeService()
    service.sessions["ses_probe"] = "idle"
    registry = AgentRegistry(repo_root=str(tmp_path))
    app = ExecutionApp(service=service, config=_Cfg(str(tmp_path)),
                       agent_registry=registry)
    started = _start(app)
    started["service"] = service
    started["registry"] = registry
    started["tmp_path"] = tmp_path
    try:
        yield started
    finally:
        _stop(started)


def _create(stack, agent_id: str = "f45t-alpha", body: str = "prompt alpha",
            description: str = "Alpha"):
    status, payload, _ = _request(stack, "POST", "/api/agent", {
        "id": agent_id, "content": _md(description, body)})
    assert status == 201, payload
    return payload


# ------------------------------------------------------------------ collection
def test_list_agents_summary_and_errors_shape(stack, tmp_path):
    root = _agents_dir(tmp_path)
    root.mkdir(parents=True)
    (root / "alpha.md").write_text(_md("Alpha agent", "prompt alpha"), encoding="utf-8")
    # 非法：缺 description -> fail-loud 进 errors[] 且从可运行清单排除
    (root / "bad.md").write_text("---\nmode: all\n---\nbody", encoding="utf-8")

    status, body, _ = _request(stack, "GET", "/api/agent")
    assert status == 200, body
    assert [item["id"] for item in body["agents"]] == ["alpha"], body
    assert "prompt" not in body["agents"][0], body
    assert body["agents"][0]["description"] == "Alpha agent", body

    assert isinstance(body["errors"], list) and body["errors"], body
    error = body["errors"][0]
    assert set(error) == {"id", "file", "code", "message", "field"}, error
    assert error["id"] == "bad", error
    assert error["code"] == "agent_invalid", error


def test_create_then_get_full_doc(stack):
    created = _create(stack, "f45t-alpha", "You are alpha.")
    assert created["id"] == "f45t-alpha", created
    assert created["prompt"] == "You are alpha.", created
    assert (_agents_dir(stack["tmp_path"]) / "f45t-alpha.md").is_file()

    status, body, _ = _request(stack, "GET", "/api/agent/f45t-alpha")
    assert status == 200, body
    assert body["id"] == "f45t-alpha", body
    assert body["prompt"] == "You are alpha.", body
    assert body["description"] == "Alpha", body


def test_get_unknown_agent_is_404_envelope(stack):
    status, body, _ = _request(stack, "GET", "/api/agent/f45t-missing")
    assert status == 404, body
    assert body["error"]["code"] == "agent_not_found", body


def test_create_duplicate_is_409(stack):
    _create(stack, "f45t-dup")
    status, body, _ = _request(stack, "POST", "/api/agent", {
        "id": "f45t-dup", "content": _md("again")})
    assert status == 409, body
    assert body["error"]["code"] == "agent_exists", body


def test_create_invalid_body_and_reserved(stack):
    status, body, _ = _request(stack, "POST", "/api/agent", {
        "id": "f45t-bad", "content": "no frontmatter body"})
    assert status == 400, body
    assert body["error"]["code"] == "agent_invalid", body

    # 缺 id -> 400，field=id
    status, body, _ = _request(stack, "POST", "/api/agent", {"content": _md("x")})
    assert status == 400, body
    assert body["error"]["code"] == "agent_invalid", body
    assert body["error"].get("field") == "id", body

    # 缺 content -> 400，field=content
    status, body, _ = _request(stack, "POST", "/api/agent", {"id": "f45t-nocontent"})
    assert status == 400, body
    assert body["error"].get("field") == "content", body

    # 保留名 -> 409
    status, body, _ = _request(stack, "POST", "/api/agent", {
        "id": "eureka", "content": _md("nope")})
    assert status == 409, body
    assert body["error"]["code"] == "agent_reserved", body


# ------------------------------------------------------------------------ item
def test_update_agent_200_and_missing_404(stack):
    _create(stack, "f45t-alpha", "prompt v1", "v1")
    status, body, _ = _request(stack, "PUT", "/api/agent/f45t-alpha", {
        "content": _md("v2", "prompt v2")})
    assert status == 200, body
    assert body["description"] == "v2", body
    assert body["prompt"] == "prompt v2", body

    status, body, _ = _request(stack, "PUT", "/api/agent/f45t-missing", {
        "content": _md("x")})
    assert status == 404, body
    assert body["error"]["code"] == "agent_not_found", body


def test_update_reserved_is_409(stack):
    status, body, _ = _request(stack, "PUT", "/api/agent/eureka", {
        "content": _md("x")})
    assert status == 409, body
    assert body["error"]["code"] == "agent_reserved", body


def test_delete_agent_204_then_404_and_reserved_403(stack):
    _create(stack, "f45t-del")
    status, _body, raw = _request(stack, "DELETE", "/api/agent/f45t-del")
    assert status == 204, (status, _body)
    assert raw == b"", raw
    assert not (_agents_dir(stack["tmp_path"]) / "f45t-del.md").exists()

    status, body, _ = _request(stack, "DELETE", "/api/agent/f45t-del")
    assert status == 404, body
    assert body["error"]["code"] == "agent_not_found", body

    # 保留名删除：P2 契约显式 403（errors.py 默认 409 保持不动）
    status, body, _ = _request(stack, "DELETE", "/api/agent/geass")
    assert status == 403, body
    assert body["error"]["code"] == "agent_reserved", body


# ----------------------------------------------------------------------- tools
def test_tools_endpoint_lists_allowed_tools(stack):
    status, body, _ = _request(stack, "GET", "/api/agent/tools")
    assert status == 200, body
    names = [item["name"] for item in body["tools"]]
    assert names == list(ALLOWED_TOOL_NAMES), names
    assert all(isinstance(item["description"], str) for item in body["tools"]), body
    assert "task" in names and "bash" in names, names


# --------------------------------------------------------------- not_ready gate
def test_management_plane_works_but_bind_requires_ready(tmp_path):
    service = _FakeService()
    service.sessions["ses_probe"] = "idle"
    registry = AgentRegistry(repo_root=str(tmp_path))
    app = ExecutionApp(service=service, config=_Cfg(str(tmp_path)),
                       not_ready_reason="probe-not-ready", agent_registry=registry)
    started = _start(app)
    started["service"] = service
    try:
        # 管理面（CRUD / list / tools）在未就绪时仍可用
        status, body, _ = _request(started, "GET", "/api/agent")
        assert status == 200, body
        status, body, _ = _request(started, "POST", "/api/agent", {
            "id": "f45t-nr", "content": _md("nr")})
        assert status == 201, body
        status, body, _ = _request(started, "GET", "/api/agent/tools")
        assert status == 200, body

        # 会话绑定仍需执行面就绪 -> 503 + agent 错误信封
        status, body, _ = _request(started, "POST", "/api/session/ses_probe/agent",
                                   {"agent": "f45t-nr"})
        assert status == 503, body
        assert body["error"]["code"] == "EUREKA_NOT_READY", body
    finally:
        _stop(started)


# ------------------------------------------------------------- session bind
def test_session_bind_success_hoists_variant(stack):
    _create(stack, "f45t-alpha")
    status, body, _ = _request(stack, "POST", "/api/session/ses_probe/agent", {
        "agent": "f45t-alpha",
        "model": {"id": "claude-x", "providerID": "anthropic", "variant": "high"},
    })
    assert status == 200, body
    assert body["agent"] == "f45t-alpha", body
    assert body["session_id"] == "ses_probe", body

    sid, agent, model, variant = stack["service"].bound[-1]
    assert (sid, agent) == ("ses_probe", "f45t-alpha")
    assert model == {"provider": "anthropic", "model_id": "claude-x"}, model
    assert variant == "high", variant


def test_session_bind_unbind_to_eureka(stack):
    status, body, _ = _request(stack, "POST", "/api/session/ses_probe/agent",
                               {"agent": "eureka"})
    assert status == 200, body
    sid, agent, model, variant = stack["service"].bound[-1]
    assert (sid, agent, model, variant) == ("ses_probe", "eureka", None, None)


def test_session_bind_unknown_agent_400(stack):
    # 未知 agent 由 P6 bind_agent fail-loud（typed 400），P2 只投影错误信封。
    stack["service"].bind_error = ExecutionError(
        "EUREKA_BAD_REQUEST", "未知或非法 agent: f45t-missing",
        details={"field": "agent", "agent_error": "agent_not_found"})
    status, body, _ = _request(stack, "POST", "/api/session/ses_probe/agent",
                               {"agent": "f45t-missing"})
    assert status == 400, body
    assert body["error"]["code"] == "EUREKA_BAD_REQUEST", body
    assert body["error"].get("field") == "agent", body


def test_session_bind_session_not_found_404(stack):
    _create(stack, "f45t-alpha")
    status, body, _ = _request(stack, "POST", "/api/session/ses_absent/agent",
                               {"agent": "f45t-alpha"})
    assert status == 404, body
    assert body["error"]["code"] == "EUREKA_SESSION_NOT_FOUND", body


def test_session_bind_busy_409(stack):
    _create(stack, "f45t-alpha")
    stack["service"].bind_error = ExecutionError(
        "EUREKA_SESSION_CONFLICT", "回合进行中，禁止切换 agent", "ses_probe")
    status, body, _ = _request(stack, "POST", "/api/session/ses_probe/agent",
                               {"agent": "f45t-alpha", "variant": "high"})
    assert status == 409, body
    assert body["error"]["code"] == "EUREKA_SESSION_CONFLICT", body


def test_session_bind_invalid_body_400(stack):
    status, body, _ = _request(stack, "POST", "/api/session/ses_probe/agent", {})
    assert status == 400, body
    assert body["error"]["code"] == "agent_invalid", body
    assert body["error"].get("field") == "agent", body

    status, body, _ = _request(stack, "POST", "/api/session/ses_probe/agent",
                               {"agent": "eureka", "variant": 5})
    assert status == 400, body
    assert body["error"].get("field") == "variant", body


# ----------------------------------------------------- _project_model_body
def test_project_model_body_preserves_variant():
    projected = _project_model_body({"model": {
        "id": "m", "providerID": "p", "variant": "high"}})
    assert projected["model"] == {
        "provider": "p", "model_id": "m", "variant": "high"}, projected

    # 空 variant = provider 默认：不注入空键
    projected = _project_model_body({"model": {
        "id": "m", "providerID": "p", "variant": "  "}})
    assert projected["model"] == {"provider": "p", "model_id": "m"}, projected

    # 原生形状：逐字原样（不重写）
    native = {"model": {"provider": "p", "model_id": "m", "variant": "high"}}
    assert _project_model_body(native) is native


def test_create_session_preserves_variant_end_to_end(stack):
    status, body, _ = _request(stack, "POST", "/session", {
        "session_id": "ses_new", "agent": "eureka",
        "model": {"id": "claude-x", "providerID": "anthropic", "variant": "high"},
    })
    assert status == 201, body
    assert stack["service"].created_models[-1] == {
        "provider": "anthropic", "model_id": "claude-x", "variant": "high"}, \
        stack["service"].created_models
