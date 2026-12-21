"""router.rewind · 跨分片转发与错误信封透传（W1 开发期验证）。"""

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


class _FakePool:
    def __init__(self) -> None:
        self._dead: set[str] = set()
        self.calls: list[tuple[str, str, str]] = []

    def refresh(self) -> None:
        return None

    def dead_shards(self) -> set[str]:
        return set(self._dead)

    def place(self, session_id: str) -> str:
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


def _router(monkeypatch, http_result):
    pool = _FakePool()
    router = RouterService(pool=pool, port=SimpleNamespace(), config=SimpleNamespace())
    sid = "ses_" + "a" * 20
    with router._lock:
        router._meta[sid] = SessionMeta(
            session_id=sid, agent="eureka",
            model={"provider": "p", "model_id": "m"},
            created_at_ms=0, shard_id="shard-1")
    calls: list[tuple[str, str, str]] = []

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        calls.append((shard_id, method, path))
        return http_result

    monkeypatch.setattr(router, "_http", fake_http)
    return router, sid, calls


def test_rewind_forwards_and_passes_through(monkeypatch):
    payload = {"ok": True, "session_id": "ses_" + "a" * 20,
               "before_seq": 5, "removed_events": 3, "new_head_seq": 4}
    router, sid, calls = _router(monkeypatch, (200, payload))
    status, body = router.rewind(sid, {"before_seq": 5})
    assert status == 200 and body == payload
    assert ("shard-1", "POST", f"/session/{sid}/rewind") in calls
    # 成功路径会 refresh state（GET /state）
    assert ("shard-1", "GET", f"/session/{sid}/state") in calls


def test_rewind_busy_error_envelope_passthrough(monkeypatch):
    payload = {"error": {"code": "EUREKA_REWIND_BUSY", "message": "busy"}}
    router, sid, _calls = _router(monkeypatch, (409, payload))
    status, body = router.rewind(sid, {"before_seq": 5})
    assert status == 409 and body == payload


def test_rewind_shard_dead_fails_closed(monkeypatch):
    router, sid, _calls = _router(monkeypatch, (200, {}))
    router.pool._dead.add("shard-1")
    monkeypatch.setattr(router, "_recover", lambda meta: None)
    with pytest.raises(ExecutionError) as failed:
        router.rewind(sid, {"before_seq": 5})
    assert failed.value.code == "EUREKA_SHARD_DOWN"
