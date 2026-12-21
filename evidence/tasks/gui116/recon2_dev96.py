# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

async def main():
    cdp, ws, tgt = await R.connect()
    await cdp.ev("(()=>{location.hash='#/agents';return location.hash})()")
    await asyncio.sleep(4)
    info = await cdp.ev(r"""(()=>{
      let st={};try{st=window.store.getState();}catch(e){}
      const chat=st.runtime&&st.runtime.chat||{};
      const m=chat.activeSessionIdMap||{};
      const btns=[...document.querySelectorAll('button,[role=button],[data-testid]')].filter(e=>{const s=getComputedStyle(e);const r=e.getBoundingClientRect();return s.display!=='none'&&r.width>0&&r.height>0;}).map(e=>({tid:e.getAttribute('data-testid'),aria:e.getAttribute('aria-label'),title:e.getAttribute('title'),txt:(e.textContent||'').replace(/\s+/g,' ').trim().slice(0,40)})).filter(x=>x.tid||x.aria||x.title);
      return {hash:location.hash, activeAgentId:chat.activeAgentId||null, sid:chat.activeAgentId?(m[chat.activeAgentId]||null):null,
        sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,
        textareas:document.querySelectorAll('textarea').length,
        bodyHead:document.body.innerText.slice(0,400),
        buttons:btns.slice(0,80)};
    })()""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
