# -*- coding: utf-8 -*-
"""W7-4 smoke: confirm the eureka agent executes an injected prompt on dev-47
(kernel model path) before running the full T10 cases.

Real prompt injection via the UI; checks the root kernel session appears and produces
an assistant text reply containing the nonce.
Exit 0 = PASS, 1 = FAIL, 3 = UNDECIDABLE.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import live_common as L  # noqa: E402

NONCE = "F39W74SMOKE%d" % int(time.time())
PROMPT = "请只回复一行文本：OK-SMOKE-%s。不要调用任何工具，不要解释。nonce=%s" % (NONCE, NONCE)
CASE_S = 120
STALL_S = 30
AVAIL_FLOOR_MB = 6144


async def main():
    res = {"case": "W74_smoke", "nonce": NONCE, "prompt": PROMPT, "value": None, "checks": {}}
    t0 = time.monotonic()
    last = t0
    try:
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            eu = await L.ensure_madoka_eureka(cdp, 120)
            res["boot"] = {"agents": agents.get("ok"), "eureka": eu.get("ok")}
            if not (agents.get("ok") and eu.get("ok")):
                res.update({"value": "UNDECIDABLE", "reason": "ui_not_ready"})
                return 3
            await cdp.eval(L.CLOSE_PANEL_JS)
            await cdp.eval(r"""
            (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(b) b.click(); return true; })()
            """)
            await asyncio.sleep(1.5)
            inj = await common.inject_prompt_robust(cdp, PROMPT)
            res["inject"] = inj
            common.progress({"phase": "injected", "ok": inj.get("ok"), "nonce": NONCE})
            if not inj.get("ok"):
                res.update({"value": "UNDECIDABLE", "reason": "injection_not_established"})
                return 3

            root = None
            injection_seen = False
            reply_seen = False
            seen_busy = False
            obs = []
            end = time.monotonic() + 75
            while time.monotonic() < end:
                now = time.monotonic()
                if now - t0 > CASE_S:
                    raise RuntimeError("case_timeout")
                if now - last > STALL_S:
                    raise RuntimeError("stall")
                if L.free_mb() < AVAIL_FLOOR_MB:
                    raise RuntimeError("avail_floor")
                if not root:
                    for s in L.kernel_sessions(200):
                        sid = s.get("id")
                        if not sid or s.get("parentID"):
                            continue
                        if NONCE in json.dumps(L.kernel_messages(sid), ensure_ascii=False):
                            root = sid
                            break
                if root:
                    msgs = L.kernel_messages(root)
                    blob = json.dumps(msgs, ensure_ascii=False)
                    if NONCE in blob:
                        injection_seen = True
                    for m in msgs:
                        info = m.get("info") if isinstance(m, dict) else {}
                        role = (info or {}).get("role") or (m.get("role") if isinstance(m, dict) else None)
                        text = "".join(str(p.get("text") or "") for p in (m.get("parts") or [])
                                       if isinstance(p, dict) and p.get("type") == "text")
                        if role == "assistant" and NONCE in text:
                            reply_seen = True
                    st = L.kernel_map_status().get(root)
                    if st == "busy":
                        seen_busy = True
                    row = {"t": round(time.monotonic() - t0, 1), "root": root, "status": st,
                           "injection_seen": injection_seen, "reply_seen": reply_seen}
                    obs.append(row)
                    common.progress({"phase": "observe", **row})
                    last = time.monotonic()
                    if reply_seen and st != "busy":
                        break
                await asyncio.sleep(1.5)
            res["root"] = root
            res["observations"] = obs
            checks = {
                "W74_smoke_root_found": bool(root),
                "W74_smoke_injection_in_kernel": injection_seen,
                "W74_smoke_kernel_busy_seen": seen_busy,
                "W74_smoke_assistant_reply_seen": reply_seen,
            }
            res["checks"] = checks
            if not root:
                res.update({"value": "UNDECIDABLE", "reason": "root_session_not_observed"})
                return 3
            if not injection_seen:
                res.update({"value": "UNDECIDABLE", "reason": "injection_not_in_kernel"})
                return 3
            core = [checks["W74_smoke_root_found"], checks["W74_smoke_injection_in_kernel"],
                    checks["W74_smoke_assistant_reply_seen"]]
            res["value"] = "PASS" if all(core) else "FAIL"
            if res["value"] == "FAIL":
                res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
            common.progress({"phase": "done", "value": res["value"], "checks": checks})
            return 0 if res["value"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.monotonic() - t0, 1)
        common.write("case_smoke.json", res)
        print(json.dumps({"value": res.get("value"), "reason": res.get("reason"),
                          "checks": res.get("checks"), "elapsed_s": res.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
