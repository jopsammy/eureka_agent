# -*- coding: utf-8 -*-
"""fonts.ready 竞速 + 带容器 render 复现：定位 mermaid.render 悬挂机制。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live\pw_probe")
from pw_lib import ev, pw_connect  # noqa: E402

JS = r"""(async () => {
  const out = {};
  out.fonts_status = document.fonts.status;
  out.fonts_count = document.fonts.size;
  out.fonts_checking = Array.from(document.fonts).filter(f => f.status !== 'loaded').map(f => f.family + ':' + f.status).slice(0, 10);
  const race = (p, ms, tag) => Promise.race([
    Promise.resolve(p).then(v => tag + '_OK' + (v === undefined ? '' : ':' + String(v).slice(0, 40)))
      .catch(e => tag + '_ERR:' + String(e).slice(0, 90)),
    new Promise(res => setTimeout(() => res(tag + '_HANG_' + ms + 'ms'), ms)),
  ]);
  out.fonts_ready = await race(document.fonts.ready, 15000, 'fonts_ready');
  // 带容器 render 复现（MermaidPreview 同款三参调用）
  const m = await import('/@fs/d:/eureka_agent/cherry-studio-v1.9/node_modules/.vite/deps/mermaid.js');
  const mermaid = m.default || m;
  const measureEl = document.createElement('div');
  measureEl.style.width = '201px';
  document.body.appendChild(measureEl);
  try {
    const r = await race(mermaid.render('probe-with-container-' + Math.floor(Math.random() * 1e6),
                                        'flowchart LR\n    A[显示注释面板] --> B[驱动系统行为]', measureEl),
                         20000, 'render_with_container');
    out.render_with_container = r;
  } finally { document.body.removeChild(measureEl); }
  return out;
})()"""


async def main():
    async with pw_connect() as w:
        out = await ev(w.page, JS, timeout_ms=60000)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        with open(r"d:\eureka_agent\test_reports\f21\live\diag_fonts_render.json", "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


asyncio.run(main())
