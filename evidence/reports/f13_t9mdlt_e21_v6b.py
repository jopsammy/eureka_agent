# -*- coding: utf-8 -*-
"""f13 E21 v6b：拆小步（清空→搜索→点击分三次 evaluate），防 Promise collected。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v6b.json")
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"
P_OTHER = "d:/eureka_agent/current-note.md"

samples = []


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def call(method, params=None, timeout=90):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(f"CDP error: {msg['error']}")
                    return msg.get("result", {})

        async def ev(expr, timeout=60):
            res = await call("Runtime.evaluate", {"expression": expr, "awaitPromise": True,
                                                  "returnByValue": True, "timeout": timeout * 1000}, timeout + 15)
            if res.get("exceptionDetails"):
                raise RuntimeError(json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
            return res.get("result", {}).get("value")

        def stamp(phase, data):
            samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})

        snap_js = (
            "(() => { const sel = (p) => { const tree = document.querySelector('[data-testid=\"ide-panel-tree\"]');"
            " if (!tree) return {present:false,selected:false,reason:'no-tree'};"
            " const n = tree.querySelector('[data-path=\"' + p + '\"]'); if (!n) return {present:false,selected:false};"
            " const w = n.closest('.ant-tree-node-content-wrapper');"
            " return {present:true, selected: w ? w.classList.contains('ant-tree-node-selected') : false}; };"
            " const tb = document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]');"
            " const tp = [...document.querySelectorAll('[data-testid=\"ide-panel-tree\"] [data-path]')].map(e => e.dataset.path);"
            " return { toolbarPath: tb ? tb.dataset.path || null : null,"
            " revealLines: document.querySelectorAll('.ide-reveal-line').length,"
            f" sel_deep: sel({json.dumps(P_DEEP)}), sel_other: sel({json.dumps(P_OTHER)}),"
            " treePaths: tp }; })()"
        )

        s0 = await ev(snap_js)
        stamp("S0", s0)

        # step1: 清空
        r1 = await ev(
            "(async () => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]'); i.focus();"
            " Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,'');"
            " i.dispatchEvent(new Event('input',{bubbles:true}));"
            " for (let k=0;k<12;k++){ await new Promise(r=>setTimeout(r,300));"
            " if(document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length===0) return {cleared:true,k}; }"
            " return {cleared:false}; })()"
        , timeout=30)
        stamp("step1_clear", r1)

        # step2: 新搜索
        r2 = await ev(
            "(async () => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]');"
            " Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,'live-v2-0-1789162321726');"
            " i.dispatchEvent(new Event('input',{bubbles:true}));"
            " for (let k=0;k<45;k++){ await new Promise(r=>setTimeout(r,400));"
            " const n=document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length;"
            " if(n>0) return {hits:n,k}; } return {hits:0}; })()"
        , timeout=40)
        stamp("step2_search", r2)

        # step3: 精确点击（startsWith）
        r3 = await ev(
            "(async () => { const hits=[...document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]')];"
            " const texts=hits.map(h=>(h.textContent||'').trim().slice(0,32));"
            " const idx=texts.findIndex(t=>t.startsWith('green_live_0.txt'));"
            " if(idx===-1) return {clicked:false, texts};"
            " hits[idx].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true, n:hits.length, idx}; })()"
        , timeout=15)
        stamp("step3_click", r3)

        # step4: settle（轮询在外层 python）
        last = None
        stable = 0
        settled = False
        final = None
        t0 = time.time()
        trace = []
        while time.time() - t0 < 6:
            await asyncio.sleep(0.15)
            v = await ev(
                "(() => { const tree = document.querySelector('[data-testid=\"ide-panel-tree\"]');"
                f" const n = tree ? tree.querySelector('[data-path={json.dumps(P_DEEP)}]') : null;"
                " const tb = document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]');"
                " const w = n ? n.closest('.ant-tree-node-content-wrapper') : null;"
                " return { treePresent: !!n, treeSelected: w ? w.classList.contains('ant-tree-node-selected') : false,"
                " toolbarPath: tb ? tb.dataset.path || null : null,"
                " revealLines: document.querySelectorAll('.ide-reveal-line').length }; })()"
            )
            trace.append({"t": round(time.time() - t0, 2), **v})
            key = json.dumps(v)
            if last == key and v.get("treePresent"):
                stable += 1
                if stable >= 2:
                    settled = True
                    final = v
                    break
            else:
                stable = 0
            last = key
            final = v
        stamp("step4_settle", {"settled": settled, **(final or {}), "traceN": len(trace), "traceTail": trace[-8:]})

        s1 = await ev(snap_js)
        stamp("final_snap", s1)
        new_paths = [p for p in s1["treePaths"] if p not in s0["treePaths"]]
        stamp("tree_diff", {"new_count": len(new_paths), "deep_in_tree": P_DEEP in s1["treePaths"],
                            "new_sample": new_paths[:14]})

    Path(OUT).write_text(json.dumps({"samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        keep = {k: d.get(k) for k in ("cleared", "hits", "clicked", "settled", "treePresent", "treeSelected",
                                       "toolbarPath", "revealLines", "new_count", "deep_in_tree", "k", "n", "idx") if k in d}
        line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:280]}"
        for k in ("sel_deep", "sel_other"):
            if d.get(k) is not None:
                line += f" {k}={json.dumps(d[k])}"
        if d.get("texts"):
            line += f" texts={json.dumps(d['texts'], ensure_ascii=False)[:160]}"
        if d.get("traceTail"):
            line += " traceTail=" + json.dumps(d["traceTail"][-3:], ensure_ascii=False)
        print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
