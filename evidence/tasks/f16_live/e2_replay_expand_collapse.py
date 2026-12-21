# -*- coding: utf-8 -*-
"""E2 复现脚本 · 展开/折叠（主控 §1.3 吞行/归类收纳的消息流侧入口）。

路径：消息流委派组（DelegationGroup）折叠头点击 → 展开（分节/条目出现）→ 再折叠；
     组内委派块（SubagentBlock）头点击 → 明细面板展开/收起。
判据 J2 + I7（diff 非空）。锚点命中 0 ⇒ 当前不可判定。
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (SUBVIEW_STATE_JS, cdp_lock, connect_page, dump_evidence,
                            ensure_agents_page, log, probe_onboarding_state,
                            snap_diff, snapshot, triple_click_js, wait_until)

GROUP = '[data-gov-block="delegation-group"]'
GROUP_HEADER = GROUP + ' .ant-collapse-header'
BLOCK = '[data-gov-block="delegated-block"]'
BLOCK_HEADER = BLOCK + ' .ant-collapse-header'

GROUP_STATE_JS = r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  if (!g) return { group: 0 };
  return {
    group: 1,
    total: g.getAttribute('data-delegation-total'),
    running: g.getAttribute('data-delegation-running'),
    done: g.getAttribute('data-delegation-done'),
    failed: g.getAttribute('data-delegation-failed'),
    activeItems: g.querySelectorAll('.ant-collapse-item-active').length,
    sections: g.querySelectorAll('[data-delegation-section]').length,
    sectionHeaders: g.querySelectorAll('[data-delegation-section-header]').length,
    blocks: g.querySelectorAll('[data-gov-block="delegated-block"]').length,
    viewInDelegation: Array.from(g.querySelectorAll('button')).filter(b => /在委派区查看/.test(b.textContent || '')).length,
  };
})()"""

BLOCK_STATE_JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('[data-gov-block="delegated-block"]'));
  return bs.slice(0, 5).map(b => ({
    active: b.querySelectorAll('.ant-collapse-item-active').length,
    detailRows: b.querySelectorAll('[class*="DetailRow"], [class*="EmptyDetail"]').length,
    head: (b.textContent || '').replace(/\s+/g, ' ').slice(0, 60),
  }));
})()"""


async def main():
    result = {"entry": "展开/折叠（委派组 + 委派块）", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
              "checks": {}, "verdict": None, "notes": []}
    async with cdp_lock("e2_replay_expand_collapse", expected_seconds=240):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障：{ob}")
                return await finish(result)
            await ensure_agents_page(cdp)
            st = await cdp.eval_js(SUBVIEW_STATE_JS)
            if st.get("readonlyBadge", 0) > 0:
                result["verdict"] = "当前不可判定"
                result["notes"].append("当前停在子视图，主消息流不可观测")
                return await finish(result)

            # 检查 A：委派组展开 → 折叠
            chk = {"name": "A_delegation_group_toggle"}
            try:
                await wait_until(cdp, f"document.querySelectorAll('{GROUP}').length > 0",
                                 timeout=30, desc="delegation group > 0")
            except TimeoutError as e:
                chk["verdict"] = "当前不可判定"
                chk["notes"] = [f"委派组锚点命中 0（活动会话无委派组或分页未达）：{e}"]
                result["checks"]["A"] = chk
                result["verdict"] = "当前不可判定"
                return await finish(result)

            gs0 = await cdp.eval_js(GROUP_STATE_JS)
            before = await snapshot(cdp)
            click1 = await cdp.eval_js(triple_click_js(GROUP_HEADER))
            await asyncio.sleep(1.5)
            gs1 = await cdp.eval_js(GROUP_STATE_JS)
            after1 = await snapshot(cdp)
            diff1 = snap_diff(before, after1)
            click2 = await cdp.eval_js(triple_click_js(GROUP_HEADER))
            await asyncio.sleep(1.5)
            gs2 = await cdp.eval_js(GROUP_STATE_JS)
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
            result["checks"]["A"] = chk

            # 检查 B：组内委派块明细展开/收起（先确保组展开）
            chkB = {"name": "B_subagent_block_detail_toggle"}
            if (await cdp.eval_js(GROUP_STATE_JS)).get("activeItems", 0) == 0:
                await cdp.eval_js(triple_click_js(GROUP_HEADER))
                await asyncio.sleep(1.2)
            n_blocks = (await cdp.eval_js(GROUP_STATE_JS)).get("blocks", 0)
            if n_blocks == 0:
                chkB["verdict"] = "当前不可判定"
                chkB["notes"] = ["组展开后委派块命中 0"]
            else:
                bs0 = await cdp.eval_js(BLOCK_STATE_JS)
                cb1 = await cdp.eval_js(triple_click_js(BLOCK_HEADER))
                await asyncio.sleep(1.2)
                bs1 = await cdp.eval_js(BLOCK_STATE_JS)
                cb2 = await cdp.eval_js(triple_click_js(BLOCK_HEADER))
                await asyncio.sleep(1.2)
                bs2 = await cdp.eval_js(BLOCK_STATE_JS)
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
            return await finish(result)


async def finish(result):
    path = dump_evidence("e2_replay_expand_collapse", result)
    result["_evidence"] = path
    print(json.dumps({"verdict": result["verdict"]}, ensure_ascii=False))
    return result


asyncio.run(main())
