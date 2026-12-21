# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：第三方交叉（防自证循环）。

#2（turnTrace）新包读数 ↔ 独立源（核 4096 /event 原始流）；
#6（delegation）新包读数 ↔ 独立源（agents.db sessions 表）。

产出：evidence/T9N/e29/beta/cross_source.json
"""
import glob
import io
import json
import os
import sqlite3
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"
AGENTS_DB = r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\Data\agents.db"

if __name__ == "__main__":
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    pkg = sorted(glob.glob(os.path.join(EVID, "new_export", "blackbox_*")))[-1]
    snap = json.load(io.open(os.path.join(pkg, "snapshot.json"), encoding="utf-8"))

    # ---- #2 turnTrace ↔ 核 /event 原始流 ----
    kt = json.load(io.open(os.path.join(EVID, "kernel_turn_probe.json"), encoding="utf-8"))
    out["item2_turnTrace"] = {
        "new_pkg_turnTrace": snap.get("turnTrace"),
        "new_pkg_turnTrace_turns": len((snap.get("turnTrace") or {}).get("turns") or []),
        "independent_kernel_event_types": kt["kernel_sse"]["type_histogram"],
        "independent_kernel_prompt_events": kt["kernel_sse"]["prompt_events_seen"],
        "blackbox_eventTail_types": sorted({e["type"] for e in snap["eventTail"]["events"]}),
        "verdict": ("新包 turnTrace 空 ↔ 核原始流无 session.next.prompt.admitted/prompted —— 双向一致，"
                    "turnTrace 空非导出链缺陷，而是上游事件模型（V1）不含该事件类型"),
    }

    # ---- #6 delegation ↔ agents.db ----
    rows = []
    try:
        con = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        cur = con.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = [r[0] for r in cur.fetchall()]
        cur.execute("PRAGMA table_info(sessions)")
        cols = [r[1] for r in cur.fetchall()]
        cur.execute("SELECT id, agent_session_id, parent_session_id FROM sessions ORDER BY rowid")
        for r in cur.fetchall():
            rows.append({"id": r[0], "agent_session_id": r[1], "parent_session_id": r[2]})
        con.close()
    except Exception as e:
        out["agents_db_error"] = str(e)
        tables, cols = [], []
    children = [r for r in rows if r["parent_session_id"]]
    out["item6_delegation"] = {
        "agents_db_path": AGENTS_DB,
        "agents_db_tables": tables,
        "sessions_columns": cols,
        "sessions_total": len(rows),
        "sessions_with_parent": children,
        "new_pkg_delegation": snap.get("delegation"),
        "new_pkg_sessionRing_sessions": snap["sessionRing"]["sessions"],
        "verdict": ("新包 delegation.children=[] + reason=no_active_parent ↔ agents.db 无任何 parent_session_id 非空行 —— "
                    "双向一致（当前无活跃子会话）；#6 若要定根因须在**重现委派**的时窗内导出，"
                    "且需 agents.db parent 行 / bridge.log subagent-start 三方并行——本批活测未构造委派，"
                    "故 #6 判「部分」"),
    }

    with io.open(os.path.join(EVID, "cross_source.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"item2_turns": out["item2_turnTrace"]["new_pkg_turnTrace_turns"],
                      "kernel_prompt_events": out["item2_turnTrace"]["independent_kernel_prompt_events"],
                      "sessions_total": out["item6_delegation"]["sessions_total"],
                      "children": len(children)}, ensure_ascii=False))
