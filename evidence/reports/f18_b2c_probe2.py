# -*- coding: utf-8 -*-
import asyncio
import base64
import json
import os
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e1_cdp_lib import connect_page  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

BODY_JS = r"""(() => ({
  bodyText: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 300),
  childCount: document.body.children.length,
  rootHTML: (document.getElementById('root') || document.body).innerHTML.length,
  readyState: document.readyState,
  chatState: window.store ? Object.keys(window.store.getState().runtime.chat) : null,
  activeAgentId: window.store ? window.store.getState().runtime.chat.activeAgentId : null,
  mapKeys: window.store ? Object.keys(window.store.getState().runtime.chat.activeSessionIdMap || {}) : null
}))()"""


async def main():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    for t in tabs:
        print(t.get("type"), "|", (t.get("url") or "")[:90], "|", t.get("title", "")[:40])
    lock = cdp_lock("f18_b2c_probe2", expected_seconds=60)
    await asyncio.wait_for(lock.__aenter__(), timeout=60)
    try:
        async with connect_page() as cdp:
            v = await cdp.eval_js(BODY_JS)
            print(json.dumps(v, ensure_ascii=False, indent=1))
            shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 60}, timeout=12)
            with open(os.path.join(HERE, "f18_b2c_probe2.jpg"), "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print("shot saved", len(shot["data"]))
    finally:
        await lock.__aexit__(None, None, None)


asyncio.run(main())
