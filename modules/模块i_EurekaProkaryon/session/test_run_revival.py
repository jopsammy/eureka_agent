"""R15 W1-E7 · 核侧 run 级复活契约测试（旧 run terminal exactly-once；新 run = 新 incarnation）。

判据（R15 委派契约 A-F）：
- A（红）：终止后同 session prompt 的旧行为 = 409 ``EUREKA_SESSION_TERMINAL``（本文件在修复前运行即红；
  红证据 = 断言原文 + ``red/`` 下的 JSON）。
- B（绿）：同 session 新 prompt 受理（2xx），产生新 run（``run_start_seq`` 变、runId=``rs<run_start_seq>``、
  ``seq`` 单调）；旧 run 的 terminal 行逐字段不变且计数=1。
- C：同 run 内重复 prompt 不得产生并行 run（排队串行，run 内 terminal 计数=1）；关闭态迟到写入仍 409。
- D：``GET /session/status`` busy 形状/语义不变；``session.terminal`` 事件形状不变。

时间墙：``conftest.py``（单例 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
证据：``EUREKA_R15_E7_PHASE=red|green`` 决定 ``test_reports/r15/w1/e7/<phase>/``。
"""

from __future__ import annotations

import json
import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
for _path in (_HERE, _AEP_DIR, _REPO_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from e2e_harness import http as e2e_http  # noqa: E402
from e2e_harness import start_exec, start_gateway, stop_exec, temp_db, wait as e2e_wait  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402

_EVIDENCE_ROOT = os.path.join(_REPO_ROOT, "evidence", "tasks", "r15", "w1", "e7")
_PHASE = os.environ.get("EUREKA_R15_E7_PHASE", "green")


def _evidence(name: str, payload: dict) -> None:
    """先落证据再断言：即使断言失败（RED）也留下可复核的原始响应。"""
    root = os.path.join(_EVIDENCE_ROOT, _PHASE)
    try:
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
    except OSError:
        pass  # 证据落盘失败不得改变判定；异常会由断言原文承担


@pytest.fixture(scope="module")
def stack():
    db_path = temp_db("r15_e7_truth")
    gateway, token = start_gateway(db_path)
    st = start_exec(gateway_url=gateway.write_url, token=token, shards=1,
                    turn_steps=1000, turn_step_ms=20)
    st["gateway"] = gateway
    st["db_path"] = db_path
    try:
        yield st
    finally:
        stop_exec(st)
        try:
            gateway.stop()
        except Exception:  # noqa: BLE001
            pass
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass


def _req(st: dict, method: str, path: str, body=None):
    return e2e_http(st["host"], st["http_port"], method, path, body)


def _create(st: dict, sid: str) -> dict:
    status, frame = _req(st, "POST", "/session",
                         {"agent": "eureka", "model": {"provider": "p", "model_id": "m"},
                          "session_id": sid})
    assert status == 201, frame
    return frame


def _events(st: dict, sid: str) -> list:
    return st["port"].fetch_events(session_id=sid, after_seq=-1, limit=5000)


def _terminals(events: list) -> list:
    return [row for row in events if row.get("type") == "session.terminal"]


def _wait_state(st: dict, sid: str, state: str, timeout: float = 5.0) -> dict:
    def _hit():
        status, frame = _req(st, "GET", f"/session/{sid}/state")
        return frame if status == 200 and frame.get("state") == state else None

    frame = e2e_wait(_hit, timeout=timeout)
    assert frame is not None, f"session {sid} 未在 {timeout}s 内进入 {state}"
    return frame


def _interrupt(st: dict, sid: str):
    status, body = _req(st, "POST", f"/session/{sid}/interrupt", {})
    assert status in (200, 202), body
    return status, body


# ---------------------------------------------------------------------------
# A + B：旧 409（红）→ 新 run running（绿）；旧 terminal exactly-once/不可改写
# ---------------------------------------------------------------------------
def test_run_revival_after_terminal(stack):
    sid = new_session_id()
    _create(stack, sid)

    # run 1
    status, admitted1 = _req(stack, "POST", f"/session/{sid}/prompt", {"text": "run1"})
    assert status == 202, admitted1
    _wait_state(stack, sid, "busy")
    _interrupt(stack, sid)
    state1 = _wait_state(stack, sid, "terminal")
    events = _events(stack, sid)
    terminals1 = _terminals(events)
    assert len(terminals1) == 1, terminals1
    terminal1 = dict(terminals1[0])
    run1_seq = int(terminal1["seq"])

    # 旧 run 迟到写入（同 run 关闭态）必须仍被账本拒绝（fail-closed 不因复活放宽）
    late = None
    try:
        stack["port"].append(Envelope(
            aggregate_id=sid, type="part.text.delta",
            data={"message_id": new_message_id(), "step": 0, "text": "late-old-run"},
            fencing_token=int(state1["fencing_token"]),
        ))
    except ExecutionError as exc:
        late = {"code": exc.code, "details": exc.details}
    late_events = _events(stack, sid)
    # fencing-first（B3/G09；人类 2026-11-26 裁决 A）：终态即释放 lease，迟到写入先命中 lease 门，
    # 故期望码由 EUREKA_SESSION_TERMINAL 改为 EUREKA_FENCING_STALE。
    assert late is not None and late["code"] == "EUREKA_FENCING_STALE", (late, late_events)

    # run 2：同一 session 新 prompt（验收口径 = `prompt_async`；修复前 = 409，这里先落证据再断言）
    nonce = f"run2-nonce-{int(time.time() * 1000)}"
    status2, body2 = _req(stack, "POST", f"/session/{sid}/prompt_async",
                          {"parts": [{"type": "text", "text": nonce}]})
    _evidence("second_prompt.json", {
        "endpoint": f"POST /session/{sid}/prompt_async",
        "status": status2, "body": body2, "run1_terminal": terminal1,
        "late_write": late, "nonce": nonce,
    })
    assert status2 < 400, (
        f"终止后同 session 新 prompt（prompt_async）必须受理（run 级复活），"
        f"实际 status={status2} body={body2}")
    assert status2 in (200, 202, 204), (status2, body2)

    state2 = _wait_state(stack, sid, "busy")
    assert state2.get("run_start_seq") != state1.get("run_start_seq"), (state1, state2)
    assert state2.get("run_start_seq") == run1_seq, state2

    # 新 run 的事实必须可检索（器械自检：注入内容在核侧可检索到）
    def _new_run_ready():
        evs = _events(stack, sid)
        return evs if any(row.get("type") == "message.user"
                          and (row.get("data") or {}).get("text") == nonce for row in evs) else None

    assert e2e_wait(_new_run_ready, timeout=5.0), "新 run 的 message.user 未落账"

    status_busy, status_body = _req(stack, "GET", "/session/status")
    assert status_busy == 200, status_body
    # K1a add-only：/session/status 行已补 canonical 四轴（lifecycle/liveness/suspend_kind/
    # run_id/terminal_resumable）；此处只钉旧键 type 仍在（同形状由 K1a 测试覆盖）。
    assert isinstance(status_body.get(sid), dict), status_body.get(sid)
    assert status_body[sid].get("type") == "busy", status_body.get(sid)

    # 旧 run 的 token 已被轮换：旧写者（若有）只能拿到 FENCING_STALE（第二证据源）
    stale = None
    try:
        stack["port"].append(Envelope(
            aggregate_id=sid, type="part.text.delta",
            data={"message_id": new_message_id(), "step": 0, "text": "late-old-token"},
            fencing_token=int(state1["fencing_token"]),
        ))
    except ExecutionError as exc:
        stale = {"code": exc.code, "details": exc.details}
    assert stale is not None and stale["code"] == "EUREKA_FENCING_STALE", stale

    _interrupt(stack, sid)
    _wait_state(stack, sid, "terminal")
    events_after = _events(stack, sid)
    terminals_after = _terminals(events_after)
    assert len(terminals_after) == 2, [row["event_id"] for row in terminals_after]
    assert terminals_after[0] == terminal1, "旧 run terminal 行不得被改写/重复"
    assert [row for row in terminals_after if int(row["seq"]) == run1_seq] == [terminal1]
    terminal2 = terminals_after[1]
    assert int(terminal2["seq"]) > run1_seq

    seqs = [int(row["seq"]) for row in events_after]
    assert seqs == list(range(len(seqs))), "session 级 seq 必须连续单调（run 之间不重置）"

    state3 = _wait_state(stack, sid, "terminal")
    assert state3.get("run_start_seq") == run1_seq, state3
    status_idle, idle_body = _req(stack, "GET", "/session/status")
    assert status_idle == 200, idle_body.get(sid)
    assert isinstance(idle_body.get(sid), dict), idle_body.get(sid)
    assert idle_body[sid].get("type") == "idle", idle_body.get(sid)

    _evidence("run_revival.json", {
        "terminal1": terminal1, "terminal2": terminal2,
        "state_run1": state1, "state_run2": state2, "state_run3": state3,
        "late_write": late, "late_old_token": stale, "status_busy": status_body.get(sid),
        "status_idle": idle_body.get(sid), "seq_count": len(seqs),
    })


# ---------------------------------------------------------------------------
# C：同 run 内重复 prompt 串行（不得产生并行 run）
# ---------------------------------------------------------------------------
def test_duplicate_prompt_in_same_run_is_serialized(stack):
    sid = new_session_id()
    _create(stack, sid)
    first = new_message_id()
    second = new_message_id()
    status1, b1 = _req(stack, "POST", f"/session/{sid}/prompt",
                       {"message_id": first, "text": "same-run-1", "delivery": "queue"})
    assert status1 == 202, b1
    status2, b2 = _req(stack, "POST", f"/session/{sid}/prompt",
                       {"message_id": second, "text": "same-run-2", "delivery": "queue"})
    assert status2 == 202, b2

    _interrupt(stack, sid)
    _wait_state(stack, sid, "terminal")
    events = _events(stack, sid)
    user_messages = [row for row in events if row.get("type") == "message.user"]
    assert len(user_messages) == 2, [row["event_id"] for row in user_messages]
    # run 内 exactly-once：一次 run 只有一条 terminal（不是每个 prompt 一条）
    assert len(_terminals(events)) == 1
    assert [row["seq"] for row in user_messages] == sorted(row["seq"] for row in user_messages)
    state = _wait_state(stack, sid, "terminal")
    assert state.get("terminal_reason") == "interrupted", state
    _evidence("same_run_serialized.json", {
        "user_message_seqs": [int(row["seq"]) for row in user_messages],
        "terminal_count": len(_terminals(events)), "state": state,
    })


# ---------------------------------------------------------------------------
# D：session.terminal 事件形状（run 级作用域 + F701-a Fork-D=A V2 生命周期字段超集）
# ---------------------------------------------------------------------------
def test_terminal_event_shape_unchanged(stack):
    sid = new_session_id()
    _create(stack, sid)
    _req(stack, "POST", f"/session/{sid}/prompt", {"text": "shape"})
    _wait_state(stack, sid, "busy")
    _interrupt(stack, sid)
    _wait_state(stack, sid, "terminal")
    terminal = _terminals(_events(stack, sid))[0]
    data = terminal.get("data") or {}
    # 既有遗留字段必须原样保留（超集，不删键）。
    legacy = {"session_id", "reason", "terminal_seq", "terminal_id", "fencing_token",
              "interrupt_id", "final_message_id", "failed_shard_id", "error_code",
              "error_details"}
    assert legacy <= set(data), (sorted(data), sorted(legacy))
    # F701-a Fork-D=A：真实 V2 生命周期字段（适配层据此投影 confirmed 终止）。
    v2 = {"transaction_id", "idempotency_key", "cause", "forced", "scope_kind",
          "scope_digest", "cascade_policy", "cascade_ordering", "accepted_at",
          "terminal_at", "committed_at", "confirmed_at", "lease_id"}
    assert v2 <= set(data), (sorted(data), sorted(v2))
    assert set(terminal) == {"event_id", "aggregate_id", "seq", "type", "data", "durable",
                             "causation_id", "correlation_id", "fencing_token",
                             "schema_version", "appended_at_ms"}, sorted(terminal)
    _evidence("terminal_shape.json", {"keys": sorted(terminal), "data_keys": sorted(data)})


def test_adopt_rejects_empty_ledger_without_phantom_session():
    """F701-a Fork-C=A（红先证）：账本无出生事实 → adopt 404，且不得凭空创建幻影会话。"""
    from fake_event_port import FakeEventPort

    port = FakeEventPort()
    sid = new_session_id()
    svc = _fake_service(port)
    with pytest.raises(ExecutionError) as exc:
        svc.adopt_session({"session_id": sid})
    assert getattr(exc.value, "code", None) == "EUREKA_SESSION_NOT_FOUND", str(exc.value)
    assert svc.exists(sid) is False, "空账本 adopt 不得在 runtime 留下幻影会话"


def test_project_history_nodes_rebuilds_user_and_assistant():
    """F701-a Fork-C=A（绿）：adopt 复活读取完整历史（user + assistant + part.text）。"""
    from execution import _project_history_nodes

    events = [
        {"type": "session.created", "seq": 0, "appended_at_ms": 1000, "data": {}},
        {"type": "message.user", "seq": 1, "appended_at_ms": 1100,
         "data": {"message_id": "msg_u", "text": "hi"}},
        {"type": "message.assistant", "seq": 3, "appended_at_ms": 1300,
         "data": {"message_id": "msg_a", "role": "assistant"}},
        {"type": "part.text", "seq": 4, "appended_at_ms": 1400,
         "data": {"message_id": "msg_a", "part_id": "p1", "type": "text", "text": "hello"}},
        {"type": "session.terminal", "seq": 5, "appended_at_ms": 1500,
         "data": {"reason": "completed"}},
    ]
    nodes = _project_history_nodes(events)
    assert [n.role for n in nodes] == ["user", "assistant"], nodes
    assert nodes[0].parts[0]["data"]["text"] == "hi"
    assert nodes[1].message_id == "msg_a"
    assert nodes[1].parts[0]["data"]["text"] == "hello"


# ---------------------------------------------------------------------------
# adopt（分片重放/迁移）：从账本恢复 run 作用域，不得把历史 terminal 当当前终态
# ---------------------------------------------------------------------------
def _fake_service(port):
    from config import ExecConfig
    from controller import AepController
    from execution import ExecutionService
    from pool import Pool, PoolConfig

    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1000", "EUREKA_TURN_STEP_MS": "20",
        "EUREKA_INSTANCE_ID": "inst-adopt",
    })
    return ExecutionService(port=port, pool=pool, controller=controller, config=config)


def test_adopt_restores_run_scope_from_ledger():
    from fake_event_port import FakeEventPort

    port = FakeEventPort()
    sid = new_session_id()
    services = []

    def _svc():
        svc = _fake_service(port)
        services.append(svc)
        return svc

    svc1 = _svc()
    try:
        assert svc1.create_session({"agent": "eureka", "session_id": sid,
                                    "model": {"provider": "p", "model_id": "m"}})[0] == 201
        assert svc1.prompt(sid, {"text": "run1"})[0] == 202
        svc1.interrupt(sid, {})
        terminal1 = [row for row in port.events_for(sid) if row["type"] == "session.terminal"][0]

        # ① 关闭态 adopt → terminal（run 作用域 = 0）
        svc2 = _svc()
        status, frame = svc2.adopt_session({"session_id": sid,
                                            "model": {"provider": "p", "model_id": "m"}})
        assert status == 200, frame
        assert frame["state"] == "terminal", frame
        assert frame.get("run_start_seq") == 0, frame
        closed_frame = dict(frame)

        # ② adopt 后新 prompt = 新 run（起点 = 旧 terminal seq）
        status, _ = svc2.prompt(sid, {"text": "run2"})
        assert status == 202
        frame = svc2.state(sid)
        assert frame["state"] == "busy"
        assert frame.get("run_start_seq") == int(terminal1["seq"]), frame

        # ③ 打开态 adopt → 不得把历史 terminal 当当前终态
        svc3 = _svc()
        status, frame3 = svc3.adopt_session({"session_id": sid,
                                             "model": {"provider": "p", "model_id": "m"}})
        assert status == 200, frame3
        assert frame3["state"] != "terminal", frame3
        assert frame3.get("run_start_seq") == int(terminal1["seq"]), frame3
        _evidence("adopt_run_scope.json", {"closed": closed_frame, "open": frame3,
                                           "terminal1_seq": int(terminal1["seq"])})
    finally:
        for svc in services:
            try:
                svc.shutdown()
            except Exception:  # noqa: BLE001
                pass


if __name__ == "__main__":
    # F40 唯一入口以「python <script>」运行本文件；内嵌 pytest 主入口使套件可直接执行。
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q"]))