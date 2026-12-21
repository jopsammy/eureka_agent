# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 MDLT v3：深路径（depth 6）reveal 完整判据。

v2 器械缺口（诚实登记）：未清空 v1 残留搜索结果，轮询把旧 hit 当新结果点击——
实际 reveal 的是 e21_main.py（depth 2，弱形态全绿：J3/J4/J5/J7 弱）；P_deep 未测。
v3 修正：清空输入 → 新串 → 等 hits 0→1 → 点新 hit → J1/J2 对 depth6 断言 + J6 三路径双向。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v3.json")
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
QUERY = "live-v2-0-1789162321726"
P_PREV = "d:/eureka_agent/test_reports/f13_t9mdlt_e21_main.py"  # v2 已 reveal 过的（弱形态目标）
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


JS_SET_INPUT = r"""
(async () => {
  // 设置输入值（可空串清结果）并等 hits 达到期望数（0=清空；>0=新结果出现）
  const q = window.__E21_QUERY;
  const expect = window.__E21_EXPECT_HITS;
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, reason: 'no-input' };
  input.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, q);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const t0 = Date.now();
  while (Date.now() - t0 < 20000) {
    await new Promise(r => setTimeout(r, 400));
    const n = document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length;
    if (expect === 0 && n === 0) return { ok: true, cleared: true, elapsedMs: Date.now() - t0 };
    if (expect > 0 && n === expect) return { ok: true, hits: n, elapsedMs: Date.now() - t0 };
  }
  return { ok: false, reason: 'timeout', currentHits: document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length, valueRead: input.value };
})()
"""

JS_SNAPSHOT3 = r"""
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
    ts: Date.now(),
    toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    treePathCount: treePaths.length,
    treePaths: treePaths,
    revealLineCount: document.querySelectorAll('.ide-reveal-line').length,
    editorBody: document.querySelectorAll('[data-testid="ide-panel-editor-body"]').length,
    sel_deep: sel(P_DEEP_JSON), sel_prev: sel(P_PREV_JSON), sel_other: sel(P_OTHER_JSON),
  };
})()
"""

JS_CLICK_HIT = r"""
(() => {
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  if (!hits.length) return { clicked: false, n: 0 };
  hits[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, n: hits.length };
})()
"""

JS_SETTLE = r"""
(async () => {
  const target = window.__E21_OBSERVE_PATH;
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
  while (Date.now() - t0 < 5000) {  // 深链逐级补载多轮 IPC，外层窗口 5s（settle 1s ×5）
    await new Promise(r => setTimeout(r, 100));
    const v = read();
    trace.push({ t: Date.now() - t0, ...v });
    if (last && JSON.stringify(v) === JSON.stringify(last) && v.nodePresent) {
      stable++;
      if (stable >= 2) return { settled: true, ...v, traceTail: trace.slice(-5) };
    } else stable = 0;
    last = v;
  }
  return { settled: false, ...read(), traceTail: trace.slice(-5) };
})()
"""

JS_CLICK_TREE_FILE = r"""
(() => {
  const path = window.__E21_TREE_TARGET;
  const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + path + '"]');
  if (!node) return { clicked: false, path };
  const w = node.closest('.ant-tree-node-content-wrapper');
  (w || node).dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, path };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


def snap_js():
    return (JS_SNAPSHOT3
            .replace("P_DEEP_JSON", json.dumps(P_DEEP))
            .replace("P_PREV_JSON", json.dumps(P_PREV))
            .replace("P_OTHER_JSON", json.dumps(P_OTHER)))


async def main():
    result = {"probe": "e21_mdlt_v3", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "p_deep": P_DEEP, "query": QUERY, "p_prev": P_PREV, "p_other": P_OTHER}
    snap = snap_js()
    async with Cdp() as cdp:
        s0 = await cdp.eval(snap)
        stamp("S0_v3", s0)

        # 1) 清空搜索（旧结果退场）
        await cdp.eval("window.__E21_QUERY = ''; window.__E21_EXPECT_HITS = 0")
        cl = await cdp.eval(JS_SET_INPUT, timeout=30)
        stamp("C1_clear", cl)

        # 2) 新串输入（唯一命中 green_live_0.txt）
        await cdp.eval(f"window.__E21_QUERY = {json.dumps(QUERY)}; window.__E21_EXPECT_HITS = 1")
        sr = await cdp.eval(JS_SET_INPUT, timeout=40)
        stamp("C2_new_search", sr)

        # 3) 点 hit → settle P_deep
        ch = await cdp.eval(JS_CLICK_HIT)
        stamp("C3_click_hit", ch)
        await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(P_DEEP)}")
        obs = await cdp.eval(JS_SETTLE, timeout=40)
        stamp("C3_settle_deep", obs)

        s1 = await cdp.eval(snap)
        stamp("C3_after_reveal", s1)
        new_paths = [p for p in s1["treePaths"] if p not in s0["treePaths"]]
        deep_chain = [p for p in new_paths if "f7_stress" in p]
        stamp("C3_tree_diff", {"new_count": len(new_paths),
                               "deep_chain_sample": deep_chain[:25],
                               "deep_present": P_DEEP in s1["treePaths"]})

        # 4) J6 双向复核（reveal deep 后：deep selected，other/prev 不选中）
        # + 判据②再跑一轮：树点击 P_other → 再点 hit → 切回 deep
        await cdp.eval(f"window.__E21_TREE_TARGET = {json.dumps(P_OTHER)}")
        tc = await cdp.eval(JS_CLICK_TREE_FILE)
        stamp("D1_click_tree_other", tc)
        await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(P_OTHER)}")
        obs2 = await cdp.eval(JS_SETTLE, timeout=40)
        stamp("D1_after_tree_other", obs2)

        ch2 = await cdp.eval(JS_CLICK_HIT)
        stamp("D2_click_hit_again", ch2)
        await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(P_DEEP)}")
        obs3 = await cdp.eval(JS_SETTLE, timeout=40)
        stamp("D2_after_reveal_again", obs3)

        sf = await cdp.eval(snap)
        stamp("D2_final", sf)

        # S3 空对照
        a = await cdp.eval(snap)
        await asyncio.sleep(1.5)
        b = await cdp.eval(snap)
        diff = {k: [a[k], b[k]] for k in a if k not in ("ts", "treePaths") and a[k] != b.get(k)}
        stamp("S3_null_control", {"diff": diff, "pathCount_stable": a["treePathCount"] == b["treePathCount"]})

    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("ok", "reason", "cleared", "hits", "clicked", "settled", "nodePresent",
                                       "nodeSelected", "toolbarPath", "revealLines", "treePathCount",
                                       "new_count", "deep_present", "editorBody", "diff", "pathCount_stable",
                                       "elapsedMs", "currentHits") if k in d}
        line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:300]}"
        for k in ("sel_deep", "sel_prev", "sel_other"):
            if d.get(k) is not None:
                line += f" {k}={json.dumps(d[k])}"
        if d.get("deep_chain_sample") is not None:
            line += f" deep_chain={json.dumps(d['deep_chain_sample'][:6], ensure_ascii=False)}"
        print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
