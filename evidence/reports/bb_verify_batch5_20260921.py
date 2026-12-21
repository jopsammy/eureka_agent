# -*- coding: utf-8 -*-
"""批5复验：会话环空 ID 检查 + 事件流 type 分布（v2 解包后）。"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

SNAP = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  const ev = s.eventTail.events || [];
  const byType = {};
  for (const e of ev) byType[e.type] = (byType[e.type] || 0) + 1;
  const ring = s.sessionRing || {};
  const emptyIds = (ring.sessions || []).filter((x) => !x.sessionId).length;
  return JSON.stringify({
    seqCursor: s.eventTail.seqCursor,
    typeDist: byType,
    statusRows: ev.filter((e) => e.type === 'session.status').map((e) => e.summary),
    stepEndedSample: (ev.filter((e) => e.type === 'session.next.step.ended').slice(-2).map((e) => e.summary)),
    pluginAddedCount: byType['plugin.added'] || 0,
    ringTotal: ring.totalCount, ringShown: (ring.sessions || []).length, ringEmptyIds: emptyIds
  });
})()
"""


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page"), None)
    if page is None:
        print("[ERROR] no page")
        return 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": SNAP, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(msg.get("result", {}).get("result", {}).get("value"))
                return 0


if __name__ == "__main__":
    asyncio.run(main())
