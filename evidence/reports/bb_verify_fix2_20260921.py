"""修复批2实机复验（2026-09-21 18:2x）：导航 agents → 开面板 → 等 tier3 采样 →
DOM 渲染层（修复在渲染层合并，必须数 DOM）+ getSnapshot 数据层双抓对照。"""
import asyncio
import json
import urllib.request

import websockets

NAV = """(() => { if (!location.hash.includes('agents')) { location.hash = '#/agents'; return 'NAVIGATED'; } return 'ALREADY'; })()"""

CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (panel) return 'PANEL_ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

DOM = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ panel: false });
  const rows = [...panel.querySelectorAll('div')].filter((d) => {
    const sp = d.children;
    return sp.length >= 4 && sp[1] && /^#\\d+$/.test(sp[1].textContent || '');
  });
  const text = panel.innerText || '';
  const pick = (kw) => {
    const line = text.split('\\n').find((l) => l.includes(kw));
    return line ? line.trim().slice(0, 80) : null;
  };
  return JSON.stringify({
    panel: true,
    eventRowDomCount: rows.length,
    firstRow: rows[0] ? rows[0].textContent.trim().slice(0, 70) : null,
    lastRow: rows[rows.length - 1] ? rows[rows.length - 1].textContent.trim().slice(0, 70) : null,
    eGate: pick('待裁决'),
    eLock: pick('锁定根'),
    eRecent: pick('最近'),
    dArea: text.split('\\n').filter((l) => /^(U[0-9]|M[89])/.test(l.trim())).slice(0, 12),
    cTitle: pick('EVENT FLOW')
  });
})()"""

SNAP = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    schemaVersion: s.meta.schemaVersion,
    governance: s.governance,
    modules: (s.moduleMatrix.cells || []).map((c) => c.unitId + ':' + c.state + (c.reason ? '(' + c.reason + ')' : '')),
    hist: s.activityHistogram ? {
      nonZero: s.activityHistogram.buckets.filter((b) => b.total > 0).length,
      lastBySource: s.activityHistogram.buckets[29].bySource,
      totalSum: s.activityHistogram.buckets.reduce((a, b) => a + b.total, 0)
    } : null,
    eventsLen: (s.eventTail.events || []).length,
    seqCursor: s.eventTail.seqCursor
  });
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
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
            return res["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        print("nav:", await call(ws, 1, NAV))
        await asyncio.sleep(2)
        print("click:", await call(ws, 2, CLICK))
        await asyncio.sleep(8)  # tier3 采样 + 多轮电平帧
        print("--- DOM 渲染层 ---")
        print(await call(ws, 3, DOM))
        print("--- snapshot 数据层 ---")
        print(await call(ws, 4, SNAP))


asyncio.run(main())
