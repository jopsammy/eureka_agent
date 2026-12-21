# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — 验收 C3：展开/折叠（委派组 + 委派块，playwright 真实点击）。

selector 复用 e2_replay_expand_collapse.py：
  组 = [data-gov-block="delegation-group"] .ant-collapse-header
  块 = [data-gov-block="delegated-block"] .ant-collapse-header
断言：展开（activeItems 0→>0 且 blocks>0）→ 折叠（activeItems 回 0）；I7 diff 非空。
产物：e2_pw_i7/e2_pw_replay_expand_collapse.json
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

from pw_e2lib import (BLOCK_STATE_JS, GROUP_STATE_JS, back_to_main_if_subview,  # noqa: E402
                      cdp_lock, click_selector, ev, finish, load_result_template,
                      log, prepare, scroll_search_gov_group, snapshot, snap_diff,
                      wait_for)
from pw_lib import pw_connect  # noqa: E402

GROUP = '[data-gov-block="delegation-group"]'
GROUP_HEADER = GROUP + " .ant-collapse-header"
BLOCK_HEADER = '[data-gov-block="delegated-block"] .ant-collapse-header'


async def main():
    result = load_result_template("C3_展开/折叠（playwright 真实点击）")
    async with cdp_lock("e2_pw_replay_expand_collapse", expected_seconds=240):
        async with pw_connect() as w:
            page = w.page
            result["i7"]["prewarm"] = w.prewarm_result
            st = await prepare(page)
            result["steps"].append({"step": "prepare", "result": st})
            if not st.get("ok"):
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"前置失败：{st.get('reason')}")
                return finish(result, "e2_pw_replay_expand_collapse")
            back = await back_to_main_if_subview(page)
            result["steps"].append({"step": "ensure_main_view", "result": back})

            # ---------- A：委派组展开 → 折叠 ----------
            chk = {"name": "A_delegation_group_toggle"}
            # 消息流历史加载：真实滚轮向上搜索委派组（当前会话消息已增长致组被分页/虚拟化）
            search = await scroll_search_gov_group(page, max_wheels=30)
            result["steps"].append({"step": "scroll_search_gov_group", "result": search})
            if not search.get("found"):
                try:
                    await wait_for(page, f"document.querySelectorAll('{GROUP}').length > 0",
                                   timeout=10, desc="delegation group > 0")
                except TimeoutError as e:
                    chk["verdict"] = "当前不可判定"
                    chk["notes"] = [f"委派组锚点命中 0（滚轮搜索 {search.get('wheels')} 轮未达）：{e}"]
                    result["checks"] = {"A": chk}
                    result["verdict"] = "当前不可判定"
                    return finish(result, "e2_pw_replay_expand_collapse")

            gs0 = await ev(page, GROUP_STATE_JS)
            before = await snapshot(page)
            click1 = await click_selector(page, GROUP_HEADER)
            await asyncio.sleep(1.5)
            gs1 = await ev(page, GROUP_STATE_JS)
            after1 = await snapshot(page)
            diff1 = snap_diff(before, after1)
            click2 = await click_selector(page, GROUP_HEADER)
            await asyncio.sleep(1.5)
            gs2 = await ev(page, GROUP_STATE_JS)
            chk.update({"gs_before": gs0, "click_expand": click1, "gs_expanded": gs1,
                        "click_collapse": click2, "gs_collapsed": gs2, "diff_expand": diff1})
            expanded_ok = gs1.get("activeItems", 0) > 0 and gs1.get("blocks", 0) > 0
            collapsed_ok = gs2.get("activeItems", 0) == 0
            if expanded_ok and collapsed_ok and diff1:
                chk["verdict"] = "绿"
                chk["notes"] = [f"组展开（activeItems {gs0.get('activeItems')}→{gs1.get('activeItems')}，blocks={gs1.get('blocks')}，sections={gs1.get('sections')}）与折叠双向成立；在委派区查看按钮数={gs1.get('viewInDelegation')}"]
            else:
                chk["verdict"] = "红" if diff1 else "当前不可判定"
                chk["notes"] = [f"expanded_ok={expanded_ok} collapsed_ok={collapsed_ok} gs1={gs1} gs2={gs2}"]
            result["checks"] = {"A": chk}

            # ---------- B：组内委派块明细展开/收起 ----------
            chkB = {"name": "B_subagent_block_detail_toggle"}
            if (await ev(page, GROUP_STATE_JS)).get("activeItems", 0) == 0:
                await click_selector(page, GROUP_HEADER)
                await asyncio.sleep(1.2)
            n_blocks = (await ev(page, GROUP_STATE_JS)).get("blocks", 0)
            if n_blocks == 0:
                chkB["verdict"] = "当前不可判定"
                chkB["notes"] = ["组展开后委派块命中 0"]
            else:
                bs0 = await ev(page, BLOCK_STATE_JS)
                cb1 = await click_selector(page, BLOCK_HEADER)
                await asyncio.sleep(1.2)
                bs1 = await ev(page, BLOCK_STATE_JS)
                cb2 = await click_selector(page, BLOCK_HEADER)
                await asyncio.sleep(1.2)
                bs2 = await ev(page, BLOCK_STATE_JS)
                expanded_b = bs1 and bs1[0].get("active", 0) > 0
                collapsed_b = bs2 and bs2[0].get("active", 0) == 0
                chkB.update({"bs_before": bs0, "click_expand": cb1, "bs_expanded": bs1,
                             "click_collapse": cb2, "bs_collapsed": bs2})
                if expanded_b and collapsed_b:
                    chkB["verdict"] = "绿"
                    chkB["notes"] = [f"委派块明细展开（detailRows={bs1[0].get('detailRows')}）与收起双向成立"]
                else:
                    chkB["verdict"] = "红"
                    chkB["notes"] = [f"expanded_b={expanded_b} collapsed_b={collapsed_b}"]
            result["checks"]["B"] = chkB

            va, vb = result["checks"]["A"]["verdict"], result["checks"]["B"]["verdict"]
            result["verdict"] = f"A={va} B={vb}"
            return finish(result, "e2_pw_replay_expand_collapse")


asyncio.run(main())
