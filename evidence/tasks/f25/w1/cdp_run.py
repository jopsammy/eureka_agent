# -*- coding: utf-8 -*-
"""Generic CDP one-shot evaluator for dev-22 (writes JSON to file, ASCII-safe stdout)."""
import asyncio
import json
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9355"
VITE_PORT = 5195


async def ev(expr):
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")]
    if not page:
        raise RuntimeError("no target page")
    async with websockets.connect(page[0]["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True,
                                             "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                r = m["result"]
                if "exceptionDetails" in r:
                    raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:800])
                return r["result"].get("value")


def main():
    expr_file, out_file = sys.argv[1], sys.argv[2]
    with open(expr_file, encoding="utf-8") as f:
        expr = f.read()
    raw = asyncio.run(ev(expr))
    data = json.loads(raw) if isinstance(raw, str) else raw
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(data, ensure_ascii=True)[:1200])


if __name__ == "__main__":
    main()
