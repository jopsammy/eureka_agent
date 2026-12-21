# -*- coding: utf-8 -*-
"""F38 CUI MDLT v2 — Phase D feedback-driven injection.
Preconditions already proven by preflight.py (PASS). This script:
  - injects ONE prompt (keyboard.type -> readback -> fallbacks), sends Enter
  - observes rings with hard windows: user<=15s, tool<=45s, assistant<=90s, DOM needle>0 & other=0
  - each step reads back DOM/store/network/DB; early-stops with step_timeout on no progress
  - internal watchdog 120s writes partial then os._exit(2)
  - outer runner wraps with subprocess timeout=150 (only kills this probe, never dev)
Writes run.json.
"""
import asyncio
import json
import os
import sqlite3
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402
from pw_prewarm import prewarm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "run.json")
CDP = 9364
VITE = "5204"

WATCHDOG_S = 120
CONNECT_TIMEOUT_MS = 10000
USER_WIN = 15
TOOL_WIN = 45
ASST_WIN = 90
POLL_S = 1.0

STAMP = time.strftime("%H%M%S")
NEEDLE = "F38-MDLT-%s" % STAMP
OTHER = "F38-MDLT-NEG-%s" % STAMP
PROMPT = "请用 bash 工具执行 echo %s 并把原始输出原样告诉我。" % NEEDLE

DB_CANDIDATES = [
    os.path.expanduser("~/.local/share/opencode/opencode-dev.db"),
    os.path.expanduser("~/.local/share/opencode/opencode.db"),
]
DB = next((p for p in DB_CANDIDATES if os.path.exists(p)), DB_CANDIDATES[0])

RES = {
    "phase": "D", "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
    "needle": NEEDLE, "other": OTHER, "prompt": PROMPT,
    "db": DB, "windows": {"user": USER_WIN, "tool": TOOL_WIN, "assistant": ASST_WIN},
    "steps": [], "posts": [], "rings": {}, "dom": {}, "verdict": None, "reason": None,
}
_lock = threading.Lock()


def now_s():
    return time.strftime("%H:%M:%S")


def step(k, **v):
    e = {"step": k, "t": now_s(), **v}
    RES["steps"].append(e)
    print("[step]", k, json.dumps(v, ensure_ascii=False)[:300], flush=True)


def write_run():
    with _lock:
        tmp = OUT + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(RES, f, ensure_ascii=False, indent=2)
            os.replace(tmp, OUT)
        except Exception:
            pass


def db_classify(needle):
    out = {"user_text": [], "tool": [], "assistant_text": [], "error": None}
    try:
        c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
        rows = list(c.execute(
            "SELECT p.session_id, p.message_id, p.time_created, p.data, m.data "
            "FROM part p JOIN message m ON p.message_id = m.id "
            "WHERE p.data LIKE ? ORDER BY p.time_created ASC", ("%" + needle + "%",)))
        c.close()
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)[:160]
        return out
    for sid, mid, tcr, pdata, mdata in rows:
        try:
            p = json.loads(pdata)
            m = json.loads(mdata)
        except Exception:
            continue
        ptype = p.get("type")
        role = m.get("role")
        rec = {"session": sid, "message": mid, "t": tcr, "type": ptype, "role": role}
        if ptype == "tool":
            rec["tool"] = p.get("tool")
            out["tool"].append(rec)
        elif ptype == "text" and role == "user":
            out["user_text"].append(rec)
        elif ptype == "text" and role == "assistant":
            out["assistant_text"].append(rec)
    return out


async def dom_counts(page):
    try:
        return await page.evaluate("""(n) => {
          const txt = document.body ? (document.body.innerText || '') : '';
          const cnt = (s) => s ? txt.split(s).length - 1 : 0;
          return { needle: cnt(n[0]), other: cnt(n[1]) };
        }""", [NEEDLE, OTHER])
    except Exception as e:  # noqa: BLE001
        return {"needle": -1, "other": -1, "err": str(e)[:120]}


async def toast_text(page):
    try:
        return await page.evaluate("""() => {
          const els = Array.from(document.querySelectorAll('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error, .ant-message-notice'));
          return els.map(e=>e.innerText.slice(0,160)).join(' | ').slice(0,400);
        }""")
    except Exception:
        return ""


async def store_snapshot(page):
    try:
        return await page.evaluate("""() => { const s=window.store.getState();
          return { madokaEnabled: s.settings.madokaEnabled, phase: s.runtime.madoka.phase,
                   hash: location.hash, generating: s.runtime.generating }; }""")
    except Exception:
        return {}


def _watchdog():
    RES["watchdog_fired"] = True
    RES["reason"] = RES.get("reason") or "watchdog_120s"
    if RES.get("verdict") is None:
        RES["verdict"] = "UNDECIDABLE"
    write_run()
    os._exit(2)


async def main():
    global RES
    tim = threading.Timer(WATCHDOG_S, _watchdog)
    tim.daemon = True
    tim.start()

    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=12)
    except Exception as e:  # noqa: BLE001
        step("prewarm_err", err=str(e)[:120])

    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=CONNECT_TIMEOUT_MS)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        step("page", url=page.url)
        try:
            await page.bring_to_front()
        except Exception:
            pass

        # precondition re-check (must not inject if changed)
        pre = await page.evaluate("""() => { const s=window.store.getState();
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          return { madokaEnabled: s.settings.madokaEnabled, hash: location.hash,
                   textareas: tas.length }; }""")
        step("precondition", **pre)
        if not pre.get("madokaEnabled") or "/agents" not in (pre.get("hash") or "") or pre.get("textareas", 0) < 1:
            RES["verdict"] = "UNDECIDABLE"
            RES["reason"] = "precondition_changed_no_inject"
            write_run()
            tim.cancel()
            print(json.dumps({"verdict": RES["verdict"], "reason": RES["reason"]}, ensure_ascii=False))
            return 0

        # network capture for renderer -> agent API POST /messages
        def on_request(req):
            try:
                if req.method == "POST" and "message" in req.url:
                    body = None
                    try:
                        body = req.post_data
                    except Exception:
                        body = None
                    entry = {"t": now_s(), "url": req.url[:180],
                             "len": len(body) if body else 0,
                             "has_needle": bool(body and NEEDLE in body),
                             "content_head": (body or "")[:120]}
                    RES["posts"].append(entry)
            except Exception:
                pass
        page.on("request", on_request)

        # ---- inject: keyboard.type -> readback -> fallbacks ----
        ta = page.locator("textarea[placeholder*='输入消息']").last
        if await ta.count() == 0:
            ta = page.locator("textarea:visible").last
        t_inj = time.time()
        try:
            await ta.click(timeout=4000)
        except Exception as e:  # noqa: BLE001
            try:
                await ta.evaluate("el => el.focus()")
                step("click_input", mode="js_focus_fallback", err=str(e)[:80])
            except Exception as e2:  # noqa: BLE001
                step("click_input_fail", err=str(e2)[:120])
        active = await page.evaluate("() => { const a=document.activeElement; return a? a.tagName+':'+(a.getAttribute('placeholder')||'').slice(0,20):'none'; }")
        await page.keyboard.type(PROMPT, delay=8)
        val = ""
        try:
            val = await ta.evaluate("el => el.value") or ""
        except Exception:
            pass
        mode = "keyboard_type"
        if val != PROMPT:
            try:
                await ta.evaluate("el => { el.value=''; el.dispatchEvent(new Event('input',{bubbles:true})); }")
                await ta.evaluate("el => el.focus()")
                await page.keyboard.insert_text(PROMPT)
                val = await ta.evaluate("el => el.value") or ""
                mode = "insert_text_fallback"
            except Exception:
                pass
        if val != PROMPT:
            try:
                val = await page.evaluate("""(el) => {
                  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
                  setter.call(el, %s);
                  el.dispatchEvent(new Event('input', { bubbles: true }));
                  return el.value;
                }""" % json.dumps(PROMPT), await ta.element_handle()) or ""
                mode = "native_setter_fallback"
            except Exception:
                pass
        inj_ok = (val == PROMPT)
        step("injected", mode=mode, readback_match=inj_ok, readback_len=len(val), active=active,
             elapsed_s=round(time.time() - t_inj, 1))
        RES["injection"] = {"mode": mode, "readback_match": inj_ok, "readback_len": len(val), "active": active}
        if not inj_ok:
            RES["verdict"] = "UNDECIDABLE"
            RES["reason"] = "inject_readback_mismatch"
            write_run(); tim.cancel()
            print(json.dumps({"verdict": RES["verdict"], "reason": RES["reason"]}, ensure_ascii=False)); return 0

        # ---- send ----
        t_enter = time.time()
        await page.keyboard.press("Enter")
        step("enter", pressed=True)
        RES["t_enter"] = t_enter

        rings = {"user": None, "tool": None, "assistant": None, "dom": None}
        last_dom = {}
        last_toast = ""
        reason = None
        verdict = None
        while True:
            now = time.time()
            el = now - t_enter
            dbc = db_classify(NEEDLE)
            try:
                domc = await dom_counts(page)
            except Exception:
                domc = {"needle": -1, "other": -1}
            last_dom = domc
            if not last_toast:
                last_toast = await toast_text(page)
            post_seen = any(p.get("has_needle") for p in RES["posts"])

            if rings["user"] is None and (dbc.get("user_text") or post_seen):
                rings["user"] = round(el, 1)
                step("ring_user", elapsed=rings["user"],
                     db_user=len(dbc.get("user_text") or []), post_seen=post_seen)
            if rings["tool"] is None and dbc.get("tool"):
                rings["tool"] = round(el, 1)
                step("ring_tool", elapsed=rings["tool"], tools=[t.get("tool") for t in dbc.get("tool")][:4])
            # assistant ring = DB role=assistant text part (NOT DOM: the user's own
            # prompt also contains the needle, so DOM needle>0 alone is a false positive).
            if rings["assistant"] is None and dbc.get("assistant_text"):
                rings["assistant"] = round(el, 1)
                step("ring_assistant", elapsed=rings["assistant"], db_asst=len(dbc.get("assistant_text") or []))
            # dom ring = needle appears >=2 times (user prompt + assistant echo) and other==0
            if rings["dom"] is None and domc.get("needle", 0) >= 2 and domc.get("other", 1) == 0:
                rings["dom"] = round(el, 1)
                step("ring_dom", elapsed=rings["dom"], dom=domc)

            RES["rings"] = dict(rings)
            RES["dom"] = domc
            write_run()

            if all(rings[k] is not None for k in rings):
                verdict = "PASS"; reason = "all_rings_met"
                break

            # immediate send not registered within USER_WIN
            if rings["user"] is None and el > USER_WIN:
                verdict = "UNDECIDABLE" if not post_seen else "FAIL"
                reason = "step_timeout(user)"
                break
            if rings["user"] is not None and rings["tool"] is None and el > TOOL_WIN:
                verdict = "FAIL"; reason = "step_timeout(tool)"
                break
            if rings["tool"] is not None and rings["assistant"] is None and el > ASST_WIN:
                verdict = "FAIL"; reason = "step_timeout(assistant)"
                break
            if el > ASST_WIN + 5:
                verdict = "FAIL"; reason = "step_timeout(hard)"
                break
            await asyncio.sleep(POLL_S)

        # final DOM re-read + store/toast summary
        final_dom = await dom_counts(page)
        st = await store_snapshot(page)
        tt = await toast_text(page)
        try:
            dom_err = await page.evaluate("""() => {
              const t = document.body ? (document.body.innerText||'') : '';
              const i = t.indexOf('回合中断');
              return i >= 0 ? t.slice(Math.max(0, i-40), i+90) : '';
            }""")
        except Exception:
            dom_err = ''
        RES["dom_turn_error"] = dom_err
        RES["dom_final"] = final_dom
        RES["store_final"] = st
        RES["toast_final"] = tt
        RES["last_dom"] = last_dom
        RES["rings"] = dict(rings)
        db_final = db_classify(NEEDLE)
        RES["db_final"] = {k: len(v) if isinstance(v, list) else v for k, v in db_final.items()}
        RES["reason"] = reason
        RES["verdict"] = verdict
        # final consistency: PASS requires dom needle>=2 (user + assistant echo) and other==0
        if verdict == "PASS" and not (final_dom.get("needle", 0) >= 2 and final_dom.get("other", 1) == 0):
            RES["verdict"] = "FAIL"
            RES["reason"] = "dom_final_mismatch"
        write_run()
        tim.cancel()
        print(json.dumps({"verdict": RES["verdict"], "reason": RES["reason"], "rings": RES["rings"],
                          "dom_final": final_dom}, ensure_ascii=False, indent=2))
        return 0


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:  # noqa: BLE001
        RES["verdict"] = RES.get("verdict") or "UNDECIDABLE"
        RES["reason"] = RES.get("reason") or ("exception:" + type(e).__name__ + ":" + str(e)[:200])
        write_run()
        print("MDLT_EXCEPTION", type(e).__name__, str(e)[:300])
    sys.exit(0)
