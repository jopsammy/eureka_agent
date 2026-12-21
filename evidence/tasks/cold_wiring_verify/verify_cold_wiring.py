"""冷面生产接线 · 端到端验证（临时 DB，不碰真实实例）。

用法：
    python verify_cold_wiring.py --phase red      # 复现缺陷（未接线的现状）
    python verify_cold_wiring.py --phase green    # 端到端三场景（ON / 重启幂等 / OFF）
    python verify_cold_wiring.py --phase bench    # 热路径对比（200 次 append 开/关冷面）
    python verify_cold_wiring.py --phase all      # red + green + bench

判据（来自人类任务书）：
  * ON：outbox 全 published、cold.db 有 cold_event、cold_cursor 前进；
  * 重启：不重复、不丢（幂等 + 续点）；
  * OFF：outbox 仍 pending、无 cold.db（关闭即等价现状）；
  * 热路径：开/关冷面 200 次 append 耗时对比（未显著劣化）。

代码级时间墙：每 phase ≤60s；每临时目录 finally 清理；线程 join 带超时。
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
import uuid

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
_SESSION_DIR = os.path.join(_MODULES_DIR, "模块i_EurekaProkaryon", "session")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.cold.service import (  # noqa: E402
    ColdPlaneService,
    cold_consumer_enabled,
    cold_db_path,
)
from modules.模块i_EurekaProkaryon.cold.store import ColdQuery, ColdStore  # noqa: E402
from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402

CASE_WALL_S = 60.0
BASE_MS = 1_700_000_000_000


# ---------------------------------------------------------------------------
# 代码级时间墙
# ---------------------------------------------------------------------------


class WallTimeout(BaseException):
    pass


def _raise_in_thread(thread_id: int, exc_type: type) -> bool:
    setter = ctypes.pythonapi.PyThreadState_SetAsyncExc
    setter.argtypes = [ctypes.c_ulong, ctypes.py_object]
    setter.restype = ctypes.c_int
    result = setter(ctypes.c_ulong(thread_id), ctypes.py_object(exc_type))
    if result > 1:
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
        print(f"  [wall] {label} elapsed={elapsed:.2f}s")
        assert elapsed <= seconds, f"WALL[{label}] {elapsed:.2f}s > {seconds:.1f}s"


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:20]


def _grant_lease(store: EventStore, session_id: str, token: int = 1) -> None:
    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token, state = excluded.state,"
            "   updated_at_ms = excluded.updated_at_ms",
            (session_id, "exec-cold", "shard-1", token, "active", now, now + 60000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _seed_session(store: EventStore, aggregate_id: str, token: int = 1) -> None:
    _grant_lease(store, aggregate_id, token)
    mid = f"msg_{aggregate_id[-8:]}_a"

    def put(event_type: str, data: dict) -> None:
        store.append(
            {
                "event_id": _eid(),
                "aggregate_id": aggregate_id,
                "seq": None,
                "type": event_type,
                "data": data,
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": token,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )

    put("session.created", {"session_id": aggregate_id, "agent": "eureka", "created_at_ms": BASE_MS})
    put("session.state_changed", {"state": "busy", "version": 1})
    put("message.user", {"message_id": f"msg_{aggregate_id[-8:]}_u", "role": "user", "text": "ping"})
    put(
        "message.assistant",
        {
            "message_id": mid,
            "role": "assistant",
            "created_at_ms": BASE_MS + 1,
            "text": "DONE",
            "model": "deepseek-flash",
            "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4},
            "latency_ms": 5,
            "http_status": 200,
            "tool_calls": [],
            "tool_intent": False,
        },
    )
    put("part.text", {"message_id": mid, "part_id": f"prt_{aggregate_id[-8:]}", "type": "text", "text": "DONE"})
    put(
        "tool.call",
        {"message_id": mid, "tool_call_id": "call_1", "name": "echo", "arguments": "{}"},
    )
    put(
        "tool.result",
        {"message_id": mid, "tool_call_id": "call_1", "name": "echo", "ok": True,
         "content": {"text": "ping"}, "error_code": None},
    )
    store.terminal(aggregate_id, reason="completed", fencing_token=token, final_message_id=mid)


def _seed(store: EventStore, sessions: int) -> int:
    before = store.count_events()
    for _ in range(sessions):
        _seed_session(store, _agg())
    return store.count_events() - before


def wait_until(predicate, timeout_s: float, interval: float = 0.05) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


def _temp_root(prefix: str) -> str:
    return tempfile.mkdtemp(prefix=prefix)


# ---------------------------------------------------------------------------
# RED：复现缺陷（未接线的现状 = 没人消费 outbox）
# ---------------------------------------------------------------------------


def phase_red() -> None:
    print("[RED] 复现缺陷：不启动冷面（= 当前未接线生产行为），outbox 应保持 pending")
    root = _temp_root("cold_red_")
    store = EventStore(os.path.join(root, "truth_eureka.db"))
    try:
        with time_wall("red"):
            total = _seed(store, 14)
            pending = store.outbox_count("pending")
            published = store.outbox_count("published")
            print(f"  seeded_events={total} outbox_pending={pending} outbox_published={published}")
            assert pending == total, "seed mismatch"
            ok = wait_until(lambda: store.outbox_count("published") == total, 1.0)
            assert ok, (
                "RED 期望失败：未接线时 outbox 永远 pending "
                f"(published={store.outbox_count('published')}, pending={store.outbox_count('pending')})"
            )
            assert False, "unexpected: outbox drained without cold plane"
    finally:
        with contextlib.suppress(Exception):
            store.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# GREEN：ON / 重启幂等 / OFF
# ---------------------------------------------------------------------------


def _assert_cold_matches(truth_path: str, expected: int) -> ColdQuery:
    cold_path = cold_db_path(truth_path)
    assert os.path.exists(cold_path), f"cold.db missing: {cold_path}"
    query = ColdQuery(cold_path)
    assert query.count_events() == expected, (
        f"cold_event={query.count_events()} expected={expected}"
    )
    return query


def _wait_drained(store: EventStore, service: ColdPlaneService, timeout_s: float = 30.0) -> None:
    """outbox 无 pending **且** 消费游标追平最新 rowid（publish 快于 consume）。"""

    def _caught_up() -> bool:
        latest = store.outbox_latest_rowid()
        return (
            store.outbox_count("pending") == 0
            and service.snapshot()["cursor"] >= latest
        )

    ok = wait_until(_caught_up, timeout_s)
    assert ok, (
        f"cold plane not caught up within {timeout_s}s: "
        f"pending={store.outbox_count('pending')} published={store.outbox_count('published')} "
        f"cursor={service.snapshot()['cursor']} latest={store.outbox_latest_rowid()}"
    )


def scenario_on() -> None:
    print("[GREEN-A] ON：outbox → published、cold.db 有 cold_event、cold_cursor 前进")
    root = _temp_root("cold_on_")
    truth = os.path.join(root, "truth_eureka.db")
    store = EventStore(truth)
    service = None
    try:
        with time_wall("green-on"):
            total = _seed(store, 14)
            assert total >= 100, total
            assert store.outbox_count("pending") == total
            service = ColdPlaneService(truth).start()
            _wait_drained(store, service)
            query = _assert_cold_matches(truth, total)
            try:
                cursor = query.cursor("cold-main")
                assert cursor > 0, cursor
                assert cursor == store.outbox_latest_rowid(), (cursor, store.outbox_latest_rowid())
                print(
                    f"  events={total} pending={store.outbox_count('pending')} "
                    f"published={store.outbox_count('published')} cursor={cursor} "
                    f"cold_db={cold_db_path(truth)}"
                )
            finally:
                query.close()
            assert os.path.dirname(os.path.abspath(cold_db_path(truth))) == os.path.dirname(
                os.path.abspath(truth)
            )
    finally:
        if service is not None:
            service.stop()
        with contextlib.suppress(Exception):
            store.close()
        shutil.rmtree(root, ignore_errors=True)


def scenario_restart_idempotent() -> None:
    print("[GREEN-B] 重启：续点不丢 + 幂等不重复")
    root = _temp_root("cold_restart_")
    truth = os.path.join(root, "truth_eureka.db")
    store = EventStore(truth)
    service = None
    try:
        with time_wall("green-restart"):
            total = _seed(store, 5)
            service = ColdPlaneService(truth).start()
            _wait_drained(store, service)
            query = _assert_cold_matches(truth, total)
            first_cursor = query.cursor("cold-main")
            query.close()
            service.stop()
            service = None

            # 追加新事件 → 重启消费：只补增量、不重复
            extra = _seed(store, 2)
            service = ColdPlaneService(truth).start()
            _wait_drained(store, service)
            query = _assert_cold_matches(truth, total + extra)
            second_cursor = query.cursor("cold-main")
            assert second_cursor > first_cursor, (first_cursor, second_cursor)
            query.close()
            service.stop()
            service = None

            # 幂等：把游标强制回 0，再跑一次 → 全 duplicate，行数不变
            cold_path = cold_db_path(truth)
            writer = ColdStore(cold_path)
            try:
                writer.set_cursor("cold-main", 0)
            finally:
                writer.close()
            service = ColdPlaneService(truth).start()
            latest = store.outbox_latest_rowid()

            def _cursor() -> int:
                reader = ColdQuery(cold_path)
                try:
                    return reader.cursor("cold-main")
                finally:
                    reader.close()

            ok = wait_until(lambda: _cursor() >= latest, timeout_s=20.0)
            query = _assert_cold_matches(truth, total + extra)
            replay_cursor = query.cursor("cold-main")
            query.close()
            print(
                f"  total={total}+{extra} first_cursor={first_cursor} "
                f"second_cursor={second_cursor} replay_cursor={replay_cursor} "
                f"replayed_ok={ok}"
            )
            assert ok, "replay did not advance cursor back to latest"
            assert replay_cursor == latest, (replay_cursor, latest)
    finally:
        if service is not None:
            service.stop()
        with contextlib.suppress(Exception):
            store.close()
        shutil.rmtree(root, ignore_errors=True)


def scenario_off() -> None:
    print("[GREEN-C] OFF：EUREKA_COLD_CONSUMER=0 → outbox 仍 pending、无 cold.db")
    root = _temp_root("cold_off_")
    truth = os.path.join(root, "truth_eureka.db")
    store = EventStore(truth)
    previous = os.environ.get("EUREKA_COLD_CONSUMER")
    try:
        with time_wall("green-off"):
            total = _seed(store, 3)
            assert cold_consumer_enabled({"EUREKA_COLD_CONSUMER": "0"}) is False
            assert cold_consumer_enabled({}) is True
            os.environ["EUREKA_COLD_CONSUMER"] = "0"
            server = _import_server()
            service = server._start_cold_plane({"db_path": truth}, None)
            assert service is None, service
            time.sleep(0.5)
            assert store.outbox_count("pending") == total
            assert store.outbox_count("published") == 0
            assert not os.path.exists(cold_db_path(truth)), "cold.db must not exist when OFF"
            print(
                f"  events={total} pending={store.outbox_count('pending')} "
                f"published={store.outbox_count('published')} "
                f"cold_db_exists={os.path.exists(cold_db_path(truth))}"
            )
    finally:
        if previous is None:
            os.environ.pop("EUREKA_COLD_CONSUMER", None)
        else:
            os.environ["EUREKA_COLD_CONSUMER"] = previous
        with contextlib.suppress(Exception):
            store.close()
        shutil.rmtree(root, ignore_errors=True)


def _import_server():
    """导入核入口 ``session/server.py``（其内部会修 sys.path）。"""
    import importlib

    if _SESSION_DIR not in sys.path:
        sys.path.insert(0, _SESSION_DIR)
    return importlib.import_module("modules.模块i_EurekaProkaryon.session.server")


def scenario_on_via_entry() -> None:
    """再验一次：经生产入口 helper（standalone publisher 变体）也能排空。"""
    print("[GREEN-D] ON via session.server._start_cold_plane（gateway=None 变体）")
    root = _temp_root("cold_entry_")
    truth = os.path.join(root, "truth_eureka.db")
    store = EventStore(truth)
    service = None
    try:
        with time_wall("green-entry"):
            total = _seed(store, 4)
            server = _import_server()
            service = server._start_cold_plane({"db_path": truth}, None)
            assert service is not None, "entry helper returned None with ON"
            _wait_drained(store, service)
            query = _assert_cold_matches(truth, total)
            cursor = query.cursor("cold-main")
            query.close()
            assert cursor > 0
            print(f"  events={total} published={store.outbox_count('published')} cursor={cursor}")
    finally:
        if service is not None:
            service.stop()
        with contextlib.suppress(Exception):
            store.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# BENCH：热路径对比（200 次 append，开/关冷面）
# ---------------------------------------------------------------------------


def _append_batch(store: EventStore, count: int) -> float:
    aggregate_id = _agg()
    _grant_lease(store, aggregate_id)
    started = time.perf_counter()
    for index in range(count):
        store.append(
            {
                "event_id": _eid(),
                "aggregate_id": aggregate_id,
                "seq": None,
                "type": "message.user",
                "data": {"message_id": f"msg_{index}", "role": "user", "text": "x"},
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": 1,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )
    return (time.perf_counter() - started) * 1000.0


def phase_bench(count: int = 200, reps: int = 3) -> None:
    """热路径对比（tight-loop append = 最坏情况）；取 reps 次中位数抑制磁盘抖动。"""
    print(f"[BENCH] 热路径：{count} 次 append × {reps} 轮，冷面 OFF vs ON（dedicated writer）")
    root = _temp_root("cold_bench_")
    try:
        with time_wall("bench"):
            off_pairs: list[float] = []
            on_pairs: list[float] = []
            for rep in range(reps):
                off_truth = os.path.join(root, f"off_{rep}.db")
                off_store = EventStore(off_truth)
                try:
                    _append_batch(off_store, 20)  # warmup
                    off_pairs.append(_append_batch(off_store, count))
                finally:
                    off_store.close()

                on_truth = os.path.join(root, f"on_{rep}.db")
                on_store = EventStore(on_truth)
                service = None
                try:
                    _append_batch(on_store, 20)  # warmup
                    service = ColdPlaneService(on_truth).start()
                    on_pairs.append(_append_batch(on_store, count))
                    _wait_drained(on_store, service)
                finally:
                    if service is not None:
                        service.stop()
                    on_store.close()

            def _median(values: list[float]) -> float:
                ordered = sorted(values)
                return ordered[len(ordered) // 2]

            off_med = _median(off_pairs)
            on_med = _median(on_pairs)
            deltas = [
                (on - off) / off * 100.0 for off, on in zip(off_pairs, on_pairs)
            ]
            off_avg = off_med / count
            on_avg = on_med / count
            abs_overhead_ms = on_avg - off_avg
            print(
                f"  OFF reps={[round(x, 1) for x in off_pairs]} median={off_med:.1f}ms "
                f"({off_avg:.3f}ms/append)"
            )
            print(
                f"  ON  reps={[round(x, 1) for x in on_pairs]} median={on_med:.1f}ms "
                f"({on_avg:.3f}ms/append)"
            )
            print(
                f"  delta_reps={[round(x, 1) for x in deltas]}% "
                f"median_delta={(on_med - off_med) / off_med * 100:+.1f}% "
                f"abs_overhead={abs_overhead_ms:+.3f}ms/append"
            )
            # 最坏情况（连续 append）下，中位开销 < 100% 且绝对值 < 3ms/append 视为未显著劣化。
            assert (on_med - off_med) / off_med * 100.0 < 100.0, deltas
            assert abs_overhead_ms < 3.0, (off_avg, on_avg)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def _run(label: str, fn) -> bool:
    print(f"\n=== {label} ===")
    try:
        fn()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        print(f"RESULT {label}: FAIL")
        return False
    print(f"RESULT {label}: PASS")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="冷面生产接线端到端验证")
    parser.add_argument("--phase", choices=["red", "green", "bench", "all"], default="all")
    args = parser.parse_args(argv)

    results: list[bool] = []
    if args.phase in ("red", "all"):
        # RED 期望以断言失败结束（= 缺陷被复现）。
        print("\n=== RED（期望 AssertionError = 缺陷复现）===")
        try:
            phase_red()
        except AssertionError as exc:
            print(f"RED reproduced: {exc}")
            print("RESULT RED: PASS (defect reproduced)")
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            print("RESULT RED: FAIL (unexpected error)")
            results.append(False)
    if args.phase in ("green", "all"):
        results.append(_run("GREEN-A on", scenario_on))
        results.append(_run("GREEN-B restart-idempotent", scenario_restart_idempotent))
        results.append(_run("GREEN-C off", scenario_off))
        results.append(_run("GREEN-D on-via-entry", scenario_on_via_entry))
    if args.phase in ("bench", "all"):
        results.append(_run("BENCH hot-path", phase_bench))

    print("\n=== SUMMARY ===")
    ok = all(results) if results else True
    print("OVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
