# -*- coding: utf-8 -*-
"""案7 归因细化：K2C/C2K/交集 按日期分布 → 刻画登记链断裂时点。

D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径（D-3b）已否决，
终态口径=核有的 cherry 也应有（K2C 应为 0）。本脚本输出的按日分布不再作为
「懒登记可归因」的放行依据，仅作为 K2C 残留逐条归因（具体会话 id + 成因）的素材。
"""
import json
import sqlite3
import urllib.request
from datetime import datetime, timezone, timedelta

CORE = "http://127.0.0.1:4096"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case7_tri_diff\assertions.json"

TZ = timezone(timedelta(hours=8))


def day_of_ms(ms):
    return datetime.fromtimestamp(ms / 1000, TZ).strftime("%m-%d")


def day_of_iso(iso):
    return (iso or "")[:10]


core = json.loads(urllib.request.urlopen(CORE + "/session", timeout=20).read())
core_ids = {s["id"]: s for s in core}
con = sqlite3.connect(DB)
rows = con.execute("select agent_session_id, name, updated_at from sessions").fetchall()
con.close()
db_ids = {(r[0] or "").strip(): r for r in rows if (r[0] or "").strip()}

inter = set(core_ids) & set(db_ids)
k2c = set(core_ids) - set(db_ids)
c2k = set(db_ids) - set(core_ids)


def dist(ids, is_core=True):
    d = {}
    for i in ids:
        if is_core:
            k = day_of_ms(core_ids[i].get("time", {}).get("updated", 0))
        else:
            k = day_of_iso(db_ids[i][2])[5:]
        d[k] = d.get(k, 0) + 1
    return dict(sorted(d.items()))


report = {
    "core_total": len(core_ids),
    "intersection_by_day(dist=核updated)": dist(inter),
    "k2c_by_day(dist=核updated)": dist(k2c),
    "c2k_by_day(dist=DB upd)": dist(c2k, False),
    "intersection_ids": sorted(inter),
}
# 精确到小时：09-22/09-23 的核会话登记率
recent = [i for i in core_ids if core_ids[i].get("time", {}).get("updated", 0) > 1790000000000]
report["recent_core_gt_0917"] = {
    "n": len(recent),
    "registered": sorted(set(recent) & set(db_ids)),
    "unregistered_n": len(set(recent) - set(db_ids)),
}
with open(EV, encoding="utf-8") as f:
    doc = json.load(f)
doc["attribution"] = report
with open(EV, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)

print(json.dumps({k: v for k, v in report.items() if k != "intersection_ids"}, ensure_ascii=False, indent=1))
