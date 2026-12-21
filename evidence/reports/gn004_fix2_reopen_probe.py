# -*- coding: utf-8 -*-
"""GN-004 审查·重开面板全量首帧合并验证（只读等价操作：chain 点击开面板）。

验证链：面板重开 → getSnapshot 全量帧 → mergeEventTail 幂等合并 → DOM 行数应
≈ 数据层 eventsLen（若显著小于且含空洞，则坐实「面板持续开期的突发行漏达」限制）。
"""
import asyncio
import json
import urllib.request

import websockets

CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (panel) return 'PANEL_ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

BOTH = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({panel:false});
  const rows = [...panel.querySelectorAll('div')].filter((d) => {
    const sp = d.children;
    return sp.length >= 4 && sp[1] && /^#\\d+$/.test(sp[1].textContent || '');
  });
  const seqs = rows.map((r) => parseInt(r.children[1].textContent.slice(1), 10));
  return JSON.stringify({panel:true, domRows: rows.length, firstSeq: seqs[0], lastSeq: seqs[seqs.length-1],
    holes: seqs.filter((s,i)=> i>0 && s !== seqs[i-1]+1).length});
})()"""

SNAP = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const evs = r.snapshot.eventTail.events || [];
  return JSON.stringify({ dataRows: evs.length, seqCursor: r.snapshot.eventTail.seqCursor });
})()
"""


async def call(ws, id_, expr, as_json=True):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:300])
            v = res["result"]["value"]
            return json.loads(v) if as_json else v


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        print("click:", await call(ws, 1, CLICK, as_json=False))
        await asyncio.sleep(3)  # 首帧 getSnapshot + 若干电平帧
        print("dom :", await call(ws, 2, BOTH))
        print("snap:", await call(ws, 3, SNAP))


asyncio.run(main())
