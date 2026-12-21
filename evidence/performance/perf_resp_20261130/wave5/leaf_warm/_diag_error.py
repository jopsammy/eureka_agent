"""Diagnose the actual SSE error payload for one turn (read-only tee)."""
import sys, json, time, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect

d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")]
c = CDP(port=9333)
c.ws = wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")

# install raw tee wrapping existing fetch (records raw data lines for /messages)
RAW = r"""(() => {
  if (window.__diag_wrapped) return 'already';
  window.__diag_wrapped = true;
  window.__diag_raw = [];
  const prev = window.fetch;
  window.fetch = async function(...args) {
    const resp = await prev.apply(this, args);
    try {
      const u = (typeof args[0] === 'string') ? args[0] : (args[0] && args[0].url) || '';
      if (u.includes('/messages')) {
        const clone = resp.clone();
        (async () => {
          const rd = clone.body.getReader(); const dec = new TextDecoder(); let buf = '';
          while (true) {
            const { value, done } = await rd.read(); if (done) break;
            buf += dec.decode(value, { stream: true }); let i;
            while ((i = buf.indexOf('\n\n')) >= 0) {
              const ev = buf.slice(0, i); buf = buf.slice(i + 2);
              window.__diag_raw.push({ t: performance.now(), raw: ev.slice(0, 1200) });
            }
          }
        })().catch((e)=>{ window.__diag_raw.push({t:performance.now(), raw:'STREAM_ERR '+String(e).slice(0,200)}); });
      }
    } catch(e) {}
    return resp;
  };
  return 'ok';
})()"""
print("raw tee:", c.evaluate(RAW))

SNAP = r"""(() => { const ta=document.querySelector('textarea'); const send=document.querySelector('[aria-label="发送"]'); const stop=document.querySelector('[aria-label="停止"]'); return JSON.stringify({send:!!send,stop:!!stop,taEmpty: ta?ta.value==='':true,asstN:document.querySelectorAll('.message.message-assistant').length,userN:document.querySelectorAll('.message.message-user').length}); })()"""
def snap(): return json.loads(c.evaluate(SNAP))

# wait idle
t0=time.time()
while time.time()-t0<20:
    s=snap()
    if s['send'] and not s['stop'] and s['taEmpty']:
        time.sleep(0.6)
        s2=snap()
        if s2['send'] and not s2['stop'] and s2['taEmpty']:
            break
    time.sleep(0.25)
print("idle:", snap())

c.evaluate("window.__diag_raw=[]")
prompt = "用一句话说明为什么需要独立的裁判。"
SET = r"""(() => { const el=document.querySelector('textarea'); el.focus(); const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value'); d.set.call(el,%s); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); return el.value.length; })()""" % json.dumps(prompt)
print("set:", c.evaluate(SET))
time.sleep(0.05)
pre=snap()
print("click:", c.evaluate("(() => { const i=document.querySelector('[aria-label=\"发送\"]'); if(!i) return 'none'; (i.closest('button')||i).click(); return 'ok'; })()"))
# wait submit
t0=time.time()
while time.time()-t0<3:
    s=snap()
    if s['userN']>pre['userN']: print("submitted at", round((time.time()-t0)*1000),"ms"); break
    time.sleep(0.1)
else:
    print("NOT submitted, snap:", snap())
# wait for error/done
t0=time.time()
while time.time()-t0<20:
    evs=json.loads(c.evaluate("JSON.stringify((window.__diag_raw||[]).map(x=>x.raw))").replace('\\\\','\\')) if False else None
    raw=json.loads(c.evaluate("JSON.stringify(window.__diag_raw||[])"))
    if any(('error' in r.get('raw','')[:200]) for r in raw):
        break
    time.sleep(0.3)
raw=json.loads(c.evaluate("JSON.stringify(window.__diag_raw||[])"))
print("RAW EVENT COUNT:", len(raw))
for r in raw[:12]:
    print("  ", r.get('raw','')[:500].replace('\n','\\n'))
c.close()
