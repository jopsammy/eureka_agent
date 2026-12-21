# -*- coding: utf-8 -*-
"""L-MSG RED/GREEN：D-LKM-2 `sess.messages` 有界热窗口 + durable 按需回读。

判据（同时证明「内存降」与「历史完整」）：

1. `test_hot_window_bounded_and_evicted`（GREEN）：cap=20 / 60 回合 → `len(sess.messages)<=cap`，
   且 `messages_evicted_upto_seq>=0`、`messages_window_evicted_total>0`（确已淘汰旧条目）。
2. `test_revert_switch_unbounded_old_behavior`（RED 反事实）：cap=0 → `len(sess.messages)==全量`
   （旧行为可复现，证明「有界」断言非恒真）。
3. `test_hot_window_history_complete`（GREEN 关键）：cap=20 / 60 回合 → 分页 `messages()` 仍取回
   **全量** 120 条（role/content 正确），且内存仅 20 条（证明全量来自 durable 回读，非内存）。
4. `test_model_messages_equivalent_bounded_vs_unbounded`：同级历史，cap=20（durable 重建）与 cap=0
   （内存）产出**等价** `_model_messages`（prompt assembly 语义等价）。
5. `test_enforce_protects_current_run`：当前 run 消息不被淘汰（活跃回合读写不丢）。
6. `test_fetch_pagination_beyond_one_page`：`_fetch_session_events_full` 跨页取全（绕 5000 单请求上限）。
7. `test_tool_metadata_survives_eviction`：tool.call/tool.result 经 durable 重建保留（模型工具上下文不丢）。

隔离：进程内 FakeEventPort，无 Electron / 无桥 / 无共享栈 / 不接真实模型（确定性 fake runner）。
approval_ref=`human-20261205-longrun-soak`。
"""
from __future__ import annotations

import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import execution  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, SessionState, MessageNode, _TERMINAL  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


# ------------------------------------------------------------------ helpers
class _FixedRunner:
    """确定性非流式 fake runner（零网络）：首轮可返回一次 tool_call，其后返回文本。"""

    stream = False

    def __init__(self, text: str = "answer", tool_call_once: bool = False):
        self._text = text
        self._tool_call_once = bool(tool_call_once)
        self._calls = 0

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": False}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None):
        self._calls += 1
        tool_calls = []
        if self._tool_call_once and self._calls == 1:
            tool_calls = [{"tool_call_id": "call_lmsg_1", "name": "lmsg_nonexistent_tool",
                           "arguments": "{}"}]
        text = self._text if not tool_calls else ""
        return ModelResponse(
            text=text, tool_calls=tool_calls,
            usage={"prompt_tokens": 1, "completion_tokens": len(text),
                   "total_tokens": 1 + len(text)},
            latency_ms=0, http_status=200, model="stub", ttft_ms=0,
            stream=False, chunks=1,
        )


def _make_service(hot_max, *, runner=None):
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="lmsg-exec", pool=pool)
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_INSTANCE_ID": "lmsg",
        "EUREKA_AEP_CONTROL": "1",
        "EUREKA_SESSION_MESSAGES_HOT_MAX": str(hot_max),
    })
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=runner or _FixedRunner())
    return svc, port


def _create(svc):
    status, frame = svc.create_session({
        "agent": "eureka", "model": {"provider": "stub", "model_id": "stub-1"}})
    assert status in (200, 201), frame
    return frame["session_id"]


def _wait_terminal(svc, sid, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if svc._get(sid).state == _TERMINAL:
                return True
        except Exception:  # noqa: BLE001
            return False
        time.sleep(0.002)
    return False


def _run_turn(svc, sid, i):
    svc.prompt(sid, {"text": "turn-%05d-payload" % i})
    assert _wait_terminal(svc, sid), "turn %d did not reach terminal" % i


def _run_turns(svc, sid, n):
    for i in range(n):
        _run_turn(svc, sid, i)


def _all_message_nodes(port, sid):
    from execution import _project_history_nodes
    return _project_history_nodes(port.events_for(sid))


def _text_of(node: dict) -> str:
    return "".join(str((p.get("data") or {}).get("text") or "")
                   for p in node.get("parts", []) if p.get("type") == "text")


# ============================================================ tests
def test_hot_window_bounded_and_evicted():
    cap = 20
    svc, port = _make_service(cap)
    sid = _create(svc)
    _run_turns(svc, sid, 60)

    sess = svc._get(sid)
    total = len(_all_message_nodes(port, sid))
    assert total == 120, "durable 应有 60 回合 × (user+assistant) = 120 节点，实际 %d" % total
    # 内存热窗口封顶（当前 run 受保护，最多 cap + 当前 run 少量节点；cap=20 >> 2）。
    assert len(sess.messages) <= cap, "热窗口未封顶: %d > %d" % (len(sess.messages), cap)
    # 器械自检：确已淘汰旧条目。
    assert sess.messages_evicted_upto_seq >= 0, "未发生淘汰（evicted_upto<0）"
    assert int(svc._counters.get("messages_window_evicted_total", 0)) >= total - cap - 2, \
        "淘汰计数不足"


def test_revert_switch_unbounded_old_behavior():
    # RED 反事实：hot_max=0 = 旧行为（无界）。证明「有界」断言非恒真。
    svc, port = _make_service(0)
    sid = _create(svc)
    _run_turns(svc, sid, 60)

    sess = svc._get(sid)
    total = len(_all_message_nodes(port, sid))
    assert total == 120
    assert len(sess.messages) == total, \
        "回退开关(cap=0)应复现旧行为（内存=全量 %d），实际 %d" % (total, len(sess.messages))
    assert sess.messages_evicted_upto_seq == -1, "cap=0 不应淘汰"


def test_hot_window_history_complete():
    cap = 20
    svc, port = _make_service(cap)
    sid = _create(svc)
    _run_turns(svc, sid, 60)

    sess = svc._get(sid)
    assert len(sess.messages) <= cap, "内存应封顶（供证明全量来自 durable）"
    assert sess.messages_evicted_upto_seq >= 0

    # 分页拉全量（每页 200，但用多条小页覆盖跨窗口边界）。
    collected = []
    after = -1
    for _ in range(100):
        page = svc.messages(sid, after, 17)  # 故意用小页，跨越内存/durable 边界
        collected.extend(page["messages"])
        nxt = page.get("next_cursor")
        if not nxt:
            break
        after = int(nxt)
    assert len(collected) == 120, "get_history 未取回全量: %d != 120" % len(collected)

    # 语义完整：user/assistant 交替 + 内容正确。
    users = [m for m in collected if m["role"] == "user"]
    assists = [m for m in collected if m["role"] == "assistant"]
    assert len(users) == 60 and len(assists) == 60
    assert _text_of(users[0]) == "turn-00000-payload"
    assert _text_of(users[-1]) == "turn-00059-payload"
    assert all(_text_of(a) == "answer" for a in assists)
    # 首条必来自已淘汰区（seq <= evicted_upto）：证明全量确由 durable 回读。
    assert int(collected[0]["seq"]) <= sess.messages_evicted_upto_seq


def test_model_messages_equivalent_bounded_vs_unbounded():
    turns = 30
    svc_small, _ = _make_service(20)
    svc_big, _ = _make_service(0)
    sid_small = _create(svc_small)
    sid_big = _create(svc_big)
    _run_turns(svc_small, sid_small, turns)
    _run_turns(svc_big, sid_big, turns)

    sess_small = svc_small._get(sid_small)
    sess_big = svc_big._get(sid_big)
    assert sess_small.messages_evicted_upto_seq >= 0, "bounded 会话应已淘汰（走 durable 重建）"
    assert sess_big.messages_evicted_upto_seq == -1

    got = svc_small._model_messages(sess_small)   # durable 重建路径
    ref = svc_big._model_messages(sess_big)       # 内存全量路径
    assert got == ref, "有界(durable 重建) 与无界(内存) 的模型回放不等价"
    # 基本形状自检：60 条（30 user + 30 assistant），user 内容顺序正确。
    roles = [m["role"] for m in ref]
    assert roles.count("user") == turns and roles.count("assistant") == turns
    users = [m["content"] for m in ref if m["role"] == "user"]
    assert users[0] == "turn-00000-payload" and users[-1] == "turn-00029-payload"


def test_enforce_protects_current_run():
    cap = 2
    svc, _ = _make_service(cap)
    sess = SessionState(session_id="ses_x", agent="eureka", model={}, metadata={},
                        created_at_ms=0)
    sess.run_start_seq = 100  # 当前 run 起点
    sess.messages = [
        MessageNode("m0", "user", 0, 0),
        MessageNode("m1", "assistant", 1, 0),
        MessageNode("cur_u", "user", 101, 0),      # 当前 run（受保护）
        MessageNode("cur_a", "assistant", 105, 0),  # 当前 run（受保护）
    ]
    svc._enforce_message_window_locked(sess)
    ids = [n.message_id for n in sess.messages]
    assert ids == ["cur_u", "cur_a"], "当前 run 消息被误淘汰: %r" % ids
    assert sess.messages_evicted_upto_seq == 1, sess.messages_evicted_upto_seq


def test_fetch_pagination_beyond_one_page(monkeypatch):
    svc, port = _make_service(0)
    sid = _create(svc)
    _run_turns(svc, sid, 3)
    total_events = len(port.events_for(sid))
    assert total_events > 3
    # 把单页上限压到 3，强制跨多页。
    monkeypatch.setattr(execution, "_HISTORY_FETCH_PAGE_LIMIT", 3)
    events = svc._fetch_session_events_full(sid)
    assert len(events) == total_events, "分页未取全: %d != %d" % (len(events), total_events)
    seqs = [int(e["seq"]) for e in events]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs), "分页结果重复/乱序"


def test_tool_metadata_survives_eviction():
    cap = 4
    runner = _FixedRunner(text="done", tool_call_once=True)
    svc, port = _make_service(cap, runner=runner)
    sid = _create(svc)
    _run_turn(svc, sid, 0)
    # 再多跑几回合，确保含 tool 的节点被挤出热窗口。
    _run_turns(svc, sid, 4)

    sess = svc._get(sid)
    assert sess.messages_evicted_upto_seq >= 0

    # durable 权威重建：tool.call / tool.result 必须保留（不得静默丢）。
    nodes = _all_message_nodes(port, sid)
    with_tools = [n for n in nodes if n.tool_calls]
    assert with_tools, "durable 重建丢失 tool_calls"
    assert any(n.tool_results for n in with_tools), "durable 重建丢失 tool_results"

    # 模型回放（bounded → durable 重建）须包含 assistant(tool_calls) + tool 结果。
    mm = svc._model_messages(sess)
    assert any("tool_calls" in m for m in mm), "模型回放丢失 tool_calls"
    assert any(m.get("role") == "tool" for m in mm), "模型回放丢失 tool 结果"


def test_hot_window_10000_scale():
    """规模判据：10000 条消息（5000 回合）下内存封顶 + get_history/prompt 全量完整。

    为绕开加速跑下逐回合模型回放的重排开销，此处直接把 10000 条**真实形态**事件
    （message.user / message.assistant / part.text）写入 durable，再重建内存并施加热窗口，
    等价覆盖「长会话」的读面/回放语义。
    """
    from event_port import Envelope
    from execution import _project_history_nodes

    cap = 100
    svc, port = _make_service(cap)
    sid = _create(svc)
    sess = svc._get(sid)
    token = int(sess.fencing_token)
    turns = 5000

    def _append(etype, data):
        return svc.port.append(Envelope(aggregate_id=sid, type=etype, data=data,
                                        fencing_token=token))

    for i in range(turns):
        uid = "msg_u_%06d" % i
        aid = "msg_a_%06d" % i
        _append("message.user", {"message_id": uid, "role": "user",
                                 "text": "turn-%06d" % i, "parts": None, "delivery": "steer"})
        _append("message.assistant", {"message_id": aid, "role": "assistant",
                                      "text": "answer-%06d" % i, "tool_calls": [],
                                      "model": "stub", "created_at_ms": 0})
        _append("part.text", {"message_id": aid, "part_id": "prt_%06d" % i,
                              "type": "text", "text": "answer-%06d" % i})

    all_nodes = _project_history_nodes(port.events_for(sid))
    assert len(all_nodes) == turns * 2 == 10000

    # 重建为驻留内存 + 施加热窗口（run_start_seq 置高 ⇒ 无「当前 run」保护，全部可淘汰）。
    sess.messages = list(all_nodes)
    sess.run_start_seq = int(all_nodes[-1].seq) + 1
    sess.messages_evicted_upto_seq = -1
    svc._enforce_message_window_locked(sess)
    assert len(sess.messages) <= cap, "10000 条规模下内存未封顶: %d" % len(sess.messages)
    assert sess.messages_evicted_upto_seq >= 0

    # get_history 全量完整（分页）。
    collected, after, pages = [], -1, 0
    while True:
        page = svc.messages(sid, after, 200)
        collected.extend(page["messages"])
        pages += 1
        nxt = page.get("next_cursor")
        if not nxt or pages > 1000:
            break
        after = int(nxt)
    assert len(collected) == 10000, "10000 条规模下 get_history 不完整: %d" % len(collected)
    users = [m for m in collected if m["role"] == "user"]
    assists = [m for m in collected if m["role"] == "assistant"]
    assert len(users) == turns and len(assists) == turns
    assert _text_of(users[0]) == "turn-000000"
    assert _text_of(users[-1]) == "turn-004999"
    assert _text_of(assists[-1]) == "answer-004999"

    # 模型回放（durable 重建）全量 10000。
    mm = svc._model_messages(sess)
    assert len(mm) == 10000, "10000 条规模下 prompt 回放不完整: %d" % len(mm)

