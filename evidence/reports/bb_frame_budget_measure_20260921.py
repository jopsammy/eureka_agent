"""哨兵值设计实测底数：实机抓全量 snapshot 分项 UTF-8 字节数（含 activityHistogram）。"""
import asyncio
import json
import urllib.request

import websockets

EXPR = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  const B = (v) => new TextEncoder().encode(JSON.stringify(v)).length;
  const evRows = s.eventTail.events || [];
  const widths = evRows.map((e) => B(e));
  widths.sort((a, b) => a - b);
  return JSON.stringify({
    total: B(s),
    meta: B(s.meta),
    processBus: B(s.processBus),
    chainLine: B(s.chainLine),
    sessionRing: B(s.sessionRing),
    sessionRows: (s.sessionRing.sessions || []).length,
    moduleMatrix: B(s.moduleMatrix),
    governance: B(s.governance),
    eventTail: B(s.eventTail),
    eventRows: evRows.length,
    eventRowWidth: { min: widths[0] ?? 0, p50: widths[Math.floor(widths.length / 2)] ?? 0, max: widths[widths.length - 1] ?? 0 },
    activityHistogram: s.activityHistogram ? B(s.activityHistogram) : null,
    histNonZero: s.activityHistogram ? s.activityHistogram.buckets.filter((b) => b.total > 0).length : null,
    histNonZeroBytes: s.activityHistogram ? B(s.activityHistogram.buckets.filter((b) => b.total > 0)) : null
  });
})()
"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print(m["result"]["result"]["value"])
                break


asyncio.run(main())
