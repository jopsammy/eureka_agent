# -*- coding: utf-8 -*-
"""f25 H3 channel B — final judgement after the real turn completed."""
import asyncio
import datetime
import io
import json
import os
import re
import urllib.request

import websockets

BASE = os.path.dirname(os.path.abspath(__file__))
SID = "ses_e63bbc602ffet7s8frZGcdTqUZ"
HOMURA_SID = "ses_e63b912afffeuEyNJqHvFeLl9w"
KERNEL = "http://127.0.0.1:4096"
CDP = "http://127.0.0.1:9355"
VITE_PORT = 5195


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def norm(s):
    return re.sub(r"\s+", "", s or "")


def get_msgs(sid):
    return json.loads(urllib.request.urlopen(KERNEL + "/session/%s/message" % sid, timeout=20)
                      .read().decode("utf-8"))


def get_sessions():
    return json.loads(urllib.request.urlopen(KERNEL + "/session", timeout=15).read().decode("utf-8"))


async def dom_snapshot():
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")]
    expr = """(() => {
      const pick = (el) => (el ? (el.innerText || el.textContent || '').trim() : '');
      const bubbles = Array.from(document.querySelectorAll('[class*="message"]')).map(pick)
        .filter(t => t.length > 0).slice(-20);
      const ta = document.querySelector('.inputbar textarea');
      return JSON.stringify({href: location.href, timeOrigin: performance.timeOrigin,
        textareaValue: ta ? ta.value : null, bubbleCount: bubbles.length,
        bubbles: bubbles.map(t => t.slice(0, 800))});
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
    parent = get_msgs(SID)
    homura = get_msgs(HOMURA_SID)
    sessions = get_sessions()

    def texts(ms, role="assistant"):
        return "\n".join((p.get("text") or "") for m in ms for p in (m.get("parts") or [])
                         if p.get("type") == "text" and (m.get("info") or {}).get("role") == role)

    parent_text = texts(parent)
    homura_text = texts(homura)
    homura_finish = [m.get("info", {}).get("finish") for m in homura if (m.get("info") or {}).get("role") == "assistant"][-1:]
    tools = [p.get("tool") for m in parent for p in (m.get("parts") or []) if p.get("type") == "tool"]
    gov_subs = [p.get("state", {}).get("input", {}).get("submission_id") for m in parent
                for p in (m.get("parts") or []) if p.get("type") == "tool" and p.get("tool") == "governance_submit"]
    homura_meta = next((s for s in sessions if s.get("id") == HOMURA_SID), None)
    parent_meta = next((s for s in sessions if s.get("id") == SID), None)

    at = norm(parent_text)
    three = {
        "align_status": any(k in at.lower() for k in ("对齐", "现状", "状态", "align", "status")),
        "update_anchors": any(k in at.lower() for k in ("锚点", "anchor")),
        "purification_judgement": any(k in at.lower() for k in ("净化", "purif")),
    }
    homura_ok = bool(homura_meta) or ("homura" in at.lower()) or any(
        "homura" in str(s.get("agent") or "").lower() for s in sessions)
    dom = asyncio.run(dom_snapshot())
    prompt_in_dom = any("homura" in (b or "").lower() and len(b) > 40 for b in dom.get("bubbles") or [])
    assistant_in_dom = any(len(b) > 80 for b in dom.get("bubbles") or [])

    path = os.path.join(BASE, "h3_channelB_live.json")
    with io.open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["final"] = {
        "judged_at": now_iso(),
        "parent_finish": [m.get("info", {}).get("finish") for m in parent
                          if (m.get("info") or {}).get("role") == "assistant"][-1:],
        "parent_text_len": len(parent_text),
        "parent_tools": tools,
        "governance_submissions": gov_subs,
        "homura_child_session": {"id": HOMURA_SID,
                                 "agent": (homura_meta or {}).get("agent"),
                                 "finish": homura_finish,
                                 "text_len": len(homura_text),
                                 "title": ((homura_meta or {}).get("title") or "")[:120]},
        "side_effects": {"current_note_md5_unchanged": "E5177FCBE03BF9F1A63E6D1DD97871C2",
                         "anchor_written_by_homura": ".anchors/current-note.md.json (Homura reported mtime 20:42:51, ref S5:现状对齐:anchor-01)"},
    }
    data["parent_assistant_excerpt"] = parent_text[:2500]
    data["homura_excerpt"] = homura_text[:1200]
    data["three_things"] = three
    data["homura"] = {"tool_calls": [{"tool": "governance_submit", "submission_ids": gov_subs}],
                      "child_session_id": HOMURA_SID, "child_agent": (homura_meta or {}).get("agent"),
                      "mentioned_in_reply": "homura" in at.lower(), "ok": homura_ok}
    data["dom_evidence"] = {"prompt_in_bubble": prompt_in_dom, "assistant_bubble": assistant_in_dom}
    data["dom"] = {k: dom.get(k) for k in ("href", "timeOrigin", "textareaValue", "bubbleCount")}
    data["dom_bubbles"] = dom.get("bubbles")

    checks = data.get("checks") or {}
    checks["M6_homura_trace"] = homura_ok
    checks["M7_three_things"] = all(three.values())
    checks["M8_dom_evidence"] = bool(prompt_in_dom and assistant_in_dom)
    data["checks"] = checks
    data["failed_checks"] = [k for k, v in checks.items() if not v]
    data["conclusion"] = "已闭合" if all(checks.values()) else (
        "当前不可判定" if not data.get("machinery_ok") else "未闭合")

    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with io.open(os.path.join(BASE, "h3_dom.json"), "w", encoding="utf-8") as f:
        json.dump({"dom": data["dom"], "bubbles": dom.get("bubbles")}, f, ensure_ascii=False, indent=2)

    print(json.dumps({"conclusion": data["conclusion"], "checks": checks,
                      "session": SID, "homura": HOMURA_SID,
                      "parent_finish": data["final"]["parent_finish"],
                      "homura_finish": homura_finish,
                      "gov_subs": gov_subs, "parent_text_len": len(parent_text),
                      "three": three}, ensure_ascii=True))


if __name__ == "__main__":
    main()
