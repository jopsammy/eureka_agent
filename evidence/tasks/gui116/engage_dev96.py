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
    before = await cdp.ev("(()=>{const e=document.querySelector('[data-madoka-switch]');return e?{state:e.getAttribute('data-madoka-state'),phase:e.getAttribute('data-madoka-phase')}:null})()")
    print('before', before)
    if before and before.get('state') == 'chatbox':
        click = await cdp.ev(r"""(()=>{const e=document.querySelector('[data-madoka-switch]');if(!e)return{ok:false};const r=e.getBoundingClientRect();for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}return{ok:true}})()""")
        print('click', click)
    for i in range(40):
        await asyncio.sleep(2)
        st = await cdp.ev("(()=>{const e=document.querySelector('[data-madoka-switch]');return {state:e&&e.getAttribute('data-madoka-state'),phase:e&&e.getAttribute('data-madoka-phase'),hash:location.hash,url:location.href};})()")
        print(i, st)
        if st.get('state') == 'eureka' and st.get('phase') in ('idle', 'arriving') and st.get('hash','').startswith('#/agents'):
            break
    await asyncio.sleep(3)
    info = await cdp.ev(r"""(()=>{let st={};try{st=window.store.getState();}catch(e){};const chat=st.runtime&&st.runtime.chat||{};const m=chat.activeSessionIdMap||{};return {hash:location.hash,activeAgentId:chat.activeAgentId||null,sid:chat.activeAgentId?(m[chat.activeAgentId]||null):null,sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,textareas:document.querySelectorAll('textarea').length,bodyHead:document.body.innerText.slice(0,400),ideToggle:!!document.querySelector('[data-testid="ide-panel-toggle"]')};})()""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
