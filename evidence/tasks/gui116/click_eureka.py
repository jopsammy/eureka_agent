# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

CLICK_TEXT = r"""(()=>{
  function vis(e){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
  const target = %s;
  const els=[...document.querySelectorAll('a,button,[role=button],[role=tab],div,span,li')];
  for(const e of els){
    if(!vis(e)) continue;
    const t=(e.textContent||'').replace(/\s+/g,' ').trim();
    if(t===target && e.children.length<=2){
      const r=e.getBoundingClientRect();
      for(const ty of ['pointerdown','mousedown','pointerup','mouseup','click']){
        try{e.dispatchEvent(new MouseEvent(ty,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}
      }
      return {ok:true, tag:e.tagName, cls:e.className, t};
    }
  }
  return {ok:false};
})()"""

async def main():
    cdp, ws, tgt = await R.connect()
    print('click', json.dumps(await cdp.ev(CLICK_TEXT % json.dumps('Eureka')), ensure_ascii=False))
    await asyncio.sleep(4)
    info = await cdp.ev(r"""(()=>{let st={};try{st=window.store.getState();}catch(e){};const chat=st.runtime&&st.runtime.chat||{};const m=chat.activeSessionIdMap||{};return {hash:location.hash,url:location.href,activeAgentId:chat.activeAgentId||null,sid:chat.activeAgentId?(m[chat.activeAgentId]||null):null,sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,textareas:document.querySelectorAll('textarea').length,bodyHead:document.body.innerText.slice(0,300),ideToggle:!!document.querySelector('[data-testid="ide-panel-toggle"]')};})()""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
