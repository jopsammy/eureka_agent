# -*- coding: utf-8 -*-
"""F18 B2 · J3-人类 + J1 素材：真实 dev 打开深委派会话 → S_left/S_bar 机判 + 末条几何 + 红先证。

会话 = session_1790511177578_y9ic1nt3d（12 直接子 + 孙辈 2，2026-09-27）。
判据口径 = f18 note.md §四：S_bar ⊆ S_left（键 = childSessionId ?? ref:<ref> 归一）+ 无重复 +
帧中条目可辨（帧证据 = 器械缺口，本实例帧管线死亡——登记，不伪造）。
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402
from f18_b2_lib import (AssertLog, INSTALL_TRUST_JS, TRUST_EVENTS_SINCE_JS,  # noqa: E402
                         cdp_click_xy, cdp_wheel_xy, dump, port_owners_check)

TARGET = "session_1790511177578_y9ic1nt3d"

FIND_SESSION_ITEM_JS = """(() => {{
  const e = document.querySelector('[data-rfd-drag-handle-draggable-id="{sid}"]');
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return {{ found: true, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
           top: Math.round(r.top), h: Math.round(r.height) }};
}})()""".format(sid=TARGET)

SCROLLER_JS = r"""(() => {
  const el = document.querySelector('.virtual-scroller');
  if (!el) return { found: false };
  return { found: true, sh: el.scrollHeight, ch: el.clientHeight, st: el.scrollTop,
           canScroll: el.scrollHeight > el.clientHeight + 10 };
})()"""

SCROLL_STEP_JS = r"""(() => {
  const el = document.querySelector('.virtual-scroller');
  if (!el) return -1;
  const before = el.scrollTop;
  el.scrollTop = Math.min(before + 400, el.scrollHeight);
  el.dispatchEvent(new Event('scroll', { bubbles: true }));
  return el.scrollTop - before;
})()"""

PANORAMA_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const sections = qa('[data-delegation-section]').map(e => ({
    role: e.getAttribute('data-delegation-section'),
    items: e.querySelectorAll('[data-delegation-key]').length,
    fold: (() => { const f = e.querySelector('[data-delegation-fold-key]'); return f ? {
      omitted: f.getAttribute('data-delegation-omitted'),
      text: (f.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60),
      rect: (r => ({ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }))(f.getBoundingClientRect()),
    } : null; })(),
  }));
  const items = qa('[data-delegation-key]').map(e => {
    const r = e.getBoundingClientRect();
    return { key: e.getAttribute('data-delegation-key'), role: e.getAttribute('data-delegation-role'),
             depth: e.getAttribute('data-delegation-depth'),
             text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 44),
             rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
                     top: Math.round(r.top), bottom: Math.round(r.bottom) } };
  });
  const bar = qa('[data-delegated-running-item]').map(e => ({
    key: e.getAttribute('data-delegated-running-item'),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30),
  }));
  const roles = qa('[data-delegation-role]');
  const last = roles.length ? roles[roles.length - 1].getBoundingClientRect() : null;
  return {
    vw: innerWidth, vh: innerHeight,
    activeOk: (window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null),
    sections, itemCount: items.length, items,
    barCount: bar.length, bar,
    lastRect: last ? { top: Math.round(last.top), bottom: Math.round(last.bottom),
                       left: Math.round(last.left), right: Math.round(last.right),
                       h: Math.round(last.height) } : null,
    deadBackInList: qa('[data-delegation-role] [title="返回主会话"]').length,
    runningBarGov: qa('[data-gov-block="delegated-running"]').length,
  };
})()"""


def normalize_bar(s_bar_raw, s_left_set):
    """S_bar 原始键（childSessionId ?? ref）→ 归一到 S_left 键空间（ref: 前缀回退）。"""
    out = []
    for v in s_bar_raw:
        if v in s_left_set:
            out.append({"raw": v, "norm": v, "hit": True})
        elif f"ref:{v}" in s_left_set:
            out.append({"raw": v, "norm": f"ref:{v}", "hit": True})
        else:
            out.append({"raw": v, "norm": None, "hit": False})
    return out


async def main():
    t_start = time.strftime("%Y-%m-%d %H:%M:%S")
    A = AssertLog()
    ev = {"ts": t_start, "target": TARGET, "case": "J3+J1-material"}
    async with cdp_lock("f18_b2_j3", expected_seconds=420):
        # ===== 器械自检（前置硬判据）=====
        ev["i7_port"] = port_owners_check()
        A.check(ev["i7_port"]["ok"], "I7-进程类：5173/9333/4096 端口 owner 在场",
                str(ev["i7_port"]["owners"]))

        get_page_target()
        async with connect_page() as cdp:
            ob = await cdp.eval_js("(() => ({ flag: localStorage.getItem('onboarding-completed'), hash: location.hash }))()")
            ev["i7_onboarding"] = ob
            A.check(ob.get("flag") == "true", "I7-onboarding 置标")
            if ob.get("hash") != "#/agents":
                await cdp.eval_js("location.hash = '#/agents'")
                await asyncio.sleep(2.0)
            await cdp.eval_js(INSTALL_TRUST_JS)

            # 确保会话 tab（CDP Input trusted 点击）
            n_sessions = await cdp.eval_js(
                "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
            if not n_sessions:
                tab = await cdp.eval_js(r"""(() => {
                  const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '会话');
                  if (!b) return null;
                  const r = b.getBoundingClientRect();
                  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
                })()""")
                t0 = time.monotonic()
                await cdp_click_xy(cdp, tab["x"], tab["y"])
                while time.monotonic() - t0 < 15:
                    n = await cdp.eval_js(
                        "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
                    if n:
                        break
                    await asyncio.sleep(0.5)
            ev["session_tab_items"] = n_sessions

            # ===== 切换目标会话（滚找 + trusted 点击）=====
            active = await cdp.eval_js("(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)")
            if active != TARGET:
                found = None
                scroller_state = None
                stall = 0
                for i in range(400):
                    found = await cdp.eval_js(FIND_SESSION_ITEM_JS)
                    if found:
                        break
                    delta = await cdp.eval_js(SCROLL_STEP_JS)
                    await asyncio.sleep(0.18)
                    if delta is not None and delta <= 0:
                        stall += 1
                        await asyncio.sleep(0.9)  # 到底：等分页加载（isLoadingMore → sh 增长）
                        if stall > 40:
                            break
                    else:
                        stall = 0
                ev["scroll_find"] = found
                ev["scroller_state"] = scroller_state
                if not found:
                    # 降级：store action 直切（= Sessions.tsx:336 onPress 的同一 action 通道；
                    # 器械约束 = JS scrollTop 下虚拟列表分页不推进 + wheel 输入被合成器死锁）
                    agent_id = await cdp.eval_js("(window.store.getState().runtime.chat.activeAgentId)")
                    r = await cdp.eval_js(
                        f"(() => {{ window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction', payload: {{ agentId: {json.dumps(agent_id)}, sessionId: {json.dumps(TARGET)} }} }}); return true; }})()")
                    ev["switch_via"] = "store_action（降级：虚拟列表分页器械死锁）"
                else:
                    since = time.time() * 1000 - 60000
                    # 元素可能需滚入视口：直接点击（虚拟列表滚动后元素在 DOM 即有坐标）
                    await cdp_click_xy(cdp, found["x"], found["y"])
                    ev["switch_via"] = "ui_click"
                t0 = time.monotonic()
                switched = False
                while time.monotonic() - t0 < 25:
                    cur = await cdp.eval_js("(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)")
                    if cur == TARGET:
                        switched = True
                        break
                    await asyncio.sleep(0.5)
                ev["switched"] = switched
            else:
                ev["switched"] = "already"

            # ===== 等委派区渲染 =====
            t0 = time.monotonic()
            pano = None
            while time.monotonic() - t0 < 30:
                pano = await cdp.eval_js(PANORAMA_JS)
                if pano and pano.get("itemCount", 0) > 0:
                    break
                await asyncio.sleep(1.0)
            ev["panorama"] = pano

            if not pano or pano.get("itemCount", 0) == 0:
                # 器械自检失败：锚点命中 0 ⇒ 不得报渲染缺陷
                A.check(False, "I7-DOM类：[data-delegation-key] 命中 > 0（命中 0 ⇒ 当前不可判定）")
                ev["asserts"] = A.records
                ev["verdict"] = "当前不可判定"
                dump("j3", ev)
                print(json.dumps({"verdict": ev["verdict"]}, ensure_ascii=False))
                return

            A.check(True, "I7-DOM类：[data-delegation-key] 命中 > 0", f"itemCount={pano['itemCount']}")
            A.check(pano.get("activeOk") == TARGET, "活动会话 = 目标会话", str(pano.get("activeOk")))

            s_left = [i["key"] for i in pano["items"]]
            s_bar_raw = [b["key"] for b in pano["bar"]]
            dup = [k for k in set(s_left) if s_left.count(k) > 1]
            norm = normalize_bar(s_bar_raw, set(s_left))
            miss = [x for x in norm if not x["hit"]]

            # ===== 红先证（反事实断言，期望 AssertionError）=====
            A.expect_fail(bool(dup), "RED-J3-重复：S_left 存在重复键（实际应无 → 本断言应失败）",
                          f"dup={dup}")
            A.expect_fail(bool(miss), "RED-J3-MISS：S_bar 归一后存在 MISS（实际应 0 → 本断言应失败）",
                          f"miss={miss}")
            A.expect_fail(pano["itemCount"] == 999, "RED-J3-计数：itemCount==999（实际 12+ → 应失败）",
                          f"itemCount={pano['itemCount']}")

            # ===== GREEN 正向断言 =====
            A.check(pano["itemCount"] >= 8, "J1/J4d 前提：左栏条目 ≥ 8", f"={pano['itemCount']}")
            A.check(not dup, "J3-无重复：S_left 键无重复", f"total={len(s_left)} uniq={len(set(s_left))}")
            if s_bar_raw:
                A.check(not miss, "J3-包含：S_bar ⊆ S_left（归一后零 MISS）",
                        json.dumps(norm, ensure_ascii=False))
            else:
                A.check(True, "J3-合法退化：S_bar 空（running-only + 历史会话全收敛）——判据退化为左栏全量可见（帧证据=器械缺口登记）")
            A.check(pano["deadBackInList"] == 0, "J2c①素材：左栏无死按钮残留 [data-delegation-role] [title=返回主会话]",
                    f"={pano['deadBackInList']}")

            # J1 素材：末条视口几何
            lr = pano.get("lastRect")
            if lr:
                in_vp = lr["top"] >= 0 and lr["bottom"] <= pano["vh"] and lr["h"] > 0
                ev["j1_last_in_viewport_initial"] = in_vp
                A.check(lr["h"] > 0, "J1素材：末条 rect 高度 > 0（非零尺寸=渲染占位）",
                        f"lastRect={lr} vh={pano['vh']}")
            ev["frame_evidence"] = "不可得（本实例帧管线死亡：rAF/screencast/captureScreenshot 全停——器械缺口，见 f18_b2_finaldiag/framedecisive）"

            ev["s_left"] = s_left
            ev["s_bar_normalized"] = norm
            ev["asserts"] = A.records
            ev["all_ok"] = A.all_ok
            ev["verdict"] = "绿（DOM 机判全过）" if A.all_ok else "红"
            dump("j3", ev)
            print(json.dumps({"verdict": ev["verdict"], "asserts": len(A.records),
                              "fail": [r for r in A.records if not r["ok"]]}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(main()))
