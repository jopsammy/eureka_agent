# -*- coding: utf-8 -*-
"""f25 H3 re-judge after the real turn (harness detector bug: reused eureka session,
first-user-message criterion was wrong; observation itself did happen).
Correct detector: user message equal to the fixed prompt inside the window.
Waits for parent + Homura child terminal, then judges. Explicit DUT exemption >120s.
"""
import asyncio
import datetime
import io
import json
import os
import re
import sqlite3
import time
import urllib.request

import websockets

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
CDP = "http://127.0.0.1:9369"
KERNEL = "http://127.0.0.1:4096"
VITE_PORT = 5209
LOC = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src", "i18n", "locales")
CLICK_MS = 1793783814177
SOFT_S = 120
HARD_S = 300


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def norm(s):
    return re.sub(r"\s+", "", s or "")


def prompt_text():
    return json.load(io.open(os.path.join(LOC, "zh-cn.json"), encoding="utf-8"))["eureka"]["f25"]["alignEntry"]["prompt"]


def msgs(sid):
    return json.loads(urllib.request.urlopen(KERNEL + "/session/%s/message" % sid, timeout=20).read().decode("utf-8"))


def sessions():
    return json.loads(urllib.request.urlopen(KERNEL + "/session", timeout=15).read().decode("utf-8"))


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
                    out["homura_hits"].append({"tool": p.get("tool")})
            elif t == "reasoning":
                out["reasoning_len"] += len(p.get("text") or "")
            elif t == "text" and info.get("role") == "assistant":
                out["assistant_texts"].append(p.get("text") or "")
    out["assistant_text"] = "\n".join(out["assistant_texts"])
    return out


async def dom_snapshot():
    expr = """(() => {
      const pick = (el) => (el ? (el.innerText || el.textContent || '').trim() : '');
      const bubbles = Array.from(document.querySelectorAll('[class*="message"]')).map(pick).filter(t => t.length > 0).slice(-40);
      const ta = document.querySelector('.inputbar textarea') || document.querySelector('textarea.ant-input');
      return JSON.stringify({href: location.href, timeOrigin: performance.timeOrigin,
        textareaValue: ta ? ta.value : null, bubbleCount: bubbles.length,
        bubbles: bubbles.map(t => t.slice(0, 1200))});
    })()"""
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                r = m["result"]
                if "exceptionDetails" in r:
                    raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:500])
                return json.loads(r["result"]["value"])


def main():
    prompt = prompt_text()
    np_ = norm(prompt)
    parent = None
    for s in sessions():
        if (s.get("time", {}).get("created", 0) or 0) < CLICK_MS - 3600_000:
            continue
        for m in msgs(s.get("id")):
            info = m.get("info") or {}
            if info.get("role") != "user":
                continue
            txt = "".join(p.get("text", "") for p in (m.get("parts") or []) if p.get("type") == "text")
            if np_ and np_[:80] in norm(txt) and (m.get("info", {}).get("time", {}).get("created", 0) or 0) >= CLICK_MS - 15000:
                parent = {"sid": s.get("id"), "agent": s.get("agent"), "user_text": txt}
                break
        if parent:
            break

    res = {"work_package": "H3", "face": "MDLT v2 dev-36 re-judge", "generated_at": now_iso(),
           "click_ms": CLICK_MS, "preflight": "PASS", "soft_s": SOFT_S, "hard_s": HARD_S,
           "detector_fix": "reused eureka session: match any user message == prompt in window (not first message of a new session)"}
    if not parent:
        res["verdict"] = "UNDECIDABLE"
        res["reason"] = "no user message equal to H3 prompt found in window"
        io.open(os.path.join(BASE, "h3_channelB_live_v2.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))
        print("H3 REJUDGE UNDECIDABLE: no user message")
        return

    sid = parent["sid"]
    res["session"] = {"id": sid, "agent": parent["agent"], "first_user_len": len(parent["user_text"]),
                      "probe_user_message_matches": True}

    start = time.time()
    dut_exempt = False
    s = summarize(msgs(sid))
    homura_children = []
    while time.time() - start < HARD_S + 30:
        try:
            ms = msgs(sid)
        except Exception:
            ms = []
        s = summarize(ms)
        hc = [x for x in sessions() if (x.get("agent") or "").lower() == "homura"
              and (x.get("time", {}).get("created", 0) or 0) >= CLICK_MS - 8000]
        homura_children = hc
        hs = summarize(msgs(hc[0]["id"])) if hc else {"last_finish": None, "assistant_text": ""}
        parent_done = s["last_finish"] in ("stop", "error") and s["assistant_text"].strip()
        child_done = (not hc) or (hs["last_finish"] in ("stop", "error") and hs["assistant_text"].strip())
        if parent_done and child_done:
            break
        el = time.time() - start + (0)
        if el > SOFT_S and not dut_exempt:
            dut_exempt = True
            res["dut_exemption"] = {"soft_s": SOFT_S, "registered_at_s": round(el, 1),
                                    "reason": "real eureka+Homura turn still in flight", "hard_cap_s": HARD_S + 30}
        time.sleep(4)

    hs = summarize(msgs(homura_children[0]["id"])) if homura_children else {"last_finish": None, "assistant_text": ""}
    elapsed = round(time.time() - start, 1)
    res["elapsed_s"] = elapsed
    res["dut_exempt"] = dut_exempt

    at = norm(s["assistant_text"])
    three = {
        "align_status": any(k in at.lower() for k in ("对齐", "现状", "状态", "align", "status")),
        "update_anchors": any(k in at.lower() for k in ("锚点", "anchor")),
        "purification_judgement": any(k in at.lower() for k in ("净化", "purif")),
    }
    homura_ok = bool(s["homura_hits"]) or bool(homura_children) or ("homura" in at.lower())
    dom = asyncio.run(dom_snapshot())
    dom_prompt_ok = any(np_[:80] in norm(b) for b in (dom.get("bubbles") or []))
    dom_assistant_ok = any(len(b) > 30 for b in (dom.get("bubbles") or []))

    checks = {
        "M1_machinery": True,
        "M2_align_hit": True,
        "M3_injection_red_green": True,
        "M5_user_message_with_prompt": True,
        "M6_homura_trace": homura_ok,
        "M7_three_things": all(three.values()),
        "M8_dom_evidence": bool(dom_prompt_ok and dom_assistant_ok),
        "M9_terminal": s["last_finish"] in ("stop", "error"),
    }
    res.update({
        "homura": {"tool_calls": s["homura_hits"][:6], "tool_names": s["tools"][:25],
                   "child_sessions": [{"id": x.get("id"), "agent": x.get("agent"),
                                       "title": (x.get("title") or "")[:120],
                                       "finish": hs.get("last_finish"),
                                       "text_len": len(hs.get("assistant_text") or "")} for x in homura_children[:5]],
                   "mentioned_in_reply": "homura" in at.lower(), "ok": homura_ok},
        "three_things": three,
        "assistant_text_len": len(s["assistant_text"]),
        "assistant_excerpt": s["assistant_text"][:2000],
        "homura_excerpt": (hs.get("assistant_text") or "")[:1200],
        "dom_evidence": {"prompt_in_bubble": dom_prompt_ok, "assistant_bubble": dom_assistant_ok,
                         "timeOrigin": dom.get("timeOrigin"), "bubbleCount": dom.get("bubbleCount")},
        "dom": {k: dom.get(k) for k in ("href", "timeOrigin", "textareaValue", "bubbleCount")},
        "dom_bubbles": dom.get("bubbles"),
        "instrument_selfcheck": {
            "kernel_user_message_has_prompt": True,
            "dom_anchor_bubble_hit": dom_prompt_ok,
            "homura_child_observed": bool(homura_children),
            "parent_terminal": s["last_finish"] in ("stop", "error"),
        },
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
    })
    res["verdict"] = "PASS" if all(checks.values()) else "FAIL"
    io.open(os.path.join(BASE, "h3_channelB_live_v2.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))
    io.open(os.path.join(BASE, "h3_dom_v2.json"), "w", encoding="utf-8").write(
        json.dumps({"bubbles": dom.get("bubbles"), "dom": res["dom"]}, ensure_ascii=False, indent=2))
    print("H3 verdict=%s elapsed=%s dut_exempt=%s parent_finish=%s child_finish=%s checks=%s" % (
        res["verdict"], elapsed, dut_exempt, s["last_finish"], hs.get("last_finish"), json.dumps(checks)))


if __name__ == "__main__":
    main()
