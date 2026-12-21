# -*- coding: utf-8 -*-
"""f13 B5 案35 复算：判据③ t0 时窗差分修正（r2 器械错误——全史 task parts 混入 r1 轮）。
从证据 json 取当轮 t0，重取时窗内 task part 重判 ③；r1 同口径复核（当时全史=当轮窗，双证）。
用法：python test_reports/f13_b5_case35_recalc.py r1|r2
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import db_parts  # noqa: E402
from test_reports.f13_b5_lib import save  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r2"
p = rf"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5\case35_d_b5_3c_twotasks\{RUN}.json"
rec = json.load(open(p, encoding="utf-8"))
t0 = rec["inject"]["t0"]
MK1, MK2 = rec["mk1"], rec["mk2"]
sid = rec["parent_sid"]

raw = [p_ for p_ in db_parts(sid, like="task") if p_.get("type") == "tool" and p_.get("tool") == "task"]
win, parts = [], []
for p_ in raw:
    st0 = p_.get("state") or {}
    if isinstance(st0, str):
        try:
            st0 = json.loads(st0)
        except Exception:
            st0 = {}
    tc = ((st0.get("time") or {}).get("start")) or ((st0.get("time") or {}).get("created")) or 0  # state.time={start,end}
    if tc >= t0 - 2500:
        win.append(p_)
for p_ in win:
    st = p_.get("state") or {}
    if isinstance(st, str):
        try:
            st = json.loads(st)
        except Exception:
            st = {}
    outp = st.get("output")
    if isinstance(outp, str):
        try:
            outp = json.loads(outp)
        except Exception:
            pass
    parts.append({"status": st.get("status"), "output": str(outp)})

b1 = parts[0]["output"] if len(parts) > 0 else ""
b2 = parts[1]["output"] if len(parts) > 1 else ""
rec["recalc3"] = {"hist_total": len(raw), "in_window": len(win),
                  "statuses": [q["status"] for q in parts],
                  "task1_mk1": MK1 in b1, "task2_mk2": MK2 in b2,
                  "t1_tail": b1[-120:], "t2_tail": b2[-120:]}
v = rec["verdict_items"]
v["③父task_part恰2(时窗)"] = len(parts) == 2
v["③task1含MK1(时窗)"] = MK1 in b1
v["③task2含MK2(时窗)"] = MK2 in b2
v["③_旧判据(全史口径,r2作废/r1恰合)"] = {"恰2": v.pop("③父task_part恰2", None),
                                          "t1": v.pop("③task1含MK1", None), "t2": v.pop("③task2含MK2", None)}
save(f"case35_d_b5_3c_twotasks/{RUN}.json", rec)
print("RUN", RUN, "hist_total", len(raw), "in_window", len(win))
print(" statuses:", [q["status"] for q in parts])
print(" task1_mk1:", rec["recalc3"]["task1_mk1"], " task2_mk2:", rec["recalc3"]["task2_mk2"])
print(" t1_tail:", rec["recalc3"]["t1_tail"][:100])
print(" t2_tail:", rec["recalc3"]["t2_tail"][:100])
