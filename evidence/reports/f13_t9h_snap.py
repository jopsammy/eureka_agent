# -*- coding: utf-8 -*-
"""T9-H 通用 blackbox 快照抓取工具（H.3 批）：CDP 9333 -> getSnapshot。
用法：
  python test_reports/f13_t9h_snap.py --tag pre        # 打印并落盘 test_reports/f13_t9h_snap_<tag>.json
  python test_reports/f13_t9h_snap.py --tag pre --touch U0   # 抓取前先 touch U0（制造真实活动）
"""
import argparse
import asyncio
import datetime
import json
import os
import time
import urllib.request

import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPR = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    capturedAtMs: s.meta.capturedAtMs,
    processBus: (s.processBus || []).map((x) => ({ m: x.member, st: x.state, lat: x.latencyMs, asOf: x.asOfMs })),
    chainLine: { state: s.chainLine.state, asOfMs: s.chainLine.asOfMs },
    channelAlive: s.eventTail.channelAlive
  });
})()
"""


async def grab():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=3).read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    if not pages:
        raise RuntimeError("no 5173 page in CDP /json")
    async with websockets.connect(pages[0]["webSocketDebuggerUrl"],
                                  max_size=50 * 1024 * 1024, open_timeout=5) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
            "expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                res = msg.get("result", {})
                if "exceptionDetails" in res:
                    raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
                return json.loads(res["result"]["value"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--touch", default=None, help="抓取前 POST /api/blackbox/units/touch {unitId}")
    ap.add_argument("--touch-wait", type=float, default=1.5)
    args = ap.parse_args()
    if args.touch:
        req = urllib.request.Request(
            "http://127.0.0.1:8770/api/blackbox/units/touch",
            data=json.dumps({"unitId": args.touch}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            print(f"touch {args.touch}: {r.status} {r.read().decode()}")
        time.sleep(args.touch_wait)
    snap = asyncio.run(grab())
    snap["_tag"] = args.tag
    snap["_wall"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
    out = os.path.join(ROOT, "test_reports", f"f13_t9h_snap_{args.tag}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    brg = next((x for x in snap.get("processBus", []) if x.get("m") == "BRG"), None)
    print(f"[OK] {out}")
    print(f"BRG={brg} chain={snap.get('chainLine')} channelAlive={snap.get('channelAlive')}")


if __name__ == "__main__":
    main()
