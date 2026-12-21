"""W4 independent composition evidence for ursl-user-message-undo.

This script is written by W4 (independent verifier). It does NOT import W1/W2/W3
assertions or consume their self-reports. It builds its own multi-turn fixtures
and asserts the rewind invariants from the outside.

Part A - real persistence composition:
    real EventStore + LocalEventStorePort + real ReadModelProjector / ReadModelQuery
    (3 turns; rewind the 2nd user message; assert truncation, read model, durable
     model rebuild via the real _project_history_nodes, hidden coupling, and
     re-append without unique-key / seq conflicts).

Part B - real ExecutionService composition:
    real ExecutionService + HTTP API (session/test_execution harness wiring, fake
    event port) with 3 driven turns; rewind the middle user message; assert
    /message + _model_messages exclude deleted text, the 8 execution-state fields
    are reset, and a subsequent prompt continues at new_head+1 without conflict.

Code-level wall: 120s hard (async exception into main thread), resource gate:
system avail >= 6144MB and process RSS <= 1024MB. finally: exact cleanup.

Exit code 0 = all checks PASS; 1 = at least one FAIL; 97 = wall; 98 = resource;
2 = script/setup error.
"""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
PROK = os.path.join(MODULES, "模块i_EurekaProkaryon")
SESSION = os.path.join(PROK, "session")
AEP = os.path.join(PROK, "aep")
for p in (MODULES, PROK, SESSION, AEP):
    if p not in sys.path:
        sys.path.insert(0, p)

WALL_S = 120.0
RSS_LIMIT_MB = 1024.0
AVAIL_FLOOR_MB = 6144.0


class WallTimeout(BaseException):
    pass


def _raise_in_thread(thread_id: int, exc_type: type) -> bool:
    setter = ctypes.pythonapi.PyThreadState_SetAsyncExc
    setter.argtypes = [ctypes.c_ulong, ctypes.py_object]
    setter.restype = ctypes.c_int
    n = setter(ctypes.c_ulong(thread_id), ctypes.py_object(exc_type))
    if n > 1:
        setter(ctypes.c_ulong(thread_id), ctypes.py_object(SystemExit))
        return False
    return n == 1


def _system_avail_mb() -> float:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]
    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
        return -1.0
    return st.ullAvailPhys / (1024.0 * 1024.0)


def _process_rss_mb() -> float:
    try:
        import psutil

        return psutil.Process(os.getpid()).memory_info().rss / (1024.0 * 1024.0)
    except Exception:
        pass
    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]
    pmc = PROCESS_MEMORY_COUNTERS()
    pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    try:
        ok = ctypes.windll.kernel32.K32GetProcessMemoryInfo(
            handle, ctypes.byref(pmc), pmc.cb)
    except Exception:
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb)
    if not ok:
        return -1.0
    return pmc.WorkingSetSize / (1024.0 * 1024.0)


class Checks:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def check(self, cid: str, ok: bool, detail: str) -> bool:
        self.items.append({"id": cid, "ok": bool(ok), "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {cid}: {detail}")
        return bool(ok)

    def summary(self) -> dict:
        failed = [x for x in self.items if not x["ok"]]
        return {
            "total": len(self.items),
            "passed": len(self.items) - len(failed),
            "failed": len(failed),
            "failed_ids": [x["id"] for x in failed],
            "items": self.items,
        }


def _env(agg: str, etype: str, data: dict, token: int) -> dict:
    return {
        "event_id": "evt_" + uuid.uuid4().hex[:20],
        "aggregate_id": agg,
        "seq": None,
        "type": etype,
        "data": data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": token,
        "schema_version": 1,
        "appended_at_ms": None,
    }


def _scalar(conn: sqlite3.Connection, sql: str, params=()):
    row = conn.execute(sql, params).fetchone()
    return None if row is None else row[0]


def part_a_real_persistence(chk: Checks) -> dict:
    from 模块i_EurekaProkaryon.event.port import LocalEventStorePort
    from 模块i_EurekaProkaryon.event.store import EventStore
    from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector
    from 模块i_EurekaProkaryon.readmodel.query import ReadModelQuery
    from 模块i_EurekaProkaryon.session.execution import _project_history_nodes

    root = tempfile.mkdtemp(prefix="w4_rewind_comp_")
    db = os.path.join(root, "prokaryon.db")
    store = None
    projector = None
    query = None
    info: dict = {"db": db}
    try:
        store = EventStore(db)
        agg = "ses_" + uuid.uuid4().hex[:24]
        port = LocalEventStorePort(store)
        token = port.acquire_lease(agg, "w4-exec", "shard-w4").fencing_token

        def app(etype: str, data: dict) -> int:
            return int(port.append(_env(agg, etype, data, token)).seq)

        seq: dict[str, int] = {}
        seq["created"] = app("session.created", {"agent": "eureka"})
        seq["u1"] = app("message.user", {"message_id": "msg_u1", "role": "user",
                                        "text": "turn-one-keep"})
        seq["a1"] = app("message.assistant", {"message_id": "msg_a1", "role": "assistant"})
        seq["p1"] = app("part.text", {"message_id": "msg_a1", "part_id": "prt_a1",
                                      "type": "text", "data": {"text": "reply-one-keep"}})
        seq["t1"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
        seq["u2"] = app("message.user", {"message_id": "msg_u2", "role": "user",
                                        "text": "turn-two-delete"})
        seq["a2"] = app("message.assistant", {"message_id": "msg_a2", "role": "assistant"})
        seq["p2"] = app("part.text", {"message_id": "msg_a2", "part_id": "prt_a2",
                                      "type": "text", "data": {"text": "reply-two-delete"}})
        seq["t2"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
        seq["u3"] = app("message.user", {"message_id": "msg_u3", "role": "user",
                                        "text": "turn-three-delete"})
        seq["a3"] = app("message.assistant", {"message_id": "msg_a3", "role": "assistant"})
        seq["p3"] = app("part.text", {"message_id": "msg_a3", "part_id": "prt_a3",
                                      "type": "text", "data": {"text": "reply-three-delete"}})
        seq["t3"] = int(port.terminal(agg, token, {"reason": "completed"}).seq)
        # Mirror the real execution path (ExecutionService releases the lease on terminal):
        # rewind's precondition is "no active lease". Release here so Part A exercises the
        # documented busy-gate precondition instead of bypassing it with a held lease.
        port.release_lease(agg, "w4-exec", "shard-w4", token)
        info["seq"] = seq

        projector = ReadModelProjector(db)
        projector.catch_up()
        qconn = projector._conn
        pre_msgs = _scalar(qconn, "SELECT COUNT(*) FROM rm_message WHERE session_id = ?", (agg,))
        pre_parts = _scalar(qconn, "SELECT COUNT(*) FROM rm_part WHERE session_id = ?", (agg,))
        chk.check("A.pre.fixture", pre_msgs == 6 and pre_parts == 3,
                  f"built 3 turns: rm_message={pre_msgs}, rm_part={pre_parts}")

        before = seq["u2"]  # k-th user message = 2nd user
        removed = store.rewind(agg, before)
        info["rewind"] = removed
        chk.check("A.rewind.return",
                  removed == {"removed_events": (seq["t3"] - before + 1), "new_head_seq": before - 1},
                  f"removed={removed}, before_seq={before}")

        # (a) event rows / rm_message / rm_part only carry seq < k
        ev_seqs = [int(r["seq"]) for r in store.list_events(agg)]
        chk.check("A.a.event_rows", ev_seqs == list(range(0, before)),
                  f"event seqs={ev_seqs}")
        rm_msg_rows = qconn.execute(
            "SELECT message_id, seq FROM rm_message WHERE session_id = ? ORDER BY seq", (agg,)
        ).fetchall()
        chk.check("A.a.rm_message",
                  [(r["message_id"], int(r["seq"])) for r in rm_msg_rows]
                  == [("msg_u1", seq["u1"]), ("msg_a1", seq["a1"])],
                  f"rm_message={[(r['message_id'], int(r['seq'])) for r in rm_msg_rows]}")
        rm_part_ids = [r[0] for r in qconn.execute(
            "SELECT part_id FROM rm_part WHERE session_id = ? ORDER BY seq", (agg,)).fetchall()]
        chk.check("A.a.rm_part", rm_part_ids == ["prt_a1"], f"rm_part={rm_part_ids}")

        # (b) ReadModelQuery.list_messages excludes deleted content
        query = ReadModelQuery(db)
        view = query.list_messages(agg, after_seq=-1, limit=100)
        chk.check("A.b.query.not_none", isinstance(view, dict) and view.get("session_id") == agg,
                  "ReadModelQuery.list_messages returned a view")
        seqs_left = [int(m["seq"]) for m in (view or {}).get("messages", [])]
        blob = json.dumps(view or {}, ensure_ascii=False)
        chk.check("A.b.query.seq_bound",
                  bool(seqs_left) and all(s < before for s in seqs_left),
                  f"message seqs={seqs_left}")
        chk.check("A.b.query.no_deleted_text",
                  "turn-two-delete" not in blob and "turn-three-delete" not in blob
                  and "reply-two-delete" not in blob,
                  "deleted user/assistant/part text absent from list_messages view")
        chk.check("A.b.query.keep_text", "turn-one-keep" in blob,
                  "pre-target text still present in list_messages view")

        # (c) durable model rebuild (real _project_history_nodes, what _model_messages uses
        #     after eviction / after rewind's sess.messages rebuild) excludes deleted text
        nodes = _project_history_nodes(store.list_events(agg))
        model_blob = json.dumps(
            [{"role": n.role,
              "texts": [(p.get("data") or {}).get("text") for p in n.parts]}
             for n in nodes], ensure_ascii=False, default=str)
        chk.check("A.c.model_rebuild.no_deleted_text",
                  "turn-two-delete" not in model_blob and "reply-two-delete" not in model_blob
                  and "turn-three-delete" not in model_blob,
                  f"durable rebuild roles/texts={model_blob}")
        chk.check("A.c.model_rebuild.keep_text", "turn-one-keep" in model_blob,
                  "pre-target durable content retained for model replay")

        # (d) hidden coupling
        outbox_seqs = {int(r[0]) for r in qconn.execute(
            "SELECT seq FROM outbox WHERE aggregate_id = ?", (agg,)).fetchall()}
        chk.check("A.d.outbox", outbox_seqs == set(range(0, before)),
                  f"outbox seqs={sorted(outbox_seqs)}")
        term_rows = qconn.execute(
            "SELECT run_start_seq, terminal_seq FROM event_run_terminal"
            " WHERE aggregate_id = ? ORDER BY run_start_seq", (agg,)).fetchall()
        term_pairs = [(int(r[0]), int(r[1])) for r in term_rows]
        chk.check("A.d.event_run_terminal",
                  all(t < before for _, t in term_pairs) and term_pairs == [(0, seq["t1"])],
                  f"event_run_terminal={term_pairs}")
        event_seq = int(_scalar(qconn, "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (agg,)))
        chk.check("A.d.event_sequence", event_seq == before - 1,
                  f"event_sequence={event_seq} (new head={before - 1})")
        watermark = int(_scalar(qconn, "SELECT projected_seq FROM rm_watermark WHERE aggregate_id = ?", (agg,)))
        chk.check("A.d.rm_watermark", watermark == before - 1,
                  f"rm_watermark={watermark} (new head={before - 1})")
        lease_states = [r[0] for r in qconn.execute(
            "SELECT state FROM aep_lease WHERE session_id = ?", (agg,)).fetchall()]
        chk.check("A.d.aep_lease", not any(s in ("active", "draining") for s in lease_states),
                  f"aep_lease states={lease_states}")

        # (e) re-append a new user + terminal after rewind must not conflict
        token2 = port.acquire_lease(agg, "w4-exec-2", "shard-w4").fencing_token
        new_u = int(port.append(_env(agg, "message.user",
                                     {"message_id": "msg_u_new", "role": "user",
                                      "text": "after-rewind-new"}, token2)).seq)
        new_t = int(port.terminal(agg, token2, {"reason": "completed"}).seq)
        info["reappend"] = {"user_seq": new_u, "terminal_seq": new_t}
        chk.check("A.e.reappend.seq_continue", new_u == before and new_t == before + 1,
                  f"new user seq={new_u} (expect {before}), terminal seq={new_t} (expect {before + 1})")
        after_seqs = [int(r["seq"]) for r in store.list_events(agg)]
        chk.check("A.e.reappend.no_gap_no_dup",
                  after_seqs == list(range(0, before + 2)),
                  f"event seqs after re-append={after_seqs}")
        outbox_after = {int(r[0]) for r in qconn.execute(
            "SELECT seq FROM outbox WHERE aggregate_id = ?", (agg,)).fetchall()}
        chk.check("A.e.reappend.outbox", outbox_after == set(range(0, before + 2)),
                  f"outbox seqs after re-append={sorted(outbox_after)}")

        # fresh projector to prove the read model can keep projecting after rewind
        projector2 = ReadModelProjector(db)
        try:
            applied = projector2.catch_up()
        finally:
            projector2.close()
        query2 = ReadModelQuery(db)
        try:
            view2 = query2.list_messages(agg, after_seq=-1, limit=100)
        finally:
            query2.close()
        blob2 = json.dumps(view2 or {}, ensure_ascii=False)
        seqs2 = [int(m["seq"]) for m in (view2 or {}).get("messages", [])]
        chk.check("A.e.reappend.projects",
                  (view2 is not None) and ("after-rewind-new" in blob2)
                  and all(s < before + 2 for s in seqs2),
                  f"post-reappend list_messages seqs={seqs2}, applied={applied}")
        info["post_reappend"] = {"seqs": seqs2, "applied": applied}
        return info
    finally:
        for obj in (query, projector):
            try:
                if obj is not None:
                    obj.close()
            except Exception:
                pass
        if store is not None:
            try:
                store.close()
            except Exception:
                pass
        shutil.rmtree(root, ignore_errors=True)


def part_a2_fault_injection(chk: Checks) -> dict:
    """W4-authored fault injection: abort mid-transaction must leave every table unchanged."""
    from 模块i_EurekaProkaryon.event.port import LocalEventStorePort
    from 模块i_EurekaProkaryon.event.store import EventStore
    from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector

    root = tempfile.mkdtemp(prefix="w4_rewind_tx_")
    db = os.path.join(root, "prokaryon.db")
    store = None
    projector = None
    side = None
    info: dict = {"db": db}
    try:
        store = EventStore(db)
        agg = "ses_" + uuid.uuid4().hex[:24]
        port = LocalEventStorePort(store)
        token = port.acquire_lease(agg, "w4-tx", "shard-w4").fencing_token

        def app(etype: str, data: dict) -> int:
            return int(port.append(_env(agg, etype, data, token)).seq)

        app("session.created", {"agent": "eureka"})
        u1 = app("message.user", {"message_id": "tx_u1", "role": "user", "text": "keep"})
        a1 = app("message.assistant", {"message_id": "tx_a1", "role": "assistant"})
        app("part.text", {"message_id": "tx_a1", "part_id": "tx_p1", "type": "text",
                          "data": {"text": "reply"}})
        port.terminal(agg, token, {"reason": "completed"})
        u2 = app("message.user", {"message_id": "tx_u2", "role": "user", "text": "drop"})
        a2 = app("message.assistant", {"message_id": "tx_a2", "role": "assistant"})
        port.terminal(agg, token, {"reason": "completed"})
        before = u2
        info["before_seq"] = before

        projector = ReadModelProjector(db)
        projector.catch_up()
        conn = projector._conn
        snap = {
            "events": store.count_events(agg),
            "latest": store.latest_seq(agg),
            "seq": int(_scalar(conn, "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (agg,))),
            "msgs": int(_scalar(conn, "SELECT COUNT(*) FROM rm_message WHERE session_id = ?", (agg,))),
            "parts": int(_scalar(conn, "SELECT COUNT(*) FROM rm_part WHERE session_id = ?", (agg,))),
            "terms": int(_scalar(conn, "SELECT COUNT(*) FROM event_run_terminal WHERE aggregate_id = ?", (agg,))),
        }
        side = sqlite3.connect(db, timeout=5)
        side.execute("CREATE TRIGGER w4_boom BEFORE DELETE ON rm_message"
                     " BEGIN SELECT RAISE(ABORT, 'w4-boom'); END")
        side.commit()
        raised = False
        try:
            store.rewind(agg, before)
        except sqlite3.Error:
            raised = True
        after = {
            "events": store.count_events(agg),
            "latest": store.latest_seq(agg),
            "seq": int(_scalar(conn, "SELECT seq FROM event_sequence WHERE aggregate_id = ?", (agg,))),
            "msgs": int(_scalar(conn, "SELECT COUNT(*) FROM rm_message WHERE session_id = ?", (agg,))),
            "parts": int(_scalar(conn, "SELECT COUNT(*) FROM rm_part WHERE session_id = ?", (agg,))),
            "terms": int(_scalar(conn, "SELECT COUNT(*) FROM event_run_terminal WHERE aggregate_id = ?", (agg,))),
        }
        info["snapshot"] = {"before": snap, "after": after}
        chk.check("A2.tx.mid_failure_raised", raised, "rewind raised sqlite3.Error on injected abort")
        chk.check("A2.tx.no_partial_delete", snap == after,
                  f"snapshot unchanged: {snap} == {after}")
        return info
    finally:
        if side is not None:
            try:
                side.execute("DROP TRIGGER IF EXISTS w4_boom")
                side.commit()
            except Exception:
                pass
            side.close()
        if projector is not None:
            try:
                projector.close()
            except Exception:
                pass
        if store is not None:
            try:
                store.close()
            except Exception:
                pass
        shutil.rmtree(root, ignore_errors=True)


def part_b_execution_service(chk: Checks) -> dict:
    from test_execution import _create, _make_runtime, _request, _wait
    from ids import new_message_id, new_session_id

    rt = _make_runtime(steps=2, step_ms=1)
    info: dict = {}
    try:
        sid = new_session_id()
        st, body = _create(rt, sid)
        chk.check("B.pre.create", st == 201, f"create status={st}")

        def terminals():
            return [r for r in rt.event_port.events_for(sid)
                    if r["type"] == "session.terminal"]

        def drive(text: str, n: int) -> str:
            mid = new_message_id()
            status, payload = _request(rt, "POST", f"/session/{sid}/prompt",
                                       {"message_id": mid, "text": text, "delivery": "steer"})
            assert status == 202, (status, payload)
            assert _wait(lambda: len(terminals()) >= n, timeout=15), f"turn {n} did not terminalize"
            return mid

        m1 = drive("svc-turn-one-keep", 1)
        m2 = drive("svc-turn-two-delete", 2)
        m3 = drive("svc-turn-three-delete", 3)

        events = rt.event_port.events_for(sid)
        user_seq = {((r.get("data") or {}).get("message_id")): int(r["seq"]) for r in events
                    if r["type"] == "message.user"}
        before = user_seq[m2]
        total_before = len(events)
        info["before_seq"] = before

        status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                                {"before_message_id": m2})
        chk.check("B.rewind.http", status == 200 and body.get("ok") is True,
                  f"status={status}, body={ {k: body.get(k) for k in ('ok', 'before_seq', 'new_head_seq', 'removed_events')} }")
        chk.check("B.rewind.envelope",
                  body.get("before_seq") == before
                  and body.get("new_head_seq") == before - 1
                  and body.get("removed_events") == total_before - before,
                  f"before_seq={body.get('before_seq')}, new_head_seq={body.get('new_head_seq')}, "
                  f"removed_events={body.get('removed_events')}")

        # (a) events truncated at DB port level
        ev_seqs = [int(r["seq"]) for r in rt.event_port.events_for(sid)]
        chk.check("B.a.event_truncated",
                  bool(ev_seqs) and max(ev_seqs) == before - 1,
                  f"max event seq={max(ev_seqs) if ev_seqs else None} (expect {before - 1})")

        # (b) /message view
        status, view = _request(rt, "GET", f"/session/{sid}/message?after_seq=-1&limit=100")
        texts = []
        for msg in (view or {}).get("messages", []):
            if isinstance(msg.get("content"), str):
                texts.append(msg["content"])
            for part in msg.get("parts") or []:
                texts.append(str((part.get("data") or {}).get("text") or ""))
        joined = " ".join(texts)
        chk.check("B.b.message_view",
                  status == 200 and "svc-turn-two-delete" not in joined
                  and "svc-turn-three-delete" not in joined and "svc-turn-one-keep" in joined,
                  f"message status={status}, kept turn-one={('svc-turn-one-keep' in joined)}")

        # (c) model context
        sess = rt.service._sessions[sid]
        model_items = rt.service._model_messages(sess)
        model_blob = json.dumps(model_items, ensure_ascii=False, default=str)
        chk.check("B.c.model_messages",
                  "svc-turn-two-delete" not in model_blob
                  and "svc-turn-three-delete" not in model_blob
                  and "svc-turn-one-keep" in model_blob,
                  f"model_items={len(model_items)}")

        # (d) 8 execution-state fields reset
        fields = {
            "seq": sess.seq == before - 1,
            "expected_next_seq": sess.expected_next_seq is None,
            "active_message_id": sess.active_message_id is None,
            "assistant_message_id": sess.assistant_message_id is None,
            "messages_evicted_upto_seq": sess.messages_evicted_upto_seq == -1,
            "pending": len(sess.pending) == 0,
            "prompts": len(sess.prompts) == 0,
            "run_start_seq": sess.run_start_seq >= 0,
        }
        chk.check("B.d.exec_fields", all(fields.values()),
                  f"fields={fields}")

        # (e) re-prompt after rewind does not conflict
        new_mid = new_message_id()
        status, payload = _request(rt, "POST", f"/session/{sid}/prompt",
                                   {"message_id": new_mid, "text": "svc-after-rewind",
                                    "delivery": "steer"})
        chk.check("B.e.reprompt.admitted",
                  status == 202 and payload.get("admitted_seq") == before,
                  f"status={status}, admitted_seq={payload.get('admitted_seq')} (expect {before})")
        chk.check("B.e.reprompt.terminal",
                  bool(_wait(lambda: len(terminals()) >= 2, timeout=15)),
                  f"terminal count={len(terminals())}")
        final_seqs = [int(r["seq"]) for r in rt.event_port.events_for(sid)]
        chk.check("B.e.reprompt.no_dup", len(final_seqs) == len(set(final_seqs))
                  and max(final_seqs) >= before + 1,
                  f"final max seq={max(final_seqs) if final_seqs else None}")
        return info
    finally:
        try:
            rt.app.stop()
        except Exception:
            pass
        for closer in (lambda: rt.server.shutdown(), lambda: rt.server.server_close(),
                       lambda: rt.thread.join(timeout=5)):
            try:
                closer()
            except Exception:
                pass


def main() -> int:
    avail = _system_avail_mb()
    rss = _process_rss_mb()
    print(f"[RESOURCE] avail_mb={avail:.1f} rss_mb={rss:.1f} "
          f"(floor={AVAIL_FLOOR_MB}, rss_limit={RSS_LIMIT_MB})")
    if avail > 0 and avail < AVAIL_FLOOR_MB:
        print(f"[RESOURCE] BLOCKED: avail {avail:.1f}MB < {AVAIL_FLOOR_MB}MB")
        return 98
    if rss > RSS_LIMIT_MB:
        print(f"[RESOURCE] FAIL: rss {rss:.1f}MB > {RSS_LIMIT_MB}MB")
        return 98

    main_tid = threading.get_ident()
    fired = threading.Event()

    def _watch() -> None:
        if fired.wait(WALL_S):
            return
        print(f"[WALL] {WALL_S}s exceeded -> abort")
        _raise_in_thread(main_tid, WallTimeout)

    wd = threading.Thread(target=_watch, name="w4-wall", daemon=True)
    wd.start()

    chk = Checks()
    payload: dict = {"wall_s": WALL_S, "avail_mb": round(avail, 1), "rss_mb": round(rss, 1)}
    rc = 2
    try:
        try:
            payload["part_a"] = part_a_real_persistence(chk)
        except WallTimeout:
            raise
        except Exception as exc:
            payload["part_a_error"] = f"{type(exc).__name__}: {exc}"
            payload["part_a_trace"] = traceback.format_exc()
            chk.check("A.part.executed", False, payload["part_a_error"])

        try:
            payload["part_a2"] = part_a2_fault_injection(chk)
        except WallTimeout:
            raise
        except Exception as exc:
            payload["part_a2_error"] = f"{type(exc).__name__}: {exc}"
            payload["part_a2_trace"] = traceback.format_exc()
            chk.check("A2.part.executed", False, payload["part_a2_error"])

        try:
            payload["part_b"] = part_b_execution_service(chk)
        except WallTimeout:
            raise
        except Exception as exc:
            payload["part_b_error"] = f"{type(exc).__name__}: {exc}"
            payload["part_b_trace"] = traceback.format_exc()
            chk.check("B.part.executed", False, payload["part_b_error"])

        payload["checks"] = chk.summary()
        payload["resource_after"] = {"avail_mb": round(_system_avail_mb(), 1),
                                     "rss_mb": round(_process_rss_mb(), 1)}
        rc = 0 if payload["checks"]["failed"] == 0 else 1
    except WallTimeout:
        payload["wall_timeout"] = True
        payload["checks"] = chk.summary()
        rc = 97
    finally:
        fired.set()
        wd.join(timeout=1.0)

    out_dir = os.path.join(HERE, "..")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "w4_composition_result.json")
    with open(os.path.abspath(out_path), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[RESULT] rc={rc} summary={payload.get('checks', {}).get('total')} checks, "
          f"{payload.get('checks', {}).get('failed')} failed -> {os.path.abspath(out_path)}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
