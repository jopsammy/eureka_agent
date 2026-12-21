# -*- coding: utf-8 -*-
"""Minimal synchronous CDP client over `websockets` (async) — evaluate JS on a page target.

L-DLR: page target url contains vite port 5514 (offset 341); CDP port 9674.
"""
from __future__ import annotations

import asyncio
import json
import urllib.request

import websockets

CDP_PORT = 9674
MATCH = "5514"


def _http_json(url, timeout=3.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def find_page(host="127.0.0.1", port=CDP_PORT, match=MATCH):
    targets = _http_json(f"http://{host}:{port}/json/list")
    pages = [t for t in targets if t.get("type") == "page"]
    for t in pages:
        if match and match in (t.get("url") or ""):
            return t
    return pages[0] if pages else None


async def _call_ws(ws_url, method, params=None, timeout=8.0):
    async with websockets.connect(ws_url, max_size=16 * 1024 * 1024, open_timeout=timeout) as ws:
        await ws.send(json.dumps({"id": 1, "method": method, "params": params or {}}))
        while True:
            raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
            msg = json.loads(raw)
            if msg.get("id") == 1:
                return msg


def call(method, params=None, host="127.0.0.1", port=CDP_PORT, match=MATCH, timeout=8.0):
    t = find_page(host, port, match)
    if not t:
        return {"_error": "no page target"}
    try:
        return asyncio.run(_call_ws(t["webSocketDebuggerUrl"], method, params, timeout))
    except Exception as exc:  # noqa: BLE001
        return {"_error": repr(exc)}


def evaluate(expr, host="127.0.0.1", port=CDP_PORT, match=MATCH, timeout=8.0, await_promise=False):
    r = call("Runtime.evaluate",
             {"expression": expr, "returnByValue": True, "awaitPromise": await_promise},
             host=host, port=port, match=match, timeout=timeout)
    if "_error" in r:
        return {"_error": r["_error"]}
    res = r.get("result", {})
    if "exceptionDetails" in res:
        return {"_error": res["exceptionDetails"].get("text"),
                "exception": str(res["exceptionDetails"].get("exception", {}).get("description", ""))[:400]}
    return res.get("result", {}).get("value")


def page_target(host="127.0.0.1", port=CDP_PORT, match=MATCH):
    return find_page(host, port, match)
