# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 复核探针（只读）：左栏渲染行集 vs DB 谓词行集对账 + 委派区形态。

CDP 9333 → Electron renderer(5173)。只 Runtime.evaluate 读取 + hash 导航（#/agents，
无数据写副作用；不点击会话——不切换人类活跃会话）。
"""
import asyncio
import json

import requests
import websockets

CDP = "http://localhost:9333"

PROBE = r"""
(async () => {
  const out = { url: location.href };
  // 1) 全 DOM 特征文本搜索（左栏污染实证：kernel-mirror 行 name）
  const marks = ['负载轮1完成确认','治理回传 anchor 执行失败','记住暗语','执行状态锚点写入','Delegated','委派'];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; const textHits = {};
  while ((n = w.nextNode())) {
    const t = (n.textContent || '').trim();
    if (!t) continue;
    for (const m of marks) {
      if (t.includes(m)) {
        (textHits[m] = textHits[m] || []).push(t.slice(0, 40));
      }
    }
  }
  for (const m of marks) textHits[m] = (textHits[m] || []).slice(0, 3);
  out.text_hits = textHits;
  // 2) 左栏会话列表容器统计：找 sessions-tab（Sessions.tsx className）
  const tabs = document.querySelectorAll('.sessions-tab');
  out.sessions_tab_count = tabs.length;
  // 虚拟列表：抓容器内全部可文本化的行（可见窗口）
  const rows = [];
  for (const tab of tabs) {
    const items = tab.querySelectorAll('[class*="session"], [data-index]');
    for (const it of items) {
      const txt = (it.textContent || '').trim().replace(/\s+/g, ' ');
      if (txt && txt.length > 1) rows.push(txt.slice(0, 60));
    }
  }
  out.leftbar_visible_rows_sample = [...new Set(rows)].slice(0, 30);
  // 3) 委派区：DelegatedSection 是否在 DOM（标题同生共死 → 标题在=列表在）
  const secs = [...document.querySelectorAll('div')].filter(d => {
    const t = (d.textContent || '').trim();
    return (t.includes('Delegated') || t.includes('委派')) && t.length < 40;
  });
  out.delegated_section_found = secs.length > 0;
  out.delegated_section_texts = secs.slice(0, 5).map(d => d.textContent.trim().slice(0, 40));
  return out;
})()
"""


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("page not found (CDP targets: %s)" % [t.get("url") for t in targets])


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
                raise RuntimeError(json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:400])
            return res.get("result", {}).get("value")

        await ev("(() => { location.hash = '#/agents'; return 1; })()")
        await asyncio.sleep(4)
        r = await ev(PROBE)
        with open(r"test_reports\f13_t9j_dom_probe.json", "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        print(json.dumps(r, ensure_ascii=False, indent=1)[:3000])


asyncio.run(main())
