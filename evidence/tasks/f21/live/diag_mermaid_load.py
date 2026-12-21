# -*- coding: utf-8 -*-
"""mermaid 加载路径复现：console/pageerror 监听 + 预览重挂载 + 有区分力的 svg 判据。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump, click_selector_or_none  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

MERMAID_SVG_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svgs = Array.from(p.querySelectorAll('svg')).map(s => ({
    cls: s.getAttribute('class') || '',
    w: Math.round(s.getBoundingClientRect().width),
    h: Math.round(s.getBoundingClientRect().height),
    viewBox: s.getAttribute('viewBox'),
    children: s.children.length,
    id: s.getAttribute('id') || '',
  }));
  const spinner = svgs.filter(s => /spin/.test(s.cls)).length;
  const mermaidish = svgs.filter(s =>
    /mermaid/i.test(s.cls + ' ' + s.id) || (s.viewBox && s.children > 2 && !/spin/.test(s.cls)));
  const hosts = Array.from(p.querySelectorAll('.mermaid, [class*="mermaid" i]')).map(e => ({
    cls: (e.className || '').toString().slice(0, 80),
    w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height),
    html_len: e.innerHTML.length,
    has_svg_child: !!e.querySelector('svg'),
    text: (e.textContent || '').replace(/\s+/g, ' ').slice(0, 100),
  }));
  const errs = Array.from(p.querySelectorAll('[class*="error" i]')).map(e =>
    (e.textContent || '').replace(/\s+/g, ' ').slice(0, 150));
  return {present: true, spinner, mermaidish: mermaidish.length, mermaid_detail: mermaidish,
          hosts, errs, all_svgs: svgs};
})()"""


async def main():
    async with pw_connect() as w:
        page = w.page
        logs = []
        page.on("console", lambda m: logs.append({"type": m.type, "text": m.text[:300]}))
        page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)[:300]}))

        before = await ev(page, MERMAID_SVG_JS)
        # 重挂载预览（toggle off → on），触发 MermaidPreview 重试
        await click_selector_or_none(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source")
        await asyncio.sleep(1.0)
        await click_selector_or_none(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "preview remount")
        samples = {"t0": await ev(page, MERMAID_SVG_JS)}
        for i, wait_s in enumerate((3, 7, 15, 30, 60)):
            await asyncio.sleep(wait_s - (3, 7, 15, 30, 60)[max(0, i - 1)] if i else wait_s)
            samples[f"t+{wait_s}s"] = await ev(page, MERMAID_SVG_JS)
            cur = samples[f"t+{wait_s}s"]
            if cur.get("mermaidish"):
                break
        dump("diag_mermaid_load", {"before_remount": before, "samples": samples, "console": logs[-40:]})
        last_key = list(samples.keys())[-1]
        print(json.dumps({
            "before_spinner": before.get("spinner"), "before_mermaidish": before.get("mermaidish"),
            "last_sample": last_key,
            "last": {k: samples[last_key].get(k) for k in ("spinner", "mermaidish", "hosts", "errs")},
            "console_tail": [l for l in logs[-12:] if l["type"] in ("error", "warning", "pageerror")],
        }, ensure_ascii=False, indent=1))


asyncio.run(main())
