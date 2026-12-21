"""核读面按类型索引读端点（store + gateway，W1 读面 O(1)）。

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

_MODULES_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.event.gateway import (  # noqa: E402
    APPEND_PATH,
    AUTH_HEADER,
    EVENT_BY_TYPE_PATH,
    EVENT_GET_PATH,
    EVENT_HEAD_PATH,
    EVENT_LATEST_PATH,
    HEALTHZ_PATH,
    LEASE_ACQUIRE_PATH,
    WriteGateway,
)
from 模块i_EurekaProkaryon.event.lease import LeaseStore  # noqa: E402
from 模块i_EurekaProkaryon.event.store import (  # noqa: E402
    EventStore,
    EventStoreError,
    new_event_id,
)

TOKEN = "test-read-token"


def _envelope(agg: str, token: int, event_type: str, data: dict | None = None) -> dict:
    return {
        "event_id": new_event_id(),
        "aggregate_id": agg,
        "seq": None,
        "type": event_type,
        "data": {} if data is None else data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
    }


def _seed_store(tmp_path) -> tuple[EventStore, str, dict]:
    store = EventStore(str(tmp_path / "truth.db"))
    agg = "ses_" + uuid.uuid4().hex[:20]
    token = int(LeaseStore(store).acquire(agg, "exec-a", "shard-1")["fencing_token"])
    events = {}
    specs = [
        ("message.user", {"text": "u0"}),
        ("session.agent.bound", {"agent": "a1"}),
        ("message.user", {"text": "u1"}),
        ("session.agent.bound", {"agent": "a2"}),
        ("session.model.selected", {"model": "m1"}),
    ]
    for event_type, data in specs:
        stored = store.append(_envelope(agg, token, event_type, data))
        events[event_type] = events.get(event_type, []) + [stored]
    return store, agg, events


# --------------------------------------------------------------------------- store


def test_store_latest_by_types_head_read_types(tmp_path):
    store, agg, events = _seed_store(tmp_path)
    try:
        latest = store.latest_by_types(
            agg, ["message.user", "session.agent.bound", "message.user"]
        )
        assert [e["seq"] for e in latest] == [2, 3]
        assert [e["data"] for e in latest] == [{"text": "u1"}, {"agent": "a2"}]

        head = store.head(agg)
        assert head is not None and head["seq"] == 4
        assert head["type"] == "session.model.selected"
        assert store.head("ses_" + "0" * 24) is None

        rows = store.read_types(
            agg, ["session.agent.bound", "session.model.selected"], after_seq=-1, limit=10
        )
        assert [r["seq"] for r in rows] == [1, 3, 4]
        assert [r["seq"] for r in store.read_types(
            agg, ["session.agent.bound"], after_seq=1, limit=10
        )] == [3]
        assert [r["seq"] for r in store.read_types(
            agg, ["session.agent.bound"], after_seq=-1, limit=1
        )] == [1]

        found = store.get_event(events["message.user"][0]["event_id"])
        assert found is not None and found["seq"] == 0
        assert store.get_event("evt_" + "0" * 20) is None
    finally:
        store.close()


def test_store_read_types_validates_args(tmp_path):
    store, agg, _ = _seed_store(tmp_path)
    try:
        with pytest.raises(EventStoreError) as exc:
            store.read_types(agg, [], after_seq=-1, limit=10)
        assert exc.value.code == "EUREKA_BAD_REQUEST"

        for bad_limit in (0, -1, 5001, True, "10"):
            with pytest.raises(EventStoreError) as exc:
                store.read_types(agg, ["message.user"], limit=bad_limit)  # type: ignore[arg-type]
            assert exc.value.code == "EUREKA_BAD_REQUEST"

        with pytest.raises(EventStoreError) as exc:
            store.read_types(agg, ["message.user"], after_seq=-2)
        assert exc.value.code == "EUREKA_BAD_REQUEST"
    finally:
        store.close()


# ------------------------------------------------------------------------- gateway


@pytest.fixture()
def gateway():
    root = tempfile.mkdtemp(prefix="f701_read_")
    store = EventStore(os.path.join(root, "prokaryon.db"))
    instance = WriteGateway(store=store, token=TOKEN, port=0)
    instance.start()
    try:
        yield instance
    finally:
        try:
            instance.stop()
        finally:
            try:
                store.close()
            finally:
                shutil.rmtree(root, ignore_errors=True)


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


def _seed_gateway(gateway: WriteGateway) -> tuple[str, list[dict]]:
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
    ]:
        status, body = _request(
            gateway.write_url, "POST", APPEND_PATH,
            body={"envelope": _envelope(agg, token, event_type, data)},
        )
        assert status == 200, body
        rows.append(body)
    return agg, rows


def test_gateway_new_read_endpoints(gateway):
    agg, rows = _seed_gateway(gateway)

    status, latest = _request(
        gateway.write_url, "GET",
        f"{EVENT_LATEST_PATH}?aggregate_id={agg}&types=message.user,session.agent.bound,message.user",
    )
    assert status == 200, latest
    assert [e["seq"] for e in latest["events"]] == [1, 2]
    assert latest["events"][0]["type"] == "session.agent.bound"
    assert latest["events"][1]["data"] == {"text": "u1"}

    status, head = _request(gateway.write_url, "GET", f"{EVENT_HEAD_PATH}?aggregate_id={agg}")
    assert status == 200, head
    assert head["event"]["seq"] == 2
    assert head["event"]["type"] == "message.user"

    missing = "ses_" + "0" * 24
    status, empty_head = _request(gateway.write_url, "GET", f"{EVENT_HEAD_PATH}?aggregate_id={missing}")
    assert status == 200 and empty_head == {"event": None}

    status, by_type = _request(
        gateway.write_url, "GET",
        f"{EVENT_BY_TYPE_PATH}?aggregate_id={agg}&types=message.user&after_seq=-1&limit=1",
    )
    assert status == 200, by_type
    assert [e["seq"] for e in by_type["events"]] == [0]
    assert by_type["next_seq"] == 0

    status, by_type2 = _request(
        gateway.write_url, "GET",
        f"{EVENT_BY_TYPE_PATH}?aggregate_id={agg}&types=message.user&after_seq=0&limit=10",
    )
    assert status == 200, by_type2
    assert [e["seq"] for e in by_type2["events"]] == [2]
    assert by_type2["next_seq"] == 2

    status, by_type_empty = _request(
        gateway.write_url, "GET",
        f"{EVENT_BY_TYPE_PATH}?aggregate_id={agg}&types=session.unknown&after_seq=5&limit=10",
    )
    assert status == 200 and by_type_empty == {"events": [], "next_seq": 5}

    status, got = _request(
        gateway.write_url, "GET", f"{EVENT_GET_PATH}?event_id={rows[0]['event_id']}"
    )
    assert status == 200, got
    assert got["event"]["event_id"] == rows[0]["event_id"]
    assert got["event"]["seq"] == 0

    status, none_got = _request(
        gateway.write_url, "GET", f"{EVENT_GET_PATH}?event_id=evt_{'0' * 20}"
    )
    assert status == 200 and none_got == {"event": None}


def test_gateway_new_read_endpoints_bad_request(gateway):
    agg, _ = _seed_gateway(gateway)
    for path in (
        f"{EVENT_LATEST_PATH}?aggregate_id={agg}",
        f"{EVENT_LATEST_PATH}?aggregate_id={agg}&types=,,,",
        f"{EVENT_LATEST_PATH}?types=message.user",
        f"{EVENT_HEAD_PATH}?",
        f"{EVENT_BY_TYPE_PATH}?aggregate_id={agg}&types=message.user&limit=5001",
        f"{EVENT_GET_PATH}?",
    ):
        status, body = _request(gateway.write_url, "GET", path)
        assert status == 400, (path, status, body)
        assert body["code"] == "EUREKA_BAD_REQUEST"

    status, health = _request(gateway.write_url, "GET", HEALTHZ_PATH)
    assert status == 200 and health["ok"] is True
