"""红队破坏性实验批（2026-12-15）· A 读面/缓存/端点 + G 规模/资源（部分）。

纯进程内夹具（FakeEventPort / 逻辑 RouterService / stub service / tmp_path EventStore），
不启动 server / dev / 桥 / shard / 真实 eureka 栈，不触碰 public/** 或真实 truth_{eureka}.db。
每个用例标题标注剧本 ID；GAP 用例保留 RED 断言供加固波转 GREEN。
"""

from __future__ import annotations

import os
import sys
import threading
import time
import uuid
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope, EventPort  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402


def _cfg():
    return SimpleNamespace(instance_id="redteam-read", instance_offset=0, port=0)


def _sid() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _seed(port, sid, spec, *, shard_id="shard-1", executor="exec-seed", release=False):
    lease = port.acquire(session_id=sid, executor_id=executor, shard_id=shard_id,
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    for etype, data in spec:
        port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
    if release:
        port.release(session_id=sid, executor_id=executor, fencing_token=token)
    return token


# ===========================================================================
# R-A01 缓存失效：rm seq 前进 / rm 由缺失变为出现
# ===========================================================================
def test_r_a01_cache_invalidated_when_rm_seq_advances():
    port = FakeEventPort()
    sid = _sid()
    token = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka", "title": "t"}),
        ("session.model.selected", {"provider": "p1", "model_id": "m1"}),
    ])
    view = {"session_id": sid, "state": "idle", "version": 0, "seq": 1, "updated_at_ms": 1}
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router._readmodel_ttl_ms = 0  # unused; keep attribute explicit if future
    router.readmodel_state = lambda _sid: dict(view)
    try:
        f1 = router.state(sid)
        assert f1["state"] == "idle" and f1["model"]["model_id"] == "m1"
        # rm seq 前进 + binding 变化
        port.append(Envelope(aggregate_id=sid, type="session.model.selected",
                             data={"provider": "p2", "model_id": "m2"},
                             fencing_token=token))
        view.update(state="busy", version=1, seq=2, updated_at_ms=2)
        f2 = router.state(sid)
        assert f2["state"] == "busy", f2
        assert f2["model"]["provider"] == "p2" and f2["model"]["model_id"] == "m2"
    finally:
        router.shutdown()
        port.close()


def test_r_a01_gap_cache_stale_when_first_view_had_no_seq_then_rm_appears():
    """GAP 候选：首次 rm 无 seq（cached_seq=None），rm 随后出现 seq 前进 → 缓存仍判新鲜。"""
    port = FakeEventPort()
    sid = _sid()
    token = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("session.model.selected", {"provider": "p1", "model_id": "m1"}),
    ])
    views = [None]
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router._read_meta_ttl_s = 60.0  # 固定高 TTL，隔离 TTL 因素，只测 seq 失效
    router.readmodel_state = lambda _sid: dict(views[0]) if views[0] is not None else None
    try:
        f1 = router.state(sid)
        assert f1["state"] == "idle" and f1["model"]["model_id"] == "m1"
        # rm 变为可用（seq=5）+ ledger binding 已更新 → 必须重取 binding
        port.append(Envelope(aggregate_id=sid, type="session.model.selected",
                             data={"provider": "p2", "model_id": "m2"},
                             fencing_token=token))
        views[0] = {"session_id": sid, "state": "idle", "version": 2, "seq": 5,
                    "updated_at_ms": 10}
        f2 = router.state(sid)
        assert f2["model"]["provider"] == "p2" and f2["model"]["model_id"] == "m2", (
            f"cached_seq=None 导致 rm seq 出现(→5) 后仍返回陈旧 binding: {f2}")
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-A02 缓存 + readmodel 读取失败/None → 不 500、回落安全
# ===========================================================================
def test_r_a02_readmodel_read_failure_does_not_500_and_does_not_fabricate_terminal():
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("session.model.selected", {"provider": "p1", "model_id": "m1"}),
    ])
    state = {"ok": True}
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True

    def rm(session_id):
        if state["ok"]:
            return {"session_id": session_id, "state": "idle", "seq": 1, "version": 0}
        return None  # 真实 readmodel_state 失败路径：捕获异常后返回 None

    router.readmodel_state = rm
    try:
        f1 = router.state(sid)
        assert f1["state"] == "idle"
        state["ok"] = False
        f2 = router.state(sid)  # 不得抛 500/异常
        assert "state" in f2
        assert f2["state"] != "terminal", f2
        assert f2["terminal_reason"] is None
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-A03 50 线程并发 /state 同一未缓存旧会话 → 取数次数有界
# ===========================================================================
def test_r_a03_gap_concurrent_state_meta_cache_no_single_flight():
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("session.model.selected", {"provider": "p1", "model_id": "m1"}),
    ])
    created_fetches = []
    real_fetch = port.fetch_events

    def slow_fetch(*, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        if limit == 1 and after_seq == -1:
            created_fetches.append(1)
            time.sleep(0.05)
        return real_fetch(session_id=session_id, after_seq=after_seq,
                          after_event_id=after_event_id, limit=limit)

    port.fetch_events = slow_fetch  # type: ignore[method-assign]
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}
    barrier = threading.Barrier(50)
    errors: list[BaseException] = []

    def worker():
        try:
            barrier.wait(timeout=5.0)
            frame = router.state(sid)
            assert frame["state"] == "idle"
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(50)]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=8.0)
        assert not errors, errors[:3]
        assert len(created_fetches) <= 2, (
            f"50 线程并发未缓存会话 /state 触发重复取数 {len(created_fetches)} 次（无 single-flight）")
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-A04 数千旧会话逐个 /state → _meta 缓存无界增长（内存 DoS）
# ===========================================================================
def test_r_a04_gap_meta_cache_unbounded_growth():
    port = FakeEventPort()
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}
    try:
        for _ in range(200):
            sid = _sid()
            _seed(port, sid, [
                ("session.created", {"session_id": sid, "agent": "eureka"}),
            ])
            frame = router.state(sid)
            assert frame["state"] == "idle"
        assert len(router._meta) <= 64, (
            f"_meta 合成缓存无界增长: len(_meta)={len(router._meta)} "
            f"(200 old sessions all retained); _read_meta_aux={len(router._read_meta_aux)}")
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-A05 2000 stale busy + 1 真 busy → status 仅报 1 busy、O(busy)；分页正确
# ===========================================================================
class _StatusService:
    def __init__(self, rows, live_busy=()):
        self.rows = rows
        self.live_busy = set(live_busy)
        self.state_calls: list[str] = []
        self.snapshot_sleep = 0.0

    def status_snapshot(self):
        if self.snapshot_sleep:
            time.sleep(self.snapshot_sleep)
        return list(self.rows)

    def active_session_ids(self):
        return set(self.live_busy), True

    def state(self, session_id):
        self.state_calls.append(session_id)
        return {"session_id": session_id,
                "state": "busy" if session_id in self.live_busy else "idle"}

    def list_sessions(self, cursor, limit, state_filter):
        return {"sessions": list(self.rows), "next_cursor": None}

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def test_r_a05_status_only_live_busy_and_pagination():
    http_api._clear_session_status_cache()
    rows = [{"session_id": f"ses_old_{i:04d}", "state": "busy"} for i in range(2000)]
    rows.append({"session_id": "ses_true_busy", "state": "idle"})
    svc = _StatusService(rows, live_busy={"ses_true_busy"})
    try:
        t0 = time.perf_counter()
        result = http_api._opencode_session_status(svc)
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.0, elapsed
        assert svc.state_calls == ["ses_true_busy"], svc.state_calls
        busy = {sid for sid, info in result.items() if info["type"] == "busy"}
        assert busy == {"ses_true_busy"}, list(busy)[:10]
        assert len(result) == 2001
        # 分页 / busy_only
        b = http_api._opencode_session_status(svc, busy_only=True)
        assert set(b) == {"ses_true_busy"}
        page1 = http_api._opencode_session_status(svc, limit=10)
        assert len(page1) == 10
        page2 = http_api._opencode_session_status(svc, limit=10, after=sorted(page1)[-1])
        assert len(page2) == 10 and set(page1).isdisjoint(page2)
    finally:
        http_api._clear_session_status_cache()


# ===========================================================================
# R-A06 TTL 行快照期间状态变化 / 新会话出现 → busy 判定新鲜
# ===========================================================================
def test_r_a06_busy_fresh_inside_row_snapshot_ttl():
    http_api._clear_session_status_cache()
    svc = _StatusService([{"session_id": "ses_a", "state": "idle"},
                          {"session_id": "ses_b", "state": "busy"}])
    try:
        r1 = http_api._opencode_session_status(svc)
        assert r1["ses_a"]["type"] == "idle" and r1["ses_b"]["type"] == "idle"
        # TTL 内：ses_a 变 busy、出现新 busy 会话 ses_new
        svc.live_busy = {"ses_a", "ses_new"}
        r2 = http_api._opencode_session_status(svc)
        assert r2["ses_a"]["type"] == "busy", r2
        assert r2.get("ses_new", {}).get("type") == "busy", r2
        # TTL 内：ses_a 结束
        svc.live_busy = set()
        r3 = http_api._opencode_session_status(svc)
        assert r3["ses_a"]["type"] == "idle", r3
        assert "ses_new" not in r3 or r3["ses_new"]["type"] == "idle", r3
    finally:
        http_api._clear_session_status_cache()


# ===========================================================================
# R-A07 两个并发 /session/status，其中一个慢 → single-flight 不误共享参数、无死锁
# ===========================================================================
def test_r_a07_concurrent_status_single_flight_param_isolation():
    http_api._clear_session_status_cache()
    rows = [{"session_id": f"ses_{i:02d}", "state": "idle"} for i in range(20)]
    svc = _StatusService(rows, live_busy={"ses_00"})
    svc.snapshot_sleep = 0.15
    out: dict[str, dict] = {}
    errors: list[BaseException] = []
    barrier = threading.Barrier(2)

    def call(key, **kwargs):
        try:
            barrier.wait(timeout=5.0)
            out[key] = http_api._opencode_session_status(svc, **kwargs)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    t1 = threading.Thread(target=call, args=("full",), daemon=True)
    t2 = threading.Thread(target=call, args=("trimmed",),
                          kwargs={"busy_only": True, "limit": 5}, daemon=True)
    try:
        start = time.perf_counter()
        t1.start()
        t2.start()
        t1.join(timeout=3.0)
        t2.join(timeout=3.0)
        elapsed = time.perf_counter() - start
        assert not errors, errors
        assert "full" in out and "trimmed" in out
        assert elapsed < 1.5, elapsed
        assert len(out["full"]) == 20
        assert set(out["trimmed"]) <= {"ses_00"}
        assert len(out["trimmed"]) <= 5
    finally:
        http_api._clear_session_status_cache()


# ===========================================================================
# R-A08 /internal/event/by-type 巨大 limit / 无 aggregate / 多 types / 巨大 after_seq
# ===========================================================================
@pytest.fixture()
def gateway(tmp_path):
    from event.store import EventStore
    from event.gateway import WriteGateway

    store = EventStore(str(tmp_path / "ev.db"))
    gw = WriteGateway(store=store, token="test-token")
    try:
        yield gw, store
    finally:
        try:
            store.close()
        finally:
            gw.stop()


def _gw_route(gw, method, path, body=None):
    return gw._route(method, urlparse(path), body)


def _gw_route_error(gw, method, path, body=None):
    from event.store import EventStoreError

    with pytest.raises(EventStoreError) as ei:
        _gw_route(gw, method, path, body=body)
    return ei.value


def _gw_seed(gw, sid):
    lease = gw.leases.acquire(sid, "exec-a", "shard-1")
    token = int(lease["fencing_token"])
    for etype, data in [("session.created", {"session_id": sid}),
                        ("message.user", {"message_id": "m1", "text": "hi"})]:
        env = {
            "event_id": "evt_" + uuid.uuid4().hex[:24],
            "aggregate_id": sid, "seq": None, "type": etype, "data": data,
            "durable": True, "causation_id": None, "correlation_id": None,
            "fencing_token": token, "schema_version": 1,
        }
        st, _body = _gw_route(gw, "POST", "/internal/event/append", {"envelope": env})
        assert st == 200
    return token


def test_r_a08_internal_event_by_type_validation_and_bounds(gateway):
    gw, _store = gateway
    sid = _sid()
    _gw_seed(gw, sid)
    base = f"/internal/event/by-type?aggregate_id={sid}"
    # limit 越界
    err = _gw_route_error(gw, "GET", base + "&types=message.user&limit=100000")
    assert err.code == "EUREKA_BAD_REQUEST", err.code
    # 缺 aggregate_id
    err = _gw_route_error(gw, "GET", "/internal/event/by-type?types=message.user&limit=10")
    assert err.code == "EUREKA_BAD_REQUEST"
    # 缺 types
    err = _gw_route_error(gw, "GET", base + "&limit=10")
    assert err.code == "EUREKA_BAD_REQUEST"
    # 空 types
    err = _gw_route_error(gw, "GET", base + "&types=&limit=10")
    assert err.code == "EUREKA_BAD_REQUEST"
    # after_seq 负非法 / 巨大
    err = _gw_route_error(gw, "GET", base + "&types=message.user&after_seq=-2&limit=10")
    assert err.code == "EUREKA_BAD_REQUEST"
    st, body = _gw_route(gw, "GET", base + "&types=message.user&after_seq=999999999&limit=10")
    assert st == 200 and body["events"] == [] and body["next_seq"] == 999999999
    # 正常按类型取
    st, body = _gw_route(gw, "GET", base + "&types=message.user&limit=10")
    assert st == 200 and len(body["events"]) == 1 and body["events"][0]["type"] == "message.user"
    # 多 types：无上限校验 —— 2000 types 仍被接受（GAP 候选）
    many = ",".join(f"type.t{i}" for i in range(2000))
    try:
        st2, body2 = _gw_route(gw, "GET", base + f"&types={many}&limit=10")
        accepted = (st2 == 200)
    except Exception as exc:  # noqa: BLE001
        accepted = False
        body2 = {"error": f"{type(exc).__name__}: {exc}"}
    assert not accepted, f"by-type 对 2000 个 types 未拒绝（无 types 数量上限）: {body2}"


# ===========================================================================
# R-A09 head / latest_by_types 畸形 data / 多次 model.selected / 超页数
# ===========================================================================
def test_r_a09_malformed_data_and_multiple_model_selected(gateway):
    gw, store = gateway
    sid = _sid()
    lease = gw.leases.acquire(sid, "exec-a", "shard-1")
    token = int(lease["fencing_token"])

    def append(etype, data):
        env = {
            "event_id": "evt_" + uuid.uuid4().hex[:24],
            "aggregate_id": sid, "seq": None, "type": etype, "data": data,
            "durable": True, "causation_id": None, "correlation_id": None,
            "fencing_token": token, "schema_version": 1,
        }
        st, _ = _gw_route(gw, "POST", "/internal/event/append", {"envelope": env})
        assert st == 200

    # 畸形 created data（info/model/metadata 非 dict）
    append("session.created", {"session_id": sid, "info": "bad", "metadata": [1, 2],
                               "agent": {"x": 1}, "title": 5})
    # 畸形 model.selected + 合法 model.selected 多次
    append("session.model.selected", {"provider": 123, "model_id": None})
    append("session.model.selected", {"provider": "p1", "model_id": "m1"})
    append("session.model.selected", {"provider": "p2", "model_id": "m2", "variant": 9})
    append("session.model.selected", {"provider": "p3", "model_id": "m3", "variant": "high"})

    # store 层 latest_by_types 返回每 type 最新一条
    latest = store.latest_by_types(sid, ["session.model.selected", "session.created"])
    assert {r["type"] for r in latest} == {"session.created", "session.model.selected"}
    ms = [r for r in latest if r["type"] == "session.model.selected"][0]
    assert ms["data"]["model_id"] == "m3"
    # head 不崩
    head = store.head(sid)
    assert head["type"] == "session.model.selected"
    # 不存在会话 head None
    assert store.head("ses_does_not_exist") is None

    # router durable frame 对畸形事件不崩；最终 binding 为合法的最后一次选择
    port = FakeEventPort()
    tid = _sid()
    tok = _seed(port, tid, [
        ("session.created", {"session_id": tid, "info": "bad", "metadata": [1],
                             "agent": {"x": 1}}),
        ("session.model.selected", {"provider": 123, "model_id": None}),
        ("session.model.selected", {"provider": "p1", "model_id": "m1"}),
        ("session.model.selected", {"provider": "p2", "model_id": "m2", "variant": "high"}),
    ])
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}
    try:
        frame = router.state(tid)
        assert frame["model"]["provider"] == "p2" and frame["model"]["model_id"] == "m2"
        assert frame["variant"] == "high"
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-A10 跨会话 Last-Event-ID / 伪造 event_id
# ===========================================================================
def test_r_a10_gateway_port_rejects_cross_session_and_forged_last_event_id():
    from event_port import GatewayEventPort

    gp = GatewayEventPort(client=None, base_url="http://127.0.0.1:1", token="t")
    calls: list = []
    gp._get = lambda path, query: calls.append((path, query)) or {"events": []}  # type: ignore[method-assign]
    gp.get_event = lambda *, event_id: {  # type: ignore[method-assign]
        "event_id": event_id, "aggregate_id": "ses_A", "seq": 4}
    with pytest.raises(ExecutionError) as ei:
        gp.fetch_events(session_id="ses_B", after_seq=-1,
                        after_event_id="evt_" + "a" * 20, limit=1)
    assert ei.value.code == "EUREKA_BAD_REQUEST", ei.value.code
    assert calls == [], "跨会话 Last-Event-ID 必须在 HTTP 之前拒绝"
    gp.get_event = lambda *, event_id: None  # type: ignore[method-assign]
    with pytest.raises(ExecutionError) as ei2:
        gp.fetch_events(session_id="ses_A", after_seq=-1,
                        after_event_id="evt_" + "f" * 20, limit=1)
    assert ei2.value.code == "EUREKA_BAD_REQUEST", ei2.value.code
    assert calls == [], "伪造 Last-Event-ID 必须在 HTTP 之前拒绝"


def test_new_a10_gap_fake_port_silently_ignores_foreign_or_forged_last_event_id():
    """新增 GAP：FakeEventPort 对跨会话/伪造 Last-Event-ID 静默忽略并从 -1 重放，
    与 GatewayEventPort（400）及 SSE 注释（锚点必须存在）语义漂移；测试双掩盖 400 契约。"""
    port = FakeEventPort()
    sid_a = _sid()
    sid_b = _sid()
    token = _seed(port, sid_a, [("session.created", {"session_id": sid_a})])
    _seed(port, sid_b, [("session.created", {"session_id": sid_b})])
    foreign_id = port.events_for(sid_a)[0]["event_id"]
    with pytest.raises(ExecutionError):
        port.fetch_events(session_id=sid_b, after_seq=-1,
                          after_event_id=foreign_id, limit=1)
    with pytest.raises(ExecutionError):
        port.fetch_events(session_id=sid_a, after_seq=-1,
                          after_event_id="evt_" + "0" * 20, limit=1)


def test_new_resolve_event_cursor_rejects_valid_event_of_durable_only_session():
    """G6 加固后正例：resolve_event_cursor 对 durable-only（未 discover/adopt）会话的
    合法 event_id 按账本出生事实校验放行（不再 400）；伪造/跨不存在聚合仍 400。"""
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "hi"}),
    ])
    eid = port.events_for(sid)[1]["event_id"]
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    try:
        anchor_sid, anchor_seq = router.resolve_event_cursor(eid)
        assert anchor_sid == sid and anchor_seq == 1, (anchor_sid, anchor_seq)
        with pytest.raises(ExecutionError) as ei:
            router.resolve_event_cursor("evt_" + "0" * 20)
        assert ei.value.code == "EUREKA_BAD_REQUEST"
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-G01 1 万 stale busy / 1 万会话 → status/heal/内存有界
# ===========================================================================
def test_r_g01_status_and_heal_bounded_on_10k():
    http_api._clear_session_status_cache()
    rows = [{"session_id": f"ses_stale_{i:05d}", "state": "busy"} for i in range(10000)]
    rows.append({"session_id": "ses_live", "state": "idle"})
    svc = _StatusService(rows, live_busy={"ses_live"})
    try:
        t0 = time.perf_counter()
        result = http_api._opencode_session_status(svc, busy_only=True)
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.5, elapsed
        assert set(result) == {"ses_live"}
        assert svc.state_calls == ["ses_live"]
    finally:
        http_api._clear_session_status_cache()

    port = FakeEventPort()
    router = RouterService(pool=None, port=port, config=_cfg())
    router.status_snapshot = lambda: [{"session_id": f"ses_stale_{i}", "state": "busy"}
                                      for i in range(10000)]  # type: ignore[assignment]
    router.active_session_ids = lambda deadline_s=3.0: (set(), True)  # type: ignore[assignment]
    healed_calls = []
    router._heal_one_stale_busy = lambda sid, now_ms: (  # type: ignore[assignment]
        healed_calls.append(sid) or {"session_id": sid, "healed": True})
    try:
        summary = router.heal_stale_busy_sessions(max_sessions=10)
        assert summary["scanned"] == 10, summary
        assert len(healed_calls) == 10
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-G02 深历史超大载荷事件（100KB+ × 多）→ durable 读成本仍 O(1)
# ===========================================================================
def test_r_g02_large_payload_history_read_cost_stays_o1():
    port = FakeEventPort()
    sid = _sid()
    big = "x" * (100 * 1024)
    spec = [("session.created", {"session_id": sid, "agent": "eureka"}),
            ("session.model.selected", {"provider": "p", "model_id": "m"})]
    token = _seed(port, sid, spec)
    # 规模按 30s 代码级墙折中为 300×100KB（共享同一字符串对象，控内存）；语义同 1000 条。
    for i in range(300):
        port.append(Envelope(aggregate_id=sid, type="part.text.delta",
                             data={"message_id": "msg_big", "text": big, "i": i},
                             fencing_token=token))
    fetch_calls = []
    real_fetch = port.fetch_events
    real_latest = port.latest_events_by_type
    real_latest_one = port.latest_event

    def count_fetch(**kw):
        rows = real_fetch(**kw)
        fetch_calls.append((kw.get("limit"), len(rows)))
        return rows

    def count_latest(**kw):
        rows = real_latest(**kw)
        fetch_calls.append(("latest", len(rows)))
        return rows

    port.fetch_events = count_fetch  # type: ignore[method-assign]
    port.latest_events_by_type = count_latest  # type: ignore[method-assign]
    port.latest_event = real_latest_one  # type: ignore[method-assign]
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}
    try:
        t0 = time.perf_counter()
        frame = router.state(sid)
        elapsed = time.perf_counter() - t0
        assert frame["state"] == "idle" and frame["model"]["model_id"] == "m"
        assert elapsed < 1.0, elapsed
        assert all(lim == "latest" or lim <= 200 for lim, _n in fetch_calls), fetch_calls
        rows_touched = sum(n for lim, n in fetch_calls if lim != "latest")
        assert rows_touched <= 10, fetch_calls
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-G03 catch_up + heal 写 + status 并发 → 无死锁/超时/锁顺序问题
# ===========================================================================
def test_r_g03_concurrent_state_status_heal_no_deadlock():
    port = FakeEventPort()
    sid = _sid()
    token = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "stale"}),
    ])
    port.release(session_id=sid, executor_id="exec-seed", fencing_token=token)
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}
    router.status_snapshot = lambda: [{"session_id": sid, "state": "busy"}]  # type: ignore[assignment]
    router.active_session_ids = lambda deadline_s=3.0: (set(), True)  # type: ignore[assignment]
    errors: list[BaseException] = []

    def reader():
        try:
            for _ in range(30):
                router.state(sid)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def status_reader():
        try:
            for _ in range(30):
                http_api._opencode_session_status(router, busy_only=True)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def healer():
        try:
            for _ in range(5):
                router.heal_stale_busy_sessions()
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=reader, daemon=True),
               threading.Thread(target=status_reader, daemon=True),
               threading.Thread(target=healer, daemon=True)]
    try:
        start = time.perf_counter()
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=8.0)
        elapsed = time.perf_counter() - start
        assert not any(t.is_alive() for t in threads), "并发读/status/heal 疑似死锁"
        assert not errors, errors[:3]
        assert elapsed < 5.0, elapsed
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert len(terms) == 1, terms
        assert terms[0]["data"]["reason"] == "interrupted"
        assert terms[0]["data"]["resumable"] is True
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# R-G04 /session/status 无参数全量 + 大量会话 → 响应体积/时长可控或有分页
# ===========================================================================
def test_r_g04_status_full_and_trimmed_on_large_dataset():
    http_api._clear_session_status_cache()
    svc = _StatusService([{"session_id": f"ses_{i:05d}", "state": "idle"}
                          for i in range(8000)])
    try:
        t0 = time.perf_counter()
        full = http_api._opencode_session_status(svc)
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.5, elapsed
        assert len(full) == 8000
        trimmed = http_api._opencode_session_status(svc, limit=100)
        assert len(trimmed) == 100
        assert http_api._opencode_session_status(svc, busy_only=True) == {}
    finally:
        http_api._clear_session_status_cache()


# ===========================================================================
# R-G05 指标计数在高并发下语义/溢出不破形状
# ===========================================================================
def test_r_g05_metrics_concurrent_inc_and_healthz_shape():
    port = FakeEventPort()
    sid = _sid()
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}
    errors: list[BaseException] = []

    def inc():
        try:
            for _ in range(200):
                router._metric_inc("read_rows_touched_total")
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=inc, daemon=True) for _ in range(20)]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5.0)
        assert not errors
        assert router._metrics["read_rows_touched_total"] == 4000
        # healthz 形状（pool stub 提供 snapshot/alive）
        router.pool = SimpleNamespace(
            snapshot=lambda: {"shards": [], "n_current": 0},
            alive_shards=lambda: [],
            dead_shards=lambda: [],
            scale_events_total=0,
            mark_dead_total=0,
            health_snapshot=lambda: {"healthy": [], "suspect": [], "dead": []},
        )
        hz = router.healthz()
        for key in ("read_rows_touched_total", "read_over_budget_total", "recover_total",
                    "mark_dead_total", "stale_busy_healed_total",
                    "stale_busy_heal_rounds_total"):
            assert key in hz["counters"], key
            assert isinstance(hz["counters"][key], int), key
        assert hz["counters"]["read_rows_touched_total"] == 4000
    finally:
        router.shutdown()
        port.close()
