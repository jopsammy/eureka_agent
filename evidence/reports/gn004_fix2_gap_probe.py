# -*- coding: utf-8 -*-
"""GN-004 修复批2审查·渲染层/数据层 seq 空洞量化探针（只读，2026-09-21）。

对照：DOM 事件行 seq 集合 vs snapshot.eventTail.events seq 集合。
输出：两侧行数、渲染层缺失 seq（数据层有而渲染层无）、缺失区间形态。
"""
import asyncio
import json
import urllib.request

import websockets

DOM_SEQS = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({panel:false});
  const rows = [...panel.querySelectorAll('div')].filter((d) => {
    const sp = d.children;
    return sp.length >= 4 && sp[1] && /^#\\d+$/.test(sp[1].textContent || '');
  });
  const seqs = rows.map((r) => parseInt(r.children[1].textContent.slice(1), 10));
  return JSON.stringify({panel:true, domRows: rows.length, seqs});
})()"""

SNAP_SEQS = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const evs = r.snapshot.eventTail.events || [];
  return JSON.stringify({ dataRows: evs.length, seqCursor: r.snapshot.eventTail.seqCursor,
    seqs: evs.map((e) => e.seq) });
})()
"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:300])
            return json.loads(res["result"]["value"])


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        dom = await call(ws, 1, DOM_SEQS)
        await asyncio.sleep(0.6)  # 跨一个 panel tick，看渲染层是否随后补齐
        dom2 = await call(ws, 2, DOM_SEQS)
        snap = await call(ws, 3, SNAP_SEQS)

    dom_seqs = set(dom["seqs"])
    snap_seqs = set(snap["seqs"])
    missing = sorted(snap_seqs - dom_seqs)
    print(f"DOM rows: {dom['domRows']} -> (+0.6s) {dom2['domRows']}")
    print(f"data rows: {snap['dataRows']} seqCursor={snap['seqCursor']}")
    print(f"render-only (DOM has, data lacks): {sorted(dom_seqs - snap_seqs)}")
    print(f"missing-in-render count: {len(missing)}")
    print(f"missing seqs (head 40): {missing[:40]}")
    if missing:
        # 连续区间形态
        runs, s, p = [], missing[0], missing[0]
        for x in missing[1:]:
            if x == p + 1:
                p = x
            else:
                runs.append((s, p)); s = p = x
        runs.append((s, p))
        print(f"missing runs: {runs}")


asyncio.run(main())
