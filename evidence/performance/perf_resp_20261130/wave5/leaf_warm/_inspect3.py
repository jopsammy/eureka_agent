import sys, json, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")]
c=CDP(port=9333); c.ws=wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
js = r"""(() => {
  const vis = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const msgs = Array.from(document.querySelectorAll('[class*="message"]')).filter(e => /(^|\s)message(\s|$)/.test(e.className));
  const msgInfo = msgs.map(e => ({cls: String(e.className).slice(0,70), vis: vis(e), len:(e.innerText||'').length, head:(e.innerText||'').replace(/\s+/g,' ').slice(0,60)}));
  const thinkAny = Array.from(document.querySelectorAll('[class*="thought"], [class*="think"], [class*="reason"]')).map(e=>({cls:String(e.className).slice(0,70), vis:vis(e), len:(e.innerText||'').length}));
  let sid = null;
  try { const m = location.href.match(/session[/=]([A-Za-z0-9_\-]+)/); if (m) sid = m[1]; } catch(e){}
  return JSON.stringify({ url: location.href, sid, msgCount: msgs.length, msgInfo: msgInfo.slice(0,12), thinkAny: thinkAny.slice(0,12), bodyLen:(document.body.innerText||'').length });
})()"""
print(c.evaluate(js))
c.close()
