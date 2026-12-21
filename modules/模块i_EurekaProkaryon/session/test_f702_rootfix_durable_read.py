"""BP-1（P0）prokaryon 核读面回落持久层 —— 红先证（F702 S2 root-fix · leaf A）。

根因（`20261129_模块i_核重启会话读面回落持久层.md`）：核重启 / shard 淘汰后内存
``_meta`` 清空，plain 读路径（``/session`` / ``/session/{id}`` / ``/session/{id}/message``）
既不查 durable 账本也不查已物化的 ``rm_*``，于是「会话消失 / 404」。

本文件钉接线层（真 sqlite ``rm_*`` + 内存 ``_meta`` 清空）：

1. ``list_sessions`` 在 ``_meta`` 清空后仍从 ``rm_*`` 列出 durable 会话，排序 / 分页不破；
2. ``state(unknown)`` 仍 404（``EUREKA_SESSION_NOT_FOUND``）；
3. ``state(durable_only)`` 返回 frame，且**不写终态**（读路径不得调 ``request_terminal``）；
4. ``messages(durable_only)`` 返回历史（text 可见）；``messages(unknown)`` 仍 404。

机制等价：``RouterService`` 直连真实 ``ReadModelQuery``（真实 sqlite ``rm_*``）+ 账本只读
端口替身（``fetch_events``）；修复前 RED，修复后 GREEN。
"""

from __future__ import annotations

import json
import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import router as R  # noqa: E402

try:
    from readmodel.projector import ReadModelProjector  # noqa: E402
    from readmodel.query import ReadModelQuery  # noqa: E402
except ImportError:  # pragma: no cover - 三命名空间导入面
    from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # type: ignore
    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # type: ignore

BASE_MS = 1_700_000_000_000
SPAN = 1000
UNKNOWN_SID = "ses_000000000000000000000999"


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


class _FakePort:
    """账本只读端口替身（仅 ``fetch_events``）；写口显式记录以便断言「读路径不写终态」。"""

    db_path = None

    def __init__(self, events):
        self._events = list(events)
        self.request_terminal_calls = []
        self.release_calls = []

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        rows = sorted(self._events, key=lambda row: (str(row["aggregate_id"]), int(row["seq"])))
        if session_id is not None:
            rows = [row for row in rows if row["aggregate_id"] == session_id]
        if after_seq is not None and int(after_seq) >= 0:
            rows = [row for row in rows if int(row["seq"]) > int(after_seq)]
        return rows[: int(limit)]

    def get_lease(self, session_id):
        return None

    def request_terminal(self, **kwargs):
        self.request_terminal_calls.append(kwargs)
        raise AssertionError("读路径不得写终态（request_terminal 不应被调用）")

    def release(self, **kwargs):
        self.release_calls.append(kwargs)

    def close(self):
        return None


def _sid(i: int) -> str:
    return f"ses_{i:024d}"


def _seed_readmodel(db_path: str, specs):
    """把 (session.created + message.user) 投影进真 sqlite ``rm_*``；返回 (projector, query, events)。"""
    projector = ReadModelProjector(db_path)
    events = []
    for i, (_created_ms, texts) in enumerate(specs):
        sid = _sid(i)
        created_ms = BASE_MS + i * SPAN
        seq = 0
        events.append({
            "event_id": f"evt_{i}_{seq}",
            "aggregate_id": sid,
            "seq": seq,
            "type": "session.created",
            "data": {
                "session_id": sid,
                "agent": "eureka",
                "created_at_ms": created_ms,
                "title": f"t{i}",
                "parentID": "",
            },
            "appended_at_ms": created_ms,
        })
        for k, text in enumerate(texts):
            seq += 1
            events.append({
                "event_id": f"evt_{i}_{seq}",
                "aggregate_id": sid,
                "seq": seq,
                "type": "message.user",
                "data": {"message_id": f"msg_{i}_{k}", "text": text, "seq": seq},
                "appended_at_ms": created_ms + seq,
            })
    counts = projector.apply_many(events)
    assert counts["skipped_out_of_order"] == 0, counts
    query = ReadModelQuery(db_path)
    return projector, query, events


def _build_svc(monkeypatch, tmp_path, specs):
    """建 RouterService：内存 ``_meta`` 清空（模拟核重启 / shard 淘汰）+ 真 ``rm_*`` 已物化。"""
    monkeypatch.delenv("EUREKA_ROUTER_READMODEL", raising=False)
    monkeypatch.delenv("EUREKA_READMODEL_DB", raising=False)
    monkeypatch.delenv("EUREKA_TRUTH_DB", raising=False)
    projector, query, events = _seed_readmodel(str(tmp_path / "truth.db"), specs)
    port = _FakePort(events)
    svc = R.RouterService(
        pool=_FakePool(), port=port,
        config=SimpleNamespace(instance_id="f702", instance_offset=0, port=0), controller=None)
    svc._readmodel = (projector, query)
    svc._readmodel_enabled = True
    svc._readmodel_catch_up = lambda: (projector, query)  # 只测接线查询面，跳过账本 catch_up
    svc._meta.clear()  # 核重启：内存态全丢
    return svc, port, projector, query


# ---------------------------------------------------------------------------
# 1) list_sessions：内存清空后仍从 rm_* 列出 durable 会话（排序 / 分页不破）
# ---------------------------------------------------------------------------


def test_list_sessions_lists_durable_after_meta_cleared(monkeypatch, tmp_path):
    specs = [(0, ["seed"]) for _ in range(5)]
    svc, _port, projector, query = _build_svc(monkeypatch, tmp_path, specs)
    try:
        assert svc._meta == {}, "器械自检：内存 _meta 必须为空"
        page1 = svc.list_sessions(None, 2, None)
        assert len(page1["sessions"]) == 2, page1
        created = [row["created_at_ms"] for row in page1["sessions"]]
        assert created == sorted(created, reverse=True), "created_at_ms DESC 排序不破"
        assert page1["sessions"][0]["session_id"] == _sid(4)
        assert page1["next_cursor"] is not None
        page2 = svc.list_sessions(page1["next_cursor"], 2, None)
        ids = [row["session_id"] for row in page1["sessions"] + page2["sessions"]]
        assert ids == [_sid(4), _sid(3), _sid(2), _sid(1)], f"分页无重叠/无空洞，实际={ids}"
        assert svc._meta == {}, "list 是只读路径：不得重建内存 meta"
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 2) state(unknown) 仍 404
# ---------------------------------------------------------------------------


def test_state_unknown_still_404(monkeypatch, tmp_path):
    svc, _port, projector, query = _build_svc(monkeypatch, tmp_path, [(0, ["only"])])
    try:
        with pytest.raises(R.ExecutionError) as ei:
            svc.state(UNKNOWN_SID)
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
        assert ei.value.status == 404, ei.value.status
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 3) state(durable_only) 返回 frame，且不写终态
# ---------------------------------------------------------------------------


def test_state_durable_only_returns_frame_without_terminal_write(monkeypatch, tmp_path):
    svc, port, projector, query = _build_svc(monkeypatch, tmp_path, [(0, ["seed"])])
    try:
        sid = _sid(0)
        frame = svc.state(sid)
        assert frame["session_id"] == sid
        assert frame["state"] == "idle", frame["state"]
        assert frame["version"] == 0 and frame["seq"] == 0, frame
        assert frame["title"] == "t0", frame
        for key in ("session_id", "state", "version", "seq", "fencing_token",
                    "executor_shard_id", "executor_pid", "active_message_id",
                    "terminal_reason", "terminal_event_id", "terminal_transaction_id",
                    "terminal_accepted_at", "updated_at_ms", "title", "parentID",
                    "metadata", "run_start_seq"):
            assert key in frame, f"frame 缺键 {key}"
        assert port.request_terminal_calls == [], "读路径不得写终态"
        # W1（2026-12-15）：合成 meta 缓存回 self._meta（只读态 recovered_from="durable"；
        # 失效 = rm seq 前进 / TTL），不再每次读重拉 binding/created；不得变成可写 live meta。
        assert sid in svc._meta and svc._meta[sid].recovered_from == "durable"
        assert svc._meta[sid].shard_id == ""
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 4) messages：durable_only 返回历史；unknown 仍 404
# ---------------------------------------------------------------------------


def test_messages_durable_only_and_unknown_404(monkeypatch, tmp_path):
    svc, _port, projector, query = _build_svc(monkeypatch, tmp_path, [(0, ["nonce-alpha", "nonce-beta"])])
    try:
        sid = _sid(0)
        view = svc.messages(sid, -1, 200)
        assert view["session_id"] == sid
        blob = json.dumps(view, ensure_ascii=False)
        assert "nonce-alpha" in blob and "nonce-beta" in blob, blob
        with pytest.raises(R.ExecutionError) as ei:
            svc.messages(UNKNOWN_SID, -1, 200)
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
        assert ei.value.status == 404, ei.value.status
    finally:
        query.close()
        projector.close()


# ---------------------------------------------------------------------------
# 5) `EUREKA_ROUTER_READMODEL=0`：fail-open 回旧内存路径（durable 不参与）
# ---------------------------------------------------------------------------


def test_readmodel_disabled_keeps_old_memory_path(monkeypatch, tmp_path):
    svc, _port, projector, query = _build_svc(monkeypatch, tmp_path, [(0, ["seed"])])
    try:
        monkeypatch.setenv("EUREKA_ROUTER_READMODEL", "0")
        svc._readmodel_enabled = False
        svc._readmodel_catch_up = lambda: None  # 关闭态 = readmodel 不可用（fail-open）
        assert svc.list_sessions(None, 10, None)["sessions"] == [], "关闭后只列内存（空）"
        with pytest.raises(R.ExecutionError) as ei:
            svc.state(_sid(0))
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
        with pytest.raises(R.ExecutionError) as ei2:
            svc.messages(_sid(0), -1, 200)
        assert ei2.value.code == "EUREKA_SESSION_NOT_FOUND", ei2.value.code
    finally:
        query.close()
        projector.close()
