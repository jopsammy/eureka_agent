# -*- coding: utf-8 -*-
"""Real MDLT (dev-49): drive the Cherry UI, inject ONE prompt, and observe whether the
three governance subagents (GN-004 / Geass / Homura) actually load their own instrument
skill through the real kernel.

Rings: injection(readback+DB needle) -> delegation(child sessions) -> skill(tool parts).
Walls: internal watchdog 110s; adapter case wall 120s.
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

CDP = 9382
VITE_PORT = "5222"
OUT = r"D:\eureka_agent\test_reports\mdlt_gov_skill_20261110\mdlt_run.json"
DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
WATCHDOG_S = 110
CHILD_WIN = 90
USER_WIN = 15
POLL = 1.0

STAMP = time.strftime("%H%M%S")
NEEDLE = "MDLT-GOV-SKILL-%s" % STAMP
PROMPT = (
    "%s 只做观测，不写任何文件。请用 task 工具并行拉起三个子代理：subagent_type 分别为 "
    "GN-004、Geass、Homura。给每个子代理的 prompt 只写：『只做观测，不写文件；调用 skill 工具"
    "加载你自己的治理仪器（GN-004 用 G3-gn004-eurekaspec-review，Geass 用 "
    "G1-geass-contract-forge，Homura 用 G2-homura-agentsmd-forge），然后回复是否成功与 "
    "Base directory。』。全部返回后只回复 done。"
) % NEEDLE

EXPECT = {"GN-004": "G3-gn004-eurekaspec-review", "Geass": "G1-geass-contract-forge", "Homura": "G2-homura-agentsmd-forge"}
RES = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "needle": NEEDLE, "prompt": PROMPT,
       "targets": {"cdp": CDP, "vite": VITE_PORT, "db": DB}, "steps": [], "checks": {},
       "verdict": None, "reason": None}
_lock = threading.Lock()


def step(k, **v):
    e = {"step": k, "t": time.strftime("%H:%M:%S"), **v}
    RES["steps"].append(e)
    print("[step]", k, json.dumps(v, ensure_ascii=False)[:300], flush=True)
    save()


def save():
    with _lock:
        try:
            tmp = OUT + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(RES, f, ensure_ascii=False, indent=2)
            os.replace(tmp, OUT)
        except Exception:
            pass


def watchdog():
    time.sleep(WATCHDOG_S)
    RES["verdict"] = RES.get("verdict") or "UNDECIDABLE"
    RES["reason"] = RES.get("reason") or "watchdog_deadline"
    save()
    print("WATCHDOG_EXIT", flush=True)
    os._exit(3)


def db():
    return sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)


def find_parent(needle):
    try:
        c = db()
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
        c = db()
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


def skill_part(sid):
    try:
        c = db()
        best = None
        for (data,) in c.execute("select data from part where session_id=?", (sid,)):
            try:
                p = json.loads(data)
            except Exception:
                continue
            if p.get("type") == "tool" and p.get("tool") == "skill":
                best = p
        return best
    except Exception:
        return None


async def main():
    threading.Thread(target=watchdog, daemon=True).start()
    t0 = time.time()
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception as e:
        RES.update(verdict="UNDECIDABLE", reason="prewarm_fail:%s" % str(e)[:80])
        save()
        return 3

    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE_PORT in p.url), pages[0])
        await page.bring_to_front()
        step("connect", url=page.url)

        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.0)
        # close any modal
        for _ in range(3):
            if await page.evaluate("() => document.querySelectorAll('.ant-modal-content').length") == 0:
                break
            await page.keyboard.press("Escape")
            await asyncio.sleep(0.5)

        # real UI: new session
        try:
            await page.get_by_text("添加会话", exact=True).first.click(timeout=5000)
            step("new_session_click", ok=True)
        except Exception as e:
            step("new_session_click", ok=False, err=str(e)[:120])
        await asyncio.sleep(2.0)

        # inject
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
        RES["checks"]["kernel_user_needle"] = bool(parent)
        RES["parent_session"] = parent
        if not parent:
            RES.update(verdict="UNDECIDABLE", reason="user_ring_missing")
            save()
            return 3

        since_ms = int((t_inject - 5) * 1000)
        found = {}
        deadline = time.time() + CHILD_WIN
        last = 0
        while time.time() < deadline:
            rows = children_of(parent, since_ms)
            for sid, agent, model, tc in rows:
                if agent in EXPECT and agent not in found:
                    part = skill_part(sid)
                    if part:
                        st = part.get("state") or {}
                        found[agent] = {
                            "session_id": sid, "model": model,
                            "skill_name": (st.get("input") or {}).get("name"),
                            "status": st.get("status"),
                        }
                elif agent in EXPECT:
                    found[agent] = dict(found.get(agent) or {}, session_id=sid, model=model, status="pending")
            step("child_poll", have=sorted(found.keys()), total=len(rows))
            if len([k for k, v in found.items() if v.get("status") == "completed"]) >= 3:
                break
            await asyncio.sleep(2.0)

        RES["children"] = found
        # judge
        results = {}
        for agent, want in EXPECT.items():
            f = found.get(agent)
            if not f:
                results[agent] = "MISSING"
            elif f.get("status") == "completed" and f.get("skill_name") == want:
                results[agent] = "PASS"
            elif f.get("status") and f.get("status") != "completed":
                results[agent] = "FAIL:" + str(f.get("status"))
            else:
                results[agent] = "INCOMPLETE"
        RES["results"] = results
        if all(v == "PASS" for v in results.values()):
            RES.update(verdict="PASS", reason="all_three_loaded")
            save()
            return 0
        if any(str(v).startswith("FAIL") for v in results.values()):
            RES.update(verdict="FAIL", reason="skill_load_failed")
            save()
            return 1
        RES.update(verdict="UNDECIDABLE", reason="children_or_skill_not_observed")
        save()
        return 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:
        RES.update(verdict="UNDECIDABLE", reason="exception:%s" % str(e)[:160])
        save()
        rc = 4
    print("MDLT_VERDICT=%s reason=%s" % (RES.get("verdict"), RES.get("reason")))
    print(json.dumps({"verdict": RES.get("verdict"), "results": RES.get("results"),
                      "children": RES.get("children"), "parent": RES.get("parent_session")},
                     ensure_ascii=False, indent=2))
    sys.exit(rc)
