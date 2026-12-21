"""W1c（DeepSeek 文件输入）核侧附件链路测试。

覆盖：
1. ``POST /session/{id}/prompt`` 的 ``attachments`` 校验（合法透传 / 非法 400）；
2. ``_model_messages``：带附件 → 多段 content（file 段 + text 段）；无附件 → 纯字符串逐字不变；
3. 多轮回放：第二轮历史里第一轮 user 仍带 file 段；
4. 幂等指纹：同 message_id 同文本不同附件 → 冲突；不同 message_id → 均可提交；
5. readmodel 投影：带附件 user 消息 ``data.attachments`` 出现，旧消息无该键。

红先证：本文件在实现落地前跑过（HTTP 附件被忽略 / MessageNode 无 attachments 字段），
见 ``test_reports/search_capability/w1c/RED.log``。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService, MessageNode, payload_fingerprint  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import (  # noqa: E402
    ExecutionApp, _opencode_prompt_payload, make_server,
)
from ids import new_message_id, new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

try:
    from readmodel.projector import ReadModelProjector  # noqa: E402
    from readmodel.query import ReadModelQuery  # noqa: E402
except ImportError:  # pragma: no cover - 三命名空间导入面
    from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # type: ignore
    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # type: ignore


PROMPT_TEXT = "请阅读附件并总结"


def _attachment(file_id: str = "file-api-abc123", *, purpose: str = "text_recognition",
                filename: str = "report.pdf", size: int = 12345,
                mime_type: str | None = "application/pdf") -> dict:
    return {"file_id": file_id, "filename": filename, "purpose": purpose,
            "bytes": size, "mime_type": mime_type}


def _make_runtime() -> SimpleNamespace:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_INSTANCE_ID": "inst-attachments",
    })
    config.port = 0
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=config)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return SimpleNamespace(host="127.0.0.1", port=config.port, app=app, service=service,
                           event_port=event_port, pool=pool, controller=controller,
                           config=config, server=server, thread=thread)


@pytest.fixture
def runtime():
    rt = _make_runtime()
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def _request(rt: SimpleNamespace, method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://{rt.host}:{rt.port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8") or "{}")


def _create(rt: SimpleNamespace) -> str:
    sid = new_session_id()
    status, _ = _request(rt, "POST", "/session",
                         {"session_id": sid, "agent": "eureka",
                          "model": {"provider": "p", "model_id": "m"}})
    assert status == 201
    return sid


def _prompt(rt: SimpleNamespace, sid: str, body: dict):
    return _request(rt, "POST", f"/session/{sid}/prompt", body)


def _prompt_async(rt: SimpleNamespace, sid: str, body: dict):
    return _request(rt, "POST", f"/session/{sid}/prompt_async", body)


# ----------------------------------------------------------------- 1. HTTP 校验
def test_prompt_accepts_attachments_and_passes_them_through(runtime):
    sid = _create(runtime)
    mid = new_message_id()
    att = _attachment()
    status, body = _prompt(runtime, sid, {"message_id": mid, "text": PROMPT_TEXT,
                                          "attachments": [att]})
    assert status == 202, body
    assert body["message_id"] == mid

    events = runtime.event_port.events_for(sid)
    user_rows = [row for row in events if row["type"] == "message.user"]
    assert len(user_rows) == 1
    assert user_rows[0]["data"]["attachments"] == [att]


@pytest.mark.parametrize("bad,param", [
    ([_attachment() for _ in range(21)], "attachments"),
    ([_attachment(file_id="not-a-file-id")], "attachments[0].file_id"),
    ([_attachment(purpose="unknown_purpose")], "attachments[0].purpose"),
    ([_attachment(size=-1)], "attachments[0].bytes"),
])
def test_prompt_rejects_invalid_attachments(runtime, bad, param):
    sid = _create(runtime)
    status, body = _prompt(runtime, sid, {"text": PROMPT_TEXT, "attachments": bad})
    assert status == 400, body
    assert body["code"] == "EUREKA_BAD_REQUEST"
    assert body["details"]["param"] == param
    assert body["details"]["type"] == "invalid_request_error"
    # 非法附件不得落任何 user 事件。
    assert not [r for r in runtime.event_port.events_for(sid) if r["type"] == "message.user"]


# ---------------------------------------- 1b. prompt_async 别名必须同样透传/校验
def test_opencode_prompt_payload_passes_attachments_through():
    att = _attachment()
    mapped = _opencode_prompt_payload({
        "parts": [{"type": "text", "text": "hi"}],
        "agent": "eureka",
        "attachments": [att],
    })
    assert mapped["text"] == "hi"
    assert mapped["agent"] == "eureka"
    assert mapped["attachments"] == [att]


def test_opencode_prompt_payload_omits_attachments_when_absent():
    mapped = _opencode_prompt_payload({"parts": [{"type": "text", "text": "hi"}]})
    assert "attachments" not in mapped


def test_prompt_async_passes_valid_attachments_through(runtime):
    sid = _create(runtime)
    att = _attachment()
    status, body = _prompt_async(
        runtime, sid,
        {"parts": [{"type": "text", "text": "hi"}], "attachments": [att]})
    assert status == 204, body
    user_rows = [r for r in runtime.event_port.events_for(sid)
                 if r["type"] == "message.user"]
    assert len(user_rows) == 1
    assert user_rows[0]["data"]["attachments"] == [att]


def test_prompt_async_rejects_invalid_attachments(runtime):
    sid = _create(runtime)
    status, body = _prompt_async(
        runtime, sid,
        {"parts": [{"type": "text", "text": "hi"}],
         "attachments": [_attachment(file_id="not-a-file-id")]})
    assert status == 400, body
    assert body["code"] == "EUREKA_BAD_REQUEST"
    # 非法附件不得落任何 user 事件（与 /prompt 同一执行侧校验）。
    assert not [r for r in runtime.event_port.events_for(sid)
                if r["type"] == "message.user"]


# ------------------------------------------------------- 2. _model_messages 分支
def test_model_messages_multi_part_content_with_attachments(runtime):
    sid = _create(runtime)
    atts = [_attachment("file-api-one"), _attachment("file-api-two", filename="b.txt")]
    assert _prompt(runtime, sid, {"text": PROMPT_TEXT, "attachments": atts})[0] == 202
    sess = runtime.service._get(sid)
    user = [m for m in runtime.service._model_messages(sess) if m["role"] == "user"][-1]
    assert user["content"] == [
        {"type": "file", "file_id": "file-api-one"},
        {"type": "file", "file_id": "file-api-two"},
        {"type": "text", "text": PROMPT_TEXT},
    ]


def test_model_messages_unchanged_without_attachments(runtime):
    sid = _create(runtime)
    mid = new_message_id()
    assert _prompt(runtime, sid, {"message_id": mid, "text": PROMPT_TEXT})[0] == 202
    sess = runtime.service._get(sid)
    user = [m for m in runtime.service._model_messages(sess) if m["role"] == "user"][-1]
    # 无附件：纯字符串，逐字相等。
    assert user["content"] == PROMPT_TEXT
    assert isinstance(user["content"], str)
    # 事件 data 形状逐字不变（无 attachments 键），指纹沿用旧算法。
    row = [r for r in runtime.event_port.events_for(sid) if r["type"] == "message.user"][-1]
    assert list(row["data"].keys()) == ["message_id", "role", "text", "parts", "delivery"]
    assert sess.prompts[mid]["fingerprint"] == payload_fingerprint(PROMPT_TEXT, None, "steer")


# ------------------------------------------------------------------- 3. 多轮回放
def test_second_turn_replays_first_turn_file_segment(runtime):
    sid = _create(runtime)
    att = _attachment()
    assert _prompt(runtime, sid, {"text": "第一轮", "attachments": [att]})[0] == 202
    assert _prompt(runtime, sid, {"text": "第二轮"})[0] == 202
    sess = runtime.service._get(sid)
    users = [m for m in runtime.service._model_messages(sess) if m["role"] == "user"]
    assert len(users) == 2
    assert users[0]["content"] == [
        {"type": "file", "file_id": att["file_id"]},
        {"type": "text", "text": "第一轮"},
    ]
    assert users[1]["content"] == "第二轮"


# ---------------------------------------------------------------------- 4. 幂等
def test_same_message_id_different_attachments_is_conflict(runtime):
    sid = _create(runtime)
    mid = new_message_id()
    first = _prompt(runtime, sid, {"message_id": mid, "text": PROMPT_TEXT,
                                    "attachments": [_attachment("file-api-aaa")]})
    assert first[0] == 202, first
    second = _prompt(runtime, sid, {"message_id": mid, "text": PROMPT_TEXT,
                                     "attachments": [_attachment("file-api-bbb")]})
    assert second[0] == 409, second
    assert second[1]["code"] == "EUREKA_PROMPT_CONFLICT"


def test_same_message_id_same_attachments_replays(runtime):
    sid = _create(runtime)
    mid = new_message_id()
    att = _attachment("file-api-same")
    body = {"message_id": mid, "text": PROMPT_TEXT, "attachments": [att]}
    first = _prompt(runtime, sid, body)
    second = _prompt(runtime, sid, body)
    assert first[0] == 202, first
    assert second[0] == 200, second
    assert second[1] == first[1]


def test_different_message_ids_same_text_different_attachments_both_admitted(runtime):
    sid = _create(runtime)
    first = _prompt(runtime, sid, {"message_id": new_message_id(), "text": PROMPT_TEXT,
                                    "attachments": [_attachment("file-api-aaa")]})
    second = _prompt(runtime, sid, {"message_id": new_message_id(), "text": PROMPT_TEXT,
                                     "attachments": [_attachment("file-api-bbb")]})
    assert first[0] == 202, first
    assert second[0] == 202, second
    assert first[1]["message_id"] != second[1]["message_id"]


# ------------------------------------------------------------------- 5. 投影面
def test_projector_adds_attachments_only_when_present(tmp_path):
    db_path = str(tmp_path / "rm.db")
    projector = ReadModelProjector(db_path)
    sid = "ses_" + "a" * 24
    att = _attachment("file-api-proj")
    base = 1_700_000_000_000
    events = [
        {"event_id": "evt_0", "aggregate_id": sid, "seq": 0, "type": "session.created",
         "data": {"session_id": sid, "agent": "eureka", "created_at_ms": base},
         "appended_at_ms": base},
        {"event_id": "evt_1", "aggregate_id": sid, "seq": 1, "type": "message.user",
         "data": {"message_id": "msg_" + "b" * 24, "role": "user", "text": "有附件",
                  "parts": None, "delivery": "steer", "attachments": [att]},
         "appended_at_ms": base + 1},
        {"event_id": "evt_2", "aggregate_id": sid, "seq": 2, "type": "message.user",
         "data": {"message_id": "msg_" + "c" * 24, "role": "user", "text": "无附件",
                  "parts": None, "delivery": "steer"},
         "appended_at_ms": base + 2},
    ]
    projector.apply_many(events)
    with ReadModelQuery(db_path) as query:
        page = query.list_messages(sid)
    messages = page["messages"]
    assert messages[0]["data"]["attachments"] == [att]
    assert "attachments" not in messages[1]["data"]
    assert messages[1]["data"] == {"parts": None, "delivery": "steer"}


# ---------------------------------------------- 形状钉死：MessageNode 字段默认空
def test_message_node_default_attachments_empty():
    node = MessageNode(message_id="msg_" + "d" * 24, role="user", seq=1, created_at_ms=0)
    assert node.attachments == []
    assert "attachments" not in node.to_dict()
