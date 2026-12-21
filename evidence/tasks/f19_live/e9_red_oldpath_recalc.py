# -*- coding: utf-8 -*-
"""e9 红先证 RED 跑复算：用与 e9_nest2_live_closure.py 相同的 reg_row 公式
（row.created_at - kernel.time.created）复算旧路径（e9_nest2_live.json A2）登记时延，
证明新判据「<2s」在修复前为红（旧路径 ≥2s 且块首见缺失）。

复算命令：python e9_red_oldpath_recalc.py
"""
import datetime
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))


def parse_iso_ms(s):
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp() * 1000


def main():
    d = json.load(open(os.path.join(HERE, "e9_nest2_live.json"), encoding="utf-8"))
    out = {"source": "e9_nest2_live.json", "red": {}}
    for a in d["attempts"]:
        if a.get("tag") != "A2":
            continue
        st, rows = a["state"], a["db_rows"]
        for lbl in ("L1", "L2"):
            s = st[lbl]
            r = rows.get(s["id"]) or []
            if r:
                lat = parse_iso_ms(r[0]["created_at"]) / 1000.0 - s["created"] / 1000.0
                out["red"][f"reg_row_{lbl}_s"] = round(lat, 2)
                out["red"][f"{lbl}_kernel_created"] = s["created"]
                out["red"][f"{lbl}_row_created_at"] = r[0]["created_at"]
        out["red"]["block_first_seen_n"] = a["latency"].get("block_first_seen_n")
        out["red"]["main_topic_blocks_final"] = a.get("main_topic_blocks_final")
        out["red"]["old_reg_L1_s_probe"] = a["latency"].get("reg_L1_s")
        out["red"]["old_reg_L2_s_probe"] = a["latency"].get("reg_L2_s")
    out["criterion"] = "reg_row_L1_s<2 and reg_row_L2_s<2 and block_L1_s<2 => any fail = RED"
    out["verdict_red"] = bool(
        (out["red"].get("reg_row_L1_s") or 0) >= 2
        and (out["red"].get("reg_row_L2_s") or 0) >= 2
        and not (out["red"].get("main_topic_blocks_final") or []))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
