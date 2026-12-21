"""session.purge · 整会话物理硬删（子会话级联 / 幂等 / busy 409）执行面测试。

覆盖（K5 开发期验证）：
- 父删 → 子孙全删（``purged`` 含父子、事件清空）；
- 重复删除幂等（第二次 ``already_absent`` 200）；
- busy 会话 → 409 ``EUREKA_PURGE_BUSY``（不半删）。

时间墙由 ``session/conftest.py`` 提供（单案 ≤30s / 整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from test_execution import _create, _make_runtime, _request, _wait  # noqa: E402

from errors import ExecutionError  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402

_MODEL = {"provider": "p", "model_id": "m"}


@pytest.fixture
def fast_runtime():
    rt = _make_runtime(steps=2, step_ms=1)
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


@pytest.fixture
def busy_runtime():
    rt = _make_runtime(steps=120, step_ms=8)
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def _create_child(rt, parent_id, session_id):
    return _request(rt, "POST", "/session", {
        "agent": "eureka", "model": dict(_MODEL),
        "session_id": session_id, "parentID": parent_id,
    })


def _drive(rt, sid):
    mid = new_message_id()
    status, body = _request(rt, "POST", f"/session/{sid}/prompt",
                            {"message_id": mid, "text": "hi", "delivery": "steer"})
    assert status == 202, (status, body)
    assert _wait(
        lambda: any(r["type"] == "session.terminal"
                    for r in rt.event_port.events_for(sid)),
        timeout=10,
    ), "turn did not reach terminal"


def test_purge_cascade_children_first_and_idempotent(fast_runtime):
    rt = fast_runtime
    parent = new_session_id()
    child = new_session_id()
    assert _create(rt, parent)[0] == 201
    assert _create_child(rt, parent, child)[0] == 201
    _drive(rt, child)
    _drive(rt, parent)
    assert rt.event_port.events_for(parent)
    assert rt.event_port.events_for(child)

    status, body = _request(rt, "DELETE", f"/session/{parent}")
    assert status == 200, body
    assert set(body["purged"]) == {parent, child}
    assert body["already_absent"] is False
    assert rt.event_port.events_for(parent) == []
    assert rt.event_port.events_for(child) == []

    # 幂等：不存在 → already_absent/200。
    status, body = _request(rt, "DELETE", f"/session/{parent}")
    assert status == 200 and body.get("already_absent") is True


def test_purge_busy_session_returns_409(busy_runtime):
    rt = busy_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    status, _body = _request(rt, "POST", f"/session/{sid}/prompt",
                             {"message_id": new_message_id(), "text": "hi",
                              "delivery": "steer"})
    assert status == 202
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 409, body
    assert body["error"]["code"] == "EUREKA_PURGE_BUSY"
    # 保守拒绝：会话事件仍在。
    assert rt.event_port.events_for(sid)

def test_purge_partial_on_midway_failure_then_retry(fast_runtime, monkeypatch):
    """D5：级联第二个目标失败 → partial + 已删集合；不丢已删；重试可继续。"""
    rt = fast_runtime
    parent = new_session_id()
    child = new_session_id()
    assert _create(rt, parent)[0] == 201
    assert _create_child(rt, parent, child)[0] == 201
    _drive(rt, child)
    _drive(rt, parent)

    original = rt.event_port.purge_session

    def flaky(*, session_id):
        if session_id == parent:
            raise ExecutionError("EUREKA_NOT_READY", "boom", status=503)
        return original(session_id=session_id)

    monkeypatch.setattr(rt.event_port, "purge_session", flaky)
    status, body = _request(rt, "DELETE", f"/session/{parent}")
    assert status >= 400, body
    assert body["partial"] is True
    assert body["purged"] == [child]
    assert body["failed_session_id"] == parent
    assert body["removed_events"] >= 1
    # 子已删、父仍在（不静默丢弃已删集合）。
    assert rt.event_port.events_for(child) == []
    assert rt.event_port.events_for(parent)

    # 重试（恢复成功后继续删父）。
    monkeypatch.setattr(rt.event_port, "purge_session", original)
    status, body = _request(rt, "DELETE", f"/session/{parent}")
    assert status == 200 and body.get("already_absent") is False
    assert rt.event_port.events_for(parent) == []


# ---------------------------------------------------------------- 空闲会话删除
def _assert_purged_clean(rt, sid):
    status, _body = _request(rt, "GET", f"/session/{sid}")
    assert status == 404
    assert rt.event_port.events_for(sid) == []
    assert rt.controller.lease(sid) is None
    status, listed = _request(rt, "GET", "/session?limit=200")
    assert status == 200
    assert sid not in {row["session_id"] for row in listed.get("sessions", [])}


def test_purge_idle_session_with_active_lease_custom_id(fast_runtime):
    """未发 prompt 的 idle 会话（create 留下未过期 active 租约）可立即删除。"""
    rt = fast_runtime
    rt.controller.lease_ttl_ms = 30000
    sid = "ses_probe0123456789abcdef"
    status, created = _create(rt, sid)
    assert status == 201, created
    lease = rt.controller.lease(sid)
    assert lease is not None and lease.state == "active"
    assert lease.expires_at_ms > rt.event_port.now_ms()

    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200, body
    assert body.get("already_absent") is False
    assert sid in body["purged"]
    _assert_purged_clean(rt, sid)

    # 顺序幂等：再次 DELETE → 200 already_absent。
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200 and body.get("already_absent") is True


def test_purge_idle_session_with_active_lease_generated_id(fast_runtime):
    """普通自动生成 id 的 idle 会话同样可立即删除。"""
    rt = fast_runtime
    rt.controller.lease_ttl_ms = 30000
    status, created = _create(rt)
    assert status == 201, created
    sid = created["session_id"]
    assert rt.controller.lease(sid) is not None
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200, body
    assert sid in body["purged"]
    _assert_purged_clean(rt, sid)


def test_purge_idle_session_after_lease_ttl_expired(fast_runtime):
    """租约已过期（但行仍 active）也不能永久阻塞 idle 删除。"""
    rt = fast_runtime
    rt.controller.lease_ttl_ms = 150
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    lease = rt.controller.lease(sid)
    assert lease is not None and lease.state == "active"
    time.sleep(0.3)
    assert lease.expires_at_ms <= rt.event_port.now_ms()
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200, body
    assert sid in body["purged"]
    _assert_purged_clean(rt, sid)


def test_interrupt_idle_noop_then_purge_succeeds(fast_runtime):
    """interrupt 对 idle 是 noop；随后 DELETE 仍可成功。"""
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    status, aborted = _request(rt, "POST", f"/session/{sid}/interrupt", {})
    assert status == 200 and aborted.get("noop") is True, aborted
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200, body
    assert sid in body["purged"]
    _assert_purged_clean(rt, sid)


def test_purge_pending_question_idle_state_still_409(fast_runtime):
    """待答问题（question_waiting_depth>0）仍拒绝删除 409（不弱化保护）。"""
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    sess = rt.service._get(sid)
    with sess.lock:
        sess.question_waiting_depth = 1
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 409, body
    assert body["error"]["code"] == "EUREKA_PURGE_BUSY"
    assert rt.event_port.events_for(sid)
    with sess.lock:
        sess.question_waiting_depth = 0
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200, body


def test_purge_idle_lease_still_guards_running_session(busy_runtime):
    """idle 可删语义不放宽真正运行中会话的保护：busy 仍 409。"""
    rt = busy_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    status, _body = _request(rt, "POST", f"/session/{sid}/prompt",
                             {"message_id": new_message_id(), "text": "hi",
                              "delivery": "steer"})
    assert status == 202
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 409, body
    assert body["error"]["code"] == "EUREKA_PURGE_BUSY"
    assert rt.event_port.events_for(sid)
    # 收尾：interrupt 后删除，避免遗留运行中 worker。
    status, _aborted = _request(rt, "POST", f"/session/{sid}/interrupt", {})
    assert status in (200, 202)
    assert _wait(lambda: rt.event_port.events_for(sid)
                 and any(r["type"] == "session.terminal"
                         for r in rt.event_port.events_for(sid)), timeout=10)
    status, body = _request(rt, "DELETE", f"/session/{sid}")
    assert status == 200, body
    _assert_purged_clean(rt, sid)


def test_purge_concurrent_delete_and_prompt_safe_no_resurrection(fast_runtime, monkeypatch):
    """删除进行中：并发 DELETE 409、并发 prompt 409；完成后 200 且无复活/租约残留。"""
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    entered = threading.Event()
    release = threading.Event()
    original = rt.event_port.purge_session

    def slow_purge(*, session_id):
        entered.set()
        assert release.wait(timeout=10)
        return original(session_id=session_id)

    monkeypatch.setattr(rt.event_port, "purge_session", slow_purge)
    result = {}

    def _do_delete():
        result["response"] = _request(rt, "DELETE", f"/session/{sid}")

    thread = threading.Thread(target=_do_delete, daemon=True)
    thread.start()
    try:
        assert entered.wait(timeout=5), "purge 未进入跨临界区"
        # 删除进行中：并发 DELETE 仍拒绝（409 语义保持）。
        status, body = _request(rt, "DELETE", f"/session/{sid}")
        assert status == 409, body
        assert body["error"]["code"] == "EUREKA_PURGE_BUSY"
        # 删除进行中：并发 prompt 被拒，不得开 run / 重建租约。
        status, body = _request(rt, "POST", f"/session/{sid}/prompt",
                                {"message_id": new_message_id(), "text": "race",
                                 "delivery": "steer"})
        assert status == 409, body
        assert body.get("code") == "EUREKA_SESSION_CONFLICT", body
    finally:
        release.set()
        thread.join(timeout=10)
    assert not thread.is_alive()
    status, body = result.get("response", (None, None))
    assert status == 200 and sid in (body or {}).get("purged", []), body
    _assert_purged_clean(rt, sid)


# ---------------------------------------------------- 删除临界区写入口闭合
def _seed_interrupted_resumable(rt, sid):
    assert _create(rt, sid)[0] == 201
    sess = rt.service._get(sid)
    with sess.lock:
        rt.service._terminate_locked(sess, "interrupted", resumable=True)
    assert sess.state == "terminal" and sess.interrupted_resumable is True
    return sess


def test_resume_during_purge_rejected_no_resurrection(fast_runtime, monkeypatch):
    """删除临界区内 resume_interrupted_session 必须拒绝：不得写事件/建 lease/起 worker。"""
    rt = fast_runtime
    sid = new_session_id()
    sess = _seed_interrupted_resumable(rt, sid)
    entered = threading.Event()
    release = threading.Event()
    original = rt.event_port.purge_session

    def slow_purge(*, session_id):
        result = original(session_id=session_id)
        if session_id == sid:
            entered.set()
            assert release.wait(timeout=10)
        return result

    monkeypatch.setattr(rt.event_port, "purge_session", slow_purge)
    result = {}

    def _do_delete():
        result["delete"] = _request(rt, "DELETE", f"/session/{sid}")

    thread = threading.Thread(target=_do_delete, daemon=True)
    thread.start()
    try:
        assert entered.wait(timeout=5), "purge 未进入临界区"
        out = rt.service.resume_interrupted_session(sid)
        assert out.get("resumed") is False, out
        assert out.get("skipped") == "purging", out
        assert rt.service.enqueue_resume(sid) is False
        assert rt.event_port.events_for(sid) == []
        assert rt.controller.lease(sid) is None
        assert bool(sess.worker and sess.worker.is_alive()) is False
    finally:
        release.set()
        thread.join(timeout=10)
    assert not thread.is_alive()
    status, body = result["delete"]
    assert status == 200 and sid in body.get("purged", []), body
    _assert_purged_clean(rt, sid)
    assert bool(sess.worker and sess.worker.is_alive()) is False


def test_fork_enqueue_reconcile_during_purge_rejected(fast_runtime, monkeypatch):
    """删除临界区内 fork/enqueue_resume/reconcile 均不得写父会话或建租约。"""
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    initial_lease = rt.controller.lease(sid)
    assert initial_lease is not None
    entered = threading.Event()
    release = threading.Event()
    original = rt.event_port.purge_session

    def slow_before_purge(*, session_id):
        if session_id == sid:
            entered.set()
            assert release.wait(timeout=10)
        return original(session_id=session_id)

    monkeypatch.setattr(rt.event_port, "purge_session", slow_before_purge)
    result = {}

    def _do_delete():
        result["delete"] = _request(rt, "DELETE", f"/session/{sid}")

    thread = threading.Thread(target=_do_delete, daemon=True)
    thread.start()
    try:
        assert entered.wait(timeout=5), "purge 未进入临界区"
        assert rt.service.enqueue_resume(sid) is False
        with pytest.raises(ExecutionError) as excinfo:
            rt.service.fork_session(sid, {})
        assert excinfo.value.code == "EUREKA_SESSION_CONFLICT"
        assert (excinfo.value.details or {}).get("reason") == "purging"
        rec = rt.service._reconcile_orphan_one(sid, rt.event_port.now_ms())
        assert rec.get("skipped") == "purging", rec
        # 删除临界区内不得写父会话事件、不得接管/轮换租约。
        assert [r["type"] for r in rt.event_port.events_for(sid)] == ["session.created"]
        lease = rt.controller.lease(sid)
        assert lease is not None and lease.fencing_token == initial_lease.fencing_token
        assert lease.state == "active"
    finally:
        release.set()
        thread.join(timeout=10)
    assert not thread.is_alive()
    status, body = result["delete"]
    assert status == 200 and sid in body.get("purged", []), body
    _assert_purged_clean(rt, sid)
