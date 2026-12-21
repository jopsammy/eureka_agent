# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — 验收 C2：子视图进入·返回 + 死按钮红证（playwright 真实点击）。

检查 A（死按钮红证，不修）：[data-delegation-role] [title="返回主会话"]（scope 限定）
  → 真实点击到达（trusted 事件 + 状态原地）→ 现状预期 RED（Sessions.tsx:334-336 同值 no-op；修复归 F18）。
检查 B（工作返回路径）：委派条目真实点击进子视图 → 子视图头部 BackButton 真实点击 → 主视图恢复。
产物：e2_pw_i7/e2_pw_replay_subview_enter_return.json + screens/
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pw_probe"))
sys.path.insert(0, HERE)

from pw_e2lib import (FIND_DEAD_BACK_JS, FIND_SUBVIEW_BACK_JS, GET_ACTIVE_JS,  # noqa: E402
                      SUBVIEW_STATE_JS, back_to_main_if_subview, cdp_lock,
                      click_rect_of, click_selector, ev, finish, get_trust_events,
                      install_trust_probe, load_result_template, log, prepare,
                      snapshot, snap_diff, trust_summary, wait_for)
from pw_lib import pw_connect  # noqa: E402

SCREENS = os.path.join(HERE, "e2_pw_i7", "screens")


async def shot(page, name):
    try:
        os.makedirs(SCREENS, exist_ok=True)
        p = os.path.join(SCREENS, f"{name}.png")
        await page.screenshot(path=p)
        return p
    except Exception as e:
        return f"ERR {e}"


async def main():
    result = load_result_template("C2_子视图进入·返回 + 死按钮（playwright 真实点击）")
    async with cdp_lock("e2_pw_replay_subview_enter_return", expected_seconds=240):
        async with pw_connect() as w:
            page = w.page
            result["i7"]["prewarm"] = w.prewarm_result
            st = await prepare(page)
            result["steps"].append({"step": "prepare", "result": st})
            if not st.get("ok"):
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"前置失败：{st.get('reason')}")
                return finish(result, "e2_pw_replay_subview_enter_return")
            await install_trust_probe(page)
            back = await back_to_main_if_subview(page)
            result["steps"].append({"step": "ensure_main_view", "result": back})

            # ---------- 检查 A：死按钮 ----------
            chk = {"name": "A_dead_button_返回主会话(委派区条目)"}
            try:
                await wait_for(page, "document.querySelectorAll('[data-delegation-role] [title=\"返回主会话\"]').length > 0",
                               timeout=30, desc="dead buttons > 0")
            except TimeoutError as e:
                chk["verdict"] = "当前不可判定"
                chk["notes"] = [f"死按钮锚点命中 0：{e}"]
                result["checks"] = {"A": chk}
                result["verdict"] = "当前不可判定"
                return finish(result, "e2_pw_replay_subview_enter_return")

            active_before = await ev(page, GET_ACTIVE_JS)
            before = await snapshot(page)
            trust_mark = len(await get_trust_events(page))
            click = await click_rect_of(page, FIND_DEAD_BACK_JS)
            clicks = (await get_trust_events(page))[trust_mark:]
            await asyncio.sleep(2.5)
            active_after = await ev(page, GET_ACTIVE_JS)
            sub_after = await ev(page, SUBVIEW_STATE_JS)
            after = await snapshot(page)
            diff = snap_diff(before, after)
            chk.update({
                "click": click, "clicks_seen": clicks, "trust": trust_summary(clicks),
                "active_before": active_before, "active_after": active_after,
                "subview_after": sub_after, "diff": diff,
            })
            click_happened = click.get("found") and trust_summary(clicks)["by_type"].get("click", {}).get("trusted", 0) >= 1
            state_unchanged = (active_before.get("sessionId") == active_after.get("sessionId")
                               and sub_after.get("readonlyBadge", 0) == 0)
            if not click_happened:
                chk["verdict"] = "当前不可判定"
                chk["notes"] = ["I7：真实点击未到达（trusted click 未见）——观测动作发生性不成立"]
            elif state_unchanged:
                chk["verdict"] = "红（产品缺陷复现·死按钮）"
                chk["notes"] = [
                    "真实点击已到达（trusted click 事件在案）但 activeSessionId 不变 + 未进子视图 + 主视图无变化",
                    "根因登记：Sessions.tsx:334-336 setActiveSessionId(parent_session_id) 与现值同值 ⇒ no-op（主控 §1.3）；修复归 F18",
                ]
            else:
                chk["verdict"] = "绿（死按钮已修复？）"
                chk["notes"] = [f"点击后状态变化：active {active_before} → {active_after}"]
            result["checks"] = {"A": chk}

            # ---------- 检查 B：进子视图 → 子视图返回 ----------
            chkB = {"name": "B_subview_enter_then_back"}
            click2 = await click_selector(page, "[data-delegation-role]")
            entered = False
            try:
                await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="enter subview")
                entered = True
            except TimeoutError:
                pass
            chkB["enter_click"] = click2
            chkB["entered"] = entered
            if not entered:
                chkB["verdict"] = "当前不可判定" if not click2.get("found") else "红"
                chkB["notes"] = ["委派条目点击后未进子视图"]
                result["checks"]["B"] = chkB
                return finish(result, "e2_pw_replay_subview_enter_return")
            await asyncio.sleep(1)
            before_b = await snapshot(page)
            back_b = await click_rect_of(page, FIND_SUBVIEW_BACK_JS)
            restored = False
            try:
                await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge === 0", timeout=20, desc="back to main view")
                restored = True
            except TimeoutError:
                pass
            await asyncio.sleep(1)
            after_b = await snapshot(page)
            sub_final = await ev(page, SUBVIEW_STATE_JS)
            diff_b = snap_diff(before_b, after_b)
            chkB.update({"back_click": back_b, "restored": restored,
                         "subview_final": sub_final, "diff": diff_b,
                         "shot": await shot(page, "c2_after_return")})
            if not back_b.get("found"):
                chkB["verdict"] = "当前不可判定"
                chkB["notes"] = ["子视图返回按钮未命中"]
            elif restored and diff_b:
                chkB["verdict"] = "绿"
                chkB["notes"] = ["子视图头部 BackButton 真实点击 → 主视图恢复（只读徽章消失 + diff 非空）"]
            else:
                chkB["verdict"] = "红"
                chkB["notes"] = [f"返回未恢复：restored={restored} diff={list(diff_b.keys())}"]
            result["checks"]["B"] = chkB

            va, vb = result["checks"]["A"]["verdict"], result["checks"]["B"]["verdict"]
            if va.startswith("红") and vb == "绿":
                result["verdict"] = "复现成功（A=死按钮红证留档，B=工作返回路径绿）"
            else:
                result["verdict"] = f"A={va} B={vb}"
            return finish(result, "e2_pw_replay_subview_enter_return")


asyncio.run(main())
