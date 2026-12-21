"""Smoke v3: reload UI, open freshly created session, send 1 message via CDP Input, verify assistant."""
import json, os, sys, time, urllib.request
from websockets.sync.client import connect

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\verify"
WS = "ws://127.0.0.1:9384/devtools/page/7712AA6ED4CAE9E4572B7E33CDA4E86F"
AGENT = "agent_1794451268187_9satl97wt"
SESS = "session_1794475904664_l2f9r0gb0"
NAME = "RECOVERY-SMOKE-20261112"
TEXT = "SMOKE-EQUIV-20261112 只回复 OK，不要调用工具。"
API = "http://127.0.0.1:23384/v1/agents/%s/sessions/%s" % (AGENT, SESS)
HDR = {"Authorization": "Bearer cs-sk-REDACTED"}
DEADLINE = time.monotonic() + 110
_id = 0


def send(ws, m, p=None, timeout=10):
    global _id
    _id += 1
    mid = _id
    ws.send(json.dumps({"id": mid, "method": m, "params": p or {}}))
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout and time.monotonic() < DEADLINE:
        x = json.loads(ws.recv(timeout=min(2, timeout)))
        if x.get("id") == mid:
            return x
    raise TimeoutError(m)


def ev(ws, e):
    return send(ws, "Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True})["result"]["result"].get("value")


def cherry_session():
    req = urllib.request.Request(API, headers=HDR)
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def kernel_msgs(ksid):
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:8770/api/session/%s/message" % ksid, timeout=15).read())
    return d.get("data") or []


def last_assistant(msgs):
    for m in reversed(msgs):
        if m.get("type") == "assistant":
            for part in m.get("content") or []:
                if part.get("type") == "text" and part.get("text"):
                    return part["text"][:200]
    return None


res = {"session": SESS, "text": TEXT}
ws = connect(WS, open_timeout=10, close_timeout=3, max_size=16 * 1024 * 1024)
try:
    send(ws, "Runtime.enable")
    send(ws, "Page.enable")
    send(ws, "Page.reload", {"ignoreCache": False})
    res["steps"] = [{"step": "reload", "ok": True}]

    # wait for the new session to appear in the (agent) session list
    t0 = time.monotonic()
    found = False
    while time.monotonic() - t0 < 20 and time.monotonic() < DEADLINE:
        time.sleep(1)
        n = ev(ws, "(() => (document.body.innerText.match(/%s/g)||[]).length)()" % NAME)
        if isinstance(n, int) and n > 0:
            found = True
            break
    res["session_visible"] = found
    res["steps"].append({"step": "wait_session_visible", "ok": found, "elapsedMs": int((time.monotonic() - t0) * 1000)})

    if found:
        clicked = ev(ws, """(() => {
          const target = %s;
          const all = [...document.querySelectorAll('*')].filter(e => (e.textContent||'').trim() === target);
          if (!all.length) return {ok:false};
          const el = all[all.length-1];
          el.click();
          return {ok:true, tag: el.tagName};
        })()""" % json.dumps(NAME))
        res["clicked"] = clicked
        time.sleep(1.5)

    focus = ev(ws, """(() => {
      const ts=[...document.querySelectorAll('textarea')].filter(t=>{const r=t.getBoundingClientRect();return r.height>10;});
      const t=ts[0]; if(!t) return null; t.focus();
      return {ph:t.placeholder||'', focused: document.activeElement===t};
    })()""")
    res["composer"] = focus

    send(ws, "Input.insertText", {"text": TEXT})
    time.sleep(0.3)
    send(ws, "Input.dispatchKeyEvent", {"type": "rawKeyDown", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "code": "Enter", "key": "Enter"})
    send(ws, "Input.dispatchKeyEvent", {"type": "char", "text": "\r", "unmodifiedText": "\r", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
    send(ws, "Input.dispatchKeyEvent", {"type": "keyUp", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "code": "Enter", "key": "Enter"})

    t0 = time.monotonic()
    dom_hit = False
    while time.monotonic() - t0 < 20 and time.monotonic() < DEADLINE:
        time.sleep(1)
        n = ev(ws, "(() => (document.body.innerText.match(/SMOKE-EQUIV-20261112/g)||[]).length)()")
        if isinstance(n, int) and n > 0:
            dom_hit = True
            break
    res["dom_hit"] = dom_hit
    res["steps"].append({"step": "send", "ok": dom_hit, "elapsedMs": int((time.monotonic() - t0) * 1000)})
finally:
    try:
        ws.close()
    except Exception:
        pass

# resolve kernel session id and poll assistant
ksid = None
t0 = time.monotonic()
while time.monotonic() - t0 < 20 and time.monotonic() < DEADLINE:
    try:
        cs = cherry_session()
        ksid = cs.get("agent_session_id") or None
        if ksid:
            break
    except Exception:
        pass
    time.sleep(1)
res["kernel_session_id"] = ksid

msgs = []
t0 = time.monotonic()
while ksid and time.monotonic() - t0 < 45 and time.monotonic() < DEADLINE:
    try:
        msgs = kernel_msgs(ksid)
        if last_assistant(msgs):
            break
    except Exception as e:
        res["kernel_err"] = str(e)
    time.sleep(2)

res["kernel_msg_count"] = len(msgs)
res["kernel_last_assistant"] = last_assistant(msgs)
res["kernel_roles"] = [m.get("type") for m in msgs]
res["judgement"] = {
    "session_visible": found,
    "dom_hit": res.get("dom_hit"),
    "kernel_session_bound": bool(ksid),
    "assistant_reply": bool(res["kernel_last_assistant"]),
    "PASS": bool(found) and bool(res.get("dom_hit")) and bool(ksid) and bool(res["kernel_last_assistant"]),
}
with open(os.path.join(OUT, "smoke_v3_new_session.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res["judgement"], ensure_ascii=False))
print("roles:", res["kernel_roles"], "last:", (res["kernel_last_assistant"] or "")[:150])
