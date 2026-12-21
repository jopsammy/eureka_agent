# -*- coding: utf-8 -*-
"""F16 E5 对抗用例 · 吞显示（swallowed）：一次更新被拦截/丢弃 ⇒ 「上屏」判据必须红。

不变量断言句（三选一 · (a)/(c) 形态）：
  「注入 marker 后，在 500ms 窗口内（=刷新预算 8.33ms×60，实测 A latency ~28ms ×15 安全系数，
    与 E3 同标定）element-timing paint 证据存在且上屏时刻 ≤ t0+500ms；
    paint 证据缺席（更新被吞）⇒ 红。」——窗口内未上屏且未显式失败 = FAIL（静默即错）。

缺陷注入（页内运行时桩，零产品码改动，reload/还原即消）：
  CDP evaluate 安装 Node.prototype.appendChild 拦截器——对 id 前缀 `__e3mkA_` 的节点
  返回成功但不插入 DOM（模拟「store 更新/渲染提交被丢弃」）；run 毕还原原函数。
  B marker 同跑不受影响 ⇒ 页面渲染链仍工作 ⇒ 排除「页面静止」解释（C-2-1/C-2-3）。

复用：e3_onscreen_criterion.e3_capture / compute_criterion / i7_selfcheck（只读 import）。
"""
import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

import e3_onscreen_criterion as e3
from e1_cdp_lib import connect_page
from e2_human_input import cdp_lock
from e5_case_lib import (_assert, base_doc, ensure_dev_window_visible,
                         expect_assert, log, record, write_redgreen)

INSTALL_STUB_JS = r"""(() => {
  if (window.__e5SwStub && window.__e5SwStub.installed) return { already: true };
  const orig = Node.prototype.appendChild;
  const st = { installed: true, orig: orig, dropped: [] };
  window.__e5SwStub = st;
  Node.prototype.appendChild = function (ch) {
    if (ch && ch.id && String(ch.id).indexOf('__e3mkA_') === 0) {
      st.dropped.push({ id: ch.id, t: performance.now() });
      return ch;  // 佯装成功：渲染提交被吞（缺陷注入）
    }
    return st.orig.call(this, ch);
  };
  return { installed: true };
})()"""

UNINSTALL_STUB_JS = r"""(() => {
  const st = window.__e5SwStub;
  if (!st || !st.installed) return { found: false };
  Node.prototype.appendChild = st.orig;
  const dropped = st.dropped.slice();
  window.__e5SwStub = null;
  return { found: true, dropped: dropped };
})()"""


def green_assertions(out, evidence, step):
    c, i7 = out["criterion"], out["i7_selfcheck"]
    A, B = c["markers"]["A"], c["markers"]["B"]
    checks = [
        ("i7_pass", i7["pass"]),
        ("bridge_consistent", c["clock_bridge"]["consistent"]),
        ("A_onscreen_ok", A.get("status") == "ok"),
        ("A_latency<500ms", A.get("latency_ms") is not None and 0 <= A["latency_ms"] < 500),
        ("B_onscreen_ok(对照·渲染链工作)", B.get("status") == "ok"),
        ("presented>0", c["presented"]["count"] > 0),
    ]
    return record(evidence, step, checks,
                  key_numbers={"A_latency_ms": A.get("latency_ms"), "B_latency_ms": B.get("latency_ms"),
                               "presented": c["presented"]["count"]})


def defect_assertions(out, dropped, evidence):
    c, i7 = out["criterion"], out["i7_selfcheck"]
    A, B = c["markers"]["A"], c["markers"]["B"]
    checks = [
        ("A_红_未上屏", str(A.get("status", "")).startswith("indeterminate")),
        ("stub_确实吞掉A", len(dropped) >= 1),
        ("B_对照仍绿(渲染链存活)", B.get("status") == "ok"),
        ("presented_still>0(非页面静止)", c["presented"]["count"] > 0),
        ("bridge_still_consistent", c["clock_bridge"]["consistent"]),
        ("raf>0", (i7["numbers"].get("raf") or 0) > 0),
    ]
    return record(evidence, "③DEFECT缺陷注入红", checks,
                  red_attribution_anchor={
                      "defect_stack": [f"appendChild 桩吞掉节点: {dropped}",
                                        "模拟主控 §1.3 吞显示族缺陷（更新发起但渲染提交被丢弃）"],
                      "log_line": [f"A.status={A.get('status')}（paint 证据缺席=未上屏）"],
                      "state_snapshot": [f"B.status={B.get('status')} presented={c['presented']['count']} "
                                          f"bridge={c['clock_bridge']['offsets']} ⇒ 页面/渲染链存活"],
                      "attribution": "红由缺陷桩造成：B 同跑仍绿 + 送显帧/时钟桥正常 ⇒ 排除页面静止与探针失效（C-2-3）",
                  })


def ablation_assertions(out, evidence):
    c = out["criterion"]
    A, B = c["markers"]["A"], c["markers"]["B"]
    checks = [
        ("A_回红(indeterminate)", str(A.get("status", "")).startswith("indeterminate")),
        ("B_回红(indeterminate)", str(B.get("status", "")).startswith("indeterminate")),
        ("presented_still>0(页面在送帧)", c["presented"]["count"] > 0),
        ("bridge_still_consistent", c["clock_bridge"]["consistent"]),
    ]
    return record(evidence, "⑤摘除探针⇒回红", checks,
                  attribution="摘除 observer 注册 ⇒ 「是否上屏」不可判（非绿）；送显帧仍在 ⇒ 回红归因于探针摘除（承重点）")


async def run():
    doc = base_doc(
        "swallowed",
        invariant="一次注入的更新必须在 500ms 窗口内上屏（paint 证据存在）；窗口内未上屏且未显式失败 = FAIL",
        defect_injection="页内桩：Node.prototype.appendChild 拦截器丢弃 id 前缀 __e3mkA_ 的节点（佯装成功），run 毕还原",
        calibration={
            "onscreen_window": "500ms = 刷新预算 8.33ms×60（e1_refreshrate.json 标定 120Hz；实测 A latency ~28ms，×15 安全系数；与 E3 同标定）",
        })
    ev = doc["evidence"]
    doc["env_preflight"] = ensure_dev_window_visible()
    async with cdp_lock("e5_case_swallowed", expected_seconds=300):
        log("=== ① GREEN（正常注入）===")
        g = await e3.e3_capture(dur=7, use_observers=True)
        r1 = green_assertions({"criterion": e3.compute_criterion(g), "i7_selfcheck": e3.i7_selfcheck(g, e3.compute_criterion(g))}, ev, "①GREEN")

        log("=== ② RED（反事实断言，期望 AssertionError）===")
        cg = e3.compute_criterion(g)
        A = cg["markers"]["A"]
        r2 = expect_assert(lambda: _assert(A["latency_ms"] < 0, "counterfactual held: A latency NOT < 0"),
                           "②RED反事实(A_latency<0)", ev)
        r2 &= expect_assert(lambda: _assert(A.get("status") != "ok", "counterfactual held: A status == ok"),
                            "②RED反事实(A_status!=ok)", ev)

        log("=== ③ DEFECT（安装吞显示桩后注入）===")
        async with connect_page() as c0:
            await c0.eval_js(INSTALL_STUB_JS)
        d = await e3.e3_capture(dur=7, use_observers=True)
        async with connect_page() as c1:
            un = await c1.eval_js(UNINSTALL_STUB_JS)
        log(f"stub uninstalled: {un}")
        cd = e3.compute_criterion(d)
        r3 = defect_assertions({"criterion": cd, "i7_selfcheck": e3.i7_selfcheck(d, cd)},
                               (un or {}).get("dropped", []), ev)

        log("=== ④ 消融缺陷注入⇒回绿（桩已还原，正常重跑）===")
        rs = await e3.e3_capture(dur=7, use_observers=True)
        crs = e3.compute_criterion(rs)
        r4 = green_assertions({"criterion": crs, "i7_selfcheck": e3.i7_selfcheck(rs, crs)}, ev, "④消融桩⇒回绿")

        log("=== ⑤ 摘除探针⇒回红（observer 消融）===")
        ab = await e3.e3_capture(dur=7, use_observers=False)
        cab = e3.compute_criterion(ab)
        r5 = ablation_assertions({"criterion": cab, "i7_selfcheck": e3.i7_selfcheck(ab, cab)}, ev)

    doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2, "3_defect_red": r3,
                        "4_ablate_defect_restore_green": r4, "5_ablate_probe_back_indeterminate": r5}
    doc["overall"] = all([r1, r2, r3, r4, r5])
    path = write_redgreen("swallowed", doc)
    log(f"overall={doc['overall']}")
    return doc, path


if __name__ == "__main__":
    doc, _ = asyncio.run(run())
    raise SystemExit(0 if doc["overall"] else 1)
