# -*- coding: utf-8 -*-
"""深查预览体 DOM：svg 形态/mermaid 结构/错误面——坐实 mermaid 是否真渲染。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

DEEP_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svgs = Array.from(p.querySelectorAll('svg')).map((s, i) => ({
    i, cls: s.getAttribute('class') || '',
    w: Math.round(s.getBoundingClientRect().width),
    h: Math.round(s.getBoundingClientRect().height),
    wAttr: s.getAttribute('width'), hAttr: s.getAttribute('height'),
    viewBox: s.getAttribute('viewBox'),
    childCount: s.children.length,
    idAttr: s.getAttribute('id') || '',
    ariaLabel: s.getAttribute('aria-label') || '',
    role: s.getAttribute('role') || '',
  }));
  const mermaidHosts = Array.from(p.querySelectorAll('[class*="mermaid" i], [data-mermaid], .mermaid')).map(e => ({
    tag: e.tagName, cls: (e.className || '').toString().slice(0, 60),
    w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height),
    text: (e.textContent || '').replace(/\s+/g, ' ').slice(0, 60),
  }));
  const codeBlocks = Array.from(p.querySelectorAll('pre, code')).map(e => ({
    tag: e.tagName, cls: (e.className || '').toString().slice(0, 60),
    text: (e.textContent || '').replace(/\s+/g, ' ').slice(0, 80),
  }));
  const errors = Array.from(p.querySelectorAll('[class*="error" i], [class*="Error"]')).map(e => ({
    tag: e.tagName, cls: (e.className || '').toString().slice(0, 60),
    text: (e.textContent || '').replace(/\s+/g, ' ').slice(0, 120),
  }));
  return {present: true, svgs, mermaidHosts, codeBlocks, errors,
    tableRows: p.querySelectorAll('table tr').length,
    h1Text: (p.querySelector('h1')?.textContent || '').trim()};
})()"""


async def main():
    async with pw_connect() as w:
        page = w.page
        out = await ev(page, DEEP_JS)
        dump("diag_preview_deep", out)
        print(json.dumps(out, ensure_ascii=False, indent=1))


asyncio.run(main())
