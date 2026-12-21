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
  const target=%s;
  const els=[...document.querySelectorAll('a,button,[role=button],[role=tab],div,span,li')];
  const cands=els.filter(e=>vis(e)&&((e.textContent||'').replace(/\s+/g,' ').trim())===target);
  cands.sort((a,b)=>a.children.length-b.children.length);
  if(!cands.length)return{ok:false,count:0};
  const e=cands[0];const r=e.getBoundingClientRect();
  for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}
  return{ok:true,count:cands.length,tag:e.tagName,cls:String(e.className).slice(0,80)};
})()"""

async def sid_of(cdp):
    return await cdp.ev(r"""(()=>{let st={};try{st=window.store.getState();}catch(e){};const chat=st.runtime&&st.runtime.chat||{};const m=chat.activeSessionIdMap||{};return {activeAgentId:chat.activeAgentId||null,sid:chat.activeAgentId?(m[chat.activeAgentId]||null):null,sessions:document.querySelectorAll('[data-testid^="session-item-"]').length};})()""")

async def main():
    cdp, ws, tgt = await R.connect()
    print('before', await sid_of(cdp))
    print('click add', await cdp.ev(CLICK_TEXT % json.dumps('添加会话')))
    await asyncio.sleep(3)
    print('after', await sid_of(cdp))
    await ws.close()

asyncio.run(main())
