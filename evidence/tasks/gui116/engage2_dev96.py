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
    pre = await cdp.ev("(()=>{const e=document.querySelector('[data-madoka-switch] [role=switch]');return e?{aria:e.getAttribute('aria-label'),checked:e.getAttribute('aria-checked'),phase:document.querySelector('[data-madoka-switch]').getAttribute('data-madoka-phase')}:null})()")
    print('pre', pre)
    click = await cdp.ev(r"""(()=>{const e=document.querySelector('[data-madoka-switch] [role=switch]');if(!e)return{ok:false};const r=e.getBoundingClientRect();for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}return{ok:true}})()""")
    print('click', click)
    for i in range(45):
        await asyncio.sleep(2)
        st = await cdp.ev("(()=>{const w=document.querySelector('[data-madoka-switch]');return {state:w&&w.getAttribute('data-madoka-state'),phase:w&&w.getAttribute('data-madoka-phase'),hash:location.hash,text:document.body.innerText.slice(0,80)}})()")
        print(i, st)
        if st.get('state') == 'eureka' and st.get('phase') == 'idle' and st.get('hash','').startswith('#/agents'):
            break
    await asyncio.sleep(2)
    info = await cdp.ev(r"""(()=>{let st={};try{st=window.store.getState();}catch(e){};const chat=st.runtime&&st.runtime.chat||{};const m=chat.activeSessionIdMap||{};return {hash:location.hash,activeAgentId:chat.activeAgentId||null,sid:chat.activeAgentId?(m[chat.activeAgentId]||null):null,sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,textareas:document.querySelectorAll('textarea').length,bodyHead:document.body.innerText.slice(0,300),ideToggle:!!document.querySelector('[data-testid="ide-panel-toggle"]')};})()""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
