# -*- coding: utf-8 -*-
"""F16 E5 对抗用例 · 空会话（empty_session）：空会话视图 ⇒ 空态正确上屏 + 零误渲染残留。

不变量断言句（三选一 · (c) 对账收口形态）：
  「进入空会话视图后，#messages 容器必须挂载可见、容器内可见文本长度 < 20ms 级空态容差（字符）、
    前会话残留文本缺席、输入栏 textarea 在场；
    残留出现或容器缺席 = 红；锚点命中 0 ⇒ 当前不可判定（C-2-1 DOM 类，不得报产品红）。」

口径锚：空会话（无消息）时 ScrollContainer 内渲染 null（AgentSessionMessages.tsx:563-575
  groupedMessages.length==0 且非 loading ⇒ null）⇒ #messages 可见文本应≈0。

缺陷注入（页内桩，零产品码改动）：向 #messages 注入含前会话文本的残留元素
  （模拟「空会话误渲染残留」——主控 §1.3 空会话/双显族）；assert 后摘除。

人类路径：侧栏「会话」tab →「添加会话」按钮（AddButton，Sessions.tsx:280-282）创建空会话。
"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (CLICK_SESSIONS_TAB_JS, GET_ACTIVE_JS, cdp_lock,
                            connect_page, ensure_agents_page, log,
                            probe_onboarding_state, triple_click_js, wait_until)
from e5_case_lib import (_assert, base_doc, expect_assert, record,
                         write_redgreen)

MEASURE_JS = r"""(() => {
  const c = document.querySelector('#messages');
  if (!c) return { container: 0 };
  const text = (c.textContent || '').replace(/\s+/g, ' ').trim();
  return {
    container: 1,
    visible: c.offsetHeight > 0 && c.offsetWidth > 0,
    textLen: text.length,
    textHead: text.slice(0, 100),
    spin: c.querySelectorAll('.ant-spin-spinning').length,
    residualMarker: c.querySelectorAll('#__e5_residual').length,
    textarea: document.querySelectorAll('textarea').length,
  };
})()"""

CLICK_ADD_SESSION_JS = r"""(() => {
  const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '添加会话');
  if (!b) return { found: false };
  for (const t of ['mousedown', 'mouseup', 'click']) b.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
  return { found: true };
})()"""

INJECT_RESIDUAL_JS = r"""(() => {
  const c = document.querySelector('#messages');
  if (!c) return { found: false };
  const d = document.createElement('div');
  d.id = '__e5_residual';
  d.style.cssText = 'padding:8px;font-size:14px;color:#333;';
  d.textContent = __RESIDUAL__;
  c.appendChild(d);
  return { found: true };
})()"""

REMOVE_RESIDUAL_JS = r"""(() => {
  const d = document.getElementById('__e5_residual');
  if (d) { d.remove(); return { removed: true }; }
  return { removed: false };
})()"""

TEXTLEN_TOLERANCE = 20


def empty_verdict(m, residual, probe_enabled=True):
    """三值：ok / red_residual_or_container / indeterminate。"""
    if not probe_enabled:
        return "indeterminate_no_probe"
    if not m.get("container"):
        return "indeterminate_no_anchor"  # C-2-1：锚点命中 0 不得报产品红
    ok = (m["visible"] and m["textLen"] < TEXTLEN_TOLERANCE
          and residual not in m.get("textHead", "") and m["spin"] == 0 and m["textarea"] > 0)
    return "ok" if ok else "red_residual_or_container"


def green_assertions(m, residual, evidence, step):
    checks = [
        ("容器挂载", m.get("container") == 1),
        ("容器可见", m.get("visible") is True),
        ("空态_textLen<20", m.get("textLen", 999) < TEXTLEN_TOLERANCE),
        ("前会话残留缺席", residual not in m.get("textHead", "")),
        ("非loading(spin==0)", m.get("spin") == 0),
        ("输入栏在场", m.get("textarea", 0) > 0),
        ("判据=ok", empty_verdict(m, residual) == "ok"),
    ]
    return record(evidence, step, checks,
                  key_numbers={"textLen": m.get("textLen"), "textHead": m.get("textHead"),
                               "textarea": m.get("textarea")})


def defect_assertions(m, residual, evidence):
    checks = [
        ("残留元素确实注入(I7)", m.get("residualMarker") == 1),
        ("红_textLen>=20", m.get("textLen", 0) >= TEXTLEN_TOLERANCE),
        ("红_残留文本在容器文本内", m.get("_contains_residual") is True),
        ("判据=red", empty_verdict(m, residual) == "red_residual_or_container"),
        ("容器仍挂载(排除锚点失配)", m.get("container") == 1),
    ]
    return record(evidence, "③DEFECT缺陷注入红", checks,
                  red_attribution_anchor={
                      "defect_stack": ["页内桩：向 #messages 注入含前会话文本的 __e5_residual 元素"
                                        "（模拟空会话误渲染残留——主控 §1.3 空会话/双显族）"],
                      "log_line": [f"textLen={m.get('textLen')} residualMarker={m.get('residualMarker')}"],
                      "state_snapshot": [f"textHead={m.get('textHead')!r} container={m.get('container')} ⇒ 锚点存活"],
                      "attribution": "注入前 GREEN 同锚点绿 ⇒ 红归因于残留桩（判据检出误渲染），非锚点失配（C-2-3）",
                  })


def ablation_assertions(m, residual, evidence):
    checks = [
        ("探针已摘除(跳过DOM快照)", m.get("probe") is False),
        ("判据=当前不可判定(非绿)", empty_verdict(m, residual, probe_enabled=False) == "indeterminate_no_probe"),
    ]
    return record(evidence, "⑤摘除探针⇒回红", checks,
                  attribution="不取 #messages DOM 快照 ⇒ 空态/残留判据不可判 ⇒ DOM 探针是承重点（C-2-1 DOM 类）")


async def run():
    doc = base_doc(
        "empty_session",
        "空会话视图：#messages 挂载可见 ∧ 可见文本<20字符 ∧ 前会话残留缺席 ∧ 输入栏在场；残留出现 = 红",
        "页内桩：向 #messages 注入 __e5_residual 残留元素（含前会话文本）；assert 后摘除",
        {"textLen_tolerance": "20 字符空白容差——空会话容器内渲染 null（AgentSessionMessages.tsx:563-575），实测应=0"})
    ev = doc["evidence"]
    async with cdp_lock("e5_case_empty_session", expected_seconds=240):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            if ob.get("flag") != "true":
                doc["overall"] = None
                doc["blocked"] = f"onboarding 屏障：{ob}"
                write_redgreen("empty_session", doc)
                return doc, None
            await ensure_agents_page(cdp)
            await cdp.eval_js(CLICK_SESSIONS_TAB_JS)

            m0 = await cdp.eval_js(MEASURE_JS)
            residual_ref = (m0.get("textHead") or "")[:40]
            active0 = (await cdp.eval_js(GET_ACTIVE_JS)).get("sessionId")
            log(f"residual reference from {active0}: {residual_ref!r}")
            if not residual_ref:
                doc["overall"] = None
                doc["blocked"] = "当前会话无文本可取残留参照 ⇒ 当前不可判定"
                write_redgreen("empty_session", doc)
                return doc, None

            add = await cdp.eval_js(CLICK_ADD_SESSION_JS)
            if not add.get("found"):
                doc["overall"] = None
                doc["blocked"] = "「添加会话」按钮未命中 ⇒ 当前不可判定"
                write_redgreen("empty_session", doc)
                return doc, None
            try:
                await wait_until(cdp,
                                 f"window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] !== {json.dumps(active0)}",
                                 timeout=30, desc="active session changed to new empty one")
            except TimeoutError as e:
                doc["overall"] = None
                doc["blocked"] = f"新建会话未激活：{e} ⇒ 当前不可判定"
                write_redgreen("empty_session", doc)
                return doc, None
            empty_id = (await cdp.eval_js(GET_ACTIVE_JS)).get("sessionId")
            doc["empty_session_id"] = empty_id
            log(f"new empty session active: {empty_id}")
            await asyncio.sleep(2.0)  # 渲染沉降

            log("=== ① GREEN（空会话空态）===")
            g = await cdp.eval_js(MEASURE_JS)
            r1 = green_assertions(g, residual_ref, ev, "①GREEN")

            log("=== ② RED（反事实断言，期望 AssertionError）===")
            r2 = expect_assert(lambda: _assert(g["textLen"] > 100, "counterfactual held: textLen <= 100"),
                               "②RED反事实(textLen>100)", ev)
            r2 &= expect_assert(lambda: _assert(residual_ref[:30] in g.get("textHead", ""),
                                                "counterfactual held: residual absent"),
                                "②RED反事实(残留在场)", ev)

            log("=== ③ DEFECT（注入残留桩）===")
            inj = await cdp.eval_js(INJECT_RESIDUAL_JS.replace("__RESIDUAL__", json.dumps("残留:" + residual_ref)))
            d = await cdp.eval_js(MEASURE_JS)
            d["_inject"] = inj
            d["_contains_residual"] = await cdp.eval_js(
                f"document.querySelector('#messages').textContent.includes({json.dumps(residual_ref[:30])})")
            r3 = defect_assertions(d, residual_ref, ev)
            await cdp.eval_js(REMOVE_RESIDUAL_JS)

            log("=== ④ 消融缺陷注入⇒回绿（桩已摘除，复测）===")
            rs = await cdp.eval_js(MEASURE_JS)
            r4 = green_assertions(rs, residual_ref, ev, "④消融桩⇒回绿")

            log("=== ⑤ 摘除探针⇒回红（跳过 DOM 快照）===")
            r5 = ablation_assertions({"probe": False}, residual_ref, ev)

            # 收尾：切回原会话（礼貌还原）
            if active0:
                sel = f'[data-rfd-drag-handle-draggable-id="{active0}"]'
                await cdp.eval_js(triple_click_js(sel))
                await asyncio.sleep(1.0)

    doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2, "3_defect_red": r3,
                        "4_ablate_defect_restore_green": r4, "5_ablate_probe_back_indeterminate": r5}
    doc["overall"] = all([r1, r2, r3, r4, r5])
    path = write_redgreen("empty_session", doc)
    log(f"overall={doc['overall']}")
    return doc, path


if __name__ == "__main__":
    doc, _ = asyncio.run(run())
    raise SystemExit(0 if doc["overall"] else 1)
