# -*- coding: utf-8 -*-
"""T9-J.4 诊断：①fresh 首载 treeData 层级结构（test_reports/f7/asar children 计数）；
②activeRoot 激活（点 root 标题）后搜索是否可用。"""
import asyncio
import json
import sys
import time

import requests
import websockets

CDP = "http://127.0.0.1:9333"


def get_page_ws():
    for t in requests.get(f"{CDP}/json/list", timeout=5).json():
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


JS = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fk = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fk) return { ok: false, reason: 'no-fiber' };
  const seen = new Set(); const stack = [rootEl[fk]];
  let data = null;
  while (stack.length && seen.size < 60000) {
    const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);
    const p = f.memoizedProps;
    if (p && typeof p === 'object' && 'selectedKeys' in p && 'treeData' in p && p.expandedKeys !== undefined) {
      // 必须是 ide 树：treeData 根键 root::d:/eureka_agent
      if (Array.isArray(p.treeData) && p.treeData.some(n => String(n.key || '').startsWith('root::d:/eureka_agent'))) { data = p.treeData; break; }
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  if (!data) return { ok: false, reason: 'ide-tree-not-found' };
  const findNode = (nodes, suffix) => {
    for (const n of nodes) {
      if (String(n.key || '').endsWith(suffix)) return n;
      if (n.children && n.children.length) { const r = findNode(n.children, suffix); if (r) return r; }
    }
    return null;
  };
  const rootWrap = data.find(n => String(n.key || '') === 'root::d:/eureka_agent');
  const L1 = rootWrap && rootWrap.children ? rootWrap.children : [];
  const tr = findNode(data, '/test_reports');
  const f7 = findNode(data, '/f7_stress_20260912');
  const asar = findNode(data, '/asar');
  const sample = (n, k) => n && n.children ? n.children.slice(0, k).map(c => ({ key: String(c.key).split('/').pop(), chN: c.children ? c.children.length : -1 })) : null;
  return {
    ok: true, L1n: L1.length,
    tr: tr ? { found: true, chN: tr.children ? tr.children.length : -1, sample: sample(tr, 5) } : { found: false },
    f7: f7 ? { found: true, chN: f7.children ? f7.children.length : -1, sample: sample(f7, 5) } : { found: false },
    asar: asar ? { found: true, chN: asar.children ? asar.children.length : -1 } : { found: false },
    ts: Date.now(),
  };
})()
"""

JS_CLICK_ROOT_TITLE = r"""
(() => {
  const el = document.querySelector('[data-testid="ide-panel-tree-root"][data-root="d:/eureka_agent"]');
  if (!el) return { clicked: false };
  el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_SEARCH_TRY = r"""
(async () => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, reason: 'no-input' };
  const disabled = input.disabled;
  const placeholder = input.placeholder || '';
  if (!disabled) {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    setter.call(input, 'Eureka Agent 启动与重启指南');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    const t0 = Date.now();
    while (Date.now() - t0 < 12000) {
      await new Promise(r => setTimeout(r, 400));
      const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
      if (hits.length > 0) return { ok: true, disabled, placeholder: placeholder.slice(0, 30), hits: hits.length };
    }
    return { ok: false, disabled, placeholder: placeholder.slice(0, 30), reason: 'no-hits-12s' };
  }
  return { ok: false, disabled, placeholder: placeholder.slice(0, 30) };
})()
"""


async def main():
    out = {"wall": time.strftime("%H:%M:%S")}
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    return msg.get("result", {}).get("result", {}).get("value")

        out["tree1"] = await ev(JS)
        out["click_root"] = await ev(JS_CLICK_ROOT_TITLE)
        await asyncio.sleep(0.6)
        out["search"] = await ev(JS_SEARCH_TRY, timeout=40)
        out["tree2"] = await ev(JS)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
