import sys, json, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
p=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")][0]
c=CDP(port=9333); c.ws=wsconnect(p["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
INSPECT = r"""(() => {
  const i=document.querySelector('[aria-label="发送"]');
  if(!i) return JSON.stringify({none:true});
  const b=i.closest('button')||i;
  return JSON.stringify({
    tag:i.tagName, isButton:i.tagName==='BUTTON', cls:String(i.className).slice(0,60),
    iDisabled: i.disabled===true, iAriaDisabled: i.getAttribute('aria-disabled'),
    bTag:b.tagName, bDisabled: b.disabled===true, bAriaDisabled:b.getAttribute('aria-disabled'),
    bPointer: getComputedStyle(b).pointerEvents, bOpacity: getComputedStyle(b).opacity,
    bRect: (()=>{const r=b.getBoundingClientRect(); return {w:Math.round(r.width),h:Math.round(r.height),x:Math.round(r.x),y:Math.round(r.y)};})()
  });
})()"""
def ins(): return c.evaluate(INSPECT)
print("no-text:", ins())
# set text
c.evaluate(r"""(() => { const el=document.querySelector('textarea'); el.focus(); const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value'); d.set.call(el,'技术探针测试'); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); return el.value; })()""")
for k in range(6):
    time.sleep(0.15)
    print("with-text t=%.2f:"%(k*0.15), ins())
# clear
c.evaluate(r"""(() => { const el=document.querySelector('textarea'); const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value'); d.set.call(el,''); el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); return 0; })()""")
print("cleared")
c.close()
