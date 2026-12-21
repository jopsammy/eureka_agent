"""blackbox snapshot 内 U6 信号桶定位 + 最近 question_card 信号样本。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import cdp_page  # noqa: E402
import websockets  # noqa: E402

EXPR = r"""(async () => {
  const wrap = await window.api.blackbox.getSnapshot();
  const snap = wrap.snapshot || wrap;
  const keys = Object.keys(snap);
  const out = {snap_keys: keys};
  for (const k of keys) {
    const v = snap[k];
    if (v && typeof v === 'object') {
      const s = JSON.stringify(v);
      if (/question_card|u6/.test(s)) {
        out['bucket_' + k] = {size: s.length, type: Array.isArray(v) ? 'array:' + v.length : typeof v,
                              tail: Array.isArray(v) ? v.slice(-2) : s.slice(0, 300)};
      }
    }
  }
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
                v = msg["result"]["result"]["value"]
                print("snap_keys:", v.get("snap_keys"))
                for k, val in v.items():
                    if k.startswith("bucket_"):
                        s = json.dumps(val, ensure_ascii=False)
                        print(f"\n== {k} == {s[:900]}")
                return


asyncio.run(main())
