# -*- coding: utf-8 -*-
"""模块就绪后重挂载复验：toggle off→on → 5s/15s 采样 mermaid 渲染。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import click_selector_or_none, dump  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

CHECK_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svgs = Array.from(p.querySelectorAll('svg'));
  const host = p.querySelector('.mermaid, [class*="mermaid" i]');
  let shadow = 0, shadowDim = null;
  if (host && host.shadowRoot) {
    const ss = host.shadowRoot.querySelectorAll('svg');
    shadow = ss.length;
    if (ss.length) { const r = ss[0].getBoundingClientRect(); shadowDim = {w: Math.round(r.width), h: Math.round(r.height)}; }
  }
  return {present: true, spinner: svgs.filter(s => /spin/i.test(s.getAttribute('class') || '')).length,
          real: svgs.filter(s => !/spin/i.test(s.getAttribute('class') || '') && s.children.length > 2).length,
          shadow, shadowDim};
})()"""


async def main():
    result = {"ts": __import__("time").strftime("%H:%M:%S")}
    async with pw_connect() as w:
        page = w.page
        await ev(page, "window.__pw_events = undefined")
        await click_selector_or_none(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source")
        await asyncio.sleep(1.0)
        await click_selector_or_none(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "preview remount")
        for wait_s in (5, 15, 30):
            await asyncio.sleep(wait_s if wait_s == 5 else wait_s - (5 if wait_s == 15 else 15))
            c = await ev(page, CHECK_JS)
            result[f"t+{wait_s}s"] = c
            print(f"t+{wait_s}s:", json.dumps(c, ensure_ascii=False), flush=True)
            if c.get("shadow") or c.get("real"):
                rect = await ev(page, "(() => { const r = document.querySelector('[data-testid=\"ide-panel-editor\"]').getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; })()")
                await page.screenshot(path=os.path.join(HERE, "k1_v4_remount_rendered.png"),
                                      clip={"x": max(0, rect["x"]-2), "y": max(0, rect["y"]-2),
                                            "width": rect["width"]+4, "height": rect["height"]+4})
                result["frame"] = "k1_v4_remount_rendered.png"
                break
        dump("k1_v4_remount", result)


asyncio.run(main())
