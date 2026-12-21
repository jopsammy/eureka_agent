# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 MDLT v4：深路径（depth 6）hit 尾名匹配点击——J1/J2/J7 强形态。

v3 器械缺口（诚实登记）：①探针文件含搜索串污染命中面（hits 6）且 hit[0] 是探针文件；
②树虚拟滚动使离场目标 present=false（v3 C3 sel_prev 翻转的解释——J1 断言须在 scrollTo 定位后采样）。
v4：hits 遍历按尾名 green_live_0.txt 匹配点击 → scrollTo 视口内断言 J1/J2 + f7_stress 链 J7。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v4.json")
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


JS_CLICK_HIT_BY_TAIL = r"""
(() => {
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  if (!hits.length) return { clicked: false, n: hits.length, reason: 'no-hits' };
  const texts = hits.map(h => (h.textContent || '').trim().slice(0, 50));
  const idx = texts.findIndex(t => t.includes('green_live_0.txt'));
  if (idx === -1) return { clicked: false, n: hits.length, texts, reason: 'tail-not-found' };
  hits[idx].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, n: hits.length, idx, texts };
})()
"""

JS_SETTLE_DEEP = r"""
(async () => {
  // 深链 settle：nodePresent + nodeSelected + toolbar（窗口 6s = 逐级 listTree 补载 IPC 多轮 + scrollTo + 动画）
  const target = %s;
  const read = () => {
    const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + target + '"]');
    const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
    const w = node ? node.closest('.ant-tree-node-content-wrapper') : null;
    return {
      nodePresent: !!node,
      nodeSelected: w ? w.classList.contains('ant-tree-node-selected') : false,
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
    if (last && JSON.stringify(v) === JSON.stringify(last) && v.nodePresent) {
      stable++;
      if (stable >= 2) return { settled: true, ...v, traceTail: trace.slice(-6) };
    } else stable = 0;
    last = v;
  }
  return { settled: false, ...read(), traceN: trace.length, traceTail: trace.slice(-6) };
})()
"""

JS_SNAP = r"""
(() => {
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  const treePaths = [...document.querySelectorAll('[data-testid="ide-panel"] [data-path]')].map(e => e.dataset.path);
  const sel = (path) => {
    const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + path + '"]');
    if (!node) return { present: false, selected: false };
    const w = node.closest('.ant-tree-node-content-wrapper');
    return { present: true, selected: w ? w.classList.contains('ant-tree-node-selected') : false };
  };
  return {
    ts: Date.now(), toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    treePathCount: treePaths.length, treePaths: treePaths,
    revealLineCount: document.querySelectorAll('.ide-reveal-line').length,
    editorBody: document.querySelectorAll('[data-testid="ide-panel-editor-body"]').length,
    hitsN: document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length,
    sel_deep: sel(%s), sel_other: sel(%s),
  };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def main():
    result = {"probe": "e21_mdlt_v4", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "p_deep": P_DEEP}
    snap = JS_SNAP % (json.dumps(P_DEEP), json.dumps(P_OTHER))
    async with Cdp() as cdp:
        s0 = await cdp.eval(snap)
        stamp("S0_v4", s0)

        # 确保搜索 hits 在场（v3 已输入；若被清则重输）
        if s0["hitsN"] == 0:
            await cdp.eval("window.__E21_QUERY='live-v2-0-1789162321726'; window.__E21_EXPECT_HITS=6")
            sr = await cdp.eval(
                "(async()=>{const q=window.__E21_QUERY;const i=document.querySelector('[data-testid=\"ide-panel-search-input\"]');"
                "i.focus();Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,q);"
                "i.dispatchEvent(new Event('input',{bubbles:true}));"
                "const t0=Date.now();while(Date.now()-t0<20000){await new Promise(r=>setTimeout(r,400));"
                "const n=document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length;if(n>0)return{hits:n};}"
                "return{hits:0};})()", timeout=40)
            stamp("S0_research", sr)

        # 尾名匹配点击
        ch = await cdp.eval(JS_CLICK_HIT_BY_TAIL)
        stamp("V4_click_hit_by_tail", ch)

        # settle P_deep（6s 窗口）
        obs = await cdp.eval(JS_SETTLE_DEEP % json.dumps(P_DEEP), timeout=40)
        stamp("V4_settle_deep", obs)

        s1 = await cdp.eval(snap)
        stamp("V4_after_reveal", s1)
        new_paths = [p for p in s1["treePaths"] if p not in s0["treePaths"]]
        chain = [p for p in s1["treePaths"] if "f7_stress" in p]
        stamp("V4_tree_analysis", {
            "new_count": len(new_paths), "new_sample": new_paths[:20],
            "f7_chain_count": len(chain), "f7_chain_sample": chain[:20],
            "deep_in_tree": P_DEEP in s1["treePaths"],
        })

        # J6 双向：reveal deep 后 other 不选中 + deep 选中（settle 已含）
        # 判据②：树点击 other → 再点 deep hit → 切回
        await cdp.eval(f"window.__E21_TREE_TARGET = {json.dumps(P_OTHER)}")
        tc = await cdp.eval("document.querySelector('[data-testid=\"ide-panel\"] [data-path=\"" + P_OTHER + "\"]') ? "
                            "(() => { const n = document.querySelector('[data-testid=\"ide-panel\"] [data-path=\"" + P_OTHER + "\"]');"
                            " const w = n.closest('.ant-tree-node-content-wrapper');"
                            " (w||n).dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true})); return {clicked:true}; })() : {clicked:false}")
        stamp("V4_click_tree_other", tc)
        await asyncio.sleep(1.2)
        s2 = await cdp.eval(snap)
        stamp("V4_after_tree_other", s2)

        ch2 = await cdp.eval(JS_CLICK_HIT_BY_TAIL)
        stamp("V4_click_deep_hit_again", ch2)
        obs3 = await cdp.eval(JS_SETTLE_DEEP % json.dumps(P_DEEP), timeout=40)
        stamp("V4_after_reveal_again", obs3)

        sf = await cdp.eval(snap)
        stamp("V4_final", sf)

    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("clicked", "n", "idx", "reason", "settled", "nodePresent", "nodeSelected",
                                       "toolbarPath", "revealLines", "treePathCount", "new_count",
                                       "f7_chain_count", "deep_in_tree", "editorBody", "hitsN", "hits") if k in d}
        line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:320]}"
        for k in ("sel_deep", "sel_other"):
            if d.get(k) is not None:
                line += f" {k}={json.dumps(d[k])}"
        if d.get("texts"):
            line += f" texts={json.dumps(d['texts'], ensure_ascii=False)[:200]}"
        print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
