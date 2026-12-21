# -*- coding: utf-8 -*-
"""F18 B2c · J1 真滚轮重试（新实例）：wheel 可用 ⇒ 真实 wheel 滚至底 + 帧证；死锁 ⇒ js_scrolltop 降级登记。
红先证：RED = 「滚到底后末条不可见」（反事实，应 false）。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from f18_b2_lib import AssertLog, TRUST_EVENTS_SINCE_JS, port_owners_check  # noqa: E402
from f18_b2c_common import (DLIST_SCROLL_BOTTOM_JS, DLIST_STATE_JS, ITEM_COUNT, TARGET,  # noqa: E402
                             LockTimeout, acquire_lock, dump_ev, ensure_target, shot)


async def run():
    A = AssertLog()
    ev = {"case": "j1_wheel", "target": TARGET, "ts_run": time.strftime("%Y-%m-%d %H:%M:%S")}
    ev["i7_port"] = port_owners_check()
    ev["i7_port"]["note"] = "4096 未拉起（渲染层案不依赖核）；I7 判定域=5173/9333"
    A.check(bool(ev["i7_port"]["owners"].get(5173)) and bool(ev["i7_port"]["owners"].get(9333)),
            "I7-进程类：5173/9333 owner 在场（4096 不依赖）")
    try:
        lock = await acquire_lock("f18_b2c_j1_wheel", 120)
    except LockTimeout:
        ev["verdict"] = "当前不可判定（锁争用 >120s）"
        ev["asserts"] = A.records
        dump_ev("j1_wheel", ev)
        return
    try:
        get_page_target()
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=True)
            A.check(bool(st0), "I7-DOM类：委派区在场 + active==TARGET", f"items={st0 and st0.get('itemCount')}")
            if not st0:
                ev["verdict"] = "当前不可判定（目标会话委派区未就位）"
                return
            since = await cdp.eval_js("Math.round(performance.now()) - 3000")
            st_before = st0.get("st", 0)
            ev["before"] = {"st": st_before, "sh": st0.get("sh"), "ch": st0.get("ch"),
                            "lastRect": st0.get("lastRect"), "vh": st0.get("vh")}
            # ---- 真滚轮试探（8s deadline：旧实例死锁即 TimeoutError）----
            wheel_ok = False
            try:
                await cdp.send("Input.dispatchMouseEvent",
                               {"type": "mouseMoved", "x": st0["listX"], "y": st0["listY"]}, timeout=8)
                for _ in range(6):
                    st_now = await cdp.eval_js(DLIST_STATE_JS)
                    if abs((st_now.get("st", 0) + st_now.get("ch", 0)) - st_now.get("sh", 0)) <= 3:
                        break
                    await cdp.send("Input.dispatchMouseEvent",
                                   {"type": "mouseWheel", "x": st0["listX"], "y": st0["listY"],
                                    "deltaX": 0, "deltaY": 400}, timeout=8)
                    await asyncio.sleep(0.4)
                st_mid = await cdp.eval_js(DLIST_STATE_JS)
                wheel_ok = st_mid.get("st", 0) > st_before
            except Exception as e:
                ev["wheel_err"] = f"{type(e).__name__}: {str(e)[:120]}"
                log(f"wheel dead: {ev['wheel_err']}")
            ev["wheel_moved"] = wheel_ok
            if not wheel_ok:
                await cdp.eval_js(DLIST_SCROLL_BOTTOM_JS)
                await asyncio.sleep(0.6)
            ev["scroll_via"] = "wheel" if wheel_ok else "js_scrolltop（降级：wheel 无位移或死锁）"
            await asyncio.sleep(0.5)
            st2 = await cdp.eval_js(DLIST_STATE_JS)
            vh = st2.get("vh", 602)
            lr2 = st2.get("lastRect") or {}
            at_bottom = abs((st2.get("st", 0) + st2.get("ch", 0)) - st2.get("sh", 0)) <= 3
            last_visible = 0 <= lr2.get("top", -1) and lr2.get("bottom", -1) <= vh and lr2.get("h", 0) >= 25
            ev["after"] = {"st": st2.get("st"), "ch": st2.get("ch"), "sh": st2.get("sh"),
                           "lastRect": lr2, "at_bottom": at_bottom, "last_visible": last_visible, "vh": vh}
            A.expect_fail(at_bottom and not last_visible, "RED-J1：滚到底后末条不可见（反事实）")
            A.check(at_bottom, "J1②：滚动至底", f"st/ch/sh={st2.get('st')}/{st2.get('ch')}/{st2.get('sh')}")
            A.check(last_visible, "J1②：滚动后末条视口内 + 行高≥25px", f"lastRect={lr2} vh={vh}")
            if wheel_ok:
                tev = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since})")
                wheels = [e for e in tev if e["type"] == "wheel"]
                ev["wheel_trust"] = {"n": len(wheels), "trusted": any(e["isTrusted"] for e in wheels)}
                A.check(any(e["isTrusted"] for e in wheels), "J1③：wheel 事件 trusted", json.dumps(wheels[-2:], ensure_ascii=False))
            ev["shot"] = await shot(cdp, "j1_wheel")
            ev["frame_evidence"] = "已得（帧管线活：截图在案）"
            ev["verdict"] = "绿（真滚轮）" if (A.all_ok and wheel_ok) else (
                "绿（js_scrolltop 降级，wheel 死锁登记）" if (A.all_ok and not wheel_ok) else "红")
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    ev["asserts"] = A.records
    dump_ev("j1_wheel", ev)
    print(json.dumps({"verdict": ev.get("verdict"), "scroll_via": ev.get("scroll_via"),
                      "fail": [r for r in A.records if not r["ok"]]}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=85)))
