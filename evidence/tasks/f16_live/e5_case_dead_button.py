# -*- coding: utf-8 -*-
"""F16 E5 对抗用例 · 按钮失效（dead_button）：点击到达 ⇒ 必须产生状态迁移/可见变化。

不变量断言句（三选一 · (b) 失败关闭形态）：
  「点击事件到达按钮后，在 2.5s 状态迁移窗内必须产生 I7 可观测效果
    （snap_diff 非空 或 相关状态位迁移〔activeSessionId / 子视图只读徽章〕）；
    点击到达而窗口内零效果且未显式失败 = 红（死按钮）。」

窗口标定：2.5s 状态迁移窗 = E2 既有标定（e2_replay_subview_enter_return.py 同窗，
  点击→React 处理→重渲染≪1s，×2.5 安全系数）。

入口选取（2026-10-05 实测锚点）：
  - 失效入口 = 委派区条目内 [title=返回主会话]（DelegatedParentJump 死按钮，
    Sessions.tsx:405-414 → :334-336 同值 no-op；E2 红证 e2_results.json coverage_matrix[1]）。
  - 健康入口 = 委派区条目本体 [data-delegation-role]（点击进子视图，readonlyBadge 0→1；
    E2 绿证 e2_replay_subview_enter_return.py 检查B）——进入后由子视图头部 BackButton 返回。
  - （首跑教训登记：消息流委派组折叠头 [data-gov-block=delegation-group] 在当前活动会话
    消息流中命中 0——该锚点依赖消息流内含委派组的会话，故健康入口改取委派区条目，与失效入口同面板。）

本案特殊性（如实登记）：
  - 缺陷不是注入的，是产品既有缺陷（修复归 F18）。③ DEFECT 跑 = 对失效入口执行判据 ⇒ 红（产品缺陷复现）。
  - ①/④ GREEN = 对健康入口执行同一判据 ⇒ 绿——同时是「F18 修复后」的代理对照
    （F18 修复落地后，③ 跑应转绿；本案即 F18 回归用例）。
  - ⑤ 摘除探针（不挂捕获监听）⇒ 点击到达不可证 ⇒ 按 C-2-1 只能「当前不可判定」（回红路径）。
"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (CLICK_SESSIONS_TAB_JS, CLICK_SUBVIEW_BACK_JS,
                            GET_ACTIVE_JS, GET_CLICKS_JS, SUBVIEW_STATE_JS,
                            cdp_lock, connect_page, ensure_agents_page,
                            inject_marker_js, log, probe_onboarding_state,
                            snap_diff, snapshot, triple_click_js, wait_until)
from e5_case_lib import (_assert, base_doc, expect_assert, record,
                         write_redgreen)

DEAD_SEL = '[data-delegation-role] [title="返回主会话"]'
HEALTHY_SEL = '[data-delegation-role]'


async def _reset_main_view(cdp):
    st = await cdp.eval_js(SUBVIEW_STATE_JS)
    if st.get("readonlyBadge", 0) > 0:
        await cdp.eval_js(CLICK_SUBVIEW_BACK_JS)
        await asyncio.sleep(1.5)


async def _click_and_measure(cdp, selector, tag, with_listener=True, settle=2.5):
    """点击并测量 I7 效果。返回 dict(clicks_seen, diff, state_changed, ...)。
    state_changed = activeSessionId 迁移 ∨ 子视图只读徽章迁移。"""
    if with_listener:
        await cdp.eval_js(inject_marker_js(selector, tag))
    await cdp.eval_js("window.__e2_clicks = []")
    active_before = (await cdp.eval_js(GET_ACTIVE_JS)).get("sessionId")
    sub_before = await cdp.eval_js(SUBVIEW_STATE_JS)
    before = await snapshot(cdp)
    click = await cdp.eval_js(triple_click_js(selector))
    await asyncio.sleep(settle)
    clicks = await cdp.eval_js(GET_CLICKS_JS) if with_listener else []
    active_after = (await cdp.eval_js(GET_ACTIVE_JS)).get("sessionId")
    sub_after = await cdp.eval_js(SUBVIEW_STATE_JS)
    after = await snapshot(cdp)
    diff = snap_diff(before, after)
    state_changed = (active_before != active_after
                     or sub_before.get("readonlyBadge", 0) != sub_after.get("readonlyBadge", 0))
    return {"clicks_seen": len(clicks), "click_result": click, "diff": diff,
            "state_changed": state_changed,
            "active_before": active_before, "active_after": active_after,
            "readonlyBadge": [sub_before.get("readonlyBadge", 0), sub_after.get("readonlyBadge", 0)]}


def button_works(m, with_listener=True):
    """判据函数：点击到达 ∧ （diff 非空 ∨ 状态迁移）。无监听器/到达未证 ⇒ 不可判（None）。"""
    if not with_listener or m["clicks_seen"] == 0:
        return None  # 当前不可判定（C-2-1：点击到达未证实）
    return bool(m["diff"]) or m["state_changed"]


def green_assertions(m, evidence, step):
    checks = [
        ("点击到达(监听证)", m["clicks_seen"] > 0),
        ("I7_diff非空∨状态迁移", bool(m["diff"]) or m["state_changed"]),
        ("判据=绿", button_works(m) is True),
    ]
    return record(evidence, step, checks,
                  key_numbers={"clicks": m["clicks_seen"], "diff_keys": list(m["diff"].keys()),
                               "readonlyBadge": m["readonlyBadge"],
                               "active": [m["active_before"], m["active_after"]]})


def defect_assertions(m, evidence):
    checks = [
        ("点击到达(监听证)", m["clicks_seen"] > 0),
        ("红_diff空", not m["diff"]),
        ("红_状态未迁移", not m["state_changed"]),
        ("判据=红", button_works(m) is False),
    ]
    return record(evidence, "③DEFECT缺陷存在红", checks,
                  red_attribution_anchor={
                      "defect_stack": ["产品缺陷（非注入）：Sessions.tsx:405-414 按钮 → :334-336 "
                                        "setActiveSessionId(parent_session_id) 与当前 activeSessionId 同值 ⇒ no-op"],
                      "log_line": [f"clicks_seen={m['clicks_seen']}（捕获监听证明点击到达）"],
                      "state_snapshot": [f"activeSessionId {m['active_before']} → {m['active_after']}（不变）"
                                          f" readonlyBadge {m['readonlyBadge'][0]}→{m['readonlyBadge'][1]} diff={list(m['diff'].keys())}（空）"],
                      "attribution": "到达已证而效果缺席 ⇒ 死按钮（窗口内未达终态且未显式失败）⇒ 红归因于产品缺陷，修复归 F18",
                  })


def ablation_assertions(m, evidence):
    checks = [
        ("监听器已摘除", True),
        ("判据=当前不可判定(非绿)", button_works(m, with_listener=False) is None),
    ]
    return record(evidence, "⑤摘除探针⇒回红", checks,
                  attribution="无捕获监听 ⇒ 点击到达不可证 ⇒ 按 C-2-1 只能当前不可判定 ⇒ 监听证是承重点")


async def run():
    doc = base_doc(
        "dead_button",
        "点击到达后 2.5s 窗口内必须产生可观测效果（diff 非空 ∨ 状态迁移）；到达而零效果且未显式失败 = 红",
        "非注入——产品既有死按钮（Sessions.tsx:334-336 同值 no-op）；GREEN=健康入口（委派区条目点击进子视图）作修复后代理对照",
        {"state_window": "2.5s = E2 同标定（React 处理+重渲染≪1s ×2.5 安全系数）",
         "healthy_entry": "委派区条目 [data-delegation-role]（E2 绿证路径）；消息流委派组折叠头锚点在当前会话命中 0（首跑教训，登记）"})
    ev = doc["evidence"]
    async with cdp_lock("e5_case_dead_button", expected_seconds=300):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            if ob.get("flag") != "true":
                doc["overall"] = None
                doc["blocked"] = f"onboarding 屏障：{ob}"
                write_redgreen("dead_button", doc)
                return doc, None
            await ensure_agents_page(cdp)
            await cdp.eval_js(CLICK_SESSIONS_TAB_JS)
            await _reset_main_view(cdp)

            try:
                await wait_until(cdp, f"document.querySelectorAll({json.dumps(DEAD_SEL)}).length > 0",
                                 timeout=30, desc="dead button anchor > 0")
                await wait_until(cdp, f"document.querySelectorAll({json.dumps(HEALTHY_SEL)}).length > 0",
                                 timeout=30, desc="healthy delegation item > 0")
            except TimeoutError as e:
                doc["overall"] = None
                doc["blocked"] = f"锚点命中 0（C-2-1 DOM 类 ⇒ 当前不可判定）：{e}"
                write_redgreen("dead_button", doc)
                return doc, None

            log("=== ① GREEN（健康入口：委派区条目点击进子视图）===")
            g = await _click_and_measure(cdp, HEALTHY_SEL, "healthy_item", with_listener=True, settle=3.0)
            r1 = green_assertions(g, ev, "①GREEN")
            await _reset_main_view(cdp)  # 返回主视图，还原初态

            log("=== ② RED（反事实断言，期望 AssertionError）===")
            r2 = expect_assert(lambda: _assert(not g["diff"], "counterfactual held: diff non-empty"),
                               "②RED反事实(diff==空)", ev)
            r2 &= expect_assert(lambda: _assert(button_works(g) is False, "counterfactual held: works==True"),
                                "②RED反事实(判据==红)", ev)

            log("=== ③ DEFECT（失效入口：返回主会话死按钮）===")
            d = await _click_and_measure(cdp, DEAD_SEL, "dead_back", with_listener=True)
            r3 = defect_assertions(d, ev)
            await _reset_main_view(cdp)

            log("=== ④ 消融缺陷⇒回绿（代理：健康入口复测）===")
            g2 = await _click_and_measure(cdp, HEALTHY_SEL, "healthy_item2", with_listener=True, settle=3.0)
            r4 = green_assertions(g2, ev, "④回绿(健康入口代理·F18修复后对照)")
            await _reset_main_view(cdp)

            log("=== ⑤ 摘除探针⇒回红（死按钮·无捕获监听）===")
            ab = await _click_and_measure(cdp, DEAD_SEL, "dead_back_no_listener", with_listener=False)
            r5 = ablation_assertions(ab, ev)
            await _reset_main_view(cdp)

    doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2, "3_defect_red": r3,
                        "4_ablate_defect_restore_green": r4, "5_ablate_probe_back_indeterminate": r5}
    doc["overall"] = all([r1, r2, r3, r4, r5])
    path = write_redgreen("dead_button", doc)
    log(f"overall={doc['overall']}")
    return doc, path


if __name__ == "__main__":
    doc, _ = asyncio.run(run())
    raise SystemExit(0 if doc["overall"] else 1)
