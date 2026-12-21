# -*- coding: utf-8 -*-
"""D9 红侧补强：从核 DB 直查红侧轮 task part 的完整 state（含 error 文案）。"""
import json
import sqlite3
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import DB  # noqa: E402

SID = "ses_f3347e160ffe8lyWqw2bAAZaK6"

con = sqlite3.connect(DB)
rows = con.execute(
    "SELECT data FROM part WHERE session_id=? AND data LIKE ? ORDER BY time_created",
    (SID, "%background%"),
).fetchall()
con.close()

hits = []
for r in rows:
    d = json.loads(r[0])
    st = d.get("state") or {}
    if isinstance(st, str):
        try:
            st = json.loads(st)
        except Exception:
            st = {}
    inp = st.get("input") or {}
    if isinstance(inp, str):
        try:
            inp = json.loads(inp)
        except Exception:
            pass
    hits.append({
        "tool": d.get("tool"),
        "part_id": d.get("id"),
        "status": st.get("status"),
        "error": st.get("error"),
        "input_background": inp.get("background") if isinstance(inp, dict) else None,
    })

out_path = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix\red_part_error_from_db.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"sid": SID, "n": len(hits), "parts": hits}, f, ensure_ascii=False, indent=1)
print(json.dumps({"n": len(hits), "parts": hits}, ensure_ascii=False, indent=1))
