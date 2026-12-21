# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 MDLT 主探针（阶段1）。

判据（e21_mdlt_case.md ③）：
  J1 深层树节点在场（祖先链展开） / J2 ant-tree-node-selected / J3 toolbar data-path 切换
  J4 .ide-reveal-line 行高亮 / J5 已打开文件再 reveal 切 active / J6 树选中态跟随
  J7 逐级补载（侧证：reveal 前后树 data-path 集合 diff）
  J8 空注入对照零变化
标定（案卷⑤-4）：antd 展开动画 250ms ×4 安全系数 → settle 上限 1000ms / 间隔 100ms / 连续2次不变判收敛。
世界线：step1 已激活 session_1790503620787_8qldaqeev + 面板已开 + 核 pid 13892。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples.json")
AGENT = "agent_1786455138768_4d2dad0c"
CHERRY_SESS = "session_1790503620787_8qldaqeev"
OTHER_SESS = "session_1790606941548_5csjslp80"  # 切走再切回用（recon4 里 ap 非空行）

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


# ---------- JS 片段 ----------

JS_SNAPSHOT = r"""
(() => {
  const panel = document.querySelector('[data-testid="ide-panel"]');
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  const treePaths = [...document.querySelectorAll('[data-testid="ide-panel"] [data-path]')].map(e => e.dataset.path);
  const revealLines = document.querySelectorAll('.ide-reveal-line').length;
  const banner = document.querySelectorAll('[data-testid="history-unavailable-banner"]').length;
  // 对话流文件 chip（ClickableFilePath role=link）
  const chips = [...document.querySelectorAll('[role="link"]')]
    .filter(el => (el.textContent || '').match(/[A-Za-z]:[\\/]/) || (el.title || '').match(/[A-Za-z]:[\\/]/))
    .map(el => ({ text: (el.textContent || '').trim().slice(0, 80), title: (el.title || '').slice(0, 160) }));
  return {
    ts: Date.now(),
    panelPresent: !!panel,
    toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    treePathCount: treePaths.length,
    treePathsSample: treePaths.slice(0, 40),
    revealLineCount: revealLines,
    historyBanner: banner,
    chatChips: chips.slice(0, 12),
    chipCount: chips.length,
  };
})()
"""

JS_TREE_STATE = r"""
(() => {
  // 树全量 data-path（目录+文件判别：文件 = 有扩展名或无子节点）
  const nodes = [...document.querySelectorAll('[data-testid="ide-panel"] [data-path]')].map(e => {
    const p = e.dataset.path;
    return p;
  });
  return nodes;
})()
"""

JS_TREE_SELECTED = r"""
(() => {
  const sel = (path) => {
    const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + path + '"]');
    if (!node) return { present: false, selected: false };
    const wrapper = node.closest('.ant-tree-node-content-wrapper');
    return { present: true, selected: wrapper ? wrapper.classList.contains('ant-tree-node-selected') : false };
  };
  const paths = (typeof window.__E21_PATHS !== 'undefined') ? window.__E21_PATHS : [];
  const out = {};
  for (const p of paths) out[p] = sel(p);
  return out;
})()
"""

JS_GET_SNAPSHOT_TRY = r"""
(() => {
  // fiber 爬 useSyncExternalStore 的 getSnapshot（idePanelStore 直读——双源对账第二源）
  const rootEl = document.getElementById('root');
  if (!rootEl) return { ok: false, reason: 'no-root' };
  const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!key) return { ok: false, reason: 'no-container-key' };
  const seen = new Set(); const stack = [rootEl[key]];
  let tried = 0;
  while (stack.length && seen.size < 60000) {
    const f = stack.pop();
    if (!f || seen.has(f)) continue; seen.add(f);
    // 遍历 hook 链找 useSyncExternalStore 形态（memoizedState 含 getSnapshot 函数）
    let hook = f.memoizedState;
    let depth = 0;
    while (hook && typeof hook === 'object' && depth < 40) {
      depth++;
      const ms = hook.memoizedState;
      if (ms && typeof ms === 'object' && typeof ms.getSnapshot === 'function') {
        try {
          const state = ms.getSnapshot();
          if (state && typeof state === 'object' && 'activeFile' in state && 'reveal' in state) {
            return { ok: true, state: { open: state.open, activeFile: state.activeFile, roots: state.roots,
              reveal: state.reveal ? { path: state.reveal.path, line: state.reveal.line, nonce: state.reveal.nonce } : null } };
          }
        } catch (e) { /* keep hunting */ }
      }
      hook = hook.next;
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  return { ok: false, reason: 'getSnapshot-not-found', fibers: seen.size };
})()
"""

JS_CLICK_CHIP = r"""
(() => {
  // 点击目标路径 chip（title 或 text 匹配）
  const target = window.__E21_CHIP_TARGET;
  const cands = [...document.querySelectorAll('[role="link"]')].filter(el => {
    const t = (el.textContent || '').trim();
    const ti = el.title || '';
    return t === target || ti === target || ti.endsWith(target) || t.endsWith(target);
  });
  if (!cands.length) return { clicked: false, target };
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, target };
})()
"""

JS_SEARCH_INPUT = r"""
(async () => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, reason: 'no-input' };
  const q = window.__E21_QUERY;
  // React 受控输入：native setter 触发 onChange
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, q);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  // 等防抖 300ms + 搜索 + 渲染（rg root 扫描底噪实测待定，窗口 8s）
  const t0 = Date.now();
  while (Date.now() - t0 < 8000) {
    await new Promise(r => setTimeout(r, 400));
    const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
    if (hits.length > 0) {
      return { ok: true, hits: hits.map(h => ({
        path: h.textContent.slice(0, 30),
        // hit 内部结构：path 尾名 + line + text——从 dataset 拿不到完整 path，用 title 兜底（若无则 text）
      })), hitCount: hits.length, elapsedMs: Date.now() - t0 };
    }
  }
  return { ok: false, reason: 'no-hits-in-8s', hitCount: 0 };
})()
"""

JS_SEARCH_HITS_FULL = r"""
(() => {
  // 搜索结果完整路径：ResultItem 无 data-path——用 React fiber 从 props 提取 hit.path
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  const out = [];
  for (const el of hits) {
    let path = null, line = null;
    const fk = Object.keys(el).find(k => k.startsWith('__reactFiber$'));
    if (fk) {
      let f = el[fk];
      let hops = 0;
      while (f && hops < 3) {
        const props = f.memoizedProps || {};
        // onClick 闭包拿不到，但 ResultItem 的 key 含 path:line:index
        if (typeof props.onClick === 'function') {
          const key = f.memoizedProps && f.key;
        }
        f = f.return; hops++;
      }
    }
    out.push({ text: (el.textContent || '').trim().slice(0, 120) });
  }
  return out;
})()
"""

JS_CLICK_SEARCH_HIT = r"""
(() => {
  // 点第 N 个搜索结果（index 经 window.__E21_HIT_INDEX）
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  const idx = window.__E21_HIT_INDEX || 0;
  if (!hits.length || idx >= hits.length) return { clicked: false, n: hits.length };
  hits[idx].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, n: hits.length, idx };
})()
"""

JS_CLICK_TREE_NODE = r"""
(() => {
  const path = window.__E21_TREE_TARGET;
  const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + path + '"]');
  if (!node) return { clicked: false, path };
  const wrapper = node.closest('.ant-tree-node-content-wrapper') || node;
  wrapper.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, path };
})()
"""

JS_SETTLE_OBSERVE = r"""
(async () => {
  // settle 轮询：树节点在场 + toolbar path（标定 1000ms/100ms/连续2次不变）
  const target = window.__E21_OBSERVE_PATH;
  const read = () => {
    const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + target + '"]');
    const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
    const wrapper = node ? node.closest('.ant-tree-node-content-wrapper') : null;
    return {
      nodePresent: !!node,
      nodeSelected: wrapper ? wrapper.classList.contains('ant-tree-node-selected') : false,
      toolbarPath: toolbar ? toolbar.dataset.path || null : null,
      revealLines: document.querySelectorAll('.ide-reveal-line').length,
    };
  };
  let last = null, stable = 0;
  const t0 = Date.now();
  const trace = [];
  while (Date.now() - t0 < 3000) {  // 外层 3s 上限（settle 1s + monaco/editor 异步余量）
    await new Promise(r => setTimeout(r, 100));
    const v = read();
    trace.push({ t: Date.now() - t0, ...v });
    if (last && JSON.stringify(v) === JSON.stringify(last) && v.nodePresent) {
      stable++;
      if (stable >= 2) return { settled: true, ...v, traceN: trace.length, traceTail: trace.slice(-6) };
    } else {
      stable = 0;
    }
    last = v;
  }
  return { settled: false, ...read(), traceN: trace.length, traceTail: trace.slice(-6) };
})()
"""

JS_CLICK_BANNER_RETRY = r"""
(() => {
  const banner = document.querySelector('[data-testid="history-unavailable-banner"]');
  if (!banner) return { clicked: false, reason: 'no-banner' };
  const btn = banner.querySelector('button');
  if (!btn) return { clicked: false, reason: 'no-button' };
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_REACTIVATE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let store = null;"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return true; })()"
)


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def main():
    result = {"probe": "e21_mdlt_main", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    async with Cdp() as cdp:
        # ---- S0 基线 ----
        await asyncio.sleep(1)
        s0 = await cdp.eval(JS_SNAPSHOT)
        stamp("S0_baseline", s0)

        # 核已起——若历史 banner 在场，点重试重拉历史（chip 依赖）
        if s0.get("historyBanner"):
            r = await cdp.eval(JS_CLICK_BANNER_RETRY)
            stamp("S0_banner_retry", r)
            await asyncio.sleep(6)
            s0b = await cdp.eval(JS_SNAPSHOT)
            stamp("S0_after_retry", s0b)

        # idePanelStore 直读尝试（双源）
        gs = await cdp.eval(JS_GET_SNAPSHOT_TRY)
        stamp("S0_getSnapshot", gs)

        tree0 = await cdp.eval(JS_TREE_STATE)
        stamp("S0_tree_paths", {"count": len(tree0), "sample": tree0[:60]})

        # ---- 搜索路（深文件 P_deep）：e21_mdlt_case.md 特征串 ----
        await cdp.eval("window.__E21_QUERY = '器械脚本备稿'")
        sr = await cdp.eval(JS_SEARCH_INPUT, timeout=30)
        stamp("C_search", sr)
        hits_dom = await cdp.eval(JS_SEARCH_HITS_FULL)
        stamp("C_search_hits_dom", hits_dom)
        # 找深路径 hit：ResultItem 无完整 path——点击前先看 hits 文本
        # 搜索结果第一 hit 通常按文件序；深文件确认法：点击后观察 toolbar/树（target path 会呈现）
        await cdp.eval("window.__E21_HIT_INDEX = 0")
        ch = await cdp.eval(JS_CLICK_SEARCH_HIT)
        stamp("C_click_hit0", ch)
        # settle 观察（目标未知——先读 toolbar 得到 reveal 目标）
        await asyncio.sleep(1.2)
        snap1 = await cdp.eval(JS_SNAPSHOT)
        stamp("C_after_hit0", snap1)

        deep_target = snap1.get("toolbarPath")
        if deep_target:
            await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(deep_target)}")
            obs = await cdp.eval(JS_SETTLE_OBSERVE)
            stamp("C_settle_deep", obs)
            tree1 = await cdp.eval(JS_TREE_STATE)
            # J7 侧证：reveal 后新增的树路径（逐级补载的目录）
            new_paths = [p for p in tree1 if p not in tree0]
            stamp("C_tree_diff", {"new_count": len(new_paths), "new_paths": new_paths[:30], "target": deep_target})
            selq = await cdp.eval("window.__E21_PATHS = " + json.dumps([deep_target]) + "; " + JS_TREE_SELECTED)
            stamp("C_selected_state", selq)

        # ---- 判据②（J5/J6）：树点击 P_other → 再点同一 hit（P_open 已打开）----
        # P_other 选择：当前树已渲染的、与 deep_target 不同的文件节点
        p_other = None
        tree_now = await cdp.eval(JS_TREE_STATE)
        for p in tree_now:
            if p != deep_target and "." in p.split("/")[-1] and not p.endswith("/"):
                p_other = p
                break
        stamp("D_pick_p_other", {"p_other": p_other, "deep_target": deep_target})
        if p_other:
            await cdp.eval(f"window.__E21_TREE_TARGET = {json.dumps(p_other)}")
            tc = await cdp.eval(JS_CLICK_TREE_NODE)
            stamp("D_click_tree_other", tc)
            await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(p_other)}")
            obs2 = await cdp.eval(JS_SETTLE_OBSERVE)
            stamp("D_after_tree_other", obs2)  # 期望 toolbarPath = p_other

            # 再点同一搜索 hit（P_open = deep_target 已在 files）
            ch2 = await cdp.eval(JS_CLICK_SEARCH_HIT)
            stamp("D_click_hit_again", ch2)
            await cdp.eval(f"window.__E21_OBSERVE_PATH = {json.dumps(deep_target)}")
            obs3 = await cdp.eval(JS_SETTLE_OBSERVE)
            stamp("D_after_reveal_again", obs3)  # 期望 toolbarPath = deep_target（切回）+ selected
            # J6 双向：P_open 选中、P_other 不选中
            selq2 = await cdp.eval("window.__E21_PATHS = " + json.dumps([deep_target, p_other]) + "; " + JS_TREE_SELECTED)
            stamp("D_selected_bidir", selq2)

        # ---- S3 空注入对照（J8）----
        s3a = await cdp.eval(JS_SNAPSHOT)
        await asyncio.sleep(1.5)
        s3b = await cdp.eval(JS_SNAPSHOT)
        stamp("S3_null_control", {"a": s3a, "b": s3b,
                                 "equal": json.dumps(s3a, sort_keys=True) == json.dumps(s3b, sort_keys=True)})

    result["samples"] = samples
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    # GBK 安全摘要
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("panelPresent", "toolbarPath", "treePathCount", "revealLineCount",
                                       "historyBanner", "chipCount", "nodePresent", "nodeSelected",
                                       "settled", "clicked", "ok", "settled_ok", "hitCount", "p_other", "deep_target", "equal", "reason", "new_count") if k in d}
        print(f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:300]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
