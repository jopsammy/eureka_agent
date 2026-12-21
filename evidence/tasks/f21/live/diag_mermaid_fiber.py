# -*- coding: utf-8 -*-
"""fiber 读 MermaidPreview 组件链路 hooks 实况：定位永久 Spin 的状态源。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live\pw_probe")
from pw_lib import ev, pw_connect  # noqa: E402

JS = r"""(() => {
  const host = document.querySelector('[data-testid="ide-panel-editor-preview"] .mermaid, [data-testid="ide-panel-editor-preview"] [class*="mermaid" i]');
  if (!host) return {found: false, reason: 'no mermaid host'};
  const fkey = Object.keys(host).find(k => k.startsWith('__reactFiber$'));
  if (!fkey) return {found: false, reason: 'no fiber'};
  let fiber = host[fkey];
  const comps = [];
  for (let i = 0; i < 25 && fiber; i++, fiber = fiber.return) {
    const name = (fiber.type && (fiber.type.displayName || fiber.type.name)) ||
                 (fiber.elementType && (fiber.elementType.displayName || fiber.elementType.name)) || null;
    const hooks = [];
    let h = fiber.memoizedState; let g = 0;
    while (h && g++ < 40) {
      let val = h.memoizedState;
      let desc;
      if (val && typeof val === 'object' && 'current' in val) {
        const c = val.current;
        desc = c === null ? 'ref:null' : (c instanceof HTMLElement ? 'ref:HTMLElement' :
          (c && c._core) ? 'ref:xterm' : 'ref:' + String(Object.keys(c).slice(0, 6)).slice(0, 60));
      } else if (typeof val === 'function') desc = 'fn';
      else if (val && typeof val.then === 'function') desc = 'PROMISE_PENDING_' + (val.status || 'unknown');
      else { try { desc = JSON.stringify(val); if (desc === undefined) desc = typeof val; desc = String(desc).slice(0, 70); }
             catch (e) { desc = '[unserializable:' + typeof val + ']'; } }
      hooks.push(desc);
      h = h.next;
    }
    comps.push({depth: i, name, hooks: hooks.slice(0, 16)});
  }
  return {found: true, comps};
})()"""


async def main():
    async with pw_connect() as w:
        out = await ev(w.page, JS, timeout_ms=30000)
        with open(r"d:\eureka_agent\test_reports\f21\live\diag_mermaid_fiber.json", "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        for c in (out.get("comps") or []):
            print(c["depth"], c["name"], "|", c["hooks"])


asyncio.run(main())
