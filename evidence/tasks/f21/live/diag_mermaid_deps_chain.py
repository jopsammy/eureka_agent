# -*- coding: utf-8 -*-
"""终极探测：/@fs 形式 mermaid.js 及其分块导入链的可达性（带超时）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "f16_live", "pw_probe"))
from pw_lib import ev, pw_connect  # noqa: E402

JS = r"""(async () => {
  const base = '/@fs/d:/eureka_agent/cherry-studio-v1.9/node_modules/.vite/deps/';
  const ffetch = async (url, ms=6000) => {
    const ctrl = new AbortController();
    const to = setTimeout(() => ctrl.abort('timeout-' + ms + 'ms'), ms);
    const t0 = performance.now();
    try {
      const r = await fetch(url, {signal: ctrl.signal});
      const txt = await r.text();
      clearTimeout(to);
      return {url: url.split('/').pop().slice(0, 60), status: r.status,
              ms: Math.round(performance.now() - t0), bytes: txt.length,
              is_html: txt.trimStart().slice(0, 15).startsWith('<!doctype'),
              head: txt.slice(0, 40).replace(/\n/g, ' ')};
    } catch (e) { clearTimeout(to); return {url: url.split('/').pop().slice(0, 60),
              err: String(e).slice(0, 80), ms: Math.round(performance.now() - t0)}; }
  };
  const out = [];
  const main = await ffetch(base + 'mermaid.js?v=f57fddde');
  out.push(main);
  let nextUrls = [];
  if (main.status === 200 && !main.is_html) {
    const r = await fetch(base + 'mermaid.js?v=f57fddde');
    const txt = await r.text();
    nextUrls = [...txt.matchAll(/from\s*["']\.\/([^"']+)["']/g)].map(m => m[1]).slice(0, 8);
    out.push({imports_in_mermaid_js: nextUrls});
    for (const u of nextUrls.slice(0, 6)) {
      out.push(await ffetch(base + u));
    }
  }
  return out;
})()"""


async def main():
    async with pw_connect() as w:
        out = await ev(w.page, JS, timeout_ms=60000)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        with open(os.path.join(HERE, "diag_mermaid_deps_chain.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


asyncio.run(main())
