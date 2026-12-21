import sys, json, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")]
c=CDP(port=9333); c.ws=wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
def raf():
    c.evaluate("window.__rafn=0; (function(){const t0=performance.now();(function loop(){window.__rafn++;if(performance.now()-t0<1000)requestAnimationFrame(loop);})();})()")
    time.sleep(1.2)
    return c.evaluate("window.__rafn")
print("before raf:", raf())
try:
    print("bringToFront:", c.send("Page.bringToFront", {}))
except Exception as e:
    print("bringToFront_err:", str(e)[:200])
time.sleep(0.8)
print("after bringToFront raf:", raf())
print("hasFocus:", c.evaluate("document.hasFocus()"), "vis:", c.evaluate("document.visibilityState"))
c.close()
