# -*- coding: utf-8 -*-
"""f13 T9-J.4 · E21/OB-28① 先红取证（修正器械版）。

背景（OB-28① 重诊断）：v2-v4 旧探针 raw [data-path] 选择器二义性（ide-panel-editor-toolbar
亦投影 data-path=activeFile，文档序先命中）→ v4 的 J1「deep_in_tree=true/nodePresent=true」
疑似 toolbar 假象而非树节点；v5/v6b 修正 scope 后树节点恒缺席。「回缩」假设 vs 「从未进场」
假设的分判决据（popper-sword-coding 手法 #7 变因对照 + #5 契约观测）：
  - LEG-G 浅层（depth1）reveal → 树节点应在场（基线绿——器械活性证明）
  - LEG-A depth4（asar/REPORT.md，首载截断边界）→ 「从未进场」预测：缺席（红）
  - LEG-B depth6（green_live_0.txt）→ 「从未进场」预测：缺席（红）+ expandedKeys/selectedKeys
    到位而 treeData 深链缺（OB-28① 登记形态复现）
  - ARTIFACT 腿：unscoped（v2-v4 同款）vs tree-scoped 同窗对照 → v4 假象复现证明
  - I7：空注入对照 + reveal 生效门（toolbar 必须切到目标，未切=器械失败不判红）
  - watcher 面：主进程日志 'ide-panel root watcher started' 逐腿增量（OB-28② 因果）
"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9j4_e21_red.json")
AGENT = "agent_1786455138768_4d2dad0c"
SESSION = "session_1790503620787_8qldaqeev"
P_SHALLOW = "d:/eureka_agent/STARTUP.md"
P_L4 = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/REPORT.md"
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
Q_SHALLOW = "Eureka Agent 启动与重启指南"
Q_L4 = "6a-5 asar 投毒族"
Q_DEEP = "live-v2-0-1789162321726"

LOGS = [
    Path(os.environ["APPDATA"]) / "cherrystudioDev" / "logs" / "app.2026-09-29.log",
    Path(r"d:\eureka_agent\test_reports\start_dev_latest.log"),
]

samples = []


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})
    keep = {k: data.get(k) for k in ("ok", "clicked", "settled", "treePresent", "treeSelected",
                                     "toolbarPath", "hits", "n", "idx", "reason", "unscopedPresent",
                                     "inData", "revealFired") if isinstance(data, dict) and k in data}
    print(f"[{phase}] {json.dumps(keep, ensure_ascii=False)[:260]}", flush=True)


def watcher_lines():
    """主进程 'ide-panel root watcher started' 行快照（源：winston 文件，回退 dev 镜像日志）。"""
    for log in LOGS:
        try:
            txt = log.read_text(encoding="utf-8", errors="replace")
            lines = [ln.strip()[-160:] for ln in txt.splitlines() if "root watcher started" in ln]
            return {"src": str(log), "n": len(lines), "tail": lines[-6:]}
        except OSError:
            continue
    return {"src": None, "n": -1, "tail": []}


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


FIBER_STORE = r"""
(() => {
  const rootEl = document.getElementById('root');
  if (!rootEl) return null;
  const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!key) return null;
  const seen = new Set(); const stack = [rootEl[key]];
  while (stack.length && seen.size < 40000) {
    const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);
    const v = f.memoizedProps && f.memoizedProps.value;
    if (v && typeof v === 'object') {
      const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null);
      if (s) return s;
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  return null;
})()
"""

JS_ACTIVATE = (
    "(() => { const store = " + FIBER_STORE + "; if (!store) return { ok: false, step: 'no-store' };"
    f" store.dispatch({{type:'runtime/setActiveAgentId', payload:'{AGENT}'}});"
    f" store.dispatch({{type:'runtime/setActiveSessionIdAction', payload:{{agentId:'{AGENT}', sessionId:'{SESSION}'}}}});"
    f" return {{ ok: store.getState().runtime.chat.activeSessionIdMap['{AGENT}'] === '{SESSION}' }}; }})()"
)

JS_TOGGLE = r"""
(() => {
  const btn = document.querySelector('[data-testid="ide-panel-toggle"]');
  if (!btn) return { clicked: false, reason: 'no-toggle' };
  if (!document.querySelector('[data-testid="ide-panel"]')) btn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, panelNow: !!document.querySelector('[data-testid="ide-panel"]') };
})()
"""

# activeRoot 激活（IdeSearchBar disabled={!root}——面板初开未点 root 标题时搜索被禁用）
JS_ACTIVATE_ROOT = r"""
(() => {
  const el = document.querySelector('[data-testid="ide-panel-tree-root"][data-root="d:/eureka_agent"]');
  if (!el) return { clicked: false };
  el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

# 器械核心：树容器 scope + 双史读数（unscoped = v2-v4 旧法）+ fiber 数据普查
JS_CENSUS = r"""
(() => {
  const tree = document.querySelector('[data-testid="ide-panel-tree"]');
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  const paths = tree ? [...tree.querySelectorAll('[data-path]')].map(e => e.dataset.path) : [];
  const sel = (path) => {
    if (!tree) return { present: false, selected: false, reason: 'no-tree-container' };
    const node = tree.querySelector('[data-path="' + path + '"]');
    if (!node) return { present: false, selected: false };
    const w = node.closest('.ant-tree-node-content-wrapper');
    return { present: true, selected: w ? w.classList.contains('ant-tree-node-selected') : false };
  };
  // 双史读数：unscoped = v2-v4 旧器械（toolbar data-path 污染源）
  const unscoped = (path) => !!document.querySelector('[data-testid="ide-panel"] [data-path="' + path + '"]');
  // fiber：antd Tree props（treeData/expandedKeys/selectedKeys——按 root::d:/eureka_agent 过滤防命中他树）
  const rootEl = document.getElementById('root');
  const fk = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  let antd = null, ideTree = null;
  if (fk) {
    const seen = new Set(); const stack = [rootEl[fk]];
    const findIn = (nodes, suffix) => {
      for (const n of nodes) {
        if (String(n.key || '').endsWith(suffix)) return true;
        if (n.children && n.children.length && findIn(n.children, suffix)) return true;
      }
      return false;
    };
    const findNode = (nodes, suffix) => {
      for (const n of nodes) {
        if (String(n.key || '').endsWith(suffix)) return n;
        if (n.children && n.children.length) { const r = findNode(n.children, suffix); if (r) return r; }
      }
      return null;
    };
    while (stack.length && seen.size < 60000) {
      const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);
      const p = f.memoizedProps;
      if (p && typeof p === 'object') {
        if (!ideTree && 'selectedFile' in p && 'reveal' in p && 'roots' in p)
          ideTree = { roots: p.roots, selectedFile: p.selectedFile, reveal: p.reveal ? { path: p.reveal.path, nonce: p.reveal.nonce } : null };
        if (!antd && 'selectedKeys' in p && 'treeData' in p && p.expandedKeys !== undefined
            && Array.isArray(p.treeData) && p.treeData.some(n => String(n.key || '') === 'root::d:/eureka_agent')) {
          const data = p.treeData;
          const asar = findNode(data, '/f7_stress_20260912/asar');
          const f7 = findNode(data, '/f7_stress_20260912');
          antd = {
            selectedKeys: p.selectedKeys,
            expandedN: p.expandedKeys.length,
            f7InExpanded: p.expandedKeys.filter(k => String(k).includes('f7_stress')).length,
            asarInExpanded: p.expandedKeys.some(k => String(k).endsWith('/asar')),
            dataGreenLive: findIn(data, 'green_live_0.txt'),
            dataReport: findIn(data, '/asar/REPORT.md'),
            dataStartup: findIn(data, 'STARTUP.md'),
            f7ChN: f7 && f7.children ? f7.children.length : -1,
            asarChN: asar && asar.children ? asar.children.length : -1,
            asarFound: !!asar,
          };
        }
      }
      if (ideTree && antd) break;
      if (f.child) stack.push(f.child);
      if (f.sibling) stack.push(f.sibling);
    }
  }
  return {
    ts: Date.now(),
    panelPresent: !!document.querySelector('[data-testid="ide-panel"]'),
    treeContainer: !!tree,
    rootEl: !!document.querySelector('[data-testid="ide-panel-tree-root"]'),
    toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    treePathCount: paths.length,
    sel_shallow: sel(%s), sel_l4: sel(%s), sel_deep: sel(%s),
    unscoped_deep: unscoped(%s), unscoped_l4: unscoped(%s),
    antd, ideTree,
  };
})()
"""

JS_SEARCH = r"""
(async () => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, reason: 'no-input' };
  const q = %s;
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, q);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const t0 = Date.now();
  while (Date.now() - t0 < 12000) {
    await new Promise(r => setTimeout(r, 400));
    const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
    const match = hits.filter(h => (h.textContent || '').startsWith(%s));
    if (match.length > 0) return { ok: true, hits: hits.length, matchN: match.length, firstTexts: hits.slice(0, 4).map(h => (h.textContent || '').slice(0, 46)) };
  }
  return { ok: false, reason: 'no-matching-hit-in-12s', hits: document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length };
})()
"""

JS_CLICK_BY_NAME = r"""
(() => {
  const name = %s;
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
  const match = hits.filter(h => (h.textContent || '').startsWith(name));
  if (!match.length) return { clicked: false, n: hits.length, reason: 'name-not-first-text' };
  match[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, n: hits.length, idx: hits.indexOf(match[0]) };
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
    return {
      treePresent: !!node,
      treeSelected: w ? w.classList.contains('ant-tree-node-selected') : false,
      toolbarPath: toolbar ? toolbar.dataset.path || null : null,
      revealLines: document.querySelectorAll('.ide-reveal-line').length,
    };
  };
  let last = null, stable = 0; const t0 = Date.now(); const trace = [];
  while (Date.now() - t0 < 6000) {
    await new Promise(r => setTimeout(r, 150));
    const v = read(); trace.push({ t: Date.now() - t0, ...v });
    if (last && JSON.stringify(v) === JSON.stringify(last) && v.treePresent) { stable++; if (stable >= 2) return { settled: true, ...v, traceTail: trace.slice(-4) }; }
    else stable = 0;
    last = v;
  }
  return { settled: false, ...read(), traceN: trace.length, traceTail: trace.slice(-5) };
})()
"""


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=120):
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
        res = await self.call("Runtime.evaluate", {"expression": expr, "awaitPromise": True,
                                                   "returnByValue": True, "timeout": timeout * 1000},
                              timeout=timeout + 15)
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
        return res.get("result", {}).get("value")


async def leg(cdp, tag, query, fname, target):
    """一条 reveal 腿：搜索 → 点 hit → settle → census。返回 (settle, census, wDelta)。"""
    sr = await cdp.eval(JS_SEARCH % (json.dumps(query), json.dumps(fname)), timeout=40)
    stamp(f"{tag}_search", sr)
    if not sr.get("ok"):
        return None, None, None
    w0 = watcher_lines()
    ch = await cdp.eval(JS_CLICK_BY_NAME % json.dumps(fname))
    stamp(f"{tag}_click", ch)
    st = await cdp.eval(JS_SETTLE % json.dumps(target), timeout=40)
    stamp(f"{tag}_settle", st)
    cen = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in
                       (P_SHALLOW, P_L4, P_DEEP, P_DEEP, P_L4)))
    stamp(f"{tag}_census", cen)
    w1 = watcher_lines()
    return st, cen, (w1.get("n", -1) - w0.get("n", -1) if w0.get("n", -1) >= 0 and w1.get("n", -1) >= 0 else None)


async def main():
    result = {"probe": "t9j4_e21_red", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "p_shallow": P_SHALLOW, "p_l4": P_L4, "p_deep": P_DEEP}
    w_pre = watcher_lines()
    stamp("W_pre", w_pre)

    async with Cdp() as cdp:
        # ---- ENV ----
        await cdp.eval("location.hash = '#/agents'; 1")
        await asyncio.sleep(2)
        ker = await cdp.eval("window.api.kernel.ensureReady().then(r => 'ok:' + JSON.stringify(r)).catch(e => 'ERR:' + e)", timeout=100)
        stamp("ENV_kernel", {"ensureReady": str(ker)[:120]})
        act = await cdp.eval(JS_ACTIVATE)
        stamp("ENV_activate", act)
        await asyncio.sleep(3)
        tg = await cdp.eval(JS_TOGGLE)
        stamp("ENV_toggle", tg)
        ar = await cdp.eval(JS_ACTIVATE_ROOT)
        stamp("ENV_activate_root", ar)
        # 树首载等待（treePathCount>0 且稳定）
        cen = None
        for _ in range(30):
            await asyncio.sleep(1)
            cen = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_L4, P_DEEP, P_DEEP, P_L4)))
            if cen.get("treeContainer") and cen.get("treePathCount", 0) > 0:
                break
        stamp("S0_census", cen)
        if not (cen and cen.get("treeContainer") and cen.get("treePathCount", 0) > 0):
            OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
            print("INSTRUMENT FAIL: 树容器/首载未就绪", flush=True)
            return

        # ---- LEG-G 浅层基线（期望绿）----
        stG, cenG, wdG = await leg(cdp, "LEGG", Q_SHALLOW, "STARTUP.md", P_SHALLOW)

        # ---- LEG-A depth4（期望红：从未进场）----
        stA, cenA, wdA = await leg(cdp, "LEGA", Q_L4, "REPORT.md", P_L4)

        # ---- LEG-B depth6（期望红：OB-28① 形态）----
        stB, cenB, wdB = await leg(cdp, "LEGB", Q_DEEP, "green_live_0.txt", P_DEEP)

        # ---- I7 空注入对照 ----
        a = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_L4, P_DEEP, P_DEEP, P_L4)))
        await asyncio.sleep(1.5)
        b = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_L4, P_DEEP, P_DEEP, P_L4)))
        a.pop("ts", None); b.pop("ts", None)
        stamp("S3_null", {"equal": json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)})

        # ---- 判定汇总（reveal 生效门内才算产品红）----
        verdict = {
            "LEGG_expect_green": {"revealFired": stG and stG.get("toolbarPath") == P_SHALLOW,
                                  "treePresent": stG and stG.get("treePresent"), "treeSelected": stG and stG.get("treeSelected")},
            "LEGA_expect_red": {"revealFired": stA and stA.get("toolbarPath") == P_L4,
                                "treePresent": stA and stA.get("treePresent"), "inData": cenA and cenA.get("antd", {}).get("dataReport")},
            "LEGB_expect_red": {"revealFired": stB and stB.get("toolbarPath") == P_DEEP,
                                "treePresent": stB and stB.get("treePresent"), "inData": cenB and cenB.get("antd", {}).get("dataGreenLive"),
                                "f7InExpanded": cenB and cenB.get("antd", {}).get("f7InExpanded"),
                                "selectedKeysHasDeep": cenB and (P_DEEP in (cenB.get("antd", {}) or {}).get("selectedKeys", []))},
            "ARTIFACT_v2v4_repro": {"unscopedPresent": cenB and cenB.get("unscoped_deep"), "treeScopedPresent": cenB and cenB.get("sel_deep", {}).get("present")},
            "watcher_delta": {"LEGG": wdG, "LEGA": wdA, "LEGB": wdB},
        }
        stamp("VERDICT", verdict)

    result["watcher_pre"] = w_pre
    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved:", OUT, flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
