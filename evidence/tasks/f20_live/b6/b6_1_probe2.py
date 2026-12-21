# -*- coding: utf-8 -*-
"""F20-B6-1 受控观测探针 v2（修正：case1 重试 + case2 新块差集判定 + busy 结束检测 + 防 ask 死锁）。

与 v1 差异：
- case1 gate timeout 90s（回合未启动即快速失败）；main 对 case1 最多重试 2 次（新开会话）。
- gate 前先自 agents.db 读核映射并预授权 AskResponder（防 permission ask 死锁）。
- case2：fire 前采集基线块集合；done 判定只看「新块」（残留块不干扰）；记录
  「子会话 busy→非 busy」时刻（核侧完成近似）与块 done 时刻之差。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
WAVE = os.path.join(HERE, "..", "wave")
sys.path.insert(0, os.path.abspath(WAVE))

from wlib import (AskResponder, core_busy_ids, core_children, db_core_id, ev, log,  # noqa: E402
                  fresh_eureka_session, fire_prompt, i7_process_check,
                  install_session_keeper, kernel_persist_gate, log_window,
                  main_log_json_lines, p_contains, pw_connect, cdp_lock, save)
from pw_e2lib import FIND_PAUSE_JS, click_rect_of  # noqa: E402

BRIDGE_LOG = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"

SAMPLE_INSTALL_JS = r"""(() => {
  try { if (window.__b6timer) { clearInterval(window.__b6timer); window.__b6timer = null; } } catch (e) {}
  const S = window.__b6 = { t0: performance.now(), wall0: Date.now(), samples: [],
                            entSeen: null, msgsSeen: null, entChanges: 0, msgsChanges: 0 };
  window.__b6timer = setInterval(() => {
    try {
      const st = window.store.getState();
      const ents = st.messageBlocks.entities;
      const msgs = (st.messages && st.messages.entities) ? st.messages.entities : null;
      let ce = false, cm = false;
      if (ents !== S.entSeen) { ce = true; S.entSeen = ents; S.entChanges++; }
      if (msgs !== S.msgsSeen) { cm = true; S.msgsSeen = msgs; S.msgsChanges++; }
      const blocks = [];
      if (ents) {
        for (const k in ents) {
          const b = ents[k];
          if (b && b.childSessionId && (b.type === 'subagent' || b.subagent)) {
            blocks.push({ c: String(b.childSessionId).slice(-8), s: b.status,
                          d: (b.decision || '').slice(0, 40), f: b.failureReason || null });
          }
        }
      }
      const g = document.querySelector('[data-gov-block="delegation-group"]');
      const grp = g ? { r: g.getAttribute('data-delegation-running'),
                        f: g.getAttribute('data-delegation-failed'),
                        t: g.getAttribute('data-delegation-total') } : null;
      S.samples.push({ w: Date.now(), t: Math.round(performance.now()), ce: ce ? 1 : 0, cm: cm ? 1 : 0, grp, b: blocks });
      if (S.samples.length > 6000) { clearInterval(window.__b6timer); window.__b6timer = null; }
    } catch (e) { S.err = String(e).slice(0, 160); }
  }, 250);
  return { ok: true, installedAt: S.wall0 };
})()"""

DRAIN_JS = r"""(() => {
  try { if (window.__b6timer) { clearInterval(window.__b6timer); window.__b6timer = null; } } catch (e) {}
  const S = window.__b6 || {};
  return { t0: S.t0, wall0: S.wall0, n: (S.samples || []).length,
           entChanges: S.entChanges, msgsChanges: S.msgsChanges,
           err: S.err || null, samples: S.samples || [] };
})()"""

STATUS_PEEK_JS = r"""(() => {
  const st = window.store.getState();
  const ents = st.messageBlocks.entities;
  const out = [];
  for (const k in ents) {
    const b = ents[k];
    if (b && b.childSessionId && (b.type === 'subagent' || b.subagent)) {
      out.push({ c: String(b.childSessionId).slice(-8), s: b.status });
    }
  }
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  return { g: g ? g.getAttribute('data-delegation-running') : null, b: out };
})()"""


def bridge_size():
    try:
        return os.path.getsize(BRIDGE_LOG)
    except Exception:
        return 0


def bridge_delta_lines(size0):
    if not os.path.exists(BRIDGE_LOG):
        return []
    with open(BRIDGE_LOG, "rb") as f:
        f.seek(size0)
        return f.read().decode("utf-8", errors="replace").splitlines()


def pick_scene_bridge(lines, kernel_ids):
    return [l[:240] for l in lines if any(k in l for k in kernel_ids)]


async def run_stop_case(page, rec, attempt=1):
    case = {"name": "stop_natural", "attempt": attempt, "steps": []}
    cherry_id, _ = await fresh_eureka_session(page, rec)
    if not cherry_id:
        case["verdict"] = "当前不可判定：fresh session 失败"
        return case
    case["cherry_id"] = cherry_id
    keep = await install_session_keeper(page, cherry_id)
    case["keeper"] = keep
    nonce = f"b6s{int(time.time()) % 10**7}"
    m1, m2, m3 = f"{nonce}A", f"{nonce}B", f"{nonce}C"
    child_tmpl = ('用 bash 工具执行以下命令并等待其完成（必须实际执行、等待它跑完，不得跳过、不得用其他命令替代）：'
                  'python -c "import time; time.sleep({sec})"。'
                  '命令完成后：逐行输出从 1 到 50 的整数，然后在最后一行单独回复 {mk}。')
    prompt = (
        f"{nonce} 请严格按顺序执行三步，每步都是一次 task 工具调用（不得合并、不得省略参数）；"
        f"第一步：task 工具，subagent_type='eureka'，background=true，description='b6-bg-a'，"
        f"prompt='{child_tmpl.format(sec=240, mk=m1)}'；"
        f"第二步：task 工具，subagent_type='eureka'，background=true，description='b6-bg-b'，"
        f"prompt='{child_tmpl.format(sec=240, mk=m2)}'；"
        f"第三步：task 工具，subagent_type='eureka'，description='b6-fg-c'（不要设置 background），"
        f"prompt='{child_tmpl.format(sec=240, mk=m3)}'；"
        f"三步全部发起后，原样报告三次 task 工具返回内容，然后回复 'B6-FIRED'。"
    )
    # 防 ask 死锁：gate 前先读映射预授权
    responder = AskResponder()
    asyncio.create_task(responder.run())
    mapped = db_core_id(cherry_id)
    if mapped:
        responder.allowed.add(mapped)
    t0_ms = await fire_prompt(page, prompt, rec, tag="b6_stop_fire", expect_cherry=cherry_id)
    gate = await kernel_persist_gate(cherry_id, nonce, t0_ms, rec, timeout=90)
    if not (gate["kernel_sid"] and gate["needle_landed"]):
        responder.stop()
        case["verdict"] = "回合未启动（gate 未过）"
        return case
    kernel_sid = gate["kernel_sid"]
    responder.allowed.add(kernel_sid)
    case["kernel_sid"] = kernel_sid

    deadline = time.monotonic() + 420
    children = []
    ready = False
    ready_samples = []
    while time.monotonic() < deadline:
        children = core_children(kernel_sid, t0_ms)
        for c in children:
            responder.allowed.add(c["id"])
        busy = core_busy_ids()
        busy_n = len([c for c in children if c["id"] in busy])
        peek = None
        try:
            peek = await ev(page, STATUS_PEEK_JS, timeout_ms=15000)
        except Exception:
            pass
        deleg_ok = bool(peek and (peek.get("b") and len(peek["b"]) > 0))
        pause = False
        try:
            pause = await ev(page, "!!document.querySelector('svg.lucide-circle-pause')", timeout_ms=10000)
        except Exception:
            pass
        ready_samples.append({"t": round(time.time() - t0_ms / 1000.0, 0), "n": len(children),
                              "busy": busy_n, "deleg_ok": deleg_ok, "pause": pause})
        if len(children) >= 3 and busy_n >= 2 and pause and deleg_ok:
            ready = True
            break
        await asyncio.sleep(3)
    case["ready"] = ready
    case["ready_samples"] = ready_samples
    case["children"] = [c["id"] for c in children]
    if not ready:
        responder.stop()
        case["verdict"] = "当前不可判定：场景未就绪"
        return case
    log(f"[stop] ready children={len(children)}")

    case["probe_install"] = await ev(page, SAMPLE_INSTALL_JS, timeout_ms=30000)
    case["probe_install_wall"] = time.time()
    b0 = bridge_size()
    case["bridge_size0"] = b0

    click = await click_rect_of(page, FIND_PAUSE_JS)
    t_click_wall = time.time()
    try:
        t_click_pnow = await ev(page, "performance.now()", timeout_ms=10000)
    except Exception:
        t_click_pnow = None
    case["click"] = click
    case["t_click_wall"] = t_click_wall
    case["t_click_pnow"] = t_click_pnow
    log(f"[stop] clicked {click} wall={t_click_wall:.3f}")

    t_end = time.monotonic() + 25
    while time.monotonic() < t_end:
        await asyncio.sleep(5)
        try:
            pk = await ev(page, STATUS_PEEK_JS, timeout_ms=15000)
            log(f"[stop] peek running={pk.get('g')} blocks={pk.get('b')}")
        except Exception as e:
            log(f"[stop] peek err {e}")
    responder.stop()

    case["probe"] = await ev(page, DRAIN_JS, timeout_ms=60000)
    case["t_end_wall"] = time.time()
    lines = bridge_delta_lines(b0)
    case["bridge_lines_scene"] = pick_scene_bridge(lines, case["children"])
    case["bridge_lines_total"] = len(lines)
    ml = main_log_json_lines(rec["log_windows"][-1]["main_path"], rec["log_windows"][-1]["main_size"])
    case["main_log"] = {
        "P2": p_contains(ml, "P2 stopGovernanceChild"),
        "cascade": p_contains(ml, "F20-E1 cascade stop"),
        "interrupt_completed": p_contains(ml, "interrupt IPC completed"),
    }
    await page.evaluate("(() => { if (window.__f20Keeper) window.__f20Keeper.on = false; return true; })()")
    case["verdict"] = "观测完成"
    return case


async def run_natural_case(page, rec):
    case = {"name": "natural_done", "steps": []}
    # 先取基线块集合（用于新块差集判定）
    base = await ev(page, STATUS_PEEK_JS, timeout_ms=15000)
    base_set = set(x.get("c") for x in (base.get("b") or []))
    case["base_blocks"] = sorted(base_set)

    cherry_id, _ = await fresh_eureka_session(page, rec)
    if not cherry_id:
        case["verdict"] = "当前不可判定：fresh session 失败"
        return case
    case["cherry_id"] = cherry_id
    keep = await install_session_keeper(page, cherry_id)
    case["keeper"] = keep
    nonce = f"b6n{int(time.time()) % 10**7}"
    mk = f"{nonce}MK"
    child_tmpl = ('用 bash 工具执行以下命令并等待其完成（必须实际执行、等待它跑完，不得跳过、不得用其他命令替代）：'
                  'python -c "import time; time.sleep({sec})"。'
                  '命令完成后：逐行输出从 1 到 50 的整数，然后在最后一行单独回复 {mk}。')
    prompt = (f"{nonce} 请执行一次 task 工具调用：subagent_type='eureka'，background=true，"
              f"description='b6-nat-a'，prompt='{child_tmpl.format(sec=12, mk=mk)}'；"
              f"发起后原样报告 task 工具返回内容，然后回复 'B6N-FIRED'。")
    case["probe_install"] = await ev(page, SAMPLE_INSTALL_JS, timeout_ms=30000)
    b0 = bridge_size()
    case["bridge_size0"] = b0
    responder = AskResponder()
    asyncio.create_task(responder.run())
    mapped = db_core_id(cherry_id)
    if mapped:
        responder.allowed.add(mapped)
    t0_ms = await fire_prompt(page, prompt, rec, tag="b6_nat_fire", expect_cherry=cherry_id)
    gate = await kernel_persist_gate(cherry_id, nonce, t0_ms, rec, timeout=90)
    if not (gate["kernel_sid"] and gate["needle_landed"]):
        responder.stop()
        case["verdict"] = "回合未启动（gate 未过）"
        return case
    kernel_sid = gate["kernel_sid"]
    responder.allowed.add(kernel_sid)
    case["kernel_sid"] = kernel_sid
    case["marker"] = mk

    child_kid = None
    t_child_idle = None
    t_done_detect = None
    new_block_seen = None
    deadline = time.monotonic() + 180
    peek_b = []
    while time.monotonic() < deadline:
        if child_kid is None:
            kids = core_children(kernel_sid, t0_ms)
            for c in kids:
                responder.allowed.add(c["id"])
            if kids:
                child_kid = kids[0]["id"]
                case["child_kid"] = child_kid
                responder.allowed.add(child_kid)
        if child_kid and t_child_idle is None:
            busy = core_busy_ids()
            case.setdefault("child_busy_checks", []).append(
                {"w": time.time(), "busy": child_kid in busy})
            if child_kid not in busy and len(case["child_busy_checks"]) > 2:
                t_child_idle = time.time()
                case["t_child_idle_wall"] = t_child_idle
                log(f"[nat] child idle seen at {t_child_idle:.3f}")
        try:
            pk = await ev(page, STATUS_PEEK_JS, timeout_ms=15000)
            peek_b = pk.get("b") or []
            case.setdefault("peeks", []).append({"w": time.time(), "g": pk.get("g"), "b": peek_b})
            newb = [x for x in peek_b if x.get("c") not in base_set]
            if newb and new_block_seen is None:
                new_block_seen = time.time()
                case["t_new_block_wall"] = new_block_seen
                case["new_block_ids"] = [x.get("c") for x in newb]
            if newb and all(x.get("s") == "done" for x in newb):
                t_done_detect = time.time()
                case["t_done_wall"] = t_done_detect
                log(f"[nat] ALL new blocks done at {t_done_detect:.3f}")
                break
        except Exception:
            pass
        if t_child_idle and time.time() - t_child_idle > 60:
            break
        await asyncio.sleep(2)
    responder.stop()
    case["probe"] = await ev(page, DRAIN_JS, timeout_ms=60000)
    case["t_end_wall"] = time.time()
    lines = bridge_delta_lines(b0)
    case["bridge_lines_scene"] = pick_scene_bridge(lines, [kernel_sid] + ([child_kid] if child_kid else []))
    case["bridge_lines_total"] = len(lines)
    if t_child_idle is not None and t_done_detect is not None:
        case["lag_child_idle_to_done_s"] = round(t_done_detect - t_child_idle, 3)
    if t_child_idle is not None and new_block_seen is not None:
        case["child_idle_minus_block_seen_s"] = round(t_child_idle - new_block_seen, 3)
    case["verdict"] = "观测完成"
    await page.evaluate("(() => { if (window.__f20Keeper) window.__f20Keeper.on = false; return true; })()")
    return case


async def main():
    t_run = time.time()
    REC = {"entry": "F20-B6-1 受控观测 v2", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "steps": [], "i7": {}, "cases": {}, "notes": []}
    async with cdp_lock("f20_b6_1_probe_v2", expected_seconds=1500, note="B6-1 两点受控观测 v2"):
        async with pw_connect() as w:
            page = w.page
            REC["i7"]["process_ok"] = await i7_process_check(REC)
            if not REC["i7"]["process_ok"]:
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("b6_1_probe2", REC)
                return
            log_window(REC)
            # ---- 跑1：停止路径（最多 2 次尝试）----
            c1 = None
            for attempt in (1, 2):
                log(f"=== case1 attempt {attempt}: stop natural ===")
                c1 = await run_stop_case(page, REC, attempt=attempt)
                REC["cases"][f"stop_natural_a{attempt}"] = c1
                save("b6_1_probe2", REC)
                if c1.get("verdict") == "观测完成":
                    break
                await asyncio.sleep(3)
            await asyncio.sleep(2)
            # ---- 跑2：自然完成 ----
            log("=== case2: natural done ===")
            log_window(REC)
            c2 = await run_natural_case(page, REC)
            REC["cases"]["natural_done"] = c2
            REC["verdict"] = "观测完成（两跑）"
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save("b6_1_probe2", REC)
            print(json.dumps({"verdict": REC["verdict"],
                              "case1": {k: v for k, v in (c1 or {}).items() if k in ("ready", "click", "verdict", "attempt")},
                              "case2": {k: v for k, v in c2.items() if k in ("lag_child_idle_to_done_s", "verdict")}},
                             ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
