# -*- coding: utf-8 -*-
"""模块17 接线改造 · 叶1：核 API 四轴透出（红先证 → 绿）。

组级契约（冻结）：
- 真值轴 = lifecycle(starting/running/completed/failed/interrupted)
  × liveness(active/suspended/stalled) × suspend_kind(task/question/io/phase)
  × terminal_resumable(bool|null)；state(idle/busy/terminal) 派生只读。
- API 必须「透出并透传」四轴；terminal_resumable 仅 interrupted 有意义
  （true 可续 / false 用户 stop 永久 / null legacy 不可判定）。

四项交付：
1. ``GET /session/status``（``_opencode_session_status``）每会话 add-only 透出四轴，
   ``type: busy|idle`` 形状逐字不变（U0 ``type != idle``），busy_only/limit/after 仍生效；
2. ``GET /session/{id}`` 帧 ``terminal_resumable`` 键显式可达（= interrupted 时 resumable）；
3. ``task_status`` 去掉硬编码 ``resumable=True``，返回真实四轴（interrupted 取真实信号）；
4. ``archive_rm_sessions`` 归档条件改 ``terminal_locked=1``，旧库缺列回退 ``state='terminal'``。

本文件所有断言在实现前应失败（RED）；实现后转绿（GREEN）。
时间墙：``session/conftest.py``（单例 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.request

from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), os.path.join(_MODULE_DIR, "tools")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from execution import SessionState  # noqa: E402
from builtin_tools import dispatch_tool  # noqa: E402
from archive_rm_sessions import archive_terminal_sessions  # noqa: E402


# ---------------------------------------------------------------------------
# 1) /session/status · 四轴 add-only 透出（形状不变）
# ---------------------------------------------------------------------------


class _StatusService:
    """最小 service 面：列表行自带四轴；``active_session_ids`` 给权威 busy。"""

    def __init__(self, rows, authoritative=None, frames=None):
        self._rows = [dict(r) for r in rows]
        self._authoritative = dict(authoritative or {})
        self._frames = dict(frames or {})
        self.state_calls: list[str] = []

    def list_sessions(self, cursor=None, limit=50, state_filter=None):
        return {"sessions": [dict(r) for r in self._rows], "next_cursor": None}

    def active_session_ids(self):
        return {sid for sid, st in self._authoritative.items() if st == "busy"}, True

    def state(self, session_id):
        self.state_calls.append(session_id)
        frame = self._frames.get(session_id)
        if frame is not None:
            return dict(frame)
        return {"session_id": session_id,
                "state": self._authoritative.get(session_id, "idle")}

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None

    def healthz(self):
        return {"ok": True, "ready": True, "role": "executor"}


def _axes(entry: dict) -> tuple:
    return (entry.get("lifecycle"), entry.get("liveness"),
            entry.get("suspend_kind"), entry.get("terminal_resumable"))


def test_session_status_exposes_four_axes_additive():
    """每会话 add-only 透出四轴：running/suspended(task) 与 interrupted(可续)。"""
    rows = [
        {"session_id": "ses_run", "state": "busy", "lifecycle": "running",
         "liveness": "suspended", "suspend_kind": "task", "terminal_resumable": None},
        {"session_id": "ses_term", "state": "terminal", "lifecycle": "interrupted",
         "liveness": None, "suspend_kind": None, "terminal_resumable": 1},
    ]
    svc = _StatusService(rows, authoritative={"ses_run": "busy"})
    body = http_api._opencode_session_status(svc)

    assert body["ses_run"]["type"] == "busy", body
    assert _axes(body["ses_run"]) == ("running", "suspended", "task", None), body
    assert body["ses_term"]["type"] == "idle", body
    # readmodel 的 terminal_resumable 为 int 0|1|null → 归一化 bool|null
    assert _axes(body["ses_term"]) == ("interrupted", None, None, True), body
    # U0 判读谓词不变：type != idle 即 busy
    assert [sid for sid, info in body.items() if info.get("type") != "idle"] == ["ses_run"]


def test_session_status_legacy_fake_without_axes_unaffected():
    """旧 fake 行（无 lifecycle 键）→ 不新增轴键，形状逐字兼容。"""
    svc = _StatusService([{"session_id": "ses_a", "state": "idle"}])
    body = http_api._opencode_session_status(svc)
    assert body["ses_a"] == {"type": "idle"}, body


def test_session_status_busy_only_still_trims_with_axes():
    """busy_only 仍只留 busy 子集；被裁掉的 idle 缺席（即使其行带轴）。"""
    rows = [
        {"session_id": "ses_b", "state": "busy", "lifecycle": "running",
         "liveness": "active", "suspend_kind": None, "terminal_resumable": None},
        {"session_id": "ses_i", "state": "idle", "lifecycle": "starting",
         "liveness": None, "suspend_kind": None, "terminal_resumable": None},
    ]
    svc = _StatusService(rows, authoritative={"ses_b": "busy"})
    busy = http_api._opencode_session_status(svc, busy_only=True)
    assert set(busy) == {"ses_b"}, busy
    assert busy["ses_b"]["lifecycle"] == "running", busy


# ---------------------------------------------------------------------------
# 2) /session/{id} · terminal_resumable 显式可达（执行帧 + HTTP 处理器）
# ---------------------------------------------------------------------------


def test_execution_frame_has_terminal_resumable_interrupted_true():
    sess = SessionState(session_id="ses_t", agent="eureka", model={}, metadata={},
                        created_at_ms=0, state="terminal",
                        terminal_reason="interrupted", interrupted_resumable=True)
    frame = sess.frame()
    assert frame["lifecycle"] == "interrupted", frame
    assert frame["terminal_resumable"] is True, frame


def test_execution_frame_terminal_resumable_user_stop_false():
    sess = SessionState(session_id="ses_t", agent="eureka", model={}, metadata={},
                        created_at_ms=0, state="terminal",
                        terminal_reason="interrupted", interrupted_resumable=False)
    assert sess.frame()["terminal_resumable"] is False


def test_execution_frame_terminal_resumable_non_interrupted_null():
    running = SessionState(session_id="ses_r", agent="eureka", model={}, metadata={},
                           created_at_ms=0, state="busy")
    assert running.frame()["terminal_resumable"] is None
    completed = SessionState(session_id="ses_c", agent="eureka", model={}, metadata={},
                             created_at_ms=0, state="terminal",
                             terminal_reason="completed")
    assert completed.frame()["terminal_resumable"] is None


class _Cfg:
    instance_id = "leaf1-four-axes-test"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


class _FrameService:
    def __init__(self, frame):
        self._frame = dict(frame)

    def state(self, session_id):
        out = dict(self._frame)
        out.setdefault("session_id", session_id)
        return out

    def healthz(self):
        return {"ok": True, "ready": True, "role": "executor"}

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def _get(stack, path):
    req = urllib.request.Request(f"http://{stack['host']}:{stack['port']}{path}",
                                 method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8"))


def _serve(service):
    app = http_api.ExecutionApp(service=service, config=_Cfg())
    server = http_api.make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return app, server, thread, {"host": "127.0.0.1",
                                 "port": int(server.server_address[1])}


def _stop(app, server, thread):
    try:
        app.stop()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_http_session_get_terminal_resumable_reachable():
    """``GET /session/{id}`` 在只有 resumable+lifecycle 的帧上也给出 terminal_resumable。"""
    svc = _FrameService({"state": "terminal", "lifecycle": "interrupted",
                         "liveness": None, "suspend_kind": None, "resumable": False})
    app, server, thread, stack = _serve(svc)
    try:
        status, body = _get(stack, "/session/ses_t")
    finally:
        _stop(app, server, thread)
    assert status == 200, body
    assert body.get("terminal_resumable") is False, body


# ---------------------------------------------------------------------------
# 3) task_status · 去掉硬编码 resumable=True，返回真实四轴
# ---------------------------------------------------------------------------


class _TaskSvc:
    def __init__(self, frame):
        self._frame = frame

    def state(self, session_id):
        return dict(self._frame)


def _task_status_call(frame) -> dict:
    parent = SimpleNamespace(session_id="ses_parent")
    return dispatch_tool("task_status", json.dumps({"task_id": "ses_child"}),
                         context={"service": _TaskSvc(frame), "session": parent})


def test_task_status_interrupted_user_stop_not_resumable():
    """用户 stop 的 interrupted child：resumable 必须是 False（不得硬编码 True）。"""
    frame = {"session_id": "ses_child", "state": "terminal", "parentID": "ses_parent",
             "lifecycle": "interrupted", "liveness": None, "suspend_kind": None,
             "resumable": False, "terminal_reason": "interrupted",
             "terminal_error_code": None, "metadata": {}}
    res = _task_status_call(frame)
    assert res["ok"] is True, res
    content = res["content"]
    assert content["resumable"] is False, content
    assert content["lifecycle"] == "interrupted", content
    assert content["terminal_resumable"] is False, content
    assert "liveness" in content and "suspend_kind" in content, content


def test_task_status_interrupted_resumable_true():
    frame = {"session_id": "ses_child", "state": "terminal", "parentID": "ses_parent",
             "lifecycle": "interrupted", "liveness": None, "suspend_kind": None,
             "resumable": True, "terminal_reason": "interrupted",
             "terminal_error_code": None, "metadata": {}}
    content = _task_status_call(frame)["content"]
    assert content["resumable"] is True, content
    assert content["terminal_resumable"] is True, content


def test_task_status_completed_terminal_still_resumable_via_task():
    """completed 终态：terminal_resumable=null，但 task_id 续开新 run 仍可（resumable=True）。"""
    frame = {"session_id": "ses_child", "state": "terminal", "parentID": "ses_parent",
             "lifecycle": "completed", "liveness": None, "suspend_kind": None,
             "resumable": False, "terminal_reason": "completed",
             "terminal_error_code": None, "metadata": {}}
    content = _task_status_call(frame)["content"]
    assert content["terminal_resumable"] is None, content
    assert content["resumable"] is True, content


# ---------------------------------------------------------------------------
# 4) archive_rm_sessions · terminal_locked=1（缺列回退 state='terminal'）
# ---------------------------------------------------------------------------

_EVENT_SCHEMA = """
CREATE TABLE rm_watermark (aggregate_id TEXT PRIMARY KEY, projected_seq INTEGER);
CREATE TABLE event (
  event_id TEXT PRIMARY KEY, aggregate_id TEXT, seq INTEGER, type TEXT, data TEXT,
  durable INTEGER, causation_id TEXT, correlation_id TEXT, fencing_token INTEGER,
  schema_version TEXT, appended_at_ms INTEGER);
"""


def _make_db_locked(path: str, now_ms: int) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript("""
CREATE TABLE rm_session (
  session_id TEXT PRIMARY KEY, state TEXT, version INTEGER, seq INTEGER, agent TEXT,
  created_at_ms INTEGER, updated_at_ms INTEGER, terminal_reason TEXT, terminal_event_id TEXT,
  terminal_locked INTEGER);
""" + _EVENT_SCHEMA)
        rows = [
            # 矛盾行：state=busy 但 terminal_locked=1（真终态）→ 应归档
            ("ses_contra", "busy", 1, 5, "eureka", now_ms - 9 * 3600 * 1000,
             now_ms - 5 * 3600 * 1000, "interrupted", "evt_c", 1),
            # 正常终态行
            ("ses_old_term", "terminal", 1, 6, "eureka", now_ms - 9 * 3600 * 1000,
             now_ms - 6 * 3600 * 1000, "completed", "evt_o", 1),
            # 活跃行（非终态）→ 不归档
            ("ses_live_busy", "busy", 1, 7, "eureka", now_ms - 9 * 3600 * 1000,
             now_ms - 7 * 3600 * 1000, "interrupted", "evt_l", 0),
        ]
        conn.executemany(
            "INSERT INTO rm_session VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        conn.executemany(
            "INSERT INTO rm_watermark VALUES (?,?)",
            [("ses_contra", 5), ("ses_old_term", 6), ("ses_live_busy", 7)])
        conn.commit()
    finally:
        conn.close()


def _ids(path: str) -> set:
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute("SELECT session_id FROM rm_session")}
    finally:
        conn.close()


def test_archive_uses_terminal_locked_not_state(tmp_path):
    """归档以 terminal_locked=1 为准：state=busy 的矛盾终态行也应被归档。"""
    db = str(tmp_path / "truth.db")
    _make_db_locked(db, int(time.time() * 1000))
    res = archive_terminal_sessions(
        db, archive_dir=str(tmp_path / "archive"),
        older_than_hours=1, recent_guard_hours=0.5)
    assert res.get("terminal_filter") == "terminal_locked", res
    assert res["archived_count"] == 2, res
    remaining = _ids(db)
    assert remaining == {"ses_live_busy"}, remaining
    assert "ses_contra" not in remaining


def _make_db_legacy(path: str, now_ms: int) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript("""
CREATE TABLE rm_session (
  session_id TEXT PRIMARY KEY, state TEXT, version INTEGER, seq INTEGER, agent TEXT,
  created_at_ms INTEGER, updated_at_ms INTEGER, terminal_reason TEXT, terminal_event_id TEXT);
""" + _EVENT_SCHEMA)
        rows = [
            ("ses_legacy_term", "terminal", 1, 9, "eureka", now_ms - 9 * 3600 * 1000,
             now_ms - 5 * 3600 * 1000, "completed", "evt_t"),
            ("ses_legacy_busy", "busy", 1, 8, "eureka", now_ms - 9 * 3600 * 1000,
             now_ms - 6 * 3600 * 1000, "interrupted", "evt_b"),
        ]
        conn.executemany("INSERT INTO rm_session VALUES (?,?,?,?,?,?,?,?,?)", rows)
        conn.executemany("INSERT INTO rm_watermark VALUES (?,?)",
                         [("ses_legacy_term", 9), ("ses_legacy_busy", 8)])
        conn.commit()
    finally:
        conn.close()


def test_archive_falls_back_to_legacy_state_when_column_missing(tmp_path):
    """旧库无 terminal_locked 列 → 回退 state='terminal'（幂等可重跑）。"""
    db = str(tmp_path / "truth.db")
    _make_db_legacy(db, int(time.time() * 1000))
    res = archive_terminal_sessions(
        db, archive_dir=str(tmp_path / "archive"),
        older_than_hours=1, recent_guard_hours=0.5)
    assert res.get("terminal_filter") == "legacy_state", res
    assert res["archived_count"] == 1, res
    assert _ids(db) == {"ses_legacy_busy"}
