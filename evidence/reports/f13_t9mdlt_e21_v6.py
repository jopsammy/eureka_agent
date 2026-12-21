# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 MDLT v6 收口：干净搜索 + startsWith 精确 hit + 树容器 scope J1/J2/J7。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v6.json")
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
P_OTHER = "d:/eureka_agent/current-note.md"

samples = []


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=90):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=120):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True, "timeout": timeout * 1000},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:2000])
        return res.get("result", {}).get("value")


JS_REVEAL_DEEP = r"""
(async () => {
  // 1) 清空搜索
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, step: 'no-input' };
  input.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, '');
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const t0 = Date.now();
  while (Date.now() - t0 < 4000) {
    await new Promise(r => setTimeout(r, 300));
    if (document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length === 0) break;
  }
  // 2) 新搜索（串本身只命中原文件+探针；精确点击靠尾名 startsWith）
  setter.call(input, 'live-v2-0-1789162321726');
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const t1 = Date.now();
  while (Date.now() - t1 < 20000) {
    await new Promise(r => setTimeout(r, 400));
    if (document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length > 0) break;
  }
  // 3) 精确 hit：HitPath 尾名 startsWith green_live_0.txt
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  const texts = hits.map(h => (h.textContent || '').trim().slice(0, 40));
  const idx = texts.findIndex(t => t.startsWith('green_live_0.txt'));
  if (idx === -1) return { ok: false, step: 'hit-not-found', texts };
  hits[idx].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { ok: true, clicked: true, n: hits.length, idx, texts };
})()
"""

JS_SNAP = r"""
(() => {
  const sel = (path) => {
    const tree = document.querySelector('[data-testid="ide-panel-tree"]');
    if (!tree) return { present: false, selected: false, reason: 'no-tree' };
    const node = tree.querySelector('[data-path="' + path + '"]');
    if (!node) return { present: false, selected: false };
    const w = node.closest('.ant-tree-node-content-wrapper');
    return { present: true, selected: w ? w.classList.contains('ant-tree-node-selected') : false };
  };
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  const treePaths = [...document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]')].map(e => e.dataset.path);
  return { ts: Date.now(), toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    revealLines: document.querySelectorAll('.ide-reveal-line').length,
    sel_deep: sel(%s), sel_other: sel(%s),
    treePathCount: treePaths.length, treePaths };
})()
"""

JS_SETTLE = r"""
(async () => {
  const target = %s;
  const read = () => {
    const tree = document.querySelector('[data-testid="ide-panel-tree"]');
    const node = tree ? tree.querySelector('[data-path="' + target + '"]') : null;
    const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
    const w = node ? node.closest('.ant-tree-node-content-wrapper') : null;
    return { treePresent: !!node, treeSelected: w ? w.classList.contains('ant-tree-node-selected') : false,
      toolbarPath: toolbar ? toolbar.dataset.path || null : null,
      revealLines: document.querySelectorAll('.ide-reveal-line').length };
  };
  let last = null, stable = 0;
  const t0 = Date.now(); const trace = [];
  while (Date.now() - t0 < 6000) {
    await new Promise(r => setTimeout(r, 150));
    const v = read(); trace.push({ t: Date.now() - t0, ...v });
    if (last && JSON.stringify(v) === JSON.stringify(last) && v.treePresent) {
      stable++;
      if (stable >= 2) return { settled: true, ...v, traceTail: trace.slice(-5) };
    } else stable = 0;
    last = v;
  }
  return { settled: false, ...read(), traceN: trace.length, traceTail: trace.slice(-6) };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def main():
    result = {"probe": "e21_mdlt_v6", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "p_deep": P_DEEP}
    snap = JS_SNAP % (json.dumps(P_DEEP), json.dumps(P_OTHER))
    async with Cdp() as cdp:
        s0 = await cdp.eval(snap)
        stamp("S0", s0)

        rv = await cdp.eval(JS_REVEAL_DEEP, timeout=40)
        stamp("V6_reveal_deep", rv)

        obs = await cdp.eval(JS_SETTLE % json.dumps(P_DEEP), timeout=40)
        stamp("V6_settle", obs)

        s1 = await cdp.eval(snap)
        stamp("V6_after", s1)
        new_paths = [p for p in s1["treePaths"] if p not in s0["treePaths"]]
        chain = [p for p in s1["treePaths"] if "f7_stress" in p]
        stamp("V6_tree", {"new_count": len(new_paths), "deep_in_tree": P_DEEP in s1["treePaths"],
                          "f7_count": len(chain), "f7_sample": chain[:16], "new_sample": new_paths[:12]})

    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("ok", "step", "clicked", "n", "idx", "settled", "treePresent", "treeSelected",
                                       "toolbarPath", "revealLines", "new_count", "deep_in_tree", "f7_count",
                                       "treePathCount", "traceN") if k in d}
        line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:300]}"
        for k in ("sel_deep", "sel_other"):
            if d.get(k) is not None:
                line += f" {k}={json.dumps(d[k])}"
        if d.get("texts"):
            line += f" texts={json.dumps(d['texts'], ensure_ascii=False)[:150]}"
        if d.get("f7_sample"):
            line += f" f7={json.dumps(d['f7_sample'][-4:], ensure_ascii=False)}"
        print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
