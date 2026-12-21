# -*- coding: utf-8 -*-
"""f13 T9-J.4 · E21/OB-28① 修复后 MDLT 复跑（修正器械）。

判据面（ledger/33 §五·补 E21）：
  ①树展开+高亮：LEG-G(depth1)/LEG-A(depth4)/LEG-B(depth6) 全部 treePresent+selected（修复前 A/B 红）
  ②已打开文件再 reveal 切 active：树点击 P_OTHER → toolbar=P_OTHER → 再点 deep hit → 切回 P_DEEP
  ③activeFile 单一真相源：selectedKeys 随 activeFile 派生（fiber 直证 + 双向选中态）
  OB-28② 回收：unwatchRoots(no-op 目录) 返回 watching 清单——不含 reveal 链目录、含 roots
  I7：空注入对照 + reveal 生效门 + 器械活性（LEG-G）
世界线：Page.reload 后（dist d9405a0d 生效）、fresh 首载。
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
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9j4_e21_green.json")
AGENT = "agent_1786455138768_4d2dad0c"
SESSION = "session_1790503620787_8qldaqeev"
P_SHALLOW = "d:/eureka_agent/STARTUP.md"
P_OTHER = "d:/eureka_agent/current-note.md"
P_L4 = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/REPORT.md"
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
Q_SHALLOW = "Eureka Agent 启动与重启指南"
Q_L4 = "6a-5 asar 投毒族"
Q_DEEP = "live-v2-0-1789162321726"
NOOP_DIR = "d:/eureka_agent/.__t9j4_noop_unwatch_probe__"

LOGS = [
    Path(os.environ["APPDATA"]) / "cherrystudioDev" / "logs" / "app.2026-09-29.log",
    Path(r"d:\eureka_agent\test_reports\start_dev_latest.log"),
]

samples = []


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})
    keep = {k: data.get(k) for k in ("ok", "clicked", "settled", "treePresent", "treeSelected",
                                     "toolbarPath", "hits", "revealLines", "revealFired", "watching") if isinstance(data, dict) and k in data}
    print(f"[{phase}] {json.dumps(keep, ensure_ascii=False)[:240]}", flush=True)


def watcher_lines():
    for log in LOGS:
        try:
            txt = log.read_text(encoding="utf-8", errors="replace")
            lines = [ln.strip()[-160:] for ln in txt.splitlines() if "root watcher started" in ln]
            return {"src": str(log), "n": len(lines), "tail": lines[-6:]}
        except OSError:
            continue
    return {"src": None, "n": -1, "tail": []}


def get_page_ws():
    for t in requests.get(f"{CDP}/json/list", timeout=5).json():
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

JS_ACTIVATE_ROOT = r"""
(() => {
  const el = document.querySelector('[data-testid="ide-panel-tree-root"][data-root="d:/eureka_agent"]');
  if (!el) return { clicked: false };
  el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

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
  const rootEl = document.getElementById('root');
  const fk = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  let antd = null;
  if (fk) {
    const seen = new Set(); const stack = [rootEl[fk]];
    const findIn = (nodes, suffix) => {
      for (const n of nodes) {
        if (String(n.key || '').endsWith(suffix)) return true;
        if (n.children && n.children.length && findIn(n.children, suffix)) return true;
      }
      return false;
    };
    while (stack.length && seen.size < 60000) {
      const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);
      const p = f.memoizedProps;
      if (p && typeof p === 'object' && 'selectedKeys' in p && 'treeData' in p && p.expandedKeys !== undefined
          && Array.isArray(p.treeData) && p.treeData.some(n => String(n.key || '') === 'root::d:/eureka_agent')) {
        antd = {
          selectedKeys: p.selectedKeys,
          expandedN: p.expandedKeys.length,
          f7InExpanded: p.expandedKeys.filter(k => String(k).includes('f7_stress')).length,
          dataGreenLive: findIn(p.treeData, 'green_live_0.txt'),
          dataReport: findIn(p.treeData, '/asar/REPORT.md'),
          dataStartup: findIn(p.treeData, 'STARTUP.md'),
        };
        break;
      }
      if (f.child) stack.push(f.child);
      if (f.sibling) stack.push(f.sibling);
    }
  }
  return {
    ts: Date.now(), toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    revealLines: document.querySelectorAll('.ide-reveal-line').length,
    treePathCount: paths.length,
    sel_shallow: sel(%s), sel_other: sel(%s), sel_l4: sel(%s), sel_deep: sel(%s),
    antd,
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
    if (match.length > 0) return { ok: true, hits: hits.length, matchN: match.length };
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

JS_CLICK_TREE_NODE = r"""
(() => {
  const path = %s;
  const tree = document.querySelector('[data-testid="ide-panel-tree"]');
  const n = tree ? tree.querySelector('[data-path="' + path + '"]') : null;
  if (!n) return { clicked: false };
  const w = n.closest('.ant-tree-node-content-wrapper');
  (w || n).dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

# OB-28② 回收对账：unwatchRoots(不存在目录) = 幂等 no-op，返回值 watching = 当前主进程监听面全量清单
JS_WATCHING_LIST = r"""
(async () => {
  try {
    const r = await window.api.idePanel.unwatchRoots([%s]);
    return { ok: true, watching: r.watching || r };
  } catch (e) { return { ok: false, err: String(e) }; }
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

    async def eval(self, expr, timeout=120):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                       "params": {"expression": expr, "awaitPromise": True, "returnByValue": True, "timeout": timeout * 1000}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout + 15))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {}).get("result", {}).get("value")

    async def reload(self):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": "Page.reload"}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), 60))
            if msg.get("id") == mid:
                return


async def leg(cdp, tag, query, fname, target):
    sr = await cdp.eval(JS_SEARCH % (json.dumps(query), json.dumps(fname)), timeout=40)
    stamp(f"{tag}_search", sr)
    if not sr.get("ok"):
        return None, None, None
    w0 = watcher_lines()
    ch = await cdp.eval(JS_CLICK_BY_NAME % json.dumps(fname))
    stamp(f"{tag}_click", ch)
    st = await cdp.eval(JS_SETTLE % json.dumps(target), timeout=40)
    stamp(f"{tag}_settle", st)
    cen = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_OTHER, P_L4, P_DEEP)))
    stamp(f"{tag}_census", cen)
    w1 = watcher_lines()
    return st, cen, (w1.get("n", -1) - w0.get("n", -1) if w0.get("n", -1) >= 0 and w1.get("n", -1) >= 0 else None)


async def main():
    result = {"probe": "t9j4_e21_green", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "p_shallow": P_SHALLOW, "p_other": P_OTHER, "p_l4": P_L4, "p_deep": P_DEEP}
    w_pre = watcher_lines()
    stamp("W_pre", w_pre)

    async with Cdp() as cdp:
        # ---- ENV（fresh boot 页即新 dist——无需 reload）----
        await cdp.eval("location.hash = '#/agents'; 1")
        await asyncio.sleep(2)
        ker = await cdp.eval("window.api.kernel.ensureReady().then(r => 'ok').catch(e => 'ERR:' + e)", timeout=100)
        stamp("ENV_kernel", {"ensureReady": str(ker)[:80]})
        stamp("ENV_activate", await cdp.eval(JS_ACTIVATE))
        await asyncio.sleep(3)
        stamp("ENV_toggle", await cdp.eval(JS_TOGGLE))
        cen = None
        for _ in range(30):
            await asyncio.sleep(1)
            cen = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_OTHER, P_L4, P_DEEP)))
            if cen.get("treePathCount", 0) > 0:
                break
        # 树就绪后再激活 activeRoot（重试——root 标题须在树容器内可点）
        ar = None
        for _ in range(10):
            ar = await cdp.eval(JS_ACTIVATE_ROOT)
            if ar.get("clicked"):
                break
            await asyncio.sleep(1)
        stamp("ENV_activate_root", ar)
        # canary 搜索重试（reload 后 activeRoot→IdeSearchBar root prop 传播瞬态防线）
        canary = None
        for i in range(4):
            canary = await cdp.eval(JS_SEARCH % (json.dumps(Q_SHALLOW), json.dumps("STARTUP.md")), timeout=40)
            if canary.get("ok"):
                break
            await cdp.eval(JS_ACTIVATE_ROOT)
            await asyncio.sleep(1.5)
        stamp("ENV_canary_search", canary)
        # 清场：回收红侧轮（改前世界线）遗留的 reveal 链泄漏 watcher——经生产 unwatchRoots 通道
        wl0 = await cdp.eval(JS_WATCHING_LIST % json.dumps(NOOP_DIR), timeout=30)
        stamp("W_prewatch", wl0)
        leaked = []
        if isinstance(wl0, dict) and wl0.get("ok"):
            leaked = [w for w in (wl0.get("watching") or [])
                      if isinstance(w, str) and w.startswith("d:/eureka_agent/") and w not in ("d:/eureka_agent",)]
        if leaked:
            cl = await cdp.eval(
                "(async()=>{try{const r=await window.api.idePanel.unwatchRoots(" + json.dumps(leaked) + ");"
                "return {ok:true, watching:r.watching||r};}catch(e){return {ok:false,err:String(e)};}})()", timeout=30)
            stamp("W_preclean", cl)
        await asyncio.sleep(0.5)
        stamp("S0_census", cen)
        if not (cen and cen.get("treePathCount", 0) > 0):
            OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
            print("INSTRUMENT FAIL: 树首载未就绪", flush=True)
            return

        # ---- 判据① 三腿 ----
        stG, cenG, wdG = await leg(cdp, "LEGG", Q_SHALLOW, "STARTUP.md", P_SHALLOW)
        stA, cenA, wdA = await leg(cdp, "LEGA", Q_L4, "REPORT.md", P_L4)
        stB, cenB, wdB = await leg(cdp, "LEGB", Q_DEEP, "green_live_0.txt", P_DEEP)

        # ---- OB-28② 回收对账：reveal 后 watching 清单 ----
        try:
            wl = await cdp.eval(JS_WATCHING_LIST % json.dumps(NOOP_DIR), timeout=30)
        except Exception as e:  # noqa: BLE001
            wl = {"ok": False, "err": f"probe-timeout: {e}"}
        stamp("W_recycle_probe", wl)

        # ---- 判据②：树点击 P_OTHER → 再点 deep hit → 切回 ----
        tc = await cdp.eval(JS_CLICK_TREE_NODE % json.dumps(P_OTHER))
        stamp("J5_click_tree_other", tc)
        await asyncio.sleep(1.5)
        cenO = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_OTHER, P_L4, P_DEEP)))
        stamp("J5_after_tree_other", cenO)
        ch2 = await cdp.eval(JS_CLICK_BY_NAME % json.dumps("green_live_0.txt"))
        stamp("J5_click_deep_again", ch2)
        stR = await cdp.eval(JS_SETTLE % json.dumps(P_DEEP), timeout=40)
        stamp("J5_settle_switchback", stR)
        cenR = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_OTHER, P_L4, P_DEEP)))
        stamp("J5_final_census", cenR)
        try:
            wl2 = await cdp.eval(JS_WATCHING_LIST % json.dumps(NOOP_DIR), timeout=30)
        except Exception as e:  # noqa: BLE001
            wl2 = {"ok": False, "err": f"probe-timeout: {e}"}
        stamp("W_recycle_probe2", wl2)

        # ---- I7 空注入对照 ----
        a = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_OTHER, P_L4, P_DEEP)))
        await asyncio.sleep(1.5)
        b = await cdp.eval(JS_CENSUS % tuple(json.dumps(x) for x in (P_SHALLOW, P_OTHER, P_L4, P_DEEP)))
        a.pop("ts", None); b.pop("ts", None)
        stamp("S3_null", {"equal": json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)})

        verdict = {
            "J1_legG": {"revealFired": stG and stG.get("toolbarPath") == P_SHALLOW, "treePresent": stG and stG.get("treePresent"), "treeSelected": stG and stG.get("treeSelected")},
            "J1_legA_depth4": {"revealFired": stA and stA.get("toolbarPath") == P_L4, "treePresent": stA and stA.get("treePresent"), "treeSelected": stA and stA.get("treeSelected"), "inData": cenA and cenA.get("antd", {}).get("dataReport")},
            "J1_legB_depth6": {"revealFired": stB and stB.get("toolbarPath") == P_DEEP, "treePresent": stB and stB.get("treePresent"), "treeSelected": stB and stB.get("treeSelected"), "inData": cenB and cenB.get("antd", {}).get("dataGreenLive"), "revealLines": stB and stB.get("revealLines")},
            "J5_switchback": {"otherToolbar": cenO and cenO.get("toolbarPath") == P_OTHER, "backToolbar": stR and stR.get("toolbarPath") == P_DEEP, "backSelected": stR and stR.get("treeSelected")},
            "J6_single_source": {"otherSelectedWhenActive": cenO and cenO.get("sel_other", {}).get("selected"),
                                  "deepSelectedAfterBack": cenR and cenR.get("sel_deep", {}).get("selected"),
                                  "otherUnselectedAfterBack": cenR and not cenR.get("sel_other", {}).get("selected")},
            "OB28_recycle": {"watching_after_reveal": wl.get("watching") if isinstance(wl, dict) else None,
                              "chainDirsAbsent": (lambda w: bool(w) and not any(("/trees" in str(x)) or ("/poison" in str(x)) or ("/normal" in str(x)) for x in (w or [])))(wl.get("watching") if isinstance(wl, dict) else None),
                              "rootsPresent": (lambda w: bool(w) and any(str(x).endswith("eureka_agent") for x in (w or [])))(wl.get("watching") if isinstance(wl, dict) else None)},
            "watcher_delta": {"LEGG": wdG, "LEGA": wdA, "LEGB": wdB},
        }
        stamp("VERDICT", verdict)

    result["watcher_pre"] = w_pre
    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved:", OUT, flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
