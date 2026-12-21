import sys, json, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")]
c=CDP(port=9333); c.ws=wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
SNAP = r"""(() => { const a=document.querySelectorAll('.message.message-assistant').length; const u=document.querySelectorAll('.message.message-user').length; const ta=document.querySelector('textarea'); const send=document.querySelector('[aria-label="发送"]'); const stop=document.querySelector('[aria-label="停止"]'); return JSON.stringify({asstN:a,userN:u,taEmpty:ta?ta.value==='':true,send:!!send,stop:!!stop,dialogs:document.querySelectorAll('[role="dialog"], .ant-modal, .ant-dropdown').length, body:(document.body.innerText||'').replace(/\s+/g,' ').slice(0,140)}); })()"""
def snap(): return json.loads(c.evaluate(SNAP))
print("before:", snap())
# enumerate buttons with text/aria containing 会话/添加/plus/新建
btns = c.evaluate(r"""(() => { const b=Array.from(document.querySelectorAll('button,[role="button"],a')); return JSON.stringify(b.map(e=>({t:(e.innerText||'').trim().slice(0,12), aria:e.getAttribute('aria-label'), title:e.getAttribute('title')})).filter(x=>x.t||x.aria).slice(0,60)); })()""")
print("buttons:", btns)
print("click:", c.evaluate(r"""(() => { const btns=Array.from(document.querySelectorAll('button')); let b=btns.find(x=>(x.innerText||'').trim()==='添加会话')||btns.find(x=>(x.innerText||'').includes('添加会话')); if(!b) return 'nobtn'; b.click(); return 'clicked'; })()"""))
for i in range(4):
    time.sleep(0.6)
    print("after", i, snap())
c.close()
