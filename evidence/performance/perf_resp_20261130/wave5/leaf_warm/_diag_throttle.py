import sys, json, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect
d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages=[t for t in d if t.get("type")=="page" and "127.0.0.1:5173" in (t.get("url") or "")]
c=CDP(port=9333); c.ws=wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")
print("hasFocus:", c.evaluate("document.hasFocus()"))
print("visibilityState:", c.evaluate("document.visibilityState"))
print("hidden:", c.evaluate("document.hidden"))
# rAF cadence over 1000ms
raf = c.evaluate(r"""(() => {
  window.__rafn = 0;
  const t0 = performance.now();
  function loop(){ window.__rafn++; if (performance.now()-t0 < 1000) requestAnimationFrame(loop); }
  requestAnimationFrame(loop);
  return 'started';
})()""")
print("raf:", raf)
time.sleep(1.3)
print("raf_count_1s:", c.evaluate("window.__rafn"))
# try focus emulation
try:
    print("focusEmu:", c.send("Emulation.setFocusEmulationEnabled", {"enabled": True}))
except Exception as e:
    print("focusEmu_err:", str(e)[:200])
try:
    print("lifecycle:", c.send("Page.setWebLifecycleState", {"state": "active"}))
except Exception as e:
    print("lifecycle_err:", str(e)[:200])
print("hasFocus2:", c.evaluate("document.hasFocus()"))
c.evaluate("window.__rafn=0; (function(){const t0=performance.now();(function loop(){window.__rafn++;if(performance.now()-t0<1000)requestAnimationFrame(loop);})();})()")
time.sleep(1.3)
print("raf_count_1s_after:", c.evaluate("window.__rafn"))
c.close()
