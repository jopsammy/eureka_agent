# -*- coding: utf-8 -*-
"""L-P 波形：生成隔离的梯级 event 账本库（10k / 100k / 1M events）。

真实 schema：用真实 ``event.store.EventStore`` 建表（event / event_sequence /
aep_lease / outbox / event_run_terminal + 唯一索引），再用裸 sqlite3 连接**只做
INSERT**（append-only；不 DELETE/UPDATE 任何账本行）把合成事件灌入 ``event`` 与
``event_sequence``。不改任何源库；每档独立目录。

建模口径（soak 真实形态）：会话数固定 ≈1100（对齐生产基线 1101），靠**每会话事件数
增长**（长会话 / 长对话累积）达到目标事件数，而不是靠会话数爆炸。这样：
  - rm_session ≈ 1100（status/list 分页稳定，<= 4000 上限）
  - rm_message / rm_part 随事件数增长（真实投影工作量）
事件类型 = 执行面真实落账形：session.created / message.user / part.text /
message.assistant / session.state_changed。

事件序列（每会话）：
  seq0  session.created
  turn t: message.user -> part.text -> message.assistant -> part.text   (4/turn)
  last  session.state_changed {state:"idle"}

用法： python gen_db.py <target_events>
产物： <L-P>/db/s<target>/truth.db + gen_meta.json
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import time

REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

BASE = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P")
SESSIONS = 1100
BASE_MS = 1_700_000_000_000  # 固定 epoch 基准，确定性


def build(target: int) -> dict:
    dbdir = os.path.join(BASE, "db", "s%d" % target)
    os.makedirs(dbdir, exist_ok=True)
    dbpath = os.path.join(dbdir, "truth.db")
    meta_path = os.path.join(dbdir, "gen_meta.json")
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        if meta.get("db_exists") and os.path.exists(dbpath):
            # 校验计数一致则复用
            conn = sqlite3.connect(dbpath)
            try:
                n = conn.execute("SELECT COUNT(*) FROM event").fetchone()[0]
            finally:
                conn.close()
            if n == meta.get("actual_events"):
                print("[gen] reuse s%d actual_events=%d" % (target, n))
                return meta

    for suf in ("", "-wal", "-shm"):
        p = dbpath + suf
        if os.path.exists(p):
            os.remove(p)

    t0 = time.monotonic()
    # 1) 真实 DDL（含 outbox）：EventStore 初始化后立即关闭，只留表结构。
    try:
        from modules.模块i_EurekaProkaryon.event.store import EventStore
        st = EventStore(dbpath)
        st.close()
        schema_by = "EventStore(init_schema=True)"
    except Exception as exc:  # noqa: BLE001
        raise SystemExit("EventStore schema init failed: %r" % (exc,))
    print("[gen] schema ready (%s) in %.2fs" % (schema_by, time.monotonic() - t0))

    # 2) 计算每会话 turn 数，逼近 target。
    turns = max(1, int(round((target / float(SESSIONS) - 2) / 4.0)))
    ev_per_session = 2 + 4 * turns

    # 3) 裸连接批量 INSERT（append-only；单事务）。
    conn = sqlite3.connect(dbpath)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    ev_rows = []
    seq_rows = []
    now_ms = BASE_MS
    for si in range(SESSIONS):
        sid = "ses_synth_%04d" % si
        created = BASE_MS + si * 1000
        seq = 0

        def ev(typ, data):
            nonlocal seq, now_ms
            now_ms += 1
            eid = "%s:%06d" % (sid, seq)
            ev_rows.append((eid, sid, seq, typ, json.dumps(data, ensure_ascii=False),
                            1, None, None, 1, 1, now_ms))
            seq += 1

        ev("session.created", {"created_at_ms": created, "agent": "eureka"})
        for t in range(turns):
            umid = "%s-u%d" % (sid, t)
            amid = "%s-a%d" % (sid, t)
            ev("message.user", {"message_id": umid, "text": "user turn %d" % t,
                                "created_at_ms": created + t})
            ev("part.text", {"part_id": "%s-u%d-p" % (sid, t), "message_id": umid,
                             "type": "text", "text": "user text %d" % t})
            ev("message.assistant", {"message_id": amid, "text": "assistant turn %d" % t,
                                     "created_at_ms": created + t})
            ev("part.text", {"part_id": "%s-a%d-p" % (sid, t), "message_id": amid,
                             "type": "text", "text": "assistant text %d" % t})
        ev("session.state_changed", {"state": "idle", "version": turns})
        seq_rows.append((sid, seq - 1, 1, 1, now_ms))

    conn.execute("BEGIN IMMEDIATE")
    conn.executemany(
        "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
        " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)", ev_rows)
    conn.executemany(
        "INSERT INTO event_sequence (aggregate_id, seq, fencing_token, schema_version,"
        " updated_at_ms) VALUES (?,?,?,?,?)", seq_rows)
    conn.execute("COMMIT")
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()

    # 4) 计数
    conn = sqlite3.connect(dbpath)
    try:
        n_event = conn.execute("SELECT COUNT(*) FROM event").fetchone()[0]
        n_agg = conn.execute("SELECT COUNT(DISTINCT aggregate_id) FROM event").fetchone()[0]
        integ = conn.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        conn.close()
    db_bytes = os.path.getsize(dbpath)
    wal = dbpath + "-wal"
    wal_bytes = os.path.getsize(wal) if os.path.exists(wal) else 0
    meta = {
        "target_events": target,
        "sessions": SESSIONS,
        "turns_per_session": turns,
        "events_per_session": ev_per_session,
        "actual_events": int(n_event),
        "distinct_aggregates": int(n_agg),
        "integrity_check": integ,
        "schema_by": schema_by,
        "db_path": dbpath,
        "db_bytes": int(db_bytes),
        "wal_bytes": int(wal_bytes),
        "gen_seconds": round(time.monotonic() - t0, 2),
        "db_exists": True,
        "gen_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    print("[gen] s%d actual_events=%d db=%.1fMB wal=%d integrity=%s in %.2fs" % (
        target, n_event, db_bytes / 1048576.0, wal_bytes, integ, meta["gen_seconds"]))
    return meta


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    tgt = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
    print(json.dumps(build(tgt), ensure_ascii=False, indent=2))
