# -*- coding: utf-8 -*-
"""diag10: store 顶层键枚举 + 活动会话新落点"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

JS = r"""(() => {
  const st = window.store.getState();
  const out = {top: Object.keys(st)};
  for (const k of Object.keys(st)) {
    const v = st[k];
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      out[k + '.keys'] = Object.keys(v).slice(0, 25);
    }
  }
  // runtime 全键
  if (st.runtime) out['runtime.keys'] = Object.keys(st.runtime);
  return out;
})()"""

JS2 = r"""(() => {
  const st = window.store.getState();
  const scan = (obj, path, depth, out) => {
    if (!obj || typeof obj !== 'object' || depth > 3) return out;
    for (const k of Object.keys(obj)) {
      const v = obj[k];
      const p = path + '.' + k;
      if (/active|current|selected|focus/i.test(k) && (v === null || typeof v !== 'object')) {
        out.push({p, v: String(v).slice(0, 60)});
      } else if (typeof v === 'object' && v !== null && !Array.isArray(v)) {
        scan(v, p, depth + 1, out);
      }
    }
    return out;
  };
  return scan(st, 'st', 0, []).filter(x => /session|agent|topic/i.test(x.p)).slice(0, 40);
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        r = await ev(page, JS, timeout_ms=20000)
        print(json.dumps(r, ensure_ascii=False, indent=1)[:3000])
        r2 = await ev(page, JS2, timeout_ms=20000)
        print("--- active-ish keys ---")
        print(json.dumps(r2, ensure_ascii=False, indent=1)[:2500])

asyncio.run(main())
