# -*- coding: utf-8 -*-
"""F18 B2 · J1-人类（末条滚动可达）+ J4d（omitted 收纳展开链）。

前提 = f18_b2_j3 已完成（活动会话 = session_1790511177578_y9ic1nt3d，governor 节折叠 6+3）。
J1：判据①末条视口内（已知不成立 top=757>602）→ 判据②滚动至底后末条可见（rAF 帧回调 =
器械缺口〔帧管线死〕，以滚动后 rect 快照替代 + 登记；真实键盘优先，JS scrollTop 降级）。
J4d：omitted 徽标 DOM 可辨 + trusted click「展开全部」→ 被收纳条目可见 + isTrusted 证据。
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
                         cdp_click_xy, cdp_key, dump, port_owners_check)

TARGET = "session_1790511177578_y9ic1nt3d"

DLIST_STATE_JS = r"""(() => {
  // DelegatedList = [data-testid=delegated-section] 内的滚动列表（styled div max-height:30vh overflow-y:auto）
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  let list = null;
  for (const el of sec.querySelectorAll('div')) {
    if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
  }
  if (!list) return { found: false, note: 'no scrollable list in section' };
  const qa = (s) => Array.from(sec.querySelectorAll(s));
  const roles = qa('[data-delegation-key]');
  const last = roles.length ? roles[roles.length - 1].getBoundingClientRect() : null;
  const fold = sec.querySelector('[data-delegation-fold-key]');
  const fr = fold ? fold.getBoundingClientRect() : null;
  return { found: true, sh: list.scrollHeight, ch: list.clientHeight, st: list.scrollTop,
           itemCount: roles.length,
           lastRect: last ? { top: Math.round(last.top), bottom: Math.round(last.bottom), h: Math.round(last.height) } : null,
           fold: fold ? { omitted: fold.getAttribute('data-delegation-omitted'),
                          text: (fold.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 50),
                          top: Math.round(fr.top), bottom: Math.round(fr.bottom), h: Math.round(fr.height) } : null,
           vh: innerHeight };
})()"""

DLIST_SCROLL_JS = r"""(() => {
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

FOLD_CLICK_XY_JS = r"""(() => {
  const f = document.querySelector('[data-delegation-fold-key]');
  if (!f) return { found: false };
  const r = f.getBoundingClientRect();
  if (r.width < 2 || r.height < 2) return { found: false, zeroRect: true };
  return { found: true, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
           top: Math.round(r.top), omitted: f.getAttribute('data-delegation-omitted') };
})()"""

ITEM_COUNT_JS = "document.querySelectorAll('[data-delegation-key]').length"

OMITTED_ITEMS_VISIBLE_JS = r"""(() => {
  // 展开后：全部 12 条 + 各 rect（判定被收纳条目在视口/几何可见）
  const qa = (s) => Array.from(document.querySelectorAll(s));
  return qa('[data-delegation-key]').map(e => {
    const r = e.getBoundingClientRect();
    return { key: (e.getAttribute('data-delegation-key') || '').slice(-24), role: e.getAttribute('data-delegation-role'),
             text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 24),
             top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) };
  });
})()"""


async def main():
    t_start = time.strftime("%Y-%m-%d %H:%M:%S")
    A = AssertLog()
    ev = {"ts": t_start, "case": "J1+J4d", "target": TARGET}
    async with cdp_lock("f18_b2_j1_j4d", expected_seconds=360):
        ev["i7_port"] = port_owners_check()
        A.check(ev["i7_port"]["ok"], "I7-进程类：端口 owner 在场")

        get_page_target()
        async with connect_page() as cdp:
            # 等 window.store 就绪（并行支线可能 reload 了页面——store 挂载有时序）
            t0 = time.monotonic()
            store_ok = False
            while time.monotonic() - t0 < 40:
                try:
                    v = await cdp.eval_js("(() => ({ store: !!window.store, hash: location.hash, flag: localStorage.getItem('onboarding-completed') }))()")
                    if v.get("store"):
                        store_ok = True
                        ev["page_state"] = v
                        break
                except Exception:
                    pass
                await asyncio.sleep(1.0)
            A.check(store_ok, "I7-store挂载：window.store 可读（页面就绪）", str(ev.get("page_state")))
            if not store_ok:
                ev["asserts"] = A.records
                ev["verdict"] = "当前不可判定（页面未就绪——疑被并行支线重载）"
                dump("j1_j4d", ev)
                return
            if ev["page_state"].get("hash") != "#/agents":
                await cdp.eval_js("location.hash = '#/agents'")
                await asyncio.sleep(2.0)

            # 确保侧栏「会话」tab 激活（reload 后回到智能体 tab——委派区随会话侧栏挂载）
            n_sessions = await cdp.eval_js(
                "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
            if not n_sessions:
                tab = await cdp.eval_js(r"""(() => {
                  const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '会话');
                  if (!b) return null;
                  const r = b.getBoundingClientRect();
                  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
                })()""")
                if tab:
                    await cdp_click_xy(cdp, tab["x"], tab["y"])
                    t0 = time.monotonic()
                    while time.monotonic() - t0 < 15:
                        n = await cdp.eval_js(
                            "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
                        if n:
                            break
                        await asyncio.sleep(0.5)
                ev["sessions_tab_items"] = n_sessions or n
            await cdp.eval_js(INSTALL_TRUST_JS)

            # ===== 守护：幂等确保 active==TARGET（并行支线共享实例，会话会被外部切走）=====
            async def ensure_target(max_try=6):
                for _ in range(max_try):
                    cur = await cdp.eval_js("(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)")
                    if cur == TARGET:
                        return True
                    await cdp.eval_js(
                        f"(() => {{ window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction', payload: {{ agentId: window.store.getState().runtime.chat.activeAgentId, sessionId: {json.dumps(TARGET)} }} }}); return true; }})()")
                    await asyncio.sleep(1.0)
                return False

            got = await ensure_target()
            ev["ensure_target_ok"] = got
            # 等委派区渲染就绪（fold 态：itemCount==9 + fold 在场；若 ==12 说明 expanded 残留 → 切走重置）
            t0 = time.monotonic()
            while time.monotonic() - t0 < 15:
                cur = await cdp.eval_js(DLIST_STATE_JS)
                if cur.get("found") and cur.get("itemCount", 0) > 0:
                    break
                await asyncio.sleep(0.6)
            if cur.get("itemCount", 0) >= 12:
                other = "session_1791118518465_sdseqj234"
                await cdp.eval_js(
                    f"(() => {{ window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction', payload: {{ agentId: window.store.getState().runtime.chat.activeAgentId, sessionId: {json.dumps(other)} }} }}); return true; }})()")
                await asyncio.sleep(1.2)
                await ensure_target()
                t0 = time.monotonic()
                while time.monotonic() - t0 < 15:
                    cur = await cdp.eval_js(DLIST_STATE_JS)
                    if cur.get("found") and cur.get("itemCount", 0) > 0:
                        break
                    await asyncio.sleep(0.6)
                ev["reset_via_session_toggle"] = True

            active = await cdp.eval_js("(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)")
            A.check(active == TARGET, "前置：活动会话 = 目标会话（含守护重切）", str(active))

            st0 = await cdp.eval_js(DLIST_STATE_JS)
            ev["dlist_initial"] = st0
            if not st0.get("found") or st0.get("itemCount", 0) == 0:
                A.check(False, "I7-DOM类：委派区滚动列表 + 条目命中 > 0", json.dumps(st0, ensure_ascii=False)[:200])
                ev["asserts"] = A.records
                ev["verdict"] = "当前不可判定"
                dump("j1_j4d", ev)
                return
            A.check(True, "I7-DOM类：委派区滚动列表 + 条目命中 > 0",
                    f"items={st0['itemCount']} sh={st0['sh']} ch={st0['ch']}")

            # ===== J1 判据①：末条静态视口判定 =====
            lr = st0.get("lastRect") or {}
            vh = st0.get("vh", 602)
            in_vp_initial = 0 <= lr.get("top", -1) and lr.get("bottom", -1) <= vh
            ev["j1_initial_in_viewport"] = in_vp_initial
            A.check(lr.get("h", 0) > 0, "J1①素材：末条非零尺寸", str(lr))

            # ===== 红先证（J1）：反事实「末条初始已在视口内」（已知 false → expect_fail 应 PASS）=====
            A.expect_fail(in_vp_initial, "RED-J1：末条初始已在视口内（反事实——实际 false 应 AssertionError）",
                          f"lastRect={lr} vh={vh}")

            # ===== J1 判据②：滚动至底 → 末条可见 =====
            # ②-a 真实键盘（PageDown/End）先试：对 document 派发（键盘滚动路由到聚焦滚动容器）
            key_scroll_worked = False
            try:
                await cdp_key(cdp, "End")
                await asyncio.sleep(0.6)
                st1 = await cdp.eval_js(DLIST_STATE_JS)
                key_scroll_worked = st1.get("st", 0) > st0.get("st", 0)
                ev["j1_key_end_test"] = {"before": st0.get("st"), "after": st1.get("st"), "worked": key_scroll_worked}
            except Exception as e:
                ev["j1_key_end_test"] = {"err": str(e)[:120]}
            if not key_scroll_worked:
                # ②-b 降级：JS scrollTop 至底（器械缺口登记：wheel 被合成器死锁 / 键盘无焦点承载）
                delta = await cdp.eval_js(DLIST_SCROLL_JS)
                ev["j1_scroll_via"] = "js_scrolltop（降级：wheel 死锁 + 键盘未承载）"
                ev["j1_scroll_delta"] = delta
                await asyncio.sleep(0.8)
            st2 = await cdp.eval_js(DLIST_STATE_JS)
            ev["dlist_after_scroll"] = st2
            lr2 = st2.get("lastRect") or {}
            at_bottom = abs((st2.get("st", 0) + st2.get("ch", 0)) - st2.get("sh", 0)) <= 3
            last_visible = 0 <= lr2.get("top", -1) and lr2.get("bottom", -1) <= vh and lr2.get("h", 0) >= 25
            ev["j1_at_bottom"] = at_bottom
            ev["j1_last_visible_after_scroll"] = last_visible
            A.check(at_bottom, "J1②：DelegatedList 滚动至底", f"st={st2.get('st')} ch={st2.get('ch')} sh={st2.get('sh')}")
            A.check(last_visible, "J1②：滚动后末条在视口内且行高未压缩（≥25px）",
                    f"lastRect={lr2} vh={vh}")
            ev["j1_rAF_part"] = "器械缺口：rAF 帧回调结构性不可得（帧管线死亡）——以滚动后 rect 快照替代，登记不伪造"

            # ===== J4d：omitted 徽标 + trusted 展开 =====
            fold0 = (await cdp.eval_js(DLIST_STATE_JS)).get("fold")
            ev["j4d_fold_initial"] = fold0
            A.check(bool(fold0), "J4d①：omitted 徽标 DOM 在场（还有 X 条已收纳）",
                    json.dumps(fold0, ensure_ascii=False))
            if fold0:
                A.check("已收纳" in (fold0.get("text") or ""), "J4d①：徽标文本可辨（含「已收纳」）", fold0.get("text"))

            # 红先证（J4d）：反事实「点击展开后条目数减少」
            # （先记录当前数，点击后 expect_fail(count_after < count_before)）

            # fold 行进视口（滚动后 fold top 应在视口内；若不在，再滚一次）
            fxy = await cdp.eval_js(FOLD_CLICK_XY_JS)
            if not fxy or not fxy.get("found") or fxy.get("top", 999) >= vh or fxy.get("top", -1) < 0:
                await cdp.eval_js(DLIST_SCROLL_JS)
                await asyncio.sleep(0.5)
                fxy = await cdp.eval_js(FOLD_CLICK_XY_JS)
            ev["j4d_fold_click_target"] = fxy

            if fxy and fxy.get("found") and 0 <= fxy["top"] < vh:
                count_before = await cdp.eval_js(ITEM_COUNT_JS)
                since = await cdp.eval_js("Math.round(performance.now()) - 3000")  # 页内时间域！
                await cdp_click_xy(cdp, fxy["x"], fxy["y"])
                await asyncio.sleep(1.0)
                count_after = await cdp.eval_js(ITEM_COUNT_JS)
                trust_events = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since})")
                ev["j4d_trust_events"] = [e for e in trust_events if e["type"] in ("click", "mousedown", "mouseup")][-8:]
                ev["j4d_count_before"] = count_before
                ev["j4d_count_after"] = count_after

                trusted_click = any(e["type"] == "click" and e["isTrusted"] for e in ev["j4d_trust_events"])
                A.check(trusted_click, "J4d②：展开点击 = trusted（isTrusted=true click 见证）",
                        json.dumps(ev["j4d_trust_events"][-3:], ensure_ascii=False))
                A.expect_fail(count_after < count_before, "RED-J4d：展开后条目数减少（反事实——实际应增）",
                              f"{count_before} -> {count_after}")
                A.check(count_after > count_before, "J4d②：展开后条目数增加（被收纳条目入 DOM）",
                        f"{count_before} -> {count_after}")

                items = await cdp.eval_js(OMITTED_ITEMS_VISIBLE_JS)
                ev["j4d_items_after"] = items
                in_vp = [i for i in items if 0 <= i["top"] and i["bottom"] <= vh and i["h"] >= 25]
                ev["j4d_items_in_viewport"] = len(in_vp)
                # 展开后新出现的被收纳条目（对比 J3 的 9 条键集）
                A.check(len(items) >= 12, "J4d③：展开后总条目 ≥ 12（9 可见 + 3 被收纳）", f"={len(items)}")
                A.check(len(in_vp) >= 6, "J4d③：展开后视口内条目可见（滚动已至底）", f"in_vp={len(in_vp)}/{len(items)}")

                fold_gone = await cdp.eval_js("(() => { const f = document.querySelector('[data-delegation-fold-key]'); return f ? { still: true, omitted: f.getAttribute('data-delegation-omitted') } : { still: false }; })()")
                ev["j4d_fold_after_click"] = fold_gone
                A.check(not fold_gone.get("still"), "J4d④：展开后折叠提示行退场（expanded 态）",
                        json.dumps(fold_gone, ensure_ascii=False))
            else:
                A.check(False, "J4d②：fold 行不可达视口（滚动后仍不可见）", json.dumps(fxy, ensure_ascii=False))

            ev["frame_evidence"] = "不可得（帧管线死亡——器械缺口，同 J3 登记）"
            ev["asserts"] = A.records
            ev["all_ok"] = A.all_ok
            ev["verdict"] = "绿（DOM 机判全过）" if A.all_ok else "红"
            dump("j1_j4d", ev)
            print(json.dumps({"verdict": ev["verdict"],
                              "fail": [r for r in A.records if not r["ok"]]}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(main()))
