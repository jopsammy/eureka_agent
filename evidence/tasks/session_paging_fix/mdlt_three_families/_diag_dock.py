# -*- coding: utf-8 -*-
"""DIAGNOSTIC ONLY (no click): read current cluster-tree governance dock DOM attrs."""
import asyncio
import json
import urllib.request

from websockets.asyncio.client import connect

JS = r"""(() => {
  const t = document.querySelector('[data-gov-dock-toggle="true"]');
  const dock = document.querySelector('[data-gov-dock="true"]');
  const fams = Array.from(document.querySelectorAll('[data-gov-family]')).map(e => ({
    family: e.getAttribute('data-gov-family'),
    count: e.getAttribute('data-gov-family-count'),
    text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 80)
  }));
  const members = Array.from(document.querySelectorAll('[data-gov-family-of-member]')).map(e => e.getAttribute('data-gov-family-of-member'));
  return {
    toggle: t ? {tag: t.tagName, aria_expanded: t.getAttribute('aria-expanded'),
                 text: (t.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40),
                 attrs: Array.from(t.attributes).map(a => a.name + '=' + a.value).slice(0, 12)} : null,
    dock: dock ? {attrs: Array.from(dock.attributes).map(a => a.name + '=' + a.value).slice(0, 16)} : null,
    families: fams,
    member_families: members,
    all_toggles: document.querySelectorAll('[data-gov-dock-toggle]').length,
    hash: location.hash
  };
})()"""


async def main():
    info = json.loads(urllib.request.urlopen("http://127.0.0.1:9391/json/list", timeout=5).read())
    page = next(p for p in info if p.get("type") == "page" and "5231" in (p.get("url") or ""))
    async with connect(page["webSocketDebuggerUrl"], open_timeout=5, max_size=8 << 20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": JS, "returnByValue": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=8))
            if m.get("id") == 1:
                print(json.dumps(m.get("result", {}).get("result", {}).get("value", m),
                                 ensure_ascii=False, indent=2))
                return


asyncio.run(main())
