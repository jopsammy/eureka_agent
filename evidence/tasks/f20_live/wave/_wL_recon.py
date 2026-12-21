# -*- coding: utf-8 -*-
"""W3 消融前 recon：查 page 内可达的 Dexie/db 句柄与 IDB store 名（只读）。"""
import asyncio, json, os, sys, time
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wlib
from wlib import ev, pw_connect, cdp_lock

RECON_JS = r"""(() => {
  const out = { hasDb: typeof window.db, hasDexie: typeof window.Dexie,
                hasGlobalDexie: typeof globalThis.Dexie,
                keysDb: window.db ? Object.keys(window.db).slice(0, 40) : null };
  try {
    const mb = window.db && window.db.message_blocks;
    out.mbType = mb ? typeof mb : null;
    out.mbKeys = mb ? Object.keys(mb).filter(k => typeof mb[k] === 'function').slice(0, 30) : null;
    out.mbName = mb ? (mb.name || null) : null;
    out.mbHasUpdate = mb ? (typeof mb.update === 'function') : null;
  } catch (e) { out.mbErr = String(e); }
  return out;
})()"""

async def main():
    with open(os.path.join(HERE, "wL_recon.json"), "w", encoding="utf-8") as f:
        pass
    async with cdp_lock("f20_wL_recon", expected_seconds=120, note="W3 recon"):
        async with pw_connect() as w:
            page = w.page
            r = await ev(page, RECON_JS, timeout_ms=15000)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            with open(os.path.join(HERE, "wL_recon.json"), "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    asyncio.run(main())
