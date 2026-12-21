# -*- coding: utf-8 -*-
"""取 MarkdownPreview 编译产物中 mermaid 动态 import 的真实 URL 并探测其可达性。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

PROBE_JS = r"""(async () => {
  const out = {chunk_urls: [], probes: []};
  const srcs = [
    '/src/pages/agents/components/idepanel/MarkdownPreview.tsx',
    '/src/components/Preview/MermaidPreview.tsx',
  ];
  for (const s of srcs) {
    try {
      const r = await fetch(s);
      const txt = await r.text();
      const hits = [...txt.matchAll(/["']([^"']*mermaid[^"']*)["']/g)].map(m => m[1]).slice(0, 10);
      const preload = [...txt.matchAll(/__vitePreload\(\s*\(\)\s*=>\s*import\(([^)]+)\)/g)].map(m => m[1]).slice(0, 5);
      out.chunk_urls.push({src: s, status: r.status, len: txt.length, mermaid_strings: hits, preload});
    } catch (e) { out.chunk_urls.push({src: s, err: String(e).slice(0, 100)}); }
  }
  // 探测候选 URL（带 5s 超时）
  const cands = new Set();
  for (const c of out.chunk_urls) {
    for (const h of (c.mermaid_strings || [])) {
      if (h.startsWith('/') || h.startsWith('./') || h.includes('.vite')) cands.add(h);
    }
  }
  cands.add('/node_modules/.vite/deps/mermaid.js');
  for (const u of cands) {
    const ctrl = new AbortController();
    const to = setTimeout(() => ctrl.abort('timeout-5s'), 5000);
    const t0 = performance.now();
    try {
      const r = await fetch(u, {signal: ctrl.signal});
      const txt = await r.text();
      out.probes.push({url: u, status: r.status, ms: Math.round(performance.now() - t0),
                       bytes: txt.length, head: txt.slice(0, 60)});
    } catch (e) { out.probes.push({url: u, err: String(e).slice(0, 120), ms: Math.round(performance.now() - t0)}); }
    clearTimeout(to);
  }
  return out;
})()"""


async def main():
    async with pw_connect() as w:
        page = w.page
        out = await ev(page, PROBE_JS, timeout_ms=45000)
        dump("diag_mermaid_url", out)
        print(json.dumps({"chunk_urls": out["chunk_urls"], "probes": out["probes"]},
                         ensure_ascii=False, indent=1))


asyncio.run(main())
