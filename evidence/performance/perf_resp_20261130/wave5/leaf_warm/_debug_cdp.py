import sys, json, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages = [t for t in d if t.get("type") == "page" and "5173" in (t.get("url") or "")]
print("pages:", [(p.get("url"), p.get("title")) for p in pages])
c = CDP(port=9333)
c.ws = wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
print("arith:", repr(c.evaluate("1+1")))
print("ready:", repr(c.evaluate("document.readyState")))
print("title:", repr(c.evaluate("document.title")))
print("asst:", repr(c.evaluate("document.querySelectorAll('.message.message-assistant').length")))
print("bodylen:", repr(c.evaluate("(document.body&&document.body.innerText||'').length")))
print("url:", repr(c.evaluate("location.href")))
c.close()
