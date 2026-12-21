# -*- coding: utf-8 -*-
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import live_common as L

CHECK = r"""
(() => {
  const send = document.querySelector('.icon-ic_send');
  let apiEnabled = null;
  try {
    const s = window.store && window.store.getState ? window.store.getState() : null;
    apiEnabled = s && s.settings && s.settings.apiServer ? s.settings.apiServer.enabled : null;
  } catch(e) {}
  return {
    send: send ? { ariaDisabled: send.getAttribute('aria-disabled'),
                   label: send.getAttribute('aria-label'),
                   cls: String(send.className) } : null,
    apiEnabled,
    textareas: Array.from(document.querySelectorAll('textarea')).map(t => ({ph:t.getAttribute('placeholder'), len:t.value.length}))
  };
})()
"""


async def main():
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 25)
        await L.ensure_madoka_eureka(cdp, 60)
        await cdp.eval(L.CLOSE_PANEL_JS)
        await cdp.eval(r"""
        (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(b) b.click(); return true; })()
        """)
        await asyncio.sleep(1.5)
        focus = await cdp.eval(L.FOCUS_CLEAR_JS)
        await cdp.cmd("Input.insertText", {"text": "DIAG-SEND-PROBE"}, timeout=10)
        await asyncio.sleep(0.4)
        d = await cdp.eval(CHECK)
        print("with text:", json.dumps(d, ensure_ascii=False))
        # clear
        await cdp.eval(L.FOCUS_CLEAR_JS)
        d2 = await cdp.eval(CHECK)
        print("cleared:", json.dumps(d2, ensure_ascii=False))


asyncio.run(main())
