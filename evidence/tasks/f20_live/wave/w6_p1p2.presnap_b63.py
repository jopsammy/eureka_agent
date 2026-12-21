# -*- coding: utf-8 -*-
"""F20 波次 — w6 批 4 B 组：P1' 级联人类可见收敛 + P2' 双面收敛一致 + CP-F20-3 跃迁。

场景：fresh 会话 2×bg + 1×fg eureka task 子会话并发 → 核侧持久化前置 → 场景就绪
（≥2 busy + 暂停钮 + 委派 DOM 在场）→ 装配呈现面仪器（raw CDP：observers + Tracing
含 blink.user_timing + rAF 动画驱动 + dev 窗口可见门）→ playwright 真实点击暂停 →

P1'（spec §5.1）：2s 感知窗内主视图「停止中/正在委派/运行中」滞留收敛为 0；
  收敛刻注入 marker（elementtiming+performance.mark，nonce 唯一）→ paint 证据 →
  送显帧轴首个 ≥ t_paint 帧存在（F16-E3-1 v1）⇒ 收敛态已上屏。
P2'：同一次终止后主视图（委派区+委派块）与子视图（进入子会话）呈现同一终态；
  子视图面第二 marker 上屏证据；机测 M(C)（核端 busy→idle + lifecycle
  failed/human_aborted）与人类所见 H(C) 同窗对账。
CP-F20-3 四要件：G1=P1' ∧ G2=核端全子会话 idle ∧ G3=事务/协调器全 human_aborted
  ∧ G4=P2' 双面一致——四步闸门逐格核验，任一格不过回「当前不可判定」。
I7 前置：DOM 锚点命中>0 ∧ 送显帧>0 ∧ paint 条目>0 ∧ 时钟桥一致(<20ms) ∧ 进程类。
I8：RED 反事实（收敛失败/无帧/双面不一致——期望 AssertionError）+ GREEN。
用法：python -X utf8 w6_p1p2.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = __file__
from wlib import (AskResponder, core_busy_ids, core_children, db_rows_by_kernel_ids,  # noqa: E402
                  fire_prompt, fresh_eureka_session, i7_process_check,
                  install_session_keeper, keeper_off, kernel_persist_gate,
                  ledger_count, log_window, main_log_json_lines, p_lines, red_first,
                  rnd6, save, install_trust_probe, prepare, ev, pw_connect, cdp_lock,
                  log, wait_for)

F16 = r"D:\eureka_agent\test_reports\f16_live"
sys.path.insert(0, F16)
from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS, connect_page  # noqa: E402
from e1_tracing_frames import CATEGORIES, extract_frames, pick_presented_frames  # noqa: E402
from e3_render_probes import DUMP_JS, REGISTER_JS  # noqa: E402
from e5_case_lib import ensure_dev_window_visible  # noqa: E402

E3_CATEGORIES = CATEGORIES + ",blink.user_timing"

REC = {"entry": "F20-wave 批4B P1'+P2'+CP-F20-3", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "i8": [], "steps": [], "verdicts": {}, "verdict": None, "notes": []}

# 滞留/终态探针（主视图全局 + 委派区专项）
STALL_JS = r"""(() => {
  const txt = (e) => (e.textContent || '');
  let stallStop = 0, stallDeleg = 0, stallRunningStale = 0, runningZeroTexts = 0, runningTexts = 0;
  for (const e of document.querySelectorAll('div,span')) {
    if (e.children.length !== 0) continue;
    const t = txt(e);
    if (t.includes('停止中')) stallStop++;
    if (t.includes('正在委派')) stallDeleg++;
    if (/运行中/.test(t)) {
      runningTexts++;
      // 滞留判据校准（2026-10-06 主线程，全案复跑）：仅「N>0 运行中」计为滞留运行态；
      // 「0 运行中」= 计数已归零的收敛呈现，只作观察量，不计滞留。
      if (/[1-9][0-9]*\s*运行中/.test(t)) stallRunningStale++; else runningZeroTexts++;
    }
  }
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  const grp = g ? {
    total: g.getAttribute('data-delegation-total'),
    running: g.getAttribute('data-delegation-running'),
    done: g.getAttribute('data-delegation-done'),
    failed: g.getAttribute('data-delegation-failed'),
    text: (g.textContent || '').replace(/\s+/g, ' ').slice(0, 120)
  } : null;
  return { stallStop, stallDeleg, stallRunningStale, runningZeroTexts, runningTexts, group: grp,
           delegatedItems: document.querySelectorAll('[data-delegation-role]').length,
           blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length };
})()"""

MARKER_JS_TEMPLATE = r"""(() => {
  const tag = __TAG__;
  const t0 = performance.now();
  performance.mark(tag + '_mark');
  const d = document.createElement('div');
  d.id = '__' + tag;
  d.setAttribute('elementtiming', tag);
  d.style.cssText = 'position:fixed;left:12vw;top:78vh;width:60vw;height:5vh;font-size:18px;color:#123;background:rgba(230,240,255,0.9);z-index:2147483647;pointer-events:none;padding:6px;';
  d.textContent = tag + ' t0=' + t0.toFixed(1);
  document.body.appendChild(d);
  const m = performance.getEntriesByName(tag + '_mark')[0];
  return { t0, markStart: m ? m.startTime : null };
})()"""

SUBVIEW_STATE2_JS = r"""(() => {
  const readonlyBadges = Array.from(document.querySelectorAll('div,span')).filter(e =>
    e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length;
  let subviewBack = 0;
  for (const b of document.querySelectorAll('[title="返回主会话"]')) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) subviewBack++;
  }
  // G4 判据校准（2026-10-06，F20 批 4 终态徽章落地后）：主判锚 = 机判专用
  // [data-subagent-terminal]（SubagentViewHeader 终态徽章——已中止/执行失败/已完成）；
  // 旧全 DOM 叶子扫描保留为 leafScan 对照（不再承载判据）。
  const chips = Array.from(document.querySelectorAll('[data-subagent-terminal]'))
    .map(e => ({ attr: e.getAttribute('data-subagent-terminal'), text: (e.textContent || '').trim().slice(0, 20) }));
  const headings = chips.map(c => c.text);
  const leafScan = Array.from(document.querySelectorAll('div,span')).filter(e =>
    e.children.length === 0 && /已中止|已停止|失败|完成|FAILED|ABORTED|human_aborted|已委派|委派中/.test((e.textContent || '').trim())).slice(0, 10)
    .map(e => (e.textContent || '').trim().slice(0, 30));
  return { readonlyBadges, subviewBack, statusTexts: headings, chips, leafScan,
           head: (document.querySelector('main') || document.body).textContent.replace(/\s+/g, ' ').slice(0, 260) };
})()"""


def marker_js(tag):
    return MARKER_JS_TEMPLATE.replace("__TAG__", json.dumps(tag))


async def main():
    t_run = time.time()
    nonce = f"f20w6{int(t_run) % 10**7}"
    needle = f"F20W6-{int(t_run)}"
    mA = f"{nonce}convA"
    mB = f"{nonce}convB"
    mV = f"{nonce}subv"
    REC["markers"] = {"needle": needle, "convA": mA, "convB": mB, "subview": mV}

    async with cdp_lock("f20_wave_w6_p1p2", expected_seconds=1800, note="批4B P1'/P2'/CP-F20-3"):
        # 陷阱⑰ 前置门：dev 窗口可见（rAF 依赖型捕获）
        REC["i7"]["dev_window"] = ensure_dev_window_visible()
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w6_p1p2", REC)
                return
            await install_trust_probe(page)
            REC["i7"]["process_ok"] = await i7_process_check(REC)
            if not REC["i7"]["process_ok"]:
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w6_p1p2", REC)
                return
            cherry_id, _ = await fresh_eureka_session(page, REC)
            if not cherry_id:
                save("w6_p1p2", REC)
                return
            REC["session"] = {"cherry_id": cherry_id}
            keep = await install_session_keeper(page, cherry_id)
            REC["steps"].append({"step": "keeper", "result": keep})
            w0 = log_window(REC)
            l0 = ledger_count()

            # 子任务模板（2026-10-06 G4 收口第 N 轮：计数任务 busy 窗太短〔9000 行 ~90s〕
            # + 与委派 DOM 物化错位 → 改 bash-sleep 长任务：单命令阻塞 240s，busy 窗 ~4min，
            # token 零成本、合规面更稳（单命令 >> 持续计数）；主就绪门无需改动）
            child_tmpl = ('用 bash 工具执行以下命令并等待其完成（必须实际执行、等待它跑完，不得跳过、不得用其他命令替代）：'
                          'python -c "import time; time.sleep({sec})"。'
                          '命令完成后：逐行输出从 1 到 50 的整数，然后在最后一行单独回复 {mk}。')
            m1, m2, m3 = f"{nonce}A", f"{nonce}B", f"{nonce}C"
            prompt = (
                f"{needle} 请严格按顺序执行三步，每步都是一次 task 工具调用（不得合并、不得省略参数）；"
                f"第一步：task 工具，subagent_type='eureka'，background=true，description='f20w6-bg-a'，"
                f"prompt='{child_tmpl.format(sec=240, mk=m1)}'；"
                f"第二步：task 工具，subagent_type='eureka'，background=true，description='f20w6-bg-b'，"
                f"prompt='{child_tmpl.format(sec=240, mk=m2)}'；"
                f"第三步：task 工具，subagent_type='eureka'，description='f20w6-fg-c'（不要设置 background），"
                f"prompt='{child_tmpl.format(sec=240, mk=m3)}'；"
                f"三步全部发起后，原样报告三次 task 工具返回内容，然后回复 'F20W6-FIRED'。"
            )
            t0_ms = await fire_prompt(page, prompt, REC, tag="w6_fire", expect_cherry=cherry_id)
            responder = AskResponder()
            asyncio.create_task(responder.run())
            gate = await kernel_persist_gate(cherry_id, needle, t0_ms, REC)
            if not (gate["kernel_sid"] and gate["needle_landed"]):
                responder.stop()
                REC["verdict"] = "当前不可判定：核侧持久化前置闸门未过"
                save("w6_p1p2", REC)
                return
            kernel_sid = gate["kernel_sid"]
            responder.allowed.add(kernel_sid)
            REC["session"]["kernel_sid"] = kernel_sid

            scenario = {"ready": False, "samples": []}
            deadline = time.monotonic() + 420
            children = []
            while time.monotonic() < deadline:
                children = core_children(kernel_sid, t0_ms)
                for c in children:
                    responder.allowed.add(c["id"])
                busy = core_busy_ids()
                busy_n = len([c for c in children if c["id"] in busy])
                try:
                    stall = await ev(page, STALL_JS, timeout_ms=30000)
                except Exception:
                    stall = None
                deleg_ok = bool(stall and (stall.get("delegatedItems", 0) > 0 or stall.get("blocks", 0) > 0))
                pause = False
                try:
                    pause = await ev(page, "!!document.querySelector('svg.lucide-circle-pause')", timeout_ms=20000)
                except Exception:
                    pass
                scenario["samples"].append({"t": round(time.time() - t_run, 0), "n": len(children),
                                            "busy": busy_n, "deleg_ok": deleg_ok, "pause": pause,
                                            "child_ids": [c["id"][-8:] for c in children]})
                if len(scenario["samples"]) % 10 == 0:
                    log(f"[ready-wait] n={len(children)} busy={busy_n} deleg={deleg_ok} pause={pause}")
                # deleg_ok 恢复为必要条件（前跑实证：缺它则 P2' 子视图无入口——委派条目未物化即停）
                if len(children) >= 3 and busy_n >= 2 and pause and deleg_ok:
                    scenario["ready"] = True
                    scenario["ready_detail"] = {"deleg_ok": deleg_ok, "pause": pause}
                    break
                await asyncio.sleep(3)
            REC["scenario"] = scenario
            REC["scenario_ids"] = [c["id"] for c in children]
            if not scenario["ready"]:
                responder.stop()
                REC["verdict"] = "当前不可判定：并发场景未就绪（样本已落盘）"
                save("w6_p1p2", REC)
                return
            pre_stall = await ev(page, STALL_JS, timeout_ms=30000)
            REC["pre_stall"] = pre_stall
            log(f"ready: children=3 busy>=2 deleg={pre_stall.get('delegatedItems')}/{pre_stall.get('blocks')}")

            # ---------------- 呈现面仪器装配（raw CDP） ----------------
            async with connect_page() as cdp:
                await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
                reg = await cdp.eval_js(REGISTER_JS)
                anim = await cdp.eval_js(ANIM_START_JS)
                REC["i7"]["instrument"] = {"observers": reg.get("supported") if isinstance(reg, dict) else reg,
                                           "anim": anim}
                collected = []
                q = cdp.listen("Tracing.dataCollected")
                await cdp.send("Tracing.start", {"categories": E3_CATEGORIES,
                                                 "transferMode": "ReportEvents",
                                                 "options": "sampling-frequency=10000"}, timeout=15)
                collector = asyncio.ensure_future(_pump(q, collected))
                log("tracing started")

                # ---------------- 真实点击暂停（t_click） ----------------
                from pw_e2lib import FIND_PAUSE_JS, click_rect_of
                t_click_wall = time.time()
                click = await click_rect_of(page, FIND_PAUSE_JS)
                t_click = await ev(page, "performance.now()")
                REC["steps"].append({"step": "pause_click", "click": click,
                                     "t_click_pnow": t_click, "wall": t_click_wall})
                log(f"pause clicked t_click={t_click:.0f}")

                # ---------------- P1' 感知窗（2s）滞留收敛 ----------------
                # 谓词 v3（2026-10-06 主线程校准 + 全案复跑）：
                #   strict 滞留 = stallStop（停止中）+ stallDeleg（正在委派）+ stallRunningStale（N>0 运行中）；
                #   「0 运行中」= 计数归零的收敛呈现（runningZeroTexts，仅观察，不计滞留）；
                #   spec 字面子集 = stallStop + stallDeleg（spec §5.1 枚举），两口径同录供对账。
                #   主判据 = strict 合计 == 0 连续两拍且首拍 ≤ 2.0s；扩展窗仅记录实际收敛/运行计数归零时刻。
                conv = {"converged": False, "samples": [], "t_conv": None,
                        "converged_spec": False, "t_conv_spec": None, "t_running_zero": None}
                zero_streak = 0
                zero_since_dt = None
                zero_streak_spec = 0
                zero_since_dt_spec = None
                window_end = time.monotonic() + 15.0
                while time.monotonic() < window_end:
                    s = await ev(page, STALL_JS, timeout_ms=20000)
                    stall_spec = s["stallStop"] + s["stallDeleg"]
                    stall_n = stall_spec + s.get("stallRunningStale", 0)
                    grp = s.get("group") or {}
                    dt_now = round(time.time() - t_click_wall, 3)
                    conv["samples"].append({"dt": dt_now, "stall_n": stall_n, "stall_spec": stall_spec,
                                            "stallStop": s["stallStop"], "stallDeleg": s["stallDeleg"],
                                            "stallRunningStale": s.get("stallRunningStale"),
                                            "runningZeroTexts": s.get("runningZeroTexts"),
                                            "group_running": grp.get("running"), "failed": grp.get("failed"),
                                            "blocks": s.get("blocks"), "ext": dt_now > 2.0})
                    if conv["t_running_zero"] is None and (grp.get("running") == "0"
                                                           or (s.get("runningZeroTexts") or 0) > 0):
                        conv["t_running_zero"] = dt_now
                    if stall_n == 0:
                        if zero_streak == 0:
                            zero_since_dt = dt_now
                        zero_streak += 1
                        if zero_streak >= 2 and not conv["converged"]:
                            conv["converged"] = True
                            conv["t_conv"] = zero_since_dt
                            conv["t_conv_confirm"] = dt_now
                    else:
                        zero_streak = 0
                        zero_since_dt = None
                    if stall_spec == 0:
                        if zero_streak_spec == 0:
                            zero_since_dt_spec = dt_now
                        zero_streak_spec += 1
                        if zero_streak_spec >= 2 and not conv["converged_spec"]:
                            conv["converged_spec"] = True
                            conv["t_conv_spec"] = zero_since_dt_spec
                    else:
                        zero_streak_spec = 0
                        zero_since_dt_spec = None
                    if conv["converged"] and conv["converged_spec"] and dt_now > 2.0:
                        break
                    await asyncio.sleep(0.15 if dt_now <= 2.0 else 0.25)
                REC["p1_convergence"] = conv
                save("w6_p1p2", REC)  # 崩溃保底：收敛样本先落盘
                log(f"convergence: {conv['converged']} t={conv['t_conv']}")

                # ---------------- 收敛态上屏证明（marker A/B + paint + 帧轴） ----------------
                await asyncio.sleep(1.5)  # DOM 断言窗 ≥1.5s（陷阱：渲染层失焦节流；已设 focus emulation）
                ma = await cdp.eval_js(marker_js(mA))
                await asyncio.sleep(0.8)
                mb = await cdp.eval_js(marker_js(mB))
                await asyncio.sleep(1.5)
                obs_main = json.loads(await cdp.eval_js(DUMP_JS))
                marks_main = await cdp.eval_js(
                    "(() => { const ms = performance.getEntriesByType('mark').filter(e => e.name.indexOf(%s) === 0);"
                    " return ms.map(m => ({name: m.name, startTime: m.startTime})); })()" % json.dumps(nonce))
                main_stall_final = await ev(page, STALL_JS, timeout_ms=20000)

                # ---------------- P2' 子视图面 ----------------
                sub = {}
                # 进入第一个委派条目子视图（侧栏会话 tab 下 [data-delegation-role] 三连点击）
                # keeper 关闭（子视图切换本身会合法改变活动会话，保持器会与之打架）
                await keeper_off(page)
                from pw_e2lib import ensure_sessions_tab
                await ensure_sessions_tab(page)
                idx = await ev(page, """(() => {
                  const els = Array.from(document.querySelectorAll('[data-delegation-role]'));
                  if (!els.length) return -1;
                  const r = els[0].getBoundingClientRect();
                  return {n: els.length, x: r.x + r.width/2, y: r.y + r.height/2};
                })()""", timeout_ms=20000)
                sub["deleg_probe"] = idx
                entered = False
                if isinstance(idx, dict) and idx.get("n"):
                    for attempt in range(3):
                        try:
                            await page.mouse.click(idx["x"], idx["y"])
                        except Exception:
                            pass
                        await asyncio.sleep(1.2)
                        sv = await ev(page, SUBVIEW_STATE2_JS, timeout_ms=20000)
                        if sv.get("readonlyBadges", 0) > 0:
                            entered = True
                            break
                    sub["entered"] = entered
                    sub["state"] = await ev(page, SUBVIEW_STATE2_JS, timeout_ms=20000)
                    # G4 标定转储（2026-10-06 主线程加）：无条件落子视图真实呈现面，
                    # 供 P2 判据校准（statusTexts 空时不得臆断——先看 DOM 里到底有什么）。
                    sub["calib_dump"] = await ev(page, r"""
                    (() => {
                      const main = document.querySelector('main') || document.body;
                      const TERM = /中止|停止|失败|完成|FAILED|ABORTED|aborted|failed|succeeded|委派|只读|运行|等待|执行/i;
                      const leafTerm = Array.from(main.querySelectorAll('div,span,p'))
                        .filter(e => e.children.length === 0 && TERM.test((e.textContent || '').trim()))
                        .slice(0, 40).map(e => (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 90));
                      return { url: location.href,
                               fullHead: (main.textContent || '').replace(/\s+/g, ' ').slice(0, 900),
                               leafTerm,
                               msgNodes: main.querySelectorAll('[class*="essage"]').length,
                               streamBlocks: main.querySelectorAll('[class*="lock"]').length };
                    })()""", timeout_ms=20000)
                    if entered:
                        mv = await cdp.eval_js(marker_js(mV))
                        await asyncio.sleep(3.0)
                        sub["marker"] = mv
                        obs_sub = json.loads(await cdp.eval_js(DUMP_JS))
                        sub["obs_element_n"] = len(obs_sub.get("element", []))
                        sub["sub_element_entries"] = [e for e in obs_sub.get("element", [])
                                                       if e.get("identifier") == mV]
                        # 子视图面 marks 增量读回（含 mV mark）
                        marks_sub = await cdp.eval_js(
                            "(() => { const ms = performance.getEntriesByType('mark').filter(e => e.name.indexOf(%s) === 0);"
                            " return ms.map(m => ({name: m.name, startTime: m.startTime})); })()" % json.dumps(nonce))
                        marks_main = (marks_main or []) + [m for m in (marks_sub or [])
                                                           if m["name"] not in {x["name"] for x in (marks_main or [])}]
                REC["p2_subview"] = sub

                # ---------------- M(C)：核端 idle + lifecycle 终态 ----------------
                await asyncio.sleep(2)
                final_busy = core_busy_ids()
                m_of_c = {"kernel": {c["id"]: (c["id"] not in final_busy) for c in children},
                          "kernel_all_idle": all(c["id"] not in final_busy for c in children),
                          "main_idle": kernel_sid not in final_busy}
                lc = {}
                for c in children:
                    try:
                        r = await ev(page,
                                     f"window.api.agentSessionStream.getGovernanceChildLifecycle({json.dumps(c['id'])}, {json.dumps(cherry_id)})",
                                     timeout_ms=20000)
                        lc[c["id"]] = r
                    except Exception as e:
                        lc[c["id"]] = {"err": str(e)[:100]}
                m_of_c["lifecycle"] = lc
                m_of_c["lifecycle_all_failed_human_aborted"] = all(
                    (v or {}).get("state") == "failed" and (v or {}).get("reason") == "human_aborted"
                    for v in lc.values())
                # 级联观测面（主进程日志 outcomes）
                jl = main_log_json_lines(w0["main_path"], w0["main_size"])
                cascades = p_lines(jl, "F20-E1 cascade stop")
                outcomes = []
                for j in cascades:
                    meta = j.get("meta") or {k: v for k, v in j.items() if k in ("children", "tree", "outcomes")}
                    outcomes += meta.get("outcomes") or []
                m_of_c["cascade_outcomes"] = outcomes
                m_of_c["cascade_all_failed_human_aborted"] = bool(outcomes) and all(
                    o.get("state") == "failed" and o.get("reason") == "human_aborted" for o in outcomes)
                REC["m_of_c"] = m_of_c

                # ---------------- 停止 Tracing + 收割 ----------------
                anim_stat = await cdp.eval_js(ANIM_STOP_JS)
                qc = cdp.listen("Tracing.tracingComplete")
                await cdp.send("Tracing.end", timeout=15)
                tracing_complete = await cdp.wait_event(qc, timeout=60, heartbeat_msg="waiting tracingComplete")
                cdp.unlisten("Tracing.tracingComplete", qc)
                collector.cancel()
                try:
                    await collector
                except asyncio.CancelledError:
                    pass
                cdp.unlisten("Tracing.dataCollected", q)
                while not q.empty():
                    collected.extend(q.get_nowait().get("value", []))
                log(f"tracingComplete: events={len(collected)} loss={tracing_complete.get('dataLossOccurred')}")

                responder.stop()
                buckets, cat_dist = extract_frames(collected)
                presented = pick_presented_frames({"frames_by_type": {k: v for k, v in buckets.items() if v}})
                seq_trace = presented.get("sequence_ts_ms") or []
                user_timing = [{"name": e.get("name"), "ts_ms": round(e.get("ts", 0) / 1000.0, 3)}
                               for e in collected if "user_timing" in (e.get("cat") or "")]
                REC["present_meta"] = {"source_event": presented.get("source_event"),
                                       "count": presented.get("count"),
                                       "fps": presented.get("fps_effective"),
                                       "trace_events": len(collected), "raf": anim_stat}

                # ---------------- 判据计算（P1'/P2'/CP-F20-3） ----------------
                marks_trace = {e["name"]: e["ts_ms"] for e in user_timing if "_mark" in e.get("name", "")}
                marks_page = {m["name"]: m["startTime"] for m in (marks_main or [])}
                elem_entries = (obs_main.get("element") or []) if isinstance(obs_main, dict) else []
                # 接线修正（2026-10-06 主线程，全案复跑）：subview marker 的 paint 证据在 obs_sub 缓冲中
                # （其注入晚于 obs_main 快照）——上屏判据须用合并缓冲，否则 osV 恒 indeterminate（探针
                # 接线缺陷，非产品缺口）。
                elem_entries_all = list(elem_entries)
                for _e in (sub.get("sub_element_entries") or []):
                    if _e not in elem_entries_all:
                        elem_entries_all.append(_e)
                REC["i7"]["dom"] = {"delegated_items": (pre_stall or {}).get("delegatedItems"),
                                    "blocks": (pre_stall or {}).get("blocks"),
                                    "subview_badges": sub.get("state", {}).get("readonlyBadges")}
                REC["i7"]["frames"] = {"presented_n": presented.get("count")}
                REC["i7"]["paint_entries_n"] = len(elem_entries)

                def marker_on_screen(tag, mk_page):
                    """F16-E3-1 v1：mark 桥 → t_paint → 帧轴首个 ≥ t_paint。三值。"""
                    mk = f"{tag}_mark"
                    if mk not in marks_trace or mk not in marks_page:
                        return {"status": "indeterminate_missing_mark_bridge"}
                    offset = marks_trace[mk] - marks_page[mk]
                    et = [e for e in elem_entries_all if e.get("identifier") == tag
                          and (e.get("renderTime") or e.get("startTime") or 0) >= mk_page - 1]
                    if not et:
                        return {"status": "indeterminate_no_paint_evidence", "offset_ms": round(offset, 3)}
                    t_paint = et[0].get("renderTime") or et[0].get("startTime")
                    frames_pnow = sorted(round(ts - offset, 3) for ts in seq_trace)
                    cand = [p for p in frames_pnow if p >= t_paint]
                    if not cand:
                        return {"status": "indeterminate_no_frame_after_paint", "t_paint": t_paint}
                    return {"status": "ok", "t_paint": t_paint, "onscreen_pnow": cand[0],
                            "latency_ms": round(cand[0] - mk_page, 1), "offset_ms": round(offset, 3)}

                osA = marker_on_screen(mA, ma["markStart"])
                osB = marker_on_screen(mB, mb["markStart"])
                osV = marker_on_screen(mV, (sub.get("marker") or {}).get("markStart")) if sub.get("marker") else {"status": "not_injected"}
                offsets = [r.get("offset_ms") for r in (osA, osB, osV) if isinstance(r.get("offset_ms"), (int, float))]
                bridge_consistent = len(offsets) >= 2 and (max(offsets) - min(offsets)) < 20
                REC["i7"]["clock_bridge"] = {"offsets": offsets, "consistent": bridge_consistent}
                REC["on_screen"] = {"convA": osA, "convB": osB, "subview": osV}

                # I7 总判
                i7_ok = (REC["i7"]["dom"]["delegated_items"] or REC["i7"]["dom"]["blocks"] or 0) > 0 \
                    and (presented.get("count") or 0) > 0 \
                    and len(elem_entries) > 0 \
                    and bridge_consistent \
                    and REC["i7"]["process_ok"]
                REC["i7"]["overall"] = i7_ok

                # ---- 四步闸门 ----
                _msf = main_stall_final or {}
                stall_final_n = int(_msf.get("stallStop", 0) + _msf.get("stallDeleg", 0)
                                    + _msf.get("stallRunningStale", 0))
                stall_final_spec = int(_msf.get("stallStop", 0) + _msf.get("stallDeleg", 0))
                g1 = bool(conv["converged"] and conv["t_conv"] is not None and conv["t_conv"] <= 2.0
                          and stall_final_n == 0 and osA.get("status") == "ok" and osB.get("status") == "ok")
                g2 = bool(m_of_c["kernel_all_idle"] and m_of_c["main_idle"])
                g3 = bool(m_of_c["cascade_all_failed_human_aborted"]
                          or m_of_c.get("lifecycle_all_failed_human_aborted"))
                sv_state = (sub.get("state") or {})
                sub_terminal = (
                    sv_state.get("readonlyBadges", 0) > 0
                    and any(("中止" in t or "停止" in t or "失败" in t or "FAILED" in t.upper()
                             or "完成" in t) for t in (sv_state.get("statusTexts") or [])))
                g4 = bool(sub.get("entered") and sub_terminal
                          and osV.get("status") == "ok"
                          and m_of_c["kernel_all_idle"])
                REC["verdicts"] = {"G1_P1_visible_convergence": g1,
                                   "G2_kernel_all_idle": g2,
                                   "G3_all_human_aborted": g3,
                                   "G4_P2_dual_face_consistent": g4}
                REC["p1_detail"] = {"converged": conv["converged"], "t_conv_s": conv["t_conv"],
                                    "converged_spec": conv["converged_spec"], "t_conv_spec": conv["t_conv_spec"],
                                    "t_running_zero": conv["t_running_zero"],
                                    "stall_final": main_stall_final, "stall_final_spec": stall_final_spec,
                                    "on_screen_A": osA.get("status"),
                                    "on_screen_B": osB.get("status")}
                REC["p2_detail"] = {"entered": sub.get("entered"), "sub_terminal": sub_terminal,
                                    "sub_statusTexts": sv_state.get("statusTexts"),
                                    "on_screen_subview": osV.get("status"),
                                    "m_of_c_kernel_all_idle": m_of_c["kernel_all_idle"]}

                # ---- I8 红先证 ----
                def _conv_of(samples, key, window=2.0):
                    streak, since = 0, None
                    for smp in samples:
                        if smp.get(key) == 0:
                            if streak == 0:
                                since = smp["dt"]
                            streak += 1
                            if streak >= 2:
                                return since if since <= window else None
                        else:
                            streak, since = 0, None
                    return None
                real_conv = _conv_of(conv["samples"], "stall_n")
                def _r_conv():
                    s_conv = _conv_of([{"dt": 0.3, "stall_n": 0}, {"dt": 0.5, "stall_n": 0}], "stall_n")
                    assert s_conv is None, "counterfactual『合成收敛序列未收敛』失败（实测收敛 ⇒ 判据有区分力）"
                def _g_conv():
                    s_stall = _conv_of([{"dt": 0.3, "stall_n": 1}, {"dt": 0.6, "stall_n": 1}], "stall_n")
                    if s_stall is not None:
                        raise AssertionError("合成滞留序列被误判收敛——判据无区分力")
                    if real_conv is None:
                        raise AssertionError(f"滞留未收敛（strict）：{conv['samples'][-3:]}")
                    if stall_final_n != 0:
                        raise AssertionError(f"终态后仍有滞留运行态：{main_stall_final}")
                red_first(REC, "P1-convergence-2s", _r_conv, _g_conv)
                def _r_frame():
                    if osA.get("status") == "ok":
                        raise AssertionError("counterfactual『无上屏帧』失败（实测 ok）")
                def _g_frame():
                    if osA.get("status") != "ok" or osB.get("status") != "ok":
                        raise AssertionError(f"marker 上屏证明失败：A={osA.get('status')} B={osB.get('status')}")
                red_first(REC, "P1-onscreen-frame", _r_frame, _g_frame)
                def _r_dual():
                    if sub.get("entered") and sub_terminal:
                        raise AssertionError("counterfactual『双面不一致/未入』失败（实测一致）")
                def _g_dual():
                    if not sub.get("entered"):
                        raise AssertionError("子视图未进入（委派条目锚点失效？）")
                    if not sub_terminal:
                        raise AssertionError(f"子视图终态呈现缺席：{sv_state.get('statusTexts')}")
                    if m_of_c["kernel_all_idle"] is not True:
                        raise AssertionError("M(C) 核端非全 idle——双面同窗不成立")
                red_first(REC, "P2-dual-face", _r_dual, _g_dual)

                i8_all = all(e.get("criterion_valid") for e in REC["i8"])
                if not i7_ok:
                    REC["verdict"] = "当前不可判定：I7 前置不成立（" + json.dumps(
                        {k: REC["i7"].get(k) for k in ("dom", "frames", "paint_entries_n", "clock_bridge")})[:200] + "）"
                elif not i8_all:
                    red_ok_all = all(e["red"]["pass"] for e in REC["i8"])
                    if red_ok_all:
                        REC["verdict"] = ("红：判据有区分力且正向断言未达——" + "; ".join(
                            f"{e['name']}={str(e['green'].get('got') or e['green'].get('note'))[:140]}"
                            for e in REC["i8"] if not e["criterion_valid"])[:400])
                    else:
                        REC["verdict"] = "当前不可判定：I8 红先证不过（判据无区分力）"
                else:
                    cp = g1 and g2 and g3 and g4
                    REC["verdict"] = (
                        f"P1'={'绿' if g1 else '红'}（收敛 t={conv['t_conv']}s，A={osA.get('status')}，B={osB.get('status')}）；"
                        f"P2'={'绿' if g4 else '红'}（入子视图={sub.get('entered')}，终态={sub_terminal}，"
                        f"子视图上屏={osV.get('status')}，M(C) idle={m_of_c['kernel_all_idle']}）；"
                        f"CP-F20-3={'成立（跃迁四要件全过）' if cp else '当前不可判定/未达'}"
                        f"（G1={g1} G2={g2} G3={g3} G4={g4}）")
                REC["elapsed_s"] = round(time.time() - t_run, 1)
                save("w6_p1p2", REC)
                print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


async def _pump(q, sink):
    while True:
        params = await q.get()
        sink.extend(params.get("value", []))


if __name__ == "__main__":
    asyncio.run(main())
