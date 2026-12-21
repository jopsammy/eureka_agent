"""H2（三源历史投影不一致）—— 红先证（2026-12-08，leaf-impl · 模块 i 核读面）。

根因：``session/router.py messages()`` 在「readmodel 启用 + live meta（shard 持有）」
时转发 **shard** `GET /session/{id}/message`；而 shard 只投影 text parts
（``execution.py:691-827 _project_history_nodes``），tool_call / tool_result / reasoning
被明确排除。结果：重启后会话一旦被 adopt/prompt，历史工具卡与思考段消失；同时
``next_cursor`` 类型在 readmodel（int）与 shard/raw（str）之间分歧，桥只接受 str。

修复目标：HTTP 历史读面统一由 readmodel 提供（派生投影），readmodel 空/不可用 → 回退
既有 shard 转发（保实时新消息可见）；``next_cursor`` 归一化为 str；user 消息 content
补齐为 text part。本文件钉接线层（真 sqlite rm_* + 伪造 live meta + 伪造 shard HTTP）。

红先证：修复前 live meta 返回 shard 形态（无 tool/reasoning）→ 断言失败；
修复后返回 readmodel 形态 → 通过。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import router as R  # noqa: E402

try:
    from readmodel.projector import ReadModelProjector  # noqa: E402
    from readmodel.query import ReadModelQuery  # noqa: E402
except ImportError:  # pragma: no cover - 三命名空间导入面
    from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # type: ignore
    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # type: ignore

BASE_MS = 1_700_500_000_000
SID = "ses_202612080000000000000001"
NEW_SID = "ses_202612080000000000000002"


class _FakePool:
    def refresh(self):
        return None

    def dead_shards(self):
        return set()

    def shard_of(self, sid):
        return "shard_0"

    def shard_port(self, sid):
        return 0

    def alive_shards(self):
        return ["shard_0"]

    def shard_serviceable(self, sid, timeout_s=1.0):
        return True

    def mark_state(self, sid, state):
        return None

    def bind_session(self, *args, **kwargs):
        return None


class _FakePort:
    """账本只读端口替身（仅 ``fetch_events``）；写口显式记录以便断言读路径不写。"""

    db_path = None

    def __init__(self, events):
        self._events = list(events)
        self.request_terminal_calls = []

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        rows = sorted(self._events, key=lambda row: (str(row["aggregate_id"]), int(row["seq"])))
        if session_id is not None:
            rows = [row for row in rows if row["aggregate_id"] == session_id]
        if after_seq is not None and int(after_seq) >= 0:
            rows = [row for row in rows if int(row["seq"]) > int(after_seq)]
        return rows[: int(limit)]

    def get_lease(self, session_id):
        return None

    def request_terminal(self, **kwargs):
        self.request_terminal_calls.append(kwargs)
        raise AssertionError("读路径不得写终态（request_terminal 不应被调用）")

    def release(self, **kwargs):
        return None

    def close(self):
        return None


def _seed(db_path: str):
    """真 sqlite rm_*：user(content) + assistant(text/tool_call/tool_result/reasoning) + 分页用户消息。

    事件序列（SID）：session.created, user1, assistant1, text, tool.call, tool.result,
    reasoning, user2, user3；另加 NEW_SID 的 session.created（readmodel 有会话行但无消息）。
    """
    projector = ReadModelProjector(db_path)
    events: list[dict] = []
    seq = 0

    def add(sid: str, typ: str, data: dict) -> None:
        nonlocal seq
        events.append({
            "event_id": f"evt_{sid}_{seq}",
            "aggregate_id": sid,
            "seq": seq,
            "type": typ,
            "data": data,
            "appended_at_ms": BASE_MS + seq,
        })
        seq += 1

    add(SID, "session.created",
        {"session_id": SID, "agent": "eureka", "created_at_ms": BASE_MS, "title": "h2"})
    add(SID, "message.user",
        {"message_id": "msg_u1", "text": "USER-ALPHA-NONCE", "seq": 1})
    add(SID, "message.assistant",
        {"message_id": "msg_a1", "text": "", "seq": 2})
    add(SID, "part.text",
        {"part_id": "prt_a1_text", "message_id": "msg_a1", "type": "text",
         "data": {"text": "ASSIST-TEXT"}})
    add(SID, "tool.call",
        {"message_id": "msg_a1", "part_id": "prt_a1_toolcall", "tool_call_id": "call_1",
         "name": "bash", "arguments": {"cmd": "echo hi"}})
    add(SID, "tool.result",
        {"message_id": "msg_a1", "part_id": "prt_a1_toolresult", "tool_call_id": "call_1",
         "ok": True, "content": "hi"})
    add(SID, "part.reasoning",
        {"part_id": "prt_a1_reason", "message_id": "msg_a1", "text": "REASON-NONCE"})
    add(SID, "message.user", {"message_id": "msg_u2", "text": "USER-BETA", "seq": 3})
    add(SID, "message.user", {"message_id": "msg_u3", "text": "USER-GAMMA", "seq": 4})
    # NEW_SID：readmodel 有会话行但无消息（新会话 / 窗口暂无投影）
    add(NEW_SID, "session.created",
        {"session_id": NEW_SID, "agent": "eureka", "created_at_ms": BASE_MS + 500, "title": "new"})

    counts = projector.apply_many(events)
    assert counts["skipped_out_of_order"] == 0, counts
    query = ReadModelQuery(db_path)
    return projector, query, events


def _shard_payload(sid: str = SID, *, cursor=None):
    """伪造 shard `GET /session/{id}/message` 返回：**仅 text parts**（无 tool/reasoning）。"""
    return {
        "session_id": sid,
        "messages": [
            {"message_id": "msg_u1", "role": "user", "seq": 1,
             "created_at_ms": BASE_MS + 1,
             "parts": [{"part_id": "s_u1", "type": "text",
                        "data": {"text": "USER-ALPHA-NONCE"}}]},
            {"message_id": "msg_a1", "role": "assistant", "seq": 2,
             "created_at_ms": BASE_MS + 2,
             "parts": [{"part_id": "s_a1", "type": "text",
                        "data": {"text": "ASSIST-TEXT"}}]},
        ],
        "next_cursor": cursor,
    }


def _make(monkeypatch, tmp_path):
    """RouterService：真 rm_* + **live meta（shard 持有）** + 伪造 shard HTTP。"""
    monkeypatch.delenv("EUREKA_ROUTER_READMODEL", raising=False)
    monkeypatch.delenv("EUREKA_READMODEL_DB", raising=False)
    monkeypatch.delenv("EUREKA_TRUTH_DB", raising=False)
    projector, query, events = _seed(str(tmp_path / "truth.db"))
    port = _FakePort(events)
    svc = R.RouterService(
        pool=_FakePool(), port=port,
        config=SimpleNamespace(instance_id="h2", instance_offset=0, port=0), controller=None)
    svc._readmodel = (projector, query)
    svc._readmodel_enabled = True
    svc._readmodel_catch_up = lambda: (projector, query)  # 只测接线查询面，跳过账本 catch_up
    for sid in (SID, NEW_SID):
        svc._meta[sid] = R.SessionMeta(
            session_id=sid, agent="eureka", model={}, created_at_ms=BASE_MS,
            shard_id="shard_0", recovered_from=None)
    def _fake_http(shard_id, method, path, body=None, timeout=8.0):
        sid = NEW_SID if NEW_SID in path else SID
        return 200, _shard_payload(sid)

    svc._http = _fake_http
    return svc, port, projector, query


def _part_types(view: dict) -> list[str]:
    types: list[str] = []
    for msg in view.get("messages") or []:
        for part in msg.get("parts") or []:
            if isinstance(part, dict):
                types.append(str(part.get("type")))
    return types


# ---------------------------------------------------------------------------
# 1) live meta（shard 持有）→ readmodel 优先：tool/reasoning + user content 补齐
# ---------------------------------------------------------------------------


def test_live_meta_prefers_readmodel_history(monkeypatch, tmp_path):
    svc, _port, projector, query = _make(monkeypatch, tmp_path)
    try:
        view = svc.messages(SID, -1, 200)
        types = _part_types(view)
        assert "tool_call" in types, f"缺 tool_call parts：{types}"
        assert "tool_result" in types, f"缺 tool_result parts：{types}"
        assert "reasoning" in types, f"缺 reasoning parts：{types}"
        # user 消息 content 补齐为 text part（readmodel A1 user 消息 parts=[]）
        user = next(m for m in view["messages"] if m["message_id"] == "msg_u1")
        text_parts = [p for p in user["parts"] if p.get("type") == "text"]
        assert text_parts and text_parts[0]["data"]["text"] == "USER-ALPHA-NONCE", user
        assert user["parts"][0]["part_id"].startswith("prt_content_"), user["parts"][0]
        # 末页 next_cursor = None（合法）
        assert view["next_cursor"] is None, view["next_cursor"]
        assert _port.request_terminal_calls == [], "读路径不得写终态"
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 2) next_cursor 归一化为 str + 两页无重叠无空洞
# ---------------------------------------------------------------------------


def test_next_cursor_normalized_to_str_across_pages(monkeypatch, tmp_path):
    svc, _port, projector, query = _make(monkeypatch, tmp_path)
    try:
        page1 = svc.messages(SID, -1, 3)
        assert isinstance(page1["next_cursor"], str), type(page1["next_cursor"])
        assert page1["next_cursor"] == "3", page1["next_cursor"]
        page2 = svc.messages(SID, int(page1["next_cursor"]), 3)
        ids = [m["message_id"] for m in page1["messages"] + page2["messages"]]
        assert ids == ["msg_u1", "msg_a1", "msg_u2", "msg_u3"], ids
        assert page2["next_cursor"] is None, page2["next_cursor"]
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 3) 新会话（readmodel 空）live meta → 回退 shard（text 可见），不得 404/空
# ---------------------------------------------------------------------------


def test_live_meta_empty_readmodel_falls_back_to_shard(monkeypatch, tmp_path):
    svc, _port, projector, query = _make(monkeypatch, tmp_path)
    try:
        view = svc.messages(NEW_SID, -1, 200)
        assert view.get("messages"), "新会话 readmodel 空时必须回退 shard，不得空"
        assert "USER-ALPHA-NONCE" in "".join(
            p["data"].get("text", "")
            for m in view["messages"] for p in m.get("parts") or []
            if isinstance(p, dict) and p.get("type") == "text"
        ), view
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 4) EUREKA_ROUTER_READMODEL=0 → shard 路径逐字不变（含 int next_cursor 不归一化）
# ---------------------------------------------------------------------------


def test_readmodel_disabled_keeps_shard_verbatim(monkeypatch, tmp_path):
    svc, _port, projector, query = _make(monkeypatch, tmp_path)
    try:
        monkeypatch.setenv("EUREKA_ROUTER_READMODEL", "0")
        svc._readmodel_enabled = False
        payload = _shard_payload(SID, cursor=7)  # int 游标：关闭态必须原样透传
        svc._http = lambda shard_id, method, path, body=None, timeout=8.0: (200, payload)
        view = svc.messages(SID, -1, 200)
        assert view == payload, "关闭态必须逐字返回 shard payload"
        assert view["next_cursor"] == 7 and isinstance(view["next_cursor"], int), view["next_cursor"]
        assert "tool_call" not in _part_types(view), "关闭态不得改投影"
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 5) assistant content 补齐 text part（2026-12-16 durable-only fork 读面缺口）
# ---------------------------------------------------------------------------


def test_normalize_messages_view_fills_assistant_text_from_content():
    """durable-only fork 的 readmodel：assistant content 非空但 parts 无 text → 读面补 text part。

    旧表述引文（2026-12-08 原契约）：「user 消息 content 补齐为 text part；其它角色
    一律不动」。改理由（2026-12-16 live 复核）：durable-only fork 只复制 message.assistant
    等终态，readmodel rm_part 无 text part，而 rm_message.content 有正文；只补 user 会让
    TUI/parts 读面丢掉全部 assistant 正文（4 条 assistant 共 5,725 字符不可见）。
    """
    import copy

    view = {
        "session_id": "ses_x",
        "messages": [
            {"message_id": "m1", "role": "assistant", "seq": 10,
             "content": "ASSIST-1", "parts": [
                 {"part_id": "p1", "type": "tool_call", "data": {}},
             ]},
            {"message_id": "m2", "role": "assistant", "seq": 11,
             "content": "ASSIST-2", "parts": [
                 {"part_id": "p2", "type": "text", "data": {"text": "existing"}},
             ]},
            {"message_id": "m3", "role": "assistant", "seq": 12,
             "content": "", "parts": []},
            {"message_id": "m4", "role": "user", "seq": 13,
             "content": "USER-1", "parts": []},
            {"message_id": "m5", "role": "system", "seq": 14,
             "content": "SYS", "parts": []},
        ],
        "next_cursor": 20,
    }
    original = copy.deepcopy(view)
    out = R.RouterService._normalize_messages_view(view)
    assert view == original, "norm 只改返回视图，不得改入参/存储"

    m1 = next(m for m in out["messages"] if m["message_id"] == "m1")
    assert m1["parts"][0]["type"] == "text", f"assistant 缺补 text part: {m1['parts']}"
    assert m1["parts"][0]["data"]["text"] == "ASSIST-1"
    assert m1["parts"][0]["part_id"] == "prt_content_10"
    assert any(p.get("type") == "tool_call" for p in m1["parts"]), "原有非 text part 必须保留在后"
    assert m1["content"] == "ASSIST-1", "content 不得被改写"

    m2 = next(m for m in out["messages"] if m["message_id"] == "m2")
    m2_texts = [p for p in m2["parts"] if p.get("type") == "text"]
    assert len(m2_texts) == 1 and m2_texts[0]["data"]["text"] == "existing", "已有 text 不得重复补"

    m3 = next(m for m in out["messages"] if m["message_id"] == "m3")
    assert m3["parts"] == [], "空 content 不得伪造 text part"

    m4 = next(m for m in out["messages"] if m["message_id"] == "m4")
    assert m4["parts"][0]["type"] == "text" and m4["parts"][0]["data"]["text"] == "USER-1", \
        "user 补齐语义保留"

    m5 = next(m for m in out["messages"] if m["message_id"] == "m5")
    assert m5["parts"] == [], "非 user/assistant 角色保持原样"

    again = R.RouterService._normalize_messages_view(out)
    m1_again = next(m for m in again["messages"] if m["message_id"] == "m1")
    assert [p["type"] for p in m1_again["parts"]].count("text") == 1, "归一化必须幂等"
    assert out["next_cursor"] == "20"


def test_durable_only_fork_readmodel_assistant_text_visible_after_normalize(monkeypatch, tmp_path):
    """durable-only fork 形态（仅 message.assistant text，无 part.text/流式帧）经读面后文本可见。"""
    DID = "ses_202612160000000000000003"
    db = str(tmp_path / "fork_durable.db")
    projector = ReadModelProjector(db)
    events: list[dict] = []

    def add(seq: int, typ: str, data: dict) -> None:
        events.append({
            "event_id": f"evt_{DID}_{seq}",
            "aggregate_id": DID,
            "seq": seq,
            "type": typ,
            "data": data,
            "appended_at_ms": BASE_MS + seq,
        })

    add(0, "session.created",
        {"session_id": DID, "agent": "eureka", "created_at_ms": BASE_MS, "title": "du-fork"})
    add(1, "message.user", {"message_id": "msg_du_u", "text": "DURABLE-USER"})
    add(2, "message.assistant",
        {"message_id": "msg_du_a", "text": "DURABLE-ONLY-ASSISTANT", "tool_calls": []})
    counts = projector.apply_many(events)
    assert counts["skipped_out_of_order"] == 0, counts
    query = ReadModelQuery(db)
    try:
        port = _FakePort(events)
        svc = R.RouterService(
            pool=_FakePool(), port=port,
            config=SimpleNamespace(instance_id="du", instance_offset=0, port=0),
            controller=None)
        svc._readmodel = (projector, query)
        svc._readmodel_enabled = True
        svc._readmodel_catch_up = lambda: (projector, query)
        svc._meta[DID] = R.SessionMeta(
            session_id=DID, agent="eureka", model={}, created_at_ms=BASE_MS,
            shard_id="shard_0", recovered_from=None)

        view = svc.messages(DID, -1, 200)
        asst = next(m for m in view["messages"] if m["message_id"] == "msg_du_a")
        texts = [p for p in asst.get("parts") or []
                 if isinstance(p, dict) and p.get("type") == "text"]
        assert texts and texts[0]["data"]["text"] == "DURABLE-ONLY-ASSISTANT", \
            f"durable-only fork assistant 正文在读面不可见: {asst}"
        assert asst.get("content") == "DURABLE-ONLY-ASSISTANT"
        user = next(m for m in view["messages"] if m["message_id"] == "msg_du_u")
        assert any(p.get("type") == "text" and p["data"].get("text") == "DURABLE-USER"
                   for p in user.get("parts") or []), user
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 6) user content 空时从 data.parts 提取正文（2026-12-16 fork 首条提示词丢失）
# ---------------------------------------------------------------------------


def test_normalize_messages_view_fills_text_from_data_parts_when_content_empty():
    """user/assistant `content` 空 → 从 `message.data.parts` 的 `type=text` 提取正文补 text part。

    2026-12-16 live 复核：生产 message.user 事件 `text=None`、正文在 `data.parts`
    （[{"type":"text","text":...}]）；rm_message.content 为空，仅看 content 会让 fork child
    首条 user 提示词读面空白。
    """
    import copy

    view = {
        "session_id": "ses_y",
        "messages": [
            {"message_id": "u1", "role": "user", "seq": 30, "created_at_ms": 100,
             "content": None, "parts": [],
             "data": {"delivery": "steer",
                      "parts": [{"type": "text", "text": "USER-DATA-PARTS"}]}},
            {"message_id": "u2", "role": "user", "seq": 31, "created_at_ms": 101,
             "content": "   ", "parts": [],
             "data": {"parts": [{"type": "text", "data": {"text": "NESTED-TEXT"}}]}},
            {"message_id": "u3", "role": "user", "seq": 32, "created_at_ms": 102,
             "content": "", "parts": [],
             "data": {"parts": [
                 {"type": "tool_call", "text": "TOOL-NOT-TEXT", "name": "bash"},
                 {"type": "text", "text": "ONLY-TEXT"},
             ]}},
            {"message_id": "u4", "role": "user", "seq": 33, "created_at_ms": 103,
             "content": "", "parts": [],
             "data": {"parts": [{"type": "tool_call", "text": "TOOL-ONLY"}]}},
            {"message_id": "a1", "role": "assistant", "seq": 34, "created_at_ms": 104,
             "content": "", "parts": [{"part_id": "p_tc", "type": "tool_call", "data": {}}],
             "data": {"parts": [{"type": "text", "text": "ASSIST-FROM-DATA"}]}},
            {"message_id": "u5", "role": "user", "seq": 35, "created_at_ms": 105,
             "content": "", "parts": [], "data": None},
            {"message_id": "u6", "role": "user", "seq": 36, "created_at_ms": 106,
             "content": "CONTENT-WINS", "parts": [],
             "data": {"parts": [{"type": "text", "text": "DATA-LOSES"}]}},
            {"message_id": "u7", "role": "user", "seq": 37, "created_at_ms": 107,
             "content": "", "parts": [{"part_id": "p_exist", "type": "text",
                                       "data": {"text": "EXISTING"}}],
             "data": {"parts": [{"type": "text", "text": "SHOULD-NOT-DUPLICATE"}]}},
        ],
        "next_cursor": None,
    }
    original = copy.deepcopy(view)
    out = R.RouterService._normalize_messages_view(view)
    assert view == original, "归一化只改返回视图，不得改入参"
    by_id = {m["message_id"]: m for m in out["messages"]}

    u1 = by_id["u1"]
    assert u1["parts"][0]["type"] == "text" and u1["parts"][0]["data"]["text"] == "USER-DATA-PARTS", u1
    assert u1["parts"][0]["part_id"] == "prt_content_30"
    assert u1.get("content") is None, "content 不得被改写"

    u2 = by_id["u2"]
    assert u2["parts"][0]["data"]["text"] == "NESTED-TEXT", u2

    u3 = by_id["u3"]
    assert [p["type"] for p in u3["parts"]] == ["text"], u3
    assert u3["parts"][0]["data"]["text"] == "ONLY-TEXT", "tool 内容不得当 text"

    u4 = by_id["u4"]
    assert u4["parts"] == [], "只有 tool part 时不补 text（不得伪造正文）"

    a1 = by_id["a1"]
    assert a1["parts"][0]["type"] == "text" and a1["parts"][0]["data"]["text"] == "ASSIST-FROM-DATA", a1
    assert a1["parts"][1]["type"] == "tool_call", "原 tool_call part 保留在后"

    u5 = by_id["u5"]
    assert u5["parts"] == [], "data 非 dict 不得异常/伪造"

    u6 = by_id["u6"]
    assert u6["parts"][0]["data"]["text"] == "CONTENT-WINS", "content 非空优先于 data.parts"

    u7 = by_id["u7"]
    texts = [p for p in u7["parts"] if p.get("type") == "text"]
    assert len(texts) == 1 and texts[0]["data"]["text"] == "EXISTING", "已有 text 不得重复补"

    again = R.RouterService._normalize_messages_view(out)
    u1_again = next(m for m in again["messages"] if m["message_id"] == "u1")
    assert [p["type"] for p in u1_again["parts"]].count("text") == 1, "归一化必须幂等"


def test_durable_only_fork_readmodel_user_data_parts_visible_after_normalize(
        monkeypatch, tmp_path):
    """durable-only fork 形态 user（text=None，正文在 data.parts）经读面后 text part 可见。"""
    DID = "ses_202612160000000000000004"
    db = str(tmp_path / "fork_user_parts.db")
    projector = ReadModelProjector(db)
    events: list[dict] = []

    def add(seq: int, typ: str, data: dict) -> None:
        events.append({
            "event_id": f"evt_{DID}_{seq}",
            "aggregate_id": DID,
            "seq": seq,
            "type": typ,
            "data": data,
            "appended_at_ms": BASE_MS + seq,
        })

    add(0, "session.created",
        {"session_id": DID, "agent": "eureka", "created_at_ms": BASE_MS, "title": "du-fork"})
    add(1, "message.user", {
        "message_id": "msg_du_parts_u", "role": "user", "text": None,
        "parts": [{"type": "text", "text": "USER-DATA-PARTS-ONLY"}],
        "delivery": "steer"})
    add(2, "message.assistant", {
        "message_id": "msg_du_parts_a", "role": "assistant",
        "text": "DURABLE-ASSISTANT", "tool_calls": []})
    counts = projector.apply_many(events)
    assert counts["skipped_out_of_order"] == 0, counts
    query = ReadModelQuery(db)
    try:
        port = _FakePort(events)
        svc = R.RouterService(
            pool=_FakePool(), port=port,
            config=SimpleNamespace(instance_id="du2", instance_offset=0, port=0),
            controller=None)
        svc._readmodel = (projector, query)
        svc._readmodel_enabled = True
        svc._readmodel_catch_up = lambda: (projector, query)
        svc._meta[DID] = R.SessionMeta(
            session_id=DID, agent="eureka", model={}, created_at_ms=BASE_MS,
            shard_id="shard_0", recovered_from=None)

        view = svc.messages(DID, -1, 200)
        user = next(m for m in view["messages"] if m["message_id"] == "msg_du_parts_u")
        utexts = [p for p in user.get("parts") or []
                  if isinstance(p, dict) and p.get("type") == "text"]
        assert utexts and utexts[0]["data"]["text"] == "USER-DATA-PARTS-ONLY", \
            f"user data.parts 正文在读面不可见: {user}"
        asst = next(m for m in view["messages"] if m["message_id"] == "msg_du_parts_a")
        atexts = [p for p in asst.get("parts") or []
                  if isinstance(p, dict) and p.get("type") == "text"]
        assert atexts and atexts[0]["data"]["text"] == "DURABLE-ASSISTANT", asst
    finally:
        query.close()
        projector.close()
