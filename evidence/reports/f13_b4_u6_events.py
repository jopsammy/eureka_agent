"""eventTail 中 U6/governance 事件样本提取。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import cdp_page  # noqa: E402
import websockets  # noqa: E402

EXPR = r"""(async () => {
  const wrap = await window.api.blackbox.getSnapshot();
  const snap = wrap.snapshot || wrap;
  const evs = (snap.eventTail && snap.eventTail.events) || [];
  const hits = evs.filter(e => /u6|question|governance/i.test(e.type + ' ' + (e.summary || '')));
  const gov = snap.governance;
  return {
    total_events: evs.length,
    u6_gov_hits_tail: hits.slice(-8),
    governance_bucket_keys: gov && typeof gov === 'object' ? Object.keys(gov) : String(gov).slice(0, 200),
    governance_excerpt: JSON.stringify(gov).slice(0, 1200),
  };
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(json.dumps(msg["result"]["result"]["value"], ensure_ascii=False, indent=1)[:4000])
                return


asyncio.run(main())
