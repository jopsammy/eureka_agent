# -*- coding: utf-8 -*-
"""mermaid 状态快查（v2 判据内联，勿 import 可执行脚本）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f21\live")
from b1_lib import zones  # noqa: E402  (b1_lib 先行，铺设 sys.path)
from pw_lib import ev, pw_connect  # noqa: E402

PREVIEW_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svgs = Array.from(p.querySelectorAll('svg')).map(s => ({
    cls: (s.getAttribute('class') || ''), w: Math.round(s.getBoundingClientRect().width),
    h: Math.round(s.getBoundingClientRect().height), children: s.children.length,
    spinner: /spin/i.test(s.getAttribute('class') || ''),
  }));
  const host = p.querySelector('.mermaid, [class*="mermaid" i]');
  let shadow = 0, shadowDim = null;
  if (host && host.shadowRoot) {
    const ss = host.shadowRoot.querySelectorAll('svg');
    shadow = ss.length;
    if (ss.length) { const r = ss[0].getBoundingClientRect(); shadowDim = {w: Math.round(r.width), h: Math.round(r.height)}; }
  }
  return {present: true, h1: p.querySelectorAll('h1').length, table: p.querySelectorAll('table').length,
    svg_total: svgs.length, spinner: svgs.filter(s => s.spinner).length,
    real_svgs: svgs.filter(s => !s.spinner && s.children > 2).map(s => ({w: s.w, h: s.h})),
    host_html_len: host ? host.innerHTML.length : null,
    shadow_svgs: shadow, shadowDim,
    errs: Array.from(p.querySelectorAll('[class*="error" i]')).map(e => (e.textContent || '').slice(0, 100))};
})()"""


async def main():
    async with pw_connect() as w:
        z = await zones(w.page)
        print("zones:", json.dumps({k: z.get(k) for k in ("panel_present", "editor_toolbar_path",
              "preview_body", "preview_toggle_state", "terminal_empty", "timeline_collapse")}, ensure_ascii=False))
        pdom = await ev(w.page, PREVIEW_JS)
        print("preview:", json.dumps(pdom, ensure_ascii=False, indent=1))


asyncio.run(main())
