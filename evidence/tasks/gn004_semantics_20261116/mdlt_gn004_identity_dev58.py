# -*- coding: utf-8 -*-
"""MDLT (dev-58): real UI injection -> task-launched GN-004 -> identity/DB/UI rings.

Craft alignment:
- B-85 preflight in the same run (no injection if BLOCKED).
- B-86 action -> readback -> decision; no fixed long wait; 10s action step.
- B-87 code-level watchdog + step deadlines + no dev kill.
- B-89 four-value verdict.
- B-101 target identity: dev-58 (CDP 9391 / API 23391 / shared kernel 4096).
- B-102 real UI injection (not direct kernel API).
- B-106 script result.json is the semantic oracle; adapter is wall/entry only.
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
OUT = r"D:\eureka_agent\test_reports\gn004_semantics_20261116\mdlt_identity_result.json"
WATCHDOG_S = 110
USER_WIN = 20
CHILD_WIN = 90
STEP_WIN = 10
POLL = 1.0
STAMP = time.strftime("%H%M%S")
NEEDLE = "MDLT-GN004-ID-%s" % STAMP
PROMPT = (
    "%s 只做一次机械活测准备：请使用 task 工具，subagent_type='GN-004'，"
    "拉起一个只读审查子代理；给它的 prompt 写："
    "『只读检查 README.md 是否存在，不要写任何文件，只回一行 ACK』。"
    "拉起后只回复 done。"
) % NEEDLE

RES = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "tag": TAG, "needle": NEEDLE, "prompt": PROMPT,
    "targets": {"cdp": CDP, "vite": VITE, "api": API, "kernel_db": KERNEL_DB, "cherry_db": CHERRY_DB},
    "preflight": {}, "rings": {}, "checks": {}, "steps": [],
    "verdict": None, "reason": None,
}
_lock = threading.Lock()


def save():
    with _lock:
        try:
            tmp = OUT + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(RES, f, ensure_ascii=False, indent=2)
            os.replace(tmp, OUT)
        except Exception:
            pass


def step(k, **v):
    RES["steps"].append({"step": k, "t": time.strftime("%H:%M:%S"), **v})
    print("[step]", k, json.dumps(v, ensure_ascii=False)[:400], flush=True)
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


def listen_owner(port):
    owners = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                owners.add(c.pid)
    except Exception:
        pass
    return sorted(owners)


def kdb():
    return sqlite3.connect("file:%s?mode=ro" % KERNEL_DB, uri=True, timeout=5)


def cdb():
    return sqlite3.connect("file:%s?mode=ro" % CHERRY_DB, uri=True, timeout=5)


def find_parent(needle):
    try:
        c = kdb()
        for (sid,) in c.execute(
            "select session_id from part where data like ? order by time_created desc limit 5",
            ("%" + needle + "%",),
        ):
            return sid
    except Exception:
        return None
    return None


def children_of(parent, since_ms):
    try:
        c = kdb()
        rows = list(c.execute(
            "select id, agent, model, time_created from session where parent_id=? order by time_created asc",
            (parent,),
        ))
        if not rows:
            rows = list(c.execute(
                "select id, agent, model, time_created from session where time_created>? "
                "and agent in ('GN-004','Geass','Homura') order by time_created asc",
                (since_ms,),
            ))
        return rows
    except Exception:
        return []


def cherry_row(child_id):
    try:
        c = cdb()
        rows = list(c.execute(
            "select id,name,source,configuration,agent_session_id,parent_session_id from sessions where agent_session_id=?",
            (child_id,),
        ))
        if not rows:
            return None
        r = rows[0]
        cfg = {}
        try:
            cfg = json.loads(r[3] or "{}")
        except Exception:
            cfg = {"_parse_error": True}
        return {"id": r[0], "name": r[1], "source": r[2], "configuration": cfg,
                "agent_session_id": r[4], "parent_session_id": r[5]}
    except Exception as e:
        return {"_error": "%s: %s" % (type(e).__name__, str(e)[:120])}


def norm_gov(v):
    s = str(v or "").strip().lower().replace("-", "").replace("_", "")
    if s == "gn004":
        return "GN-004"
    if s == "geass":
        return "Geass"
    if s == "homura":
        return "Homura"
    return str(v or "")


async def main():
    threading.Thread(target=watchdog, daemon=True).start()
    t0 = time.time()

    # ---------- B-85 preflight (same run) ----------
    pf = RES["preflight"]
    pf["resources"] = {"free_mb": mem_free_mb(), "harness_rss_mb": rss_mb()}
    pf["port_owner"] = listen_owner(API)
    try:
        rp = json.load(open(RP, "r", encoding="utf-8"))
        pf["runtime_ports_api"] = (rp.get("ports") or {}).get("api")
    except Exception as e:
        pf["runtime_ports_api"] = None
        pf["runtime_ports_error"] = str(e)[:120]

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

        # port three-source: runtime_ports / renderer / getStatus / actual owner
        st = await page.evaluate("""async () => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          let status=null; try { status = await window.api.apiServer.getStatus(); } catch(e){ status={err:String(e)}; }
          return { renderer_apiPort: s ? s.runtime.apiServerActualPort : null, getStatus: status,
                   madokaEnabled: s ? !!(s.settings && s.settings.madokaEnabled) : null,
                   hash: location.hash };
        }""")
        gs = st.get("getStatus") or {}
        main_port = (gs.get("config") or {}).get("port") if isinstance(gs.get("config"), dict) else gs.get("port")
        pf["port_reconcile"] = {
            "runtime_ports_api": pf.get("runtime_ports_api"),
            "renderer_apiServerActualPort": st.get("renderer_apiPort"),
            "main_getStatus_config_port": main_port,
            "actual_owner": pf.get("port_owner"),
        }
        pf["port_ok"] = (
            pf.get("runtime_ports_api") == API
            and st.get("renderer_apiPort") == API
            and main_port == API
            and len(pf.get("port_owner") or []) > 0
        )

        # eureka on via real UI only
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
        st2 = await page.evaluate("""() => { const s=window.store.getState(); return {madokaEnabled: !!(s.settings&&s.settings.madokaEnabled), hash: location.hash}; }""")
        pf["eureka_after"] = st2
        pf["eureka_ok"] = bool(st2.get("madokaEnabled")) and str(st2.get("hash", "")).startswith("#/agents")

        # agent API + model non-empty (B-103)
        api_key = ""
        try:
            cfg = gs.get("config") if isinstance(gs, dict) else None
            if isinstance(cfg, dict):
                api_key = cfg.get("apiKey") or ""
        except Exception:
            api_key = ""
        hdr = {"x-api-key": api_key} if api_key else {}
        api_ok = False
        agents = []
        try:
            rh = requests.get("http://127.0.0.1:%d/health" % API, timeout=5)
            ra = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=8, headers=hdr)
            api_ok = rh.status_code == 200 and ra.status_code == 200
            data = ra.json() if ra.status_code == 200 else {}
            agents = [{"id": a.get("id"), "name": a.get("name"), "model": a.get("model")}
                      for a in data.get("data", []) if a.get("type") == "eureka"]
        except Exception as e:
            pf["api_error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
        pf["agent_api_ok"] = api_ok
        pf["eureka_agents"] = agents
        model_ok = bool(agents) and all(a.get("model") for a in agents)

        # input
        inp = await page.evaluate("""() => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const ta = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          const btns = Array.from(document.querySelectorAll('button')).filter(b=>b.offsetParent!==null && !b.disabled);
          return {textareas: tas.length, has_ta: !!ta, send_enabled: btns.length, hash: location.hash};
        }""")
        pf["input"] = inp
        input_ok = bool(inp.get("has_ta")) and int(inp.get("textareas") or 0) > 0 and int(inp.get("send_enabled") or 0) > 0
        pf["resource_ok"] = (pf["resources"]["free_mb"] >= 6144
                             and (pf["resources"]["harness_rss_mb"] or 0) < 1024)

        pf["verdict_items"] = {
            "port_ok": pf["port_ok"], "eureka_ok": pf["eureka_ok"],
            "agent_api_ok": api_ok, "model_ok": model_ok,
            "input_ok": input_ok, "resource_ok": pf["resource_ok"],
        }
        if not all(pf["verdict_items"].values()):
            bad = [k for k, v in pf["verdict_items"].items() if not v]
            RES.update(verdict="BLOCKED", reason="preflight:" + ",".join(bad))
            save()
            return 2

        # ---------- injection ----------
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.0)
        try:
            await page.get_by_text("添加会话", exact=True).first.click(timeout=5000)
            step("new_session_click", ok=True)
        except Exception as e:
            step("new_session_click", ok=False, err=str(e)[:120])
        await asyncio.sleep(2.0)

        inject = await page.evaluate("""(prompt) => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
          const ta = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
          if (!ta) return {found:false};
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
          setter.call(ta, prompt);
          ta.dispatchEvent(new Event('input', {bubbles:true}));
          const readback = ta.value === prompt;
          ta.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true}));
          return {found:true, readback:readback, value_after: ta.value.length, ph: ta.getAttribute('placeholder')};
        }""", PROMPT)
        step("inject", **inject)
        RES["checks"]["inject_readback"] = bool(inject.get("readback"))
        if not inject.get("found") or not inject.get("readback"):
            RES.update(verdict="UNDECIDABLE", reason="injection_not_observed")
            save()
            return 3

        t_inject = time.time()
        parent = None
        while time.time() - t_inject < USER_WIN:
            parent = find_parent(NEEDLE)
            if parent:
                break
            await asyncio.sleep(POLL)
        step("user_ring", parent=parent, dt=round(time.time() - t_inject, 1))
        RES["rings"]["parent_session"] = parent
        if not parent:
            RES.update(verdict="UNDECIDABLE", reason="user_ring_missing")
            save()
            return 3

        # ---------- child ring ----------
        since_ms = int((t_inject - 5) * 1000)
        child = None
        deadline = time.time() + CHILD_WIN
        last_total = 0
        while time.time() < deadline:
            rows = children_of(parent, since_ms)
            last_total = len(rows)
            for sid, agent, model, tc in rows:
                if agent == "GN-004":
                    child = {"session_id": sid, "agent": agent, "model": model, "time_created": tc}
                    break
            step("child_poll", total=last_total, child=bool(child))
            if child:
                break
            await asyncio.sleep(2.0)
        RES["rings"]["child"] = child
        if not child:
            RES.update(verdict="UNDECIDABLE", reason="gn004_child_not_observed")
            save()
            return 3

        # ---------- identity ring: Cherry agents.db (registration is async; poll ≤10s) ----------
        row = None
        deadline = time.time() + 10
        while time.time() < deadline:
            row = cherry_row(child["session_id"])
            if row and not row.get("_error"):
                break
            await asyncio.sleep(0.5)
        RES["rings"]["cherry_row"] = row
        cfg = (row or {}).get("configuration") or {}
        gov_type = norm_gov(cfg.get("governanceType") or cfg.get("governance_type"))
        source = (row or {}).get("source")
        identity_ok = bool(row) and not row.get("_error") and gov_type == "GN-004" and source == "delegation"
        RES["checks"]["cherry_identity_ok"] = identity_ok
        RES["checks"]["cherry_governance_type"] = gov_type
        RES["checks"]["cherry_source"] = source

        # ---------- UI ring: governance dock member ----------
        ui = {"observed": False, "members": [], "main_zero": None}
        try:
            # fresh renderer state (closes leftover model-picker modal), then re-enter eureka/#agents
            try:
                await page.reload(wait_until="domcontentloaded", timeout=15000)
                await asyncio.sleep(2.0)
                st_ui = await page.evaluate("()=>{const s=window.store.getState(); return {m:!!(s.settings&&s.settings.madokaEnabled), h:location.hash};}")
                if not st_ui.get("m"):
                    try:
                        await page.locator("[data-madoka-switch] span[role=switch]").first.click(timeout=5000)
                    except Exception:
                        pass
                    await asyncio.sleep(3.0)
                await page.evaluate("()=>{location.hash='#/agents'}")
                await asyncio.sleep(2.0)
            except Exception:
                pass
            # open cluster tree panel via real mouse on ClusterTreeTrigger
            trig = page.locator('[data-insp-path*="ClusterTreeTrigger"]').first
            if await trig.count() > 0:
                box = await trig.bounding_box()
                if box:
                    await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                    await asyncio.sleep(2.0)
            # switch to 治理 view
            for sel in ("text=治理", '[data-gov-family="gn004"]'):
                try:
                    loc = page.locator(sel).first
                    if await loc.count() > 0 and await loc.is_visible():
                        await loc.click(timeout=4000)
                        await asyncio.sleep(1.0)
                except Exception:
                    pass
            deadline = time.time() + STEP_WIN
            while time.time() < deadline:
                members = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-gov-member]')).map(e => ({
                    id: e.getAttribute('data-gov-member'),
                    family: e.getAttribute('data-gov-family-of-member'),
                    entry: e.getAttribute('data-gov-entry'),
                    text: (e.innerText||'').slice(0,120)
                }))""")
                if members:
                    ui = {"observed": True, "members": members, "main_zero": None}
                    break
                await asyncio.sleep(0.8)
            try:
                ui["main_zero"] = await page.evaluate("""() => { const e=document.querySelector('[data-gov-main-zero]'); return e?e.getAttribute('data-gov-main-zero'):null; }""")
            except Exception:
                pass
        except Exception as e:
            ui["error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
        RES["rings"]["ui"] = ui
        ui_ok = ui["observed"] and any(
            m.get("family") == "gn004" and m.get("entry") == "task" for m in ui.get("members", [])
        )
        RES["checks"]["ui_identity_ok"] = bool(ui_ok)

        # ---------- verdict ----------
        if not identity_ok:
            RES.update(verdict="FAIL", reason="cherry_identity_not_stored")
            save()
            return 1
        if ui_ok:
            RES.update(verdict="PASS", reason="identity_db_and_ui_observed")
            save()
            return 0
        # DB identity is the root fix; UI display not observed -> honest UNDECIDABLE, not PASS
        RES.update(verdict="UNDECIDABLE", reason="identity_db_pass_ui_not_observed")
        save()
        return 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:
        RES.update(verdict="UNDECIDABLE", reason="exception:%s" % str(e)[:200])
        save()
        rc = 4
    print("MDLT_VERDICT=%s reason=%s" % (RES.get("verdict"), RES.get("reason")))
    print(json.dumps({"verdict": RES.get("verdict"), "reason": RES.get("reason"),
                      "checks": RES.get("checks"), "rings": RES.get("rings")},
                     ensure_ascii=False, indent=2)[:5000])
    sys.exit(rc)
