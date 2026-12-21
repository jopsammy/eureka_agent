"""实机四指标复验（2026-09-21 修正调优轮批 1）：CDP 点链开面板 → 等 tier3 采样 → 抓快照分析。"""
import asyncio
import json
import time
import urllib.request

import websockets

CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

EXPR = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    capturedAtMs: s.meta.capturedAtMs,
    schemaVersion: s.meta.schemaVersion,
    governance: s.governance,
    hist: s.activityHistogram ? { buckets: s.activityHistogram.buckets.length,
      lastTotal: s.activityHistogram.buckets[29].total,
      lastBySource: s.activityHistogram.buckets[29].bySource,
      nonZero: s.activityHistogram.buckets.filter(b => b.total > 0).length } : null,
    moduleMatrix: (s.moduleMatrix.cells || []).filter(c => c.state === 'ACTIVE' || c.state === 'IDLE').map(c => c.unitId + ':' + c.state),
    events: (s.eventTail.events || []).map(e => ({ s: e.source, y: e.type, m: (e.summary || '').slice(0, 60) }))
  });
})()
"""


async def call(ws, id_, expression):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expression, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:500])
            return res["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        print("click:", await call(ws, 1, CLICK))
        await asyncio.sleep(4)
        snap = json.loads(await call(ws, 2, EXPR))
        print("schemaVersion:", snap["schemaVersion"])
        print("governance:", json.dumps(snap["governance"], ensure_ascii=False))
        print("histogram:", json.dumps(snap["hist"], ensure_ascii=False))
        print("D区亮格:", snap["moduleMatrix"])
        print(f"events: {len(snap['events'])} 条")
        from collections import Counter
        dist = Counter(e["s"] for e in snap["events"])
        print("源分布:", dict(dist))
        for e in snap["events"][-15:]:
            print(f"  [{e['s']}] {e['y']} | {e['m']}")


asyncio.run(main())
