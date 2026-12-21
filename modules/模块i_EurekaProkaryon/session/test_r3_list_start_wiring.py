"""R-3-wiring（F702 面-B 残差）—— ``GET /session?start=`` 端到端列表收窄。

读模型层语义（``ReadModelQuery.list_sessions(start=)``）已由 lane B 的
``readmodel/test_readmodel.py::test_list_sessions_start_lower_bound_no_overlap_no_gap``
钉死；本文件钉**接线层**：

1. 不带 ``start`` 仍走历史三参 ``list_sessions``（签名与行为逐字不变）；
2. ``start`` 为 ``updated_at_ms`` **含**下界 → 返回严格更新子集（无重叠 / 无空洞）；
3. ``limit ≤ 200`` 不变；``start`` / ``limit`` 非法 → ``EUREKA_BAD_REQUEST``；
4. 源开关 ``EUREKA_SESSION_LIST_SOURCE``（默认 ``readmodel``，``core``=旧后端）；
5. 读模型不可用 / 异常 → **fail-closed 回落内存定向收窄**（绝不放宽为全集）；
6. ``readmodel`` 臂以只读模型收窄为准，并用内存行补齐读面字段（title/parentID/...）。

机制等价（无需真核）：RouterService（生产 gateway ``app.service``）直连真实
``ReadModelQuery``（真实 sqlite ``rm_*``）+ 内存 ``_meta``。
"""

from __future__ import annotations

import inspect
import json
import os
import re
import sys
import threading
import tempfile
from http.client import HTTPConnection
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import router as R  # noqa: E402
import http_api as H  # noqa: E402

try:
    from readmodel.projector import ReadModelProjector  # noqa: E402
    from readmodel.query import ReadModelQuery  # noqa: E402
except ImportError:  # pragma: no cover - 三命名空间导入面
    from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # type: ignore
    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # type: ignore

N = 230  # > 200，覆盖「首屏 200 后仍需增量」
SPAN = 1000
BASE_MS = 1_700_000_000_000


class _FakePool:
    def refresh(self):
        return None

    def dead_shards(self):
        return set()

    def shard_of(self, sid):
        return "shard_0"

    def shard_port(self, sid):
        return 0

    def alive_shards(self):
        return []

    def shard_serviceable(self, sid, timeout_s=1.0):
        return True


class _FakePort:
    db_path = None

    def fetch_events(self, **kw):
        return []

    def close(self):
        return None


def _sid(i: int) -> str:
    return f"ses_{i:024d}"


def _plan():
    created = {i: BASE_MS + i * SPAN for i in range(N)}
    updated = {i: created[i] + 400 for i in range(N)}  # 严格递增，且 < created_{i+1}
    return created, updated


def _make_meta(i: int, state: str = "busy") -> "R.SessionMeta":
    created, updated = _plan()
    return R.SessionMeta(
        session_id=_sid(i),
        agent="eureka",
        model={"provider": "deepseek", "model_id": "deepseek-flash"},
        created_at_ms=created[i],
        shard_id="shard_0",
        state=state,
        version=1,
        seq=1,
        fencing_token=1,
        active_message_id=None,
        updated_at_ms=updated[i],
        executor_pid=4321,
        title=f"t{i}",
        parent_id=f"p{i}",
        metadata={"k": i},
        run_start_seq=0,
    )


def _build_router() -> "R.RouterService":
    svc = R.RouterService(
        pool=_FakePool(), port=_FakePort(),
        config=SimpleNamespace(instance_id="r3", instance_offset=0, port=0), controller=None)
    svc.discover_shard_sessions = lambda *a, **k: 0  # 不触 shard 发现
    for i in range(N):
        svc._meta[_sid(i)] = _make_meta(i)
    svc._http = lambda *a, **k: (200, {})  # 不应被 list 路径触达
    return svc


def _seed_readmodel(db_path: str):
    """真实把 230 会话（created/updated 受控）投影进 ``rm_*``；返回 (projector, query)。"""
    created, updated = _plan()
    projector = ReadModelProjector(db_path)
    events = []
    for i in range(N):
        events.append({
            "event_id": f"evt_{i}_c", "aggregate_id": _sid(i), "seq": 0,
            "type": "session.created",
            "data": {"session_id": _sid(i), "agent": "eureka", "created_at_ms": created[i]},
            "appended_at_ms": created[i],
        })
        events.append({
            "event_id": f"evt_{i}_s", "aggregate_id": _sid(i), "seq": 1,
            "type": "session.state_changed",
            "data": {"state": "busy", "version": 1},
            "appended_at_ms": updated[i],
        })
    counts = projector.apply_many(events)
    assert counts["skipped_out_of_order"] == 0, counts
    query = ReadModelQuery(db_path)
    return projector, query


def _wire_readmodel(svc, projector, query):
    svc._readmodel = (projector, query)
    svc._readmodel_enabled = True
    svc._readmodel_catch_up = lambda: (projector, query)  # 只测接线查询面，跳过账本 catch_up


def _ids_uid(rows) -> list[int]:
    out = []
    for row in rows:
        m = re.fullmatch(r"ses_(\d+)", row["session_id"])
        out.append(int(m.group(1)) if m else -1)
    return out


# ---------------------------------------------------------------------------
# 1) 不带 start：历史三参路径逐字不变（签名 + 语义）
# ---------------------------------------------------------------------------


def test_list_sessions_signature_unchanged_no_start_param():
    sig = inspect.signature(R.RouterService.list_sessions)
    params = list(sig.parameters)
    # W6-A（add-only）：新增可选 workspace_root（默认 None → 无该参数行为逐字不变）。
    assert params == ["self", "cursor", "limit", "state_filter", "workspace_root"], params
    assert sig.parameters["workspace_root"].default is None


def test_no_start_first_page_unchanged():
    svc = _build_router()
    page = svc.list_sessions(None, 200, None)
    assert len(page["sessions"]) == 200
    created = [s["created_at_ms"] for s in page["sessions"]]
    assert created == sorted(created, reverse=True)
    assert _ids_uid(page["sessions"]) == list(range(N - 1, N - 201, -1))
    assert page["next_cursor"] is not None
    rest = svc.list_sessions(page["next_cursor"], 200, None)
    assert _ids_uid(rest["sessions"]) == list(range(N - 201, -1, -1))
    assert rest["next_cursor"] is None


# ---------------------------------------------------------------------------
# 2) core 臂：start 严格收窄、无重叠/无空洞、排序不变
# ---------------------------------------------------------------------------


def test_core_arm_start_lower_bound_no_overlap_no_gap(monkeypatch):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    created, updated = _plan()
    start = updated[50]
    inc = svc.list_sessions_start(None, 200, None, start)
    ids = sorted(_ids_uid(inc["sessions"]))
    assert ids == list(range(50, N)), "start 下界须覆盖全部更新方向会话（无空洞）"
    assert not any(u < 50 for u in ids), "updated < start 的会话不得出现（无重叠）"
    for row in inc["sessions"]:
        assert row["updated_at_ms"] >= start
    inc_created = [r["created_at_ms"] for r in inc["sessions"]]
    assert inc_created == sorted(inc_created, reverse=True), "排序契约不变（created DESC）"


def test_core_arm_start_pagination_no_overlap_no_gap(monkeypatch):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    _created, updated = _plan()
    start = updated[0]  # 全部 230 命中 → 跨页
    page1 = svc.list_sessions_start(None, 200, None, start)
    assert len(page1["sessions"]) == 200 and page1["next_cursor"]
    page2 = svc.list_sessions_start(page1["next_cursor"], 200, None, start)
    ids = sorted(_ids_uid(page1["sessions"]) + _ids_uid(page2["sessions"]))
    assert ids == list(range(N)), "两页合并覆盖 0..N-1，无重叠/无空洞"
    assert page2["next_cursor"] is None


# ---------------------------------------------------------------------------
# 3) readmodel 臂（默认源）：真实 rm_* 收窄 + 内存字段补齐
# ---------------------------------------------------------------------------


def test_readmodel_arm_start_narrows_and_enriches(monkeypatch, tmp_path):
    monkeypatch.delenv("EUREKA_SESSION_LIST_SOURCE", raising=False)  # 默认 = readmodel
    svc = _build_router()
    db = str(tmp_path / "truth.db")
    projector, query = _seed_readmodel(db)
    try:
        _wire_readmodel(svc, projector, query)
        _created, updated = _plan()
        start = updated[50]
        inc = svc.list_sessions_start(None, 200, None, start)
        ids = sorted(_ids_uid(inc["sessions"]))
        assert ids == list(range(50, N))
        for row in inc["sessions"]:
            assert row["updated_at_ms"] >= start
            uid = _ids_uid([row])[0]
            # 读面字段由内存行补齐（读模型 rm_session 无 title/parentID/metadata）
            assert row["title"] == f"t{uid}"
            assert row["parentID"] == f"p{uid}"
            assert row["metadata"] == {"k": uid}
            assert "run_start_seq" in row
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 4) fail-closed 回落（读模型不可用/异常 → 内存定向收窄；绝不放宽）
# ---------------------------------------------------------------------------


def test_readmodel_unavailable_falls_back_closed_to_core_start(monkeypatch):
    monkeypatch.delenv("EUREKA_SESSION_LIST_SOURCE", raising=False)
    svc = _build_router()
    svc._readmodel_catch_up = lambda: None  # 读模型不可用
    _created, updated = _plan()
    start = updated[120]
    out = svc.list_sessions_start(None, 200, None, start)
    ids = sorted(_ids_uid(out["sessions"]))
    assert ids == list(range(120, N)), "回落仍带 start（不得放宽为全集）"


def test_readmodel_exception_falls_back_closed(monkeypatch):
    monkeypatch.delenv("EUREKA_SESSION_LIST_SOURCE", raising=False)
    svc = _build_router()

    class _Boom:
        def list_sessions(self, **_kw):
            raise RuntimeError("rm read failed")

    svc._readmodel_catch_up = lambda: (SimpleNamespace(), _Boom())
    _created, updated = _plan()
    start = updated[200]
    out = svc.list_sessions_start(None, 200, None, start)
    ids = sorted(_ids_uid(out["sessions"]))
    assert ids == list(range(200, N))
    assert all(r["updated_at_ms"] >= start for r in out["sessions"])


# ---------------------------------------------------------------------------
# 5) limit / start 非法 → EUREKA_BAD_REQUEST
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("limit", [0, 201, 1000])
def test_limit_out_of_range_rejected(monkeypatch, limit):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    with pytest.raises(R.ExecutionError) as ei:
        svc.list_sessions_start(None, limit, None, 0)
    assert ei.value.status == 400


@pytest.mark.parametrize("bad", [-1, True, "abc", None])
def test_bad_start_rejected(monkeypatch, bad):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    with pytest.raises(R.ExecutionError) as ei:
        svc.list_sessions_start(None, 50, None, bad)
    assert ei.value.status == 400


# ---------------------------------------------------------------------------
# 6) HTTP 路由：不带 start 逐字不变 / 带 start 收窄 / 非法 400
# ---------------------------------------------------------------------------


def _http_get(port: int, path: str):
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read()
        return resp.status, body
    finally:
        conn.close()


def _serve(svc):
    app = H.ExecutionApp(service=svc, pool=_FakePool(),
                         config=SimpleNamespace(aep_control=False, sse_write_timeout_ms=0))
    srv = H.make_server(app, host="127.0.0.1", port=0)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, srv.server_address[1]


def test_http_route_no_start_matches_list_sessions(monkeypatch):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    srv, port = _serve(svc)
    try:
        status, body = _http_get(port, "/session?limit=200")
        assert status == 200
        got = json.loads(body)
        want = svc.list_sessions(None, 200, None)
        assert got == want, "不带 start：HTTP 响应与历史 list_sessions 逐字一致"
    finally:
        srv.shutdown()
        srv.server_close()


def test_http_route_start_narrows(monkeypatch):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    _created, updated = _plan()
    start = updated[100]
    srv, port = _serve(svc)
    try:
        status, body = _http_get(port, f"/session?limit=200&start={start}")
        assert status == 200
        got = json.loads(body)
        ids = sorted(_ids_uid(got["sessions"]))
        assert ids == list(range(100, N))
        assert all(r["updated_at_ms"] >= start for r in got["sessions"])
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize("query,field", [
    ("limit=201", "limit"),
    ("start=abc", "start"),
    ("start=-1", "start"),
])
def test_http_route_bad_query_returns_400(monkeypatch, query, field):
    monkeypatch.setenv("EUREKA_SESSION_LIST_SOURCE", "core")
    svc = _build_router()
    srv, port = _serve(svc)
    try:
        status, body = _http_get(port, f"/session?{query}")
        assert status == 400, (query, status, body[:200])
        payload = json.loads(body)
        assert payload.get("code") == "EUREKA_BAD_REQUEST"
    finally:
        srv.shutdown()
        srv.server_close()
