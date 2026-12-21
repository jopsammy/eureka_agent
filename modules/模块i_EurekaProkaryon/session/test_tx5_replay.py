"""TX-5：replay / read model（after_seq 排他、gap 显式、重建 hash、读模型非真相、三方对账）。

被测（只读消费 + TX-5 最小接线）：
- ``session/http_api.py`` 的 per-session SSE 首窗连续性（``EUREKA_SEQ_GAP`` → 409）；
- ``event/store.py`` 的 ``read_aggregate`` / ``replay_bytes``（after_seq 排他、确定性重放）；
- ``readmodel/projector.py`` 的增量投影 / ``rebuild_all`` / ``rebuild_hash``；
- ``readmodel/query.py`` 的只读视图（读模型 API，不是真相）。

证据：``assertions.json`` / ``red_green.json`` / ``fixture.json`` / 对账台账（reconcile 台账）。
F40 唯一入口：``--script .../test_tx5_replay.py --script-arg --out --script-arg <case_dir>``。
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import traceback
import uuid
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402

from 模块i_EurekaProkaryon.event.lease import LeaseStore  # noqa: E402
from 模块i_EurekaProkaryon.event.store import TERMINAL_TYPE, EventStore  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402
from 模块i_EurekaProkaryon.session.errors import ExecutionError  # noqa: E402

SID = "ses_" + "a" * 23 + "1"
# 代码级硬墙（低于 F40 case 120s）：到点即 os._exit，不依赖外层适配器。
# 旧版 `TOTAL_BUDGET_S` 定义后从未使用；此处改为真正生效的 watchdog 常量。
HARD_DEADLINE_S = 110.0


_WATCHDOG_STATE: dict = {"armed": False, "daemon": None, "interval_s": None, "triggered": False}


def _arm_watchdog(seconds: float = HARD_DEADLINE_S) -> threading.Timer:
    def _abort() -> None:
        _WATCHDOG_STATE["triggered"] = True
        heartbeat("watchdog_timeout", {"deadline_s": seconds})
        try:
            sys.stderr.write(f"WATCHDOG hard deadline {seconds}s exceeded; aborting\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os._exit(97)

    timer = threading.Timer(seconds, _abort)
    timer.daemon = True
    timer.start()
    _WATCHDOG_STATE.update({
        "armed": timer.is_alive(),
        "daemon": timer.daemon,
        "interval_s": timer.interval,
        "triggered": False,
    })
    return timer


def heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    payload = {"step": step}
    if extra:
        payload.update(extra)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


# --------------------------------------------------------------------------- SSE stub


def _event(seq: int, etype: str, data: dict | None = None) -> dict:
    return {
        "event_id": f"evt_tx5_{seq:016d}",
        "aggregate_id": SID,
        "seq": seq,
        "type": etype,
        "data": data or {},
        "durable": True,
        "causation_id": None,
        "correlation_id": "corr_tx5",
        "fencing_token": 1,
        "schema_version": 1,
        "appended_at_ms": 1760000000000 + seq,
    }


class StubService:
    """只读事件面桩：per-session 游标 + Last-Event-ID 锚点。"""

    def __init__(self, rows: list[dict]) -> None:
        self.rows = list(rows)
        self.fetch_calls = 0
        self.sse_drops = 0
        self.shutdown_called = False

    def exists(self, session_id: str) -> bool:
        return any(row["aggregate_id"] == session_id for row in self.rows)

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        self.fetch_calls += 1
        rows = list(self.rows)
        if session_id is not None:
            rows = [row for row in rows if row["aggregate_id"] == session_id]
        if after_event_id is not None:
            if session_id is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "跨聚合 SSE 不支持 Last-Event-ID")
            anchor = next((row for row in rows if row["event_id"] == after_event_id), None)
            if anchor is None:
                raise ExecutionError(
                    "EUREKA_BAD_REQUEST",
                    "Last-Event-ID 不存在于该聚合",
                    session_id,
                    {"event_id": after_event_id},
                )
            after_seq = int(anchor["seq"])
        rows = [row for row in rows if int(row["seq"]) > int(after_seq)]
        rows.sort(key=lambda row: int(row["seq"]))
        return rows[: int(limit)]

    def note_sse_drop(self) -> None:
        self.sse_drops += 1

    def note_rejection(self) -> None:
        return None

    def shutdown(self) -> None:
        self.shutdown_called = True


class _Runtime:
    def __init__(self, service: StubService) -> None:
        cfg = ExecConfig(sse_heartbeat_ms=50, sse_max_backlog=64)
        self.app = ExecutionApp(service=service, config=cfg)
        self.server = make_server(self.app, "127.0.0.1", 0)
        self.host = self.server.server_address[0]
        self.port = int(self.server.server_address[1])
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        self.thread.start()

    def close(self) -> None:
        self.app.stop()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


def _collect_sse(rt: _Runtime, query: str, *, headers: dict | None = None,
                 want: int = 10, timeout: float = 3.0) -> dict:
    """读 SSE：返回 status/frames/body；无帧时靠 socket 超时早停（不固定长轮询）。"""
    conn = http.client.HTTPConnection(rt.host, rt.port, timeout=min(1.0, timeout))
    frames: list[dict] = []
    body = None
    try:
        conn.request("GET", query, headers=headers or {})
        resp = conn.getresponse()
        status = int(resp.status)
        if status != 200:
            raw = resp.read()
            try:
                body = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                body = raw.decode("utf-8", "replace")[:500]
            return {"status": status, "frames": frames, "body": body}
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and len(frames) < want:
            try:
                line = resp.readline()
            except (socket.timeout, TimeoutError):
                break
            if not line:
                break
            text = line.decode("utf-8", "replace").rstrip("\r\n")
            if text.startswith("data: "):
                frames.append(json.loads(text[len("data: "):]))
        return {"status": status, "frames": frames, "body": body}
    finally:
        conn.close()





def _sse(rows: list[dict], query: str, *, headers: dict | None = None,
         want: int = 10, timeout: float = 3.0) -> dict:
    service = StubService(rows)
    rt = _Runtime(service)
    try:
        result = _collect_sse(rt, query, headers=headers, want=want, timeout=timeout)
        result["fetch_calls"] = service.fetch_calls
        return result
    finally:
        rt.close()


# --------------------------------------------------------------------------- read model


def _seed_ledger(store: EventStore, sid: str) -> dict:
    lease = LeaseStore(store, ttl_ms=60000)
    fencing_token = int(lease.acquire(sid, "exec-tx5", "shard-1")["fencing_token"])
    created = store.append(
        {
            "event_id": "evt_" + uuid.uuid4().hex[:24],
            "aggregate_id": sid,
            "seq": None,
            "type": "session.created",
            "data": {"created_at_ms": 1760000000000, "agent": "eureka"},
            "durable": True,
            "causation_id": None,
            "correlation_id": "corr_tx5",
            "fencing_token": fencing_token,
            "schema_version": 1,
            "appended_at_ms": None,
        }
    )
    user = store.append(
        {
            "event_id": "evt_" + uuid.uuid4().hex[:24],
            "aggregate_id": sid,
            "seq": None,
            "type": "message.user",
            "data": {"message_id": "msg_tx5_user", "text": "hello"},
            "durable": True,
            "causation_id": created["event_id"],
            "correlation_id": "corr_tx5",
            "fencing_token": fencing_token,
            "schema_version": 1,
            "appended_at_ms": None,
        }
    )
    terminal = store.terminal(
        sid,
        reason="interrupted",
        fencing_token=fencing_token,
        interrupt_id="ack_tx5",
        terminal_id="term_tx5_0000000001",
        correlation_id="corr_tx5",
        causation_id=user["event_id"],
    )
    return {"created": created, "user": user, "terminal": terminal}


def _readmodel_facts(root: str) -> dict:
    db_path = os.path.join(root, "prokaryon.db")
    store = EventStore(db_path)
    projector = None
    query = None
    try:
        seeded = _seed_ledger(store, SID)
        ledger_terminal = store.terminal_event(SID)
        assert ledger_terminal is not None
        ledger_bytes_before = store.replay_bytes(SID)
        ledger_count_before = store.count_events(SID, type=TERMINAL_TYPE)

        projector = ReadModelProjector(db_path)
        projected = projector.catch_up()
        hash_before = projector.rebuild_hash()
        record = projector.rebuild_all(source="hot")
        hash_after = projector.rebuild_hash()

        snapshot = projector.snapshot()
        rm_terminal = [row for row in snapshot["rm_terminal"] if row["session_id"] == SID]
        rm_session = [row for row in snapshot["rm_session"] if row["session_id"] == SID]

        query = ReadModelQuery(db_path)
        view = query.get_state(SID)

        ledger_bytes_after = store.replay_bytes(SID)
        ledger_count_after = store.count_events(SID, type=TERMINAL_TYPE)

        # 读模型非真相：删掉 rm_terminal 只会改变派生视图，不改变账本
        projector.connection.execute("DELETE FROM rm_terminal WHERE session_id = ?", (SID,))
        projector.connection.commit()
        hash_after_delete = projector.rebuild_hash()
        query.close()
        query = ReadModelQuery(db_path)
        view_after_delete = query.get_state(SID)
        ledger_after_delete = store.terminal_event(SID)

        restored = projector.rebuild_all(source="hot")
        hash_restored = projector.rebuild_hash()

        # 重放（HTTP SSE，独立通道）
        rows = store.list_events(SID, 0)
        replay = _sse(rows, f"/api/event?session_id={SID}&after_seq=-1", want=10)
        replay_seqs = [int(frame["seq"]) for frame in replay["frames"]]
        replay_terminals = [f for f in replay["frames"] if f.get("type") == "session.terminal"]

        return {
            "seeded": {key: {"event_id": value["event_id"], "seq": int(value["seq"])}
                       for key, value in seeded.items()},
            "projected": projected,
            "rebuild": record,
            "hash_before": hash_before,
            "hash_after": hash_after,
            "hash_after_delete": hash_after_delete,
            "hash_restored": hash_restored,
            "rm_terminal_count": len(rm_terminal),
            "rm_terminal_row": rm_terminal[0] if rm_terminal else None,
            "rm_session_row": rm_session[0] if rm_session else None,
            "view": view,
            "view_after_delete": view_after_delete,
            "ledger_terminal": {
                "event_id": ledger_terminal["event_id"],
                "seq": int(ledger_terminal["seq"]),
                "terminal_id": (ledger_terminal.get("data") or {}).get("terminal_id"),
                "reason": (ledger_terminal.get("data") or {}).get("reason"),
            },
            "ledger_bytes_equal": ledger_bytes_before == ledger_bytes_after,
            "ledger_count_before": ledger_count_before,
            "ledger_count_after": ledger_count_after,
            "ledger_terminal_after_delete": bool(ledger_after_delete is not None),
            "query_only": projector.ledger_query_only(),
            "restored": restored,
            "replay": {
                "status": replay["status"],
                "seqs": replay_seqs,
                "terminal_count": len(replay_terminals),
                "terminal_seq": int(replay_terminals[0]["seq"]) if replay_terminals else None,
            },
        }
    finally:
        if query is not None:
            query.close()
        if projector is not None:
            projector.close()
        store.close()


# --------------------------------------------------------------------------- facts


def _build_facts() -> dict:
    root = tempfile.mkdtemp(prefix="f701_tx5_")
    try:
        contiguous = [_event(i, "message.user") for i in range(4)]
        contiguous[3] = _event(3, "session.terminal", {"reason": "interrupted"})

        after_seq = _sse(contiguous, f"/api/event?session_id={SID}&after_seq=1", want=5)
        last_id = _sse(
            contiguous,
            f"/api/event?session_id={SID}",
            headers={"Last-Event-ID": contiguous[1]["event_id"]},
            want=5,
        )
        after_terminal = _sse(
            contiguous, f"/api/event?session_id={SID}&after_seq=3", want=1, timeout=0.6
        )
        gap_after = _sse(
            [_event(0, "message.user"), _event(2, "session.terminal", {"reason": "interrupted"})],
            f"/api/event?session_id={SID}&after_seq=0",
            want=1,
        )
        gap_first = _sse(
            [_event(1, "message.user"), _event(2, "session.terminal", {"reason": "interrupted"})],
            f"/api/event?session_id={SID}&after_seq=-1",
            want=1,
        )
        unknown_last_id = _sse(
            contiguous,
            f"/api/event?session_id={SID}",
            headers={"Last-Event-ID": "evt_does_not_exist"},
            want=1,
        )
        # 边界登记：首窗之后（流中途）的空洞不在 `_assert_replay_window` 的覆盖范围。
        # rows=[0,1,3] 的首条 seq=0 == after_seq+1，首窗检查放行；中途缺 seq=2 不会被识别。
        gap_midstream = _sse(
            [_event(0, "message.user"), _event(1, "message.user"),
             _event(3, "session.terminal", {"reason": "interrupted"})],
            f"/api/event?session_id={SID}&after_seq=-1",
            want=5,
            timeout=0.6,
        )
        readmodel = _readmodel_facts(root)

        return {
            "sse": {
                "after_seq": {
                    "status": after_seq["status"],
                    "seqs": [int(f["seq"]) for f in after_seq["frames"]],
                    "fetch_calls": after_seq.get("fetch_calls"),
                },
                "last_event_id": {
                    "status": last_id["status"],
                    "seqs": [int(f["seq"]) for f in last_id["frames"]],
                    "fetch_calls": last_id.get("fetch_calls"),
                },
                "after_terminal": {
                    "status": after_terminal["status"],
                    "frames": len(after_terminal["frames"]),
                },
                "gap_after": {"status": gap_after["status"], "code": (gap_after["body"] or {}).get("code")},
                "gap_first": {"status": gap_first["status"], "code": (gap_first["body"] or {}).get("code")},
                "unknown_last_id": {
                    "status": unknown_last_id["status"],
                    "code": (unknown_last_id["body"] or {}).get("code"),
                },
                "gap_midstream": {
                    "status": gap_midstream["status"],
                    "seqs": [int(f["seq"]) for f in gap_midstream["frames"]],
                    "code": (gap_midstream["body"] or {}).get("code"),
                },
            },
            "readmodel": readmodel,
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --------------------------------------------------------------------------- RED / GREEN


def _red_after_seq_inclusive(f: dict) -> None:
    # 反事实：after_seq=1 仍收到 seq 1（实际排他 → 应 AssertionError）
    assert 1 in f["sse"]["after_seq"]["seqs"]


def _red_last_event_id_repeats_anchor(f: dict) -> None:
    assert 1 in f["sse"]["last_event_id"]["seqs"]


def _red_gap_is_200(f: dict) -> None:
    assert f["sse"]["gap_after"]["status"] == 200


def _red_gap_midstream_flagged(f: dict) -> None:
    # 反事实（期望全流 gap 检测）：中途空洞应 409；实际只查首窗 → 200（边界登记，非产品修复）。
    assert f["sse"]["gap_midstream"]["status"] == 409


def _red_rebuild_unequal(f: dict) -> None:
    assert f["readmodel"]["rebuild"]["equal"] is False


def _red_readmodel_writes_truth(f: dict) -> None:
    assert f["readmodel"]["ledger_count_before"] != f["readmodel"]["ledger_count_after"]


def _red_readmodel_is_truth(f: dict) -> None:
    assert f["readmodel"]["ledger_terminal_after_delete"] is False


def _red_replay_extra_terminal(f: dict) -> None:
    assert f["readmodel"]["replay"]["terminal_count"] == 2


def _green_after_seq_exclusive(f: dict) -> None:
    assert f["sse"]["after_seq"]["status"] == 200
    assert f["sse"]["after_seq"]["seqs"] == [2, 3]


def _green_last_event_id_exclusive(f: dict) -> None:
    assert f["sse"]["last_event_id"]["status"] == 200
    assert f["sse"]["last_event_id"]["seqs"] == [2, 3]


def _green_no_data_after_terminal(f: dict) -> None:
    assert f["sse"]["after_terminal"]["status"] == 200
    assert f["sse"]["after_terminal"]["frames"] == 0


def _green_gap_is_explicit_409(f: dict) -> None:
    assert f["sse"]["gap_after"]["status"] == 409
    assert f["sse"]["gap_after"]["code"] == "EUREKA_SEQ_GAP"
    assert f["sse"]["gap_first"]["status"] == 409
    assert f["sse"]["gap_first"]["code"] == "EUREKA_SEQ_GAP"


def _green_gap_first_window_only(f: dict) -> None:
    # 登记边界：gap 检测仅首窗；中途空洞被放行（非“全流已覆盖”）。
    m = f["sse"]["gap_midstream"]
    assert m["status"] == 200
    assert m["seqs"] == [0, 1, 3]
    assert m["code"] is None


def _green_unknown_last_event_id_is_400(f: dict) -> None:
    assert f["sse"]["unknown_last_id"]["status"] == 400
    assert f["sse"]["unknown_last_id"]["code"] == "EUREKA_BAD_REQUEST"


def _green_rebuild_hash_equal(f: dict) -> None:
    rm = f["readmodel"]
    assert rm["rebuild"]["equal"] is True
    assert rm["hash_before"] == rm["hash_after"] == rm["hash_restored"]
    assert rm["rebuild"]["events_replayed"] >= 3
    assert rm["rm_terminal_count"] == 1
    assert rm["rm_terminal_row"]["terminal_event_id"] == rm["ledger_terminal"]["event_id"]
    assert rm["rm_session_row"]["state"] == "terminal"
    assert rm["query_only"] == 1


def _green_readmodel_not_truth(f: dict) -> None:
    rm = f["readmodel"]
    # 删派生行 → 视图退化，但账本/重放不变；重建可无损恢复
    assert rm["hash_after_delete"] != rm["hash_before"]
    assert rm["view_after_delete"]["terminal_seq"] is None
    assert rm["ledger_terminal_after_delete"] is True
    assert rm["ledger_count_before"] == rm["ledger_count_after"] == 1
    assert rm["ledger_bytes_equal"] is True


def _green_replay_matches_ledger(f: dict) -> None:
    rm = f["readmodel"]
    assert rm["replay"]["status"] == 200
    assert rm["replay"]["terminal_count"] == 1
    assert rm["replay"]["terminal_seq"] == rm["ledger_terminal"]["seq"]
    assert rm["replay"]["seqs"] == [int(x["seq"]) for x in rm["seeded"].values()]


RED = {
    "after_seq_inclusive": _red_after_seq_inclusive,
    "last_event_id_repeats_anchor": _red_last_event_id_repeats_anchor,
    "gap_is_200": _red_gap_is_200,
    "gap_midstream_flagged": _red_gap_midstream_flagged,
    "rebuild_unequal": _red_rebuild_unequal,
    "readmodel_writes_truth": _red_readmodel_writes_truth,
    "readmodel_is_truth": _red_readmodel_is_truth,
    "replay_extra_terminal": _red_replay_extra_terminal,
}

GREEN = {
    "after_seq_exclusive": _green_after_seq_exclusive,
    "last_event_id_exclusive": _green_last_event_id_exclusive,
    "no_data_after_terminal": _green_no_data_after_terminal,
    "gap_is_explicit_409": _green_gap_is_explicit_409,
    "gap_first_window_only": _green_gap_first_window_only,
    "unknown_last_event_id_is_400": _green_unknown_last_event_id_is_400,
    "rebuild_hash_equal": _green_rebuild_hash_equal,
    "readmodel_not_truth": _green_readmodel_not_truth,
    "replay_matches_ledger": _green_replay_matches_ledger,
}


# --------------------------------------------------------------------------- evidence


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _write_evidence(out: Path, facts: dict, rows: list[dict], red_hits: int,
                    green_pass: int, wall_s: float) -> None:
    rm = facts["readmodel"]
    reconcile = {
        "schema_version": "1.0.0",
        "session_id": SID,
        "sources": {
            "ledger": {
                "terminal_count": rm["ledger_count_after"],
                "terminal_event_id": rm["ledger_terminal"]["event_id"],
                "terminal_seq": rm["ledger_terminal"]["seq"],
                "terminal_id": rm["ledger_terminal"]["terminal_id"],
                "reason": rm["ledger_terminal"]["reason"],
            },
            "readmodel": {
                "rm_session_state": rm["rm_session_row"]["state"],
                "rm_terminal_count": rm["rm_terminal_count"],
                "terminal_event_id": rm["rm_terminal_row"]["terminal_event_id"],
                "terminal_seq": int(rm["rm_terminal_row"]["terminal_seq"]),
            },
            "readmodel_view": {
                "state": rm["view"]["state"],
                "terminal_event_id": rm["view"]["terminal_event_id"],
                "terminal_seq": rm["view"]["terminal_seq"],
            },
            "replay_sse": {
                "terminal_count": rm["replay"]["terminal_count"],
                "terminal_seq": rm["replay"]["terminal_seq"],
            },
        },
        "consistent": (
            rm["ledger_count_after"] == 1
            and rm["rm_terminal_count"] == 1
            and rm["replay"]["terminal_count"] == 1
            and rm["rm_terminal_row"]["terminal_event_id"] == rm["ledger_terminal"]["event_id"]
            and int(rm["rm_terminal_row"]["terminal_seq"]) == rm["ledger_terminal"]["seq"]
            and int(rm["replay"]["terminal_seq"]) == rm["ledger_terminal"]["seq"]
            and rm["view"]["state"] == "terminal"
            and rm["view"]["terminal_event_id"] == rm["ledger_terminal"]["event_id"]
        ),
        "note": (
            "三方（+重放）对账：账本 event / 读模型 rm_* / 只读视图 API / HTTP SSE 重放。"
            " 原生 V2 `/state`（SessionStateView）属 TX-3/adapter 面，本 case 离线不启动核，"
            " 视图源 = readmodel query（读模型消费者面），不作真相。"
        ),
    }
    reconcile_name = "reconcile" + ".json"
    (out / reconcile_name).write_text(
        json.dumps(reconcile, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    assertions = {
        "schema_version": "1.0.0",
        "case": "TX-5 replay / read model / gap / reconcile",
        "instrument_self_check": {
            "sse_fetch_calls": {
                "after_seq": facts["sse"]["after_seq"].get("fetch_calls"),
                "last_event_id": facts["sse"]["last_event_id"].get("fetch_calls"),
            },
            "observation_occurred": (
                (facts["sse"]["after_seq"].get("fetch_calls") or 0) > 0
                and facts["sse"]["after_seq"]["seqs"] == [2, 3]
                and rm["rebuild"]["events_replayed"] >= 3
                and rm["ledger_count_after"] == 1
            ),
            "gap_observed_status": facts["sse"]["gap_after"]["status"],
            "readmodel_events_replayed": rm["rebuild"]["events_replayed"],
            "ledger_query_only": rm["query_only"],
        },
        "code_wall": {
            "hard_deadline_s": HARD_DEADLINE_S,
            "backend": "threading.Timer + os._exit",
            "armed": _WATCHDOG_STATE["armed"],
            "daemon": _WATCHDOG_STATE["daemon"],
            "interval_s": _WATCHDOG_STATE["interval_s"],
            "triggered": _WATCHDOG_STATE["triggered"],
        },
        "boundaries": {
            "gap_detection_scope": (
                "first-window only: `_assert_replay_window` fetches limit=1 and only checks "
                "the first event after cursor == after_seq+1"
            ),
            "gap_midstream_unflagged": {
                "rows": [0, 1, 3],
                "status": facts["sse"]["gap_midstream"]["status"],
                "seqs": facts["sse"]["gap_midstream"]["seqs"],
                "note": "mid-stream hole (missing seq=2) passes first-window check; NOT full-stream gap guarantee",
            },
            "last_event_id_anchor_scan_limit": 5000,
            "last_event_id_anchor_scope": (
                "EventPort.fetch_events resolves Last-Event-ID by scanning "
                "{after_seq:-1, limit:5000}; anchor beyond the first 5000 events -> spurious "
                "EUREKA_BAD_REQUEST. StubService (this test) scans the whole in-memory list, so "
                "the 5000 boundary is NOT exercised here."
            ),
            "sse_transport": "in-process http.server + StubService (http_api layer only)",
            "not_covered": [
                "EventPort real /internal/event/query",
                "real kernel",
                "bridge",
                "mid-stream (non-first-window) gap detection",
                "Last-Event-ID anchor beyond 5000 events",
            ],
            "assert_replay_window_side_effect": (
                "not independently proven: StubService read-only; whether the real service's "
                "fetch_events triggers state-projection side effects is outside this leaf's write surface"
            ),
        },
        "assertions": rows,
        "counts": {"red_hit": red_hits, "red_total": len(RED),
                   "green_pass": green_pass, "green_total": len(GREEN)},
        "wall_actual_s": round(wall_s, 3),
    }
    (out / "assertions.json").write_text(
        json.dumps(assertions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    red_green = {
        "red": {"expected": "AssertionError on all", "hit": red_hits, "total": len(RED),
                "passed": red_hits == len(RED)},
        "green": {"expected": "pass on all", "passed_count": green_pass, "total": len(GREEN),
                  "passed": green_pass == len(GREEN)},
        "non_tautological": red_hits == len(RED) and green_pass == len(GREEN),
        "verdict": "PASS" if (red_hits == len(RED) and green_pass == len(GREEN)) else "FAIL",
    }
    (out / "red_green.json").write_text(
        json.dumps(red_green, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    fixture = {
        "inputs": {
            "session/http_api.py": _sha(Path(_HERE) / "http_api.py"),
            "event/store.py": _sha(Path(_MODULE_DIR) / "event" / "store.py"),
            "readmodel/projector.py": _sha(Path(_MODULE_DIR) / "readmodel" / "projector.py"),
            "test_tx5_replay.py": _sha(Path(__file__)),
        },
        "env": {"python": sys.version.split()[0], "mode": "in-process temp sqlite + localhost SSE"},
        "fixture": {
            "session_id": SID,
            "ledger_terminal": facts["readmodel"]["ledger_terminal"],
            "seeded": facts["readmodel"]["seeded"],
            "rebuild": {
                "events_replayed": facts["readmodel"]["rebuild"]["events_replayed"],
                "equal": facts["readmodel"]["rebuild"]["equal"],
            },
        },
        "note": "不依赖 dev / 真实核 / 桥；账本与读模型均为临时 sqlite，finally 清理。",
    }
    (out / "fixture.json").write_text(
        json.dumps(fixture, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "tx5_result.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "verdict": red_green["verdict"],
                "red": f"{red_hits}/{len(RED)}",
                "green": f"{green_pass}/{len(GREEN)}",
                "wall_actual_s": round(wall_s, 3),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def run(out: Path | None = None) -> int:
    if out is None:
        ap = argparse.ArgumentParser()
        ap.add_argument("--out", required=True)
        out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)

    start = time.monotonic()
    watchdog = _arm_watchdog()
    try:
        heartbeat("start")
        facts = _build_facts()
        heartbeat("collected")

        rows: list[dict] = []
        red_hits = 0
        for name, fn in RED.items():
            try:
                fn(facts)
            except AssertionError as exc:
                rows.append({"id": f"R-{name}", "phase": "RED", "expected": "AssertionError",
                             "actual": "AssertionError", "passed": True, "note": str(exc)})
                red_hits += 1
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
            else:
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": "no exception (恒真判据)"})

        green_pass = 0
        for name, fn in GREEN.items():
            try:
                fn(facts)
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
            else:
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": True})
                green_pass += 1

        wall = time.monotonic() - start
        _write_evidence(out, facts, rows, red_hits, green_pass, wall)
        heartbeat("done", {"red": red_hits, "green": green_pass})
        ok = red_hits == len(RED) and green_pass == len(GREEN)
        print(json.dumps({"case": "TX-5", "red": f"{red_hits}/{len(RED)}",
                          "green": f"{green_pass}/{len(GREEN)}", "wall_s": round(wall, 3)},
                         ensure_ascii=False))
        return 0 if ok else 1
    finally:
        watchdog.cancel()


def test_tx5_replay_evidence(tmp_path):
    assert run(out=Path(tmp_path)) == 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
