"""wire 接线测试：MANIFEST↔真实路由一致 / u0_client 真实 server 冒烟 / trace 双向命中 + 缺环红先证。

覆盖（build_c 验收）：

1. ``MANIFEST.json`` 结构完整（8 字段）且 ``route_owner=eureka-prokaryon`` 的路由
   与 ``session/http_api.py`` 真实路由一致；必备面（/session、/healthz、/aep/*、
   /settings、/telemetry、/api/event、gosec permission/question）全覆盖。
2. ``u0_client`` 对**真实** ``ExecutionApp + make_server`` 实例冒烟：
   健康 → 建会话 → prompt → 终态 → settings/telemetry → PUT 错误码 → SSE。
3. ``trace`` 前向（event→outbox→cold→readmodel）与反向（rm 行→event）双命中；
   缺冷面 / 缺读模型 / 缺 event 必红（红先证：先证明「缺环不得判绿」）。
"""

from __future__ import annotations

import ast
import contextlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
_MODULE_DIR = os.path.join(_MODULES_DIR, "模块i_EurekaProkaryon")
_SESSION_DIR = os.path.join(_MODULE_DIR, "session")
for _path in (_REPO_ROOT, _MODULES_DIR, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from http_api import ExecutionApp, make_server  # noqa: E402
from errors import ExecutionError  # noqa: E402

from modules.模块i_EurekaProkaryon.cold.consumer import (  # noqa: E402
    ColdConsumer,
    OutboxReadSource,
)
from modules.模块i_EurekaProkaryon.cold.store import ColdQuery, ColdStore  # noqa: E402
from modules.模块i_EurekaProkaryon.event.outbox import OutboxPublisher  # noqa: E402
from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from modules.模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ReadModelProjector,
)
from modules.模块i_EurekaProkaryon.wire.trace import Tracer  # noqa: E402
from modules.模块i_EurekaProkaryon.wire.u0_client import (  # noqa: E402
    U0Cancelled,
    U0Client,
    U0ClientError,
)

_MANIFEST_PATH = Path(_MODULE_DIR) / "wire" / "MANIFEST.json"
_HTTP_API_PATH = Path(_SESSION_DIR) / "http_api.py"
_UI_PREFIX = "/ui/settings"


# ---------------------------------------------------------------------------
# 1. MANIFEST ↔ 真实路由
# ---------------------------------------------------------------------------


def _load_manifest() -> dict:
    return json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))


def _normalize_route(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{id}", str(path))


def _transport_path(transport: str) -> str | None:
    match = re.match(r"^(?:HTTP|SSE)\s+(?:GET|POST|PUT|HEAD)\s+(\S+)$", transport)
    return match.group(1) if match else None


def _real_routes() -> set[str]:
    text = _HTTP_API_PATH.read_text(encoding="utf-8")
    routes: set[str] = set()
    for match in re.finditer(r'path == "([^"]+)"', text):
        routes.add(match.group(1))
    for match in re.finditer(r'path\.startswith\("([^"]+)"\)', text):
        routes.add(match.group(1))
    for match in re.finditer(r're\.compile\(r"\^([^"]+)\$"\)', text):
        pattern = re.sub(r"\(\[\^/\]\+\)", "{id}", match.group(1))
        routes.add(pattern)
    routes.add(_UI_PREFIX)  # ui/server.py：GET /ui/settings（additive 追加）
    return routes


_REQUIRED_FIELDS = (
    "id",
    "producer",
    "consumer",
    "transport",
    "contract_ref",
    "additive",
    "old_name_kept",
    "rollback",
)


def test_manifest_schema_and_required_coverage():
    manifest = _load_manifest()
    assert manifest["schema_version"] == 1
    points = manifest["wiring_points"]
    assert len(points) >= 15, len(points)

    ids = [point["id"] for point in points]
    assert len(ids) == len(set(ids)), "duplicate wiring point id"

    for point in points:
        for field in _REQUIRED_FIELDS:
            assert field in point, (point.get("id"), field)
            assert point[field] not in (None, ""), (point.get("id"), field)
        assert isinstance(point["additive"], bool)
        assert isinstance(point["old_name_kept"], bool)
        assert point["route_owner"] in ("eureka-prokaryon", "opencode-core")
        assert _transport_path(point["transport"]) is not None, point["transport"]

    paths = [_normalize_route(_transport_path(point["transport"])) for point in points]
    assert "/healthz" in paths
    assert "/settings" in paths
    assert "/telemetry" in paths
    assert "/api/event" in paths
    assert any(path.startswith("/aep/") for path in paths)
    assert any(path == "/session" or path.startswith("/session/") for path in paths)
    assert _UI_PREFIX in paths
    assert any("permission" in path for path in paths)
    assert any("question" in path for path in paths)


def test_manifest_routes_match_real_http_routes():
    manifest = _load_manifest()
    real = _real_routes()
    checked = 0
    for point in manifest["wiring_points"]:
        if point["route_owner"] != "eureka-prokaryon":
            continue  # 核侧 gosec/治理接口：只登记消费者侧适配，不在本模块路由表
        raw = _transport_path(point["transport"])
        normalized = _normalize_route(raw)
        assert normalized in real, f"{point['id']}: {normalized!r} not in real routes {sorted(real)}"
        checked += 1
    assert checked >= 15


# ---------------------------------------------------------------------------
# 2. u0_client 纯 HTTP 约束
# ---------------------------------------------------------------------------


def _module_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_u0_client_is_stdlib_only_and_no_internal_imports():
    imports = _module_imports(Path(_MODULE_DIR) / "wire" / "u0_client.py")
    assert imports <= {
        "__future__", "json", "socket", "threading", "time", "typing", "urllib"
    }, imports
    source = (Path(_MODULE_DIR) / "wire" / "u0_client.py").read_text(encoding="utf-8")
    for forbidden in ("aep", "readmodel", "event.store", "cold.store", "reconcile"):
        assert f"import {forbidden}" not in source
    assert "apikey" not in source.lower() and "api_key" not in source.lower()


# ---------------------------------------------------------------------------
# 3. u0_client 对真实 server 冒烟
# ---------------------------------------------------------------------------


class _StubService:
    def __init__(self) -> None:
        self.sessions: dict[str, dict] = {}

    def healthz(self):
        return {"ok": True, "ready": True, "role": "executor", "pool": {"n_current": 1}}

    def create_session(self, payload):
        session_id = "ses_" + uuid.uuid4().hex[:20]
        self.sessions[session_id] = {"state": "idle", "seq": 0}
        return 201, {
            "session_id": session_id,
            "state": "idle",
            "version": 0,
            "seq": 0,
            "agent": payload.get("agent", "eureka"),
        }

    def prompt(self, session_id, payload):
        assert session_id in self.sessions, session_id
        assert isinstance(payload.get("text"), str) and payload["text"]
        self.sessions[session_id].update({"state": "terminal", "seq": 2})
        return 202, {"session_id": session_id, "admitted_seq": 1, "state": "busy"}

    def state(self, session_id):
        data = self.sessions[session_id]
        return {
            "session_id": session_id,
            "state": data["state"],
            "seq": data["seq"],
            "terminal_reason": "completed" if data["state"] == "terminal" else None,
        }

    def messages(self, session_id, after_seq=-1, limit=50):
        return {"session_id": session_id, "messages": [], "next_cursor": None}

    def list_sessions(self, cursor=None, limit=50, state=None):
        return {"sessions": [], "next_cursor": None}

    def exists(self, session_id):
        return session_id in self.sessions

    def fetch_events(self, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        if after_seq is not None and int(after_seq) >= 0:
            return []
        return [{
            "event_id": "evt_" + "a" * 24,
            "aggregate_id": session_id or "ses_" + "b" * 20,
            "seq": 0,
            "type": "session.created",
            "data": {"agent": "eureka"},
        }]

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


class _StubSettings:
    def get(self):
        return {
            "schema_version": 1,
            "mode": "adaptive",
            "config": {
                "mode": "adaptive",
                "min_shards": 1,
                "max_shards": 4,
                "target_sessions_per_shard": 16,
                "high_watermark": 0.75,
                "low_watermark": 0.25,
                "cooldown_ms": 5000,
                "n_shards": 1,
            },
            "telemetry": self.telemetry(),
            "readonly_fields": [],
        }

    def put(self, payload):
        mode = str((payload or {}).get("mode") or "")
        if mode not in ("adaptive", "manual", "fixed"):
            raise ExecutionError("EUREKA_BAD_CONFIG", f"mode 非法: {mode!r}")
        return self.get()

    def telemetry(self):
        return {
            "schema_version": 1,
            "N": 1,
            "sessions_per_process": 0.0,
            "rss_bytes": 1024,
            "shards": {"current": 1, "min": 1, "max": 4, "target": 1},
            "scale_count": 0,
            "migration_count": 0,
        }


@contextlib.contextmanager
def _live_server():
    app = ExecutionApp(
        service=_StubService(),
        controller=None,
        pool=None,
        config=SimpleNamespace(aep_control=False, sse_heartbeat_ms=200, sse_max_backlog=10),
        settings=_StubSettings(),
    )
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                              daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", app
    finally:
        app.stop()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_u0_client_smoke_against_real_server():
    with _live_server() as (base, _app):
        client = U0Client(base, timeout_s=3.0, retries=0)
        assert client.healthz()["ok"] is True

        created = client.create_session({"agent": "eureka"})
        session_id = created["session_id"]
        assert created["state"] == "idle"

        admitted = client.prompt(session_id, "hello")
        assert admitted["admitted_seq"] == 1

        terminal = client.wait_terminal(session_id, timeout_s=5.0, poll_ms=10.0)
        assert terminal["state"] == "terminal"
        assert terminal["terminal_reason"] == "completed"

        settings = client.get_settings()
        assert settings["mode"] == "adaptive"
        assert settings["config"]["min_shards"] == 1

        telemetry = client.get_telemetry()
        assert telemetry["N"] == 1
        assert telemetry["shards"]["target"] == 1

        with pytest.raises(U0ClientError) as bad:
            client.put_settings({"mode": "not-a-mode"})
        assert bad.value.code == "EUREKA_BAD_CONFIG"
        assert bad.value.status == 400

        frames = list(client.iter_events(session_id=session_id, max_events=1, timeout_s=3.0))
        assert len(frames) == 1
        assert frames[0]["event"] == "session.created"
        assert frames[0]["data"]["type"] == "session.created"
        assert frames[0]["data"]["seq"] == 0


def test_u0_client_cancel_and_bounded_retry():
    event = threading.Event()
    client = U0Client("http://127.0.0.1:1", timeout_s=0.3, retries=2,
                      retry_backoff_ms=1, cancel=event)
    event.set()
    with pytest.raises(U0Cancelled):
        client.healthz()

    live = U0Client("http://127.0.0.1:1", timeout_s=0.3, retries=2, retry_backoff_ms=1)
    with pytest.raises(U0ClientError) as excinfo:
        live.healthz()
    assert excinfo.value.code == "U0_TRANSPORT_ERROR"
    assert live.stats["retries"] == 2
    assert live.stats["errors"] == 1


# ---------------------------------------------------------------------------
# 4. trace 双向 + 缺环红先证
# ---------------------------------------------------------------------------


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:24]


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _grant_lease(store: EventStore, session_id: str) -> None:
    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET fencing_token = excluded.fencing_token,"
            " state = excluded.state, updated_at_ms = excluded.updated_at_ms",
            (session_id, "trace-exec", "shard-1", 1, "active", now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _seed_trace_stack(root: str) -> dict:
    db_path = os.path.join(root, "hot.db")
    cold_path = os.path.join(root, "cold.db")
    agg = _agg()
    user_mid = f"msg_{agg[-8:]}_u"
    asst_mid = f"msg_{agg[-8:]}_a"
    store = EventStore(db_path)
    _grant_lease(store, agg)
    base_ms = 1_700_000_000_000

    def put(event_type: str, data: dict) -> dict:
        return store.append({
            "event_id": _eid(),
            "aggregate_id": agg,
            "seq": None,
            "type": event_type,
            "data": data,
            "durable": True,
            "causation_id": None,
            "correlation_id": None,
            "fencing_token": 1,
            "schema_version": 1,
            "appended_at_ms": None,
        })

    put("session.created", {"session_id": agg, "agent": "eureka", "created_at_ms": base_ms})
    user_event = put("message.user", {"message_id": user_mid, "role": "user",
                                     "text": "trace me", "delivery": "immediate"})
    put("message.assistant", {"message_id": asst_mid, "role": "assistant",
                             "created_at_ms": base_ms + 1, "text": "traced",
                             "model": "deepseek-flash", "usage": {}, "latency_ms": 1,
                             "http_status": 200, "tool_calls": [], "tool_intent": False})
    put("part.text", {"message_id": asst_mid, "part_id": f"prt_{agg[-8:]}_t",
                      "type": "text", "text": "traced"})
    put("tool.call", {"message_id": asst_mid, "tool_call_id": "call_trace_1",
                      "name": "f701_echo", "arguments": "{}"})
    put("tool.result", {"message_id": asst_mid, "tool_call_id": "call_trace_1",
                        "name": "f701_echo", "ok": True, "content": {}, "error_code": None})
    terminal = store.terminal(agg, reason="completed", fencing_token=1,
                              final_message_id=asst_mid)

    publisher = OutboxPublisher(store)
    try:
        published = publisher.publish_until_empty()
        assert published["remaining"] == 0
    finally:
        publisher.close()

    cold = ColdStore(cold_path)
    source = OutboxReadSource(db_path)
    consumer = ColdConsumer(cold, source, shard_count=1, consumer_id="trace")
    try:
        consumed = consumer.consume_all()
        assert consumed["blocked_on"] is None
        assert cold.count_events() == store.count_events()
    finally:
        consumer.close()
        source.close()

    projector = ReadModelProjector(db_path, rebuild_log_path=os.path.join(root, "rb.jsonl"))
    projector.catch_up()

    return {
        "db_path": db_path,
        "cold_path": cold_path,
        "agg": agg,
        "user_mid": user_mid,
        "assistant_mid": asst_mid,
        "user_event_id": user_event["event_id"],
        "terminal_event_id": terminal["event_id"],
        "store": store,
        "cold": cold,
        "projector": projector,
    }


@pytest.fixture()
def trace_stack():
    root = tempfile.mkdtemp(prefix="f701_trace_")
    stack = _seed_trace_stack(root)
    try:
        yield stack
    finally:
        stack["projector"].close()
        stack["cold"].close()
        stack["store"].close()
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def test_trace_forward_and_reverse_hit(trace_stack):
    tracer = Tracer(
        hot_db=trace_stack["db_path"],
        cold_db=trace_stack["cold_path"],
        rm_db=trace_stack["db_path"],
    )
    try:
        forward = tracer.trace_event(event_id=trace_stack["user_event_id"])
        assert forward["found"] is True, forward
        assert forward["gaps"] == [], forward
        assert [node["stage"] for node in forward["chain"]] == [
            "hot", "outbox", "cold", "readmodel"
        ]
        assert all(node["found"] for node in forward["chain"])
        rm_node = forward["chain"][-1]
        assert {"table": "rm_message", "pk": trace_stack["user_mid"]} in rm_node["refs"]

        by_seq = tracer.trace_event(session_id=trace_stack["agg"], seq=1)
        assert by_seq["found"] is True
        assert by_seq["chain"][0]["event_id"] == trace_stack["user_event_id"]

        terminal = tracer.trace_event(event_id=trace_stack["terminal_event_id"])
        assert terminal["found"] is True
        assert terminal["chain"][-1]["terminal_event_id"] == trace_stack["terminal_event_id"]

        reverse = tracer.trace_readmodel(message_id=trace_stack["user_mid"])
        assert reverse["found"] is True, reverse
        assert reverse["gaps"] == []
        assert [node["stage"] for node in reverse["chain"]] == [
            "readmodel", "hot", "outbox", "cold"
        ]
        assert reverse["chain"][1]["event_id"] == trace_stack["user_event_id"]

        by_session = tracer.trace_readmodel(session_id=trace_stack["agg"])
        assert by_session["found"] is True
        assert by_session["chain"][1]["type"] == "session.terminal"
    finally:
        tracer.close()


def test_trace_missing_stage_is_red_first(trace_stack):
    """红先证：缺环（冷面 / 读模型 / event）不得判绿，且 gaps 显式列出。"""
    hot_only = Tracer(hot_db=trace_stack["db_path"], rm_db=trace_stack["db_path"])
    no_rm = Tracer(hot_db=trace_stack["db_path"], cold_db=trace_stack["cold_path"])
    try:
        # RED：缺冷面时若断言 found=True 必须失败（证明判据有区分力）
        result = hot_only.trace_event(event_id=trace_stack["user_event_id"])
        with pytest.raises(AssertionError):
            assert result["found"] is True
        assert result["found"] is False
        assert {"stage": "cold", "reason": "db_missing"} in result["gaps"]

        missing_rm = no_rm.trace_event(event_id=trace_stack["user_event_id"])
        assert missing_rm["found"] is False
        assert {"stage": "readmodel", "reason": "db_missing"} in missing_rm["gaps"]

        bogus = hot_only.trace_event(event_id="evt_" + "0" * 24)
        assert bogus["found"] is False
        assert {"stage": "hot", "reason": "missing_event"} in bogus["gaps"]

        # RED：反向缺行同样不得判绿
        reverse_missing = no_rm.trace_readmodel(message_id="msg_missing")
        with pytest.raises(AssertionError):
            assert reverse_missing["found"] is True
        assert reverse_missing["found"] is False
        assert any(gap["stage"] == "readmodel" for gap in reverse_missing["gaps"])
    finally:
        hot_only.close()
        no_rm.close()


# ---------------------------------------------------------------------------
# 5. 冷面只读连接（trace / client 不写库）
# ---------------------------------------------------------------------------


def test_trace_connections_are_read_only(trace_stack):
    query = ColdQuery(trace_stack["cold_path"])
    try:
        assert query.query_only() == 1
        with pytest.raises(sqlite3.OperationalError):
            query.connection.execute("DELETE FROM cold_event")
    finally:
        query.close()

    tracer = Tracer(hot_db=trace_stack["db_path"], cold_db=trace_stack["cold_path"],
                    rm_db=trace_stack["db_path"])
    try:
        tracer.trace_event(event_id=trace_stack["user_event_id"])
        for stage in ("hot", "outbox", "cold", "readmodel"):
            conn = tracer._conn(stage)  # noqa: SLF001 - 取证：确认 trace 连接只读
            assert conn is not None
            assert int(conn.execute("PRAGMA query_only").fetchone()[0]) == 1
    finally:
        tracer.close()
