import sys, json, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
p=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")][0]
c=CDP(port=9333); c.ws=wsconnect(p["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
def snap():
    return json.loads(c.evaluate(r"""(() => { const ta=document.querySelector('textarea'); const send=document.querySelector('[aria-label="发送"]'); const stop=document.querySelector('[aria-label="停止"]'); return JSON.stringify({send:!!send,stop:!!stop,sendDisabled: send?send.getAttribute('aria-disabled')==='true':true,taEmpty: ta?ta.value==='':true,asstN:document.querySelectorAll('.message.message-assistant').length}); })()"""))
print("start:", snap())
# put a probe text via native setter + input
c.evaluate(r"""(() => { const el=document.querySelector('textarea'); if(!el)return 'no'; el.focus(); const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value'); d.set.call(el,'解锁探测'); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); return el.value; })()""")
t0=time.time(); unlocked=False
while time.time()-t0<45:
    s=snap()
    if not s['sendDisabled']:
        unlocked=True; break
    time.sleep(1.0)
print("unlock after %.1fs:"%(time.time()-t0), unlocked, "snap:", snap())
# clear
c.evaluate(r"""(() => { const el=document.querySelector('textarea'); const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value'); d.set.call(el,''); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); return 0; })()""")
print("cleared:", snap())
c.close()
