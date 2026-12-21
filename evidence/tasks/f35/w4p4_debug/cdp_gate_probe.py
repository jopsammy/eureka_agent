# -*- coding: utf-8 -*-
"""DEBUG-F35: read __f35_gate / settings / store health from the live renderer via CDP.

Read-only Runtime.evaluate. No injection, no UI actions.
Usage: python cdp_gate_probe.py --port 9378
"""
import argparse
import asyncio
import json
import urllib.request

import websockets

EXPR = r"""
(() => {
  const g = window.__f35_gate;
  let settings = null;
  try {
    const st = window.store && window.store.getState && window.store.getState();
    const s = st && st.settings && st.settings.soundscape;
    if (s) {
      const evIds = Object.keys(s.events || {});
      settings = {
        version: s.version,
        enabled: s.enabled,
        masterVolume: s.masterVolume,
        classes: s.classes,
        focusPolicy: s.focusPolicy,
        eventsCount: evIds.length,
        allEventsEnabled: evIds.every((id) => s.events[id] && s.events[id].enabled === true),
        allEventsGain100: evIds.every((id) => s.events[id] && s.events[id].gain === 100),
        allClassesEnabled:
          s.classes && Object.values(s.classes).every((c) => c && c.enabled === true && c.gain === 100),
        chatbox: s.chatbox
      };
    }
  } catch (e) {
    settings = { error: String(e) };
  }
  return JSON.stringify({
    hasGate: !!g,
    gate: g || null,
    hasSoundlog: Array.isArray(window.__f35_soundlog),
    soundlogLen: Array.isArray(window.__f35_soundlog) ? window.__f35_soundlog.length : null,
    hasStore: !!(window.store && window.store.getState),
    settings: settings
  });
})()
"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=9378)
    args = ap.parse_args()
    targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % args.port, timeout=5))
    page = next((t for t in targets if t.get("type") == "page" and "Eureka" in (t.get("title") or "")), None)
    if page is None:
        page = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
    if page is None:
        print(json.dumps({"ok": False, "reason": "no_page"}))
        return 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.enable"}))
        await asyncio.wait_for(ws.recv(), timeout=5)
        await ws.send(
            json.dumps(
                {
                    "id": 2,
                    "method": "Runtime.evaluate",
                    "params": {"expression": EXPR, "returnByValue": True, "awaitPromise": True},
                }
            )
        )
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            if msg.get("id") == 2:
                res = msg.get("result", {})
                if res.get("exceptionDetails"):
                    print(json.dumps({"ok": False, "exception": res["exceptionDetails"]}))
                    return 1
                value = res.get("result", {}).get("value")
                print(value if value else json.dumps({"ok": False, "raw": res}))
                return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
