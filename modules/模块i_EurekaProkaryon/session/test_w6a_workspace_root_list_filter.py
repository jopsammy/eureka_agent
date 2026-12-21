# -*- coding: utf-8 -*-
"""W6-A（add-only）：核 GET /session workspace_root 过滤 + 列表行顶层 workspace_root。

覆盖：
1. 归一化比较语义（trim / 反斜杠→正斜杠 / 去尾斜杠 / 盘符小写 / Windows 全小写）；
2. 有效工程仓优先级：metadata.workspace_root → repo_root → 核默认根（与
   prompt_assembly._repo_root(config) 同源）；展示保留原路径；
3. RouterService.list_sessions / list_sessions_start：同仓命中 / 异仓排除 / 空串返回 [] /
   归一化匹配 / 先过滤后分页与 next_cursor / 绕开 readmodel；无参数路径行含 workspace_root；
4. ExecutionService.list_sessions / list_sessions_no_reclaim / list_sessions_start 同语义；
5. HTTP GET /session：传参过滤 / 空串 200 空表 / reclaim=0 / start= / 无参不变 /
   fake 三参 service 无参兼容、带参 fail-loud；
6. readmodel 合并路径（无过滤）行顶层 workspace_root 补齐。
"""

from __future__ import annotations

import json
import os
import sys
import threading
from http.client import HTTPConnection
from types import SimpleNamespace
from urllib.parse import quote

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api as H  # noqa: E402
import router as R  # noqa: E402
import execution as ex  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import (  # noqa: E402
    ExecutionService,
    SessionState,
    _default_workspace_root,
    _effective_workspace_root,
    _normalize_workspace_key,
)
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

try:
    from readmodel.projector import ReadModelProjector  # noqa: E402
    from readmodel.query import ReadModelQuery  # noqa: E402
except ImportError:  # pragma: no cover - 三命名空间导入面
    from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # type: ignore
    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # type: ignore


# ----------------------------------------------------------- router helpers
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

    def mark_state(self, sid, state):
        return None

    def bind_session(self, sid, shard_id, state=None):
        return None


class _FakePort:
    db_path = None

    def fetch_events(self, **kw):
        return []

    def now_ms(self):
        return 1_700_000_000_000

    def close(self):
        return None


class _DurablePort(_FakePort):
    """按 session_id 提供 durable 首事件（session.created）。"""

    def __init__(self, created_by_sid: dict):
        self._created = dict(created_by_sid)

    def fetch_events(self, *, session_id=None, after_seq=-1, limit=200, **kw):
        row = self._created.get(session_id)
        if row is None:
            return []
        return [row][: int(limit)]


def _make_meta(sid: str, created_ms: int, *, metadata=None, repo_root: str = "",
               state: str = "idle", updated_ms: int | None = None) -> "R.SessionMeta":
    return R.SessionMeta(
        session_id=sid,
        agent="eureka",
        model={"provider": "p", "model_id": "m"},
        created_at_ms=created_ms,
        shard_id="shard_0",
        state=state,
        updated_at_ms=int(created_ms + 1 if updated_ms is None else updated_ms),
        metadata=dict(metadata or {}),
        repo_root=repo_root,
    )


def _build_router(default_root: str, port=None) -> "R.RouterService":
    svc = R.RouterService(
        pool=_FakePool(), port=port or _FakePort(),
        config=SimpleNamespace(repo_root=default_root, instance_id="w6a", port=0),
        controller=None,
    )
    svc.discover_shard_sessions = lambda *a, **k: 0
    return svc


def _seed_readmodel(db_path: str, entries: list[tuple[str, int]]):
    """entries = [(session_id, created_ms), ...]；返回 (projector, query)。"""
    projector = ReadModelProjector(db_path)
    events = []
    for sid, created_ms in entries:
        events.append({
            "event_id": f"evt_{sid}_c", "aggregate_id": sid, "seq": 0,
            "type": "session.created",
            "data": {"session_id": sid, "agent": "eureka", "created_at_ms": created_ms},
            "appended_at_ms": created_ms,
        })
        events.append({
            "event_id": f"evt_{sid}_s", "aggregate_id": sid, "seq": 1,
            "type": "session.state_changed",
            "data": {"state": "busy", "version": 1},
            "appended_at_ms": created_ms + 1,
        })
    counts = projector.apply_many(events)
    assert counts["skipped_out_of_order"] == 0, counts
    return projector, ReadModelQuery(db_path)


def _wire_readmodel(svc, projector, query):
    svc._readmodel = (projector, query)
    svc._readmodel_enabled = True
    svc._readmodel_catch_up = lambda: (projector, query)


def _created_event(sid: str, created_ms: int, *, info_meta=None,
                   top_workspace=None, data_meta=None) -> dict:
    data: dict = {"session_id": sid, "agent": "eureka", "created_at_ms": created_ms}
    info: dict = {"id": sid, "agent": "eureka"}
    if info_meta is not None:
        info["metadata"] = info_meta
    data["info"] = info
    if top_workspace is not None:
        data["workspace_root"] = top_workspace
    if data_meta is not None:
        data["metadata"] = data_meta
    return {
        "event_id": f"evt_{sid}_c", "aggregate_id": sid, "seq": 0,
        "type": "session.created", "data": data,
        "appended_at_ms": created_ms,
    }


def _serve_http(svc):
    _pool = _FakePool()
    _app = H.ExecutionApp(service=svc, pool=_pool,
                          config=SimpleNamespace(aep_control=False, sse_write_timeout_ms=0))
    srv = H.make_server(_app, host="127.0.0.1", port=0)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, srv.server_address[1]


def _http_get(port: int, path: str):
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read()
        return resp.status, body
    finally:
        conn.close()


# ----------------------------------------------------------- execution helpers
def _make_exec_service() -> tuple[ExecutionService, FakeEventPort, ExecConfig]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-w6a-ws", pool=pool)
    config = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-w6a-ws"})
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=object())
    return service, event_port, config


def _create_session(service: ExecutionService, **extra) -> str:
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}}
    body.update(extra)
    status, frame = service.create_session(body)
    assert status == 201, frame
    return frame["session_id"]


# ============================================================ 1. normalization
def test_normalize_workspace_key_semantics():
    assert _normalize_workspace_key("  D:\\Repo\\Sub\\  ") == _normalize_workspace_key("d:/repo/sub")
    assert _normalize_workspace_key("D:/Repo") == "d:/repo"
    assert _normalize_workspace_key("D:\\Repo\\") == _normalize_workspace_key("d:/repo/")
    assert _normalize_workspace_key("") == ""
    assert _normalize_workspace_key("   ") == ""
    # POSIX 根保留为 "/"（单个/多个斜杠归一）
    assert _normalize_workspace_key("/") == "/"
    assert _normalize_workspace_key("///") == "/"
    assert _normalize_workspace_key(" / ") == "/"
    # 盘符根保持既有语义（C:\ → c:），与 POSIX 根区分
    assert _normalize_workspace_key("C:\\") == "c:"
    assert _normalize_workspace_key("C:/") == "c:"
    # 大小写：盘符路径始终全小写；POSIX 仅 Windows 平台全小写
    assert _normalize_workspace_key("C:\\Foo\\Bar") == "c:/foo/bar"
    if os.name == "nt":
        assert _normalize_workspace_key("/Foo/Bar") == "/foo/bar"
    else:
        assert _normalize_workspace_key("/Foo/Bar") == "/Foo/Bar"


# ============================================================ 2. effective root
def test_effective_workspace_root_priority_and_display():
    assert _effective_workspace_root({"workspace_root": "D:\\Meta\\"}, "D:\\Repo", "D:\\Default") == "D:\\Meta\\"
    assert _effective_workspace_root({}, "D:\\Repo", "D:\\Default") == "D:\\Repo"
    assert _effective_workspace_root({"workspace_root": ""}, "", "D:\\Default") == "D:\\Default"
    assert _effective_workspace_root({}, "", "D:\\Default") == "D:\\Default"


def test_session_rows_top_level_workspace_root_priority():
    default_root = "D:\\DefaultRepo"
    meta_meta = _make_meta("ses_ws_meta", 1, metadata={"workspace_root": "D:\\Meta\\"},
                           repo_root="D:\\Repo")
    row_meta = meta_meta.list_row()
    assert row_meta["workspace_root"] == "D:\\Meta\\"
    meta_repo = _make_meta("ses_ws_repo", 2, repo_root="D:\\Repo\\")
    assert meta_repo.list_row()["workspace_root"] == "D:\\Repo\\"
    meta_default = _make_meta("ses_ws_default", 3)
    meta_default.workspace_root_default = default_root
    assert meta_default.list_row()["workspace_root"] == default_root


def test_default_workspace_root_matches_prompt_assembly(tmp_path):
    from prompt_assembly import _repo_root
    cfg = SimpleNamespace(repo_root=str(tmp_path))
    assert _default_workspace_root(cfg) == str(_repo_root(cfg))
    assert _default_workspace_root(None) == str(_repo_root(None))


# ============================================================ 3. router filter
def test_router_workspace_filter_posix_root_matches_root_only(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    svc._meta["ses_root"] = _make_meta("ses_root", 10, metadata={"workspace_root": "/"})
    svc._meta["ses_other"] = _make_meta("ses_other", 20, metadata={"workspace_root": "D:\\Repo"})
    svc._readmodel_catch_up = lambda: None
    for query in ("/", "///", " / "):
        page = svc.list_sessions(None, 50, None, workspace_root=query)
        assert [r["session_id"] for r in page["sessions"]] == ["ses_root"], query
    assert svc.list_sessions(None, 50, None, workspace_root="")["sessions"] == []
    assert svc.list_sessions(None, 50, None, workspace_root="D:\\Repo\\Other")["sessions"] == []


def test_router_workspace_filter_match_missing_empty_and_normalization(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    svc._meta["ses_a"] = _make_meta("ses_a", 10, metadata={"workspace_root": "D:\\Repo\\A\\"})
    svc._meta["ses_b"] = _make_meta("ses_b", 20, repo_root="D:\\Repo\\B")
    svc._meta["ses_d"] = _make_meta("ses_d", 30)

    # 同仓命中（归一化：大小写/斜杠/尾斜杠/盘符）
    page = svc.list_sessions(None, 50, None, workspace_root="d:/repo/a")
    assert [r["session_id"] for r in page["sessions"]] == ["ses_a"]
    assert page["sessions"][0]["workspace_root"] == "D:\\Repo\\A\\"

    # 异仓排除
    page_b = svc.list_sessions(None, 50, None, workspace_root="D:\\Repo\\B")
    assert [r["session_id"] for r in page_b["sessions"]] == ["ses_b"]

    # 默认根兜底命中缺失 workspace 的会话
    page_d = svc.list_sessions(None, 50, None, workspace_root=default_root)
    assert [r["session_id"] for r in page_d["sessions"]] == ["ses_d"]
    assert page_d["sessions"][0]["workspace_root"] == default_root

    # 空串：归一化后匹配不到任何行（空列表，不 400）
    assert svc.list_sessions(None, 50, None, workspace_root="") == {
        "sessions": [], "next_cursor": None}

    # 缺失 workspace 不匹配异仓
    assert svc.list_sessions(None, 50, None, workspace_root="D:\\Repo\\Other")["sessions"] == []


def test_router_workspace_filter_first_then_paginate_and_bypass_readmodel(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    # 交错时间：A 4 条 + B 3 条
    for i in range(7):
        sid = f"ses_{i:02d}"
        ws = "D:\\Repo\\A" if i % 2 == 0 else "D:\\Repo\\B"
        svc._meta[sid] = _make_meta(sid, 1000 + i * 10,
                                    metadata={"workspace_root": ws})
    svc._readmodel_catch_up = lambda: None  # readmodel 不可用 → 回落内存 _meta

    p1 = svc.list_sessions(None, 2, None, workspace_root="d:/repo/a")
    assert [r["session_id"] for r in p1["sessions"]] == ["ses_06", "ses_04"]
    assert p1["next_cursor"] is not None
    p2 = svc.list_sessions(p1["next_cursor"], 2, None, workspace_root="d:/repo/a")
    assert [r["session_id"] for r in p2["sessions"]] == ["ses_02", "ses_00"]
    assert p2["next_cursor"] is None
    assert all(r["workspace_root"] == "D:\\Repo\\A" for r in p1["sessions"] + p2["sessions"])


def test_router_list_sessions_start_workspace_filter_and_state(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    svc._meta["ses_a1"] = _make_meta("ses_a1", 10, updated_ms=50,
                                     metadata={"workspace_root": "D:\\Repo\\A"}, state="idle")
    svc._meta["ses_a2"] = _make_meta("ses_a2", 20, updated_ms=5,
                                     metadata={"workspace_root": "D:\\Repo\\A"}, state="idle")
    svc._meta["ses_b1"] = _make_meta("ses_b1", 30, updated_ms=60,
                                     metadata={"workspace_root": "D:\\Repo\\B"}, state="idle")
    svc._readmodel_catch_up = lambda: None  # readmodel 不可用 → 回落内存 _meta

    out = svc.list_sessions_start(None, 50, None, 10, workspace_root="d:/repo/a")
    assert [r["session_id"] for r in out["sessions"]] == ["ses_a1"]
    out_state = svc.list_sessions_start(None, 50, "busy", 0, workspace_root="d:/repo/a")
    assert out_state["sessions"] == []


def test_router_no_filter_keeps_rows_and_includes_workspace_root(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    svc._meta["ses_a"] = _make_meta("ses_a", 10, metadata={"workspace_root": "D:\\Repo\\A"})
    svc._meta["ses_b"] = _make_meta("ses_b", 20)
    svc._readmodel_catch_up = lambda: None
    rows = svc.list_sessions(None, 50, None)["sessions"]
    by_id = {r["session_id"]: r for r in rows}
    assert set(by_id) == {"ses_a", "ses_b"}
    assert by_id["ses_a"]["workspace_root"] == "D:\\Repo\\A"
    assert by_id["ses_b"]["workspace_root"] == default_root


def test_router_readmodel_merge_carries_workspace_root(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    svc._meta["ses_rm"] = _make_meta("ses_rm", 10, metadata={"workspace_root": "D:\\Repo\\RM"})

    class _Query:
        def list_sessions(self, **_kw):
            return {"sessions": [{"session_id": "ses_rm", "state": "idle"}], "next_cursor": None}

    svc._readmodel_catch_up = lambda: (SimpleNamespace(), _Query())
    rows = svc.list_sessions(None, 50, None)["sessions"]
    assert rows[0]["session_id"] == "ses_rm"
    assert rows[0]["workspace_root"] == "D:\\Repo\\RM"


# ============================================ 3b. readmodel/durable 全量对抗
def _seed_durable_readmodel(tmp_path, count: int):
    """readmodel 230 会话 + durable created 事件（metadata/repo_root/默认 三源）。"""
    default_root = str(tmp_path / "default_repo")
    entries = [(f"ses_durable_{i:04d}", 1_000_000 + i * 10) for i in range(count)]
    created_by_sid = {}
    for i, (sid, created_ms) in enumerate(entries):
        if i % 3 == 0:
            created_by_sid[sid] = _created_event(
                sid, created_ms,
                info_meta={"workspace_root": "D:\\Repo\\A"},
                top_workspace="D:\\Repo\\B")  # metadata 优先 → A
        elif i % 3 == 1:
            created_by_sid[sid] = _created_event(
                sid, created_ms, top_workspace="D:\\Repo\\B")
        else:
            created_by_sid[sid] = _created_event(sid, created_ms)
    projector, query = _seed_readmodel(str(tmp_path / "rm.db"), entries)
    port = _DurablePort(created_by_sid)
    svc = _build_router(default_root, port=port)
    _wire_readmodel(svc, projector, query)
    return svc, entries, default_root, projector, query


def test_filtered_enumerates_all_readmodel_pages_with_empty_meta(tmp_path):
    count = 230  # > 单页 200，跨至少 2 页
    svc, entries, default_root, projector, query = _seed_durable_readmodel(tmp_path, count)
    try:
        assert svc._meta == {}, "对抗前提：内存 _meta 为空，durable-only 全量"
        # A 仓总数（metadata 优先）：i % 3 == 0
        expected_a = {f"ses_durable_{i:04d}" for i in range(count) if i % 3 == 0}
        assert len(expected_a) == 77
        # 单次大页应返回全部 77（只翻第一页会漏掉第二页的 A 会话）
        page = svc.list_sessions(None, 200, None, workspace_root="d:/repo/a")
        got_a = {r["session_id"] for r in page["sessions"]}
        assert got_a == expected_a
        assert page["next_cursor"] is None
        assert all(r["workspace_root"] == "D:\\Repo\\A" for r in page["sessions"])
        # 过滤后分页 + next_cursor 正确（每页 10，跨多页取全）
        collected: list[str] = []
        cursor = None
        pages = 0
        while True:
            out = svc.list_sessions(cursor, 10, None, workspace_root="D:/Repo/A")
            pages += 1
            collected.extend(r["session_id"] for r in out["sessions"])
            assert all(r["session_id"] in expected_a for r in out["sessions"])
            cursor = out["next_cursor"]
            if not cursor:
                break
            assert pages < 50
        assert collected == sorted(expected_a, reverse=True), "排序/游标契约不变"
        assert pages == 8  # ceil(77/10) == 8
        # B 仓（repo_root 源）与默认仓严格区分
        expected_b = {f"ses_durable_{i:04d}" for i in range(count) if i % 3 == 1}
        page_b = svc.list_sessions(None, 200, None, workspace_root="D:\\Repo\\B")
        assert {r["session_id"] for r in page_b["sessions"]} == expected_b
        assert all(r["workspace_root"] == "D:\\Repo\\B" for r in page_b["sessions"])
        expected_default = {f"ses_durable_{i:04d}" for i in range(count) if i % 3 == 2}
        page_d = svc.list_sessions(None, 200, None, workspace_root=default_root)
        assert {r["session_id"] for r in page_d["sessions"]} == expected_default
        assert all(r["workspace_root"] == default_root for r in page_d["sessions"])
    finally:
        query.close()
        projector.close()


def test_filtered_merges_meta_not_in_readmodel(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc, entries, _default_root, projector, query = _seed_durable_readmodel(tmp_path, 3)
    try:
        svc._meta["ses_meta_only"] = _make_meta(
            "ses_meta_only", 9_999_999, metadata={"workspace_root": "D:\\Repo\\M"})
        out = svc.list_sessions(None, 50, None, workspace_root="D:\\Repo\\M")
        assert [r["session_id"] for r in out["sessions"]] == ["ses_meta_only"]
        assert out["sessions"][0]["workspace_root"] == "D:\\Repo\\M"
    finally:
        query.close()
        projector.close()


def test_readmodel_unavailable_or_error_filter_falls_back_to_meta(tmp_path):
    default_root = str(tmp_path / "default_repo")
    svc = _build_router(default_root)
    svc._meta["ses_a"] = _make_meta("ses_a", 10, metadata={"workspace_root": "D:\\Repo\\A"})
    svc._meta["ses_b"] = _make_meta("ses_b", 20, metadata={"workspace_root": "D:\\Repo\\B"})
    svc._readmodel_catch_up = lambda: None  # readmodel 关闭/不可用
    out = svc.list_sessions(None, 50, None, workspace_root="D:\\Repo\\A")
    assert [r["session_id"] for r in out["sessions"]] == ["ses_a"]

    class _BoomQuery:
        def list_sessions(self, **_kw):
            raise RuntimeError("rm read failed")

    svc._readmodel_catch_up = lambda: (SimpleNamespace(), _BoomQuery())
    out_b = svc.list_sessions(None, 50, None, workspace_root="D:\\Repo\\B")
    assert [r["session_id"] for r in out_b["sessions"]] == ["ses_b"]


def test_no_param_readmodel_rows_include_effective_workspace(tmp_path):
    default_root = str(tmp_path / "default_repo")
    entries = [(f"ses_row_{i}", 1000 + i * 10) for i in range(5)]
    created_by_sid = {
        "ses_row_0": _created_event(
            "ses_row_0", 1000,
            info_meta={"workspace_root": "D:\\Repo\\Meta"},
            top_workspace="D:\\Repo\\Repo"),  # metadata 优先
        "ses_row_1": _created_event("ses_row_1", 1010, top_workspace="D:\\Repo\\Repo"),
        "ses_row_2": _created_event("ses_row_2", 1020),
        "ses_row_3": _created_event("ses_row_3", 1030, data_meta={"workspace_root": "D:\\Repo\\Data"}),
        # ses_row_4 缺 durable 事件 → 失败降级默认根（不伪造错值）
    }
    projector, query = _seed_readmodel(str(tmp_path / "rm_row.db"), entries)
    svc = _build_router(default_root, port=_DurablePort(created_by_sid))
    _wire_readmodel(svc, projector, query)
    try:
        assert svc._meta == {}
        rows = {r["session_id"]: r for r in svc.list_sessions(None, 50, None)["sessions"]}
        assert set(rows) == {sid for sid, _ in entries}
        assert rows["ses_row_0"]["workspace_root"] == "D:\\Repo\\Meta"
        assert rows["ses_row_1"]["workspace_root"] == "D:\\Repo\\Repo"
        assert rows["ses_row_2"]["workspace_root"] == default_root
        assert rows["ses_row_3"]["workspace_root"] == "D:\\Repo\\Data"
        assert rows["ses_row_4"]["workspace_root"] == default_root
    finally:
        query.close()
        projector.close()


# ============================================================ 4. execution filter
def test_execution_list_rows_and_workspace_filter(tmp_path):
    service, _port, config = _make_exec_service()
    dir_a = tmp_path / "repo_a"
    dir_b = tmp_path / "repo_b"
    dir_a.mkdir()
    dir_b.mkdir()
    sid_a = _create_session(service, location={"directory": str(dir_a)})
    sid_b = _create_session(service, metadata={"workspace_root": str(dir_b)})
    sid_def = _create_session(service)

    rows = {r["session_id"]: r for r in service.list_sessions(None, 200, None)["sessions"]}
    assert rows[sid_a]["workspace_root"] == str(dir_a)
    assert rows[sid_b]["workspace_root"] == str(dir_b)
    assert rows[sid_def]["workspace_root"] == str(ex._repo_root(config))
    assert set(rows) == {sid_a, sid_b, sid_def}

    # 同仓 / 归一化（尾斜杠 + 斜杠转换）
    query_a = str(dir_a).replace("\\", "/") + "/"
    page = service.list_sessions(None, 200, None, workspace_root=query_a)
    assert [r["session_id"] for r in page["sessions"]] == [sid_a]
    if os.name == "nt":
        page_upper = service.list_sessions(None, 200, None,
                                           workspace_root=str(dir_a).upper())
        assert [r["session_id"] for r in page_upper["sessions"]] == [sid_a]

    # 空串 → 空列表
    assert service.list_sessions(None, 200, None, workspace_root="") == {
        "sessions": [], "next_cursor": None}

    # no_reclaim / start 分支同样支持过滤
    assert [r["session_id"] for r in service.list_sessions_no_reclaim(
        None, 200, None, workspace_root=str(dir_b))["sessions"]] == [sid_b]
    start_out = service.list_sessions_start(None, 200, None, 0, workspace_root=str(dir_a))
    assert [r["session_id"] for r in start_out["sessions"]] == [sid_a]


def test_execution_workspace_filter_before_pagination(tmp_path):
    service, _port, _config = _make_exec_service()
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    dir_a.mkdir()
    dir_b.mkdir()
    a_ids = [_create_session(service, location={"directory": str(dir_a)}) for _ in range(2)]
    _create_session(service, location={"directory": str(dir_b)})
    p1 = service.list_sessions(None, 1, None, workspace_root=str(dir_a))
    assert len(p1["sessions"]) == 1 and p1["sessions"][0]["session_id"] in a_ids
    assert p1["next_cursor"] is not None
    p2 = service.list_sessions(p1["next_cursor"], 1, None, workspace_root=str(dir_a))
    assert len(p2["sessions"]) == 1 and p2["sessions"][0]["session_id"] in a_ids
    assert p2["sessions"][0]["session_id"] != p1["sessions"][0]["session_id"]
    assert p2["next_cursor"] is None


# ============================================================ 5. http_api
def test_http_session_workspace_root_param(tmp_path):
    service, _port, _config = _make_exec_service()
    dir_a = tmp_path / "http_a"
    dir_b = tmp_path / "http_b"
    dir_a.mkdir()
    dir_b.mkdir()
    sid_a = _create_session(service, location={"directory": str(dir_a)})
    sid_b = _create_session(service, location={"directory": str(dir_b)})
    srv, port = _serve_http(service)
    try:
        # 无参数：全量，行含 workspace_root
        status, body = _http_get(port, "/session?limit=200")
        assert status == 200
        all_rows = json.loads(body)["sessions"]
        assert {r["session_id"] for r in all_rows} == {sid_a, sid_b}
        assert all(isinstance(r.get("workspace_root"), str) and r["workspace_root"]
                   for r in all_rows)

        # 传 workspace_root：只返同仓
        status, body = _http_get(
            port, f"/session?limit=200&workspace_root={quote(str(dir_a), safe='')}")
        assert status == 200
        rows = json.loads(body)["sessions"]
        assert [r["session_id"] for r in rows] == [sid_a]

        # 空串：200 空表（不 400 崩）
        status, body = _http_get(port, "/session?limit=200&workspace_root=")
        assert status == 200
        assert json.loads(body)["sessions"] == []

        # reclaim=0 分支
        status, body = _http_get(
            port, f"/session?limit=200&reclaim=0&workspace_root={quote(str(dir_b), safe='')}")
        assert status == 200
        assert [r["session_id"] for r in json.loads(body)["sessions"]] == [sid_b]

        # start 分支
        status, body = _http_get(
            port, f"/session?limit=200&start=0&workspace_root={quote(str(dir_b), safe='')}")
        assert status == 200
        assert [r["session_id"] for r in json.loads(body)["sessions"]] == [sid_b]
    finally:
        srv.shutdown()
        srv.server_close()


def test_http_fake_three_arg_service_compat_and_fail_loud():
    class _FakeSvc:
        def note_rejection(self):
            return None

        def list_sessions(self, cursor, limit, state_filter):
            return {"sessions": [], "next_cursor": None}

    srv, port = _serve_http(_FakeSvc())
    try:
        status, body = _http_get(port, "/session?limit=50")
        assert status == 200
        assert json.loads(body) == {"sessions": [], "next_cursor": None}

        status, body = _http_get(port, "/session?limit=50&workspace_root=D%3A%5CRepo")
        assert status == 400
        payload = json.loads(body)
        assert payload.get("code") == "EUREKA_BAD_REQUEST", payload
    finally:
        srv.shutdown()
        srv.server_close()
