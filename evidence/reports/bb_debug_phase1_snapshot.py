"""debug-blackbox-bringup-flash · Phase 1：现状取证（H1/H2/H3 + DOM 普查）。

只读，零源码改动：getSnapshot processBus（探针态）+ 黑盒 DOM 普查 + 会话输入框定位。
"""

import asyncio
import json
import urllib.request

import websockets

EXPR = r"""
(async () => {
  const out = {};
  // ① 探针态（H1/H2/H3）：processBus 逐行
  try {
    const r = await window.api.blackbox.getSnapshot();
    const s = r.snapshot;
    out.processBus = s.processBus.map((row) => ({
      member: row.member, state: row.state, latencyMs: row.latencyMs,
      reason: row.reason ?? null, enabledWhen: row.enabledWhen ?? null,
      lifecycleState: row.detail?.lifecycleState ?? null
    }));
    out.chainLine = s.chainLine;
    out.meta = { capturedAtMs: s.meta.capturedAtMs, uptimeMs: s.meta.uptimeMs, distMd5: s.meta.distMd5 };
  } catch (e) { out.getSnapshotError = String(e); }
  // ② DOM 普查（现状判别：旧构建=bringup 常驻；新构建=已收束）
  out.dom = {
    path: location.pathname + location.hash,
    navAll: document.querySelectorAll('.agent-navbar').length,
    bbAll: document.querySelectorAll('[data-blackbox]').length,
    bringup: !!document.querySelector('[data-blackbox="bringup"]'),
    panel: !!document.querySelector('[data-blackbox="panel"]'),
    chain: !!document.querySelector('[data-blackbox="chain"]'),
    textareas: [...document.querySelectorAll('textarea')].map((t) => ({
      cls: (t.className || '').slice(0, 60), id: t.id || null,
      visible: !!(t.offsetWidth || t.offsetHeight),
      placeholder: (t.placeholder || '').slice(0, 30)
    }))
  };
  return JSON.stringify(out);
})()
"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")]
    if not pages:
        print("NO 5173 PAGE; tabs:", [t.get("url") for t in tabs])
        return
    async with websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "returnByValue": True, "awaitPromise": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                res = msg["result"]
                if "exceptionDetails" in res:
                    print("EXC", json.dumps(res["exceptionDetails"])[:1200])
                else:
                    print(json.dumps(json.loads(res["result"]["value"]), ensure_ascii=False, indent=1))
                break


asyncio.run(main())
