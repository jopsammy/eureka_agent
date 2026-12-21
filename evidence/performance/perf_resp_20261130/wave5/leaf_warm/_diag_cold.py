"""Cold-session diagnostic: new session -> send -> capture raw SSE + assistant text + message DOM."""
import sys, json, time, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect

d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")]
c = CDP(port=9333)
c.ws = wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")

SNAP = r"""(() => { const ta=document.querySelector('textarea'); const send=document.querySelector('[aria-label="发送"]'); const stop=document.querySelector('[aria-label="停止"]'); return JSON.stringify({send:!!send,stop:!!stop,taEmpty: ta?ta.value==='':true,asstN:document.querySelectorAll('.message.message-assistant').length,userN:document.querySelectorAll('.message.message-user').length,msgN:document.querySelectorAll('.message').length}); })()"""
def snap(): return json.loads(c.evaluate(SNAP))

def wait_idle(max_s=20):
    t0=time.time()
    while time.time()-t0<max_s:
        s=snap()
        if s['send'] and not s['stop'] and s['taEmpty']:
            time.sleep(0.6)
            s2=snap()
            if s2['send'] and not s2['stop'] and s2['taEmpty']:
                return True
        time.sleep(0.25)
    return False

# raw tee
RAW = r"""(() => {
  if (window.__diag2) return 'already';
  window.__diag2 = true; window.__diag_raw = [];
  const prev = window.fetch;
  window.fetch = async function(...args) {
    const resp = await prev.apply(this, args);
    try {
      const u = (typeof args[0] === 'string') ? args[0] : (args[0] && args[0].url) || '';
      if (u.includes('/messages')) {
        const clone = resp.clone();
        (async () => {
          const rd = clone.body.getReader(); const dec = new TextDecoder(); let buf = '';
          while (true) { const {value,done}=await rd.read(); if(done)break; buf+=dec.decode(value,{stream:true}); let i;
            while((i=buf.indexOf('\n\n'))>=0){ const ev=buf.slice(0,i); buf=buf.slice(i+2); window.__diag_raw.push({t:performance.now(), raw:ev.slice(0,1500)}); } }
        })().catch((e)=>{ window.__diag_raw.push({t:performance.now(), raw:'STREAM_ERR '+String(e).slice(0,200)}); });
      }
    } catch(e){}
    return resp;
  };
  return 'ok';
})()"""
print("raw tee:", c.evaluate(RAW))

print("idle0:", wait_idle())
# new session
r = c.evaluate(r"""(() => { const btns=Array.from(document.querySelectorAll('button')); let b=btns.find(x=>(x.innerText||'').trim()==='添加会话')||btns.find(x=>(x.innerText||'').includes('添加会话')); if(!b) return 'nobtn'; b.click(); return 'clicked'; })()""")
print("new_session:", r)
time.sleep(1.2)
for t in ("keyDown","keyUp"):
    c.send("Input.dispatchKeyEvent", {"type": t, "key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
time.sleep(0.3)
print("idle1:", wait_idle())

c.evaluate("window.__diag_raw=[]")
prompt = "用一句话说明为什么需要独立的裁判。"
SET = r"""(() => { const el=document.querySelector('textarea'); el.focus(); const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value'); d.set.call(el,%s); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); return el.value.length; })()""" % json.dumps(prompt)
print("set:", c.evaluate(SET))
time.sleep(0.05)
pre=snap()
print("pre:", pre)
print("click:", c.evaluate("(() => { const i=document.querySelector('[aria-label=\"发送\"]'); if(!i) return 'none'; (i.closest('button')||i).click(); return 'ok'; })()"))
t0=time.time(); sub=False
while time.time()-t0<3:
    s=snap()
    if s['taEmpty'] and (s['asstN']>pre['asstN'] or s['userN']>pre['userN'] or s['msgN']>pre['msgN']):
        sub=True; break
    time.sleep(0.1)
print("submit_detected:", sub, "after", round((time.time()-t0)*1000),"ms", snap())
# wait until error/done or 20s
t0=time.time(); got=None
while time.time()-t0<22:
    raw=json.loads(c.evaluate("JSON.stringify(window.__diag_raw||[])"))
    for rr in raw:
        s=rr.get('raw','')
        if '"type":"error"' in s or '"type":"text-end"' in s or '[DONE]' in s:
            got=s[:60]; break
    if got: break
    time.sleep(0.3)
raw=json.loads(c.evaluate("JSON.stringify(window.__diag_raw||[])"))
print("RAW COUNT:", len(raw), "got:", got)
for rr in raw[:6]:
    print("  S:", rr.get('raw','')[:300].replace('\n','\\n'))
print("  ...")
for rr in raw[-4:]:
    print("  E:", rr.get('raw','')[:400].replace('\n','\\n'))
# assistant texts
txt = c.evaluate(r"""(() => { const a=Array.from(document.querySelectorAll('.message.message-assistant')); return JSON.stringify(a.map(e=>({cls:e.className, len:(e.innerText||'').length, txt:(e.innerText||'').slice(0,160)}))); })()""")
print("ASSISTANTS:", txt)
msgs = c.evaluate(r"""(() => { const a=Array.from(document.querySelectorAll('.message')); return JSON.stringify(a.map(e=>({cls:e.className.slice(0,60), len:(e.innerText||'').length, txt:(e.innerText||'').slice(0,80)}))); })()""")
print("MESSAGES:", msgs)
c.close()
