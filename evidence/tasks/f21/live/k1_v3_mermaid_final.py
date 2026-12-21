# -*- coding: utf-8 -*-
"""K1 mermaid 终判：打开样张后耐心轮询 8 分钟（容忍卡顿窗），判定 mermaid 是否完成渲染。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump, ensure_panel_open  # noqa: E402
from b1_run import open_md_in_tree  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

PREVIEW_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svgs = Array.from(p.querySelectorAll('svg'));
  const spinner = svgs.filter(s => /spin/i.test(s.getAttribute('class') || '')).length;
  const real = svgs.filter(s => !/spin/i.test(s.getAttribute('class') || '') && s.children.length > 2);
  const host = p.querySelector('.mermaid, [class*="mermaid" i]');
  let shadow = 0, shadowDim = null;
  if (host && host.shadowRoot) {
    const ss = host.shadowRoot.querySelectorAll('svg');
    shadow = ss.length;
    if (ss.length) { const r = ss[0].getBoundingClientRect(); shadowDim = {w: Math.round(r.width), h: Math.round(r.height)}; }
  }
  return {present: true, h1: p.querySelectorAll('h1').length,
    table: p.querySelectorAll('table').length,
    spinner, real_svgs: real.map(s => ({w: Math.round(s.getBoundingClientRect().width), h: Math.round(s.getBoundingClientRect().height)})),
    host_html_len: host ? host.innerHTML.length : null, shadow_svgs: shadow, shadowDim,
    errs: Array.from(p.querySelectorAll('[class*="error" i]')).map(e => (e.textContent || '').slice(0, 100))};
})()"""


async def gentle_eval(page, js, timeout_s=10):
    try:
        return await ev(page, js, timeout_ms=timeout_s * 1000), None
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:80]}"


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "polls": [], "jam_windows": 0}
    async with pw_connect() as w:
        page = w.page
        await ensure_panel_open(page)
        od = await open_md_in_tree(page, r"d:\eureka_agent\test_reports\f21\live\sample_k1.md")
        result["open_md"] = {"skipped": od.get("skipped"),
                             "toolbar": (od.get("open") or {}).get("toolbar_after") or od.get("toolbar")}
        t0 = time.monotonic()
        for i in range(16):  # 16 × 30s = 8 min
            await asyncio.sleep(30 - (time.monotonic() - t0) % 30 if i else 30)
            pdom, err = await gentle_eval(page, PREVIEW_JS)
            el = round(time.monotonic() - t0)
            if err:
                result["jam_windows"] += 1
                result["polls"].append({"t": el, "err": err})
                print(f"[{el}s] JAM #{result['jam_windows']}: {err}", flush=True)
                continue
            snap = {k: pdom.get(k) for k in ("present", "h1", "table", "spinner",
                                             "host_html_len", "shadow_svgs", "shadowDim", "errs")}
            snap["real_svgs"] = pdom.get("real_svgs")
            result["polls"].append({"t": el, **snap})
            print(f"[{el}s] " + json.dumps(snap, ensure_ascii=False), flush=True)
            mermaid_ok = (pdom.get("shadow_svgs") or 0) > 0 or len(pdom.get("real_svgs") or []) > 0
            if mermaid_ok or pdom.get("errs"):
                result["mermaid_final"] = "rendered" if mermaid_ok else "error"
                break
        else:
            result["mermaid_final"] = "unresolved"
        # 终态帧（无论成败各留一帧）
        try:
            rect = await ev(page, "(() => { const r = document.querySelector('[data-testid=\"ide-panel-editor\"]')?.getBoundingClientRect(); return r ? {x:r.x,y:r.y,width:r.width,height:r.height} : null; })()")
            if rect:
                await page.screenshot(path=os.path.join(HERE, "k1_v3_final_state.png"),
                                      clip={"x": max(0, rect["x"]-2), "y": max(0, rect["y"]-2),
                                            "width": rect["width"]+4, "height": rect["height"]+4})
                result["frame"] = "k1_v3_final_state.png"
        except Exception as e:
            result["frame_err"] = str(e)[:120]
        dump("k1_mermaid_final", result)
        print("FINAL:", result["mermaid_final"])


asyncio.run(main())
