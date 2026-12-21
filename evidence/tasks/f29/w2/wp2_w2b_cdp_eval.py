# -*- coding: utf-8 -*-
"""f29 WP2 (b run): minimal CDP helper - eval JS on the dev-22 page, write JSON utf-8."""
import asyncio
import json
import os
import sys
import urllib.request

import websockets

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[1])


def page():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9355/json", timeout=10).read())
    return [x for x in d if x.get("type") == "page" and "5195" in (x.get("url") or "")][0]


async def run(js):
    t = page()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": js, "returnByValue": True, "awaitPromise": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                r = m.get("result", {}).get("result", {})
                if "value" in r:
                    v = r["value"]
                    try:
                        return json.loads(v)
                    except Exception:
                        return {"raw": v}
                return {"error": m.get("result")}


def main():
    js = open(sys.argv[1], encoding="utf-8").read() if False else None
    # JS source passed as second arg file
    with open(sys.argv[2], encoding="utf-8") as f:
        js = f.read()
    out = asyncio.run(run(js))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
