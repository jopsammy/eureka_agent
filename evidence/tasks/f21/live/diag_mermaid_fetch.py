# -*- coding: utf-8 -*-
"""vite mermaid 模块服务探测：resource entries + 直接 fetch 候选路径。"""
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
  const res = performance.getEntriesByType('resource')
    .filter(e => /mermaid/i.test(e.name))
    .map(e => ({name: e.name.slice(0, 140), dur: Math.round(e.duration), size: e.transferSize,
                initiator: e.initiatorType}));
  const fetchProbe = async (url) => {
    const t0 = performance.now();
    try {
      const r = await fetch(url);
      const len = r.status === 200 ? (await r.text()).length : 0;
      return {url, status: r.status, ms: Math.round(performance.now() - t0), bytes: len};
    } catch (e) { return {url, err: String(e).slice(0, 120), ms: Math.round(performance.now() - t0)}; }
  };
  const probes = [];
  probes.push(await fetchProbe('/node_modules/.vite/deps/mermaid.js'));
  probes.push(await fetchProbe('/node_modules/mermaid/package.json'));
  return {mermaid_resources: res, fetch_probes: probes};
})()"""


async def main():
    async with pw_connect() as w:
        page = w.page
        out = await ev(page, PROBE_JS, timeout_ms=30000)
        dump("diag_mermaid_fetch", out)
        print(json.dumps(out, ensure_ascii=False, indent=1))


asyncio.run(main())
