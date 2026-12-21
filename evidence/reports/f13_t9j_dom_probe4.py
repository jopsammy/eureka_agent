# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 复核探针4：从 New session 文本反查会话列表容器 → 行集 + 委派区。"""
import asyncio
import json

import requests
import websockets

CDP = "http://localhost:9333"

PROBE = r"""
(async () => {
  const out = {};
  // 1) 定位含 New session 文本的节点，向上走 8 层抓 class 链
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; let anchor = null;
  while ((n = w.nextNode())) {
    const t = (n.textContent || '').trim();
    if (t.startsWith('New session -')) { anchor = n.parentElement; break; }
  }
  if (!anchor) return { found: false };
  const chain = [];
  let cur = anchor;
  for (let i = 0; i < 8 && cur; i++) {
    chain.push({ tag: cur.tagName, cls: (cur.className || '').toString().slice(0, 70) });
    cur = cur.parentElement;
  }
  out.anchor_chain = chain;
  // 2) 用第 2~3 层容器（列表滚动容器）统计行
  //    会话行 = anchor 的祖父/曾祖父层里所有可点行
  let listCtn = anchor.parentElement;
  for (let i = 0; i < 3 && listCtn && listCtn.parentElement; i++) listCtn = listCtn.parentElement;
  const rows = [];
  for (const it of listCtn.querySelectorAll('*')) {
    if (it.children.length === 0 || it.children.length <= 4) {
      const txt = (it.textContent || '').trim().replace(/\s+/g, ' ');
      if (txt.length > 3 && txt.length < 120 && /session|Session|未命名|New|负载|治理|锚点|暗语|GN|Homura|Geass/.test(txt)) {
        rows.push(txt.slice(0, 64));
      }
    }
  }
  out.rows_dedup = [...new Set(rows)].slice(0, 40);
  // 3) 全文特征
  const marks = ['负载轮1完成确认','治理回传','记住暗语','执行状态锚点写入','Delegated','委派'];
  const w2 = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const hits = {};
  while ((n = w2.nextNode())) {
    const t = (n.textContent || '').trim();
    for (const m of marks) if (t.includes(m)) (hits[m] = hits[m] || []).push(t.slice(0, 44));
  }
  for (const m of marks) hits[m] = (hits[m] || []).slice(0, 4);
  out.text_hits = hits;
  // 4) 左栏滚动容器高度（虚拟列表总行数侧证：行高约 45~60px）
  let sc = anchor;
  while (sc && sc.parentElement) {
    const st = getComputedStyle(sc);
    if (st.overflow === 'auto' || st.overflowY === 'auto' || st.overflowY === 'scroll') break;
    sc = sc.parentElement;
  }
  if (sc) {
    const inner = sc.firstElementChild;
    out.scroll_info = {
      cls: (sc.className || '').toString().slice(0, 60),
      scrollHeight: sc.scrollHeight, clientHeight: sc.clientHeight,
      innerHeight: inner ? inner.getBoundingClientRect().height : null
    };
  }
  return out;
})()
"""


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("page not found")


async def main():
    async with websockets.connect(get_page_ws(), max_size=50 * 1024 * 1024) as ws:
        mid = 0

        async def call(method, params=None, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    return msg.get("result", {})

        async def ev(expr):
            res = await call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
            if res.get("exceptionDetails"):
                raise RuntimeError(json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:500])
            return res.get("result", {}).get("value")

        r = await ev(PROBE)
        with open(r"test_reports\f13_t9j_dom_probe4.json", "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        print(json.dumps(r, ensure_ascii=False, indent=1)[:4200])


asyncio.run(main())
