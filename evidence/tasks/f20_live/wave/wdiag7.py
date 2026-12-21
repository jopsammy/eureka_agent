# -*- coding: utf-8 -*-
"""diag7: store.runtime.chat 形状 dump"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

JS = """(() => {
  const st = window.store.getState();
  const rt = st.runtime || {};
  const chat = rt.chat || {};
  const keys = Object.keys(chat);
  const out = {keys};
  for (const k of keys) {
    const v = chat[k];
    if (v === null || typeof v !== 'object') out[k] = v;
    else if (Array.isArray(v)) out[k] = `Array(${v.length})`;
    else out[k] = JSON.stringify(v).slice(0, 200);
  }
  return out;
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        r = await ev(page, JS, timeout_ms=15000)
        print(json.dumps(r, ensure_ascii=False, indent=1))

asyncio.run(main())
