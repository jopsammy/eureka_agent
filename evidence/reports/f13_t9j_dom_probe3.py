# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 复核探针3：进入 Eureka Agent 工作区 → 左栏行集 + 委派区形态双证。"""
import asyncio
import json

import requests
import websockets

CDP = "http://localhost:9333"

CLICK_ENTER = r"""
(async () => {
  // 找侧栏「Eureka Agent」入口（首页智能体列表项）
  const cands = [...document.querySelectorAll('div,span,li,a')].filter(el => {
    const t = (el.textContent || '').trim();
    return t === 'Eureka Agent' || t === 'Eureka';
  });
  if (!cands.length) return { clicked: false, reason: 'entry not found' };
  // 取最内层（最少子元素）命中项点击
  cands.sort((a, b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  const target = cands[0];
  target.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, text: target.textContent.trim(), cls: (target.className || '').toString().slice(0, 60) };
})()
"""

PROBE = r"""
(async () => {
  const out = {};
  out.bodyLen = document.body.textContent.length;
  const marks = ['负载轮1完成确认','治理回传','记住暗语','执行状态锚点写入','Delegated','委派','New session','未命名'];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; const textHits = {};
  while ((n = w.nextNode())) {
    const t = (n.textContent || '').trim();
    if (!t) continue;
    for (const m of marks) {
      if (t.includes(m)) (textHits[m] = textHits[m] || []).push(t.slice(0, 44));
    }
  }
  for (const m of marks) textHits[m] = (textHits[m] || []).slice(0, 4);
  out.text_hits = textHits;
  out.sessions_tab_count = document.querySelectorAll('.sessions-tab').length;
  // 左栏可见行（虚拟窗口）
  const rows = [];
  for (const it of document.querySelectorAll('.sessions-tab [data-index], .sessions-tab > div > div')) {
    const txt = (it.textContent || '').trim().replace(/\s+/g, ' ');
    if (txt && txt.length > 1) rows.push(txt.slice(0, 56));
  }
  out.leftbar_visible_rows = [...new Set(rows)].slice(0, 26);
  // 委派区
  const secs = [...document.querySelectorAll('div')].filter(d => {
    const t = (d.textContent || '').trim();
    return (t.includes('Delegated') || t.includes('委派')) && t.length < 44 && t.length > 2;
  });
  out.delegated_section_found = secs.length > 0;
  out.delegated_section_texts = secs.slice(0, 6).map(d => d.textContent.trim());
  // 左栏滚动高度估算（虚拟列表总量侧证）
  const st = document.querySelector('.sessions-tab');
  if (st) {
    const sc = st.querySelector('[style*="height"]') || st.firstElementChild;
    out.leftbar_style_height = sc ? (sc.getAttribute('style') || '').slice(0, 80) : null;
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

        await ev("(() => { location.hash = '#/agents'; return 1; })()")
        await asyncio.sleep(2)
        r1 = await ev(CLICK_ENTER)
        print("[enter]", json.dumps(r1, ensure_ascii=False))
        await asyncio.sleep(5)
        r2 = await ev(PROBE)
        with open(r"test_reports\f13_t9j_dom_probe3.json", "w", encoding="utf-8") as f:
            json.dump({**r1, "probe": r2}, f, ensure_ascii=False, indent=1)
        print(json.dumps(r2, ensure_ascii=False, indent=1)[:3600])


asyncio.run(main())
