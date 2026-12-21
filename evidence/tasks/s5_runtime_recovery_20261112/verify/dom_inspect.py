import json, os, sys, time
from websockets.sync.client import connect

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\verify"
WS = "ws://127.0.0.1:9384/devtools/page/7712AA6ED4CAE9E4572B7E33CDA4E86F"
_id = 0


def send(ws, method, params=None, timeout=10):
    global _id
    _id += 1
    mid = _id
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        msg = json.loads(ws.recv(timeout=min(2, timeout)))
        if msg.get("id") == mid:
            return msg
    raise TimeoutError(method)


JS = """(() => {
  const txt = document.body.innerText || '';
  const main = document.querySelector('#root');
  return {
    url: location.href,
    textLen: txt.length,
    text: txt.slice(0, 4000),
    html: (main ? main.innerHTML : '').slice(0, 6000),
    counts: {
      buttons: document.querySelectorAll('button').length,
      links: document.querySelectorAll('a').length,
      draggable: document.querySelectorAll('[draggable="true"]').length,
      dataInsp: document.querySelectorAll('[data-insp-path]').length,
      textarea: document.querySelectorAll('textarea').length,
      eurekaNodes: [...document.querySelectorAll('*')].filter(e => (e.textContent||'').trim()==='eureka').length
    }
  };
})()"""

ws = connect(WS, open_timeout=10, close_timeout=3, max_size=16 * 1024 * 1024)
try:
    send(ws, "Runtime.enable")
    ev = send(ws, "Runtime.evaluate", {"expression": JS, "returnByValue": True})
    v = ev["result"]["result"]["value"]
finally:
    try:
        ws.close()
    except Exception:
        pass

with open(os.path.join(OUT, "dom_inspect.json"), "w", encoding="utf-8") as f:
    json.dump(v, f, ensure_ascii=False, indent=2)

print("URL:", v["url"], "textLen:", v["textLen"], "counts:", v["counts"])
print("---- TEXT ----")
print(v["text"][:2500])
print("---- HTML(1200) ----")
print(v["html"][:1200])
