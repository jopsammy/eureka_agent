# -*- coding: utf-8 -*-
import asyncio, json, sys, time
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

TYPE_JS = r"""(()=>{
  function vis(e){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
  const tas=[...document.querySelectorAll('textarea')].filter(vis);
  if(!tas.length)return{found:false};
  const e=tas[0];e.focus();
  const proto=HTMLTextAreaElement.prototype;
  Object.getOwnPropertyDescriptor(proto,'value').set.call(e,%s);
  e.dispatchEvent(new Event('input',{bubbles:true}));
  return{found:true,value:e.value};
})()"""

CLICK_SEND = r"""(()=>{
  function vis(e){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
  const els=[...document.querySelectorAll('.icon-ic_send,[aria-label="发送"],.icon-ic_pause')].filter(vis);
  if(!els.length)return{found:false,send:document.querySelectorAll('.icon-ic_send').length};
  const e=els[0];const r=e.getBoundingClientRect();
  for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}
  return{found:true,cls:String(e.className)};
})()"""

STATE_JS = r"""(()=>{let st={};try{st=window.store.getState();}catch(e){};const chat=st.runtime&&st.runtime.chat||{};const m=chat.activeSessionIdMap||{};return {sid:chat.activeAgentId?(m[chat.activeAgentId]||null):null, send:document.querySelectorAll('.icon-ic_send').length, pause:document.querySelectorAll('.icon-ic_pause').length, bodyTail:document.body.innerText.slice(-500)};})()"""

async def main():
    raw = sys.argv[1] if len(sys.argv) > 1 else "只回复 OK，不要调用任何工具，不要修改任何文件。"
    if raw.startswith('@'):
        with open(raw[1:], encoding='utf-8') as f:
            text = f.read()
    else:
        text = raw
    cdp, ws, tgt = await R.connect()
    print('type', json.dumps(await cdp.ev(TYPE_JS % json.dumps(text)), ensure_ascii=False))
    await asyncio.sleep(0.5)
    print('send', json.dumps(await cdp.ev(CLICK_SEND), ensure_ascii=False))
    t0 = time.time()
    for i in range(60):
        await asyncio.sleep(2)
        st = await cdp.ev(STATE_JS)
        print(i, json.dumps({'sid': st.get('sid'), 'send': st.get('send'), 'pause': st.get('pause'), 'tail': (st.get('bodyTail') or '')[-140:]}, ensure_ascii=False))
        if i > 2 and st.get('pause') == 0 and st.get('send') > 0 and ('OK' in (st.get('bodyTail') or '') or 'DONE' in (st.get('bodyTail') or '')):
            print('DONE after', round(time.time()-t0,1), 's')
            break
    await ws.close()

asyncio.run(main())
