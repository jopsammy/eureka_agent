# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — 验收 A：真实输入驱动（点击 + 键入 + Enter）+ trusted 证据 + deepseek 注入。

配方：pw_prewarm（空页唤醒）→ playwright connect_over_cdp(9333) → 真实输入轨：
  A1  playwright locator 真实点击「会话」tab（I7 diff 非空 + isTrusted=true）
  A1c JS dispatch 三连点击对照（isTrusted=false）——「可信输入」差异证据
  A2  真实点击聚焦 textarea → page.keyboard.type 逐键键入 → page.keyboard.press('Enter')
      → 核侧 needle 持久化（I7 注入类）——deepseek 注入链路
产物：e2_pw_i7/e2_pw_smoke.json + e2_pw_i7/screens/*.png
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

from pw_e2lib import (GET_ACTIVE_JS, TA_SEL, cdp_lock, click_button_text,  # noqa: E402
                      click_selector, ensure_active_session, ensure_sessions_tab,
                      ev, finish, get_trust_events, install_trust_probe,
                      load_result_template, log, press_enter, snapshot, snap_diff,
                      trust_summary, type_into_textarea, wait_for)
from pw_lib import core_find_needle, db_core_id, pw_connect  # noqa: E402

JS_TRIPLE_CLICK_TAB = r"""(() => {
  const bs = Array.from(document.querySelectorAll('button'));
  const b = bs.find(x => (x.textContent || '').trim() === '智能体');
  if (!b) return { found: false };
  for (const t of ['mousedown', 'mouseup', 'click']) {
    b.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
  }
  return { found: true, js_dispatch: true };
})()"""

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
    needle = f"E2-PW-NEEDLE-{int(time.time())}"
    result = load_result_template("A_playwright_real_input + deepseek 注入")
    result["needle"] = needle

    async with cdp_lock("e2_pw_smoke", expected_seconds=420):
        async with pw_connect() as w:
            page = w.page
            result["i7"]["prewarm"] = w.prewarm_result
            result["steps"].append({"step": "connect", "url": page.url})

            ob = await ev(page, "(() => ({ flag: localStorage.getItem('onboarding-completed'), hash: location.hash }))()")
            result["i7"]["onboarding"] = ob
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障：{ob}")
                return finish(result, "e2_pw_smoke")
            if ob.get("hash") != "#/agents":
                await ev(page, "location.hash = '#/agents'")
                await wait_for(page, "document.querySelectorAll('textarea').length > 0", 60, "agents page")

            await install_trust_probe(page)

            # ---------- A1：真实点击 tab（先确保在「智能体」tab，使「会话」点击必产生 diff） ----------
            setup = await click_button_text(page, "智能体", timeout=15)
            await asyncio.sleep(0.8)
            result["steps"].append({"step": "A1_setup_click_agents_tab", "result": setup})

            before = await snapshot(page)
            trust_before = len(await get_trust_events(page))
            r1 = await click_button_text(page, "会话", timeout=15)
            result["steps"].append({"step": "A1_real_click_sessions_tab", "result": r1})
            if not r1.get("found"):
                result["verdict"] = "当前不可判定"
                result["notes"].append("「会话」tab 按钮未命中")
                return finish(result, "e2_pw_smoke")
            try:
                await wait_for(page, "document.querySelectorAll('[data-rfd-drag-handle-draggable-id]').length > 0",
                               timeout=15, desc="sessions list visible")
                tab_ok = True
            except TimeoutError:
                tab_ok = False
            await asyncio.sleep(0.8)
            after = await snapshot(page)
            diff1 = snap_diff(before, after)
            trust1 = trust_summary(await get_trust_events(page), since_t=None)
            ev1 = [e for e in await get_trust_events(page)]
            recent1 = ev1[trust_before:]
            result["i7"]["A1_real_click"] = {
                "diff": diff1, "diff_nonempty": bool(diff1), "tab_ok": tab_ok,
                "snapshot_before": before, "snapshot_after": after,
                "trust_recent": trust_summary(recent1),
                "trust_recent_raw": recent1[-8:],
                "shot": await shot(page, "a1_after_real_click"),
            }
            log(f"A1 real click: diff={list(diff1.keys())} trusted_recent={trust_summary(recent1)['trusted']}")

            # ---------- A1c：JS dispatch 对照（不可信） ----------
            trust_mark = len(await get_trust_events(page))
            rj = await ev(page, JS_TRIPLE_CLICK_TAB)
            await asyncio.sleep(0.8)
            js_events = (await get_trust_events(page))[trust_mark:]
            result["i7"]["A1c_js_dispatch_contrast"] = {
                "result": rj, "trust_events": trust_summary(js_events), "raw": js_events[-6:],
            }
            log(f"A1c JS dispatch: {trust_summary(js_events)}")

            # 回到「会话」tab（真实点击）
            r_back = await click_button_text(page, "会话", timeout=15)
            result["steps"].append({"step": "A1_back_to_sessions_tab", "result": r_back})
            await asyncio.sleep(0.5)

            # ---------- 切活动会话 → 目标会话 ----------
            sw = await ensure_active_session(page)
            result["steps"].append({"step": "switch_active_session", "result": sw})
            log(f"active session: {json.dumps(sw, ensure_ascii=False)[:220]}")

            # ---------- A2：真实键入 + Enter（deepseek 注入） ----------
            ld0 = await ev(page, "(() => ({ pause: !!document.querySelector('svg.lucide-circle-pause') }))()")
            result["steps"].append({"step": "A2_pre_send_loading", **ld0})
            if ld0.get("pause"):
                result["notes"].append("发送前检测到运行中回合（pause 在场）——等 60s 或按现状继续")

            text = f"{needle} reply one word: ok"
            trust_mark2 = len(await get_trust_events(page))
            snap_typing_before = await snapshot(page)
            typed = await type_into_textarea(page, text)
            key_events = (await get_trust_events(page))[trust_mark2:]
            result["i7"]["A2_typing"] = {
                "typed": typed, "trust_events": trust_summary(key_events),
                "trust_raw_tail": key_events[-6:],
            }
            log(f"A2 typed len={typed.get('value_len')} trust={trust_summary(key_events)}")

            ta_before_enter = await ev(page, f"document.querySelector({json.dumps(TA_SEL)})?.value ?? null")
            await press_enter(page)
            await asyncio.sleep(2.0)
            ta_after_enter = await ev(page, f"document.querySelector({json.dumps(TA_SEL)})?.value ?? null")
            snap_typing_after = await snapshot(page)
            result["i7"]["A2_enter"] = {
                "value_before_enter": (ta_before_enter or "")[:120],
                "value_after_enter": (ta_after_enter or "")[:120],
                "cleared": (ta_before_enter or "") != (ta_after_enter or ""),
                "snapshot_before": snap_typing_before,
                "snapshot_after": snap_typing_after,
                "diff": snap_diff(snap_typing_before, snap_typing_after),
            }
            result["i7"]["A2_shot_after_enter"] = await shot(page, "a2_after_enter")

            # 核侧 needle（I7 注入类）
            active = await ev(page, GET_ACTIVE_JS)
            core_id = db_core_id(active.get("sessionId")) if active.get("sessionId") else None
            if isinstance(core_id, dict):
                core_id = None
            result["steps"].append({"step": "A2_active", "active": active, "core_id": core_id})
            found = None
            if core_id:
                t0 = time.monotonic()
                while time.monotonic() - t0 < 90:
                    cur = core_find_needle(core_id, needle)
                    if cur.get("hits", 0) > 0:
                        found = cur
                        break
                    if int(time.monotonic() - t0) % 15 < 3:
                        log(f"[wait] core needle ... {time.monotonic() - t0:.0f}/90s msg_count={cur.get('msg_count')}")
                    await asyncio.sleep(3)
            result["i7"]["core_needle"] = found or (core_find_needle(core_id, needle) if core_id else {"err": "no core_id"})
            result["i7"]["needle_found"] = bool(found)
            ui_hit = await ev(page, f"document.body.textContent.includes({json.dumps(needle)})")
            result["i7"]["ui_needle_visible"] = ui_hit
            result["i7"]["A2_shot_final"] = await shot(page, "a2_final")

            # ---------- 汇总 ----------
            trusted_click = result["i7"]["A1_real_click"]["trust_recent"]["by_type"].get("click", {}).get("trusted", 0)
            untrusted_js = result["i7"]["A1c_js_dispatch_contrast"]["trust_events"]["by_type"].get("click", {}).get("trusted", 0)
            typed_trusted = result["i7"]["A2_typing"]["trust_events"]["by_type"].get("keydown", {}).get("trusted", 0)
            input_trusted = result["i7"]["A2_typing"]["trust_events"]["by_type"].get("input", {}).get("trusted", 0)
            checks = {
                "click_real_trusted_ge1": trusted_click >= 1,
                "click_diff_nonempty": bool(result["i7"]["A1_real_click"]["diff"]),
                "js_dispatch_untrusted_click": untrusted_js == 0 and result["i7"]["A1c_js_dispatch_contrast"]["trust_events"]["by_type"].get("click", {}).get("n", 0) >= 1,
                "type_keydown_trusted_ge10": typed_trusted >= 10,
                "type_value_len_ok": (typed.get("value_len") or 0) >= len(text) * 0.8,
                "needle_core_found": bool(found),
            }
            result["checks"] = checks
            if all(checks.values()):
                result["verdict"] = "绿（A 达标：真实点击/键入均 trusted，diff 非空，核侧注入落地）"
            else:
                result["verdict"] = "红" if checks["needle_core_found"] else "当前不可判定"
            result["notes"].append(
                f"trusted_click={trusted_click} js_untrusted_click_n={result['i7']['A1c_js_dispatch_contrast']['trust_events']['by_type'].get('click', {}).get('n', 0)} "
                f"typed_keydown_trusted={typed_trusted} input_trusted={input_trusted} "
                f"value_len={typed.get('value_len')} needle={bool(found)}")
            return finish(result, "e2_pw_smoke")


asyncio.run(main())
