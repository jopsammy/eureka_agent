# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测 · K2C 差集归因探针（一次性只读）。

对 recon3 的 K2C 差集逐条取核侧 created/updated/title/agent/parentID，
按时间带与命名规律聚类归因（判读：D1 部署前世界线残留 vs 部署后漏登记）。
证据 → evidence/B8/d1_live/step6/k2c_attribution_probe.json
"""
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import sessions  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"


def main():
    core = sessions()
    con = sqlite3.connect(CHERRY_DB)
    dbset = {r[0] for r in con.execute(
        "select agent_session_id from sessions where agent_session_id is not null and agent_session_id != ''")}
    con.close()
    k2c = [s for s in core if s.get("id") not in dbset]
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "core_n": len(core), "k2c_n": len(k2c), "items": []}
    for s in k2c:
        t = s.get("time") or {}
        rec["items"].append({
            "id": s.get("id"),
            "created": t.get("created"), "updated": t.get("updated"),
            "created_iso": time.strftime("%m-%d %H:%M:%S", time.localtime((t.get("created") or 0) / 1000)),
            "agent": s.get("agent"), "title": (s.get("title") or "")[:70],
            "parentID": s.get("parentID"),
        })
    rec["items"].sort(key=lambda x: x["created"] or 0)
    # 时间带聚类
    bands = {}
    for it in rec["items"]:
        band = (it["created_iso"] or "?")[:8]  # MM-DD HH
        bands[band] = bands.get(band, 0) + 1
    rec["bands_hourly"] = bands
    # 标题/agent 聚类
    agents = {}
    for it in rec["items"]:
        agents[it["agent"] or "?"] = agents.get(it["agent"] or "?", 0) + 1
    rec["agents"] = agents
    os.makedirs(os.path.join(EV, "step6"), exist_ok=True)
    path = os.path.join(EV, "step6", "k2c_attribution_probe.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print("k2c_n:", rec["k2c_n"])
    print("bands:", json.dumps(bands, ensure_ascii=False))
    print("agents:", json.dumps(agents, ensure_ascii=False))
    for it in rec["items"][:8]:
        print(" ", it["created_iso"], it["agent"], it["id"][:24], (it["title"] or "")[:50], "parent:", bool(it["parentID"]))
    print("saved:", path)


if __name__ == "__main__":
    main()
