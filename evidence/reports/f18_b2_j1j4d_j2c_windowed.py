# -*- coding: utf-8 -*-
"""F18 B2 · 窗口守候一体化：J1+J4d+J2c 三案连续取证（抗并行支线干扰）。

守候条件 = store ✓ + #/agents ✓ + 会话tab激活（委派区在场）+ active==TARGET。
齐备后立即连续执行（无长 sleep），任一步遇导航错误 → 退避重连重来（最多 8 轮 / ~8 分钟）。
J2c = ①DOM 无死按钮残留 ②trusted click 链：点委派条目进子视图 → BackButton → 返回主会话。
"""
import asyncio
import base64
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
                         cdp_click_xy, dump, port_owners_check)

TARGET = "session_1790511177578_y9ic1nt3d"

GET_ACTIVE = "(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)"
SWITCH_TO = f"(() => {{ window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction', payload: {{ agentId: window.store.getState().runtime.chat.activeAgentId, sessionId: '{TARGET}' }} }}); return true; }})()"

DLIST_STATE_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  let list = null;
  for (const el of sec.querySelectorAll('div')) {
    if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
  }
  if (!list) return { found: false };
  const roles = sec.querySelectorAll('[data-delegation-key]');
  const last = roles.length ? roles[roles.length - 1].getBoundingClientRect() : null;
  const fold = sec.querySelector('[data-delegation-fold-key]');
  const fr = fold ? fold.getBoundingClientRect() : null;
  return { found: true, sh: list.scrollHeight, ch: list.clientHeight, st: list.scrollTop,
           itemCount: roles.length,
           lastRect: last ? { top: Math.round(last.top), bottom: Math.round(last.bottom), h: Math.round(last.height) } : null,
           fold: fold ? { omitted: fold.getAttribute('data-delegation-omitted'),
                          text: (fold.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 50),
                          top: Math.round(fr.top), h: Math.round(fr.height),
                          x: Math.round(fr.x + fr.width / 2), y: Math.round(fr.y + fr.height / 2) } : null,
           vh: innerHeight };
})()"""

DLIST_SCROLL_BOTTOM_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return -1;
  let list = null;
  for (const el of sec.querySelectorAll('div')) {
    if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
  }
  if (!list) return -1;
  const before = list.scrollTop;
  list.scrollTop = list.scrollHeight;
  list.dispatchEvent(new Event('scroll', { bubbles: true }));
  return list.scrollTop - before;
})()"""

SUBVIEW_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const readonly = qa('*').filter(e => e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length;
  let subviewBack = 0;
  for (const b of qa('[title="返回主会话"]')) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) subviewBack++;
  }
  return { readonlyBadge: readonly, subviewBack,
           deadBackInList: qa('[data-delegation-role] [title="返回主会话"]').length,
           inputbar: qa('textarea').length, viewInDelegation: qa('button').filter(b => /在委派区查看/.test(b.textContent || '')).length };
})()"""

FIRST_DELEG_ITEM_JS = r"""(() => {
  const e = document.querySelector('[data-delegation-key]');
  if (!e) return { found: false };
  const r = e.getBoundingClientRect();
  return { found: true, key: e.getAttribute('data-delegation-key'), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
           top: Math.round(r.top) };
})()"""

SUBVIEW_BACK_XY_JS = r"""(() => {
  for (const b of document.querySelectorAll('[title="返回主会话"]')) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) { const r = b.getBoundingClientRect(); return { found: true, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; }
  }
  return { found: false };
})()"""

ITEM_COUNT = "document.querySelectorAll('[data-delegation-key]').length"


async def wait_stable_target(cdp, rounds=10):
    """确保会话tab + delegatedSection + active==TARGET（含点击 tab 与 store 切换）。"""
    for _ in range(rounds):
        try:
            n = await cdp.eval_js("Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
            if not n:
                tab = await cdp.eval_js(r"""(() => { const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '会话'); if (!b) return null; const r = b.getBoundingClientRect(); return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; })()""")
                if tab:
                    await cdp_click_xy(cdp, tab["x"], tab["y"])
                    await asyncio.sleep(1.0)
                continue
            if (await cdp.eval_js(GET_ACTIVE)) != TARGET:
                await cdp.eval_js(SWITCH_TO)
                await asyncio.sleep(1.0)
            st = await cdp.eval_js(DLIST_STATE_JS)
            if st.get("found") and st.get("itemCount", 0) > 0 and (await cdp.eval_js(GET_ACTIVE)) == TARGET:
                return st
        except Exception:
            return None
        await asyncio.sleep(1.0)
    return None


async def main():
    A = AssertLog()
    ev = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "J1+J4d+J2c (windowed)", "target": TARGET, "attempts": []}
    ev["i7_port"] = port_owners_check()
    A.check(ev["i7_port"]["ok"], "I7-进程类：端口 owner 在场")

    done = False
    async with cdp_lock("f18_b2_windowed", expected_seconds=600):
        for attempt in range(8):
            att = {"attempt": attempt + 1, "t": time.strftime("%H:%M:%S")}
            try:
                get_page_target()
                async with connect_page() as cdp:
                    # 页面就绪
                    t0 = time.monotonic()
                    while time.monotonic() - t0 < 25:
                        try:
                            v = await cdp.eval_js("(() => ({ store: !!window.store, hash: location.hash }))()")
                            if v.get("store") and v.get("hash") == "#/agents":
                                break
                        except Exception:
                            pass
                        await asyncio.sleep(1.0)
                    await cdp.eval_js(INSTALL_TRUST_JS)

                    st0 = await wait_stable_target(cdp)
                    att["stable"] = bool(st0 and st0.get("itemCount", 0) > 0)
                    if not st0:
                        att["note"] = "窗口未稳定（并行支线操作中）"
                        ev["attempts"].append(att)
                        await asyncio.sleep(5)
                        continue
                    # 折叠态重置（若 expanded 残留：切走切回）
                    if st0.get("itemCount", 0) >= 12:
                        await cdp.eval_js("(() => { window.store.dispatch({ type: 'runtime/setActiveSessionIdAction', payload: { agentId: window.store.getState().runtime.chat.activeAgentId, sessionId: 'session_1791118518465_sdseqj234' } }); return true; })()")
                        await asyncio.sleep(1.0)
                        st0 = await wait_stable_target(cdp)
                        if not st0 or st0.get("itemCount", 0) >= 12:
                            att["note"] = "fold 态重置失败"
                            ev["attempts"].append(att)
                            continue
                    A.check(True, "窗口稳定：委派区在场 + active==TARGET", f"items={st0['itemCount']}")

                    # ================= J1 =================
                    lr = st0.get("lastRect") or {}
                    vh = st0.get("vh", 602)
                    in_vp_initial = 0 <= lr.get("top", -1) and lr.get("bottom", -1) <= vh
                    ev["j1_initial"] = {"lastRect": lr, "vh": vh, "in_viewport": in_vp_initial}
                    A.expect_fail(in_vp_initial, "RED-J1：末条初始已在视口内（反事实——应 false）")
                    await cdp.eval_js(DLIST_SCROLL_BOTTOM_JS)
                    await asyncio.sleep(0.7)
                    st2 = await cdp.eval_js(DLIST_STATE_JS)
                    lr2 = st2.get("lastRect") or {}
                    at_bottom = abs((st2.get("st", 0) + st2.get("ch", 0)) - st2.get("sh", 0)) <= 3
                    last_visible = 0 <= lr2.get("top", -1) and lr2.get("bottom", -1) <= vh and lr2.get("h", 0) >= 25
                    ev["j1_after_scroll"] = {"st": st2.get("st"), "ch": st2.get("ch"), "sh": st2.get("sh"),
                                             "lastRect": lr2, "at_bottom": at_bottom, "last_visible": last_visible}
                    A.check(at_bottom, "J1②：滚动至底", f"st/ch/sh={st2.get('st')}/{st2.get('ch')}/{st2.get('sh')}")
                    A.check(last_visible, "J1②：滚动后末条在视口内 + 行高未压缩", f"lastRect={lr2}")

                    # ================= J4d =================
                    fxy = (await cdp.eval_js(DLIST_STATE_JS)).get("fold")
                    ev["j4d_fold"] = fxy
                    A.check(bool(fxy), "J4d①：omitted 徽标在场", json.dumps(fxy, ensure_ascii=False))
                    if fxy and "已收纳" in (fxy.get("text") or ""):
                        A.check(True, "J4d①：徽标文本含「已收纳」", fxy.get("text"))
                        count_before = await cdp.eval_js(ITEM_COUNT)
                        since = await cdp.eval_js("Math.round(performance.now()) - 3000")
                        await cdp_click_xy(cdp, fxy["x"], fxy["y"])
                        await asyncio.sleep(1.2)
                        count_after = await cdp.eval_js(ITEM_COUNT)
                        trust_events = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since})")
                        clicks = [e for e in trust_events if e["type"] == "click"]
                        ev["j4d_click"] = {"before": count_before, "after": count_after,
                                           "trust": clicks[-4:], "trusted_click": any(e["isTrusted"] for e in clicks)}
                        A.check(any(e["isTrusted"] for e in clicks), "J4d②：trusted click 见证（isTrusted=true）",
                                json.dumps(clicks[-2:], ensure_ascii=False))
                        A.expect_fail(count_after < count_before, "RED-J4d：展开后条目减少（反事实）")
                        A.check(count_after > count_before, "J4d②：展开后条目增加", f"{count_before}->{count_after}")
                        items = await cdp.eval_js(OMITTED_ITEMS if (OMITTED_ITEMS := r"""(() => Array.from(document.querySelectorAll('[data-delegation-key]')).map(e => { const r = e.getBoundingClientRect(); return { key: (e.getAttribute('data-delegation-key') || '').slice(-20), top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) }; }))()""") else "[]")
                        ev["j4d_items_after"] = items
                        in_vp = [i for i in items if 0 <= i["top"] and i["bottom"] <= vh and i["h"] >= 25]
                        A.check(len(items) >= 12, "J4d③：展开后 ≥12 条", f"={len(items)}")
                        A.check(len(in_vp) >= 6, "J4d③：展开后视口内可见条目 ≥6", f"in_vp={len(in_vp)}")
                        fold_gone = await cdp.eval_js("(() => !document.querySelector('[data-delegation-fold-key]'))()")
                        A.check(fold_gone, "J4d④：展开后提示行退场")

                    # ================= J2c =================
                    # ① DOM 无死按钮（刷新态复核）
                    sub0 = await cdp.eval_js(SUBVIEW_JS)
                    ev["j2c_subview_initial"] = sub0
                    A.check(sub0.get("deadBackInList", 1) == 0, "J2c①：DOM 无 [data-delegation-role] 内「返回主会话」死按钮", json.dumps(sub0))

                    # 红先证（J2c）：反事实「点击委派条目后 readonlyBadge 仍为 0」
                    item = await cdp.eval_js(FIRST_DELEG_ITEM_JS)
                    if item and item.get("found"):
                        since2 = await cdp.eval_js("Math.round(performance.now()) - 3000")
                        await cdp_click_xy(cdp, item["x"], item["y"])
                        t0 = time.monotonic()
                        entered = False
                        while time.monotonic() - t0 < 12:
                            sub1 = await cdp.eval_js(SUBVIEW_JS)
                            if sub1.get("readonlyBadge", 0) > 0:
                                entered = True
                                break
                            await asyncio.sleep(0.5)
                        ev["j2c_entered"] = entered
                        trust2 = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since2})")
                        clicks2 = [e for e in trust2 if e["type"] == "click"]
                        ev["j2c_enter_trust"] = {"trusted": any(e["isTrusted"] for e in clicks2), "n": len(clicks2)}
                        A.check(entered, "J2c②-a：trusted 点委派条目 → 进入子视图（只读徽章）", json.dumps(sub1))
                        A.expect_fail(not entered, "RED-J2c：点委派条目后未进子视图（反事实）")
                        if entered:
                            bxy = await cdp.eval_js(SUBVIEW_BACK_XY_JS)
                            if bxy and bxy.get("found"):
                                since3 = await cdp.eval_js("Math.round(performance.now()) - 3000")
                                await cdp_click_xy(cdp, bxy["x"], bxy["y"])
                                t0 = time.monotonic()
                                returned = False
                                while time.monotonic() - t0 < 12:
                                    sub2 = await cdp.eval_js(SUBVIEW_JS)
                                    if sub2.get("readonlyBadge", 0) == 0 and sub2.get("inputbar", 0) > 0:
                                        returned = True
                                        break
                                    await asyncio.sleep(0.5)
                                ev["j2c_returned"] = returned
                                ev["j2c_subview_after_return"] = sub2
                                trust3 = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since3})")
                                clicks3 = [e for e in trust3 if e["type"] == "click"]
                                ev["j2c_back_trust"] = {"trusted": any(e["isTrusted"] for e in clicks3), "n": len(clicks3)}
                                A.check(any(e["isTrusted"] for e in clicks3), "J2c②-c：BackButton 点击 trusted")
                                A.check(returned, "J2c②-d：返回主会话（只读徽章退场 + 输入栏回归）", json.dumps(sub2))
                                A.check((await cdp.eval_js(GET_ACTIVE)) == TARGET, "J2c②-e：activeSessionId 保持主会话")
                            else:
                                A.check(False, "J2c②-c：BackButton 定位失败", json.dumps(bxy))
                    else:
                        A.check(False, "J2c②：委派条目定位失败", json.dumps(item))

                    done = True
                    att["done"] = True
                    ev["attempts"].append(att)
                    break
            except Exception as e:
                att["error"] = f"{type(e).__name__}: {str(e)[:160]}"
                ev["attempts"].append(att)
                await asyncio.sleep(5)
                continue

    ev["frame_evidence"] = "不可得（帧管线死亡：rAF/screencast/captureScreenshot 全停 + reload 后仍死——进程级问题，登记器械缺口）"
    ev["asserts"] = A.records
    ev["all_ok"] = A.all_ok and done  # 诚实性修复：未完成取证不得报绿（防 I7 单条 PASS 误绿）
    ev["verdict"] = ("绿（DOM 机判全过）" if (A.all_ok and done) else ("红" if done else "当前不可判定（窗口未稳定——并行支线持续操作共享实例）"))
    dump("j1j4d_j2c_windowed", ev)
    print(json.dumps({"verdict": ev["verdict"], "attempts": len(ev["attempts"]),
                      "fail": [r for r in A.records if not r["ok"]]}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(main()))
