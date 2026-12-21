# -*- coding: utf-8 -*-
"""Minimal synchronous CDP client over `websockets` for the L-R2 isolated stack (offset 342).

Page target url contains vite port 5515; CDP port 9675.
"""
from __future__ import annotations

import asyncio
import json
import urllib.request

import websockets

CDP_PORT = 9676
MATCH = "5516"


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
    async with websockets.connect(ws_url, max_size=32 * 1024 * 1024, open_timeout=timeout) as ws:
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


def _object_id(expr, host="127.0.0.1", port=CDP_PORT, match=MATCH):
    r = call("Runtime.evaluate", {"expression": expr}, host=host, port=port, match=match)
    if "_error" in r:
        return None
    return (r.get("result", {}).get("result", {}) or {}).get("objectId")


def listener_count(expr="document", host="127.0.0.1", port=CDP_PORT, match=MATCH):
    oid = _object_id(expr, host, port, match)
    if not oid:
        return None
    r = call("DOMDebugger.getEventListeners", {"objectId": oid}, host=host, port=port, match=match)
    if "_error" in r:
        return None
    return len((r.get("result", {}) or {}).get("listeners", []) or [])
