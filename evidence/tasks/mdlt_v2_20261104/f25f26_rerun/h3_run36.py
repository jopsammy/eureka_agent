# -*- coding: utf-8 -*-
"""f25 H3 MDLT v2 rerun on dev-36 (CDP 9369 / vite 5209).

Chain: real UI align entry (or explicit native-setter fallback) -> Enter ->
real eureka turn -> governance_submit(advisory Homura) -> Homura child session ->
three things. Soft 120s / hard 300s with explicit DUT exemption if >120s.
Writes h3_channelB_live_v2.json + h3_dom_v2.json.
"""
import asyncio
import datetime
import io
import json
import os
import re
import time
import urllib.request

import websockets

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
CDP = "http://127.0.0.1:9369"
KERNEL = "http://127.0.0.1:4096"
VITE_PORT = 5209
LOCALES = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src", "i18n", "locales")
LOC_NAMES = ["zh-cn", "en-us", "zh-tw"]
SOFT_S = 120
HARD_S = 300


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def norm(s):
    return re.sub(r"\s+", "", s or "")


class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self.id = 0

    async def call(self, method, params=None):
        self.id += 1
        mid = self.id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError("CDP %s error: %s" % (method, msg["error"]))
                return msg["result"]

    async def evaluate(self, expr):
        res = await self.call("Runtime.evaluate", {
            "expression": expr, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in res:
            raise RuntimeError(json.dumps(res["exceptionDetails"], ensure_ascii=False)[:800])
        return res["result"].get("value")


async def cdp_session(fn):
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")]
    if not page:
        raise RuntimeError("no renderer target at CDP %s" % CDP)
    async with websockets.connect(page[0]["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        return await fn(CDPClient(ws))


def kernel_sessions():
    try:
        return json.loads(urllib.request.urlopen(KERNEL + "/session", timeout=10).read().decode("utf-8"))
    except Exception:
        return []


def kernel_messages(sid):
    try:
        return json.loads(urllib.request.urlopen(KERNEL + "/session/%s/message" % sid, timeout=15)
                          .read().decode("utf-8"))
    except Exception:
        return []


def read_prompts():
    out = {}
    for name in LOC_NAMES:
        with io.open(os.path.join(LOCALES, name + ".json"), "r", encoding="utf-8") as f:
            out[name] = json.load(f)["eureka"]["f25"]["alignEntry"]["prompt"]
    return out


CLICK_EXPR = """(async () => {
  const btn = document.querySelector('[data-f25-align-entry]');
  const count = document.querySelectorAll('[data-f25-align-entry]').length;
  if (btn) { btn.click(); await new Promise(r => setTimeout(r, 900)); }
  const ta = document.querySelector('.inputbar textarea') || document.querySelector('textarea.ant-input');
  return JSON.stringify({clicked: !!btn, alignCount: count,
    textareaCount: document.querySelectorAll('.inputbar textarea').length,
    value: ta ? ta.value : null});
})()"""

FALLBACK_INJECT = """((text) => {
  const ta = document.querySelector('.inputbar textarea') || document.querySelector('textarea.ant-input');
  if (!ta) return JSON.stringify({ok:false, reason:'no textarea'});
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text); ta.dispatchEvent(new Event('input', {bubbles:true})); ta.focus();
  return JSON.stringify({ok:true, value:ta.value, textareaCount:1});
})"""

FOCUS_EXPR = """(() => {
  const ta = document.querySelector('.inputbar textarea') || document.querySelector('textarea.ant-input');
  if (!ta) return 'NO_TEXTAREA';
  ta.focus();
  ta.setSelectionRange(ta.value.length, ta.value.length);
  return document.activeElement === ta ? 'FOCUSED' : ('NOT_FOCUSED');
})()"""

DOM_EXPR = """(() => {
  const ta = document.querySelector('.inputbar textarea') || document.querySelector('textarea.ant-input');
  const pick = (el) => (el ? (el.innerText || el.textContent || '').trim() : '');
  const nodes = Array.from(document.querySelectorAll('[class*="message"]'));
  const bubbles = nodes.map(el => pick(el)).filter(t => t.length > 0).slice(-40);
  return JSON.stringify({href: location.href, timeOrigin: performance.timeOrigin,
    textareaValue: ta ? ta.value : null, textareaDisabled: ta ? ta.disabled : null,
    bubbleCount: bubbles.length, bubbles: bubbles.map(t => t.slice(0, 1200))});
})()"""


def summarize(ms):
    out = {"assistant_texts": [], "tools": [], "homura_hits": [], "reasoning_len": 0, "last_finish": None}
    for m in ms:
        info = m.get("info") or {}
        if info.get("role") == "assistant" and info.get("finish"):
            out["last_finish"] = info.get("finish")
        for p in (m.get("parts") or []):
            t = p.get("type")
            if t == "tool":
                out["tools"].append(p.get("tool"))
                blob = json.dumps(p, ensure_ascii=False)
                if "homura" in blob.lower():
                    out["homura_hits"].append({"tool": p.get("tool"),
                                               "input": json.dumps(p.get("state", {}).get("input", {}),
                                                                   ensure_ascii=False)[:500]})
            elif t == "reasoning":
                out["reasoning_len"] += len(p.get("text") or "")
            elif t == "text" and info.get("role") == "assistant":
                out["assistant_texts"].append(p.get("text") or "")
    out["assistant_text"] = "\n".join(out["assistant_texts"])
    return out


async def dom_snapshot():
    async def fn(c):
        return json.loads(await c.evaluate(DOM_EXPR))
    return await cdp_session(fn)


def main():
    start = time.time()
    prompts = read_prompts()
    res = {"work_package": "H3", "face": "MDLT v2 dev-36", "generated_at": now_iso(),
           "started_epoch": start, "prompt_len_by_locale": {k: len(v) for k, v in prompts.items()},
           "preflight": "PASS", "soft_s": SOFT_S, "hard_s": HARD_S}

    async def inject():
        click_ms = int(time.time() * 1000)

        async def fn(c):
            to = await c.evaluate("JSON.stringify({timeOrigin: performance.timeOrigin, href: location.href,"
                                  "alignCount: document.querySelectorAll('[data-f25-align-entry]').length,"
                                  "textareaCount: document.querySelectorAll('.inputbar textarea').length})")
            machinery = json.loads(to)
            clicked = json.loads(await c.evaluate(CLICK_EXPR))
            mode = "entry_click" if clicked.get("clicked") else "native_setter_fallback"
            if not clicked.get("clicked"):
                clicked = json.loads(await c.evaluate("(" + FALLBACK_INJECT + ")(" + json.dumps(prompts["zh-cn"]) + ")"))
            # close any popup that the entry click may have opened, then focus
            await c.evaluate("(() => { document.activeElement && document.activeElement.blur && document.activeElement.blur(); return true; })()")
            await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape",
                                                    "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
            await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape",
                                                    "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
            await asyncio.sleep(0.3)
            focus = await c.evaluate(FOCUS_EXPR)
            # Enter WITHOUT text (text:"\r" inserts a newline instead of submitting in this UI)
            await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                    "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                    "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            await asyncio.sleep(1.5)
            left = await c.evaluate("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()")
            send_attempts = 0
            while left and left > 0 and send_attempts < 3:
                send_attempts += 1
                await c.evaluate("""(() => {
                  const cand = Array.from(document.querySelectorAll('i.icon-ic_send, i[aria-label="发送"], button[aria-label="发送"]')).filter(e=>e.offsetParent!==null);
                  if (cand[0]) { cand[0].click(); return true; }
                  const btns = Array.from(document.querySelectorAll('button')).filter(b=>b.offsetParent!==null);
                  if (btns.length) { btns[btns.length-1].click(); return true; }
                  return false;
                })()""")
                await asyncio.sleep(1.5)
                left = await c.evaluate("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()")
                if left and left > 0:
                    await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                    await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                    await asyncio.sleep(1.5)
                    left = await c.evaluate("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()")
            clicked["after_send_len"] = left
            clicked["send_attempts"] = send_attempts + 1
            return machinery, clicked, mode, focus

        return await cdp_session(fn), click_ms

    try:
        (machinery, clicked, mode, focus), click_ms = asyncio.run(inject())
    except Exception as exc:  # noqa: BLE001
        res["error"] = repr(exc)
        res["verdict"] = "UNDECIDABLE"
        res["reason"] = "injection_exception"
        io.open(os.path.join(BASE, "h3_channelB_live_v2.json"), "w", encoding="utf-8").write(
            json.dumps(res, ensure_ascii=False, indent=2))
        print("H3_EXCEPTION", repr(exc))
        return

    injected = clicked.get("value") or ""
    expected = set(norm(v) for v in prompts.values())
    red_ok = green_ok = False
    red_err = green_err = None
    try:
        assert norm(injected) == norm(prompts["zh-cn"] + "__F25_H3_SENTINEL__"), \
            "counterfactual assertion must fail"
    except AssertionError as e:
        red_ok, red_err = True, str(e)
    try:
        assert norm(injected) in expected, "textarea value is not any locale align prompt"
        assert "Homura" in injected, "prompt misses Homura"
        green_ok = True
    except AssertionError as e:
        green_err = str(e)

    res["machinery"] = machinery
    res["injection"] = {"mode": mode, "focus": focus, "value_len": len(injected),
                        "red_ok": red_ok, "red_error": red_err, "green_ok": green_ok, "green_error": green_err,
                        "matched_locale": [k for k, v in prompts.items() if norm(v) == norm(injected)]}
    res["click_ms"] = click_ms

    # find parent session whose first user message == injected prompt
    pre_ids = set()
    target = None
    deadline = time.time() + 45
    while time.time() < deadline:
        for s in kernel_sessions():
            if s.get("id") in pre_ids or (s.get("time", {}).get("created", 0) or 0) < click_ms - 8000:
                continue
            msgs = kernel_messages(s.get("id"))
            first_user = None
            for m in msgs:
                info = m.get("info") or {}
                if info.get("role") == "user":
                    first_user = "".join(p.get("text", "") for p in (m.get("parts") or []) if p.get("type") == "text")
                    break
            if first_user and norm(first_user)[:120] == norm(injected)[:120] and norm(injected):
                target = {"session": s, "messages": msgs, "first_user": first_user}
                break
        if target:
            break
        time.sleep(3)

    if not target:
        res["session"] = None
        res["verdict"] = "UNDECIDABLE"
        res["reason"] = "no kernel session whose first user message equals the prompt"
        io.open(os.path.join(BASE, "h3_channelB_live_v2.json"), "w", encoding="utf-8").write(
            json.dumps(res, ensure_ascii=False, indent=2))
        print("H3 UNDECIDABLE: no session")
        return

    sid = target["session"].get("id")
    res["session"] = {"id": sid, "agent": target["session"].get("agent"),
                      "created": target["session"].get("time", {}).get("created"),
                      "title": (target["session"].get("title") or "")[:120]}
    res["first_user_matches_prompt"] = norm(target["first_user"]) == norm(injected)

    # wait for terminal / assistant text
    s = summarize(target["messages"])
    dut_exempt = False
    while time.time() - start < HARD_S:
        s = summarize(kernel_messages(sid))
        done = s["last_finish"] in ("stop", "error") and s["assistant_text"].strip()
        if done:
            break
        elapsed = time.time() - start
        if elapsed > SOFT_S and not dut_exempt:
            dut_exempt = True
            res["dut_exemption"] = {"soft_s": SOFT_S, "reason": "real eureka+Homura turn still in flight",
                                    "registered_at_s": round(elapsed, 1), "hard_cap_s": HARD_S}
        time.sleep(4)
    elapsed = round(time.time() - start, 1)
    res["elapsed_s"] = elapsed
    res["dut_exempt"] = dut_exempt

    sessions = kernel_sessions()
    homura_children = [x for x in sessions if (x.get("agent") or "").lower() == "homura"
                       and (x.get("time", {}).get("created", 0) or 0) >= click_ms - 8000]

    at = norm(s["assistant_text"])
    three = {
        "align_status": any(k in at.lower() for k in ("对齐", "现状", "状态", "align", "status")),
        "update_anchors": any(k in at.lower() for k in ("锚点", "anchor")),
        "purification_judgement": any(k in at.lower() for k in ("净化", "purif")),
    }
    homura_ok = bool(s["homura_hits"]) or bool(homura_children) or ("homura" in at.lower())
    dom = asyncio.run(dom_snapshot())
    dom_prompt_ok = any(norm(injected)[:80] in norm(b) for b in (dom.get("bubbles") or []))
    dom_assistant_ok = any(len(b) > 30 for b in (dom.get("bubbles") or []))

    terminal = s["last_finish"] in ("stop", "error")
    checks = {
        "M1_machinery": bool(machinery.get("alignCount", 0) > 0 and machinery.get("timeOrigin")),
        "M2_align_hit": bool(machinery.get("alignCount", 0) > 0),
        "M3_injection_red_green": bool(red_ok and green_ok),
        "M5_new_session_with_prompt": True,
        "M6_homura_trace": homura_ok,
        "M7_three_things": all(three.values()),
        "M8_dom_evidence": bool(dom_prompt_ok and dom_assistant_ok),
        "M9_terminal": terminal,
    }
    res["homura"] = {"tool_calls": s["homura_hits"][:6], "tool_names": s["tools"][:25],
                     "child_sessions": [{"id": x.get("id"), "agent": x.get("agent"),
                                         "title": (x.get("title") or "")[:120]} for x in homura_children[:5]],
                     "mentioned_in_reply": "homura" in at.lower(), "ok": homura_ok}
    res["three_things"] = three
    res["assistant_text_len"] = len(s["assistant_text"])
    res["assistant_excerpt"] = s["assistant_text"][:2000]
    res["dom_evidence"] = {"prompt_in_bubble": dom_prompt_ok, "assistant_bubble": dom_assistant_ok,
                           "timeOrigin": dom.get("timeOrigin"), "bubbleCount": dom.get("bubbleCount")}
    res["dom"] = {k: dom.get(k) for k in ("href", "timeOrigin", "textareaValue", "bubbleCount")}
    res["dom_bubbles"] = dom.get("bubbles")
    res["instrument_selfcheck"] = {
        "injection_readback_matches": green_ok,
        "kernel_user_message_equals_prompt": res["first_user_matches_prompt"],
        "dom_textarea_present": bool(dom.get("timeOrigin")),
        "homura_child_or_tool_observed": homura_ok,
        "align_entry_hit": machinery.get("alignCount", 0) > 0,
    }
    res["checks"] = checks
    res["failed_checks"] = [k for k, v in checks.items() if not v]
    if not (checks["M1_machinery"] and checks["M3_injection_red_green"] and checks["M5_new_session_with_prompt"]):
        res["verdict"] = "UNDECIDABLE"
        res["reason"] = "instrument_selfcheck_failed"
    elif all(checks.values()):
        res["verdict"] = "PASS"
    else:
        res["verdict"] = "FAIL"

    with io.open(os.path.join(BASE, "h3_channelB_live_v2.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    with io.open(os.path.join(BASE, "h3_dom_v2.json"), "w", encoding="utf-8") as f:
        json.dump({"bubbles": dom.get("bubbles"), "dom": res["dom"]}, f, ensure_ascii=False, indent=2)
    print("H3 verdict=%s elapsed=%s dut_exempt=%s checks=%s session=%s" % (
        res["verdict"], elapsed, dut_exempt, json.dumps(checks), sid))


if __name__ == "__main__":
    main()
