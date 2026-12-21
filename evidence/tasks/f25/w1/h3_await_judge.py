# -*- coding: utf-8 -*-
"""f25 H3 channel B — wait for the in-flight turn to finish, then re-judge M6/M7/M8."""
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
SID = "ses_e63bbc602ffet7s8frZGcdTqUZ"
KERNEL = "http://127.0.0.1:4096"
CDP = "http://127.0.0.1:9355"
VITE_PORT = 5195
DEADLINE_S = 220


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def norm(s):
    return re.sub(r"\s+", "", s or "")


def msgs(sid):
    return json.loads(urllib.request.urlopen(KERNEL + "/session/%s/message" % sid, timeout=20)
                      .read().decode("utf-8"))


def summarize(ms):
    out = {"assistant_texts": [], "tools": [], "homura_hits": [], "reasoning_len": 0}
    for m in ms:
        info = m.get("info") or {}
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
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")]
    if not page:
        raise RuntimeError("no target page")
    expr = """(() => {
      const pick = (el) => (el ? (el.innerText || el.textContent || '').trim() : '');
      const bubbles = Array.from(document.querySelectorAll('[class*="message"]')).map(pick)
        .filter(t => t.length > 0).slice(-30);
      const ta = document.querySelector('.inputbar textarea');
      return JSON.stringify({href: location.href, timeOrigin: performance.timeOrigin,
        textareaValue: ta ? ta.value : null, bubbleCount: bubbles.length, bubbles: bubbles});
    })()"""
    async with websockets.connect(page[0]["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True,
                                             "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                r = m["result"]
                if "exceptionDetails" in r:
                    raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:500])
                return json.loads(r["result"]["value"])


def main():
    start = time.time()
    deadline = start + DEADLINE_S
    log = []
    s = None
    while time.time() < deadline:
        s = summarize(msgs(SID))
        if s["assistant_text"].strip():
            break
        time.sleep(5)
    elapsed = round(time.time() - start, 1)
    s = summarize(msgs(SID))
    dom = asyncio.run(dom_snapshot())

    at = norm(s["assistant_text"])
    three = {
        "align_status": any(k in at.lower() for k in ("对齐", "现状", "状态", "align", "status")),
        "update_anchors": any(k in at.lower() for k in ("锚点", "anchor")),
        "purification_judgement": any(k in at.lower() for k in ("净化", "purif")),
    }
    homura_ok = bool(s["homura_hits"]) or ("homura" in at.lower()) or ("homura" in norm(
        " ".join(str(t) for t in s["tools"])).lower())
    dom_assistant = any(len(b) > 30 for b in dom.get("bubbles") or [])

    path = os.path.join(BASE, "h3_channelB_live.json")
    with io.open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["await"] = {"waited_s": elapsed, "poll_deadline_s": DEADLINE_S,
                     "assistant_text_len": len(s["assistant_text"]),
                     "reasoning_len": s["reasoning_len"], "tools": s["tools"][:20],
                     "finished_at": now_iso()}
    data["homura"] = {"tool_calls": s["homura_hits"][:6], "tool_names": s["tools"][:20],
                      "mentioned_in_reply": "homura" in at.lower(), "ok": homura_ok}
    data["three_things"] = three
    data["assistant_text_len"] = len(s["assistant_text"])
    data["assistant_excerpt"] = s["assistant_text"][:2000]
    data["dom_evidence"] = {
        "prompt_in_bubble": any("homura" in (b or "").lower() and len(b) > 40
                                for b in (dom.get("bubbles") or [])),
        "assistant_bubble": dom_assistant}
    data["dom"] = {k: dom.get(k) for k in ("href", "timeOrigin", "textareaValue", "bubbleCount")}
    data["dom_bubbles"] = dom.get("bubbles")

    checks = data.get("checks") or {}
    checks["M6_homura_trace"] = homura_ok
    checks["M7_three_things"] = all(three.values())
    checks["M8_dom_evidence"] = bool(dom_assistant)
    data["checks"] = checks
    data["failed_checks"] = [k for k, v in checks.items() if not v]
    data["conclusion"] = "已闭合" if all(checks.values()) else (
        "当前不可判定" if not data.get("machinery_ok") else "未闭合")
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with io.open(os.path.join(BASE, "h3_dom.json"), "w", encoding="utf-8") as f:
        json.dump({"bubbles": dom.get("bubbles"), "dom": data["dom"]}, f, ensure_ascii=False, indent=2)

    print("waited_s=%s text_len=%s tools=%s" % (elapsed, len(s["assistant_text"]),
                                                json.dumps(s["tools"][:10])))
    print("three=%s homura=%s" % (json.dumps(three), homura_ok))
    print("excerpt_ascii=%s" % s["assistant_text"][:600].encode("unicode_escape").decode("ascii")[:1200])
    print("CONCLUSION=%s FAILED=%s" % (data["conclusion"].encode("ascii", "replace").decode(),
                                       json.dumps(data["failed_checks"])))


if __name__ == "__main__":
    main()
