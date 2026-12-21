"""F34-followup（P0）核重启后写路径按需复活 —— 红先证 + 单测（Phase 1 leaf）。

根因（`20261207_模块i_核重启后会话续用修复.md`）：核 `RouterService` 重启后内存
``_meta`` 清空；写路径 ``prompt`` / ``bind_agent`` / ``interrupt`` 直接走 ``_meta_of``，
miss 即抛 ``EUREKA_SESSION_NOT_FOUND``（404）。读路径已有 ``adopt_session``（按账本
``session.created`` 复活），但写路径未接线，导致 Cherry 重绑旧会话 404 → 静默新建空白会话。

修复方向（Phase 2）：新增 ``_meta_of_or_adopt``，miss（仅 NOT_FOUND）时复用
``adopt_session`` 复活，再让三写路径走它。本文件钉接线层：

1. ``bind_agent``：账本有出生事实 + ``_meta`` 清空 → 200 且 ``_meta[sid]`` 重建；
2. ``prompt``：同场景 → 202 且分片调用序列 adopt 先于 prompt；
3. ``interrupt``：同场景 → 200（受理）且发生 adopt；
4. 账本无 ``session.created`` → ``bind_agent`` / ``prompt`` 仍 404（不吞成 200）；
5. 会话已在内存（``_meta[sid]`` 预置）→ 不触发 adopt（spy 计数 == 0）；
6. adopt transient 失败（``EUREKA_SHARD_DOWN``）→ 如实上浮（不被吞成 200/404）。

修复前 RED（用例 1/2/3 因 404 失败；用例 6 因未修路径返回 404 而非 SHARD_DOWN 失败），
修复后 GREEN。
"""

from __future__ import annotations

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

BASE_MS = 1_700_000_000_000


def _sid(i: int) -> str:
    # 24 位数字，匹配 ids.SESSION_RE = ^ses_[a-z0-9]{20,32}$
    return f"ses_{i:024d}"


# ---------------------------------------------------------------------------
# 替身：pool / 账本端口 / 分片 HTTP
# ---------------------------------------------------------------------------


class _FakePool:
    def refresh(self):
        return None

    def dead_shards(self):
        return set()

    def shard_of(self, sid):
        return "shard_0"

    def shard_port(self, sid):
        # _http 被整体替换，此值不参与；给正数以防误走真实连接层。
        return 50000

    def alive_shards(self):
        return []

    def shard_serviceable(self, sid, timeout_s=1.0):
        return True

    def mark_state(self, sid, state):
        return None

    def place(self, sid):
        return "shard_0"

    def bind_session(self, sid, shard_id, state):
        return None


class _FakePort:
    """账本只读端口替身：仅 ``fetch_events``（支持 ``session_id`` 过滤）。"""

    db_path = None

    def __init__(self, events):
        self._events = list(events)

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        rows = sorted(self._events, key=lambda row: (str(row["aggregate_id"]), int(row["seq"])))
        if session_id is not None:
            rows = [row for row in rows if row["aggregate_id"] == session_id]
        if after_seq is not None and int(after_seq) >= 0:
            rows = [row for row in rows if int(row["seq"]) > int(after_seq)]
        return rows[: int(limit)]

    def get_lease(self, session_id):
        return None

    def close(self):
        return None


class _StubHttp:
    """替换 ``RouterService._http``：按 (method, path) 分发，并记录调用序列。

    覆盖 ``POST /session/adopt``、``POST /api/session/{sid}/agent``、
    ``POST /session/{sid}/prompt``、``POST /session/{sid}/interrupt``、
    ``GET /session/{sid}/state``。
    """

    def __init__(self, *, adopt=None, agent=None, prompt=None, interrupt=None,
                 state=None, adopt_raises=None):
        self.adopt_status, self.adopt_payload = adopt or (
            200, {"state": "idle", "version": 0, "seq": 0})
        self.agent_status, self.agent_payload = agent or (200, {"agent": "eureka"})
        self.prompt_status, self.prompt_payload = prompt or (202, {"state": "busy"})
        self.interrupt_status, self.interrupt_payload = interrupt or (200, {"state": "idle"})
        self.state_payload = state or {"state": "idle", "version": 0, "seq": 0}
        self.adopt_raises = adopt_raises
        self.calls = []

    def __call__(self, shard_id, method, path, body=None, timeout=8.0):
        self.calls.append((method, path))
        if method == "POST" and path == "/session/adopt":
            if self.adopt_raises is not None:
                raise self.adopt_raises
            return self.adopt_status, self.adopt_payload
        if method == "POST" and path.startswith("/api/session/") and path.endswith("/agent"):
            return self.agent_status, self.agent_payload
        if method == "POST" and path.endswith("/prompt"):
            return self.prompt_status, self.prompt_payload
        if method == "POST" and path.endswith("/interrupt"):
            return self.interrupt_status, self.interrupt_payload
        if method == "GET" and path.endswith("/state"):
            return 200, self.state_payload
        return 200, {}

    def adopt_count(self) -> int:
        return sum(1 for method, path in self.calls
                   if method == "POST" and path == "/session/adopt")


def _created_events(sid: str, *, created_ms: int = BASE_MS) -> list[dict]:
    """播种出生事实 ``session.created``（adopt_session 的 durable 存在性依据）。"""
    return [{
        "event_id": f"evt_{sid}_0",
        "aggregate_id": sid,
        "seq": 0,
        "type": "session.created",
        "data": {
            "session_id": sid,
            "agent": "eureka",
            "created_at_ms": created_ms,
            "title": "t0",
            "parentID": "",
        },
        "appended_at_ms": created_ms,
    }]


def _build_svc(events, *, http=None):
    """建 RouterService：内存 ``_meta`` 清空（模拟核重启）+ 分片 HTTP 整体替换。"""
    port = _FakePort(events)
    svc = R.RouterService(
        pool=_FakePool(), port=port,
        config=SimpleNamespace(instance_id="ctx_revival", instance_offset=0, port=0),
        controller=None)
    stub = http if http is not None else _StubHttp()
    svc._http = stub
    svc.discover_shard_sessions = lambda *a, **k: 0  # 不触分片发现（HTTP 仅走 stub）
    svc._meta.clear()  # 核重启：内存态全丢
    return svc, port, stub


# ---------------------------------------------------------------------------
# 1) bind_agent：账本有出生事实 + _meta 清空 → 200 且 meta 重建
# ---------------------------------------------------------------------------


def test_bind_agent_revives_after_restart():
    sid = _sid(1)
    svc, _port, stub = _build_svc(_created_events(sid))
    assert svc._meta == {}, "器械自检：模拟重启后 _meta 必须为空"
    status, payload = svc.bind_agent(sid, "eureka")
    assert status == 200, (status, payload)
    assert sid in svc._meta, "复活后 _meta 必须被重建"
    assert stub.adopt_count() == 1, f"应恰好一次 adopt，实际 calls={stub.calls}"


# ---------------------------------------------------------------------------
# 2) prompt：同场景 → 202，且 adopt 先于 prompt
# ---------------------------------------------------------------------------


def test_prompt_revives_and_adopts_before_prompt():
    sid = _sid(2)
    svc, _port, stub = _build_svc(_created_events(sid))
    assert svc._meta == {}, "器械自检：模拟重启后 _meta 必须为空"
    status, payload = svc.prompt(sid, {"text": "hi"})
    assert status == 202, (status, payload)
    assert sid in svc._meta, "复活后 _meta 必须被重建"
    idx_adopt = stub.calls.index(("POST", "/session/adopt"))
    idx_prompt = next(i for i, (m, p) in enumerate(stub.calls)
                      if m == "POST" and p.endswith("/prompt"))
    assert idx_adopt < idx_prompt, f"adopt 必须先于 prompt，实际 calls={stub.calls}"


# ---------------------------------------------------------------------------
# 3) interrupt：同场景 → 200 且发生 adopt
# ---------------------------------------------------------------------------


def test_interrupt_revives_after_restart():
    sid = _sid(3)
    svc, _port, stub = _build_svc(_created_events(sid))
    assert svc._meta == {}, "器械自检：模拟重启后 _meta 必须为空"
    status, payload = svc.interrupt(sid, {})
    assert status in (200, 202), (status, payload)
    assert stub.adopt_count() == 1, f"应恰好一次 adopt，实际 calls={stub.calls}"
    assert sid in svc._meta, "复活后 _meta 必须被重建"


# ---------------------------------------------------------------------------
# 4) 账本无 session.created → 仍 404（不吞成 200）
# ---------------------------------------------------------------------------


def test_missing_birth_fact_still_404():
    sid = _sid(4)
    svc, _port, _stub = _build_svc([])  # 空账本：无 session.created
    assert svc._meta == {}, "器械自检：模拟重启后 _meta 必须为空"
    with pytest.raises(R.ExecutionError) as ei:
        svc.bind_agent(sid, "eureka")
    assert ei.value.code == "EUREKA_SESSION_NOT_FOUND", ei.value.code
    assert ei.value.status == 404, ei.value.status
    assert sid not in svc._meta, "无出生事实不得凭空造会话"
    with pytest.raises(R.ExecutionError) as ei2:
        svc.prompt(sid, {"text": "x"})
    assert ei2.value.code == "EUREKA_SESSION_NOT_FOUND", ei2.value.code
    assert ei2.value.status == 404, ei2.value.status


# ---------------------------------------------------------------------------
# 5) 会话已在内存 → 不触发 adopt（spy 计数 == 0）
# ---------------------------------------------------------------------------


def test_hit_memory_does_not_adopt():
    sid = _sid(5)
    svc, _port, stub = _build_svc(_created_events(sid))
    svc._meta[sid] = R.SessionMeta(
        session_id=sid,
        agent="eureka",
        model={"provider": "p", "model_id": "m"},
        created_at_ms=BASE_MS,
        shard_id="shard_0",
    )
    spy = {"n": 0}
    real_adopt = svc.adopt_session

    def _spy(body):
        spy["n"] += 1
        return real_adopt(body)

    svc.adopt_session = _spy
    status, _payload = svc.bind_agent(sid, "eureka")
    assert status == 200, status
    assert spy["n"] == 0, "命中内存不得触发 adopt_session"
    assert stub.adopt_count() == 0, f"命中内存不得有 adopt HTTP 调用，实际 calls={stub.calls}"


# ---------------------------------------------------------------------------
# 6) adopt transient 失败 → EUREKA_SHARD_DOWN 如实上浮（不吞成 200/404）
# ---------------------------------------------------------------------------


def test_adopt_transient_failure_propagates():
    sid = _sid(6)
    down = R.ExecutionError("EUREKA_SHARD_DOWN", "分片不可达：adopt 失败关闭", sid)
    stub = _StubHttp(adopt_raises=down)
    svc, _port, stub = _build_svc(_created_events(sid), http=stub)
    assert svc._meta == {}, "器械自检：模拟重启后 _meta 必须为空"
    with pytest.raises(R.ExecutionError) as ei:
        svc.bind_agent(sid, "eureka")
    assert ei.value.code == "EUREKA_SHARD_DOWN", ei.value.code
    assert ei.value.code != "EUREKA_SESSION_NOT_FOUND", "transient 失败不得被吞成 404"
    assert ei.value.status == 409, ei.value.status


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
