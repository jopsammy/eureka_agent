# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — 验收 C4：终止按钮（playwright 真实键入注入 + 真实点击暂停）。

v2 纪律沿用（e2_replay_stop_button.py）：核侧持久化前置（I7 注入类）后才允许点击暂停。
路径：真实键入长任务 → Enter → 核侧 needle 落地 → 等暂停钮 → 真实点击 → UI 停 + 核侧流式定格。
产物：e2_pw_i7/e2_pw_replay_stop_button.json + screens/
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

from pw_e2lib import (FIND_PAUSE_JS, GET_ACTIVE_JS, LOADING_STATE_JS, TA_SEL,  # noqa: E402
                      cdp_lock, click_rect_of, ev, finish, get_trust_events,
                      install_trust_probe, load_result_template, log, prepare,
                      press_enter, snapshot, snap_diff, trust_summary,
                      type_into_textarea, wait_for)
from pw_lib import core_find_needle, db_core_id, pw_connect  # noqa: E402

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
    needle = f"E2-PW-STOP-{int(time.time())}"
    result = load_result_template("C4_终止按钮（playwright 真实输入轨）")
    result["needle"] = needle
    async with cdp_lock("e2_pw_replay_stop_button", expected_seconds=420):
        async with pw_connect() as w:
            page = w.page
            result["i7"]["prewarm"] = w.prewarm_result
            st = await prepare(page)
            result["steps"].append({"step": "prepare", "result": st})
            if not st.get("ok"):
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"前置失败：{st.get('reason')}")
                return finish(result, "e2_pw_replay_stop_button")
            await install_trust_probe(page)

            active = await ev(page, GET_ACTIVE_JS)
            core_id = db_core_id(active.get("sessionId")) if active.get("sessionId") else None
            if isinstance(core_id, dict):
                core_id = None
            result["steps"].append({"step": "active", "active": active, "core_id": core_id})
            if not core_id:
                result["verdict"] = "当前不可判定"
                result["notes"].append("活动会话无核 id 映射")
                return finish(result, "e2_pw_replay_stop_button")

            before_core = core_find_needle(core_id, needle)
            result["steps"].append({"step": "core_before", **before_core})

            text = f"{needle} count from 1 to 500, one number per line, do not stop, no explanation."
            trust_mark = len(await get_trust_events(page))
            typed = await type_into_textarea(page, text)
            key_events = (await get_trust_events(page))[trust_mark:]
            result["i7"]["typing"] = {"typed": typed, "trust": trust_summary(key_events)}
            await press_enter(page)
            result["steps"].append({"step": "fire_long_task", "typed_len": typed.get("value_len")})
            log(f"fired: typed_len={typed.get('value_len')}")

            # I7 注入类前置：核侧 user 消息持久化
            t0 = time.monotonic()
            landed = None
            while time.monotonic() - t0 < 60:
                await asyncio.sleep(3)
                cur = core_find_needle(core_id, needle)
                if cur.get("hits", 0) > 0:
                    landed = cur
                    break
                if int(time.monotonic() - t0) % 12 < 3:
                    log(f"[wait] core needle ... {time.monotonic() - t0:.0f}/60s msg_count={cur.get('msg_count')}")
            result["i7"]["core_needle_landed"] = landed
            if not landed:
                result["verdict"] = "当前不可判定"
                result["notes"].append("I7 注入类前置失败：60s 内核侧未持久化 needle——不得继续判")
                return finish(result, "e2_pw_replay_stop_button")

            # 等暂停按钮可见
            try:
                await wait_for(page, "!!document.querySelector('svg.lucide-circle-pause')",
                               timeout=30, desc="pause visible (turn running)")
                running = True
            except TimeoutError:
                running = False
            result["i7"]["turn_running"] = running
            if not running:
                result["verdict"] = "当前不可判定"
                result["notes"].append("核侧已落地但暂停按钮不可见（回合可能已完成）")
                return finish(result, "e2_pw_replay_stop_button")

            before_snap = await snapshot(page)
            ld_before = await ev(page, LOADING_STATE_JS)
            click = await click_rect_of(page, FIND_PAUSE_JS)
            result["steps"].append({"step": "real_click_pause", "result": click, "loading_before": ld_before})
            log(f"pause click: {click}")

            stopped = False
            try:
                await wait_for(page, "!document.querySelector('svg.lucide-circle-pause')",
                               timeout=30, desc="pause gone")
                stopped = True
            except TimeoutError:
                pass
            await asyncio.sleep(2)
            after_snap = await snapshot(page)
            diff = snap_diff(before_snap, after_snap)

            s1 = core_find_needle(core_id, needle)
            await asyncio.sleep(5)
            s2 = core_find_needle(core_id, needle)
            stream_frozen = (s1.get("msg_count") == s2.get("msg_count")
                             and s1.get("roles") == s2.get("roles"))
            result["i7"].update({"diff": diff, "stopped_ui": stopped,
                                 "core_sample1": s1, "core_sample2": s2,
                                 "stream_frozen": stream_frozen,
                                 "shot": await shot(page, "c4_after_stop")})

            if not diff and not stopped:
                result["verdict"] = "当前不可判定"
                result["notes"].append("I7：点击后 diff 空且暂停按钮仍在——观测动作发生性不成立")
            elif stopped and stream_frozen:
                result["verdict"] = "绿"
                result["notes"].append(
                    f"运行中回合真实点击暂停 → UI 停止（暂停按钮消失）+ 核侧流式定格（msg_count={s2.get('msg_count')}）")
            elif stopped and not stream_frozen:
                result["verdict"] = "红"
                result["notes"].append(
                    f"UI 已停但核侧流式未定格（s1={s1.get('msg_count')} s2={s2.get('msg_count')}）——UI/核割裂候选，修复归 F20")
            else:
                result["verdict"] = "红"
                result["notes"].append("暂停点击后 30s 回合未停——「终止无效」红证，修复归 F20")
            return finish(result, "e2_pw_replay_stop_button")


asyncio.run(main())
