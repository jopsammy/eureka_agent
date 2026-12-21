"""Single-message smoke via native prompt injection (dev-51 cdp 9384).
Walls: step 10s, poll 30s, whole <=110s.
"""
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


res = {"text": TEXT, "session": SID, "steps": []}
msgs_pre = kernel_msgs()
res["kernel_msgs_pre"] = len(msgs_pre)

ws = connect(WS, open_timeout=10, close_timeout=3, max_size=16 * 1024 * 1024)
try:
    send(ws, "Runtime.enable")

    # locate composer
    info = ev(ws, """(() => {
      const ts = [...document.querySelectorAll('textarea')];
      return ts.map((t,i) => { const r=t.getBoundingClientRect(); return {i, w:r.width, h:r.height, ph:t.placeholder||'', vis:r.width>0&&r.height>0}; });
    })()""")
    res["textareas"] = info
    vis = [t for t in (info or []) if t.get("vis")]
    idx = max(vis, key=lambda t: t["w"] * t["h"])["i"] if vis else 0
    res["chosenIndex"] = idx

    injected = ev(ws, """(idx) => {
      const t = document.querySelectorAll('textarea')[idx];
      if (!t) return {ok:false};
      t.focus();
      const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
      setter.call(t, %s);
      t.dispatchEvent(new Event('input', {bubbles:true}));
      return {ok:true, value: t.value};
    }""" % json.dumps(TEXT))
    res["injected"] = injected
    res["steps"].append({"step": "inject", "ok": bool(injected and injected.get("ok"))})

    ev(ws, """(idx) => {
      const t = document.querySelectorAll('textarea')[idx];
      for (const type of ['keydown','keypress','keyup']) {
        t.dispatchEvent(new KeyboardEvent(type, {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true, cancelable:true}));
      }
      return true;
    }""")

    # poll DOM for our text
    t0 = time.monotonic()
    dom_hit = False
    while time.monotonic() - t0 < 20 and time.monotonic() < DEADLINE:
        time.sleep(1)
        n = ev(ws, "(() => (document.body.innerText.match(/SMOKE-RECOVERY-20261112/g)||[]).length)()")
        if isinstance(n, int) and n > 0:
            dom_hit = True
            break
    res["dom_hit"] = dom_hit
    res["steps"].append({"step": "dom_after_enter", "ok": dom_hit, "elapsedMs": int((time.monotonic() - t0) * 1000)})

    if not dom_hit:
        # fallback: click a send button
        clicked = ev(ws, """(() => {
          const btns = [...document.querySelectorAll('button')];
          const b = btns.find(x => /send|发送/i.test((x.getAttribute('aria-label')||'') + (x.title||'') + (x.className||'')));
          if (b) { b.click(); return true; }
          return false;
        })()""")
        res["fallbackClick"] = clicked
        t0 = time.monotonic()
        while time.monotonic() - t0 < 15 and time.monotonic() < DEADLINE:
            time.sleep(1)
            n = ev(ws, "(() => (document.body.innerText.match(/SMOKE-RECOVERY-20261112/g)||[]).length)()")
            if isinstance(n, int) and n > 0:
                dom_hit = True
                break
        res["dom_hit"] = dom_hit
        res["steps"].append({"step": "dom_after_click", "ok": dom_hit})
finally:
    try:
        ws.close()
    except Exception:
        pass

# kernel-side confirmation (poll <=40s)
msgs_post = msgs_pre
t0 = time.monotonic()
while time.monotonic() - t0 < 40 and time.monotonic() < DEADLINE:
    time.sleep(2)
    msgs_post = kernel_msgs()
    if len(msgs_post) > len(msgs_pre) and last_assistant(msgs_post):
        break

res["kernel_msgs_post"] = len(msgs_post)
res["kernel_grew"] = len(msgs_post) > len(msgs_pre)
res["kernel_last_assistant"] = last_assistant(msgs_post)
res["judgement"] = {
    "dom_hit": res.get("dom_hit"),
    "kernel_grew": res["kernel_grew"],
    "assistant_reply": bool(res["kernel_last_assistant"]),
    "PASS": bool(res.get("dom_hit")) and res["kernel_grew"] and bool(res["kernel_last_assistant"]),
}
with open(os.path.join(OUT, "smoke_single_message.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res["judgement"], ensure_ascii=False))
print("textareas:", res.get("textareas"))
print("kernel pre/post:", len(msgs_pre), len(msgs_post), "last:", (res.get("kernel_last_assistant") or "")[:120])
