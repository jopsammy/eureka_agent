# -*- coding: utf-8 -*-
"""OB-28 R3 补轮：深链数据在场（R2 终态）后的稳态 reveal 回归——nonce+1 后深链应保持不丢。只读采样。"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9ob28_r3.json")
SEARCH = "live-v2-0-1789162321726"
# W6-G1i (E06 fixture): same fast search root as the recon pass (leaf parent).
OB28_ROOT = os.environ.get(
    "OB28_ROOT",
    "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal")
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

DEEP_JS_LIST = ",".join(json.dumps(p) for p in (
    "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees",
    "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison",
    "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal",
    "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt",
))

SNAP = (
    "(() => {"
    " const tree = document.querySelector('[data-testid=\"ide-panel-tree\"]');"
    f" const DEEP=[{DEEP_JS_LIST}];"
    " const domDeep = DEEP.map(p => !!((tree||document.createElement('x')).querySelector('[data-path=\"'+p+'\"]')));"
    " const tb = document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]');"
    " return { domDeepAll: domDeep.every(Boolean), domDeepN: domDeep.filter(Boolean).length,"
    " pathsN: tree ? tree.querySelectorAll('[data-path]').length : 0,"
    " toolbarPath: tb ? tb.dataset.path || null : null }; })()"
)

FIBER = (
    "(() => {"
    " const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    f" const DEEP=[{DEEP_JS_LIST}];"
    " let ideTree=null, antdTree=null;"
    " const findKeys=(nodes,wanted)=>{const out=new Set();const st=[...(nodes||[])];"
    " while(st.length){const n=st.pop();if(!n)continue;if(wanted.includes(String(n.key)))out.add(String(n.key));"
    " if(n.children)st.push(...n.children);}return [...out];};"
    " while(stack.length&&seen.size<90000){const f=stack.pop();if(!f||seen.has(f))continue;seen.add(f);"
    " const p=f.memoizedProps;"
    " if(p&&typeof p==='object'){"
    "  if(!ideTree&&'selectedFile'in p&&'reveal'in p&&'roots'in p)"
    "   ideTree={nonce:p.reveal?p.reveal.nonce:null};"
    "  if(!antdTree&&'selectedKeys'in p&&'treeData'in p&&Array.isArray(p.treeData)&&p.expandedKeys!==undefined)"
    "   antdTree={expandedN:p.expandedKeys.length,selectedKeys:p.selectedKeys,"
    "    deepKeysInTreeData:findKeys(p.treeData,DEEP).length};}"
    "  if(f.child)stack.push(f.child);if(f.sibling)stack.push(f.sibling);}"
    " return {ideTree,antdTree};})()"
)


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    out = []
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
                    res = msg.get("result", {})
                    if res.get("exceptionDetails"):
                        raise RuntimeError(json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1200])
                    return res.get("result", {}).get("value")

        s0 = await ev(SNAP)
        f0 = await ev(FIBER, timeout=90)
        out.append({"phase": "S0", "data": {**s0, "fiber": f0}})
        print("[S0]", json.dumps({**s0, "fiber": f0}, ensure_ascii=False), flush=True)

        # W6-G1i: mount the fixture search root (idempotent) before searching.
        rootr = await ev(add_root_js(OB28_ROOT), timeout=30)
        out.append({"phase": "search_root", "data": rootr})
        print("[search_root]", json.dumps(rootr, ensure_ascii=False), flush=True)

        r1 = await ev(
            "(async () => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]'); i.focus();"
            " Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,'');"
            " i.dispatchEvent(new Event('input',{bubbles:true}));"
            " for (let k=0;k<12;k++){ await new Promise(r=>setTimeout(r,300));"
            " if(document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length===0) return {cleared:true}; }"
            " return {cleared:false}; })()", timeout=30)
        r2 = await ev(
            f"(async () => {{ const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]');"
            f" Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,{json.dumps(SEARCH)});"
            " i.dispatchEvent(new Event('input',{bubbles:true}));"
            " for (let k=0;k<120;k++){ await new Promise(r=>setTimeout(r,700));"
            " const n=document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length;"
            " if(n>0) return {hits:n,k}; } return {hits:0}; })()", timeout=110)
        r3 = await ev(
            "(async () => { const hits=[...document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]')];"
            " const idx=hits.findIndex(h=>((h.textContent||'').trim()).includes('green_live_0.txt'));"
            " if(idx===-1) return {clicked:false};"
            " hits[idx].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true, idx}; })()", timeout=15)
        out.append({"phase": "trigger", "data": {"clear": r1, "search": r2, "click": r3}})
        print("[trigger]", json.dumps({"clear": r1, "search": r2, "click": r3}), flush=True)

        t0 = time.time()
        while time.time() - t0 < 10:
            v = await ev(SNAP)
            row = {"t": round(time.time() - t0, 1), **v}
            out.append({"phase": "tick", "data": row})
            await asyncio.sleep(1.5)
        fs = await ev(SNAP)
        ff = await ev(FIBER, timeout=90)
        out.append({"phase": "final", "data": {**fs, "fiber": ff}})
        print("[final]", json.dumps({**fs, "fiber": ff}, ensure_ascii=False), flush=True)

    Path(OUT).write_text(json.dumps({"samples": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OUT={OUT}", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
