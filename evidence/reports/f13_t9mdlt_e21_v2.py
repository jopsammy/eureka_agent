# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 MDLT v2 主判据探针。

目标：P_deep = d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt（depth 6）
搜索串：live-v2-0-1789162321726（文件内容唯一 ASCII）
P_other = d:/eureka_agent/current-note.md（树首载已渲染的根级文件）
判据 J1 树节点在场（深层=展开证明）/ J2 selected / J3 toolbar 切 / J4 reveal-line / J5 已打开再切回 / J6 选中跟随 / J7 树 diff / J8 空对照。
标定：settle 1000ms/100ms/连续2次（antd 250ms×4）；搜索窗口 15s（实测 api.search 3.4s ×4 安全系数）。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v2.json")
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
QUERY = "live-v2-0-1789162321726"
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


JS_SNAPSHOT = r"""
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
    panelPresent: !!document.querySelector('[data-testid="ide-panel"]'),
    toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    treePathCount: treePaths.length,
    treePaths: treePaths,
    revealLineCount: document.querySelectorAll('.ide-reveal-line').length,
    editorBody: document.querySelectorAll('[data-testid="ide-panel-editor-body"]').length,
    searchHits: document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length,
    sel_deep: sel(%s),
    sel_other: sel(%s),
  };
})()
"""

JS_UI_SEARCH = r"""
(async () => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, reason: 'no-input' };
  const q = window.__E21_QUERY;
  input.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, q);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const valueRead = input.value;
  // 窗口 15s（实测 api.search 3.4s ×4 安全系数）
  const t0 = Date.now();
  while (Date.now() - t0 < 15000) {
    await new Promise(r => setTimeout(r, 500));
    const hits = document.querySelectorAll('[data-testid="ide-panel-search-hit"]');
    if (hits.length > 0) return { ok: true, valueRead, hitCount: hits.length, elapsedMs: Date.now() - t0 };
  }
  return { ok: false, reason: 'no-hits-15s', valueRead, hitCount: 0 };
})()
"""

JS_KEYTYPE = r"""
(async () => {
  // 真键盘输入兜底（CDP Input 事件由 Python 侧发——此处仅占位标记）
  return { note: 'fallback via CDP Input.dispatchKeyEvent' };
})()
"""

JS_CLICK_HIT = r"""
(() => {
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  if (!hits.length) return { clicked: false, n: 0 };
  const idx = window.__E21_HIT_INDEX || 0;
  hits[idx].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, n: hits.length, idx };
})()
"""

JS_SETTLE = r"""
(async () => {
  // settle：1000ms/100ms/连续2次不变（标定：antd 展开动画 250ms ×4 安全系数）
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
  while (Date.now() - t0 < 3000) {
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

JS_GET_SNAPSHOT_V2 = r"""
(() => {
  // React 19 useSyncExternalStore 多形态 hook 爬（加分双源）
  const rootEl = document.getElementById('root');
  const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  const seen = new Set(); const stack = [rootEl[key]];
  while (stack.length && seen.size < 60000) {
    const f = stack.pop();
    if (!f || seen.has(f)) continue; seen.add(f);
    let hook = f.memoizedState, depth = 0;
    while (hook && typeof hook === 'object' && depth < 40) {
      depth++;
      const ms = hook.memoizedState;
      const candidates = [];
      if (ms && typeof ms === 'object') {
        if (typeof ms.getSnapshot === 'function') candidates.push(ms.getSnapshot);
        if (ms.inst && typeof ms.inst.getSnapshot === 'function') candidates.push(ms.inst.getSnapshot);
      }
      if (typeof ms === 'function') candidates.push(ms);
      for (const gs of candidates) {
        try {
          const st = gs();
          if (st && typeof st === 'object' && 'activeFile' in st && 'reveal' in st) {
            return { ok: true, state: { open: st.open, activeFile: st.activeFile, roots: st.roots,
              reveal: st.reveal ? { path: st.reveal.path, line: st.reveal.line, nonce: st.reveal.nonce } : null } };
          }
        } catch (e) {}
      }
      hook = hook.next;
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  return { ok: false, reason: 'not-found' };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def snapshot(cdp, tag):
    s = await cdp.eval(JS_SNAPSHOT % (json.dumps(P_DEEP), json.dumps(P_OTHER)))
    stamp(tag, s)
    return s


async def main():
    result = {"probe": "e21_mdlt_v2_main", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "p_deep": P_DEEP, "query": QUERY, "p_other": P_OTHER}
    async with Cdp() as cdp:
        # ---- S0 ----
        s0 = await snapshot(cdp, "S0_baseline")
        gs = await cdp.eval(JS_GET_SNAPSHOT_V2)
        stamp("S0_getSnapshot", gs)

        # ---- C：UI 搜索（dispatch input）----
        await cdp.eval(f"window.__E21_QUERY = {json.dumps(QUERY)}")
        sr = await cdp.eval(JS_UI_SEARCH, timeout=40)
        stamp("C_ui_search", sr)

        if not sr.get("ok"):
            # 兜底：CDP Input.dispatchKeyEvent 逐键真键盘
            stamp("C_fallback_keytype_start", {"note": "CDP Input.dispatchKeyEvent"})
            await cdp.eval("document.querySelector('[data-testid=ide-panel-search-input]').focus()")
            for ch in QUERY:
                params = {"type": "keyChar", "text": ch}
                await cdp.call("Input.dispatchKeyEvent", params, timeout=10)
                await asyncio.sleep(0.03)
            # 等防抖 + 搜索
            for _ in range(28):
                await asyncio.sleep(0.5)
                n = await cdp.eval("document.querySelectorAll('[data-testid=ide-panel-search-hit]').length")
                if n and n > 0:
                    break
            sr2 = await cdp.eval("document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length")
            stamp("C_after_keytype", {"hits": sr2})

        hits_n = await cdp.eval("document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length")
        stamp("C_hits_count", {"hits": hits_n})

        # 点 hit 0（唯一串应唯一命中）
        await cdp.eval("window.__E21_HIT_INDEX = 0")
        ch = await cdp.eval(JS_CLICK_HIT)
        stamp("C_click_hit0", ch)

        # settle 观察 P_deep
        await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(P_DEEP)}")
        obs = await cdp.eval(JS_SETTLE, timeout=30)
        stamp("C_settle_deep", obs)

        s1 = await snapshot(cdp, "C_after_reveal")
        # J7 侧证：树 diff
        new_paths = [p for p in s1["treePaths"] if p not in s0["treePaths"]]
        stamp("C_tree_diff", {"new_count": len(new_paths), "new_paths": new_paths[:40]})

        # ---- D：判据②（树点击 P_other → 再点 hit）----
        await cdp.eval(f"window.__E21_TREE_TARGET = {json.dumps(P_OTHER)}")
        tc = await cdp.eval(JS_CLICK_TREE_FILE)
        stamp("D_click_tree_other", tc)
        await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(P_OTHER)}")
        obs2 = await cdp.eval(JS_SETTLE, timeout=30)
        stamp("D_after_tree_other", obs2)

        ch2 = await cdp.eval(JS_CLICK_HIT)
        stamp("D_click_hit_again", ch2)
        await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(P_DEEP)}")
        obs3 = await cdp.eval(JS_SETTLE, timeout=30)
        stamp("D_after_reveal_again", obs3)

        s2 = await snapshot(cdp, "D_final")
        gs2 = await cdp.eval(JS_GET_SNAPSHOT_V2)
        stamp("D_getSnapshot", gs2)

        # ---- S3 空对照 ----
        a = await snapshot(cdp, "S3_a")
        await asyncio.sleep(1.5)
        b = await snapshot(cdp, "S3_b")
        diff = {k: [a[k], b[k]] for k in a if k not in ("ts", "treePaths") and a[k] != b.get(k)}
        stamp("S3_null_control", {"diff_excluding_ts_and_paths": diff,
                                  "pathCount_stable": a["treePathCount"] == b["treePathCount"]})

    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("ok", "reason", "valueRead", "hitCount", "clicked", "settled", "nodePresent",
                                       "nodeSelected", "toolbarPath", "revealLines", "treePathCount", "hits",
                                       "new_count", "editorBody", "searchHits", "diff_excluding_ts_and_paths",
                                       "pathCount_stable") if k in d}
        sel_d = d.get("sel_deep") or {}
        sel_o = d.get("sel_other") or {}
        line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:240]}"
        if sel_d or sel_o:
            line += f" | sel_deep={json.dumps(sel_d)} sel_other={json.dumps(sel_o)}"
        if "state" in d:
            line += f" | store={json.dumps(d['state'], ensure_ascii=False)[:200]}"
        print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
