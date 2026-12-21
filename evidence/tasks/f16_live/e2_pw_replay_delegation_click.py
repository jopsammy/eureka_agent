# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — 验收 B：委派区点击 → 子视图进入（§1.3 人类路径复现）。

selector 复用 e2_replay_delegation_click.py：侧栏「会话」tab → [data-delegation-role] → 只读视图徽章。
输入轨 = playwright 真实点击（locator.click，isTrusted=true）；断言/三值与既有脚本一致。
产物：e2_pw_i7/e2_pw_replay_delegation_click.json + screens/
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

from pw_e2lib import (SUBVIEW_STATE_JS, cdp_lock, click_selector, ev, finish,  # noqa: E402
                      get_trust_events, install_trust_probe, load_result_template, log,
                      prepare, snapshot, snap_diff, trust_summary, wait_for)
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
    result = load_result_template("B_委派区点击 → 子视图（playwright 真实点击）")
    async with cdp_lock("e2_pw_replay_delegation_click", expected_seconds=240):
        async with pw_connect() as w:
            page = w.page
            result["i7"]["prewarm"] = w.prewarm_result
            st = await prepare(page)
            result["steps"].append({"step": "prepare", "result": st})
            if not st.get("ok"):
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"前置失败：{st.get('reason')}")
                return finish(result, "e2_pw_replay_delegation_click")
            await install_trust_probe(page)

            try:
                await wait_for(page, "document.querySelectorAll('[data-delegation-role]').length > 0",
                               timeout=30, desc="delegated items > 0")
            except TimeoutError as e:
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"委派区锚点 [data-delegation-role] 命中 0：{e}")
                return finish(result, "e2_pw_replay_delegation_click")

            items = await ev(page, "Array.from(document.querySelectorAll('[data-delegation-role]')).map(e => ({role: e.getAttribute('data-delegation-role'), text: (e.textContent||'').replace(/\\s+/g,' ').slice(0,60)}))")
            result["steps"].append({"step": "delegated_items", "items": items})

            before = await snapshot(page)
            sub_before = await ev(page, SUBVIEW_STATE_JS)
            trust_mark = len(await get_trust_events(page))
            click = await click_selector(page, "[data-delegation-role]")
            clicks_trust = (await get_trust_events(page))[trust_mark:]
            result["steps"].append({"step": "real_click_delegation_item", "result": click,
                                    "trust": trust_summary(clicks_trust)})
            if not click.get("found"):
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"点击目标不可点击：{click}")
                return finish(result, "e2_pw_replay_delegation_click")

            entered = False
            try:
                await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="subview readonly badge")
                entered = True
            except TimeoutError:
                pass
            await asyncio.sleep(1)
            after = await snapshot(page)
            sub_after = await ev(page, SUBVIEW_STATE_JS)
            diff = snap_diff(before, after)
            result["i7"]["diff"] = diff
            result["i7"]["subview_before"] = sub_before
            result["i7"]["subview_after"] = sub_after
            result["i7"]["diff_nonempty"] = bool(diff)
            result["i7"]["trust"] = trust_summary(clicks_trust)
            result["i7"]["shot"] = await shot(page, "b_subview_entered")

            if not diff and not entered:
                result["verdict"] = "当前不可判定"
                result["notes"].append("I7：点击后 DOM/状态 diff 为空——观测动作发生性不成立")
            elif entered and sub_after.get("readonlyBadge", 0) > 0 and sub_after.get("subviewBack", 0) > 0:
                result["verdict"] = "绿"
                result["notes"].append("委派条目 playwright 真实点击 → 子会话只读视图进入成功（徽章 + 子视图返回按钮在位）")
            else:
                result["verdict"] = "红"
                result["notes"].append(f"diff 非空但未进入子视图：subview_after={sub_after}")
            return finish(result, "e2_pw_replay_delegation_click")


asyncio.run(main())
