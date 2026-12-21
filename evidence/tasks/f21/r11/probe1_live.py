# -*- coding: utf-8 -*-
"""R11 调研 · 只读活体取证探针（2026-10-10）。

纪律：
- 纯只读：DOM 仅 Runtime.evaluate 查询表达式（零点击/零变更/零 reload）；
- DB 以 sqlite 只读 URI 打开；
- 零进程操作；输出落 JSON（UTF-8），控制台仅 ASCII 摘要。
产出：test_reports/f21/r11/probe1_live.json
"""
import asyncio
import io
import json
import os
import sqlite3
import sys
import urllib.request

sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT = r"D:\eureka_agent\test_reports\f21\r11\probe1_live.json"

DOM_JS = r"""(() => {
  const out = {};
  out.url = location.href;
  out.viewport = { w: innerWidth, h: innerHeight };
  out.groups = [...document.querySelectorAll('[data-gov-block="delegation-group"]')].map(g => {
    const blocks = [...g.querySelectorAll('[data-gov-block="delegated-block"]')].map(b => {
      const header = b.querySelector('.ant-collapse-header');
      return { text: header ? header.textContent.trim().slice(0, 400) : null };
    });
    return {
      total: g.getAttribute('data-delegation-total'),
      running: g.getAttribute('data-delegation-running'),
      done: g.getAttribute('data-delegation-done'),
      failed: g.getAttribute('data-delegation-failed'),
      headerText: (g.querySelector('.ant-collapse-header')||{textContent:''}).textContent.trim().slice(0,300),
      blocks
    };
  });
  const adj = document.querySelector('[data-testid="u6-adjudication-center"]');
  out.adjudication = adj ? { present: true } : { present: false };
  if (adj) {
    const r = adj.getBoundingClientRect();
    out.adjudication.rect = { top: Math.round(r.top), left: Math.round(r.left), width: Math.round(r.width), height: Math.round(r.height) };
    const queue = adj.querySelector('[data-testid="u6-adjudication-queue"]');
    if (queue) {
      const qr = queue.getBoundingClientRect();
      out.adjudication.queue = {
        height: Math.round(qr.height), scrollHeight: queue.scrollHeight, clientHeight: queue.clientHeight,
        cssMaxHeight: getComputedStyle(queue).maxHeight,
        cards: queue.querySelectorAll('[data-testid="u6-question-card"]').length
      };
    }
  }
  out.inlineQuestionCards = [...document.querySelectorAll('[data-gov-block="question-card"]')].map(c => {
    const r = c.getBoundingClientRect();
    return { height: Math.round(r.height), width: Math.round(r.width), textLen: (c.textContent||'').length, excerpt: (c.textContent||'').slice(0,150) };
  });
  out.thoughtContainers = [...document.querySelectorAll('.message-thought-container')].map(c => {
    const r = c.getBoundingClientRect();
    return { height: Math.round(r.height), textLen: (c.textContent||'').length, excerpt: (c.textContent||'').slice(0, 100) };
  });
  const vh = innerHeight;
  out.oversized = [...document.querySelectorAll('body *')]
    .filter(e => { const r = e.getBoundingClientRect(); return r.height > vh && r.width > 10; })
    .slice(0, 25)
    .map(e => { const r = e.getBoundingClientRect(); return { tag: e.tagName, cls: String(e.className).slice(0,100), h: Math.round(r.height), w: Math.round(r.width), top: Math.round(r.top) }; });
  out.doc = { scrollH: document.documentElement.scrollHeight, clientH: document.documentElement.clientHeight, bodyScrollW: document.body.scrollWidth, clientW: document.documentElement.clientWidth };
  return out;
})()"""


async def cdp_snapshot():
    from e1_cdp_lib import connect_page
    async with connect_page() as cdp:
        return await cdp.eval_js(DOM_JS, timeout=20)


def ro_conn(path):
    if not os.path.exists(path):
        return None
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def db_cherry():
    p = os.path.join(os.environ["APPDATA"], "cherrystudioDev", "Data", "agents.db")
    c = ro_conn(p)
    if not c:
        return {"path": p, "exists": False}
    out = {"path": p, "exists": True}
    tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    out["tables"] = tabs
    if "sessions" in tabs:
        cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
        out["sessions_cols"] = cols
        rows = c.execute(
            "SELECT * FROM sessions ORDER BY rowid DESC LIMIT 40"
        ).fetchall()
        recs = []
        for r in rows:
            d = dict(zip(cols, [str(x)[:120] if x is not None else None for x in r]))
            recs.append(d)
        out["recent_sessions"] = recs
    c.close()
    return out


def db_kernel():
    p = os.path.join(os.environ["USERPROFILE"], ".local", "share", "opencode", "opencode-dev.db")
    c = ro_conn(p)
    if not c:
        return {"path": p, "exists": False}
    out = {"path": p, "exists": True}
    try:
        sess = c.execute(
            "SELECT id, title, time_created, time_updated FROM session ORDER BY time_created DESC LIMIT 40"
        ).fetchall()
    except Exception as e:
        out["session_error"] = str(e)
        c.close()
        return out
    out["recent_sessions"] = [
        {"id": r[0], "title": (r[1] or "")[:80], "created": r[2], "updated": r[3]} for r in sess
    ]
    # GN-004/治理族会话定位（title 或 id 无中文风险）
    gov = [s for s in out["recent_sessions"] if any(
        k in (s["title"] or "") for k in ("GN-004", "Geass", "Homura", "gn004", "GN004"))]
    out["gov_sessions"] = gov
    parts_info = []
    for s in gov[:6]:
        sid = s["id"]
        try:
            cnt = c.execute(
                "SELECT part.type, COUNT(*) FROM part JOIN message ON part.message_id = message.id "
                "WHERE message.session_id = ? GROUP BY part.type", (sid,)
            ).fetchall()
        except Exception as e:
            cnt = [("error", str(e))]
        try:
            last = c.execute(
                "SELECT part.type, part.time_created, length(part.data) FROM part JOIN message ON part.message_id = message.id "
                "WHERE message.session_id = ? ORDER BY part.time_created DESC LIMIT 8", (sid,)
            ).fetchall()
        except Exception as e:
            last = [("error", str(e))]
        parts_info.append({"session": sid, "title": s["title"], "type_counts": cnt, "last_parts": last})
    out["gov_parts"] = parts_info
    c.close()
    return out


def main():
    result = {}
    try:
        result["dom"] = asyncio.run(cdp_snapshot())
        print("dom: ok")
    except Exception as e:
        result["dom"] = {"error": repr(e)}
        print("dom: ERROR", repr(e)[:200])
    try:
        result["cherry_db"] = db_cherry()
        print("cherry_db: ok")
    except Exception as e:
        result["cherry_db"] = {"error": repr(e)}
        print("cherry_db: ERROR", repr(e)[:200])
    try:
        result["kernel_db"] = db_kernel()
        print("kernel_db: ok")
    except Exception as e:
        result["kernel_db"] = {"error": repr(e)}
        print("kernel_db: ERROR", repr(e)[:200])
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("written:", OUT)


if __name__ == "__main__":
    main()
