# -*- coding: utf-8 -*-
"""W7-2 smoke: real UI prompt injection -> kernel turn exists (model pipeline alive).

Establishes the observation baseline before the target cases: (1) injection happened
(textarea cleared + Enter), (2) kernel receives the nonce in a fresh root session,
(3) assistant produces an assistant part. Writes smoke.json. Exit 0 = observed turn.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = r"D:\eureka_agent\test_reports\f39\w7\live_20261105"
sys.path.insert(0, LIVE)
import live_common as L  # noqa: E402

OUT = os.path.join(HERE, "smoke.json")
NONCE = "F39SMK%d" % int(time.time())
PROMPT = "这是连通性冒烟测试。请只回复一行：PONG-%s（不要调用任何工具）。nonce=%s" % (NONCE, NONCE)


def progress(obj):
    print("PROGRESS " + json.dumps(obj, ensure_ascii=False), flush=True)
    pf = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if pf:
        try:
            with open(pf, "a", encoding="utf-8") as fh:
                fh.write("PROGRESS " + json.dumps(obj, ensure_ascii=False) + "\n")
        except Exception:
            pass


async def main() -> int:
    started = time.time()
    res = {"case": "smoke_inject", "nonce": NONCE, "prompt": PROMPT}
    try:
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            eu = await L.ensure_madoka_eureka(cdp, 120)
            res["agents"] = agents.get("ok")
            res["eureka_ok"] = eu.get("ok")
            progress({"phase": "agents", "ok": agents.get("ok"), "eureka": eu.get("ok")})
            add = await cdp.eval(r"""
            (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(!b) return {ok:false}; b.click(); return {ok:true}; })()
            """)
            res["add_session"] = add
            await asyncio.sleep(1.5)
            dom = await L.snap(cdp)
            res["inject"] = await L.inject_prompt(cdp, PROMPT)
            progress({"phase": "inject", "ok": (res.get("inject") or {}).get("ok")})

            t0 = L.now_ms()
            deadline = time.monotonic() + 90
            hit = None
            while time.monotonic() < deadline:
                for s in L.kernel_sessions(160):
                    sid = s.get("id")
                    if not sid or s.get("parentID"):
                        continue
                    if int((s.get("time") or {}).get("updated") or 0) < t0:
                        continue
                    msgs = L.kernel_messages(sid)
                    if NONCE in json.dumps(msgs, ensure_ascii=False):
                        hit = {"sessionId": sid, "title": s.get("title")}
                        break
                if hit:
                    break
                await asyncio.sleep(1.5)
            res["session_hit"] = hit
            progress({"phase": "kernel_hit", "found": bool(hit)})
            if not hit:
                res["value"] = "UNDECIDABLE"
                res["reason"] = "nonce_not_found_in_kernel"
                return 3
            # wait for assistant text
            deadline2 = time.monotonic() + 45
            assistant = None
            while time.monotonic() < deadline2:
                msgs = L.kernel_messages(hit["sessionId"])
                for m in msgs:
                    info = m.get("info") or m
                    if info.get("role") == "assistant":
                        txt = L.text_of_message(m)
                        if txt.strip():
                            assistant = txt.strip()[:400]
                            break
                if assistant:
                    break
                await asyncio.sleep(1.5)
            res["assistant_text"] = assistant
            res["value"] = "PASS" if assistant else "UNDECIDABLE"
            if not assistant:
                res["reason"] = "assistant_text_absent"
                return 3
            return 0
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.time() - started, 1)
        try:
            with open(OUT, "w", encoding="utf-8") as fh:
                json.dump(res, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass
        print(json.dumps({"value": res.get("value"), "session": (res.get("session_hit") or {}).get("sessionId"),
                          "assistant": bool(res.get("assistant_text")), "elapsed_s": res.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
