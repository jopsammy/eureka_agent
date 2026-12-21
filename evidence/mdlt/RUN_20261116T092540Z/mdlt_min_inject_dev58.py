# -*- coding: utf-8 -*-
"""MDLT RUN_20261116T092540Z — minimal prompt injection on dev-58 (co-tenant, serial).

Waiver: this round allows deepseek-v4-flash (human approval, this round only;
v47 standard remains deepseek-flash).

Rings: preflight -> inject -> user(session) -> assistant(text+model) -> event(bridge) -> UI.
Code-level walls: watchdog 112s, per-step 10s, poll 1s, no fixed long waits.
No dev kill / no restart / no model change / no product writes.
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
import psutil  # noqa: E402
import requests  # noqa: E402

CDP = 9391
VITE = "5231"
API = 23391
TAG = "dev-58"
KERNEL_DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
CHERRY_DB = r"D:\eureka_agent\test_reports\instances\dev-58\userData\Data\agents.db"
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-58.json"
RUN = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(RUN, "evidence")
OUT = os.path.join(EVID, "mdlt_min_result.json")
WATCHDOG_S = 112
USER_WIN = 20
ASSIST_WIN = 70
UI_WIN = 15
STEP_WIN = 10
POLL = 1.0
STAMP = time.strftime("%H%M%S")
NEEDLE = "MDLT-MIN-%s" % STAMP
PROMPT = "%s 只回复 OK，不要使用任何工具。" % NEEDLE
EXPECT_MODEL = "deepseek-v4-flash"
EXPECT_PROVIDER = "Cherry-deepseek"

RES = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "tag": TAG, "needle": NEEDLE, "prompt": PROMPT,
    "waiver": "deepseek-v4-flash allowed THIS ROUND ONLY (human approval; v47 standard = deepseek-flash)",
    "expected_model": {"modelID": EXPECT_MODEL, "providerID": EXPECT_PROVIDER},
    "targets": {"cdp": CDP, "vite": VITE, "api": API, "kernel_db": KERNEL_DB, "cherry_db": CHERRY_DB},
    "preflight": {}, "rings": {}, "checks": {}, "redfirst": {}, "steps": [],
    "verdict": None, "reason": None,
}
_lock = threading.Lock()


def save():
    with _lock:
        try:
            os.makedirs(EVID, exist_ok=True)
            tmp = OUT + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(RES, f, ensure_ascii=False, indent=2)
            os.replace(tmp, OUT)
        except Exception:
            pass


def prog(step, **v):
    RES["steps"].append({"step": step, "t": time.strftime("%H:%M:%S"), **v})
    print("PROGRESS " + json.dumps({"step": step, "t": time.strftime("%H:%M:%S"), **v}, ensure_ascii=False)[:500], flush=True)
    save()


def watchdog():
    time.sleep(WATCHDOG_S)
    if not RES.get("verdict"):
        RES["verdict"] = "UNDECIDABLE"
        RES["reason"] = "watchdog_deadline"
        save()
    print("WATCHDOG_EXIT", flush=True)
    os._exit(3)


def mem_free_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def rss_mb():
    try:
        return round(psutil.Process().memory_info().rss / 1048576, 1)
    except Exception:
        return None


def listen_owners(port):
    out = []
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                out.append(c.pid)
    except Exception:
        pass
    return sorted(set(out))


def kdb():
    return sqlite3.connect("file:%s?mode=ro" % KERNEL_DB, uri=True, timeout=5)


def cdb():
    return sqlite3.connect("file:%s?mode=ro" % CHERRY_DB, uri=True, timeout=5)


def find_session_by_needle(needle):
    try:
        c = kdb()
        row = c.execute("select session_id from part where data like ? order by time_created desc limit 1",
                        ("%" + needle + "%",)).fetchone()
        return row[0] if row else None
    except Exception:
        return None


def session_row(sid):
    try:
        c = kdb()
        return c.execute("select id,parent_id,agent,model,time_created from session where id=?", (sid,)).fetchone()
    except Exception:
        return None


def assistant_probe(sid):
    """Return (msg_meta, assistant_text, part_types, error_text) — assistant role only."""
    meta, texts, types, err = {}, [], {}, None
    try:
        c = kdb()
        for (mid, data) in c.execute(
                "select id, data from message where session_id=? and json_extract(data,'$.role')='assistant' "
                "order by time_created asc", (sid,)):
            d = json.loads(data or "{}")
            meta = {"id": mid, "modelID": d.get("modelID"), "providerID": d.get("providerID"),
                    "finish": d.get("finish"), "error": (str(d.get("error"))[:300] if d.get("error") else None)}
            if d.get("error"):
                err = str(d.get("error"))[:300]
        for (mid, data) in c.execute(
                "select p.message_id, p.data from part p join message m on p.message_id=m.id "
                "where p.session_id=? and json_extract(m.data,'$.role')='assistant' "
                "order by p.time_created asc", (sid,)):
            pd = json.loads(data or "{}")
            t = pd.get("type")
            types[t] = types.get(t, 0) + 1
            if t == "text" and pd.get("text"):
                texts.append(str(pd["text"]))
    except Exception as e:
        return {"_error": "%s: %s" % (type(e).__name__, str(e)[:120])}, "", types, err
    return meta, "\n".join(texts), types, err


def cherry_registration(sid):
    try:
        c = cdb()
        r = c.execute("select id,name,source,agent_session_id from sessions where agent_session_id=?", (sid,)).fetchone()
        return {"id": r[0], "name": r[1], "source": r[2], "agent_session_id": r[3]} if r else None
    except Exception as e:
        return {"_error": "%s: %s" % (type(e).__name__, str(e)[:120])}


def bridge_counters():
    try:
        d = (requests.get("http://127.0.0.1:8770/healthz", timeout=5).json() or {}).get("data") or {}
        c = d.get("bridgeCounters") or {}
        return {"pid": d.get("pid"), "kernelChannel": d.get("kernelChannel"),
                "accepted": c.get("accepted"), "sseWriteFrames": c.get("sseWriteFrames"),
                "sseWriteFailures": c.get("sseWriteFailures")}
    except Exception as e:
        return {"_error": "%s: %s" % (type(e).__name__, str(e)[:120])}


async def main():
    threading.Thread(target=watchdog, daemon=True).start()
    t0 = time.time()
    pf = RES["preflight"]
    pf["resources"] = {"free_mb": mem_free_mb(), "harness_rss_mb": rss_mb()}
    pf["port_owners"] = {str(p): listen_owners(p) for p in (5231, 9391, 23391, 4096, 8770)}
    try:
        rp = json.load(open(RP, encoding="utf-8"))
        pf["runtime_ports"] = rp
    except Exception as e:
        pf["runtime_ports"] = {"err": str(e)[:120]}
    try:
        pf["kernel_health"] = requests.get("http://127.0.0.1:4096/api/health", timeout=5).json()
    except Exception as e:
        pf["kernel_health"] = {"err": str(e)[:120]}
    pf["bridge_before"] = bridge_counters()

    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
        pf["prewarm"] = "ok"
    except Exception as e:
        pf["prewarm"] = "fail:%s" % str(e)[:120]
        RES.update(verdict="BLOCKED", reason="prewarm_fail")
        save()
        return 2

    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        await page.bring_to_front()
        pf["page_url"] = page.url

        async def close_overlays():
            info = {"escapes": 0, "closed": None}
            for _ in range(3):
                txt = await page.evaluate("() => document.body.innerText")
                if "ESC 关闭" not in txt:
                    info["closed"] = True
                    return info
                await page.keyboard.press("Escape")
                info["escapes"] += 1
                await asyncio.sleep(0.6)
            txt = await page.evaluate("() => document.body.innerText")
            info["closed"] = ("ESC 关闭" not in txt)
            return info

        pf["overlay_close"] = await close_overlays()

        st = await page.evaluate("""async () => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          let status=null; try { status = await window.api.apiServer.getStatus(); } catch(e){ status={err:String(e)}; }
          const btn = Array.from(document.querySelectorAll('button')).find(b=>b.offsetParent!==null && /deepseek-v4|选择模型/.test(b.innerText||''));
          return { renderer_apiPort: s ? s.runtime.apiServerActualPort : null,
                   madokaEnabled: s ? !!(s.settings && s.settings.madokaEnabled) : null,
                   hash: location.hash,
                   getStatus: status,
                   modelButton: btn ? btn.innerText.trim().slice(0,80) : null };
        }""")
        gs = st.get("getStatus") or {}
        main_port = (gs.get("config") or {}).get("port") if isinstance(gs.get("config"), dict) else gs.get("port")
        pf["renderer"] = {"hash": st.get("hash"), "madokaEnabled": st.get("madokaEnabled"),
                          "renderer_apiPort": st.get("renderer_apiPort"),
                          "main_getStatus_port": main_port, "model_button": st.get("modelButton")}
        pf["port_ok"] = (pf["runtime_ports"].get("ports", {}).get("api") == API
                         and st.get("renderer_apiPort") == API and main_port == API
                         and len(pf["port_owners"].get(str(API)) or []) > 0)

        # eureka on via real UI only (should already be on)
        pf["eureka_before"] = {"madokaEnabled": st.get("madokaEnabled"), "hash": st.get("hash")}
        if not st.get("madokaEnabled"):
            try:
                await page.locator("[data-madoka-switch] span[role=switch]").first.click(timeout=5000)
            except Exception:
                try:
                    await page.locator("[data-madoka-switch]").first.click(timeout=4000)
                except Exception:
                    pass
            await asyncio.sleep(3.0)
        st2 = await page.evaluate("""() => { const s=window.store.getState();
          return {madokaEnabled: !!(s.settings&&s.settings.madokaEnabled), hash: location.hash}; }""")
        pf["eureka_after"] = st2
        pf["eureka_ok"] = bool(st2.get("madokaEnabled")) and str(st2.get("hash", "")).startswith("#/agents")

        # agent binding readback
        api_key = ""
        try:
            cfg = gs.get("config") if isinstance(gs, dict) else None
            if isinstance(cfg, dict):
                api_key = cfg.get("apiKey") or ""
        except Exception:
            api_key = ""
        hdr = {"x-api-key": api_key} if api_key else {}
        agents = []
        try:
            r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=8, headers=hdr)
            j = r.json() if r.status_code == 200 else {}
            agents = [{"id": a.get("id"), "name": a.get("name"), "model": a.get("model")}
                      for a in j.get("data", []) if a.get("type") == "eureka"]
            pf["agents_status"] = r.status_code
        except Exception as e:
            pf["agents_status"] = "err:%s" % str(e)[:100]
        pf["eureka_agents"] = agents
        bound = (agents[0]["model"] if agents else "") or ""
        pf["model_ok"] = ("deepseek-v4-flash" in bound)

        # input readiness
        inp = await page.evaluate("""() => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const ta = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          const send = Array.from(document.querySelectorAll('button')).filter(b=>b.offsetParent!==null && !b.disabled);
          return {textareas: tas.length, has_ta: !!ta, send_enabled: send.length, hash: location.hash};
        }""")
        pf["input"] = inp
        pf["input_ok"] = bool(inp.get("has_ta")) and int(inp.get("send_enabled") or 0) > 0
        pf["resource_ok"] = (pf["resources"]["free_mb"] >= 6144 and (pf["resources"]["harness_rss_mb"] or 0) < 1024)
        pf["agent_api_ok"] = bool(agents)

        checks = {"port_ok": pf["port_ok"], "eureka_ok": pf["eureka_ok"], "agent_api_ok": pf["agent_api_ok"],
                  "model_ok": pf["model_ok"], "input_ok": pf["input_ok"], "resource_ok": pf["resource_ok"]}
        pf["verdict_items"] = checks
        if not all(checks.values()):
            bad = [k for k, v in checks.items() if not v]
            RES.update(verdict="BLOCKED", reason="preflight:" + ",".join(bad))
            save()
            return 2

        # quiet window: record co-tenant activity snapshot
        try:
            runs_dir = r"D:\eureka_agent\test_reports\f40_test_adapter\runs"
            recent = sorted(((os.path.getmtime(os.path.join(runs_dir, d)), d) for d in os.listdir(runs_dir)), reverse=True)[:3]
            pf["cotenant_recent_runs"] = [{"name": d, "mtime": time.strftime("%H:%M:%S", time.localtime(m))} for m, d in recent]
        except Exception as e:
            pf["cotenant_recent_runs"] = [{"err": str(e)[:100]}]

        # ---------- new session (avoid touching co-tenant session) ----------
        try:
            c = kdb()
            pf["pre_sessions"] = [r[0] for r in c.execute(
                "select id from session order by time_created desc limit 5")]
        except Exception:
            pf["pre_sessions"] = []
        new_btn = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const b = Array.from(document.querySelectorAll('button')).find(
            e => vis(e) && (e.innerText||'').trim() === '添加会话');
          if (!b) return {found:false};
          const r = b.getBoundingClientRect();
          return {found:true, x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)};
        }""")
        pf["new_session_button"] = new_btn
        if new_btn.get("found"):
            await page.mouse.click(new_btn["x"], new_btn["y"])
            await asyncio.sleep(1.8)
        pf["messages_before_inject_foreign"] = await page.evaluate(
            """() => document.body.innerText.includes('MDLT-GN004-ID-')""")
        prog("new_session", found=new_btn.get("found"),
             foreign_leftover=pf["messages_before_inject_foreign"])

        # ---------- inject ----------
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(1.0)
        t_before_db = int(time.time() * 1000)
        inject = await page.evaluate("""(prompt) => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const ta = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          if (!ta) return {found:false};
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
          setter.call(ta, prompt);
          ta.dispatchEvent(new Event('input', {bubbles:true}));
          const readback = ta.value === prompt;
          ta.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true}));
          return {found:true, readback:readback, value_len: ta.value.length, ph: ta.getAttribute('placeholder')};
        }""", PROMPT)
        prog("inject", **{k: inject.get(k) for k in ("found", "readback", "value_len")})
        RES["checks"]["inject_readback"] = bool(inject.get("readback"))
        RES["checks"]["textarea_found"] = bool(inject.get("found"))
        if not inject.get("found") or not inject.get("readback"):
            RES.update(verdict="UNDECIDABLE", reason="injection_not_observed")
            save()
            return 3

        # ---------- user ring ----------
        t_inject = time.time()
        parent, rounds = None, 0
        while time.time() - t_inject < USER_WIN:
            rounds += 1
            parent = find_session_by_needle(NEEDLE)
            if parent:
                break
            prog("user_poll", round=rounds)
            await asyncio.sleep(POLL)
        srow = session_row(parent) if parent else None
        RES["rings"]["user"] = {"session_id": parent, "session_row": srow, "dt": round(time.time() - t_inject, 1),
                                "rounds": rounds}
        decomp = json.loads(srow[3]) if (srow and srow[3]) else None
        RES["rings"]["user"]["session_model"] = decomp
        if parent:
            pre = pf.get("pre_sessions") or []
            created = srow[4] if srow else None
            RES["rings"]["user"]["pre_existing"] = parent in pre
            RES["rings"]["user"]["created_after_inject"] = bool(created and created >= t_before_db - 5000)
            if parent in pre or not (created and created >= t_before_db - 5000):
                RES["checks"]["foreign_session_guard"] = False
                RES.update(verdict="FAIL", reason="foreign_session_injection_blocked")
                save()
                return 1
            RES["checks"]["foreign_session_guard"] = True
        if not parent:
            RES.update(verdict="UNDECIDABLE", reason="user_ring_missing")
            save()
            return 3

        # ---------- assistant ring ----------
        deadline = time.time() + ASSIST_WIN
        meta, texts, types, err = {}, "", {}, None
        a_rounds = 0
        while time.time() < deadline:
            a_rounds += 1
            meta, texts, types, err = assistant_probe(parent)
            if texts.strip() or err:
                break
            prog("assistant_poll", round=a_rounds, part_types=types)
            await asyncio.sleep(1.5)
        RES["rings"]["assistant"] = {"meta": meta, "text": texts[:600], "part_types": types,
                                     "error": err, "rounds": a_rounds}
        if (meta or {}).get("_error"):
            RES.update(verdict="UNDECIDABLE", reason="assistant_db_read_failed")
            save()
            return 3
        if not texts.strip() and err:
            RES.update(verdict="FAIL", reason="assistant_error_observed")
            save()
            return 1
        if not texts.strip():
            RES.update(verdict="UNDECIDABLE", reason="assistant_text_not_observed")
            save()
            return 3

        # ---------- event ring (bridge counters delta) ----------
        b_after = bridge_counters()
        RES["rings"]["event"] = {"before": pf.get("bridge_before"), "after": b_after}
        try:
            df = int(b_after.get("sseWriteFrames") or 0) - int(pf["bridge_before"].get("sseWriteFrames") or 0)
            da = int(b_after.get("accepted") or 0) - int(pf["bridge_before"].get("accepted") or 0)
        except Exception:
            df, da = None, None
        RES["rings"]["event"]["delta_sseWriteFrames"] = df
        RES["rings"]["event"]["delta_accepted"] = da
        event_ok = bool(df is not None and df >= 0 and da is not None) and (df > 0 or da > 0)

        # ---------- UI ring ----------
        ui = {"observed": False, "needle_hits": 0, "assistant_hits": 0, "error_banner": None}
        ui_deadline = time.time() + UI_WIN
        while time.time() < ui_deadline:
            try:
                if page.is_closed():
                    ui["error"] = "page_closed"
                    break
                u = await page.evaluate("""(needle) => {
                  const txt = document.body.innerText;
                  const buf = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
                  return {needle: (txt.split(needle).length - 1),
                          ok: (txt.match(/\\bOK\\b/g) || []).length,
                          err: (txt.match(/获取会话失败|session_list_failed/) ? 'session_list_failed_banner' : null),
                          hash: location.hash, drafts: buf.map(b=>b.value.length)};
                }""", NEEDLE)
            except Exception as e:
                ui["error"] = "%s: %s" % (type(e).__name__, str(e)[:140])
                break
            ui["needle_hits"], ui["assistant_hits"], ui["error_banner"], ui["hash"] = \
                u.get("needle"), u.get("ok"), u.get("err"), u.get("hash")
            if ui["needle_hits"] and ui["needle_hits"] > 0:
                ui["observed"] = True
                break
            await asyncio.sleep(1.0)
        # assistant text tail presence in DOM (best-effort, not a hard gate)
        tail = (texts.strip().split("\n")[-1] if texts.strip() else "")[:40]
        if tail:
            try:
                ui["assistant_tail_present"] = await page.evaluate(
                    """(t) => t ? document.body.innerText.includes(t) : null""", tail)
            except Exception:
                ui["assistant_tail_present"] = None
        RES["rings"]["ui"] = ui

        # ---------- registration ring (optional) ----------
        RES["rings"]["cherry_registration"] = cherry_registration(parent)

        # ---------- instance restart detector (co-tenant restart during run) ----------
        pf["post_run_api_owners"] = listen_owners(API)
        pf["instance_restart_during_run"] = (pf.get("port_owners", {}).get(str(API)) != pf["post_run_api_owners"])
        RES["checks"]["instance_restart_during_run"] = pf["instance_restart_during_run"]

        # ---------- machinery self-check ----------
        RES["checks"].update({
            "db_needle_hit": bool(parent),
            "assistant_text_nonempty": bool(texts.strip()),
            "assistant_model_observed": bool((meta or {}).get("modelID")),
            "bridge_counters_readable": "_error" not in (b_after or {}),
            "ui_anchor_nonzero": bool(ui.get("observed")),
        })

        # ---------- red-first (counterfactual must fail) ----------
        red = {}
        try:
            assert find_session_by_needle(NEEDLE + "-NOPE"), "counterfactual: absent needle must not hit"
            red["absent_needle_not_found"] = "UNEXPECTED_PASS"
        except AssertionError as e:
            red["absent_needle_not_found"] = "AssertionError(expected):%s" % str(e)[:60]
        try:
            assert (meta or {}).get("modelID") == "deepseek-flash", "counterfactual: v47 standard model should fail this round"
            red["v47_standard_model_assertion"] = "UNEXPECTED_PASS"
        except AssertionError as e:
            red["v47_standard_model_assertion"] = "AssertionError(expected):%s" % str(e)[:60]
        try:
            assert not texts.strip(), "counterfactual: assistant text should be empty"
            red["assistant_empty_counterfactual"] = "UNEXPECTED_PASS"
        except AssertionError as e:
            red["assistant_empty_counterfactual"] = "AssertionError(expected):%s" % str(e)[:60]
        RES["redfirst"] = red
        red_ok = all(str(v).startswith("AssertionError(expected)") for v in red.values())

        model_ok = ((meta or {}).get("modelID") == EXPECT_MODEL
                    and (meta or {}).get("providerID") == EXPECT_PROVIDER)
        RES["checks"]["used_model_ok_waiver"] = model_ok
        RES["checks"]["redfirst_ok"] = red_ok
        RES["checks"]["event_ok"] = event_ok

        # ---------- verdict ----------
        if not model_ok:
            RES.update(verdict="FAIL", reason="model_mismatch_under_waiver")
            save()
            return 1
        if not event_ok:
            RES.update(verdict="UNDECIDABLE", reason="event_ring_not_observed")
            save()
            return 3
        if not ui.get("observed"):
            RES.update(verdict="UNDECIDABLE", reason="ui_ring_not_observed")
            save()
            return 3
        if not red_ok:
            RES.update(verdict="UNDECIDABLE", reason="redfirst_failed")
            save()
            return 3
        RES.update(verdict="PASS", reason="all_rings_observed")
        save()
        RES["elapsed_s"] = round(time.time() - t0, 2)
        return 0


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:
        RES.update(verdict="UNDECIDABLE", reason="exception:%s" % str(e)[:200])
        save()
        rc = 4
    print("MDLT_VERDICT=%s reason=%s" % (RES.get("verdict"), RES.get("reason")), flush=True)
    print(json.dumps({"verdict": RES.get("verdict"), "reason": RES.get("reason"),
                      "checks": RES.get("checks"), "rings": RES.get("rings"),
                      "redfirst": RES.get("redfirst")}, ensure_ascii=False, indent=2)[:7000], flush=True)
    sys.exit(rc)
