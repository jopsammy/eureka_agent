"""reconcile 三方对账测试（FULL-BUILD · 组 B）。

覆盖：

* 干净链路（热面 → outbox → 冷面）``ok=True``；机判 JSON 键集冻结
* 读模型逐字段对账（热面重建 vs 冷面重建；snapshot 与 rm DB 路径两种入口）
* **缺口必须红**：冷面 seq 洞 / outbox 缺行 / 冷面多余事件 / terminal 不一致 /
  读模型字段漂移 / outbox 未发布（随后可恢复）
* **红先证两跑制**：同一判据在缺陷数据上必须 ``AssertionError``（能红），在干净数据上通过（能绿）

时间墙（代码级）：每用例 ≤30s；整轮 ≤180s。
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import uuid

import pytest

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.cold.consumer import (  # noqa: E402
    ColdConsumer,
    OutboxReadSource,
)
from modules.模块i_EurekaProkaryon.cold.replay import (  # noqa: E402
    rebuild_readmodel_from_cold,
    rebuild_readmodel_from_hot,
)
from modules.模块i_EurekaProkaryon.cold.store import ColdStore  # noqa: E402
from modules.模块i_EurekaProkaryon.event.outbox import OutboxPublisher  # noqa: E402
from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from modules.模块i_EurekaProkaryon.reconcile.reconcile import reconcile  # noqa: E402

CASE_WALL_S = 30.0
ROUND_WALL_S = 180.0
BASE_MS = 1_700_000_000_000

REPORT_KEYS = {
    "ok",
    "seq_gap",
    "missing_event_ids",
    "extra_event_ids",
    "terminal_mismatch",
    "readmodel_mismatch",
    "checked_counts",
}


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
        assert elapsed <= seconds, f"WALL[{label}] elapsed {elapsed:.2f}s > {seconds:.1f}s"


@pytest.fixture(scope="module", autouse=True)
def _round_wall():
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= ROUND_WALL_S, f"ROUND WALL exceeded: {elapsed:.2f}s > {ROUND_WALL_S:.1f}s"


# ---------------------------------------------------------------------------
# 构造器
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
            (session_id, "exec-test", "shard-1", token, "active", now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _seed_session(store: EventStore, aggregate_id: str, *, reason: str = "completed") -> dict:
    _grant_lease(store, aggregate_id)
    user_mid = f"msg_{aggregate_id[-8:]}_u"
    asst_mid = f"msg_{aggregate_id[-8:]}_a"

    def put(event_type: str, data: dict) -> dict:
        return store.append(
            {
                "event_id": _eid(),
                "aggregate_id": aggregate_id,
                "seq": None,
                "type": event_type,
                "data": data,
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": 1,
                "schema_version": 1,
                "appended_at_ms": None,
            }
        )

    put("session.created", {"session_id": aggregate_id, "agent": "eureka", "created_at_ms": BASE_MS})
    put("session.state_changed", {"state": "busy", "version": 1})
    put("message.user", {"message_id": user_mid, "role": "user", "text": "ping"})
    put(
        "message.assistant",
        {
            "message_id": asst_mid,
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
    put("part.text", {"message_id": asst_mid, "part_id": f"prt_{aggregate_id[-8:]}_t", "type": "text", "text": "DONE"})
    put("tool.call", {"message_id": asst_mid, "tool_call_id": "call_1", "name": "f701_echo", "arguments": "{}"})
    put(
        "tool.result",
        {
            "message_id": asst_mid,
            "tool_call_id": "call_1",
            "name": "f701_echo",
            "ok": True,
            "content": {"text": "ping"},
            "error_code": None,
        },
    )
    terminal = store.terminal(
        aggregate_id, reason=reason, fencing_token=1, final_message_id=asst_mid
    )
    return {"aggregate_id": aggregate_id, "terminal": terminal}


@pytest.fixture()
def pipeline():
    root = tempfile.mkdtemp(prefix="f701_reconcile_")
    hot = EventStore(os.path.join(root, "prokaryon.db"))
    cold = ColdStore(os.path.join(root, "cold.db"))
    try:
        aggregates = [_agg(), _agg()]
        _seed_session(hot, aggregates[0], reason="completed")
        _seed_session(hot, aggregates[1], reason="interrupted")

        publisher = OutboxPublisher(hot, backoff_ms=0, max_backoff_ms=0)
        try:
            published = publisher.publish_until_empty()
            assert published["remaining"] == 0 and published["failed"] == 0, published
        finally:
            publisher.close()
        ColdConsumer(cold, OutboxReadSource(store=hot)).consume_all()

        hot_rm = rebuild_readmodel_from_hot(
            hot.db_path,
            os.path.join(root, "rm_hot.db"),
            rebuild_log_path=os.path.join(root, "rm_hot_rebuild.jsonl"),
        )
        cold_rm = rebuild_readmodel_from_cold(
            cold,
            os.path.join(root, "rm_cold.db"),
            rebuild_log_path=os.path.join(root, "rm_cold_rebuild.jsonl"),
        )
        assert hot_rm["rebuild_hash"] == cold_rm["rebuild_hash"]

        yield {
            "root": root,
            "hot": hot,
            "cold": cold,
            "hot_path": hot.db_path,
            "cold_path": cold.db_path,
            "hot_rm_path": os.path.join(root, "rm_hot.db"),
            "cold_rm_path": os.path.join(root, "rm_cold.db"),
            "hot_rm": hot_rm["snapshot"],
            "cold_rm": cold_rm["snapshot"],
            "aggregates": aggregates,
            "events_per_session": 8,
        }
    finally:
        with contextlib.suppress(Exception):
            hot.close()
        with contextlib.suppress(Exception):
            cold.close()
        shutil.rmtree(root, ignore_errors=True)


def _sql(path: str, statements: list[str]) -> None:
    conn = sqlite3.connect(path, timeout=10)
    try:
        for statement in statements:
            conn.execute(statement)
        conn.commit()
    finally:
        conn.close()


def _report(pipeline, **kwargs) -> dict:
    return reconcile(
        pipeline["hot_path"],
        cold=pipeline["cold_path"],
        hot_readmodel=kwargs.get("hot_readmodel", pipeline["hot_rm"]),
        cold_readmodel=kwargs.get("cold_readmodel", pipeline["cold_rm"]),
    )


# ---------------------------------------------------------------------------
# 1. 干净链路
# ---------------------------------------------------------------------------


def test_reconcile_clean_pipeline_is_ok(pipeline):
    with time_wall("reconcile-clean"):
        report = _report(pipeline)
        assert set(report) == REPORT_KEYS
        assert report["ok"] is True, json.dumps(report, ensure_ascii=False)
        assert report["seq_gap"] == []
        assert report["missing_event_ids"] == []
        assert report["extra_event_ids"] == []
        assert report["terminal_mismatch"] == []
        assert report["readmodel_mismatch"] == []
        counts = report["checked_counts"]
        assert counts["hot_events"] == counts["outbox_rows"] == counts["cold_events"] == 16
        assert counts["outbox_published"] == 16 and counts["outbox_pending"] == 0
        assert counts["aggregates"] == 2
        assert counts["hot_terminals"] == counts["outbox_terminals"] == counts["cold_terminals"] == 2
        assert counts["readmodel_tables_compared"] == 5
        assert counts["readmodel_rows_compared"] > 0
        # 机判 JSON 必须可序列化（证据落盘）
        assert json.loads(json.dumps(report, ensure_ascii=False))["ok"] is True


def test_reconcile_accepts_readmodel_db_paths(pipeline):
    with time_wall("reconcile-rm-paths"):
        report = reconcile(
            pipeline["hot_path"],
            pipeline["hot_path"],
            pipeline["cold_path"],
            hot_readmodel=pipeline["hot_rm_path"],
            cold_readmodel=pipeline["cold_rm_path"],
        )
        assert report["ok"] is True, json.dumps(report, ensure_ascii=False)
        assert report["checked_counts"]["readmodel_tables_compared"] == 5


# ---------------------------------------------------------------------------
# 2. 缺口必须红
# ---------------------------------------------------------------------------


def test_reconcile_red_on_cold_seq_gap(pipeline):
    with time_wall("reconcile-red-cold-gap"):
        aggregate_id = pipeline["aggregates"][0]
        _sql(
            pipeline["cold_path"],
            [f"DELETE FROM cold_event WHERE aggregate_id = '{aggregate_id}' AND seq = 3"],
        )
        report = _report(pipeline)
        assert report["ok"] is False
        assert report["missing_event_ids"], report
        assert any("cold" in item["source"] for item in report["seq_gap"]), report["seq_gap"]
        assert report["checked_counts"]["cold_events"] == 15


def test_reconcile_red_on_missing_outbox_row(pipeline):
    with time_wall("reconcile-red-outbox-missing"):
        _sql(
            pipeline["hot_path"],
            ["DELETE FROM outbox WHERE event_id = (SELECT event_id FROM outbox"
             " ORDER BY rowid ASC LIMIT 1)"],
        )
        report = _report(pipeline)
        assert report["ok"] is False
        assert report["checked_counts"]["missing_in_outbox"] == 1
        assert report["checked_counts"]["outbox_rows"] == 15
        assert report["missing_event_ids"]


def test_reconcile_red_on_extra_cold_event(pipeline):
    with time_wall("reconcile-red-extra"):
        forged = {
            "event_id": _eid(),
            "aggregate_id": _agg(),
            "seq": 0,
            "type": "message.user",
            "data": {"message_id": "msg_forged", "role": "user", "text": "forged"},
            "durable": True,
            "causation_id": None,
            "correlation_id": None,
            "fencing_token": 1,
            "schema_version": 1,
            "appended_at_ms": 1,
        }
        extra = ColdStore(pipeline["cold_path"])
        try:
            assert extra.ingest(forged) == "inserted"
        finally:
            extra.close()
        report = _report(pipeline)
        assert report["ok"] is False
        assert forged["event_id"] in report["extra_event_ids"]
        assert report["checked_counts"]["extra_in_cold"] == 1


def test_reconcile_red_on_terminal_mismatch(pipeline):
    with time_wall("reconcile-red-terminal"):
        aggregate_id = pipeline["aggregates"][0]
        cold = ColdStore(pipeline["cold_path"])
        try:
            terminal = cold.list_events(aggregate_id)[-1]
            data = dict(terminal["data"])
            data["reason"] = "failed"
        finally:
            cold.close()
        # 参数化 UPDATE（篡改冷面 terminal 的 reason，制造跨源不一致）
        conn = sqlite3.connect(pipeline["cold_path"], timeout=10)
        try:
            conn.execute(
                "UPDATE cold_event SET data = ? WHERE event_id = ?",
                (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
                 terminal["event_id"]),
            )
            conn.commit()
        finally:
            conn.close()

        report = _report(pipeline)
        assert report["ok"] is False
        mismatch = [item for item in report["terminal_mismatch"] if item["aggregate_id"] == aggregate_id]
        assert mismatch and "cold_terminal_mismatch" in mismatch[0]["problems"], report["terminal_mismatch"]


def test_reconcile_red_on_missing_cold_terminal(pipeline):
    with time_wall("reconcile-red-terminal-missing"):
        aggregate_id = pipeline["aggregates"][1]
        _sql(
            pipeline["cold_path"],
            [f"DELETE FROM cold_event WHERE aggregate_id = '{aggregate_id}'"
             " AND type = 'session.terminal'"],
        )
        report = _report(pipeline)
        assert report["ok"] is False
        mismatch = [item for item in report["terminal_mismatch"] if item["aggregate_id"] == aggregate_id]
        assert mismatch and "cold_terminal_missing" in mismatch[0]["problems"], report["terminal_mismatch"]


def test_reconcile_red_on_readmodel_drift(pipeline):
    with time_wall("reconcile-red-readmodel"):
        conn = sqlite3.connect(pipeline["cold_rm_path"], timeout=10)
        try:
            row = conn.execute("SELECT session_id FROM rm_session ORDER BY session_id LIMIT 1").fetchone()
            conn.execute("UPDATE rm_session SET agent = 'tampered' WHERE session_id = ?", (row[0],))
            conn.commit()
        finally:
            conn.close()

        report = _report(pipeline, cold_readmodel=pipeline["cold_rm_path"])
        assert report["ok"] is False
        assert report["readmodel_mismatch"], report
        table = report["readmodel_mismatch"][0]
        assert table["table"] == "rm_session"
        assert table["field_mismatch"] and "agent" in table["field_mismatch"][0]["fields"]


def test_reconcile_detects_unpublished_outbox_then_recovers(pipeline):
    with time_wall("reconcile-unpublished"):
        hot = pipeline["hot"]
        # 把一行已发布行改回 pending + 从冷面删掉它（模拟消费者未追上）
        target = hot.list_outbox()[3]
        _sql(
            pipeline["hot_path"],
            [
                "UPDATE outbox SET status = 'pending', published_at_ms = NULL"
                f" WHERE outbox_id = '{target['outbox_id']}'",
            ],
        )
        _sql(
            pipeline["cold_path"],
            [f"DELETE FROM cold_event WHERE event_id = '{target['event_id']}'"],
        )
        report = _report(pipeline)
        assert report["ok"] is False
        assert report["checked_counts"]["outbox_pending"] == 1
        assert target["event_id"] in report["missing_event_ids"]

        # 发布 + 消费者从更早的检查点重扫（模拟 consumer 重启续发）→ 恢复
        publisher = OutboxPublisher(hot, backoff_ms=0, max_backoff_ms=0)
        try:
            publisher.publish_until_empty()
        finally:
            publisher.close()
        pipeline["cold"].set_cursor("cold-shard-0-of-1", 0)
        ColdConsumer(pipeline["cold"], OutboxReadSource(store=hot)).consume_all()
        recovered = _report(pipeline)
        assert recovered["ok"] is True, json.dumps(recovered, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 3. 红先证（两跑制：判据必须能红，也能绿）
# ---------------------------------------------------------------------------


def test_reconcile_red_proof_two_runs(pipeline):
    with time_wall("reconcile-red-proof"):
        clean = _report(pipeline)
        assert clean["ok"] is True  # GREEN

        aggregate_id = pipeline["aggregates"][0]
        _sql(
            pipeline["cold_path"],
            [f"DELETE FROM cold_event WHERE aggregate_id = '{aggregate_id}' AND seq = 2"],
        )
        broken = _report(pipeline)
        assert broken["ok"] is False
        # RED：反事实断言必须失败（证明判据有区分力、非恒真）
        with pytest.raises(AssertionError):
            assert broken["ok"] is True
        # 红侧定位必须落在「冷面缺行」
        assert broken["missing_event_ids"]
        assert any("cold" in item["source"] for item in broken["seq_gap"])
