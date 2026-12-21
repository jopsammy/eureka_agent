# -*- coding: utf-8 -*-
"""L-P 附属探针：H13（热表 append-only 无 DELETE）/ H36（只读连接是否阻塞 WAL
checkpoint）/ H37（cold 轮转与消费接线、阈值量化）。

H36 实验（关键区分）：
  A) 只读连接 idle（无未结束读事务）→ writer 执行 wal_checkpoint(TRUNCATE)；
  B) 只读连接持有打开的读事务（SELECT 未耗尽）→ 再 checkpoint。
  产品侧 readonly conn（LedgerReadConnection / ReadModelQuery / _status_sig_conn）
  均为 autocommit + fetchall，正常情况下不持有长读事务 → 预期 A busy=0、B busy>0。
  结论据实测区分「机制风险」与「产品实际持有」。

产物： <L-P>/probe_h_h36.json
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import sys

REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)
BASE = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P")
TMP = os.path.join(BASE, "tmp")
os.makedirs(TMP, exist_ok=True)
OUT = os.path.join(BASE, "probe_h_h36.json")
MOD = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")


def rel(p):
    return os.path.relpath(p, REPO)


def scan_ledger_dml():
    """H13：event/ 与 readmodel/ 内是否对 event/event_sequence/aep_lease 有 DML/DROP。"""
    pat = re.compile(
        r"(?is)\b(insert\s+into|update|delete\s+from|drop\s+table|alter\s+table|replace\s+into)"
        r"\s+[\"'`\[]?(event|event_sequence|aep_lease)\b")
    prod_hits, test_hits = [], []
    for sub in ("event", "readmodel", "cold"):
        d = os.path.join(MOD, sub)
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(root, fn)
                try:
                    txt = open(p, "r", encoding="utf-8", errors="replace").read()
                except Exception:
                    continue
                bucket = test_hits if fn.startswith("test_") or fn == "conftest.py" else prod_hits
                for m in pat.finditer(txt):
                    line = txt.count("\n", 0, m.start()) + 1
                    bucket.append({"file": rel(p), "line": line,
                                   "match": " ".join(m.group(0).split())[:80]})
    # 生产代码中对 event / event_sequence 的非 INSERT DML（H13 真正的违例）
    bad = [h for h in prod_hits
           if re.search(r"\b(update|delete|drop|alter|replace)\b", h["match"], re.I)
           and ("event" in h["match"] or "event_sequence" in h["match"])]
    store_py = os.path.join(MOD, "event", "store.py")
    raw = open(store_py, "r", encoding="utf-8", errors="replace").read()
    delete_event = bool(re.search(r"(?is)delete\s+from\s+event\b", raw))
    return {
        "production_dml_hits": prod_hits,
        "production_non_insert_on_event": bad,
        "test_only_dml_hits": test_hits,
        "store_has_delete_from_event": delete_event,
        "note": "aep_lease 为设计上可变租约表（非 append-only event）；测试文件含负向 DELETE/UPDATE/DROP 用于验证 append-only 强制",
        "h13_append_only_ok": (len(bad) == 0 and not delete_event),
    }


def h36_checkpoint():
    db = os.path.join(TMP, "wal_probe.db")
    for suf in ("", "-wal", "-shm"):
        p = db + suf
        if os.path.exists(p):
            os.remove(p)
    w = sqlite3.connect(db)
    w.execute("PRAGMA journal_mode=WAL")
    w.execute("PRAGMA synchronous=NORMAL")
    w.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    w.executemany("INSERT INTO t(v) VALUES (?)", [("x" * 100,) for _ in range(2000)])
    w.commit()
    wal_before = os.path.getsize(db + "-wal") if os.path.exists(db + "-wal") else 0

    # 产品同款只读打开器
    from modules.模块i_EurekaProkaryon.readmodel.readonly import open_readonly
    ro = open_readonly(db, busy_timeout_ms=2000)

    # A) idle 只读连接
    cpA = w.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    walA = os.path.getsize(db + "-wal") if os.path.exists(db + "-wal") else 0

    # 重新制造 WAL
    w.executemany("INSERT INTO t(v) VALUES (?)", [("y" * 100,) for _ in range(2000)])
    w.commit()
    # B) 只读连接持有打开的读事务（模拟长读事务/未耗尽游标）
    ro.execute("BEGIN")
    cur = ro.execute("SELECT * FROM t ORDER BY id")
    cur.fetchone()  # 事务/快照仍打开
    cpB = w.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    walB = os.path.getsize(db + "-wal") if os.path.exists(db + "-wal") else 0
    try:
        cur.close()
        ro.execute("COMMIT")
    except Exception:
        pass
    ro.close()
    cpC = w.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    walC = os.path.getsize(db + "-wal") if os.path.exists(db + "-wal") else 0
    qo = int(w.execute("PRAGMA query_only").fetchone()[0])
    w.close()
    return {
        "wal_before": wal_before,
        "A_readonly_idle": {"checkpoint": [int(cpA[0]), int(cpA[1]), int(cpA[2])],
                            "busy": int(cpA[0]), "wal_after": walA},
        "B_readonly_open_readtxn": {"checkpoint": [int(cpB[0]), int(cpB[1]), int(cpB[2])],
                                    "busy": int(cpB[0]), "wal_after": walB},
        "C_after_release": {"checkpoint": [int(cpC[0]), int(cpC[1]), int(cpC[2])],
                            "busy": int(cpC[0]), "wal_after": walC},
        "interpretation": {
            "idle_ro_blocks_checkpoint": int(cpA[0]) != 0,
            "open_read_txn_blocks_checkpoint": int(cpB[0]) != 0,
            "release_allows_truncate": (int(cpC[0]) == 0 and walC == 0),
        },
    }


def h37_wiring():
    from modules.模块i_EurekaProkaryon.cold.service import (
        cold_consumer_enabled, DEFAULT_BATCH_SIZE, DEFAULT_POLL_MS)
    from modules.模块i_EurekaProkaryon.cold.rotate import (
        cold_db_max_bytes, cold_archive_max_bytes, maybe_rotate_cold_db,
        DEFAULT_COLD_DB_MAX_BYTES)
    # 小 cold.db + 一条 ingest，然后强制阈值 1 byte 触发 rotate
    coldpath = os.path.join(TMP, "cold_probe", "cold.db")
    os.makedirs(os.path.dirname(coldpath), exist_ok=True)
    for suf in ("", "-wal", "-shm"):
        p = coldpath + suf
        if os.path.exists(p):
            os.remove(p)
    from modules.模块i_EurekaProkaryon.cold.store import ColdStore
    cs = ColdStore(coldpath)
    env = {"event_id": "e1", "aggregate_id": "a1", "seq": 0, "type": "session.created",
           "data": {"created_at_ms": 1}, "durable": True, "causation_id": None,
           "correlation_id": None, "fencing_token": 1, "schema_version": 1,
           "appended_at_ms": 1, "outbox_id": "1"}
    try:
        ing = cs.ingest(env)
    except Exception as exc:  # noqa: BLE001
        ing = "ingest_error:%r" % (exc,)
    cs.close()
    try:
        rot = maybe_rotate_cold_db(coldpath, max_bytes=1)
    except Exception as exc:  # noqa: BLE001
        rot = {"error": repr(exc)}
    return {
        "cold_consumer_enabled_default": cold_consumer_enabled({}),
        "default_batch_size": DEFAULT_BATCH_SIZE,
        "default_poll_ms": DEFAULT_POLL_MS,
        "approx_ingest_rows_per_s": round(DEFAULT_BATCH_SIZE / (DEFAULT_POLL_MS / 1000.0), 0),
        "default_cold_db_max_bytes": DEFAULT_COLD_DB_MAX_BYTES,
        "cold_db_max_bytes_default": cold_db_max_bytes({}),
        "cold_archive_max_bytes_default": cold_archive_max_bytes({}),
        "ingest_result": ing,
        "forced_rotate": rot,
        "wiring_evidence": {
            "server_start": "session/server.py:318-319 _start_cold_plane(...); :211 默认 ON，EUREKA_COLD_CONSUMER=0 关",
            "loop": "cold/service.py:359-367 _run 每轮 publisher.publish_once + consumer.consume_once + _maybe_rotate",
            "threshold": "cold/rotate.py:58 DEFAULT_COLD_DB_MAX_BYTES=2GiB；_:77 cold_db_max_bytes 读 EUREKA_COLD_DB_MAX_BYTES",
        },
    }


def main():
    res = {"h13": scan_ledger_dml(), "h36": h36_checkpoint(), "h37": h37_wiring()}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
