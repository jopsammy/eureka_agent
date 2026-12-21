import sys, json, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages=[t for t in d if t.get("type")=="page" and "5173" in (t.get("url") or "")]
c=CDP(port=9333); c.ws=wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
js = r"""(() => {
  const asst = Array.from(document.querySelectorAll('.message.message-assistant'));
  return JSON.stringify(asst.map((m,i) => ({
    i,
    mdN: m.querySelectorAll('.markdown, .markdown-body, [class*="markdown"]').length,
    mdLen: Array.from(m.querySelectorAll('.markdown, .markdown-body, [class*="markdown"]')).map(e=>(e.innerText||'').trim().length),
    thinkN: m.querySelectorAll('.message-thought-container').length,
    innerLen: (m.innerText||'').length,
    head: (m.innerText||'').replace(/\s+/g,' ').slice(0,70)
  })));
})()"""
print(c.evaluate(js))
c.close()
