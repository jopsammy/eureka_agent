"""AR0-4 · ``/healthz.counters`` 6 项真实来源计数器（additive）活测。

覆盖：
1. 起真实 gateway + exec router + 真进程 shard（legacy 模型 = 零费用）→ 6 键存在且类型正确；
2. 3 次 append → ``events_appended_since_start`` 增长；1 次 interrupt → ``interrupts_total``；
   并发 acquire 冲突 → ``lease_conflicts_total``；``/aep/drain`` 交接 → ``migrations_total``；
   append 后 ``event_append_lag_ms`` 为 int 且 ≥0；
3. 空闲 1s 后 ``event_append_lag_ms`` 增大（真实墙钟）；
4. 反例：旧 5 字段仍在、与 gateway 读数逐字一致；无 append 的新实例 ``event_append_lag_ms`` 为 null；
5. 回归：本文件与 session/aep/event/readmodel/compat 全绿（由外层 pytest 保证）。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤180s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from e2e_harness import (  # noqa: E402
    http as e2e_http,
    start_exec,
    start_gateway,
    stop_exec,
    temp_db,
    wait as e2e_wait,
)
from ids import new_session_id  # noqa: E402

TOKEN_HEADER = "x-prokaryon-write-token"

OLD_FIVE = (
    "events_appended_total",
    "queue_depth",
    "queue_depth_max",
    "rejected_total",
    "terminal_total",
)
NEW_FOUR_GATEWAY = (
    "events_appended_since_start",
    "lease_acquired_total",
    "lease_conflicts_total",
    "event_append_lag_ms",
)
NEW_SIX = NEW_FOUR_GATEWAY + ("interrupts_total", "migrations_total")


# ---------------------------------------------------------------------------
# 夹具 / 工具
# ---------------------------------------------------------------------------


@pytest.fixture
def stack_factory(tmp_path):
    created: list[tuple[object, dict, str]] = []

    def _make(shards: int = 1, **kwargs) -> dict:
        db_path = temp_db("ar04_healthz")
        gateway, token = start_gateway(db_path)
        stack = start_exec(gateway_url=gateway.write_url, token=token,
                           shards=shards, **kwargs)
        created.append((gateway, stack, db_path))
        return {"gateway": gateway, "token": token, "db_path": db_path, **stack}

    try:
        yield _make
    finally:
        for gateway, stack, db_path in reversed(created):
            stop_exec(stack)
            try:
                gateway.stop()
            except Exception:  # noqa: BLE001
                pass
            for suffix in ("", "-wal", "-shm"):
                try:
                    os.remove(db_path + suffix)
                except OSError:
                    pass


def _gateway(stack: dict, method: str, path: str, body=None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        stack["gateway_url"] + path,
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            TOKEN_HEADER: stack["token"],
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return int(response.status), json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        return int(exc.code), payload if isinstance(payload, dict) else {}


def _healthz(stack: dict) -> dict:
    status, body = e2e_http(stack["host"], stack["http_port"], "GET", "/healthz", timeout=5)
    assert status == 200, body
    assert body.get("ok") is True, body
    return body


def _create_session(stack: dict, session_id: str) -> dict:
    status, frame = e2e_http(
        stack["host"], stack["http_port"], "POST", "/session",
        {"session_id": session_id, "agent": "eureka",
         "model": {"provider": "probe", "model_id": "probe"}},
        timeout=5,
    )
    assert status == 201, frame
    return frame


def _acquire(stack: dict, aggregate_id: str, executor: str, shard: str) -> tuple[int, dict]:
    return _gateway(stack, "POST", "/internal/lease/acquire", {
        "session_id": aggregate_id,
        "executor_id": executor,
        "shard_id": shard,
    })


def _append(stack: dict, aggregate_id: str, fencing_token: int, index: int) -> dict:
    envelope = {
        "event_id": "evt_" + os.urandom(12).hex(),
        "aggregate_id": aggregate_id,
        "type": "message.created",
        "data": {"i": index},
        "durable": True,
        "correlation_id": None,
        "fencing_token": fencing_token,
        "schema_version": 1,
    }
    status, body = _gateway(stack, "POST", "/internal/event/append",
                            {"envelope": envelope})
    assert status == 200, body
    return body


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


# ---------------------------------------------------------------------------
# 1) 全栈：6 键 + 各触发真实递增 + 旧 5 字段不变
# ---------------------------------------------------------------------------


def test_healthz_counters_full_stack(stack_factory):
    stack = stack_factory(shards=2)

    body = _healthz(stack)
    counters = body["counters"]
    for key in OLD_FIVE + NEW_SIX:
        assert key in counters, f"healthz.counters 缺字段 {key}"
    for key in OLD_FIVE + tuple(k for k in NEW_SIX if k != "event_append_lag_ms"):
        assert _is_int(counters[key]), f"{key} 类型错误: {counters[key]!r}"
    assert counters["event_append_lag_ms"] is None, "新实例无 append 时必须为 null（不是 0）"

    # --- 3 次 append → events_appended_since_start ≥ +3 ---
    since_before = counters["events_appended_since_start"]
    acquired_before = counters["lease_acquired_total"]
    agg = new_session_id()
    status, lease = _acquire(stack, agg, "ar04-probe", "probe-shard")
    assert status == 200, lease
    token = int(lease["fencing_token"])
    for index in range(3):
        _append(stack, agg, token, index)

    after_append = _healthz(stack)["counters"]
    assert after_append["events_appended_since_start"] >= since_before + 3, after_append
    assert after_append["lease_acquired_total"] >= acquired_before + 1, after_append
    assert _is_int(after_append["event_append_lag_ms"]), after_append["event_append_lag_ms"]
    assert after_append["event_append_lag_ms"] >= 0

    # gateway 侧计数与 exec 侧逐字一致（真实合并，不是本地造值）；lag 随墙钟漂移，只校验类型
    status, gw = _gateway(stack, "GET", "/internal/counters")
    assert status == 200, gw
    for key in OLD_FIVE + ("events_appended_since_start", "lease_acquired_total",
                           "lease_conflicts_total"):
        assert after_append[key] == gw[key], f"{key}: exec={after_append[key]!r} gateway={gw[key]!r}"
    assert _is_int(gw["event_append_lag_ms"]) and gw["event_append_lag_ms"] >= 0

    # --- 并发 acquire 冲突 → lease_conflicts_total ≥ +1 ---
    conflict_agg = new_session_id()
    conflicts_before = _healthz(stack)["counters"]["lease_conflicts_total"]
    barrier = threading.Barrier(2)
    results: list[tuple[int, dict]] = []
    lock = threading.Lock()

    def _race(name: str, shard: str) -> None:
        barrier.wait(timeout=5)
        status, payload = _acquire(stack, conflict_agg, name, shard)
        with lock:
            results.append((status, payload))

    threads = [
        threading.Thread(target=_race, args=("ar04-a", "shard-a"), daemon=True),
        threading.Thread(target=_race, args=("ar04-b", "shard-b"), daemon=True),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads), "并发 acquire 未在时限内收束"
    assert any(status == 200 for status, _ in results), results
    conflicts = [payload for status, payload in results if status == 409]
    assert conflicts, f"并发 acquire 未出现冲突: {results}"
    assert all(payload.get("code") in ("EUREKA_LEASE_HELD", "EUREKA_FENCING_STALE")
               for payload in conflicts), conflicts
    conflicts_after = _healthz(stack)["counters"]["lease_conflicts_total"]
    assert conflicts_after >= conflicts_before + 1, (conflicts_before, conflicts_after)

    # --- 1 次 interrupt 受理 → interrupts_total ≥ +1 ---
    interrupt_sid = new_session_id()
    _create_session(stack, interrupt_sid)
    status, admitted = e2e_http(stack["host"], stack["http_port"], "POST",
                                f"/session/{interrupt_sid}/prompt", {"text": "run-long"})
    assert status == 202, admitted
    assert e2e_wait(
        lambda: e2e_http(stack["host"], stack["http_port"], "GET",
                         f"/session/{interrupt_sid}/state")[1].get("state") == "busy",
        timeout=5.0,
    ), "session 未进入 busy"
    interrupts_before = _healthz(stack)["counters"]["interrupts_total"]
    status, receipt = e2e_http(stack["host"], stack["http_port"], "POST",
                               f"/session/{interrupt_sid}/interrupt", {"reason": "user"})
    assert status in (200, 202), receipt
    interrupts_after = _healthz(stack)["counters"]["interrupts_total"]
    assert interrupts_after >= interrupts_before + 1, (interrupts_before, interrupts_after)

    # --- /aep/drain 交接 → migrations_total ≥ +1 ---
    migrations_before = _healthz(stack)["counters"]["migrations_total"]
    drain_sid = new_session_id()
    _create_session(stack, drain_sid)
    status, drained = e2e_http(stack["host"], stack["http_port"], "POST",
                               f"/aep/drain/{drain_sid}", {})
    assert status == 202, drained
    assert drained.get("state") == "draining", drained
    migrations_after = _healthz(stack)["counters"]["migrations_total"]
    assert migrations_after >= migrations_before + 1, (migrations_before, migrations_after)

    # --- 旧 5 字段仍在且语义不变 ---
    final = _healthz(stack)
    for key in OLD_FIVE:
        assert key in final["counters"]
        assert _is_int(final["counters"][key])
    assert final["counters"]["events_appended_total"] >= 3


# ---------------------------------------------------------------------------
# 2) 空闲 1s → event_append_lag_ms 真实增长；无 append 实例为 null
# ---------------------------------------------------------------------------


def test_event_append_lag_ms_null_then_grows_when_idle(stack_factory):
    stack = stack_factory(shards=1)

    first_body = _healthz(stack)
    assert first_body["counters"]["event_append_lag_ms"] is None
    # iter2（idle-flap）：空闲（无在途事件写）经真实 exec→gateway HTTP 读
    # ``queue_depth`` 必须为 0——回归「读 counters 请求自身计 depth」自诱导 bug。
    assert first_body["counters"]["queue_depth"] == 0, first_body["counters"]

    agg = new_session_id()
    status, lease = _acquire(stack, agg, "ar04-lag", "probe-shard")
    assert status == 200, lease
    _append(stack, agg, int(lease["fencing_token"]), 0)

    first = _healthz(stack)["counters"]["event_append_lag_ms"]
    assert _is_int(first) and first >= 0, first

    time.sleep(1.1)
    second = _healthz(stack)["counters"]["event_append_lag_ms"]
    assert _is_int(second), second
    assert second >= first + 800, (
        f"空闲 1.1s 后 lag 未真实增长: first={first} second={second}"
    )
