"""debug-blackbox-bringup-flash · Phase 2：打字复现 + 重挂监测（H4/H5/H6 + 新 H7 双挂载）。

零源码改动：CDP 注入 MutationObserver + 元素身份标记 → 模拟会话框打一个字 → 收集 4s 内的
黑盒/navbar DOM 变化时序。判据：
- 打字后 [data-blackbox="bringup"] 出现再消失 = S2 复现（重挂/重弹）；
- navbar marker 消失再现 = AgentNavbar 重挂（H4/H5）；
- 双 navbar 的可见性/父子链 = H7 双挂载定性。
"""

import asyncio
import json
import time
import urllib.request

import websockets

SETUP = r"""
(() => {
  window.__bbObsLog = [];
  window.__bbT0 = performance.now();
  const log = (ev) => window.__bbObsLog.push({ t: Math.round(performance.now() - window.__bbT0), ...ev });
  // navbar 身份标记
  document.querySelectorAll('.agent-navbar').forEach((el, i) => { el.dataset.bbMark = 'nav-' + i; });
  // 双 navbar 定性
  window.__bbNavInfo = [...document.querySelectorAll('.agent-navbar')].map((el, i) => {
    const r = el.getBoundingClientRect();
    const chain = el.querySelector('[data-blackbox="chain"]');
    const parents = [];
    let p = el.parentElement;
    for (let k = 0; k < 6 && p; k++) { parents.push(p.tagName + (p.id ? '#' + p.id : '') + '.' + String(p.className).split(' ').slice(0, 2).join('.')); p = p.parentElement; }
    return { mark: 'nav-' + i, w: Math.round(r.width), h: Math.round(r.height), visible: !!(r.width || r.height), hasChain: !!chain, chainState: chain ? getComputedStyle(chain).visibility : null, parents };
  });
  // 全局子树监听：黑盒节点与 navbar 的增删
  const relevant = (n) => n.nodeType === 1 && (n.matches?.('[data-blackbox], .agent-navbar') || n.querySelector?.('[data-blackbox], .agent-navbar'));
  const name = (n) => n.nodeType === 1 ? (n.dataset?.blackbox ? 'bb:' + n.dataset.blackbox : n.dataset?.bbMark ? n.dataset.bbMark : n.tagName) : '#text';
  window.__bbObs = new MutationObserver((muts) => {
    for (const m of muts) {
      for (const n of m.addedNodes) if (relevant(n)) log({ ev: 'ADD', node: name(n), inner: n.nodeType === 1 ? (n.querySelectorAll('[data-blackbox],.agent-navbar').length) : 0 });
      for (const n of m.removedNodes) if (relevant(n)) log({ ev: 'DEL', node: name(n), inner: n.nodeType === 1 ? (n.querySelectorAll('[data-blackbox],.agent-navbar').length) : 0 });
    }
  });
  window.__bbObs.observe(document.documentElement, { childList: true, subtree: true });
  return JSON.stringify({ navInfo: window.__bbNavInfo, bbAll: document.querySelectorAll('[data-blackbox]').length });
})()
"""

TYPE = r"""
(() => {
  const out = {};
  const ta = [...document.querySelectorAll('textarea')].find((t) => (t.placeholder || '').includes('在这里输入消息'));
  if (!ta) return JSON.stringify({ error: 'textarea not found' });
  out.before = { value: ta.value, bbAll: document.querySelectorAll('[data-blackbox]').length, bringup: !!document.querySelector('[data-blackbox="bringup"]') };
  ta.focus();
  // 真实按键序列（keydown → 输入 → input 事件，React 受控组件口径）
  ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'x', code: 'KeyX', bubbles: true, cancelable: true }));
  const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, ta.value + 'x');
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  ta.dispatchEvent(new KeyboardEvent('keyup', { key: 'x', code: 'KeyX', bubbles: true }));
  out.after = { value: ta.value };
  return JSON.stringify(out);
})()
"""

CENSUS = r"""
(() => JSON.stringify({
  t: Math.round(performance.now() - window.__bbT0),
  bbAll: document.querySelectorAll('[data-blackbox]').length,
  bringup: !!document.querySelector('[data-blackbox="bringup"]'),
  panel: !!document.querySelector('[data-blackbox="panel"]'),
  navMarks: [...document.querySelectorAll('.agent-navbar')].map((el) => el.dataset.bbMark ?? 'unmarked'),
  bringupText: document.querySelector('[data-blackbox="bringup"]')?.textContent?.slice(0, 80) ?? null
}))()
"""

DUMP = r"JSON.stringify({ log: window.__bbObsLog, navInfo: window.__bbNavInfo })"


async def ev(ws, eid, expr, await_promise=False):
    await ws.send(json.dumps({"id": eid, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True, "awaitPromise": await_promise}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            res = msg["result"]
            if "exceptionDetails" in res:
                return {"__exc": json.dumps(res["exceptionDetails"])[:500]}
            return json.loads(res["result"]["value"])


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        print("== setup ==")
        print(json.dumps(await ev(ws, 1, SETUP), ensure_ascii=False, indent=1))
        print("== typing ==")
        print(json.dumps(await ev(ws, 2, TYPE), ensure_ascii=False, indent=1))
        for i in range(10):
            await asyncio.sleep(0.4)
            print(json.dumps(await ev(ws, 10 + i, CENSUS), ensure_ascii=False))
        print("== dump ==")
        print(json.dumps(await ev(ws, 99, DUMP), ensure_ascii=False, indent=1))


asyncio.run(main())
