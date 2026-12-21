# -*- coding: utf-8 -*-
"""B3 案7 v3 复验（CS-19-c 三方双向差集，D-3a' 归因改判后数字刷新）。

本案为纯对账案（核 /session ↔ agents.db sessions ↔ DOM 侧栏），无 reload 环节——
v3 reload 自校验范式不适用（原探针亦无 reload；归因档所述 guard 波及面为本支线
reload 型探针，案7 不在其列）。v3 增量：
  1) 复跑 ≥2 次数字刷新（13:47 dev 重启轮后的现时点三方集合）；
  2) K2C（核有DB无）按日期/agent 分布细化——D1 终态口径下作为逐条归因素材：
     K2C 应为 0（核有的 cherry 也应有）；非 0 残留须逐条归因到具体会话 id 与成因；
  3) D-3b 懒登记语义已被 D1 裁决否决（note/00 §六「D1 裁决记录」）——不再允许
     「可归因放行」，K2C 非 0 即红。

三值判定（D1 重判 2026-09-25，变更档 模块0-20260925-02）：
  K2C == 0 → 已闭合（账实一致）；
  K2C != 0 → 未闭合（红）——残留逐条归因到具体会话 id 与成因，未归因不放行。
用法：python test_reports/f13_b3_case7_tri_diff_v3.py run1|run2
"""
import asyncio
import datetime
import json
import sqlite3
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"

SIDEBAR = r"""
(() => {
  const cands = [...document.querySelectorAll('[class*="session-item" i], [class*="SessionItem" i], [data-session-id], .draggable-item')];
  const byText = [...document.querySelectorAll('div,li')]
    .filter(el => el.children.length <= 4 && el.getBoundingClientRect().height > 24 && el.getBoundingClientRect().height < 90
                  && /(未命名|GN-004|Geass|Homura|session|自我介绍|New session|f13)/i.test(el.textContent || '')
                  && (el.textContent || '').trim().length < 60);
  return JSON.stringify({
    cands_n: cands.length, cands: cands.slice(0, 30).map(el => ({txt: (el.textContent || '').trim().slice(0, 30)})),
    byText_n: byText.length, byText: byText.slice(0, 30).map(el => (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40)),
  });
})()"""


def bucket_day(ts_ms):
    if not ts_ms:
        return "unknown"
    return datetime.datetime.fromtimestamp(ts_ms / 1000).strftime("%Y-%m-%d")


def main_sync():
    core = L.sessions()
    core_ids = {s["id"]: {"title": s.get("title"), "agent": s.get("agent"),
                          "updated": s.get("time", {}).get("updated")} for s in core}
    con = sqlite3.connect(DB)
    rows = con.execute("select agent_session_id, name, agent_type, parent_session_id, updated_at "
                       "from sessions").fetchall()
    con.close()
    db_ids = {r[0]: {"name": r[1], "type": r[2], "parent": r[3], "upd": r[4]}
              for r in rows if (r[0] or "").strip()}
    db_empty = sum(1 for r in rows if not (r[0] or "").strip())
    return core_ids, db_ids, db_empty


async def main():
    ev = {"case": "case7_tri_diff_v3", "run": RUN,
          "design": "三方对账数字刷新 + K2C 日期/agent 分布细化（D1 终态口径：逐条归因素材）",
          "attribution_basis": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：D-3b 懒登记语义已被 "
                                "D1 裁决否决（note/00 §六）——K2C 应为 0，非 0 即红，残留须逐条归因")}
    core_ids, db_ids, db_empty = main_sync()
    k2c = sorted(set(core_ids) - set(db_ids))
    c2k = sorted(set(db_ids) - set(core_ids))
    inter = set(core_ids) & set(db_ids)

    # K2C 按日分布（D1 终态口径下=逐条归因素材：定位未登记会话的出生时点聚簇）
    k2c_days = {}
    for i in k2c:
        d = bucket_day(core_ids[i].get("updated"))
        k2c_days[d] = k2c_days.get(d, 0) + 1
    # K2C 中的 agent 分布（主会话 vs 子会话）
    k2c_agents = {}
    for i in k2c:
        a = core_ids[i].get("agent") or "(none)"
        k2c_agents[a] = k2c_agents.get(a, 0) + 1

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        dom = json.loads(await L.call(ws, 1, SIDEBAR))

    today = datetime.date.today().isoformat()
    ev["sets"] = {"core_n": len(core_ids),
                  "db_rows": len(db_ids) + db_empty, "db_nonempty": len(db_ids), "db_empty": db_empty,
                  "dom_cands": dom["cands_n"], "dom_byText": dom["byText_n"]}
    ev["diff"] = {"K2C_n": len(k2c), "C2K_n": len(c2k), "intersection_n": len(inter),
                  "coverage_core_in_db": round(len(inter) / len(core_ids), 3) if core_ids else None,
                  "K2C_by_day": k2c_days, "K2C_by_agent": k2c_agents,
                  "today": today,
                  "k2c_today_n": k2c_days.get(today, 0),
                  "k2c_sample": [{"id": i, **core_ids[i]} for i in k2c[:8]],
                  "c2k_sample": [{"id": i[:40], **db_ids[i]} for i in c2k[:6]]}
    ev["dom_probe"] = dom

    # D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有
    # 判定（硬）：K2C 应为 0；非 0 即红——日期/agent 聚集分布仅作逐条归因素材，不构成放行依据。
    ev["asserts"] = {
        "A_K2C_zero": len(k2c) == 0,
        "A_k2c_unattributed_ids": k2c,  # 非空即红的逐条归因起点（须逐个落到会话 id + 成因）
        "A_coverage": ev["diff"]["coverage_core_in_db"],
    }
    if len(k2c) == 0:
        ev["verdict"] = "已闭合（核→DB 登记全覆盖=账实一致，D1 终态口径）"
    else:
        ev["verdict"] = ("未闭合（红：K2C=%d 未归零——D1 终态口径下须逐条归因到具体会话 id 与成因，"
                         "未归因不放行；归因素材见 diff.K2C_by_day/K2C_by_agent/k2c_sample；"
                         "C2K=%d 为历史/迁移幽灵口径不变）"
                         % (len(k2c), len(c2k)))

    L.save("case7_tri_diff/v3_%s.json" % RUN, ev)
    print("core=%d db_nonempty=%d K2C=%d C2K=%d cov=%.3f" %
          (len(core_ids), len(db_ids), len(k2c), len(c2k), ev["diff"]["coverage_core_in_db"]))
    print("K2C_by_day:", json.dumps(k2c_days, ensure_ascii=False))
    print("K2C_by_agent:", json.dumps(k2c_agents, ensure_ascii=False))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
