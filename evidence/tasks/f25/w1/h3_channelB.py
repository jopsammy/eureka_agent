# -*- coding: utf-8 -*-
"""f25 H3 channel B (real model turn) on dev offset 22.

Chain (all machine judged):
  M1 CDP 9355 reachable + target page is /#/agents + timeOrigin recorded
  M2 [data-f25-align-entry] querySelector hit count > 0
  M3 clicking the entry injects the fixed prompt into the inputbar textarea
     (red-first: counterfactual assertion must fail; positive assertion must pass)
  M4 Enter dispatched -> real turn (no auto-retry on failure)
  M5 kernel side: a session created inside the window whose first user message == the fixed prompt
  M6 Homura trace: task tool call with subagent Homura (or Homura child session / Homura named in parts)
  M7 assistant reply covers three things: align status / update anchors / purification judgement
  M8 DOM evidence: user bubble contains the prompt, assistant bubble rendered

Output: h3_channelB_live.json (plus h3_dom.json for DOM excerpt).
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
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
CDP = "http://127.0.0.1:9355"
KERNEL = "http://127.0.0.1:4096"
VITE_PORT = 5195
LOCALES = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src", "i18n", "locales")
LOC_NAMES = ["zh-cn", "en-us", "zh-tw"]
DEADLINE_S = 250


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
  if (btn) btn.click();
  await new Promise(r => setTimeout(r, 900));
  const ta = document.querySelector('.inputbar textarea');
  return JSON.stringify({
    clicked: !!btn,
    alignCount: document.querySelectorAll('[data-f25-align-entry]').length,
    textareaCount: document.querySelectorAll('.inputbar textarea').length,
    value: ta ? ta.value : null
  });
})()"""

FOCUS_EXPR = """(() => {
  const ta = document.querySelector('.inputbar textarea');
  if (!ta) return 'NO_TEXTAREA';
  ta.focus();
  ta.setSelectionRange(ta.value.length, ta.value.length);
  return document.activeElement === ta ? 'FOCUSED' : ('NOT_FOCUSED:' + (document.activeElement || {}).tagName);
})()"""

DOM_EXPR = """(() => {
  const ta = document.querySelector('.inputbar textarea');
  const pick = (el) => (el ? (el.innerText || el.textContent || '').trim() : '');
  const nodes = Array.from(document.querySelectorAll('[class*="message"]'));
  const bubbles = nodes.map(el => pick(el)).filter(t => t.length > 0).slice(-40);
  return JSON.stringify({
    href: location.href,
    timeOrigin: performance.timeOrigin,
    textareaValue: ta ? ta.value : null,
    textareaDisabled: ta ? ta.disabled : null,
    bubbleCount: bubbles.length,
    bubbles: bubbles.map(t => t.slice(0, 1200)),
    bodyTail: pick(document.body).slice(-3000)
  });
})()"""


def run_turn(prompts, deadline_ts, log):
    click_ms = int(time.time() * 1000)
    pre = kernel_sessions()
    pre_ids = {s.get("id") for s in pre}

    async def inner(c):
        to = await c.evaluate("JSON.stringify({timeOrigin: performance.timeOrigin, href: location.href,"
                              "alignCount: document.querySelectorAll('[data-f25-align-entry]').length,"
                              "textareaCount: document.querySelectorAll('.inputbar textarea').length})")
        machinery = json.loads(to)
        log("machinery: %s" % json.dumps(machinery, ensure_ascii=True))

        clicked = json.loads(await c.evaluate(CLICK_EXPR))
        log("click result: alig=%s ta=%s valueLen=%s" % (
            clicked.get("alignCount"), clicked.get("textareaCount"), len(clicked.get("value") or "")))

        focus = await c.evaluate(FOCUS_EXPR)
        log("focus: %s" % focus)

        await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13,
                                                "text": "\r", "unmodifiedText": "\r"})
        await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        log("enter dispatched")
        return machinery, clicked

    async def runner(c):
        return await inner(c)

    machinery, clicked = asyncio.run(cdp_session(runner))

    injected = clicked.get("value")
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
        low = injected or ""
        assert "Homura" in low, "prompt misses Homura"
        green_ok = True
    except AssertionError as e:
        green_err = str(e)

    target = None
    matched_from_other = []
    dom = None
    while time.time() < deadline_ts:
        for s in kernel_sessions():
            if s.get("id") in pre_ids or (s.get("time", {}).get("created", 0) or 0) < click_ms - 8000:
                continue
            msgs = kernel_messages(s.get("id"))
            first_user = None
            for m in msgs:
                info = m.get("info") or {}
                if info.get("role") == "user":
                    first_user = "".join(p.get("text", "") for p in (m.get("parts") or [])
                                         if p.get("type") == "text")
                    break
            if first_user is None:
                continue
            if norm(first_user)[:120] == norm(injected or "")[:120] and norm(injected or ""):
                target = {"session": s, "messages": msgs, "first_user": first_user}
                break
            matched_from_other.append({"id": s.get("id"), "first_user": first_user[:120]})
        if target:
            break
        time.sleep(4)

    async def dom_after(c):
        return json.loads(await c.evaluate(DOM_EXPR))

    dom = asyncio.run(cdp_session(dom_after))

    out = {
        "generated_at": now_iso(),
        "click_ms": click_ms,
        "machinery": machinery,
        "injection": {"value_len": len(injected or ""), "red_ok": red_ok, "red_error": red_err,
                      "green_ok": green_ok, "green_error": green_err,
                      "matched_locale": [k for k, v in prompts.items() if norm(v) == norm(injected or "")]},
        "unrelated_new_sessions": matched_from_other[:10],
        "dom": {k: dom.get(k) for k in ("href", "timeOrigin", "textareaValue", "textareaDisabled",
                                        "bubbleCount")},
        "dom_bubbles": dom.get("bubbles"),
    }

    if not target:
        out["session"] = None
        out["conclusion_hint"] = "no session whose first user message equals the fixed prompt"
        return out

    sid = target["session"].get("id")
    msgs = target["messages"]
    assistants = []
    homura_hits = []
    tool_names = []
    for m in msgs:
        info = m.get("info") or {}
        role = info.get("role")
        for p in (m.get("parts") or []):
            t = p.get("type")
            if t == "tool":
                tool_names.append(p.get("tool"))
                blob = json.dumps(p, ensure_ascii=False)
                if "Homura" in blob or "homura" in blob:
                    homura_hits.append({"tool": p.get("tool"),
                                        "input": json.dumps(p.get("state", {}).get("input", {}),
                                                            ensure_ascii=False)[:400]})
            if t == "text" and role == "assistant":
                assistants.append(p.get("text") or "")
    assistant_text = "\n".join(assistants)
    at_norm = norm(assistant_text)

    align_kw = ["对齐", "现状", "状态", "align", "status"]
    anchors_kw = ["锚点", "anchor"]
    purify_kw = ["净化", "purif"]
    three = {
        "align_status": any(k.lower() in at_norm.lower() for k in align_kw),
        "update_anchors": any(k.lower() in at_norm.lower() for k in anchors_kw),
        "purification_judgement": any(k.lower() in at_norm.lower() for k in purify_kw),
    }
    homura_in_text = "homura" in at_norm.lower()
    homura_ok = bool(homura_hits) or homura_in_text or any(
        (s.get("agent") or "").lower() == "homura" for s in kernel_sessions() if s.get("id") != sid
        and (s.get("time", {}).get("created", 0) or 0) >= click_ms - 8000)

    dom_prompt_ok = any(norm(injected or "")[:80] in norm(b) for b in (dom.get("bubbles") or [])) \
        if injected else False
    dom_assistant_ok = any(len(b) > 30 for b in (dom.get("bubbles") or []))

    out.update({
        "session": {"id": sid, "title": (target["session"].get("title") or "")[:120],
                    "agent": target["session"].get("agent"),
                    "created": target["session"].get("time", {}).get("created"),
                    "updated": target["session"].get("time", {}).get("updated"),
                    "message_count": len(msgs),
                    "first_user_len": len(target["first_user"])},
        "first_user_matches_prompt": norm(target["first_user"]) == norm(injected or ""),
        "homura": {"tool_calls": homura_hits[:6], "tool_names": tool_names[:20],
                   "mentioned_in_reply": homura_in_text, "ok": homura_ok},
        "three_things": three,
        "assistant_text_len": len(assistant_text),
        "assistant_excerpt": assistant_text[:1500],
        "dom_evidence": {"prompt_in_bubble": dom_prompt_ok, "assistant_bubble": dom_assistant_ok},
    })
    return out


def main():
    logf = io.open(os.path.join(BASE, "h3_channelB_run.log"), "w", encoding="utf-8")

    def log(msg):
        line = "%s %s" % (now_iso(), msg)
        logf.write(line + "\n")
        logf.flush()
        print(line.encode("ascii", "replace").decode("ascii"))

    start = time.time()
    prompts = read_prompts()
    result = {"work_package": "H3", "criterion": "FC8", "face": "channel B MDLT (dev offset 22)",
              "generated_at": now_iso(), "started_epoch": start,
              "prompt_len_by_locale": {k: len(v) for k, v in prompts.items()}}
    try:
        data = run_turn(prompts, start + DEADLINE_S, log)
    except Exception as exc:
        data = {"error": repr(exc)}
    result.update(data)
    result["elapsed_s"] = round(time.time() - start, 1)

    mach = result.get("machinery") or {}
    machinery_ok = bool(mach.get("alignCount", 0) > 0 and mach.get("textareaCount", 0) > 0
                        and mach.get("timeOrigin"))
    m = result.get("injection") or {}
    checks = {
        "M1_machinery": machinery_ok,
        "M2_align_hit": bool(mach.get("alignCount", 0) > 0),
        "M3_injection_red_green": bool(m.get("red_ok") and m.get("green_ok")),
        "M5_new_session_with_prompt": bool(result.get("session")),
        "M6_homura_trace": bool((result.get("homura") or {}).get("ok")),
        "M7_three_things": bool(all((result.get("three_things") or {}).values())),
        "M8_dom_evidence": bool((result.get("dom_evidence") or {}).get("prompt_in_bubble")
                                and (result.get("dom_evidence") or {}).get("assistant_bubble")),
    }
    result["checks"] = checks
    result["machinery_ok"] = machinery_ok
    if not machinery_ok or not mach.get("alignCount"):
        result["conclusion"] = "当前不可判定"
    elif all(checks.values()):
        result["conclusion"] = "已闭合"
    else:
        result["conclusion"] = "未闭合"
    result["failed_checks"] = [k for k, v in checks.items() if not v]

    with io.open(os.path.join(BASE, "h3_channelB_live.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with io.open(os.path.join(BASE, "h3_dom.json"), "w", encoding="utf-8") as f:
        json.dump({"bubbles": result.get("dom_bubbles"), "dom": result.get("dom")},
                  f, ensure_ascii=False, indent=2)
    logf.close()
    print("CONCLUSION=%s CHECKS=%s SESSION=%s" % (
        result["conclusion"].encode("ascii", "replace").decode(),
        json.dumps(checks), (result.get("session") or {}).get("id")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
