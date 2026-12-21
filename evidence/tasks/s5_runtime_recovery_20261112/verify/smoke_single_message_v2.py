"""Single-message smoke v2: real CDP Input (insertText + Enter key events)."""
import json, os, sys, time, urllib.request
from websockets.sync.client import connect

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\verify"
WS = "ws://127.0.0.1:9384/devtools/page/7712AA6ED4CAE9E4572B7E33CDA4E86F"
SID = "ses_e31069a8fffePcWJCmcnlaDHWk"
TEXT = "SMOKE-RECOVERY-20261112 只回复 OK，不要调用工具。"
DEADLINE = time.monotonic() + 110
_id = 0


def send(ws, method, params=None, timeout=10):
    global _id
    _id += 1
    mid = _id
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout and time.monotonic() < DEADLINE:
        msg = json.loads(ws.recv(timeout=min(2, timeout)))
        if msg.get("id") == mid:
            return msg
    raise TimeoutError(method)


def ev(ws, expr):
    r = send(ws, "Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
    return r["result"]["result"].get("value")


def kernel_msgs():
    try:
        d = json.loads(urllib.request.urlopen("http://127.0.0.1:8770/api/session/%s/message" % SID, timeout=15).read())
        return d.get("data") or []
    except Exception as e:
        return [{"__err__": str(e)}]


def last_assistant(msgs):
    for m in reversed(msgs):
        if m.get("type") == "assistant":
            for part in m.get("content") or []:
                if part.get("type") == "text" and part.get("text"):
                    return part["text"][:200]
    return None


pre = kernel_msgs()
res = {"text": TEXT, "session": SID, "kernel_msgs_pre": len(pre)}

ws = connect(WS, open_timeout=10, close_timeout=3, max_size=16 * 1024 * 1024)
try:
    send(ws, "Runtime.enable")
    send(ws, "Input.enable") if False else None

    focus = ev(ws, """(() => {
      const ts=[...document.querySelectorAll('textarea')];
      const vis=ts.filter(t=>{const r=t.getBoundingClientRect();return r.width>0&&r.height>0;});
      const t=vis[0]||ts[0];
      if(!t) return null;
      t.focus();
      return {ph:t.placeholder||'', value:t.value, focused: document.activeElement===t};
    })()""")
    res["composer"] = focus

    send(ws, "Input.insertText", {"text": TEXT})
    time.sleep(0.3)
    res["afterInsert"] = ev(ws, "(() => { const t=[...document.querySelectorAll('textarea')].find(x=>x.getBoundingClientRect().height>10); return t? t.value : null; })()")

    send(ws, "Input.dispatchKeyEvent", {"type": "rawKeyDown", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "code": "Enter", "key": "Enter"})
    send(ws, "Input.dispatchKeyEvent", {"type": "char", "text": "\r", "unmodifiedText": "\r", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
    send(ws, "Input.dispatchKeyEvent", {"type": "keyUp", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "code": "Enter", "key": "Enter"})
    res["steps"] = [{"step": "insert_and_enter", "ok": True}]

    t0 = time.monotonic()
    dom_hit = False
    while time.monotonic() - t0 < 20 and time.monotonic() < DEADLINE:
        time.sleep(1)
        n = ev(ws, "(() => (document.body.innerText.match(/SMOKE-RECOVERY-20261112/g)||[]).length)()")
        if isinstance(n, int) and n > 0:
            dom_hit = True
            break
    res["dom_hit"] = dom_hit
    res["dom_elapsed_ms"] = int((time.monotonic() - t0) * 1000)

    post_txt = ev(ws, "(() => (document.body.innerText||'').slice(-600))()")
    res["dom_tail"] = post_txt
finally:
    try:
        ws.close()
    except Exception:
        pass

post = pre
t0 = time.monotonic()
while time.monotonic() - t0 < 40 and time.monotonic() < DEADLINE:
    time.sleep(2)
    post = kernel_msgs()
    if len(post) > len(pre) and last_assistant(post):
        break

res["kernel_msgs_post"] = len(post)
res["kernel_grew"] = len(post) > len(pre)
res["kernel_last_assistant"] = last_assistant(post)
res["judgement"] = {
    "dom_hit": dom_hit,
    "kernel_grew": res["kernel_grew"],
    "assistant_reply": bool(res["kernel_last_assistant"]),
    "PASS": bool(dom_hit) and res["kernel_grew"] and bool(res["kernel_last_assistant"]),
}
with open(os.path.join(OUT, "smoke_single_message_v2.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps({k: res[k] for k in ("dom_hit", "kernel_msgs_pre", "kernel_msgs_post", "kernel_grew", "kernel_last_assistant", "judgement")}, ensure_ascii=False))
print("composer:", json.dumps(res.get("composer"), ensure_ascii=False))
print("afterInsert:", json.dumps(res.get("afterInsert"), ensure_ascii=False))
