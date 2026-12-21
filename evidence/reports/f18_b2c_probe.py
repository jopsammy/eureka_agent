# -*- coding: utf-8 -*-
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e1_cdp_lib import connect_page  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

PROBE_JS = r"""(() => ({
  store: !!window.store, hash: location.hash,
  ob: localStorage.getItem('onboarding-completed'),
  sessionTabs: Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length,
  delegatedSection: !!document.querySelector('[data-testid="delegated-section"]'),
  delegKeys: document.querySelectorAll('[data-delegation-key]').length,
  active: window.store ? window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] : null,
  agentId: window.store ? window.store.getState().runtime.chat.activeAgentId : null,
  textarea: document.querySelectorAll('textarea').length,
  buttons: Array.from(document.querySelectorAll('button')).map(b => (b.textContent||'').replace(/\s+/g,' ').trim().slice(0,10)).filter(Boolean).slice(0,24)
}))()"""


async def main():
    lock = cdp_lock("f18_b2c_probe", expected_seconds=60)
    await asyncio.wait_for(lock.__aenter__(), timeout=60)
    try:
        async with connect_page() as cdp:
            v = await cdp.eval_js(PROBE_JS)
            print(json.dumps(v, ensure_ascii=False, indent=1))
    finally:
        await lock.__aexit__(None, None, None)


asyncio.run(main())
