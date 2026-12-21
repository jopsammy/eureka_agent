"""TX-4A：durable V2 终止受理路由（`POST /session/{id}/terminate`）测试。

覆盖：
- 控制面存储 durable（跨进程重开可读）+ 幂等回放 / 同键异载荷冲突；
- router `terminate`：node 受理 202 + transaction_id；回放 200；`/state` additive 字段；
- 非 node / 未支持字段显式 `TX_INVALID_SCOPE`（不静默窄化、不创建事务）；
- 已终止 → `TX_CONFLICT_TERMINAL_CONFIRMED`（带只读 ref）；
- HTTP 层：router 有 terminate → 透传；分片服务无 terminate → 501 fail-closed。

不依赖 dev / 真实核 / 桥；不 spawn 分片（纯进程内）。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    TerminalTxnControlStore,
    TxnError,
    validate_request_fields,
)
from http_api import ExecutionApp, make_server  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

SID = "ses_tx4a_00000000000000000001"
REQ_ID = "req_tx4a_0000000000001"
T0 = "2026-11-16T10:00:00.000Z"
NODE_SCOPE = {"kind": "node"}
NODE_CASCADE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}


def _body(**overrides) -> dict:
    body = {
        "schema_version": "1.0.0",
        "request_id": REQ_ID,
        "session_id": SID,
        "scope": dict(NODE_SCOPE),
        "cascade": dict(NODE_CASCADE),
        "reason": "user_cancel",
        "requested_at": T0,
        "requester": {"kind": "user", "actor_id": "u1"},
    }
    body.update(overrides)
    return body


class StubPort:
    """只读事件面桩（terminal probe 用）。"""

    def __init__(self, events: list[dict] | None = None) -> None:
        self.events = list(events or [])
        self.calls = 0

    def fetch_events(self, **kwargs):  # noqa: ANN003
        self.calls += 1
        return list(self.events)


TERMINAL_EVENT = {
    "event_id": "evt_tx4a_terminal_0001",
    "aggregate_id": SID,
    "seq": 4,
    "type": "session.terminal",
    "data": {"terminal_id": "term_tx4a_0000000001", "reason": "interrupted"},
    "appended_at_ms": 1760000000100,
}


def _router(events: list[dict] | None = None) -> tuple[RouterService, StubPort, str]:
    tmpdir = tempfile.mkdtemp(prefix="f701_tx4a_")
    db_path = os.path.join(tmpdir, "terminal_txn.db")
    port = StubPort(events)
    router = RouterService(
        pool=None,
        port=port,
        config=SimpleNamespace(instance_id="tx4a", instance_offset=0, port=0),
        controller=None,
    )
    router._terminal_txn_path = db_path
    router._meta[SID] = SessionMeta(
        session_id=SID, agent="eureka", model={"provider": "p", "model_id": "m"},
        created_at_ms=0, shard_id="shard_1",
    )
    return router, port, db_path


def _close(router: RouterService) -> None:
    store = router._terminal_txn
    if store is not None:
        store.close()


# ---------------------------------------------------------------- control store


def test_control_store_durable_and_idempotent():
    tmpdir = tempfile.mkdtemp(prefix="f701_tx4a_store_")
    db_path = os.path.join(tmpdir, "terminal_txn.db")
    store = TerminalTxnControlStore(db_path)
    try:
        first = store.request(
            session_id=SID, request_id=REQ_ID, scope=NODE_SCOPE, cascade=NODE_CASCADE
        )
        assert first["code"] == "TX_ACCEPTED"
        assert first["durable"] is True
        assert first["state"] == "accepted"
        assert len(first["transaction_id"]) >= 8
        assert first["accepted_at"]

        replay = store.request(
            session_id=SID, request_id=REQ_ID, scope=NODE_SCOPE, cascade=NODE_CASCADE
        )
        assert replay["code"] == "TX_IDEMPOTENT_REPLAY"
        assert replay["transaction_id"] == first["transaction_id"]

        with pytest.raises(TxnError) as mismatch:
            store.request(
                session_id=SID,
                request_id=REQ_ID,
                scope=NODE_SCOPE,
                cascade=dict(NODE_CASCADE, ordering="children_first"),
            )
        assert mismatch.value.code == "TX_IDEMPOTENCY_MISMATCH"
    finally:
        store.close()

    # durable：重开同一文件仍能读到 accepted 事务（不是内存状态）。
    reopened = TerminalTxnControlStore(db_path)
    try:
        latest = reopened.latest_for_session(SID)
        assert latest is not None
        assert latest["idempotency_key"] == REQ_ID
        assert latest["state"] == "accepted"
    finally:
        reopened.close()


def test_validate_request_fields_shared_contract():
    validate_request_fields(SID, REQ_ID, NODE_SCOPE, NODE_CASCADE, None)

    with pytest.raises(TxnError) as subtree:
        validate_request_fields(
            SID,
            REQ_ID,
            {"kind": "subtree", "root_id": SID},
            dict(NODE_CASCADE, policy="all_in_scope", ordering="independent"),
            None,
        )
    assert subtree.value.code == "TX_INVALID_SCOPE"

    with pytest.raises(TxnError) as deadline:
        validate_request_fields(SID, REQ_ID, NODE_SCOPE, NODE_CASCADE, 600001)
    assert deadline.value.code == "TX_INVALID_SCOPE"


# ---------------------------------------------------------------------- router


def test_router_accepts_node_and_surfaces_state_fields():
    router, _port, db_path = _router()
    try:
        status, payload = router.terminate(SID, _body())
        assert status == 202
        assert payload["code"] == "TX_ACCEPTED"
        assert payload["state"] == "accepted"
        assert payload["terminal_ref"] is None
        assert payload["durable"] is True
        txn_id = payload["transaction_id"]
        assert len(txn_id) >= 8

        frame = router._meta[SID].frame()
        assert frame["terminal_transaction_id"] == txn_id
        assert frame["terminal_accepted_at"] == payload["accepted_at"]
        assert frame["state"] != "terminal", "受理不得被投影为终止"

        replay_status, replay = router.terminate(SID, _body())
        assert replay_status == 200
        assert replay["code"] == "TX_IDEMPOTENT_REPLAY"
        assert replay["transaction_id"] == txn_id
    finally:
        _close(router)

    # durable：新 store 直接读同一个 DB 文件。
    reopened = TerminalTxnControlStore(db_path)
    try:
        assert reopened.latest_for_session(SID)["state"] == "accepted"
    finally:
        reopened.close()


def test_router_accepts_non_node_scope_and_expected_semantics():
    """W15 接线：subtree/set 受理（受理面）。

    W16（TX4-EXEC，契约 §17.2 第 6 条）连带变更：`expected_*` 不再本地 400，而是
    accept 时比对 `meta.fencing_token` / `meta.seq`：不匹配 → `TX_FENCED` /
    `TX_CONFLICT_SCOPE`；匹配则受理。这是契约变更的必然连带，不是放宽断言。
    """
    router, _port, _db = _router()
    try:
        for index, scope in enumerate(
            ({"kind": "subtree", "root_id": SID}, {"kind": "set", "ids": [SID]})
        ):
            status, payload = router.terminate(
                SID, _body(scope=scope, request_id=f"{REQ_ID}_n{index}")
            )
            assert status == 202
            assert payload["code"] == "TX_ACCEPTED"
            assert payload["resolved_targets"] == [SID]
            assert payload["targets_total"] == 1
        open_ids = {row["request_id"] for row in router._txn_store().list_open()}
        assert open_ids == {f"{REQ_ID}_n0", f"{REQ_ID}_n1"}
    finally:
        _close(router)

    # expected_* 语义：不匹配显式拒绝（不产生半截事务）；匹配则受理。
    router2, _port2, _db2 = _router()
    try:
        router2._meta[SID].fencing_token = 5
        router2._meta[SID].seq = 7
        fence_status, fence = router2.terminate(
            SID, _body(**{"expected_fencing_token": 4})
        )
        assert fence_status == 409
        assert fence["code"] == "TX_FENCED"
        seq_status, seq = router2.terminate(
            SID, _body(**{"expected_state_seq": 6})
        )
        assert seq_status == 409
        assert seq["code"] == "TX_CONFLICT_SCOPE"
        assert seq["conflict_scope"] == "state_seq"
        assert router2._txn_store().list_open() == []
        ok_status, ok = router2.terminate(
            SID,
            _body(**{"expected_fencing_token": 5, "expected_state_seq": 7}),
        )
        assert ok_status == 202
        assert ok["code"] == "TX_ACCEPTED"
    finally:
        _close(router2)


def test_router_accepts_deadline_and_rejects_bad_schema():
    router, _port, _db = _router()
    try:
        status, payload = router.terminate(SID, _body(deadline_ms=30000))
        assert status == 202
        assert payload["deadline_at"]
        bad_status, bad = router.terminate(SID, _body(schema_version="2.0.0"))
        assert bad_status == 415
        assert bad["code"] == "TX_SCHEMA_UNSUPPORTED"
    finally:
        _close(router)


def test_router_conflict_when_terminal_already_confirmed():
    router, port, _db = _router(events=[TERMINAL_EVENT])
    try:
        status, payload = router.terminate(SID, _body())
        assert status == 409
        assert payload["code"] == "TX_CONFLICT_TERMINAL_CONFIRMED"
        assert payload["terminal_ref"]["terminal_event_id"] == TERMINAL_EVENT["event_id"]
        assert payload["terminal_ref"]["terminal_id"] == TERMINAL_EVENT["data"]["terminal_id"]
        assert port.calls >= 1, "冲突判定必须实际读取终止事实（器械自检）"
    finally:
        _close(router)


# ------------------------------------------------------------------------ HTTP


class _StubService:
    def __init__(self, result: tuple[int, dict]) -> None:
        self.result = result
        self.calls: list[tuple[str, dict]] = []
        self.rejected = 0

    def terminate(self, session_id: str, body: dict) -> tuple[int, dict]:
        self.calls.append((session_id, body))
        return self.result

    def note_rejection(self) -> None:
        self.rejected += 1

    def shutdown(self) -> None:
        return None


class _NoTerminateService:
    def __init__(self) -> None:
        self.rejected = 0

    def note_rejection(self) -> None:
        self.rejected += 1

    def shutdown(self) -> None:
        return None


def _request(host: str, port: int, method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://{host}:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8") or "{}")


def _serve(service) -> tuple[SimpleNamespace, threading.Thread]:
    app = ExecutionApp(service=service, config=None)
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02},
                              daemon=True)
    thread.start()
    rt = SimpleNamespace(host=server.server_address[0], port=int(server.server_address[1]),
                         app=app, server=server, thread=thread)
    return rt, thread


def test_http_terminate_passthrough():
    service = _StubService((202, {"code": "TX_ACCEPTED", "transaction_id": "txn_tx4a_00000001"}))
    rt, thread = _serve(service)
    try:
        body = _body()
        status, payload = _request(rt.host, rt.port, "POST", f"/session/{SID}/terminate", body)
        assert status == 202
        assert payload["code"] == "TX_ACCEPTED"
        assert service.calls and service.calls[0][0] == SID
        assert service.calls[0][1]["request_id"] == REQ_ID
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        thread.join(timeout=5)


def test_http_terminate_missing_capability_is_501():
    service = _NoTerminateService()
    rt, thread = _serve(service)
    try:
        status, payload = _request(rt.host, rt.port, "POST", f"/session/{SID}/terminate", _body())
        assert status == 501
        assert payload["code"] == "EUREKA_CAPABILITY_MISSING"
        assert service.rejected == 1
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        thread.join(timeout=5)


def main() -> int:
    """F40 唯一入口可执行形态（脚本直跑）。"""
    return pytest.main([os.path.abspath(__file__), "-q"])


if __name__ == "__main__":
    raise SystemExit(main())
