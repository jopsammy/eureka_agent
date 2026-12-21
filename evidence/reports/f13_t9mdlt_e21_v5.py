# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 MDLT v5：J1/J2 树容器 scope 修正复验。

v4 器械缺陷解除（诚实登记）：[data-path] 选择器二义性——ide-panel-editor-toolbar 也有
data-path（activeFile 投影），querySelector 文档序先命中 toolbar；树 NodeTitle 虚拟滚动
视口外不渲染。v5 修正：树节点查询 scope = [data-testid="ide-panel-tree"]（树容器）。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v5.json")
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
TAIL = "green_live_0.txt"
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


JS_TREE_SEL = r"""
(() => {
  // scope 修正：树容器内节点（防 toolbar data-path 二义性）
  const sel = (path) => {
    const tree = document.querySelector('[data-testid="ide-panel-tree"]');
    if (!tree) return { present: false, selected: false, reason: 'no-tree-container' };
    const node = tree.querySelector('[data-path="' + path + '"]');
    if (!node) return { present: false, selected: false };
    const w = node.closest('.ant-tree-node-content-wrapper');
    const item = node.closest('[role="treeitem"]');
    return { present: true, selected: w ? w.classList.contains('ant-tree-node-selected') : false,
             ariaSelected: item ? item.getAttribute('aria-selected') : null };
  };
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  return {
    ts: Date.now(),
    toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    revealLines: document.querySelectorAll('.ide-reveal-line').length,
    sel_deep: sel(%s), sel_other: sel(%s),
    treePathCount: document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]').length,
    treePaths: [...document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]')].map(e => e.dataset.path),
  };
})()
"""

JS_CLICK_HIT_BY_TAIL = r"""
(() => {
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  if (!hits.length) return { clicked: false, n: hits.length, reason: 'no-hits' };
  const idx = hits.findIndex(h => (h.textContent || '').includes('green_live_0.txt'));
  if (idx === -1) return { clicked: false, n: hits.length, reason: 'tail-not-found' };
  hits[idx].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, n: hits.length, idx };
})()
"""

JS_SETTLE_TREE = r"""
(async () => {
  // settle：树容器内目标节点 present+selected 稳定（窗口 6s：深链逐级 listTree + scrollTo + 虚拟滚动）
  const target = %s;
  const read = () => {
    const tree = document.querySelector('[data-testid="ide-panel-tree"]');
    const node = tree ? tree.querySelector('[data-path="' + target + '"]') : null;
    const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
    const w = node ? node.closest('.ant-tree-node-content-wrapper') : null;
    return {
      treePresent: !!node,
      treeSelected: w ? w.classList.contains('ant-tree-node-selected') : false,
      toolbarPath: toolbar ? toolbar.dataset.path || null : null,
      revealLines: document.querySelectorAll('.ide-reveal-line').length,
    };
  };
  let last = null, stable = 0;
  const t0 = Date.now();
  const trace = [];
  while (Date.now() - t0 < 6000) {
    await new Promise(r => setTimeout(r, 150));
    const v = read();
    trace.push({ t: Date.now() - t0, ...v });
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
    result = {"probe": "e21_mdlt_v5", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "p_deep": P_DEEP}
    snap = JS_TREE_SEL % (json.dumps(P_DEEP), json.dumps(P_OTHER))
    async with Cdp() as cdp:
        s0 = await cdp.eval(snap)
        stamp("S0_v5", s0)

        # reveal deep（尾名匹配点击）
        ch = await cdp.eval(JS_CLICK_HIT_BY_TAIL)
        stamp("V5_click_deep_hit", ch)
        obs = await cdp.eval(JS_SETTLE_TREE % json.dumps(P_DEEP), timeout=40)
        stamp("V5_settle_deep_tree", obs)

        s1 = await cdp.eval(snap)
        stamp("V5_after_reveal", s1)
        new_paths = [p for p in s1["treePaths"] if p not in s0["treePaths"]]
        stamp("V5_tree_diff", {"new_count": len(new_paths), "deep_in_tree": P_DEEP in s1["treePaths"],
                               "new_sample": new_paths[:15]})

        # 判据②完整复验：树点击 other（树容器内真节点）→ reveal deep 切回
        tc = await cdp.eval("(() => { const tree = document.querySelector('[data-testid=\"ide-panel-tree\"]');"
                            " const n = tree.querySelector('[data-path=\"" + P_OTHER + "\"]');"
                            " if (!n) return {clicked:false};"
                            " const w = n.closest('.ant-tree-node-content-wrapper');"
                            " (w||n).dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
                            " return {clicked:true}; })()")
        stamp("V5_click_tree_other", tc)
        await asyncio.sleep(1.5)
        s2 = await cdp.eval(snap)
        stamp("V5_after_tree_other", s2)

        ch2 = await cdp.eval(JS_CLICK_HIT_BY_TAIL)
        stamp("V5_click_deep_again", ch2)
        obs3 = await cdp.eval(JS_SETTLE_TREE % json.dumps(P_DEEP), timeout=40)
        stamp("V5_settle_deep_again", obs3)

        sf = await cdp.eval(snap)
        stamp("V5_final", sf)

        # S3 空对照
        a = await cdp.eval(snap)
        await asyncio.sleep(1.5)
        b = await cdp.eval(snap)
        diff = {k: [a[k], b[k]] for k in a if k not in ("ts", "treePaths") and a[k] != b.get(k)}
        stamp("S3_null", {"diff": diff, "count_stable": a["treePathCount"] == b["treePathCount"]})

    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("clicked", "reason", "settled", "treePresent", "treeSelected",
                                       "toolbarPath", "revealLines", "new_count", "deep_in_tree",
                                       "treePathCount", "diff", "count_stable", "traceN") if k in d}
        line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:280]}"
        for k in ("sel_deep", "sel_other"):
            if d.get(k) is not None:
                line += f" {k}={json.dumps(d[k])}"
        print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
