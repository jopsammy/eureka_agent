"""事件端口快速读面（GatewayEventPort O(1) 语义 + FakeEventPort + 默认分页回退）。

仅进程内：临时 sqlite + 随机端口 gateway；不启动 server/shard/桥。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import uuid

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, _MODULE_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.gateway import (  # noqa: E402
    APPEND_PATH,
    AUTH_HEADER,
    LEASE_ACQUIRE_PATH,
    WriteGateway,
)
from 模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from event_port import EventPort, GatewayEventPort  # noqa: E402
from errors import ExecutionError  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402

TOKEN = "test-port-token"


def _request(base_url: str, method: str, path: str, *, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(base_url + path, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json; charset=utf-8")
    request.add_header(AUTH_HEADER, TOKEN)
    try:
        with urllib.request.urlopen(request, timeout=5.0) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw else {}


@pytest.fixture()
def gateway_and_port():
    root = tempfile.mkdtemp(prefix="f701_port_")
    store = EventStore(os.path.join(root, "prokaryon.db"))
    gateway = WriteGateway(store=store, token=TOKEN, port=0)
    gateway.start()
    port = GatewayEventPort(client=object(), base_url=gateway.write_url, token=TOKEN)
    try:
        yield gateway, port, store
    finally:
        try:
            port.close()
        finally:
            try:
                gateway.stop()
            finally:
                try:
                    store.close()
                finally:
                    shutil.rmtree(root, ignore_errors=True)


def _seed(gateway: WriteGateway, store: EventStore) -> tuple[str, list[dict]]:
    agg = "ses_" + uuid.uuid4().hex[:20]
    status, lease = _request(
        gateway.write_url, "POST", LEASE_ACQUIRE_PATH,
        body={"session_id": agg, "executor_id": "exec-a", "shard_id": "shard-1"},
    )
    assert status == 200, lease
    token = int(lease["fencing_token"])
    rows = []
    for event_type, data in [
        ("message.user", {"text": "u0"}),
        ("session.agent.bound", {"agent": "a1"}),
        ("message.user", {"text": "u1"}),
        ("session.agent.bound", {"agent": "a2"}),
    ]:
        status, body = _request(
            gateway.write_url, "POST", APPEND_PATH,
            body={"envelope": {
                "event_id": "evt_" + uuid.uuid4().hex[:20],
                "aggregate_id": agg,
                "seq": None,
                "type": event_type,
                "data": data,
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": token,
                "schema_version": 1,
            }},
        )
        assert status == 200, body
        rows.append(body)
    return agg, rows


# ------------------------------------------------------------ GatewayEventPort


def test_gateway_port_new_reads_use_dedicated_endpoints(gateway_and_port):
    gateway, port, _ = gateway_and_port
    agg, _ = _seed(gateway, None)

    calls: list[tuple[str, dict]] = []
    original_get = port._get

    def spy(path: str, query: dict) -> dict:
        calls.append((path, dict(query)))
        return original_get(path, query)

    port._get = spy  # type: ignore[method-assign]

    latest = port.latest_events_by_type(
        session_id=agg, types=["message.user", "session.agent.bound"]
    )
    assert [e["seq"] for e in latest] == [2, 3]
    assert calls[-1][0] == "/internal/event/latest"
    assert calls[-1][1] == {"aggregate_id": agg, "types": "message.user,session.agent.bound"}

    assert port.latest_events_by_type(session_id=agg, types=[]) == []
    assert calls[-1][0] == "/internal/event/latest" and calls[-1][1]["types"] == "message.user,session.agent.bound"

    head = port.latest_event(session_id=agg)
    assert head is not None and head["seq"] == 3
    assert calls[-1][0] == "/internal/event/head"

    filtered = port.fetch_events_by_type(
        session_id=agg, types=["message.user"], after_seq=0, limit=10
    )
    assert [e["seq"] for e in filtered] == [2]
    assert calls[-1][0] == "/internal/event/by-type"
    assert calls[-1][1]["after_seq"] == 0 and calls[-1][1]["limit"] == 10

    some_id = head["event_id"] if "event_id" in head else head.get("event_id")
    got = port.get_event(event_id=some_id)
    assert got is not None and got["event_id"] == some_id
    assert calls[-1][0] == "/internal/event/get"

    assert port.get_event(event_id="evt_" + "0" * 20) is None
    stats = port.read_stats()
    assert stats["read_calls_total"] >= 5
    assert stats["read_rows_total"] >= 1


def test_gateway_port_after_event_id_uses_get_not_full_scan(gateway_and_port):
    gateway, port, _ = gateway_and_port
    agg, rows = _seed(gateway, None)

    calls: list[tuple[str, dict]] = []
    original_get = port._get

    def spy(path: str, query: dict) -> dict:
        calls.append((path, dict(query)))
        return original_get(path, query)

    port._get = spy  # type: ignore[method-assign]

    after_id = rows[1]["event_id"]
    out = port.fetch_events(session_id=agg, after_event_id=after_id, limit=200)
    assert [e["seq"] for e in out] == [2, 3]
    assert calls[0][0] == "/internal/event/get"
    assert calls[0][1] == {"event_id": after_id}
    query_calls = [c for c in calls if c[0] == "/internal/event/query"]
    assert len(query_calls) == 1
    assert query_calls[0][1]["after_seq"] == 1
    assert all(int(c[1].get("limit", 0)) <= 200 for c in calls if "limit" in c[1])


def test_gateway_port_after_event_id_foreign_or_missing_raises(gateway_and_port):
    gateway, port, _ = gateway_and_port
    agg, rows = _seed(gateway, None)
    other = "ses_" + "0" * 24

    with pytest.raises(ExecutionError) as exc:
        port.fetch_events(session_id=other, after_event_id=rows[0]["event_id"])
    assert exc.value.code == "EUREKA_BAD_REQUEST"

    with pytest.raises(ExecutionError) as exc:
        port.fetch_events(session_id=agg, after_event_id="evt_" + "0" * 20)
    assert exc.value.code == "EUREKA_BAD_REQUEST"


# ------------------------------------------------------------------ FakeEventPort


def test_fake_event_port_fast_reads():
    port = FakeEventPort()
    agg = "ses_" + uuid.uuid4().hex[:20]
    port.acquire(session_id=agg, executor_id="exec", shard_id="shard-1", ttl_ms=60000)
    token = port.get_lease(agg).fencing_token
    from event_port import Envelope

    for event_type, data in [
        ("message.user", {"text": "u0"}),
        ("session.agent.bound", {"agent": "a1"}),
        ("message.user", {"text": "u1"}),
    ]:
        port.append(Envelope(aggregate_id=agg, type=event_type, data=data, fencing_token=token))

    latest = port.latest_events_by_type(
        session_id=agg, types=["message.user", "session.agent.bound"]
    )
    assert [e["seq"] for e in latest] == [1, 2]
    assert all("_payload_key" not in e for e in latest)

    head = port.latest_event(session_id=agg)
    assert head is not None and head["seq"] == 2 and head["type"] == "message.user"

    filtered = port.fetch_events_by_type(
        session_id=agg, types=["message.user"], after_seq=0, limit=10
    )
    assert [e["seq"] for e in filtered] == [2]

    got = port.get_event(event_id=head["event_id"])
    assert got is not None and got["seq"] == 2
    assert "_payload_key" not in got
    assert port.get_event(event_id="evt_" + "0" * 20) is None

    stats = port.read_stats()
    assert stats["read_calls_total"] >= 4
    assert stats["read_rows_total"] >= 3


# ---------------------------------------------------- EventPort 默认分页回退


class _LegacyFake(EventPort):
    """只实现 fetch_events 的旧测试双；记录每次调用的 limit 以验证 ≤200 分页回退。"""

    def __init__(self, events: list[dict]) -> None:
        self._events = list(events)
        self.limits: list[int] = []

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        self.limits.append(int(limit))
        rows = sorted(self._events, key=lambda r: int(r["seq"]))
        if session_id is not None:
            rows = [r for r in rows if r["aggregate_id"] == session_id]
        rows = [r for r in rows if int(r["seq"]) > int(after_seq)]
        return rows[: int(limit)]


def _legacy_events(agg: str, count: int) -> list[dict]:
    types = ["message.user", "session.agent.bound", "part.updated"]
    return [
        {
            "event_id": "evt_" + f"{i:020d}",
            "aggregate_id": agg,
            "seq": i,
            "type": types[i % len(types)],
            "data": {"i": i},
        }
        for i in range(count)
    ]


def test_event_port_default_fallback_paginates_with_limit_le_200():
    agg = "ses_" + "a" * 24
    legacy = _LegacyFake(_legacy_events(agg, 450))

    latest = legacy.latest_events_by_type(
        session_id=agg, types=["message.user", "session.agent.bound"]
    )
    # seq 447 (message.user, 447%3=0) 与 seq 448 (session.agent.bound, 448%3=1) 为各自最新。
    assert [e["seq"] for e in latest] == [447, 448]
    assert legacy.limits and all(limit <= 200 for limit in legacy.limits)
    assert max(legacy.limits) == 200

    head = legacy.latest_event(session_id=agg)
    assert head is not None and head["seq"] == 449
    assert all(limit <= 200 for limit in legacy.limits)

    filtered = legacy.fetch_events_by_type(
        session_id=agg, types=["session.agent.bound"], after_seq=445, limit=2
    )
    assert [e["seq"] for e in filtered] == [448]
    assert all(limit <= 200 for limit in legacy.limits)

    assert legacy.latest_events_by_type(session_id=agg, types=[]) == []

    with pytest.raises(NotImplementedError):
        legacy.get_event(event_id="evt_" + "0" * 20)
    assert legacy.read_stats() == {}

    # 默认分页最多 25 页（25*200=5000 行）；超过不越界扫全史。
    big = _LegacyFake(_legacy_events(agg, 5200))
    assert len(big._collect_events_bounded(session_id=agg)) == 5000
    assert all(limit <= 200 for limit in big.limits)
