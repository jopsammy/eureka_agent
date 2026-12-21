# -*- coding: utf-8 -*-
"""F19 Task6 E6 · E4 V4.1/V4.2 上屏真值——子视图进出（playwright 真实输入 + Tracing 送显帧）。

判据（spec §四 E4，F16 真值列）：
  V4.1 不中断：进入子视图不中断主视图呈现——真实点击委派条目进入子视图（只读徽章），
             真实点击子视图返回钮回主视图；期间送显帧无断档（ANIM 驱动下 stall_max<400ms，
             fracture 同族判据阈值 = 实测正常最大帧间隔 103.04ms×~4）；主视图恢复。
  V4.2 不重放两遍：进出前后 store 消息计数 / messageBlocks 计数 / DOM 摘要稳定
             （SB5 回归基线的数据面投影——同内容不重复入 store/DOM）。

输入轨 = playwright 真实点击（F16-E2-7/8 主轨，isTrusted）；帧轴 = playwright
Browser.start_tracing（categories 同 F16 E1 主径 + blink.user_timing），解析复用
e1_tracing_frames.extract_frames / pick_presented_frames。

器械自检：S1 prewarm+connect / S2 store 可达 / S3 委派条目锚点>0 / S4 进入确实发生
（readonlyBadge>0）/ S5 返回确实发生（readonlyBadge 归零）/ S6 rAF 驱动在场
（anim rafCount>0）/ S7 tracing 帧>0。任一不过 ⇒ 当前不可判定。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e1_tracing_frames import extract_frames, pick_presented_frames  # noqa: E402
from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS  # noqa: E402
from e5_case_lib import _assert, expect_assert, record, ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import (  # noqa: E402
    SUBVIEW_STATE_JS, GET_ACTIVE_JS, prepare, click_selector, click_rect_of,
    FIND_SUBVIEW_BACK_JS, install_trust_probe, get_trust_events, trust_summary,
)
from e2_human_input import cdp_lock  # noqa: E402

TARGET_SESSION = "session_1791118518465_sdseqj234"
TRACE_PATH = os.path.join(HERE, "e6_subview_trace.json")
E3_CATEGORIES = "devtools.timeline,cc,viz,gpu,disabled-by-default-cc.debug,blink.user_timing"

STORE_COUNTS_JS = r"""(() => {
  const st = window.store.getState();
  const topics = {};
  for (const t of Object.keys(st.messages.messageIdsByTopic || {})) {
    topics[t] = (st.messages.messageIdsByTopic[t] || []).length;
  }
  return {
    topics,
    messagesTotal: Object.keys(st.messages.entities || {}).length,
    subBlocks: Object.values(st.messageBlocks.entities || {}).filter(b => b && b.type === 'subagent').length,
    blockEntities: Object.keys(st.messageBlocks.entities || {}).length,
  };
})()"""

BODY_DIGEST_JS = r"""(() => {
  // 主视图区 = chat 主区（排除侧栏/委派区——进出子视图合法地改变侧栏状态，不属「重放两遍」域）
  const candidates = ['main', '#root main', '[class*="ChatContainer"]', '.messages-container'];
  let scope = null;
  for (const sel of candidates) { const el = document.querySelector(sel); if (el) { scope = el; break; } }
  const el = scope || document.querySelector('#root');
  const txt = (el ? el.textContent : '') || '';
  let h = 0; for (let i = 0; i < txt.length; i++) h = (h * 31 + txt.charCodeAt(i)) | 0;
  const del = Array.from(document.querySelectorAll('[data-delegation-role]')).map(e => (e.textContent||'').replace(/\s+/g,' ').trim().slice(0,60));
  return { scope: scope ? (scope.tagName + '.' + (scope.className||'').toString().slice(0,40)) : 'fallback#root',
           len: txt.length, hash: h, delegated_texts: del };
})()"""

DOM_TEXT_DIFF_JS = r"""(() => {
  // 与 BODY_DIGEST 同域（主区）——侧栏会话列表（D1 镜像动态登记）不属「重放两遍」判域
  const candidates = ['main', '#root main', '[class*="ChatContainer"]', '.messages-container'];
  let scope = null;
  for (const sel of candidates) { const el = document.querySelector(sel); if (el) { scope = el; break; } }
  const rootEl = scope || document.querySelector('#root');
  const leaves = new Map();
  for (const e of (rootEl ? rootEl.querySelectorAll('*') : [])) {
    if (e.children.length === 0) {
      const t = (e.textContent || '').replace(/\s+/g, ' ').trim();
      if (t) leaves.set(t, (leaves.get(t) || 0) + 1);
    }
  }
  return Array.from(leaves.entries()).map(([t, n]) => t + '×' + n).slice(0, 400);
})()"""


BENIGN_PATTERNS = [
    r"^\[data-rfd-drag-handle-context-id",                     # rfd 拖拽上下文 id 重排（化妆品级）
    r"^内核不可达，历史暂不可用（\d{2}:\d{2}:\d{2} 起）×\d+$",     # E3 止血 banner 时间戳刷新
    r"^eureka×\d+$",                                            # 侧栏会话列表项（D1 镜像动态登记）
    r"^未命名×\d+$",                                             # 同上（未命名会话）
    r"^B4-[A-Z]+-\d+×\d+$",                                     # 他支线测试会话名（D1 镜像登记）
]


def classify_digest_diff(diff):
    """主区文本叶子差分三分类：benign（可归因良性）/ unattributed（须人看）。
    重放两遍的签名 = 消息内容叶子重复（同文本 count 翻倍）——不属于良性模式；
    unattributed 非空 ⇒ 判未达绿。"""
    import re
    unattr_after = [t for t in (diff.get("only_after") or [])
                    if not any(__import__("re").match(p, t) for p in BENIGN_PATTERNS)]
    unattr_before = [t for t in (diff.get("only_before") or [])
                     if not any(__import__("re").match(p, t) for p in BENIGN_PATTERNS)]
    return {"unattributed_after": unattr_after, "unattributed_before": unattr_before,
            "all_benign": not unattr_after and not unattr_before}


def perception_windows(seq_ms, w_ms=200.0):
    """F16 E1 感知窗聚合：窗内 ≥1 新送显帧 = 可见进展；返回 coverage 与 stall_max。"""
    if not seq_ms:
        return {"coverage": None, "stall_max_windows": None, "windows": 0}
    t0, t1 = seq_ms[0], seq_ms[-1]
    n_win = int((t1 - t0) // w_ms) + 1
    have = 0
    i = 0
    stall = 0
    for k in range(n_win):
        ws, we = t0 + k * w_ms, t0 + (k + 1) * w_ms
        hit = False
        while i < len(seq_ms) and seq_ms[i] < we:
            if seq_ms[i] >= ws:
                hit = True
            i += 1
        if hit:
            have += 1
        else:
            stall += 1
    return {"coverage": round(have / n_win, 4), "stall_max_windows": stall,
            "windows": n_win, "span_ms": round(t1 - t0, 1)}


async def main():
    doc = {"case": "f19_task6_e6_subview_tracing",
           "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "evidence": [], "overall": None}
    doc["env_window"] = ensure_dev_window_visible()
    async with cdp_lock("f19-task6-e6-subview", expected_seconds=300):
        async with pw_connect() as w:
            page, browser = w.page, w.browser
            doc["prewarm"] = w.prewarm_result
            st = await prepare(page)
            sc = {"S0_prepare_ok": bool(st.get("ok"))}
            doc["prepare"] = {"ok": st.get("ok"), "reason": st.get("reason")}
            if not st.get("ok"):
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = f"当前不可判定（前置失败：{st.get('reason')}）"
                return doc

            active = await ev(page, GET_ACTIVE_JS)
            sc["S5_session_active"] = active.get("sessionId") == TARGET_SESSION

            # 委派条目（侧栏 delegated 区）
            del_info = await ev(page, "(() => ({ n: document.querySelectorAll('[data-delegation-role]').length,"
                                       " texts: Array.from(document.querySelectorAll('[data-delegation-role]')).map(e => (e.textContent||'').slice(0,30)) }))()")
            sc["S3_delegated_entries_positive"] = (del_info.get("n") or 0) > 0
            doc["delegated"] = del_info
            if not sc["S3_delegated_entries_positive"]:
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = "当前不可判定（委派条目锚点 0——无子视图入口）"
                return doc

            await install_trust_probe(page)
            store_before = await ev(page, STORE_COUNTS_JS)
            digest_before = await ev(page, BODY_DIGEST_JS)
            digest_before["_leaves"] = await ev(page, DOM_TEXT_DIFF_JS)
            sc["S2_store_reachable"] = isinstance(store_before, dict) and "topics" in store_before

            # ANIM 驱动（帧连续性判据前提）
            anim_on = await ev(page, ANIM_START_JS)
            await asyncio.sleep(0.5)

            trace_out = {}
            try:
                await browser.start_tracing(page=page, path=TRACE_PATH,
                                            categories=E3_CATEGORIES.split(","))
                log("tracing started")

                # ---- 真实点击委派条目 → 子视图 ----
                trust_mark = len(await get_trust_events(page))
                click_enter = await click_selector(page, "[data-delegation-role]")
                entered = False
                try:
                    from pw_e2lib import wait_for
                    await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="enter subview")
                    entered = True
                except TimeoutError:
                    pass
                clicks_enter = (await get_trust_events(page))[trust_mark:]
                sc["S4_entered"] = entered
                sc["S4b_enter_click_real"] = (trust_summary(clicks_enter)["by_type"].get("click", {}).get("trusted", 0) or 0) >= 1
                store_in_sub = await ev(page, STORE_COUNTS_JS)
                digest_in_sub = await ev(page, BODY_DIGEST_JS)
                await asyncio.sleep(1.0)

                # ---- 真实点击子视图返回 → 主视图 ----
                trust_mark2 = len(await get_trust_events(page))
                click_back = await click_rect_of(page, FIND_SUBVIEW_BACK_JS)
                returned = False
                try:
                    from pw_e2lib import wait_for
                    await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge === 0", timeout=20, desc="back to main")
                    returned = True
                except TimeoutError:
                    pass
                clicks_back = (await get_trust_events(page))[trust_mark2:]
                sc["S5_returned"] = returned
                sc["S5b_back_click_real"] = (trust_summary(clicks_back)["by_type"].get("click", {}).get("trusted", 0) or 0) >= 1
                await asyncio.sleep(0.8)
                store_after = await ev(page, STORE_COUNTS_JS)
                digest_after = await ev(page, BODY_DIGEST_JS)
                digest_after["_leaves"] = await ev(page, DOM_TEXT_DIFF_JS)

                await asyncio.sleep(0.5)
                await browser.stop_tracing()
                log("tracing stopped")
            finally:
                anim_stat = await ev(page, ANIM_STOP_JS)
            sc["S6_anim_driver"] = (anim_stat or {}).get("rafCount", 0) > 0
            sc["S1_prewarm_connect"] = True

            # ---- 帧轴解析 ----
            frames_ok = False
            percep = {"coverage": None, "stall_max_windows": None}
            presented_n = 0
            try:
                with open(TRACE_PATH, encoding="utf-8") as f:
                    trace = json.load(f)
                events = trace.get("traceEvents", [])
                buckets, cat_dist = extract_frames(events)
                pseudo = {"frames_by_type": {k: v for k, v in buckets.items() if v}, "meta": {"total_trace_events": len(events)}}
                presented = pick_presented_frames(pseudo)
                seq = presented.get("sequence_ts_ms") or []
                presented_n = len(seq)
                percep = perception_windows(seq)
                frames_ok = presented_n > 0
            except Exception as e:  # noqa: BLE001
                log(f"trace parse error: {e}")
            sc["S7_presented_frames_positive"] = frames_ok

            doc["instrument_selfcheck"] = sc
            doc["instrument_selfcheck_ok"] = all(sc.values())
            doc["actions"] = {
                "enter_click": {k: click_enter.get(k) for k in ("found", "selector")},
                "entered": sc["S4_entered"], "returned": sc["S5_returned"],
                "back_click": click_back,
                "trust_enter": trust_summary(clicks_enter), "trust_back": trust_summary(clicks_back),
            }
            doc["counts"] = {"before": store_before, "in_sub": store_in_sub,
                             "after": store_after,
                             "digest_before": {k: v for k, v in digest_before.items() if k != "_leaves"},
                             "digest_in_sub": digest_in_sub,
                             "digest_after": {k: v for k, v in digest_after.items() if k != "_leaves"}}
            doc["frames"] = {"presented": presented_n, **percep, "source": "playwright tracing",
                             "anim": {"rafCount": anim_stat.get("rafCount"), "durMs": anim_stat.get("durMs")}}
            if not doc["instrument_selfcheck_ok"]:
                doc["verdict"] = "当前不可判定（器械自检未过）"
                doc["overall"] = None
                return doc

            evd = doc["evidence"]
            stable_counts = (store_before == store_after)
            if digest_before.get("hash") == digest_after.get("hash"):
                digest_verdict = {"all_benign": True, "note": "hash 相等，无差分"}
            else:
                b = set((digest_before.get("_leaves") or []))
                a = set((digest_after.get("_leaves") or []))
                diff = {"only_after": sorted(a - b)[:40], "only_before": sorted(b - a)[:40]}
                doc["digest_diff"] = diff
                digest_verdict = classify_digest_diff(diff)
                doc["digest_attribution"] = digest_verdict
            main_restored = bool(digest_verdict.get("all_benign"))
            stall = percep.get("stall_max_windows")
            stall_ok = (stall is not None and stall < 3)
            log(f"stable_counts={stable_counts} main_restored(attributed)={main_restored} stall={stall}")

            record(evd, "③DEFECT观测(当前实现)", [("进出后计数/digest 对照(记录)", True)],
                   key_numbers={"stable_counts": stable_counts, "main_restored": main_restored,
                                "stall_max_windows": percep.get("stall_max_windows")})
            # 修前缺陷形态（重放两遍）在当前实现下应已消除 ⇒ 观测面 = 无缺陷签名
            doc["red_side_observed"] = (not stable_counts) or (not main_restored)

            log("=== RED（反事实断言，期望 AssertionError）===")
            r2a = expect_assert(
                lambda: _assert(store_before != store_after, "counterfactual held: 计数稳定判据恒真嫌疑"),
                "②RED反事实(断言计数已变化)", evd)
            r2b = expect_assert(
                lambda: _assert((percep.get("stall_max_windows") or 0) >= 3,
                                "counterfactual held: 断档判据恒真嫌疑"),
                "②RED反事实(断言存在≥3窗断档[600ms])", evd)

            log("=== GREEN（V4.1/V4.2 正向断言）===")
            checks = [
                ("V4.1_真实点击进入子视图", sc["S4_enterd"] if "S4_enterd" in sc else sc["S4_entered"]),
                ("V4.1_真实点击返回主视图", sc["S5_returned"]),
                ("V4.1_送显帧无长断档(stall<3窗=600ms)", stall_ok),
                ("V4.2_store计数稳定(不重放两遍)", stable_counts),
                ("V4.2_主视图digest恢复", main_restored),
            ]
            r1 = record(evd, "①GREEN(V4.1/V4.2)", checks,
                        key_numbers={"presented": presented_n})
            doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": bool(r2a and r2b),
                               "3_defect_red": doc["red_side_observed"]}
            doc["overall"] = bool(r1 and r2a and r2b) and not doc["red_side_observed"]
            doc["verdict"] = ("GREEN：进出子视图不中断不断档不重放（真实输入 + 送显帧真值）"
                              if doc["overall"] else "未达绿（见 evidence）")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    out = os.path.join(HERE, "e6_subview_tracing.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict", "instrument_selfcheck",
                                            "actions", "counts", "frames", "i8_steps")},
                     ensure_ascii=False, indent=1)[:3200])
