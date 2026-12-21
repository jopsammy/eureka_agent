"""定位 U6 信号的物理取证通道：核 DB part 全表 / blackbox snapshot 信号桶。"""
import asyncio
import json
import sqlite3
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import cdp_page  # noqa: E402
import websockets  # noqa: E402

con = sqlite3.connect(r"C:\Users\jopsa\.local\share\opencode\opencode-dev.db")
n = con.execute("SELECT COUNT(*) FROM part WHERE data LIKE '%u6-signal%'").fetchone()[0]
print("core DB parts containing u6-signal:", n)
n2 = con.execute("SELECT COUNT(*) FROM part WHERE data LIKE '%question_card%'").fetchone()[0]
print("core DB parts containing question_card:", n2)
con.close()

EXPR = r"""(async () => {
  const snap = await window.api.blackbox.getSnapshot();
  const keys = Object.keys(snap);
  const out = {top_keys: keys.slice(0, 40)};
  for (const k of keys) {
    const v = snap[k];
    if (Array.isArray(v)) out['n_' + k] = v.length;
  }
  // 找含 u6/question/signal 的桶
  const hit = {};
  for (const k of keys) {
    const v = snap[k];
    if (typeof v === 'object' && v !== null) {
      const s = JSON.stringify(v);
      if (/u6_signal|question_card/.test(s)) {
        hit[k] = s.length;
      }
    }
  }
  out.buckets_with_u6 = hit;
  return out;
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(json.dumps(msg["result"]["result"]["value"], ensure_ascii=False, indent=1))
                return


asyncio.run(main())
