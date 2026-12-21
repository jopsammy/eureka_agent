# -*- coding: utf-8 -*-
"""E2 复现脚本 · 终止按钮 v2（主控 §1.3「终止无效」的人类入口路径）。

v2 修正（2026-10-05，器械假绿教训）：v1 在「核侧确认回合真实存在」之前点击暂停，
  3.8s 报绿但 needle 核侧命中 0——abort 先于核持久化，整案为无效观测。
  v2 强制 C-2-1 注入类前置：needle 核侧可检索（user 消息已持久化）后才允许点击暂停。

路径：UI 注入长任务 → 核侧确认 user 消息持久化 → 点击「暂停」→
      断言：暂停按钮消失 + 核侧流式终止（5s 双采样 assistant 无新增）。
产品语义如实记录，失效留红证（修复归 F20）。
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (ENTER_JS, GET_ACTIVE_JS, LOADING_STATE_JS,
                            cdp_lock, connect_page, core_find_needle,
                            db_core_id, dump_evidence, ensure_agents_page,
                            log, native_fill_js, probe_onboarding_state,
                            snap_diff, snapshot, wait_until)

TA_SEL = 'textarea[placeholder*="在这里输入消息"]'
PAUSE_CLICK_JS = r"""(() => {
  const svg = document.querySelector('svg.lucide-circle-pause');
  if (!svg) return { found: false };
  const b = svg.closest('button') || svg.parentElement;
  for (const t of ['mousedown', 'mouseup', 'click']) b.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
  return { found: true };
})()"""


async def main():
    needle = f"E2-STOP2-{int(time.time())}"
    result = {"entry": "终止按钮 v2（主输入区暂停）", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
              "needle": needle, "i7": {}, "steps": [], "verdict": None, "notes": [],
              "v1_superseded": "v1 判绿无效：核侧前置缺失，abort 先于持久化（needle hits=0, msg_count=5 不变）——本 v2 取代"}
    async with cdp_lock("e2_replay_stop_button_v2", expected_seconds=420):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            result["i7"]["onboarding"] = ob
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障：{ob}")
                return await finish(result)
            await ensure_agents_page(cdp)
            active = await cdp.eval_js(GET_ACTIVE_JS)
            core_id = db_core_id(active["sessionId"])
            result["steps"].append({"step": "active", "core_id": core_id})

            before = core_find_needle(core_id, needle)
            result["steps"].append({"step": "core_before", **before})

            fill = await cdp.eval_js(native_fill_js(
                TA_SEL, f"{needle} 请从 1 数到 500，每个数字单独一行，不要停，不要解释。"))
            await asyncio.sleep(0.5)
            await cdp.eval_js(ENTER_JS)
            result["steps"].append({"step": "fire_long_task", "fill": fill})

            # I7 注入类前置：核侧 user 消息持久化（否则不得点击暂停）
            t0 = time.monotonic()
            landed = None
            while time.monotonic() - t0 < 60:
                await asyncio.sleep(3)
                cur = core_find_needle(core_id, needle)
                if cur.get("hits", 0) > 0:
                    landed = cur
                    break
                log(f"[wait] core needle ... {time.monotonic() - t0:.0f}/60s msg_count={cur.get('msg_count')}")
            result["i7"]["core_needle_landed"] = landed
            if not landed:
                result["verdict"] = "当前不可判定"
                result["notes"].append("I7 注入类前置失败：60s 内核侧未持久化 needle（发送未落地）——按 C-2-1 不得继续判")
                return await finish(result)

            # 等暂停按钮可见（回合在跑）
            try:
                await wait_until(cdp, "!!document.querySelector('svg.lucide-circle-pause')",
                                 timeout=30, desc="pause visible (turn running)", poll=1.0)
                running = True
            except TimeoutError:
                running = False
            result["i7"]["turn_running"] = running
            if not running:
                # 回合已完成（数 500 太快？）——取 core roles 判定
                result["verdict"] = "当前不可判定"
                result["notes"].append("核侧已落地但暂停按钮不可见（回合可能已完成），无运行中回合可停")
                return await finish(result)

            # 点击暂停
            before_snap = await snapshot(cdp)
            ld_before = await cdp.eval_js(LOADING_STATE_JS)
            click = await cdp.eval_js(PAUSE_CLICK_JS)
            result["steps"].append({"step": "click_pause", "result": click, "loading_before": ld_before})

            stopped = False
            try:
                await wait_until(cdp, "!document.querySelector('svg.lucide-circle-pause')",
                                 timeout=30, desc="pause gone", poll=1.0)
                stopped = True
            except TimeoutError:
                pass
            await asyncio.sleep(2)
            after_snap = await snapshot(cdp)
            diff = snap_diff(before_snap, after_snap)

            # 核侧流式终止双采样（间隔 5s，msg_count 与 roles 应定格）
            s1 = core_find_needle(core_id, needle)
            await asyncio.sleep(5)
            s2 = core_find_needle(core_id, needle)
            stream_frozen = (s1.get("msg_count") == s2.get("msg_count")
                             and s1.get("roles") == s2.get("roles"))
            result["i7"].update({"diff": diff, "stopped_ui": stopped,
                                 "core_sample1": s1, "core_sample2": s2,
                                 "stream_frozen": stream_frozen})

            if not diff and not stopped:
                result["verdict"] = "当前不可判定"
                result["notes"].append("I7：点击后 diff 空且暂停按钮仍在——观测动作发生性不成立")
            elif stopped and stream_frozen:
                result["verdict"] = "绿"
                result["notes"].append(
                    f"运行中回合点击暂停 → UI 停止（暂停按钮消失）+ 核侧流式定格（msg_count={s2.get('msg_count')}，roles 尾段={s2.get('roles')}）")
            elif stopped and not stream_frozen:
                result["verdict"] = "红"
                result["notes"].append(
                    f"UI 已停但核侧流式未定格（s1={s1.get('msg_count')} s2={s2.get('msg_count')}）——UI/核割裂候选，修复归 F20")
            else:
                result["verdict"] = "红"
                result["notes"].append("暂停点击后 30s 回合未停——「终止无效」红证，修复归 F20")
            return await finish(result)


async def finish(result):
    path = dump_evidence("e2_replay_stop_button", result)
    result["_evidence"] = path
    print(json.dumps({"verdict": result["verdict"], "notes": result["notes"]}, ensure_ascii=False))
    return result


asyncio.run(main())
