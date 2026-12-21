# -*- coding: utf-8 -*-
"""f26 WP5/WP6 通道 B 探针（offset 25, CDP 9358；raw websocket 页面 target）。

纪律：每步 deadline；单次 <5min；无窗；不改产品码。
"""
import asyncio
import json
import pathlib
import time
import urllib.request

import websockets

CDP_HTTP = "http://127.0.0.1:9358/json"
URL_HINT = "5198"
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp6_toggle")
OUT.mkdir(parents=True, exist_ok=True)
RESULT = OUT / "channel_b_wp5_wp6.json"
SHOT = OUT / "wp6_after_leave.png"
T0 = time.monotonic()


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] (+{time.monotonic()-T0:6.1f}s) {msg}", flush=True)


def page_target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and URL_HINT in t.get("url", "")]
    if not pages:
        raise RuntimeError(f"no page target matching {URL_HINT}: {[t.get('url') for t in tabs]}")
    return pages[0]


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self._id = 0
        self._pending = {}
        self._events = []
        self._reader = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if "id" in msg:
                fut = self._pending.pop(msg["id"], None)
                if fut and not fut.done():
                    fut.set_result(msg)
            else:
                self._events.append(msg)

    async def send(self, method, params=None, timeout=15):
        self._id += 1
        mid = self._id
        fut = asyncio.get_event_loop().create_future()
        self._pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        msg = await asyncio.wait_for(fut, timeout=timeout)
        if "error" in msg:
            raise RuntimeError(f"CDP error {method}: {msg['error']}")
        return msg.get("result", {})

    async def eval(self, expr, timeout=15):
        res = await self.send(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout=timeout,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError(f"js exception: {json.dumps(res['exceptionDetails'])[:400]}")
        return res.get("result", {}).get("value")

    def take_events(self, method):
        hits = [e for e in self._events if e.get("method") == method]
        self._events = [e for e in self._events if e.get("method") != method]
        return hits

    async def close(self):
        self._reader.cancel()
        await asyncio.gather(self._reader, return_exceptions=True)


STATE_JS = """(() => {
  const el = document.querySelector('[data-madoka-switch]');
  return { exists: !!el, count: document.querySelectorAll('[data-madoka-switch]').length,
           state: el ? el.getAttribute('data-madoka-state') : null,
           phase: el ? el.getAttribute('data-madoka-phase') : null,
           url: location.href };
})()"""

TIER_JS = """(() => {
  const el = document.querySelector('[data-eureka-mode-tool]');
  return { exists: !!el, count: document.querySelectorAll('[data-eureka-mode-tool]').length,
           tier: el ? el.getAttribute('data-eureka-tier') : null,
           label: el ? (el.textContent || '').trim() : null };
})()"""


async def poll_eval(cdp, js, predicate, timeout, heartbeat):
    t = time.monotonic()
    last = None
    while time.monotonic() - t < timeout:
        last = await cdp.eval(js)
        if predicate(last):
            return last
        log(f"{heartbeat} last={last}")
        await asyncio.sleep(0.4)
    return last


async def main():
    result = {"cdp": CDP_HTTP, "selfcheck": {}, "wp6": {}, "wp5": {}, "verdict": "undecidable"}
    target = page_target()
    log(f"target {target.get('url','')[:90]}")
    ws = await websockets.connect(target["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = CDP(ws)
    try:
        await cdp.send("Runtime.enable")
        await cdp.send("Page.enable")
        await cdp.send("Network.enable")

        before = await cdp.eval(STATE_JS)
        result["selfcheck"]["madoka_hits"] = before.get("count", 0)
        result["selfcheck"]["before"] = before
        result["selfcheck"]["mode_tool_home_before"] = await cdp.eval(TIER_JS)

        # ---------- WP6 ----------
        result["wp6"]["start"] = before
        if before.get("state") == "eureka":
            await cdp.eval("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
            after_leave = await poll_eval(
                cdp, STATE_JS,
                lambda s: s and s.get("state") == "chatbox" and s.get("phase") == "idle",
                12, "wp6 leaving...",
            )
            result["wp6"]["after_leave"] = after_leave
            try:
                shot = await cdp.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
                SHOT.write_bytes(__import__("base64").b64decode(shot["data"]))
                result["wp6"]["screenshot"] = str(SHOT)
            except Exception as exc:  # noqa: BLE001
                result["wp6"]["screenshot_error"] = str(exc)

            await cdp.eval("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
            after_enter = await poll_eval(
                cdp, STATE_JS,
                lambda s: s and s.get("state") == "eureka" and s.get("phase") == "idle",
                45, "wp6 entering...",
            )
            result["wp6"]["after_enter"] = after_enter
        else:
            result["wp6"]["skipped"] = f"start state={before.get('state')}"

        # ---------- WP5 ----------
        await cdp.eval("location.hash = '#/'; true")
        await asyncio.sleep(3)
        t0 = await cdp.eval(TIER_JS)
        result["wp5"]["before"] = t0
        result["wp5"]["selfcheck_hits"] = t0.get("count", 0)
        if t0.get("exists"):
            cdp.take_events("Network.requestWillBeSent")
            await cdp.eval("document.querySelector('[data-eureka-mode-tool] [role=switch]').click(); true")
            await asyncio.sleep(2.5)
            result["wp5"]["after_click"] = await cdp.eval(TIER_JS)
            evs = cdp.take_events("Network.requestWillBeSent")
            result["wp5"]["requests"] = [
                {"url": e["params"]["request"]["url"], "method": e["params"]["request"]["method"]}
                for e in evs
                if "/api/governance/mode" in e["params"]["request"]["url"]
            ]
        else:
            result["wp5"]["skipped"] = "mode tool not found after hash change"

        ok_self = result["selfcheck"]["madoka_hits"] > 0
        ok_wp6 = (
            result["wp6"].get("after_leave", {}) or {}
        ).get("state") == "chatbox" and (result["wp6"].get("after_enter", {}) or {}).get("state") == "eureka"
        result["verdict"] = "green" if (ok_self and ok_wp6) else "undecidable"
    finally:
        await cdp.close()
        await ws.close()
    return result


if __name__ == "__main__":
    res = asyncio.run(main())
    RESULT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
