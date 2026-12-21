"""批3终验：等页面就绪 → 开面板 → 触发会话 → 分帧抓 DOM 行数连续性（爆发期漏行验证）+ D 区。"""
import asyncio
import json
import urllib.request

import websockets

CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (panel) return 'ALREADY';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

SEND = """(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return 'NO_TEXTAREA';
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, '数到3并停下来');
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return 'SENT';
})()"""

DOM = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ panel: false });
  const rows = [...panel.querySelectorAll('div')].filter((d) => {
    const sp = d.children;
    return sp.length >= 4 && sp[1] && /^#\\d+$/.test(sp[1].textContent || '');
  });
  const seqs = rows.map((r) => parseInt((r.textContent.match(/#(\\d+)/) || [0, 0])[1], 10));
  const holes = [];
  for (let i = 1; i < seqs.length; i += 1) if (seqs[i] - seqs[i - 1] > 1) holes.push([seqs[i - 1], seqs[i]]);
  const text = panel.innerText || '';
  const dArea = text.split('\\n').filter((l) => /^(U[0-9]|M[89])\\s/.test(l.trim())).map((l) => l.trim().slice(0, 26));
  return JSON.stringify({ panel: true, rows: rows.length, maxSeq: seqs[seqs.length - 1] ?? null, holes, dArea });
})()"""

SNAP = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    eventsLen: (s.eventTail.events || []).length,
    seqCursor: s.eventTail.seqCursor,
    modules: (s.moduleMatrix.cells || []).map((c) => c.unitId + ':' + c.state)
  });
})()
"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:300])
            return res["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        # 就绪等待：链面 DOM 出现
        for _ in range(20):
            ready = await call(ws, 99, "(() => !!document.querySelector('[data-blackbox=\"chain\"]'))()")
            if ready == "true":
                break
            await asyncio.sleep(1.5)
        print("click:", await call(ws, 1, CLICK))
        await asyncio.sleep(5)
        print("send:", await call(ws, 2, SEND))
        for i, wait in enumerate((5, 5, 8), start=3):
            await asyncio.sleep(wait)
            print(f"t+{sum((5,5,8)[:i-2])}s DOM:", await call(ws, i, DOM))
        print("snapshot:", await call(ws, 8, SNAP))


asyncio.run(main())
