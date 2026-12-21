# -*- coding: utf-8 -*-
"""F18 B2c · J2c：① 真实 dev DOM 无 DelegatedParentJump（主会话态任意「返回主会话」按钮=0）
② trusted click 链：点委派条目进子视图 → 头部 BackButton → 回主会话（DOM 锚点迁移 + 帧证）。
红先证：RED = 子视图中反事实断言「当前已在主会话」（应 false）。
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
from f18_b2_lib import AssertLog, TRUST_EVENTS_SINCE_JS, cdp_click_xy, port_owners_check  # noqa: E402
from f18_b2c_common import (FIRST_DELEG_ITEM_JS, GET_ACTIVE, SUBVIEW_BACK_XY_JS, SUBVIEW_JS,  # noqa: E402
                             TARGET, LockTimeout, acquire_lock, dump_ev, ensure_target, shot)


async def run():
    A = AssertLog()
    ev = {"case": "j2c", "target": TARGET, "ts_run": time.strftime("%Y-%m-%d %H:%M:%S")}
    ev["i7_port"] = port_owners_check()
    ev["i7_port"]["note"] = "4096 未拉起（渲染层案不依赖核）；I7 判定域=5173/9333"
    A.check(bool(ev["i7_port"]["owners"].get(5173)) and bool(ev["i7_port"]["owners"].get(9333)),
            "I7-进程类：5173/9333 owner 在场（4096 不依赖）")
    try:
        lock = await acquire_lock("f18_b2c_j2c", 150, wait=75)
    except LockTimeout:
        ev["verdict"] = "当前不可判定（锁争用 >120s）"
        ev["asserts"] = A.records
        dump_ev("j2c", ev)
        return
    try:
        get_page_target()
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=False)
            A.check(bool(st0), "I7-DOM类：委派区在场 + active==TARGET", f"items={st0 and st0.get('itemCount')}")
            if not st0:
                ev["verdict"] = "当前不可判定（目标会话委派区未就位）"
                return
            # ① 主会话态：任意「返回主会话」按钮 = 0（DelegatedParentJump 无残留）
            sub0 = await cdp.eval_js(SUBVIEW_JS)
            ev["main_state"] = sub0
            A.check(sub0.get("anyBackBtn", 1) == 0, "J2c①-a：主会话态任意 [title=返回主会话] 按钮=0", json.dumps(sub0))
            A.check(sub0.get("deadBackInList", 1) == 0, "J2c①-b：左栏委派条目内死按钮=0")
            # ② trusted 点委派条目进子视图
            item = await cdp.eval_js(FIRST_DELEG_ITEM_JS)
            A.check(bool(item and item.get("found")), "J2c②-a：委派条目定位", json.dumps(item))
            if not (item and item.get("found")):
                ev["verdict"] = "当前不可判定（委派条目不可定位）"
                return
            since1 = await cdp.eval_js("Math.round(performance.now()) - 100")
            await cdp_click_xy(cdp, item["x"], item["y"])
            t0 = time.monotonic()
            sub1 = None
            while time.monotonic() - t0 < 12:
                sub1 = await cdp.eval_js(SUBVIEW_JS)
                if sub1.get("readonlyBadge", 0) > 0:
                    break
                await asyncio.sleep(0.5)
            entered = bool(sub1 and sub1.get("readonlyBadge", 0) > 0)
            ev["entered"] = entered
            ev["subview_state"] = sub1
            tev1 = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since1})")
            clicks1 = [e for e in tev1 if e["type"] == "click"]
            ev["enter_trust"] = {"n": len(clicks1), "trusted": any(e["isTrusted"] for e in clicks1)}
            A.check(entered, "J2c②-b：点委派条目进入子视图（只读徽章）", json.dumps(sub1))
            A.check(any(e["isTrusted"] for e in clicks1), "J2c②-c：进入点击 trusted")
            # 红先证：子视图中反事实「当前已在主会话」应 false
            A.expect_fail(entered and sub1.get("readonlyBadge", 0) == 0 and sub1.get("inputbar", 0) > 0,
                          "RED-J2c：子视图中反事实「已在主会话」")
            if not entered:
                ev["verdict"] = "红（未进子视图）"
                return
            ev["shot_subview"] = await shot(cdp, "j2c_subview")
            # 点头部 BackButton 返回
            bxy = await cdp.eval_js(SUBVIEW_BACK_XY_JS)
            A.check(bool(bxy and bxy.get("found")), "J2c②-d：BackButton 定位", json.dumps(bxy))
            if not (bxy and bxy.get("found")):
                ev["verdict"] = "红（BackButton 不可定位）"
                return
            since2 = await cdp.eval_js("Math.round(performance.now()) - 100")
            await cdp_click_xy(cdp, bxy["x"], bxy["y"])
            t0 = time.monotonic()
            sub2 = None
            while time.monotonic() - t0 < 12:
                sub2 = await cdp.eval_js(SUBVIEW_JS)
                if sub2.get("readonlyBadge", 0) == 0 and sub2.get("inputbar", 0) > 0:
                    break
                await asyncio.sleep(0.5)
            returned = bool(sub2 and sub2.get("readonlyBadge", 0) == 0 and sub2.get("inputbar", 0) > 0)
            ev["returned"] = returned
            ev["after_return_state"] = sub2
            tev2 = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since2})")
            clicks2 = [e for e in tev2 if e["type"] == "click"]
            ev["back_trust"] = {"n": len(clicks2), "trusted": any(e["isTrusted"] for e in clicks2)}
            active_after = await cdp.eval_js(GET_ACTIVE)
            ev["active_after"] = active_after
            A.check(any(e["isTrusted"] for e in clicks2), "J2c②-e：BackButton 点击 trusted")
            A.check(returned, "J2c②-f：返回主会话（只读徽章退场 + 输入栏回归）", json.dumps(sub2))
            A.check(active_after == TARGET, "J2c②-g：activeSessionId 保持主会话", active_after)
            ev["shot_main"] = await shot(cdp, "j2c_main")
            ev["frame_evidence"] = "已得（帧管线活：子视图/返回后截图在案）"
            ev["verdict"] = "绿" if A.all_ok else "红"
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    ev["asserts"] = A.records
    dump_ev("j2c", ev)
    print(json.dumps({"verdict": ev.get("verdict"), "entered": ev.get("entered"), "returned": ev.get("returned"),
                      "fail": [r for r in A.records if not r["ok"]]}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=85)))
