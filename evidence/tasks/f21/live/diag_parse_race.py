# -*- coding: utf-8 -*-
"""根因终钉：mermaid.parse 竞速（30s）——内部惰性 diagram 分块是否悬挂。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live\pw_probe")
from pw_lib import ev, pw_connect  # noqa: E402

JS = r"""(async () => {
  const url = '/@fs/d:/eureka_agent/cherry-studio-v1.9/node_modules/.vite/deps/mermaid.js';
  const m = await import(url);
  const mermaid = m.default || m;
  const race = (p, ms, tag) => Promise.race([
    Promise.resolve(p).then(() => tag + '_OK').catch(e => tag + '_ERR:' + String(e).slice(0, 100)),
    new Promise(res => setTimeout(() => res(tag + '_HANG_' + ms + 'ms'), ms)),
  ]);
  const out = {};
  out.init = await race(mermaid.initialize({startOnLoad: false}), 5000, 'init');
  const t0 = performance.now();
  out.parse = await race(mermaid.parse('graph TD\n  A --> B\n  B --> C'), 30000, 'parse');
  out.parse_ms = Math.round(performance.now() - t0);
  try {
    const { svg } = await mermaid.render('probe-diag-' + Math.floor(Math.random() * 1e6), 'graph TD\n  A --> B');
    out.render = 'render_OK svg_len=' + svg.length;
  } catch (e) { out.render = 'render_ERR:' + String(e).slice(0, 120); }
  return out;
})()"""


async def main():
    async with pw_connect() as w:
        out = await ev(w.page, JS, timeout_ms=60000)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        with open(r"d:\eureka_agent\test_reports\f21\live\diag_parse_race.json", "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


asyncio.run(main())
