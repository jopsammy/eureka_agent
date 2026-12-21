# -*- coding: utf-8 -*-
"""B3 案组2 案7（CS-19-c）：三方双向差集。

三方：核 :4096/session 全量 ∪ cherry agents.db sessions 表 ∪ DOM 侧栏可见列表。
判据（集合）：
  K2C = 核集 - DB集（漏登记数）  C2K = DB集 - 核集（幽灵登记数）
  DOM 第三通道：侧栏可见会话条目（弱映射：名称/计数）。
红侧预期：三方并集不相交或差集爆炸则红。
"""
import asyncio
import json
import sqlite3
import urllib.request

import websockets

CORE = "http://127.0.0.1:4096"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
EV_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case7_tri_diff"

SIDEBAR = r"""
(() => {
  // 侧栏会话条目探测：找含会话名/时间戳的可点击列表项（多模式）
  const cands = [...document.querySelectorAll('[class*="session-item" i], [class*="SessionItem" i], [data-session-id], .draggable-item')];
  const byText = [...document.querySelectorAll('div,li')]
    .filter(el => el.children.length <= 4 && el.getBoundingClientRect().height > 24 && el.getBoundingClientRect().height < 90
                  && /(未命名|GN-004|Geass|Homura|session|自我介绍|New session)/i.test(el.textContent || '')
                  && (el.textContent || '').trim().length < 60);
  return JSON.stringify({
    cands: cands.slice(0, 30).map(el => ({cls: String(el.className).slice(0, 40),
                                          sid: el.getAttribute('data-session-id') || '',
                                          txt: (el.textContent || '').trim().slice(0, 30)})),
    byText: byText.slice(0, 40).map(el => ({cls: String(el.className).slice(0, 36),
                                            txt: (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40)})),
    bodyLen: (document.body.innerText || '').length
  });
})()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m["result"]["result"]["value"]


def main_sync():
    # 核集
    core = json.loads(urllib.request.urlopen(CORE + "/session", timeout=20).read())
    core_ids = {s["id"]: {"title": s.get("title"), "agent": s.get("agent"),
                          "updated": s.get("time", {}).get("updated")} for s in core}
    # DB 集
    con = sqlite3.connect(DB)
    rows = con.execute("select agent_session_id, name, agent_type, parent_session_id, updated_at "
                       "from sessions").fetchall()
    con.close()
    db_ids = {r[0]: {"name": r[1], "type": r[2], "parent": r[3], "upd": r[4]}
              for r in rows if (r[0] or "").strip()}
    db_empty = sum(1 for r in rows if not (r[0] or "").strip())
    return core_ids, db_ids, db_empty


async def main():
    ev = {"case": "case7_tri_diff", "design": "CS-19-c 双向差集（三方对账）",
          "trigger": "核 :4096/session 全量 vs cherry agents.db sessions 表 vs DOM 侧栏",
          "red_expectation": "三方并集不相交或差集爆炸（K2C/C2K 大量）则红"}
    core_ids, db_ids, db_empty = main_sync()
    k2c = sorted(set(core_ids) - set(db_ids))
    c2k = sorted(set(db_ids) - set(core_ids))
    inter = set(core_ids) & set(db_ids)

    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        dom = json.loads(await call(ws, 1, SIDEBAR))

    ev["sets"] = {
        "core": {"n": len(core_ids)},
        "db": {"n_rows": len(db_ids) + db_empty, "n_nonempty_agent_sid": len(db_ids), "n_empty_agent_sid": db_empty},
        "dom": {"cands_n": len(dom["cands"]), "byText_n": len(dom["byText"]), "body_len": dom["bodyLen"]},
    }
    ev["diff"] = {
        "K2C_core_minus_db": {"n": len(k2c), "items": [
            {"id": i, **core_ids[i]} for i in k2c]},
        "C2K_db_minus_core": {"n": len(c2k), "items": [
            {"id": i, **db_ids[i]} for i in c2k]},
        "intersection_n": len(inter),
        "coverage_core_in_db": round(len(inter) / len(core_ids), 3) if core_ids else None,
    }
    # DOM 通道弱判据：侧栏可见 GN-004 子会话登记条目（案5 已证 DB 登记；此处查 DOM 列表呈现）
    dom_flat = json.dumps(dom, ensure_ascii=False)
    ev["dom_gn004_entry_visible"] = "GN-004" in dom_flat

    # D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有
    # 判据（硬）：K2C 应为 0；非 0 即红，残留须逐条归因到具体会话 id 与成因（diff.K2C_core_minus_db.items），未归因不放行
    core_missing_in_db = len(k2c)
    ev["asserts"] = {
        "A_K2C_zero": core_missing_in_db == 0,
        "A_C2K_ghost_n": len(c2k),
        "A_dom_sidebar_has_entries": len(dom["byText"]) > 0 or len(dom["cands"]) > 0,
        "verdict_basis": ("K2C=0 方绿（核→DB 登记全覆盖=账实一致，D1 终态口径）；K2C 非 0 即红，"
                          "残留须逐条归因到具体会话 id 与成因（见 diff.K2C_core_minus_db.items），未归因不放行；"
                          "C2K（DB→核差集=%d）语义不变=历史核会话遗留（核曾重启清库），逐条归因见 diff"
                          % len(c2k)),
    }
    ev["dom_probe"] = dom

    import os
    os.makedirs(EV_DIR, exist_ok=True)
    with open(os.path.join(EV_DIR, "assertions.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)

    print("核集:", len(core_ids), "| DB非空:", len(db_ids), "| DB空串:", db_empty)
    print("K2C 核有DB无:", len(k2c))
    for i in k2c[:10]:
        print("   ", i, core_ids[i])
    print("C2K DB有核无(幽灵):", len(c2k))
    for i in c2k[:10]:
        print("   ", i[:36], db_ids[i])
    print("交集:", len(inter), "| 核在DB覆盖率:", ev["diff"]["coverage_core_in_db"])
    print("DOM cands:", len(dom["cands"]), "byText:", len(dom["byText"]))
    print("verdict:", "已闭合" if ev["asserts"]["A_K2C_zero"] else "未闭合（红：K2C 残留未归零，须逐条归因）")


if __name__ == "__main__":
    asyncio.run(main())
