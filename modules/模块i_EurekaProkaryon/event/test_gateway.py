"""event 写通道网关契约测试（``/internal/*`` 冻结端点，随机端口 + 127.0.0.1）。

跑法：

    python -m pytest "<repo>/modules/模块i_EurekaProkaryon/event" -q

时间墙（代码级）：每用例 ≤30s（watchdog 向测试线程注入 ``WallTimeout``）；整轮 ≤120s。
隔离：每用例 ``tempfile.mkdtemp`` 独立 DB + 随机端口；``finally`` 停网关、关库、删目录。
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
import time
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
    COUNTERS_PATH,
    ENV_GATEWAY_WRITE_URL,
    ENV_WRITE_TOKEN,
    EVENT_QUERY_PATH,
    HEALTHZ_PATH,
    LEASE_ACQUIRE_PATH,
    LEASE_GET_PATH,
    LEASE_LIST_PATH,
    LEASE_RELEASE_PATH,
    LEASE_RENEW_PATH,
    PURGE_PATH,
    TERMINAL_PATH,
    WriteGateway,
)
from 模块i_EurekaProkaryon.event.port import (  # noqa: E402
    HttpEventWritePort,
    open_write_channel_port,
)
from 模块i_EurekaProkaryon.event.store import EventStore, EventStoreError  # noqa: E402

CASE_WALL_S = 30.0
ROUND_WALL_S = 120.0
TOKEN = "test-write-token"


# ---------------------------------------------------------------------------
# 代码级时间墙
# ---------------------------------------------------------------------------


class WallTimeout(BaseException):
    """越过代码级时间墙（BaseException：不被被测代码的 except Exception 吞掉）。"""


def _raise_in_thread(thread_id: int, exc_type: type) -> bool:
    setter = ctypes.pythonapi.PyThreadState_SetAsyncExc
    setter.argtypes = [ctypes.c_ulong, ctypes.py_object]
    setter.restype = ctypes.c_int
    result = setter(ctypes.c_ulong(thread_id), ctypes.py_object(exc_type))
    if result > 1:  # 不应发生；回滚以免误伤其他线程
        setter(ctypes.c_ulong(thread_id), ctypes.py_object(SystemExit))
        return False
    return result == 1


@contextlib.contextmanager
def time_wall(label: str, seconds: float = CASE_WALL_S):
    main_thread = threading.get_ident()
    fired = threading.Event()

    def _watch() -> None:
        if fired.wait(seconds):
            return
        _raise_in_thread(main_thread, WallTimeout)

    watchdog = threading.Thread(target=_watch, name=f"wall-{label}", daemon=True)
    started = time.monotonic()
    watchdog.start()
    try:
        yield
    finally:
        fired.set()
        watchdog.join(timeout=1.0)
        elapsed = time.monotonic() - started
        assert elapsed <= seconds, f"WALL[{label}] elapsed {elapsed:.2f}s > {seconds:.1f}s (stall/timeout)"


@pytest.fixture(scope="module", autouse=True)
def _round_wall():
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= ROUND_WALL_S, f"ROUND WALL exceeded: {elapsed:.2f}s > {ROUND_WALL_S:.1f}s"


# ---------------------------------------------------------------------------
# 夹具与 HTTP 客户端
# ---------------------------------------------------------------------------


@pytest.fixture()
def gateway():
    root = tempfile.mkdtemp(prefix="f701_gw_")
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


def _request(
    base_url: str,
    method: str,
    path: str,
    *,
    token: str | None = TOKEN,
    body: dict | None = None,
    timeout: float = 5.0,
) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(base_url + path, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json; charset=utf-8")
    if token is not None:
        request.add_header(AUTH_HEADER, token)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw else {}


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:20]


def _envelope(aggregate_id: str, token: int, **overrides) -> dict:
    envelope = {
        "event_id": _eid(),
        "aggregate_id": aggregate_id,
        "seq": None,
        "type": "message.created",
        "data": {"message_id": "msg_1"},
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
    }
    envelope.update(overrides)
    return envelope


def _acquire(gateway: WriteGateway, session_id: str, executor: str = "exec-a", shard: str = "shard-1"):
    return _request(
        gateway.write_url,
        "POST",
        LEASE_ACQUIRE_PATH,
        body={"session_id": session_id, "executor_id": executor, "shard_id": shard},
    )


# ---------------------------------------------------------------------------
# ① append 200
# ---------------------------------------------------------------------------


def test_append_200_and_query(gateway):
    with time_wall("append-200"):
        agg = _agg()
        status, lease = _acquire(gateway, agg)
        assert status == 200 and lease["fencing_token"] == 1

        envelope = _envelope(agg, lease["fencing_token"])
        status, body = _request(gateway.write_url, "POST", APPEND_PATH, body={"envelope": envelope})
        assert status == 200, body
        assert body == {
            "event_id": envelope["event_id"],
            "aggregate_id": agg,
            "seq": 0,
            "appended_at_ms": body["appended_at_ms"],
            "deduped": False,
        }

        status, query = _request(
            gateway.write_url,
            "GET",
            f"{EVENT_QUERY_PATH}?aggregate_id={agg}&after_seq=-1&limit=10",
        )
        assert status == 200
        assert query["next_seq"] == 0
        assert [item["event_id"] for item in query["events"]] == [envelope["event_id"]]
        assert query["events"][0]["seq"] == 0


def test_append_generates_event_id_when_omitted(gateway):
    with time_wall("append-generated-id"):
        agg = _agg()
        _, lease = _acquire(gateway, agg)
        envelope = _envelope(agg, lease["fencing_token"])
        envelope.pop("event_id")

        status, body = _request(gateway.write_url, "POST", APPEND_PATH, body={"envelope": envelope})
        assert status == 200, body
        assert body["event_id"].startswith("evt_")
        assert 24 <= len(body["event_id"]) <= 33


# ---------------------------------------------------------------------------
# ② 重复 event_id 409
# ---------------------------------------------------------------------------


def test_duplicate_event_id_409(gateway):
    with time_wall("dup-id"):
        agg = _agg()
        _, lease = _acquire(gateway, agg)
        envelope = _envelope(agg, lease["fencing_token"])
        path = "/internal/event/append"

        status, first = _request(gateway.write_url, "POST", path, body={"envelope": envelope})
        assert status == 200 and first["deduped"] is False

        status, replay = _request(gateway.write_url, "POST", path, body={"envelope": envelope})
        assert status == 200 and replay["deduped"] is True
        assert replay["seq"] == first["seq"] == 0

        changed = dict(envelope, data={"message_id": "msg_other"})
        status, conflict = _request(gateway.write_url, "POST", path, body={"envelope": changed})
        assert status == 409, conflict
        assert conflict["code"] == "EUREKA_EVENT_ID_CONFLICT"
        assert "data" in conflict["details"]["conflict_fields"]
        assert gateway.store.count_events(agg) == 1


# ---------------------------------------------------------------------------
# ③ terminal 二次 409
# ---------------------------------------------------------------------------


def test_terminal_twice_409(gateway):
    with time_wall("terminal-twice"):
        agg = _agg()
        _, lease = _acquire(gateway, agg)
        token = lease["fencing_token"]
        status, _ = _request(
            gateway.write_url, "POST", APPEND_PATH, body={"envelope": _envelope(agg, token)}
        )
        assert status == 200

        status, terminal = _request(
            gateway.write_url,
            "POST",
            TERMINAL_PATH,
            body={"aggregate_id": agg, "fencing_token": token, "data": {"reason": "completed"}},
        )
        assert status == 200, terminal
        assert terminal["seq"] == 1
        assert terminal["deduped"] is False
        stored = gateway.store.terminal_event(agg)
        assert stored["type"] == "session.terminal"
        assert stored["data"]["terminal_seq"] == 1

        status, second = _request(
            gateway.write_url,
            "POST",
            TERMINAL_PATH,
            body={"aggregate_id": agg, "fencing_token": token, "data": {"reason": "interrupted"}},
        )
        assert status == 409, second
        assert second["code"] == "EUREKA_SESSION_TERMINAL"
        assert second["details"]["aggregate_id"] == agg

        status, after = _request(
            gateway.write_url, "POST", APPEND_PATH, body={"envelope": _envelope(agg, token)}
        )
        assert status == 409
        assert after["code"] == "EUREKA_SESSION_TERMINAL"
        assert gateway.store.count_events(agg, type="session.terminal") == 1


# ---------------------------------------------------------------------------
# ④ acquire 冲突 409
# ---------------------------------------------------------------------------


def test_acquire_conflict_409(gateway):
    with time_wall("acquire-conflict"):
        agg = _agg()
        status, first = _acquire(gateway, agg, executor="exec-a", shard="shard-1")
        assert status == 200 and first["state"] == "active" and first["fencing_token"] == 1

        status, conflict = _acquire(gateway, agg, executor="exec-b", shard="shard-2")
        assert status == 409, conflict
        assert conflict["code"] == "EUREKA_LEASE_HELD"
        assert conflict["details"]["holder_executor_id"] == "exec-a"
        assert conflict["details"]["holder_shard_id"] == "shard-1"

        # holder 未变（未被抢锁）
        lease = gateway.leases.get_lease(agg)
        assert lease["fencing_token"] == 1 and lease["executor_id"] == "exec-a"


# ---------------------------------------------------------------------------
# ⑤ 旧 token renew 409
# ---------------------------------------------------------------------------


def test_renew_with_stale_token_409(gateway):
    with time_wall("renew-stale"):
        agg = _agg()
        _, lease = _acquire(gateway, agg)
        old_token = lease["fencing_token"]

        status, renewed = _request(
            gateway.write_url,
            "POST",
            LEASE_RENEW_PATH,
            body={
                "session_id": agg,
                "executor_id": "exec-a",
                "shard_id": "shard-1",
                "fencing_token": old_token,
            },
        )
        assert status == 200, renewed
        assert renewed["fencing_token"] == old_token + 1
        assert renewed["state"] == "active"

        status, stale = _request(
            gateway.write_url,
            "POST",
            LEASE_RENEW_PATH,
            body={
                "session_id": agg,
                "executor_id": "exec-a",
                "shard_id": "shard-1",
                "fencing_token": old_token,
            },
        )
        assert status == 409, stale
        assert stale["code"] == "EUREKA_FENCING_STALE"
        assert stale["details"]["expected_token"] == old_token
        assert stale["details"]["actual_token"] == old_token + 1

        status, rejected_append = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, old_token)},
        )
        assert status == 409 and rejected_append["code"] == "EUREKA_FENCING_STALE"
        assert gateway.store.count_events(agg) == 0

        status, accepted = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, renewed["fencing_token"])},
        )
        assert status == 200, accepted


# ---------------------------------------------------------------------------
# ⑥ release 后可重新 acquire 且 token 递增
# ---------------------------------------------------------------------------


def test_release_then_reacquire_increments_token(gateway):
    with time_wall("release-reacquire"):
        agg = _agg()
        _, lease = _acquire(gateway, agg, executor="exec-a", shard="shard-1")
        first_token = lease["fencing_token"]

        status, released = _request(
            gateway.write_url,
            "POST",
            LEASE_RELEASE_PATH,
            body={
                "session_id": agg,
                "executor_id": "exec-a",
                "shard_id": "shard-1",
                "fencing_token": first_token,
            },
        )
        assert status == 200, released
        assert released["state"] == "released"

        status, reacquired = _acquire(gateway, agg, executor="exec-b", shard="shard-2")
        assert status == 200, reacquired
        assert reacquired["fencing_token"] == first_token + 1
        assert reacquired["state"] == "active"

        status, accepted = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, reacquired["fencing_token"])},
        )
        assert status == 200, accepted

        # 旧 token（已 release）写入仍必须失败
        status, stale = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, first_token)},
        )
        assert status == 409 and stale["code"] == "EUREKA_FENCING_STALE"


# ---------------------------------------------------------------------------
# ⑦ counters 随 append 增长（真实来源）
# ---------------------------------------------------------------------------


def test_counters_grow_with_appends(gateway):
    with time_wall("counters"):
        before = gateway.counters()
        assert before["events_appended_total"] == 0
        assert before["terminal_total"] == 0
        assert before["rejected_total"] == 0
        assert before["queue_depth"] == 0

        agg = _agg()
        _, lease = _acquire(gateway, agg)
        token = lease["fencing_token"]
        for _ in range(2):
            status, _ = _request(
                gateway.write_url, "POST", APPEND_PATH, body={"envelope": _envelope(agg, token)}
            )
            assert status == 200

        after_two = gateway.counters()
        assert after_two["events_appended_total"] == before["events_appended_total"] + 2
        assert after_two["queue_depth"] == 0
        assert after_two["queue_depth_max"] >= 1
        assert after_two["rejected_total"] == 0

        status, conflict = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, token, seq=0)},
        )
        assert status == 409 and conflict["code"] == "EUREKA_SEQ_GAP"

        after_reject = gateway.counters()
        assert after_reject["events_appended_total"] == after_two["events_appended_total"]
        assert after_reject["rejected_total"] == after_two["rejected_total"] + 1

        status, terminal = _request(
            gateway.write_url,
            "POST",
            TERMINAL_PATH,
            body={"aggregate_id": agg, "fencing_token": token, "data": {"reason": "completed"}},
        )
        assert status == 200
        assert gateway.counters()["terminal_total"] == 1


# ---------------------------------------------------------------------------
# ⑦b queue_depth 语义 =「事件写平面在途写」；读请求不计数（idle-flap 根因修复）
# ---------------------------------------------------------------------------


def test_idle_counters_via_http_queue_depth_zero(gateway):
    """空闲且**经 HTTP** ``GET /internal/counters`` 读：``queue_depth == 0``。

    回归「读 counters 的请求自身计 depth」自诱导 bug：修复前 ``_serve`` 对**每个**
    请求 enter/exit，读请求把 depth 顶到 1 ⇒ 健康体经 HTTP 定读恒 ≥1（guardian 的
    ``lag>max 且 depth>0 ⇒ half_dead`` gate 因而恒成立、idle-flap 不收敛）。收窄后
    仅 append/terminal 在途计 depth，空闲读得 0。
    """
    with time_wall("idle-http-depth"):
        status, body = _request(gateway.write_url, "GET", COUNTERS_PATH)
        assert status == 200, body
        assert body["queue_depth"] == 0, (
            f"空闲经 HTTP 读 queue_depth 应为 0（读请求不得自计 depth），实际={body['queue_depth']!r}"
        )


class _BlockingStore:
    """仅拦 ``append``：进入后阻塞至放行，制造「在途写」窗口（其余委托真实 store）。"""

    def __init__(self, inner: EventStore):
        self._inner = inner
        self.entered = threading.Event()
        self.release = threading.Event()

    def append(self, envelope):
        self.entered.set()
        assert self.release.wait(timeout=10.0), "blocking store 未在时限内被放行"
        return self._inner.append(envelope)

    def __getattr__(self, name):
        return getattr(self._inner, name)


def test_inflight_append_counts_queue_depth(tmp_path):
    """在途 ``append`` 期间经 HTTP 读 ``queue_depth >= 1``；落定后空闲回到 0。

    证明收窄计数**未丢失**真实在途写：只有 append/terminal 在途才计入 depth。
    """
    with time_wall("inflight-depth"):
        inner = EventStore(os.path.join(str(tmp_path), "prokaryon.db"))
        store = _BlockingStore(inner)
        gw = WriteGateway(store=store, token=TOKEN, port=0)
        gw.start()
        try:
            agg = _agg()
            _, lease = _acquire(gw, agg)
            token = lease["fencing_token"]

            result: dict = {}

            def _do_append() -> None:
                status, payload = _request(
                    gw.write_url,
                    "POST",
                    APPEND_PATH,
                    body={"envelope": _envelope(agg, token)},
                )
                result["status"] = status
                result["payload"] = payload

            writer = threading.Thread(target=_do_append, daemon=True)
            writer.start()
            assert store.entered.wait(timeout=10.0), "append 未进入阻塞 store"

            status, body = _request(gw.write_url, "GET", COUNTERS_PATH)
            assert status == 200, body
            assert body["queue_depth"] >= 1, (
                f"在途 append 期间 queue_depth 应 ≥1（真实在途写必须计入），实际={body['queue_depth']!r}"
            )

            store.release.set()
            writer.join(timeout=10.0)
            assert not writer.is_alive(), "append 线程未在时限内收束"
            assert result.get("status") == 200, result

            status, idle = _request(gw.write_url, "GET", COUNTERS_PATH)
            assert status == 200 and idle["queue_depth"] == 0, idle
        finally:
            store.release.set()
            gw.stop()
            inner.close()


# ---------------------------------------------------------------------------
# ⑧ 401 无 token
# ---------------------------------------------------------------------------


def test_missing_or_invalid_token_401(gateway):
    with time_wall("auth-401"):
        agg = _agg()
        envelope = _envelope(agg, 1)

        status, body = _request(
            gateway.write_url, "POST", APPEND_PATH, token=None, body={"envelope": envelope}
        )
        assert status == 401, body
        assert body["code"] == "EUREKA_WRITE_TOKEN_INVALID"

        status, body = _request(
            gateway.write_url, "POST", APPEND_PATH, token="wrong", body={"envelope": envelope}
        )
        assert status == 401
        assert body["code"] == "EUREKA_WRITE_TOKEN_INVALID"

        status, body = _request(gateway.write_url, "GET", COUNTERS_PATH, token=None)
        assert status == 401
        assert gateway.counters()["rejected_total"] == 3
        assert gateway.store.count_events() == 0


# ---------------------------------------------------------------------------
# ⑨ healthz ok
# ---------------------------------------------------------------------------


def test_healthz_ok(gateway):
    with time_wall("healthz"):
        status, body = _request(gateway.write_url, "GET", HEALTHZ_PATH)
        assert status == 200, body
        assert body["ok"] is True
        assert body["db"] == "ok"
        # 旧 5 字段逐字保留（additive：不得删改）
        old_five = {
            "events_appended_total",
            "queue_depth",
            "queue_depth_max",
            "rejected_total",
            "terminal_total",
        }
        assert old_five <= set(body["counters"])
        # AR0-4 additive：gateway 侧 4 项真实来源
        new_four = {
            "events_appended_since_start",
            "lease_acquired_total",
            "lease_conflicts_total",
            "event_append_lag_ms",
        }
        assert new_four <= set(body["counters"])
        assert body["counters"]["event_append_lag_ms"] is None, "无 append 时必须为 null（不是 0）"


# ---------------------------------------------------------------------------
# 其他端点 + HTTP port 适配器
# ---------------------------------------------------------------------------


def test_reacquire_by_same_holder_rotates_token(gateway):
    """同 holder 再 acquire = 续租（token 单调 +1）；旧 token 立即失效。"""
    with time_wall("same-holder-reacquire"):
        agg = _agg()
        _, first = _acquire(gateway, agg, executor="exec-a", shard="shard-1")
        status, second = _acquire(gateway, agg, executor="exec-a", shard="shard-1")
        assert status == 200, second
        assert second["fencing_token"] == first["fencing_token"] + 1

        status, stale = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, first["fencing_token"])},
        )
        assert status == 409 and stale["code"] == "EUREKA_FENCING_STALE"

        status, accepted = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, second["fencing_token"])},
        )
        assert status == 200, accepted


def test_drain_state_blocks_writes_and_new_holders(gateway):
    """drain 语义（LeaseStore 级，非冻结端点）：draining 期间写被拒、他人不得抢锁。"""
    with time_wall("drain"):
        agg = _agg()
        _, lease = _acquire(gateway, agg, executor="exec-a", shard="shard-1")
        token = lease["fencing_token"]
        status, _ = _request(
            gateway.write_url, "POST", APPEND_PATH, body={"envelope": _envelope(agg, token)}
        )
        assert status == 200

        drained = gateway.leases.drain(agg, token)
        assert drained["state"] == "draining"

        status, blocked = _request(
            gateway.write_url, "POST", APPEND_PATH, body={"envelope": _envelope(agg, token)}
        )
        assert status == 409 and blocked["code"] == "EUREKA_FENCING_STALE"
        assert blocked["details"]["lease_state"] == "draining"

        status, held = _acquire(gateway, agg, executor="exec-b", shard="shard-2")
        assert status == 409 and held["code"] == "EUREKA_LEASE_HELD"

        released = gateway.leases.release(agg, "exec-a", "shard-1", token)
        assert released["state"] == "released"

        status, reacquired = _acquire(gateway, agg, executor="exec-b", shard="shard-2")
        assert status == 200
        assert reacquired["fencing_token"] == token + 1

        status, accepted = _request(
            gateway.write_url,
            "POST",
            APPEND_PATH,
            body={"envelope": _envelope(agg, reacquired["fencing_token"])},
        )
        assert status == 200, accepted


def test_lease_get_and_list(gateway):
    with time_wall("lease-get-list"):
        agg = _agg()
        status, body = _request(
            gateway.write_url, "GET", f"{LEASE_GET_PATH}?session_id={agg}"
        )
        assert status == 200 and body == {"lease": None}

        _acquire(gateway, agg)
        status, body = _request(gateway.write_url, "GET", f"{LEASE_GET_PATH}?session_id={agg}")
        assert status == 200
        assert body["lease"]["session_id"] == agg
        assert body["lease"]["fencing_token"] == 1
        assert body["lease"]["state"] == "active"

        status, body = _request(gateway.write_url, "GET", LEASE_LIST_PATH)
        assert status == 200
        assert [item["session_id"] for item in body["leases"]] == [agg]

        status, body = _request(gateway.write_url, "GET", f"{LEASE_GET_PATH}?session_id=ses_bad")
        assert status == 200 and body == {"lease": None}

        status, body = _request(gateway.write_url, "GET", LEASE_GET_PATH)
        assert status == 400 and body["code"] == "EUREKA_BAD_REQUEST"


def test_event_query_pagination(gateway):
    with time_wall("query-pagination"):
        agg = _agg()
        _, lease = _acquire(gateway, agg)
        token = lease["fencing_token"]
        for index in range(5):
            status, _ = _request(
                gateway.write_url,
                "POST",
                APPEND_PATH,
                body={"envelope": _envelope(agg, token, data={"i": index})},
            )
            assert status == 200

        status, page1 = _request(
            gateway.write_url, "GET", f"{EVENT_QUERY_PATH}?aggregate_id={agg}&after_seq=-1&limit=2"
        )
        assert status == 200
        assert [item["seq"] for item in page1["events"]] == [0, 1]
        assert page1["next_seq"] == 1

        status, page2 = _request(
            gateway.write_url, "GET", f"{EVENT_QUERY_PATH}?aggregate_id={agg}&after_seq=1&limit=2"
        )
        assert [item["seq"] for item in page2["events"]] == [2, 3]
        assert page2["next_seq"] == 3

        status, tail = _request(
            gateway.write_url, "GET", f"{EVENT_QUERY_PATH}?aggregate_id={agg}&after_seq=3"
        )
        assert [item["seq"] for item in tail["events"]] == [4]
        assert tail["next_seq"] == 4

        status, empty = _request(
            gateway.write_url, "GET", f"{EVENT_QUERY_PATH}?aggregate_id={agg}&after_seq=99"
        )
        assert empty == {"events": [], "next_seq": 99}


def test_http_write_channel_port_roundtrip(gateway):
    with time_wall("http-port"):
        port = open_write_channel_port(base_url=gateway.write_url, token=TOKEN)
        assert isinstance(port, HttpEventWritePort)
        agg = _agg()

        lease = port.acquire_lease(agg, "exec-http", "shard-9")
        assert lease.fencing_token == 1 and lease.state == "active"

        appended = port.append(_envelope(agg, lease.fencing_token))
        assert appended.seq == 0 and appended.deduped is False

        renewed = port.renew_lease(agg, "exec-http", "shard-9", lease.fencing_token)
        assert renewed.fencing_token == lease.fencing_token + 1

        with pytest.raises(EventStoreError) as stale:
            port.renew_lease(agg, "exec-http", "shard-9", lease.fencing_token)
        assert stale.value.code == "EUREKA_FENCING_STALE"

        terminal = port.terminal(agg, renewed.fencing_token, {"reason": "interrupted"})
        assert terminal.seq == 1

        with pytest.raises(EventStoreError) as second:
            port.terminal(agg, renewed.fencing_token, {"reason": "completed"})
        assert second.value.code == "EUREKA_SESSION_TERMINAL"

        released = port.release_lease(agg, "exec-http", "shard-9", renewed.fencing_token)
        assert released.state == "released"


def test_open_port_uses_env_and_fails_closed(gateway, monkeypatch):
    with time_wall("port-env"):
        monkeypatch.delenv(ENV_GATEWAY_WRITE_URL, raising=False)
        monkeypatch.delenv(ENV_WRITE_TOKEN, raising=False)
        with pytest.raises(RuntimeError):
            open_write_channel_port()

        monkeypatch.setenv(ENV_GATEWAY_WRITE_URL, gateway.write_url)
        with pytest.raises(RuntimeError):
            open_write_channel_port()

        monkeypatch.setenv(ENV_WRITE_TOKEN, TOKEN)
        port = open_write_channel_port()
        agg = _agg()
        lease = port.acquire_lease(agg, "exec-env", "shard-1")
        assert lease.fencing_token == 1


def test_gateway_refuses_start_without_token():
    with time_wall("no-token-start"):
        root = tempfile.mkdtemp(prefix="f701_gw_notoken_")
        store = EventStore(os.path.join(root, "prokaryon.db"))
        try:
            with pytest.raises(RuntimeError):
                WriteGateway(store=store, token="", port=0)
        finally:
            store.close()
            shutil.rmtree(root, ignore_errors=True)
# ---------------------------------------------------------------------------
# K4：/internal/event/purge（整会话物理硬删写通道；人类裁决 2026-12-14）
# ---------------------------------------------------------------------------


def test_internal_event_purge_200_idempotent_and_401(gateway):
    with time_wall("internal-purge"):
        agg = _agg()
        status, lease = _acquire(gateway, agg)
        assert status == 200
        envelope = _envelope(agg, lease["fencing_token"], type="session.created")
        status, _body = _request(
            gateway.write_url, "POST", APPEND_PATH, body={"envelope": envelope})
        assert status == 200

        status, body = _request(
            gateway.write_url, "POST", PURGE_PATH, body={"aggregate_id": agg})
        assert status == 200, body
        assert body == {"aggregate_id": agg, "removed_events": 1, "already_absent": False}

        # 幂等：再次 purge → already_absent/200（桥侧视为成功）。
        status, body = _request(
            gateway.write_url, "POST", PURGE_PATH, body={"aggregate_id": agg})
        assert status == 200 and body["removed_events"] == 0
        assert body["already_absent"] is True

        # 无 token → 401（复用闭集错误码，不新增）。
        status, body = _request(
            gateway.write_url, "POST", PURGE_PATH, token=None,
            body={"aggregate_id": agg})
        assert status == 401 and body["code"] == "EUREKA_WRITE_TOKEN_INVALID"
