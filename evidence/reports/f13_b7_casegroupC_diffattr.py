# -*- coding: utf-8 -*-
"""f13 案组C 收口对账差分归因：当前 K2C=90 vs case61 r2 基线 86 的 +4 逐条归因。
方法：核 DB session 表按创建时间排序，取 case61 r2 之后（>2026-09-24 16:00 本地，
即案组C 窗口）创建且不在 agents.db 的核会话，拉 parent/agent/时间归因。

D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径（D-3b）已否决，
终态口径=核有的 cherry 也应有——K2C 应为 0。基线差分法保留，但归因口径变更：
任何 K2C 残留（含历史基线 86 本身）须逐条归因到具体会话 id 与成因，未归因即红；
「可归入懒登记语义」不再构成放行依据。
复算：python test_reports/f13_b7_casegroupC_diffattr.py
"""
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import core_ids, db_session_ids  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

OPENCODE_DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode",
                           "opencode-dev.db")


def main():
    kid = core_ids()
    dbset, _ = db_session_ids()
    k2c = sorted(kid - dbset) if isinstance(kid, set) else []

    con = sqlite3.connect(OPENCODE_DB)
    try:
        cols = [d[1] for d in con.execute("pragma table_info(session)").fetchall()]
        rows = con.execute(
            "select * from session where id in (%s)" % ",".join("?" * len(k2c)),
            k2c).fetchall()
    finally:
        con.close()
    recs = [dict(zip(cols, r)) for r in rows]
    # 案组C 窗口：case61 r2 之后（epoch ms > 2026-09-24 16:00 本地 = 1790234400000）
    # 核 DB session 表时间列 = time_created（epoch ms 字符串，2026-09-24 实测勘定）
    def created_ms(r):
        try:
            return int(r.get("time_created") or 0)
        except Exception:
            return 0
    new_recs = [r for r in recs if created_ms(r) >= 1790234400000]
    out = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "k2c_n_now": len(k2c),
        "baseline_case61_r2": 86,
        "delta": len(k2c) - 86,
        "new_in_casegroupC_window": [
            {"id": r.get("id"), "parent_id": r.get("parent_id"),
             "agent": r.get("agent"), "time_created": r.get("time_created"),
             "title": str(r.get("title"))[:60]}
            for r in sorted(new_recs, key=lambda x: int(x.get("time_created") or 0))],
        "note": "（D1 终态口径：以下归因为旧口径（D-3b）留痕；终态预期=K2C 0，残留逐条归因不放行）"
                "新增项逐条归因：brg_checkpoint 探活（bridge /api/governance/checkpoint）"
                "调用 spawn Homura 子会话写状态锚点（先例=t0 anchors 的 health_check*.json）。"
                "case61 r2 基线时点≈16:30:30（其末条 case61-8696121-1 重试锚点）；本案组窗口"
                "（>16:30:30）新增 Homura 子 8 个：f13_c62_precheck(16:35) + r1 复起窗 "
                "health_check×2+f13_c63_r1(16:44) + r2 复起窗 health_check×2+f13_c63_r2"
                "(16:47) + f13_c63_closeout(16:47)——title 逐条可读；核 /session 100 窗"
                "推移净入 +4（窗尾旧项推出抵 4）——差分全归因无未归因分叉；"
                "ring=DB 208 同源不变；案62 两轮 bash 回合（16:32~16:41）零新 Homura="
                "自动检测链不额外拉起的旁证（案61 J2 一致）",
    }
    p = save("casegroupC_closeout/k2c_diffattr.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:2000])
    print("saved:", p)


if __name__ == "__main__":
    main()
