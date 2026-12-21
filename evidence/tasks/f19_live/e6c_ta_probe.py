# -*- coding: utf-8 -*-
"""e6c textarea 定位探针：枚举渲染层所有 textarea 的可视/遮挡状态。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live", "pw_probe")))
from pw_lib import pw_connect, ev  # noqa: E402

JS = r"""(() => {
  const tas = Array.from(document.querySelectorAll('textarea'));
  const act = (() => { const st = window.store.getState(); const c = st.runtime.chat;
    return { agent: c.activeAgentId, sid: c.activeSessionIdMap[c.activeAgentId] }; })();
  const overlays = Array.from(document.querySelectorAll(
    '.ant-modal-wrap, .ant-popover, .ant-drawer, [class*="overlay"], [class*="Overlay"], [class*="mask"], [class*="Mask"]'))
    .filter(e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; })
    .map(e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
      return { cls: String(e.className).slice(0, 80), z: s.zIndex, pos: s.position,
               rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)] }; });
  return { hash: location.hash, active: act, overlays, tas: tas.map(t => {
    const r = t.getBoundingClientRect();
    const el = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
    const chain = []; let e = el;
    while (e && chain.length < 5) { chain.push(e.tagName + '.' + String(e.className).slice(0, 50)); e = e.parentElement; }
    return { ph: (t.placeholder || '').slice(0, 30),
             rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
             visible: r.width > 0 && r.height > 0 && getComputedStyle(t).visibility !== 'hidden' && getComputedStyle(t).display !== 'none',
             coveredBy: chain, coverInsp: el ? el.getAttribute('data-insp-path') : null,
             insp: t.getAttribute('data-insp-path') };
  }) };
})()"""


async def main():
    async with pw_connect() as w:
        print(json.dumps(await ev(w.page, JS), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
