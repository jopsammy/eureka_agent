# -*- coding: utf-8 -*-
"""OB-28 勘察批主探针（popper-sword-coding 六步骨架 · 步骤②布探针/④受控注入）。

两面命题的动态验证：
  A（树数据回缩/不补）：稳定挂载世界线 reveal 后 treeData 深链在窗口内不补
    （预判机制：dirChildrenLoaded 把 depth 截断 children=[] 误判已加载 → 深级
    merge 空转）；卸载重挂世界线（editorMaximized 切换 → 树卸载重挂）mount
    effect 全链 listTree 可打通（v4 形态）——手法 #7 变因对照。
  B（非预期 watcher）：reveal 链 listTree(dir,1) → 主进程 watchRoot(dir) →
    日志新增 `root watcher started`（root=reveal 链目录，非 roots 成员）。

窗口常量标定：15s = v6b 实测 settle 6s 恒 false（底噪，f13_t9mdlt_e21_samples_v6b.json
step4 traceN=11 全 false）× 2.5 安全系数；fiber 采样 4 次（t≈0/5/10/15s，爬全树
fiber 开销秒级，粗粒度足够——数据面非闪烁窗口）；DOM 采样 1.5s 间隔。
只做受控 UI 操作（搜索点击/最大化切换）+ 只读采样；不动任何进程与源码。
产出：test_reports/f13_t9ob28_recon.json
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
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9ob28_recon.json")
DEVLOG = Path(r"d:\eureka_agent\test_reports\start_dev_stdout.log")
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
D_TREES = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees"
D_POISON = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison"
D_NORMAL = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal"
# W6-G1i (E06 fixture): the workspace root d:/eureka_agent has ~318K files and
# the renderer search has a 5s budget + --sort=path, so a sparse leaf under
# test_reports is never reached (hits=0). The fixture mounts the leaf's parent
# (…/normal) as an additional IDE root so search hits fast; reveal still resolves
# through the primary root and loads the full deep chain (the OB-28 target).
OB28_ROOT = os.environ.get("OB28_ROOT", D_NORMAL)
SEARCH = "live-v2-0-1789162321726"
WATCH_LINE = "root watcher started"

# W6-G1i: mount the fixture search root via the production add-root UI.
ADD_ROOT_JS = r"""
(async () => {
  const ROOT = __ROOT__;
  const sel = '[data-testid="ide-panel-tree-root"][data-root="' + ROOT + '"]';
  if (document.querySelector(sel)) return { ok: true, step: 'already', root: ROOT };
  const btn = document.querySelector('[data-testid="ide-panel-add-root"]');
  if (!btn) return { ok: false, step: 'no-add-button' };
  btn.click();
  let input = null;
  for (let k = 0; k < 25; k++) {
    await new Promise(r => setTimeout(r, 200));
    input = document.querySelector('[data-testid="ide-panel-add-root-input"]');
    if (input) break;
  }
  if (!input) return { ok: false, step: 'no-input' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, ROOT);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  input.dispatchEvent(new KeyboardEvent('keydown',
    { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
  for (let k = 0; k < 40; k++) {
    await new Promise(r => setTimeout(r, 250));
    if (document.querySelector(sel)) return { ok: true, step: 'added', root: ROOT };
  }
  const err = document.querySelector('[data-testid="ide-panel-add-root-error"]');
  return { ok: false, step: 'add-timeout', root: ROOT,
    err: err ? (err.textContent || '').slice(0, 120) : null };
})()"""


def add_root_js(root):
    return ADD_ROOT_JS.replace("__ROOT__", json.dumps(root))

samples = []
LOG_MARK = 0


def log_tail_new_lines():
    """日志增量（自锚点行数起的新行中含 watcher 行的）。"""
    try:
        text = DEVLOG.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return {"error": repr(e)}
    lines = text.splitlines()
    new = lines[LOG_MARK:] if LOG_MARK <= len(lines) else []
    hits = []
    buf = ""
    for ln in new:
        if WATCH_LINE in ln or (buf and ln.strip().startswith("root:")):
            buf = (buf + " | " if buf else "") + ln.strip()[:160]
            if ln.strip().startswith("root:"):
                hits.append(buf)
                buf = ""
        elif buf:
            hits.append(buf)
            buf = ""
    if buf:
        hits.append(buf)
    return {"new_lines": len(new), "watcher_lines": hits[-12:], "total_lines": len(lines)}


def snap_js():
    return (
        "(() => {"
        " const panel = document.querySelectorAll('[data-testid=\"ide-panel\"]').length;"
        " const tree = document.querySelector('[data-testid=\"ide-panel-tree\"]');"
        " const deepPaths = [" + ",".join(json.dumps(p) for p in (P_DEEP, D_TREES, D_POISON, D_NORMAL)) + "];"
        " const domDeep = {};"
        " for (const p of deepPaths) domDeep[p.split('/').pop()] = !!(tree && tree.querySelector('[data-path=\"'+p+'\"]'));"
        " const tb = document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]');"
        " const editor = document.querySelector('[data-testid=\"ide-panel-editor\"]');"
        " return { panelN: panel, treeN: document.querySelectorAll('[data-testid=\"ide-panel-tree\"]').length,"
        " domDeep, domPathsN: tree ? tree.querySelectorAll('[data-path]').length : 0,"
        " toolbarPath: tb ? tb.dataset.path || null : null,"
        " editorMaximized: editor ? editor.dataset.maximized : null }; })()"
    )


FIBER_JS = (
    "(() => {"
    " const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " const DEEP = [" + ",".join(json.dumps(p) for p in (P_DEEP, D_TREES, D_POISON, D_NORMAL)) + "];"
    " let ideTree = null, antdTree = null;"
    " const findKeys = (nodes, wanted) => {"
    "  const out = new Set(); const st = [...(nodes||[])];"
    "  while (st.length) { const n = st.pop(); if (!n) continue;"
    "   if (wanted.includes(String(n.key))) out.add(String(n.key));"
    "   if (n.children) st.push(...n.children); }"
    "  return [...out]; };"
    " while (stack.length && seen.size < 90000) {"
    "  const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const p = f.memoizedProps;"
    "  if (p && typeof p === 'object') {"
    "   if (!ideTree && 'selectedFile' in p && 'reveal' in p && 'roots' in p && Array.isArray(p.roots)) {"
    "    ideTree = { roots: p.roots, revealNonce: p.reveal ? p.reveal.nonce : null,"
    "     revealPath: p.reveal ? p.reveal.path : null, selectedFile: p.selectedFile }; }"
    "   if (!antdTree && 'selectedKeys' in p && 'treeData' in p && Array.isArray(p.treeData) && p.expandedKeys !== undefined) {"
    "    const flat = JSON.stringify(findKeys(p.treeData, DEEP));"
    "    antdTree = { topLevelN: p.treeData.length,"
    "     expandedN: p.expandedKeys.length,"
    "     expandedHasDeepChain: [" + ",".join(json.dumps(p) for p in (D_TREES, D_POISON, D_NORMAL)) + "].every(k => p.expandedKeys.includes(k)),"
    "     selectedKeys: p.selectedKeys, deepKeysInTreeData: flat }; }"
    "  }"
    "  if (f.child) stack.push(f.child);"
    "  if (f.sibling) stack.push(f.sibling);"
    " }"
    " return { ideTree, antdTree, fiberSeen: seen.size }; })()"
)


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    global LOG_MARK
    LOG_MARK = len(DEVLOG.read_text(encoding="utf-8", errors="replace").splitlines())

    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True,
                                                 "returnByValue": True, "timeout": timeout * 1000}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(f"CDP error: {msg['error']}")
                    res = msg.get("result", {})
                    if res.get("exceptionDetails"):
                        raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
                    return res.get("result", {}).get("value")

        def stamp(phase, data):
            samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})
            keep = json.dumps(data, ensure_ascii=False)
            print(f"[{phase}] {keep[:400]}", flush=True)

        # ---- S0 基线 ----
        s0 = await ev(snap_js())
        stamp("S0_env", s0)
        if s0.get("panelN", 0) == 0:
            await ev("document.querySelector('[data-testid=\"ide-panel-toggle\"]').click()")
            await asyncio.sleep(2.5)
            s0b = await ev(snap_js())
            stamp("S0_toggle_opened", s0b)
        # W6-G1i: mount the fixture search root (…/normal) so the sparse leaf is
        # reachable inside the renderer's 5s search budget.
        rootr = await ev(add_root_js(OB28_ROOT), timeout=30)
        stamp("S0_search_root", rootr)
        f0 = await ev(FIBER_JS, timeout=90)
        stamp("S0_fiber", f0)
        stamp("S0_log_anchor", {"log_mark_lines": LOG_MARK})

        async def do_reveal(tag, settle_s=15.0):
            """清空→搜索→精确点击 hit（与 v6b 同链路）。返回点击结果。"""
            r1 = await ev(
                "(async () => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]'); i.focus();"
                " Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,'');"
                " i.dispatchEvent(new Event('input',{bubbles:true}));"
                " for (let k=0;k<12;k++){ await new Promise(r=>setTimeout(r,300));"
                " if(document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length===0) return {cleared:true,k}; }"
                " return {cleared:false}; })()", timeout=30)
            r2 = await ev(
                "(async () => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]');"
                f" Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,{json.dumps(SEARCH)});"
                " i.dispatchEvent(new Event('input',{bubbles:true}));"
                " for (let k=0;k<80;k++){ await new Promise(r=>setTimeout(r,700));"
                " const n=document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length;"
                " if(n>0) return {hits:n,k}; } return {hits:0}; })()", timeout=75)
            r3 = await ev(
                "(async () => { const hits=[...document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]')];"
                " const texts=hits.map(h=>(h.textContent||'').trim());"
                " const idx=texts.findIndex(t=>t.includes('green_live_0.txt'));"
                " if(idx===-1) return {clicked:false, texts: texts.slice(0,6).map(t=>t.slice(0,40))};"
                " hits[idx].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
                " return {clicked:true, n:hits.length, idx}; })()", timeout=15)
            stamp(f"{tag}_trigger", {"clear": r1, "search": r2, "click": r3})
            return r3

        async def settle(tag, settle_s=15.0):
            """窗口内时序采样：DOM 面 1.5s × fiber 面 5s。"""
            trace = []
            t0 = time.time()
            fiber_at = [0.5, 5.0, 10.0, 14.0]
            while time.time() - t0 < settle_s:
                now = time.time() - t0
                v = await ev(snap_js())
                row = {"t": round(now, 2), **{k: v[k] for k in ("treeN", "domDeep", "domPathsN", "toolbarPath", "editorMaximized")}}
                while fiber_at and now >= fiber_at[0]:
                    fiber_at.pop(0)
                    try:
                        fib = await ev(FIBER_JS, timeout=90)
                        row["fiber"] = fib
                    except Exception as e:  # noqa: BLE001
                        row["fiberError"] = repr(e)[:200]
                trace.append(row)
                await asyncio.sleep(1.5)
            deep_dom = trace[-1].get("domDeep", {}) if trace else {}
            fib_last = next((r["fiber"] for r in reversed(trace) if "fiber" in r), None)
            stamp(f"{tag}_settle", {
                "domDeepFinal": deep_dom,
                "fiberLast": fib_last,
                "traceN": len(trace),
                "traceDomDeepTimeline": [
                    {"t": r["t"], "domDeep": r.get("domDeep"), "pathsN": r.get("domPathsN")} for r in trace
                ],
            })
            return fib_last

        # ---- R1 稳定挂载世界线 reveal（预判：expandedKeys 到位 + treeData 深链不补 = v6b 形态）----
        c1 = await do_reveal("R1")
        if not c1.get("clicked"):
            stamp("ABORT", {"reason": "R1 hit 未命中", "click": c1})
        else:
            await settle("R1", 15.0)
        stamp("R1_log_new", log_tail_new_lines())

        # ---- R2 卸载重挂（手法 #7 变因对照：editorMaximized 切换卸载树 → 还原重挂）----
        m1 = await ev(
            "(async () => { const b = document.querySelector('[data-testid=\"ide-panel-editor-maximize\"]');"
            " if (!b) return {clicked:false}; b.click(); await new Promise(r=>setTimeout(r,400));"
            " return {clicked:true, maximized: document.querySelector('[data-testid=\"ide-panel-editor\"]').dataset.maximized,"
            " treeN: document.querySelectorAll('[data-testid=\"ide-panel-tree\"]').length}; })()", timeout=15)
        stamp("R2_maximize", m1)
        m2 = await ev(
            "(async () => { const b = document.querySelector('[data-testid=\"ide-panel-editor-maximize\"]');"
            " b.click(); await new Promise(r=>setTimeout(r,300));"
            " return {maximized: document.querySelector('[data-testid=\"ide-panel-editor\"]').dataset.maximized,"
            " treeN: document.querySelectorAll('[data-testid=\"ide-panel-tree\"]').length}; })()", timeout=15)
        stamp("R2_restore", m2)
        # 重挂后 mount reveal effect（nonce 不变）行为观测
        await settle("R2", 15.0)
        stamp("R2_log_new", log_tail_new_lines())

        # ---- R3 重挂稳定后再 reveal（nonce+1，稳定世界线——判定不补是否持续）----
        c3 = await do_reveal("R3")
        if c3.get("clicked"):
            await settle("R3", 15.0)
        else:
            stamp("R3_skip", {"click": c3})
        stamp("R3_log_new", log_tail_new_lines())

        # ---- 终态 ----
        fs = await ev(snap_js())
        stamp("final_snap", fs)

    Path(OUT).write_text(json.dumps({"samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OUT={OUT}", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
