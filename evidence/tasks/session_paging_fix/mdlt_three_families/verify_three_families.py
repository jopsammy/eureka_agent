# -*- coding: utf-8 -*-
"""Independent post-run verification (read-only, second evidence source) for the dev-58
three-families MDLT run. Writes independent_verify.json next to this script's output dir.

Usage: python verify_three_families.py <case_dir> <parent_kernel_id> <parent_cherry_id>
"""
import asyncio
import json
import os
import sqlite3
import sys
import urllib.request

from websockets.asyncio.client import connect

CASE = sys.argv[1]
PARENT_K = sys.argv[2]
PARENT_C = sys.argv[3]
KDB = os.path.expanduser(r"~/.local/share/opencode/opencode-dev.db")
LDB = r"D:\eureka_agent\test_reports\instances\dev-58\userData\Data\agents.db"
CDP = "http://127.0.0.1:9391"

JS = """(() => ({
  hash: location.hash,
  area_present: !!document.querySelector('[data-testid="delegated-section"]'),
  area_running: (document.querySelector('[data-testid="delegated-section"]')||{getAttribute:()=>null}).getAttribute('data-delegation-area-running'),
  family_slugs: Array.from(document.querySelectorAll('[data-delegation-family]')).map(e => e.getAttribute('data-delegation-family')),
  items: Array.from(document.querySelectorAll('[data-delegation-key]')).map(e => ({
    key: e.getAttribute('data-delegation-key'), family: e.getAttribute('data-delegation-family'),
    role: e.getAttribute('data-delegation-role'), title: e.getAttribute('title'),
    badges: Array.from(e.querySelectorAll('[data-delegation-family-badge]')).map(b => (b.innerText||'').trim())
  }))
}))()"""

out = {}
kc = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True, timeout=5)
kc.row_factory = sqlite3.Row
out["kernel_parent"] = dict(kc.execute("select id, agent, title, parent_id, time_created from session where id=?",
                                       (PARENT_K,)).fetchone() or {})
kids = []
for r in kc.execute("select id, agent, parent_id, time_created from session where parent_id=? order by time_created",
                    (PARENT_K,)):
    d = dict(r)
    texts = []
    for (data,) in kc.execute("select data from part where session_id=? order by time_created", (d["id"],)):
        try:
            p = json.loads(data)
        except Exception:
            continue
        if p.get("type") == "text" and (p.get("text") or "").strip():
            texts.append(p["text"].strip())
    d["text_parts"] = texts[-2:]
    d["part_count"] = kc.execute("select count(*) from part where session_id=?", (d["id"],)).fetchone()[0]
    kids.append(d)
out["kernel_children"] = kids

lc = sqlite3.connect("file:%s?mode=ro" % LDB.replace("\\", "/"), uri=True, timeout=5)
lc.row_factory = sqlite3.Row
out["local_parent"] = dict(lc.execute("select id, name, source, agent_session_id, created_at from sessions where id=?",
                                      (PARENT_C,)).fetchone() or {})
rows = []
for r in lc.execute("select id, name, source, parent_session_id, agent_session_id, configuration, created_at "
                    "from sessions where parent_session_id=? order by rowid", (PARENT_C,)):
    d = dict(r)
    try:
        conf = json.loads(d.pop("configuration") or "{}")
    except Exception:
        conf = {}
    d["governance_type"] = conf.get("governanceType")
    rows.append(d)
out["local_children"] = rows


async def dom():
    info = json.loads(urllib.request.urlopen(CDP + "/json/list", timeout=5).read())
    page = next(p for p in info if p.get("type") == "page" and "5231" in (p.get("url") or ""))
    async with connect(page["webSocketDebuggerUrl"], open_timeout=5, max_size=8 << 20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": JS, "returnByValue": True, "awaitPromise": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            if m.get("id") == 1:
                return m.get("result", {}).get("result", {}).get("value")


out["dom_now"] = asyncio.run(dom())
p = os.path.join(CASE, "independent_verify.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("WROTE", p)
print(json.dumps({
    "kernel_children": [(k["id"], k["agent"]) for k in out["kernel_children"]],
    "local_children": [(r["id"], r.get("governance_type"), r["source"]) for r in out["local_children"]],
    "dom_families": out["dom_now"].get("family_slugs") if out["dom_now"] else None,
    "dom_badges": [(i.get("family"), i.get("badges")) for i in (out["dom_now"] or {}).get("items", [])],
    "child_texts": [(k["agent"], k["text_parts"][-1][:60] if k["text_parts"] else None) for k in out["kernel_children"]],
}, ensure_ascii=False, indent=2))
