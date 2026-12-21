"""F38 真值库现场只读核对（mode=ro；带代码级 deadline，超时 os._exit(2)）。"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading

ROOT = r"D:\eureka_agent"
DB = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")
SID_FAIL = "ses_5k3arfba3ujii2sir75nvzax"
SID_OK = "ses_fxrzxhimry5rx47kgtihbmc2"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db_probe_output.json")

TIMEOUT_S = 60.0


def _watchdog():
    print("[deadline] exceeded %.0fs -> exit(2)" % TIMEOUT_S, flush=True)
    os._exit(2)


def main() -> int:
    timer = threading.Timer(TIMEOUT_S, _watchdog)
    timer.daemon = True
    timer.start()
    uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    result: dict = {"db": DB, "uri": uri}
    try:
        result["tables"] = [r["name"] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        result["schema"] = {}
        for t in result["tables"]:
            result["schema"][t] = [dict(r) for r in con.execute(
                "PRAGMA table_info(%s)" % t)]

        result["rm_session"] = [dict(r) for r in con.execute(
            "SELECT * FROM rm_session WHERE session_id IN (?,?)", (SID_FAIL, SID_OK))]
        result["rm_message"] = [dict(r) for r in con.execute(
            "SELECT * FROM rm_message WHERE session_id IN (?,?) ORDER BY session_id, seq",
            (SID_FAIL, SID_OK))]
        result["rm_part"] = [dict(r) for r in con.execute(
            "SELECT * FROM rm_part WHERE session_id IN (?,?) ORDER BY session_id, seq",
            (SID_FAIL, SID_OK))]
        result["rm_terminal"] = [dict(r) for r in con.execute(
            "SELECT * FROM rm_terminal WHERE session_id IN (?,?) ORDER BY session_id",
            (SID_FAIL, SID_OK))]
        result["event"] = [dict(r) for r in con.execute(
            "SELECT * FROM event WHERE aggregate_id IN (?,?) ORDER BY aggregate_id, seq",
            (SID_FAIL, SID_OK))]
        # 附表：事故窗口内全部会话（用于判断「同期其它会话是否成功」）
        result["window_sessions"] = [dict(r) for r in con.execute(
            "SELECT * FROM rm_session ORDER BY updated_at_ms DESC LIMIT 15")]
    finally:
        con.close()
        timer.cancel()

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, default=str)
    print("[ok] wrote", OUT)
    print("tables:", result["tables"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
