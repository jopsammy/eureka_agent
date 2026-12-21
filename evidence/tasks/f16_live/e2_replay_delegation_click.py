# -*- coding: utf-8 -*-
"""E2 复现脚本 · 委派区点击（覆盖主控 §1.3：吞行/并行缺失/归类收纳的人类入口路径）。

路径：#/agents → 侧栏「会话」tab → 委派区（DelegatedList）→ 点击委派条目 → 子会话只读视图。
判据 J2：可重放 + I7 动作发生性（点击后 DOM/状态 diff 非空）。
三值：锚点命中 0 ⇒ 当前不可判定（C-2-1 DOM 类，不报产品红）。
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (CLICK_SESSIONS_TAB_JS, GET_ACTIVE_JS, SUBVIEW_STATE_JS,
                            cdp_lock, connect_page, dump_evidence, ensure_agents_page,
                            log, probe_onboarding_state, snap_diff, snapshot,
                            triple_click_js, wait_until)

ENTRY = "委派区点击（delegation-area click → 子视图）"


async def main():
    result = {"entry": ENTRY, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
              "i7": {}, "steps": [], "verdict": None, "notes": []}
    async with cdp_lock("e2_replay_delegation_click", expected_seconds=180):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            result["i7"]["onboarding"] = ob
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障未置标：{ob}")
                return await finish(result)
            await ensure_agents_page(cdp)

            # 步骤1：切到「会话」tab
            r = await cdp.eval_js(CLICK_SESSIONS_TAB_JS)
            result["steps"].append({"step": "click_sessions_tab", "result": r})
            if not r.get("found"):
                result["verdict"] = "当前不可判定"
                result["notes"].append("侧栏「会话」tab 未命中")
                return await finish(result)

            # 步骤2：等委派区条目（I7 DOM 类：锚点命中数）
            try:
                await wait_until(cdp, "document.querySelectorAll('[data-delegation-role]').length > 0",
                                 timeout=30, desc="delegated items > 0")
            except TimeoutError as e:
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"委派区锚点 [data-delegation-role] 命中 0（活动会话无子会话或面板未挂载）：{e}")
                return await finish(result)

            active = await cdp.eval_js(GET_ACTIVE_JS)
            items_info = await cdp.eval_js(
                "Array.from(document.querySelectorAll('[data-delegation-role]')).map(e => ({role: e.getAttribute('data-delegation-role'), text: (e.textContent||'').slice(0,50)}))")
            result["steps"].append({"step": "delegated_items_present", "active": active, "items": items_info})

            # 步骤3：点击第一个委派条目（三连），前后快照 diff（I7）
            before = await snapshot(cdp)
            sub_before = await cdp.eval_js(SUBVIEW_STATE_JS)
            click = await cdp.eval_js(triple_click_js("[data-delegation-role]"))
            result["steps"].append({"step": "triple_click_delegation_item", "result": click})
            if not click.get("found"):
                result["verdict"] = "当前不可判定"
                result["notes"].append("点击目标缺失")
                return await finish(result)

            # 等子视图出现（只读视图徽章）
            entered = False
            try:
                await wait_until(cdp, SUBVIEW_STATE_JS + ".readonlyBadge > 0",
                                 timeout=20, desc="subview readonly badge")
                entered = True
            except TimeoutError:
                pass
            await asyncio.sleep(1)
            after = await snapshot(cdp)
            sub_after = await cdp.eval_js(SUBVIEW_STATE_JS)
            diff = snap_diff(before, after)
            result["i7"]["diff"] = diff
            result["i7"]["subview_before"] = sub_before
            result["i7"]["subview_after"] = sub_after
            result["i7"]["diff_nonempty"] = bool(diff)

            if not diff:
                result["verdict"] = "当前不可判定"
                result["notes"].append("I7：点击后 DOM/状态 diff 为空——观测动作发生性不成立")
            elif entered and sub_after.get("readonlyBadge", 0) > 0 and sub_after.get("subviewBack", 0) > 0:
                result["verdict"] = "绿"
                result["notes"].append("委派条目点击 → 子会话只读视图进入成功（只读视图徽章 + 子视图返回按钮在位）")
            else:
                result["verdict"] = "红"
                result["notes"].append(f"diff 非空但未进入子视图：subview_after={sub_after}")
            return await finish(result)


async def finish(result):
    path = dump_evidence("e2_replay_delegation_click", result)
    result["_evidence"] = path
    print(json.dumps({"verdict": result["verdict"], "notes": result["notes"]}, ensure_ascii=False))
    return result


asyncio.run(main())
