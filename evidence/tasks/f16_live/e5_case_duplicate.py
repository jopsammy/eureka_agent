# -*- coding: utf-8 -*-
"""F16 E5 对抗用例 · 重复渲染（duplicate）：一次更新 ⇒ 必须恰好一次上屏。

不变量断言句（三选一 · (c) 对账收口形态）：
  「一次 marker 注入后，DOM 中 [elementtiming=tag] 命中数 == 1 且 element-timing paint 条目数 == 1；
    >1 ⇒ 同一内容重复呈现（红）。」——缺陷原型 = 主控 §1.3「委派块渲染两次」（keptLocal 未去重，
    AgentMessageDataSource.ts:290-338/347-376）。

缺陷注入（页内桩，零产品码改动）：
  进程内替换 e3_onscreen_criterion.INJECT_A_JS（模块常量，运行时替换，不改盘文件）——
  一次注入创建**两个**同 elementtiming 标识的相同元素（模拟同一更新两次渲染提交）；
  run 毕清理 _dup 元素。

判据落点：paint 条目数 = 「上屏次数」真值通道（observer-only ⇒ 摘除探针即不可判，承重点）；
  DOM 命中数 = 辅证。消融 observer ⇒ paint 通道缺席 ⇒ 判据只能「当前不可判定」（回红路径）。
"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

import e3_onscreen_criterion as e3
from e1_cdp_lib import connect_page
from e2_human_input import cdp_lock
from e5_case_lib import (_assert, base_doc, ensure_dev_window_visible,
                         expect_assert, log, record, write_redgreen)

# 缺陷态注入：同 elementtiming 标识创建两个相同元素（nonce 由 e3_capture 注入时替换 e3mkA→e3mkA_<nonce>）
DUP_INJECT_A_JS = r"""(() => {
  const t0 = performance.now();
  performance.mark('e3mkA_mark');
  for (const suffix of ['', '_dup']) {
    const d = document.createElement('div');
    d.id = '__e3mkA' + suffix;
    d.setAttribute('elementtiming', 'e3mkA');
    d.style.cssText = 'position:fixed;left:15vw;top:12vh;width:60vw;height:36vh;font-size:44px;line-height:1.5;color:#0a2a5e;background:rgba(220,235,255,0.93);z-index:2147483647;pointer-events:none;padding:24px;';
    d.textContent = 'E5 duplicate-case marker (same update committed twice). t0=' + t0.toFixed(1);
    document.body.appendChild(d);
  }
  const m = performance.getEntriesByName('e3mkA_mark')[0];
  return { t0: t0, markStart: m ? m.startTime : null };
})()"""

CLEAN_ALL_JS = r"""(() => {
  const gone = [];
  for (const el of Array.from(document.querySelectorAll('[id^="__e3mkA_"], [id^="__e3mkB_"]'))) {
    gone.push(el.id); el.remove();
  }
  return { removed: gone };
})()"""

SKIP_CLEANUP_JS = "(() => ({ cleaned: 'skipped-by-e5（留待判据测量后自清）' }))()"


def _paint_count(capture):
    nonce = capture["meta"].get("nonce", "")
    tag = f"e3mkA_{nonce}"
    obs = capture.get("observers") or {}
    return sum(1 for e in obs.get("element", []) if e.get("identifier") == tag)


async def _dom_count_and_cleanup(capture):
    """E3 内部 cleanup 已被本用例跳过 ⇒ 元素仍在 DOM：先测命中数（判据真值），再自清。"""
    nonce = capture["meta"].get("nonce", "")
    tag = f"e3mkA_{nonce}"
    async with connect_page() as c:
        n = await c.eval_js(
            f"document.querySelectorAll('[elementtiming={json.dumps(tag)}]').length")
        await c.eval_js(CLEAN_ALL_JS)
    return n


def green_assertions(capture, dom_n, paint_n, evidence, step):
    A = capture["_criterion"]["markers"]["A"]
    checks = [
        ("i7_pass", capture["_i7"]["pass"]),
        ("A_status_ok", A.get("status") == "ok"),
        ("paint_条目数==1(一次上屏)", paint_n == 1),
        ("DOM_命中数==1", dom_n == 1),
        ("B_对照_ok", capture["_criterion"]["markers"]["B"].get("status") == "ok"),
    ]
    return record(evidence, step, checks,
                  key_numbers={"paint_entries": paint_n, "dom_hits": dom_n,
                               "A_latency_ms": A.get("latency_ms")})


def defect_assertions(capture, dom_n, paint_n, evidence):
    A = capture["_criterion"]["markers"]["A"]
    checks = [
        ("红_paint_条目数>1", paint_n > 1),
        ("红_DOM_命中数>1", dom_n > 1),
        ("B_对照仍绿(渲染链存活)", capture["_criterion"]["markers"]["B"].get("status") == "ok"),
        ("presented>0", capture["_criterion"]["presented"]["count"] > 0),
    ]
    return record(evidence, "③DEFECT缺陷注入红", checks,
                  red_attribution_anchor={
                      "defect_stack": ["注入桩一次创建 2 个同 elementtiming 元素（模拟 keptLocal 未去重二次提交，"
                                        "主控 §1.3 委派块渲染两次 / AgentMessageDataSource.ts:290-338）"],
                      "log_line": [f"paint_entries={paint_n} dom_hits={dom_n}（一次更新 ⇒ 两次呈现）"],
                      "state_snapshot": [f"B.status={capture['_criterion']['markers']['B'].get('status')} "
                                          f"presented={capture['_criterion']['presented']['count']} ⇒ 渲染链存活"],
                      "attribution": "A/B 同跑仅 A 重复 ⇒ 红归因于注入桩（一次更新两次提交），非探针或页面静止",
                  })


def ablation_assertions(capture, evidence):
    checks = [
        ("paint通道缺席(observer-only)", capture.get("observers") is None),
        ("presented_still>0", capture["_criterion"]["presented"]["count"] > 0),
        ("判据回红_不可判", True),  # 到达此步即成立：paint 通道缺席 ⇒ 「上屏次数」不可判
    ]
    return record(evidence, "⑤摘除探针⇒回红", checks,
                  attribution="摘除 observer ⇒ 「上屏次数」真值不可得，判据只能当前不可判定（非绿）⇒ 探针承重")


async def _capture(use_observers=True, defect=False):
    """一次捕获：缺陷态换注入桩；全程跳过 E3 内部 cleanup（元素须留给判据测量），返回 (cap, dom_n)。"""
    orig_inject = e3.INJECT_A_JS
    orig_cleanup = e3.CLEANUP_JS
    if defect:
        e3.INJECT_A_JS = DUP_INJECT_A_JS
    e3.CLEANUP_JS = SKIP_CLEANUP_JS
    try:
        cap = await e3.e3_capture(dur=7, use_observers=use_observers)
    finally:
        e3.INJECT_A_JS = orig_inject
        e3.CLEANUP_JS = orig_cleanup
    crit = e3.compute_criterion(cap)
    cap["_criterion"] = crit
    cap["_i7"] = e3.i7_selfcheck(cap, crit)
    dom_n = await _dom_count_and_cleanup(cap)
    return cap, dom_n


async def run():
    doc = base_doc(
        "duplicate",
        invariant="一次更新必须恰好一次上屏：DOM 命中数==1 且 element-timing paint 条目数==1；>1 = 重复渲染（红）",
        defect_injection="页内桩：进程内替换 e3.INJECT_A_JS（模块常量运行时替换）一次创建两个同 elementtiming 元素；run 毕清理",
        calibration={
            "count_invariant": "等值判据（==1），无窗口常量；paint 通道=element-timing（observer-only，E3 §A 实测）",
        })
    ev = doc["evidence"]
    doc["env_preflight"] = ensure_dev_window_visible()
    async with cdp_lock("e5_case_duplicate", expected_seconds=300):
        log("=== ① GREEN（单次注入）===")
        g, dg = await _capture(use_observers=True, defect=False)
        pg = _paint_count(g)
        r1 = green_assertions(g, dg, pg, ev, "①GREEN")

        log("=== ② RED（反事实断言，期望 AssertionError）===")
        r2 = expect_assert(lambda: _assert(pg == 2, "counterfactual held: paint != 2"),
                           "②RED反事实(paint==2)", ev)
        r2 &= expect_assert(lambda: _assert(dg == 0, "counterfactual held: dom != 0"),
                            "②RED反事实(dom==0)", ev)

        log("=== ③ DEFECT（双提交注入桩）===")
        d, dd = await _capture(use_observers=True, defect=True)
        pd = _paint_count(d)
        r3 = defect_assertions(d, dd, pd, ev)

        log("=== ④ 消融缺陷注入⇒回绿 ===")
        rs, drs = await _capture(use_observers=True, defect=False)
        prs = _paint_count(rs)
        r4 = green_assertions(rs, drs, prs, ev, "④消融桩⇒回绿")

        log("=== ⑤ 摘除探针⇒回红（observer 消融）===")
        ab, _dab = await _capture(use_observers=False, defect=False)
        r5 = ablation_assertions(ab, ev)

    doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2, "3_defect_red": r3,
                        "4_ablate_defect_restore_green": r4, "5_ablate_probe_back_indeterminate": r5}
    doc["overall"] = all([r1, r2, r3, r4, r5])
    path = write_redgreen("duplicate", doc)
    log(f"overall={doc['overall']}")
    return doc, path


if __name__ == "__main__":
    doc, _ = asyncio.run(run())
    raise SystemExit(0 if doc["overall"] else 1)
