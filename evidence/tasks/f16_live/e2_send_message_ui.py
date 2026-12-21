# -*- coding: utf-8 -*-
"""E2 机械活测链路（SubTask 2.3）：经 UI 注入提示词发真实会话消息（deepseekapi 链路）。

手法：原生 value setter + input 事件 + Enter（手册 §二 bb_fire_session）。
I7 注入类自检：needle 在核侧 /session/{id}/message 可检索（C-2-1）。
失效面预判（手册 §二 2026-10-01 增补）：React 19 受控输入不被驱动 / isSendDisabled 锁
  ⇒ 失败时落红证（textarea 值 / 锁态 / loadingMap 现场），不冒充通过。
产物：e2_send_message_<ts>.json
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (ENTER_JS, GET_ACTIVE_JS, HERE, LOADING_STATE_JS,
                            cdp_lock, connect_page, core_find_needle,
                            db_core_id, ensure_agents_page, log,
                            native_fill_js, probe_onboarding_state, wait_until)

TA_SEL = 'textarea[placeholder*="在这里输入消息"]'


async def main():
    needle = f"E2-LIVETEST-NEEDLE-{int(time.time())}"
    result = {"entry": "机械活测链路·UI 注入提示词", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
              "needle": needle, "i7": {}, "steps": [], "verdict": None, "notes": []}
    async with cdp_lock("e2_send_message_ui", expected_seconds=300):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            result["i7"]["onboarding"] = ob
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障：{ob}")
                return await finish(result)
            await ensure_agents_page(cdp)

            active = await cdp.eval_js(GET_ACTIVE_JS)
            core_id = db_core_id(active["sessionId"]) if active.get("sessionId") else None
            result["steps"].append({"step": "active", "active": active, "core_id": core_id})
            if not core_id:
                result["verdict"] = "当前不可判定"
                result["notes"].append("活动会话无核 id 映射")
                return await finish(result)

            before = core_find_needle(core_id, needle)
            result["steps"].append({"step": "core_before", **before})

            # 空闲检查（isSendDisabled 锁前置）
            ld = await cdp.eval_js(LOADING_STATE_JS)
            result["steps"].append({"step": "loading_before", **ld})

            # 填 + Enter
            fill = await cdp.eval_js(native_fill_js(TA_SEL, f"{needle} 请只回复一个字：好"))
            result["steps"].append({"step": "native_fill", **fill})
            if not fill.get("found"):
                result["verdict"] = "当前不可判定"
                result["notes"].append("textarea 未命中")
                return await finish(result)
            readback = await cdp.eval_js(f"document.querySelector({json.dumps(TA_SEL)})?.value ?? null")
            await asyncio.sleep(0.5)
            enter = await cdp.eval_js(ENTER_JS)
            result["steps"].append({"step": "enter", **enter, "textarea_readback": (readback or "")[:60]})

            # 核侧轮询 needle（I7 注入类；B-1 deadline + B-2 心跳）
            t0 = time.monotonic()
            found = None
            last_n = before.get("msg_count", 0)
            while time.monotonic() - t0 < 90:
                await asyncio.sleep(4)
                cur = core_find_needle(core_id, needle)
                if cur.get("hits", 0) > 0:
                    found = cur
                    break
                if int(time.monotonic() - t0) % 12 < 4:
                    log(f"[wait] core needle ... {time.monotonic() - t0:.0f}/90s msg_count={cur.get('msg_count')}")
                last_n = cur.get("msg_count", last_n)
            result["i7"]["core_needle"] = found or core_find_needle(core_id, needle)
            result["i7"]["needle_found"] = bool(found)

            # UI 侧：用户消息上屏？
            ui_hit = await cdp.eval_js(
                f"document.body.textContent.includes({json.dumps(needle)})")
            result["i7"]["ui_needle_visible"] = ui_hit

            # 后续 30s 内是否有 assistant 行为（角色序列变化）
            await asyncio.sleep(8)
            after2 = core_find_needle(core_id, needle)
            result["i7"]["core_after_wait"] = after2
            # 锁态现场（若失败，归因用）
            ld_after = await cdp.eval_js(LOADING_STATE_JS)
            ta_val = await cdp.eval_js(f"document.querySelector({json.dumps(TA_SEL)})?.value ?? null")
            result["i7"]["post_site"] = {"loading": ld_after, "textarea_value": (ta_val or "")[:80]}

            if found:
                roles = after2.get("roles", [])
                has_assistant = "assistant" in roles
                result["verdict"] = "绿"
                result["notes"].append(
                    f"UI 注入 → 核侧产生行为：needle 命中 {found['hits']} 次，msg_count {before.get('msg_count')}→{after2.get('msg_count')}，roles尾段={roles}（assistant={'在' if has_assistant else '未到'}）"
                    + f"；UI 上屏={ui_hit}")
            else:
                result["verdict"] = "红"
                result["notes"].append(
                    f"90s 内核侧未检索到 needle（React19 受控输入/isSendDisabled 失效面候选）："
                    f"fill={fill} readback_len={len(readback or '')} post={result['i7']['post_site']}")
            return await finish(result)


async def finish(result):
    path = os.path.join(HERE, f"e2_send_message_{time.strftime('%Y%m%d_%H%M%S')}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"[evidence] {path}")
    print(json.dumps({"verdict": result["verdict"], "notes": result["notes"]}, ensure_ascii=False))
    return result


asyncio.run(main())
