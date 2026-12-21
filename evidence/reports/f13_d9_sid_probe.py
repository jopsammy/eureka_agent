# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 器械诊断 r4：Redux active 会话 ↔ agents.db 映射 ↔ 核会话三方对账。
落盘 evidence/T75/d9_fix/sid_probe_r4.json
"""
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b3_lib import sessions  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix"
CHERRY_DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"

STORE = r"""
(() => {
  try {
    const st = window.store ? window.store.getState() : null;
    if (!st) return JSON.stringify({err: 'no window.store'});
    const chat = (st.chat || {});
    return JSON.stringify({
      activeAgentId: chat.activeAgentId || null,
      activeSessionIdMap: chat.activeSessionIdMap || null,
      keys: Object.keys(st)
    });
  } catch (e) { return JSON.stringify({err: String(e).slice(0,150)}); }
})()
"""


def main():
    out = {"t": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["redux"] = json.loads(cdp_eval_sync(STORE))
    con = sqlite3.connect(CHERRY_DB)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "select id, name, agent_session_id, parent_session_id, updated_at "
            "from sessions where agent_session_id is not null and agent_session_id != '' "
            "order by updated_at desc limit 12").fetchall()
        out["db_mapped"] = [dict(r) for r in rows]
        cols = con.execute("pragma table_info(sessions)").fetchall()
        out["db_cols"] = [c[1] for c in cols]
    finally:
        con.close()
    core_ids = {s["id"] for s in sessions()}
    for r in out["db_mapped"]:
        r["in_core"] = r["agent_session_id"] in core_ids
    p = os.path.join(EV, "sid_probe_r4.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
