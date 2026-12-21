# -*- coding: utf-8 -*-
"""DIAGNOSTIC ONLY (non-evidence, B-108): recon of dev-58 CDP DOM + agents.db schema."""
import asyncio
import json
import sqlite3
import urllib.request

import requests
from websockets.asyncio.client import connect

CDP = "http://127.0.0.1:9391"
API = 23391
LOCAL_DB = r"D:\eureka_agent\test_reports\instances\dev-58\userData\Data\agents.db"

JS_PROBE = r"""
(() => {
  const q = (s) => document.querySelectorAll(s);
  const slugs = Array.from(q('[data-delegation-family]')).map(e => e.getAttribute('data-delegation-family'));
  const keys = Array.from(q('[data-delegation-key]')).map(e => ({
    key: e.getAttribute('data-delegation-key'),
    family: e.getAttribute('data-delegation-family'),
    role: e.getAttribute('data-delegation-role'),
    depth: e.getAttribute('data-delegation-depth'),
    text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 120),
    badges: Array.from(e.querySelectorAll('[data-delegation-family-badge]')).map(b => b.innerText.trim())
  }));
  const area = document.querySelector('[data-testid="delegated-section"]');
  const tas = Array.from(document.querySelectorAll('textarea')).filter(t => t.offsetParent !== null);
  let madoka = null;
  try {
    const s = window.store && window.store.getState ? window.store.getState() : null;
    madoka = s ? (s.settings || {}).madokaEnabled : null;
  } catch (e) { madoka = 'ERR:' + String(e); }
  return {
    hash: location.hash,
    url: location.href,
    madokaEnabled: madoka,
    textareas_visible: tas.length,
    ta_placeholder: tas[0] ? tas[0].getAttribute('placeholder') : null,
    delegated_area: !!area,
    delegated_area_running: area ? area.getAttribute('data-delegation-area-running') : null,
    delegation_family_hits: slugs.length,
    delegation_family_slugs: slugs,
    delegation_key_hits: keys.length,
    delegation_items: keys.slice(0, 20),
    gov_dock_toggle: q('[data-gov-dock-toggle]').length,
    gov_family_hits: Array.from(q('[data-gov-family]')).map(e => ({
      f: e.getAttribute('data-gov-family'), c: e.getAttribute('data-gov-family-count')
    })),
    add_session_ui: Array.from(document.querySelectorAll('button, [role="button"], div'))
      .filter(e => e.offsetParent !== null && /添加会话/.test((e.innerText || '').trim()))
      .slice(0, 3).map(e => ({ tag: e.tagName, text: e.innerText.trim().slice(0, 30), cls: String(e.className).slice(0, 60) }))
  };
})()
"""


async def dom():
    info = json.loads(urllib.request.urlopen(CDP + "/json/list", timeout=5).read())
    pages = [p for p in info if p.get("type") == "page" and "5231" in (p.get("url") or "")]
    page = pages[0] if pages else info[0]
    async with connect(page["webSocketDebuggerUrl"], open_timeout=5, max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": JS_PROBE, "returnByValue": True,
                                             "awaitPromise": True}}))
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=8))
            if msg.get("id") == 1:
                return page.get("url"), msg


def db():
    c = sqlite3.connect("file:%s?mode=ro" % LOCAL_DB, uri=True, timeout=5)
    tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
    cols = [d[1] for d in c.execute("pragma table_info(sessions)")]
    return c, tables, cols


def main():
    out = {}
    url, msg = asyncio.run(dom())
    out["page_url"] = url
    res = msg.get("result", {})
    out["cdp"] = res.get("result", {}).get("value") if res.get("result", {}).get("value") is not None else msg
    try:
        out["health"] = requests.get("http://127.0.0.1:%d/health" % API, timeout=5).status_code
        r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=5)
        out["agents"] = {"status": r.status_code, "body": r.json() if r.status_code == 200 else r.text[:200]}
    except Exception as e:  # noqa: BLE001
        out["api_err"] = str(e)[:200]
    try:
        c, tables, cols = db()
        out["tables"] = tables
        out["sessions_cols"] = cols
        out["gov_rows"] = [dict(zip(["id", "name", "gov", "src", "parent", "agent_sid", "created"],
                                    r)) for r in c.execute(
            "select id,name,governance_type,source,parent_session_id,agent_session_id,created_at "
            "from sessions where governance_type is not null order by rowid desc limit 12")]
        out["recent_rows"] = [dict(zip(["id", "name", "gov", "src", "parent", "agent_sid", "created"],
                                       r)) for r in c.execute(
            "select id,name,governance_type,source,parent_session_id,agent_session_id,created_at "
            "from sessions order by rowid desc limit 8")]
    except Exception as e:  # noqa: BLE001
        out["db_err"] = str(e)[:300]
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
