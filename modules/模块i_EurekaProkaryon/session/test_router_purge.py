"""router.purge · 整会话物理硬删：级联 / 跨 shard / 冷面接线 / in-flight 409 / 部分失败。"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from errors import ExecutionError  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

ROOT = "ses_" + "a" * 20
CHILD = "ses_" + "b" * 20
GRAND = "ses_" + "c" * 20


class _FakePool:
    def __init__(self) -> None:
        self._dead: set[str] = set()

    def refresh(self) -> None:
        return None

    def dead_shards(self) -> set[str]:
        return set(self._dead)

    def alive_shards(self) -> set[str]:
        return {"shard-1", "shard-2"} - set(self._dead)

    def place(self, session_id: str) -> str:
        return "shard-1"

    def shard_of(self, session_id: str) -> str:
        return "shard-1"

    def bind_session(self, *args, **kwargs) -> None:
        return None

    def mark_state(self, *args, **kwargs) -> None:
        return None

    def migrate_session(self, *args, **kwargs) -> None:
        return None

    def shard_port(self, shard_id: str) -> int:
        return 12345

    def shard_serviceable(self, *args, **kwargs) -> bool:
        return True

    def mark_dead(self, shard_id: str) -> None:
        self._dead.add(shard_id)


class _FakeCold:
    def __init__(self, fail: set[str] | None = None) -> None:
        self.purged: list[str] = []
        self._fail = fail or set()

    def purge_session(self, session_id: str) -> dict:
        self.purged.append(session_id)
        if session_id in self._fail:
            raise RuntimeError("cold boom")
        return {"removed_events": 1}


class _FakeTxn:
    def __init__(self, open_sids=()) -> None:
        self.purged: list[str] = []
        self._open = [{"session_id": str(sid)} for sid in open_sids]

    def list_open(self, limit: int = 100):
        return list(self._open)

    def purge_session(self, session_id: str) -> dict:
        self.purged.append(session_id)
        return {"removed_transactions": 1, "removed_targets": 0}


def _meta(sid: str, shard: str, parent: str = "") -> SessionMeta:
    return SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"},
                       created_at_ms=0, shard_id=shard, parent_id=parent)


def _router(monkeypatch, http_result, tmp_path, *, with_meta=True):
    pool = _FakePool()
    router = RouterService(pool=pool, port=SimpleNamespace(), config=SimpleNamespace())
    router._terminal_txn_path = str(tmp_path / "terminal_txn.db")
    sid = ROOT
    if with_meta:
        with router._lock:
            router._meta[sid] = _meta(sid, "shard-1")
    calls: list[tuple[str, str, str]] = []

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        calls.append((shard_id, method, path))
        return http_result

    monkeypatch.setattr(router, "_http", fake_http)
    return router, sid, calls


def _multi_router(monkeypatch, tmp_path, *, answers=None):
    """根 shard-1 / 子 shard-2 / 孙 shard-2（同 shard 相邻），记录 DELETE 顺序。"""
    pool = _FakePool()
    router = RouterService(pool=pool, port=SimpleNamespace(), config=SimpleNamespace())
    router._terminal_txn_path = str(tmp_path / "terminal_txn.db")
    with router._lock:
        router._meta[ROOT] = _meta(ROOT, "shard-1")
        router._meta[CHILD] = _meta(CHILD, "shard-2", parent=ROOT)
        router._meta[GRAND] = _meta(GRAND, "shard-2", parent=CHILD)
    answers = answers or {}
    calls: list[tuple[str, str, str]] = []

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        calls.append((shard_id, method, path))
        if method != "DELETE":
            return 200, {}
        if shard_id in answers:
            return answers[shard_id]
        sid = path.rsplit("/", 1)[-1]
        return 200, {"ok": True, "session_id": sid, "purged": [sid], "removed_events": 1}

    monkeypatch.setattr(router, "_http", fake_http)
    return router, calls


def test_purge_forwards_and_invalidates(monkeypatch, tmp_path):
    payload = {"ok": True, "session_id": ROOT, "already_absent": False,
               "purged": [ROOT], "removed_events": 3}
    router, sid, calls = _router(monkeypatch, (200, payload), tmp_path)
    fake_txn = _FakeTxn()
    router._terminal_txn = fake_txn
    fake_cold = _FakeCold()
    router.set_cold_plane(fake_cold)
    invalidated = {"n": 0}
    monkeypatch.setattr(router, "_invalidate_readmodel_after_rewind",
                        lambda: invalidated.__setitem__("n", invalidated["n"] + 1))
    status, body = router.purge_session(sid)
    assert status == 200
    assert ("shard-1", "DELETE", f"/session/{sid}") in calls
    assert body["purged"] == [sid] and body["removed_events"] == 3
    assert invalidated["n"] == 1
    assert fake_cold.purged == [sid]
    assert fake_txn.purged == [sid]


def test_purge_cross_shard_children_before_root_and_cleanup(monkeypatch, tmp_path):
    router, calls = _multi_router(monkeypatch, tmp_path)
    fake_cold = _FakeCold()
    router.set_cold_plane(fake_cold)
    fake_txn = _FakeTxn()
    router._terminal_txn = fake_txn

    status, body = router.purge_session(ROOT)
    assert status == 200, body
    deletes = [(shard, path) for shard, method, path in calls if method == "DELETE"]
    # 子 shard 先于根 shard；同 shard 只删最上层子（shard 内部级联）。
    assert deletes[0] == ("shard-2", f"/session/{CHILD}")
    assert deletes[-1] == ("shard-1", f"/session/{ROOT}")
    assert set(body["purged"]) == {ROOT, CHILD, GRAND}
    # 无附件时成功 merged 仍显式含空数组。
    assert body["attachments"] == []
    # purged 全部 id（含子/孙）清控制面 + 冷面。
    assert set(fake_txn.purged) == {ROOT, CHILD, GRAND}
    assert set(fake_cold.purged) == {ROOT, CHILD, GRAND}


def test_purge_child_inflight_blocks_all(monkeypatch, tmp_path):
    router, calls = _multi_router(monkeypatch, tmp_path)
    router._terminal_txn = _FakeTxn(open_sids=[CHILD])
    status, body = router.purge_session(ROOT)
    assert status == 409 and body["error"]["code"] == "EUREKA_PURGE_INFLIGHT"
    assert body["error"]["blocking_sessions"] == [CHILD]
    assert calls == []  # 未删任何（根也未删）


def test_purge_cold_not_started_records_residual(monkeypatch, tmp_path):
    router, _calls = _multi_router(monkeypatch, tmp_path)
    router._terminal_txn = _FakeTxn()
    router.set_cold_plane(None)
    status, body = router.purge_session(ROOT)
    assert status == 200
    residual = {row["session_id"]: row["error"] for row in body["cold_residual"]}
    assert set(residual) == {ROOT, CHILD, GRAND}
    assert all(err == "cold_not_started" for err in residual.values())


def test_purge_cross_shard_failure_partial_keeps_root(monkeypatch, tmp_path):
    router, calls = _multi_router(
        monkeypatch, tmp_path,
        answers={"shard-2": (503, {"error": {"code": "EUREKA_NOT_READY"}})})
    router._terminal_txn = _FakeTxn()
    status, body = router.purge_session(ROOT)
    assert status >= 400
    assert body["partial"] is True
    assert body["failed_session_id"] == CHILD
    # 根未删（可重试）。
    assert ("shard-1", "DELETE", f"/session/{ROOT}") not in calls


def test_purge_cold_failure_is_residual_not_fatal(monkeypatch, tmp_path):
    router, _calls = _multi_router(monkeypatch, tmp_path)
    router._terminal_txn = _FakeTxn()
    router.set_cold_plane(_FakeCold(fail={CHILD}))
    status, body = router.purge_session(ROOT)
    assert status == 200
    errors = {row["session_id"]: row["error"] for row in body["cold_residual"]}
    assert CHILD in errors and "cold boom" in errors[CHILD]


def test_purge_already_absent_returns_200(monkeypatch, tmp_path):
    router, sid, calls = _router(monkeypatch, (200, {}), tmp_path, with_meta=False)

    def _not_found(session_id):
        raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)

    monkeypatch.setattr(router, "_meta_of_or_adopt", _not_found)
    status, body = router.purge_session(sid)
    assert status == 200 and body.get("already_absent") is True
    assert calls == []


def test_purge_root_inflight_terminal_txn_returns_409(monkeypatch, tmp_path):
    router, sid, calls = _router(monkeypatch, (200, {}), tmp_path)
    router._terminal_txn = _FakeTxn(open_sids=[ROOT])
    status, body = router.purge_session(sid)
    assert status == 409 and body["error"]["code"] == "EUREKA_PURGE_INFLIGHT"
    assert calls == []


def test_purge_shard_dead_fails_closed(monkeypatch, tmp_path):
    router, sid, _calls = _router(monkeypatch, (200, {}), tmp_path)
    router.pool._dead.add("shard-1")
    monkeypatch.setattr(router, "_recover", lambda meta: None)
    with pytest.raises(ExecutionError) as failed:
        router.purge_session(sid)
    assert failed.value.code == "EUREKA_SHARD_DOWN"

def test_purge_merges_attachments_union_across_shards(monkeypatch, tmp_path):
    """ND4：各 shard 返回的 attachments 合并为去重并集（string[]），跨 shard 保留顺序。"""
    answers = {
        "shard-2": (200, {"ok": True, "session_id": CHILD, "purged": [CHILD],
                          "removed_events": 1,
                          "attachments": ["file-a", "file-b"]}),
        "shard-1": (200, {"ok": True, "session_id": ROOT, "purged": [ROOT],
                          "removed_events": 1,
                          "attachments": ["file-b", "file-c"]}),
    }
    router, calls = _multi_router(monkeypatch, tmp_path, answers=answers)
    router._terminal_txn = _FakeTxn()
    router.set_cold_plane(_FakeCold())

    status, body = router.purge_session(ROOT)
    assert status == 200, body
    assert body["attachments"] == ["file-a", "file-b", "file-c"]
    assert all(isinstance(item, str) for item in body["attachments"])
    # 跨 shard 子先于根（与合并顺序一致）。
    deletes = [(sh, p) for sh, m, p in calls if m == "DELETE"]
    assert deletes[0] == ("shard-2", f"/session/{CHILD}")
    assert deletes[-1] == ("shard-1", f"/session/{ROOT}")
