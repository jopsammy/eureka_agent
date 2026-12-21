"""Read-only DOM inspection of the 5173 #/agents page (no product code touched)."""
import sys, json, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect

d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")]
assert pages, "no #/agents target"
c = CDP(port=9333)
c.ws = wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.cur_url = pages[0].get("url")
c.send("Runtime.enable"); c.send("Page.enable")

info = c.evaluate(r"""(() => {
  const q = s => Array.from(document.querySelectorAll(s));
  const asst = q('.message.message-assistant');
  const user = q('.message.message-user');
  const ta = document.querySelector('textarea');
  const send = document.querySelector('[aria-label="发送"]');
  const stop = document.querySelector('[aria-label="停止"]');
  const last = asst[asst.length-1] || null;
  return JSON.stringify({
    url: location.href,
    timeOrigin: performance.timeOrigin,
    asstN: asst.length, userN: user.length,
    hasTextarea: !!ta, taValueLen: ta ? ta.value.length : -1,
    send: !!send, stop: !!stop,
    thinkAll: q('.message-thought-container').length,
    lastAsst: last ? { innerLen: (last.innerText||'').length, think: last.querySelectorAll('.message-thought-container').length } : null,
    ariaLabels: q('[aria-label]').map(e=>e.getAttribute('aria-label')).slice(0,40),
    textareas: q('textarea').map(e=>({ph:e.getAttribute('placeholder'), cls:(e.className||'').slice(0,40)})),
  });
})()""")
print(info)
c.close()
