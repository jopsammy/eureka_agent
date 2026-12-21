"""Minimal CDP client (websockets.sync) - fallback after connect_over_cdp timeout.
Walls: per-command 10s, whole case <=120s, cleanup on exit.
"""
import json, os, sys, time

from websockets.sync.client import connect

OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\verify"
os.makedirs(OUT, exist_ok=True)
WS = "ws://127.0.0.1:9384/devtools/page/7712AA6ED4CAE9E4572B7E33CDA4E86F"
CMD_TIMEOUT = 10
DEADLINE = time.monotonic() + 110

_id = 0


def send(ws, method, params=None, timeout=CMD_TIMEOUT):
    global _id
    _id += 1
    mid = _id
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout and time.monotonic() < DEADLINE:
        raw = ws.recv(timeout=min(2, timeout))
        msg = json.loads(raw)
        if msg.get("id") == mid:
            return msg
    raise TimeoutError("cdp %s timeout" % method)


SNAP_JS = """(() => {
  const txt = document.body ? document.body.innerText : '';
  return {
    url: location.href,
    textLen: txt.length,
    text: txt.slice(0, 1200),
    draggables: document.querySelectorAll('[draggable="true"]').length,
    textareas: document.querySelectorAll('textarea').length,
    inspNodes: document.querySelectorAll('[data-insp-path]').length,
    hasEureka: /eureka/i.test(txt),
    timeOrigin: performance.timeOrigin
  };
})()"""

result = {"ws": WS, "steps": []}
ws = connect(WS, open_timeout=10, close_timeout=3, max_size=8 * 1024 * 1024)
try:
    send(ws, "Runtime.enable")
    send(ws, "Page.enable")

    pre = send(ws, "Runtime.evaluate", {"expression": SNAP_JS, "returnByValue": True})
    pre_val = pre["result"]["result"].get("value")
    result["preReload"] = pre_val
    result["steps"].append({"step": "pre_reload_snapshot", "ok": bool(pre_val), "ts": time.time()})

    send(ws, "Page.reload", {"ignoreCache": False})
    result["steps"].append({"step": "reload", "ok": True, "ts": time.time()})

    ok = False
    t0 = time.monotonic()
    post_val = None
    while time.monotonic() - t0 < 20 and time.monotonic() < DEADLINE:
        time.sleep(1.0)
        try:
            ev = send(ws, "Runtime.evaluate", {"expression": SNAP_JS, "returnByValue": True})
        except Exception:
            continue
        post_val = ev["result"]["result"].get("value")
        if post_val and post_val.get("hasEureka") and post_val.get("draggables", 0) > 0:
            ok = True
            break
    result["postReload"] = post_val
    result["steps"].append({"step": "poll_after_reload", "ok": ok, "elapsedMs": int((time.monotonic() - t0) * 1000)})
finally:
    try:
        ws.close()
    except Exception:
        pass

pre = result.get("preReload") or {}
post = result.get("postReload") or {}
result["judgement"] = {
    "pre_has_eureka": pre.get("hasEureka"),
    "pre_draggables": pre.get("draggables"),
    "post_has_eureka": post.get("hasEureka"),
    "post_draggables": post.get("draggables"),
    "post_textareas": post.get("textareas"),
    "red_side_observed": not bool(pre.get("hasEureka")),
    "green_side": bool(post.get("hasEureka")) and post.get("draggables", 0) > 0,
    "url": post.get("url"),
}
with open(os.path.join(OUT, "reload_and_read.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(json.dumps(result["judgement"], ensure_ascii=False))
print("PRE  text:", (pre.get("text") or "")[:300].replace("\n", " | "))
print("POST text:", (post.get("text") or "")[:300].replace("\n", " | "))
