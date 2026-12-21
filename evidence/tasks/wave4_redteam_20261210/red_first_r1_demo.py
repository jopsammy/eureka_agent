# -*- coding: utf-8 -*-
"""wave-4B · R1 红先证两跑（RED = 移除强制等价变体 / GREEN = 现实现）。

同一组攻击载荷，跑两遍：
  A. GREEN（现实现）：三条非法攻击全部被 EventStoreError 拒绝；
  B. RED（等价变体：monkeypatch 移除唯一强制点 + 恢复 run_failed 兜底）：同样载荷被放行
     —— 证明「被拒」的断言能红（非恒真）。

输出逐条 + 总结；证据存 test_reports/wave4_redteam_20261210/red_first_r1.out.txt。
运行：python test_reports/wave4_redteam_20261210/red_first_r1_demo.py
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import uuid
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULES = os.path.join(os.path.abspath(os.path.join(_HERE, "..", "..")), "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块i_EurekaProkaryon.event import store as store_module  # noqa: E402
from 模块i_EurekaProkaryon.event.store import EventStore, EventStoreError  # noqa: E402


def _grant(s, sid):
    conn = sqlite3.connect(s.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET fencing_token=excluded.fencing_token,"
            " state=excluded.state, updated_at_ms=excluded.updated_at_ms",
            (sid, "exec", "shard-1", 1, "active", now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _new_store(root):
    s = EventStore(os.path.join(root, "p.db"))
    return s


def _seed(s):
    sid = "ses_" + uuid.uuid4().hex[:20]
    _grant(s, sid)
    s.append({"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": sid, "seq": None,
              "type": "session.created", "data": {"session_id": sid}, "durable": True,
              "fencing_token": 1, "appended_at_ms": None})
    return sid


def _env(sid, reason, error_code):
    return {"event_id": "evt_" + uuid.uuid4().hex[:20], "aggregate_id": sid, "seq": None,
            "type": "session.terminal",
            "data": {"session_id": sid, "reason": reason, "error_code": error_code,
                     "fencing_token": 1, "interrupt_id": None, "final_message_id": None,
                     "failed_shard_id": None},
            "durable": True, "fencing_token": 1, "appended_at_ms": None}


ATTACKS = [
    ("failed+null", "failed", None),
    ("failed+TOOL_ROUND_LIMIT(非法码)", "failed", "TOOL_ROUND_LIMIT"),
    ("completed+TX_UNAVAILABLE(非failed带码)", "completed", "TX_UNAVAILABLE"),
]


def run(real: bool) -> list[dict]:
    root = tempfile.mkdtemp(prefix="w4b_r1_demo_")
    rows = []
    try:
        s = _new_store(root)
        try:
            for label, reason, code in ATTACKS:
                sid = _seed(s)
                if real:
                    outcome, detail = _attempt(s, sid, reason, code)
                else:
                    no_guard = lambda r, e: None  # noqa: E731
                    run_failed = lambda r, i, c: "run_failed"  # noqa: E731
                    with mock.patch.object(store_module, "_assert_terminal_error_code_contract", no_guard), \
                            mock.patch.object(store_module, "_terminal_cause", run_failed):
                        outcome, detail = _attempt(s, sid, reason, code)
                rows.append({"attack": label, "outcome": outcome, "detail": detail})
        finally:
            s.close()
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return rows


def _attempt(s, sid, reason, code):
    try:
        stored = s.append(_env(sid, reason, code))
        return "ACCEPTED", {"error_code": stored["data"].get("error_code"),
                            "cause": stored["data"].get("cause")}
    except EventStoreError as exc:
        return "REJECTED", {"code": exc.code}
    except Exception as exc:  # noqa: BLE001
        return "RAISED", {"type": type(exc).__name__}


def main() -> None:
    real = run(real=True)
    mutant = run(real=False)
    payload = {"green_current_impl": real, "red_removed_enforcement_variant": mutant}
    # 判据（本脚本自判，仅描述对照结果，不作产品结论）：
    real_all_rejected = all(r["outcome"] == "REJECTED" for r in real)
    mutant_any_accepted = any(r["outcome"] == "ACCEPTED" for r in mutant)
    payload["real_all_rejected"] = real_all_rejected
    payload["mutant_accepted_at_least_one_attack"] = mutant_any_accepted
    payload["non_tautology_proven"] = bool(real_all_rejected and mutant_any_accepted)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
