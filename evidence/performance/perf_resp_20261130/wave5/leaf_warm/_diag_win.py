import sys, json, time, urllib.request, ctypes
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
from websockets.sync.client import connect as wsconnect

# Win32 window state for Eureka window
user32 = ctypes.windll.user32
EnumWindows = user32.EnumWindows
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
IsWindowVisible = user32.IsWindowVisible
IsIconic = user32.IsIconic
GetWindowTextW = user32.GetWindowTextW
GetWindowTextLengthW = user32.GetWindowTextLengthW
hits = []
def cb(hwnd, lparam):
    n = GetWindowTextLengthW(hwnd)
    if n:
        buf = ctypes.create_unicode_buffer(n+1)
        GetWindowTextW(hwnd, buf, n+1)
        t = buf.value
        if "Eureka" in t or "eureka" in t:
            hits.append((hwnd, t, bool(IsWindowVisible(hwnd)), bool(IsIconic(hwnd))))
    return True
user32.EnumWindows(EnumWindowsProc(cb), 0)
print("eureka_windows:", [(t, vis, mini) for (_,t,vis,mini) in hits])

d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
pages=[t for t in d if t.get("type")=="page"]
print("targets:", [(p.get("url"), p.get("title")) for p in pages])
p=[t for t in pages if "127.0.0.1:5173" in (t.get("url") or "")][0]
c=CDP(port=9333); c.ws=wsconnect(p["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
c.send("Runtime.enable"); c.send("Page.enable")

c.evaluate("window.__st=0; (function(){const t0=performance.now();(function loop(){window.__st++;if(performance.now()-t0<1000)setTimeout(loop,0);})();})()")
c.evaluate("window.__mc=0; (function(){const ch=new MessageChannel(); ch.port1.onmessage=()=>{window.__mc++; ch.port2.postMessage(0);}; const t0=performance.now(); (function loop(){if(performance.now()-t0>1000)return; window.__mc++; ch.port2.postMessage(0);})();})()")
time.sleep(1.3)
print("setTimeout0_1s:", c.evaluate("window.__st"), "MessageChannel_1s:", c.evaluate("window.__mc"))
c.close()
