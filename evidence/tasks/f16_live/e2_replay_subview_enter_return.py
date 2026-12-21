# -*- coding: utf-8 -*-
"""E2 复现脚本 · 子视图进入·返回 + 「返回主会话」死按钮红证（主控 §1.3 死按钮/中断两条入口）。

检查 A（死按钮红证，不修）：委派区条目内 DelegatedParentJump（title=返回主会话，scope 限定）
  → 挂捕获监听证明点击到达 → 三连点击 → 断言：activeSessionId 不变 + 仍在主视图（readonlyBadge=0）
  → 现状预期 RED（死功能 no-op，Sessions.tsx:405-414 / :334-336，修复归 F18）。
检查 B（工作返回路径）：委派条目点击进子视图 → 子视图头部 BackButton → 主视图恢复（三重判据反转）。
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (CLICK_SESSIONS_TAB_JS, CLICK_SUBVIEW_BACK_JS,
                            GET_ACTIVE_JS, GET_CLICKS_JS,
                            SUBVIEW_STATE_JS, cdp_lock, connect_page, dump_evidence,
                            ensure_agents_page, inject_marker_js, log,
                            probe_onboarding_state, snap_diff, snapshot,
                            triple_click_js, wait_until)

DEAD_SEL = '[data-delegation-role] [title="返回主会话"]'


async def main():
    result = {"entry": "子视图进入·返回 + 死按钮", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
              "checks": {}, "verdict": None, "notes": []}
    async with cdp_lock("e2_replay_subview_enter_return", expected_seconds=240):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障：{ob}")
                return await finish(result)
            await ensure_agents_page(cdp)
            await cdp.eval_js(CLICK_SESSIONS_TAB_JS)

            # 若上一脚本停在子视图，先回主视图
            st0 = await cdp.eval_js(SUBVIEW_STATE_JS)
            if st0.get("readonlyBadge", 0) > 0:
                await cdp.eval_js(CLICK_SUBVIEW_BACK_JS)
                await asyncio.sleep(1.5)

            # ---------- 检查 A：死按钮 ----------
            chk = {"name": "A_dead_button_返回主会话(委派区条目)"}
            try:
                await wait_until(cdp, f"document.querySelectorAll({json.dumps(DEAD_SEL)}).length > 0",
                                 timeout=30, desc="dead buttons > 0")
            except TimeoutError as e:
                chk["verdict"] = "当前不可判定"
                chk["notes"] = [f"死按钮锚点命中 0：{e}"]
                result["checks"]["A"] = chk
                return await finish(result)

            active_before = await cdp.eval_js(GET_ACTIVE_JS)
            mark = await cdp.eval_js(inject_marker_js(DEAD_SEL, "dead_back"))
            await cdp.eval_js("window.__e2_clicks = []")
            before = await snapshot(cdp)
            click = await cdp.eval_js(triple_click_js(DEAD_SEL))
            await asyncio.sleep(2.5)  # 留状态迁移窗
            clicks = await cdp.eval_js(GET_CLICKS_JS)
            active_after = await cdp.eval_js(GET_ACTIVE_JS)
            sub_after = await cdp.eval_js(SUBVIEW_STATE_JS)
            after = await snapshot(cdp)
            diff = snap_diff(before, after)
            chk.update({
                "marker_injected": mark, "click_result": click, "clicks_seen": clicks,
                "active_before": active_before, "active_after": active_after,
                "subview_after": sub_after, "diff": diff,
            })
            click_happened = len(clicks) > 0
            state_unchanged = (active_before.get("sessionId") == active_after.get("sessionId")
                               and sub_after.get("readonlyBadge", 0) == 0)
            if not click_happened:
                chk["verdict"] = "当前不可判定"
                chk["notes"] = ["I7：捕获监听未见到 click——观测动作发生性不成立"]
            elif state_unchanged:
                chk["verdict"] = "红（产品缺陷复现·死按钮）"
                chk["notes"] = [
                    "点击已到达（捕获监听见 click）但 activeSessionId 不变 + 未进子视图 + 主视图无变化",
                    "根因登记：Sessions.tsx:334-336 setActiveSessionId(parent_session_id) 与现值同值 ⇒ no-op（主控 §1.3）；修复归 F18",
                ]
            else:
                chk["verdict"] = "绿（死按钮已修复？）"
                chk["notes"] = [f"点击后状态发生变化：active {active_before} → {active_after}，subview={sub_after}"]
            result["checks"]["A"] = chk

            # ---------- 检查 B：进子视图 → 子视图返回 ----------
            chkB = {"name": "B_subview_enter_then_back"}
            click2 = await cdp.eval_js(triple_click_js("[data-delegation-role]"))
            entered = False
            try:
                await wait_until(cdp, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="enter subview")
                entered = True
            except TimeoutError:
                pass
            chkB["enter_click"] = click2
            chkB["entered"] = entered
            if not entered:
                chkB["verdict"] = "当前不可判定" if not click2.get("found") else "红"
                chkB["notes"] = ["委派条目点击后未进子视图"]
                result["checks"]["B"] = chkB
                return await finish(result)
            await asyncio.sleep(1)
            before_b = await snapshot(cdp)
            back = await cdp.eval_js(CLICK_SUBVIEW_BACK_JS)
            restored = False
            try:
                await wait_until(cdp, SUBVIEW_STATE_JS + ".readonlyBadge === 0", timeout=20, desc="back to main view")
                restored = True
            except TimeoutError:
                pass
            await asyncio.sleep(1)
            after_b = await snapshot(cdp)
            sub_final = await cdp.eval_js(SUBVIEW_STATE_JS)
            diff_b = snap_diff(before_b, after_b)
            chkB.update({"back_click": back, "restored": restored,
                         "subview_final": sub_final, "diff": diff_b})
            if not back.get("found"):
                chkB["verdict"] = "当前不可判定"
                chkB["notes"] = ["子视图返回按钮未命中"]
            elif restored and diff_b:
                chkB["verdict"] = "绿"
                chkB["notes"] = ["子视图头部 BackButton → 主视图恢复（只读徽章消失 + diff 非空）"]
            else:
                chkB["verdict"] = "红"
                chkB["notes"] = [f"返回未恢复：restored={restored} diff={list(diff_b.keys())}"]
            result["checks"]["B"] = chkB

            # 汇总：A 红（预期死按钮）+ B 绿 ⇒ 复现成功
            va, vb = result["checks"]["A"]["verdict"], result["checks"]["B"]["verdict"]
            if va.startswith("红") and vb == "绿":
                result["verdict"] = "复现成功（A=死按钮红证留档，B=工作返回路径绿）"
            else:
                result["verdict"] = f"A={va} B={vb}"
            return await finish(result)


async def finish(result):
    path = dump_evidence("e2_replay_subview_enter_return", result)
    result["_evidence"] = path
    print(json.dumps({"verdict": result["verdict"],
                      "checks": {k: v.get("verdict") for k, v in result["checks"].items()}}, ensure_ascii=False))
    return result


asyncio.run(main())
