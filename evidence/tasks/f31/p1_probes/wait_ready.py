# -*- coding: utf-8 -*-
"""Bounded readiness poll (<=180s): offset ports + CDP page + renderer store."""
from __future__ import annotations

import json
import time
import urllib.request

import common


def page_target():
    try:
        items = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % common.CDP, timeout=4))
    except Exception:
        return None
    pages = [t for t in items if t.get("type") == "page" and str(common.VITE) in (t.get("url") or "")]
    return pages[0] if pages else None


def ev(ws, expr, timeout=15):
    import asyncio
    import websockets

    async def _run():
        async with websockets.connect(ws, max_size=1 << 24, open_timeout=8) as sock:
            await sock.send(json.dumps({
                "id": 1,
                "method": "Runtime.evaluate",
                "params": {"expression": expr, "returnByValue": True, "awaitPromise": True},
            }))
            dl = time.time() + timeout
            while time.time() < dl:
                reply = json.loads(await asyncio.wait_for(sock.recv(), timeout=max(1.0, dl - time.time())))
                if reply.get("id") == 1:
                    return reply.get("result", {}).get("result", {}).get("value")
            raise RuntimeError("eval timeout")

    return asyncio.run(_run())


def main() -> int:
    deadline = time.time() + 180
    last = None
    while time.time() < deadline:
        rec = {"elapsed_s": 0, "ts": common.now_iso()}
        rec["ports"] = {str(p): ("OPEN" if common.port_open(p) else "closed") for p in (common.VITE, common.CDP, common.API)}
        rec["runtime_ports"] = common.read_json(common.ROOT / "test_reports" / ("runtime_ports_%s.json" % common.TAG))
        tgt = page_target() if common.port_open(common.CDP) else None
        rec["page"] = tgt.get("url") if tgt else None
        if tgt:
            try:
                rec["time_origin"] = ev(tgt["webSocketDebuggerUrl"], "performance.timeOrigin")
                rec["store_ready"] = bool(ev(tgt["webSocketDebuggerUrl"], "!!(window.store && window.store.getState && window.store.getState().llm)"))
                rec["main_ui"] = ev(tgt["webSocketDebuggerUrl"], "({buttons: document.querySelectorAll('button').length, hash: location.hash, onboarding: !!document.querySelector('[data-onboarding]')})")
            except Exception as exc:
                rec["cdp_err"] = type(exc).__name__
        last = rec
        print(json.dumps(rec, ensure_ascii=False)[:600], flush=True)
        ports_ok = all(rec["ports"][str(p)] == "OPEN" for p in (common.VITE, common.CDP, common.API))
        if ports_ok and rec.get("store_ready") and rec.get("main_ui"):
            common.write_json(common.PROBES / "ready.json", rec)
            print("READY", flush=True)
            return 0
        time.sleep(3)
    common.write_json(common.PROBES / "ready.json", {"ready": False, "last": last})
    print("NOT_READY", flush=True)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
