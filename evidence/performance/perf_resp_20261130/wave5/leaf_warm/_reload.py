import sys, json, time, base64, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
p=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")][0]
c=CDP(port=9333); c.ws=wsconnect(p["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
print("reload:", c.send("Page.reload", {"ignoreCache": False}))
time.sleep(6)
SNAP = r"""(() => { const ta=document.querySelector('textarea'); const send=document.querySelector('[aria-label="发送"]'); const stop=document.querySelector('[aria-label="停止"]'); return JSON.stringify({url:location.href, ready:document.readyState, asstN:document.querySelectorAll('.message.message-assistant').length, userN:document.querySelectorAll('.message.message-user').length, send:!!send, stop:!!stop, taEmpty: ta?ta.value==='':true, body:(document.body.innerText||'').replace(/\s+/g,' ').slice(0,180)}); })()"""
print("after reload:", c.evaluate(SNAP))
res = c.send("Page.captureScreenshot", {"format":"png"})
out = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave5\leaf_warm\_shot_reload.png"
open(out,"wb").write(base64.b64decode(res["data"]))
print("saved", out)
c.close()
