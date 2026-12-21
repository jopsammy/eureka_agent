"""B3 案组勘察：CDP 9333 → 5173 页面 → 确认 URL / textarea / PinnedTodoPanel 挂载点（文本与结构定位）。"""
import asyncio
import json
import urllib.request

import websockets

PROBE = r"""(() => {
  const out = { url: location.href, hasTextarea: !!document.querySelector('textarea') };
  const ta = document.querySelector('textarea');
  out.taVisible = ta ? !!(ta.offsetParent || ta.getClientRects().length) : false;
  // 全文搜 PinnedTodoPanel 线索：任务/待办/已完成 字样
  const text = document.body.innerText || '';
  const lines = text.split('\n');
  out.todoTextLines = lines.filter((l) => /任务|待办|Todo|todo/.test(l)).slice(0, 12);
  // 结构探测：Inputbar 附近的兄弟节点类名
  const findInputRoot = () => {
    const el = document.querySelector('textarea');
    let cur = el;
    for (let i = 0; i < 8 && cur; i++) {
      cur = cur.parentElement;
      if (cur && cur.className && typeof cur.className === 'string' && /input/i.test(cur.className)) return cur;
    }
    return null;
  };
  const root = findInputRoot();
  out.inputRootClass = root ? root.className : null;
  if (root && root.parentElement) {
    out.siblingClasses = [...root.parentElement.children].map((c) => String(c.className || '').slice(0, 80));
  }
  // 消息列表探测（Cherry 会话主区）
  const msgs = document.querySelectorAll('[class*="message"]');
  out.msgNodeCount = msgs.length;
  return JSON.stringify(out);
})()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
            return res["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")]
    print("pages:", [(t["title"], t["url"]) for t in pages])
    page = pages[0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        print(await call(ws, 1, PROBE))


asyncio.run(main())
