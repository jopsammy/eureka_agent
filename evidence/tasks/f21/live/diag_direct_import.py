# -*- coding: utf-8 -*-
"""根因细化：页内直接 import mermaid 模块 URL（带/不带 v= 参数），10s 竞速。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live\pw_probe")
from pw_lib import ev, pw_connect  # noqa: E402

JS = r"""(async () => {
  const base = '/@fs/d:/eureka_agent/cherry-studio-v1.9/node_modules/.vite/deps/mermaid.js';
  const tryImport = async (url) => {
    const t0 = performance.now();
    try {
      const m = await Promise.race([
        import(url),
        new Promise((_, rej) => setTimeout(() => rej(new Error('RACE_TIMEOUT_10S')), 10000)),
      ]);
      return {url: url.slice(-40), ok: true, ms: Math.round(performance.now() - t0),
              keys: Object.keys(m).length, hasDefault: !!m.default, hasParse: typeof m.parse === 'function' || typeof (m.default||{}).parse === 'function'};
    } catch (e) { return {url: url.slice(-40), ok: false, err: String(e).slice(0, 90), ms: Math.round(performance.now() - t0)}; }
  };
  const a = await tryImport(base + '?v=f57fddde');
  const b = await tryImport(base);
  return {with_v: a, without_v: b};
})()"""


async def main():
    async with pw_connect() as w:
        out = await ev(w.page, JS, timeout_ms=40000)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        import json as j
        with open(r"d:\eureka_agent\test_reports\f21\live\diag_direct_import.json", "w", encoding="utf-8") as f:
            j.dump(out, f, ensure_ascii=False, indent=1)


asyncio.run(main())
