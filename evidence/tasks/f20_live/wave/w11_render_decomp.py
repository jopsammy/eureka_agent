# -*- coding: utf-8 -*-
"""F20 刺探B · ⑤ render 构成分解（只读观测；不改产品/桥；不重启栈）。

⑤（b6_3k3 口径）= C2 终态帧(dev stdout) → t_conv(探针 Python 采样检测)。本探针把 ⑤ 拆为：
  产品帧翻转 = C2 帧 → DOM 实际翻转（in-page 高频 watcher，performance.now 分辨率）
  探针采样/量化 = DOM 实际翻转 → Python 采样检出（t_conv 的量化上偏）
方法：复用 b63k2 场景 harness（建 2 个 background task 子 → 就绪 → 点终止），
     点击前装 in-page watcher（MutationObserver + setInterval 8ms，判据同 mb_converged）；
     点击后跑与 b63k2 同构的 Python 采样循环取 t_conv；读回 flip pnow。
时钟对齐：click_pnow(page) ↔ click_wall(epoch) 为锚；flip_wall = click_wall + (flip_pnow−click_pnow)/1000。
纪律：单次 ≤5min；无 spawn 残留；不新增产品/桥代码。判据红先证见本文件 I8 段。
用法: python -X utf8 w11_render_decomp.py
"""
from __future__ import annotations

import asyncio
import datetime
import json
import os
import re
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wlib  # noqa: E402
import w6_p1p2_b63k2 as b63  # noqa: E402
from wlib import (cdp_lock, ev, install_session_keeper, log, prepare, pw_connect,  # noqa: E402
                  save, fresh_eureka_session)
from e5_case_lib import ensure_dev_window_visible  # noqa: E402

RUN_TS = time.strftime("%Y%m%d_%H%M%S")
DEV = os.path.join(HERE, "..", "env", "start_dev_f20.log")
TS = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
HARD_EXIT_S = 288.0

# in-page 高频收敛 watcher（判据等价 mb_converged；performance.now 分辨率）
# 记录：全状态迁移时间线（running/stop/act 变化即记 pnow）+ tick 停滞（maxGap）——分离“产品翻转”与“观测停滞/量化”。
WATCH_JS = r"""(() => {
  const OUR = __OUR__;
  const TERM = new Set(['success','error','failed','done','cancelled','unknown','succeeded']);
  function pred() {
    const g = document.querySelector('[data-gov-block="delegation-group"]');
    const running = g ? g.getAttribute('data-delegation-running') : null;
    const badge = document.querySelector('[data-delegation-stopping]');
    const st = window.store.getState();
    let act = 0, n = 0, statuses = {};
    for (const [bid, b] of Object.entries(st.messageBlocks.entities || {})) {
      if (b && b.type === 'subagent' && b.childSessionId && OUR.includes(b.childSessionId)) {
        n++; const s = (b.status || '').toLowerCase(); statuses[b.childSessionId] = s;
        if (!(TERM.has(s) || s === '')) act++;
      }
    }
    return { conv: (running === '0' && !badge && act === 0 && n > 0),
             running, stop: badge ? 1 : 0, act, n, statuses };
  }
  window.__w11pred = pred;
  window.__w11 = { installPnow: performance.now(), anchor: Date.now() - performance.now(),
                   pre: pred(), first: null, marks: [], evals: 0, prevTick: null, maxGap: 0,
                   maxGapAt: null, last: null, samples: [] };
  let lastKey = null;
  const tick = () => {
    const w = window.__w11; if (!w) return;
    const pnow = performance.now(); w.evals++;
    if (w.prevTick !== null) { const g = pnow - w.prevTick; if (g > w.maxGap) { w.maxGap = g; w.maxGapAt = pnow; } }
    w.prevTick = pnow;
    const r = pred();
    if (w.samples.length < 400) w.samples.push({ p: Math.round(pnow), run: r.running, stop: r.stop, act: r.act });
    const key = r.running + '|' + r.stop + '|' + r.act + '|' + r.n;
    if (key !== lastKey) {
      lastKey = key;
      if (w.marks.length < 200) w.marks.push({ pnow: Math.round(pnow), running: r.running,
        stop: r.stop, act: r.act, n: r.n, conv: r.conv, statuses: r.statuses });
      if (w.first === null && r.conv) w.first = pnow;
    }
  };
  try {
    window.__w11mo = new MutationObserver(tick);
    window.__w11mo.observe(document.body, { childList: true, subtree: true, attributes: true, characterData: true });
  } catch (e) {}
  window.__w11iv = setInterval(tick, 8);
  tick();
  return { installed: true, pre: window.__w11.pre, installPnow: window.__w11.installPnow };
})()"""

WATCH_READ_JS = r"""(() => { const w = window.__w11; if (!w) return null;
  return { pre: w.pre, first: w.first, evals: w.evals, marks: w.marks, maxGap: w.maxGap,
           maxGapAt: w.maxGapAt, anchor: w.anchor, installPnow: w.installPnow, now: performance.now(),
           samples: w.samples }; })()"""


def _watchdog_exit(max_s):
    time.sleep(max_s)
    try:
        lk = r"D:\eureka_agent\test_reports\f16_live\cdp_run.lock"
        j = json.load(open(lk, encoding="utf-8"))
        if j.get("owner") == "f20_w11_render":
            os.remove(lk)
    except Exception:  # noqa: BLE001
        pass
    os._exit(3)


def lsec_epoch(e):
    d = datetime.datetime.fromtimestamp(e)
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


def parse_frames():
    out = []
    lines = open(DEV, encoding="utf-8", errors="replace").read().splitlines()
    i, n = 0, len(lines)
    while i < n:
        L = lines[i]
        if "F20 terminal frame emitted" in L and L.rstrip().endswith("{"):
            m = TS.search(L)
            blob = [L]
            j, depth = i + 1, L.count("{") - L.count("}")
            while j < n and depth > 0 and j < i + 40:
                blob.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            if m:
                h, mi, s, ms = (int(x) for x in m.groups())
                b = "\n".join(blob)

                def g(k):
                    mm = re.search(k + r"['\"]?\s*:\s*['\"]([^'\"]+)['\"]", b)
                    return mm.group(1) if mm else None

                out.append({"tod": h * 3600 + mi * 60 + s + ms / 1000.0,
                            "child": g("childSessionId"), "kernel": g("childKernelSessionId"),
                            "terminal": g("terminal"), "reason": g("reason")})
            i = j
            continue
        i += 1
    return out


async def ready_gate2(page, stop_ids, our_cherry, deadline_s=60):
    deadline = time.monotonic() + deadline_s
    last = {}
    while time.monotonic() < deadline:
        busy_n = len([i for i in stop_ids if i in wlib.core_busy_ids()])
        try:
            mb = await ev(page, b63.MB_JS, timeout_ms=20000)
        except Exception:  # noqa: BLE001
            mb = {}
        n_blocks = len(b63.our_blocks(mb, our_cherry))
        last = {"busy": busy_n, "blocks": n_blocks, "pause": bool(mb.get("pauseBtn"))}
        if busy_n >= 2 and n_blocks >= 2 and last["pause"]:
            return True, last
        await asyncio.sleep(2)
    return False, last


async def run(REC):
    async with cdp_lock("f20_w11_render", expected_seconds=1200, note="F20 刺探B ⑤ render 分解"):
        if not b63.ports_selfcheck(REC):
            REC["verdict"] = "当前不可判定：端口自检不符"
            return
        REC["i7"] = {"dev_window": ensure_dev_window_visible()}
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            REC["prepare"] = st
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                return
            await wlib.install_trust_probe(page)
            REC["i7"]["process_ok"] = await wlib.i7_process_check(REC)
            if not REC["i7"]["process_ok"]:
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                return

            setup = await b63.setup_round_scenario(page, 1, REC)
            if not setup.get("ok"):
                REC["verdict"] = "当前不可判定：场景 setup 未就绪（子代理未拉起）"
                return
            cherry_id = setup["cherry_id"]
            kernel_sid = setup["kernel_sid"]
            children = setup.get("children") or []
            stop_ids = [c["id"] for c in children]
            REC["task_children"] = [{"id": c["id"]} for c in children]
            our_cherry = await b63.resolve_our_cherry(stop_ids, 75)
            REC["our_cherry_ids"] = sorted(our_cherry)
            if len(our_cherry) < 2:
                REC["verdict"] = f"当前不可判定：cherry 映射不足（{len(our_cherry)}/2）"
                return
            ok, gate = await ready_gate2(page, stop_ids, our_cherry, 60)
            REC["ready_gate"] = gate
            if not ok:
                REC["verdict"] = f"当前不可判定：场景未就绪 {gate}"
                return

            # ---- 装 in-page watcher（点击前）+ pre 必须为 false ----
            watch = await ev(page, WATCH_JS.replace("__OUR__", json.dumps(sorted(our_cherry))),
                             timeout_ms=20000)
            REC["watch_install"] = watch
            if watch.get("pre", {}).get("conv"):
                REC["notes"] = ["点击前 pred.conv=True（基线异常，watch 不可用）"]

            click_pnow = await ev(page, "performance.now()", timeout_ms=10000)
            click_wall = time.time()
            from pw_e2lib import click_rect_of
            click = await click_rect_of(page, b63.FIND_PAUSE_JS_LOCAL)
            REC["click"] = {"result": click, "pnow": click_pnow, "wall": click_wall}
            log(f"[w11] stop clicked pnow={click_pnow:.0f} wall={click_wall:.3f}")

            # ---- Python 采样循环（与 b63k2 同构：sleep 0.08，streak>=2）----
            conv_samples = []
            streak = 0
            window_end = time.monotonic() + 25.0
            while time.monotonic() < window_end:
                dt = round(time.time() - click_wall, 3)
                try:
                    s = await ev(page, b63.MB_JS, timeout_ms=8000)
                    conv, faces = b63.mb_converged(s, our_cherry)
                    conv_samples.append({"dt": dt, "converged": bool(conv),
                                         "running": faces["running"], "stopping": faces["stopping"],
                                         "active": faces["active"], "terminal": faces["terminal"]})
                    streak = streak + 1 if conv else 0
                except Exception as e:  # noqa: BLE001
                    REC.setdefault("notes", []).append(f"sample err {type(e).__name__}")
                if streak >= 2:
                    break
                await asyncio.sleep(0.08)
            t_conv = b63.judge_mb2(conv_samples)
            # 采样周期统计
            dts = [s["dt"] for s in conv_samples]
            gaps = [round(dts[i + 1] - dts[i], 3) for i in range(len(dts) - 1)]
            REC["mb2"] = {"t_conv": t_conv, "n_samples": len(conv_samples),
                          "gaps_s": gaps,
                          "median_gap_s": (sorted(gaps)[len(gaps) // 2] if gaps else None),
                          "max_gap_s": (max(gaps) if gaps else None),
                          "samples_tail": conv_samples[-5:],
                          "first_converged_dt": next((s["dt"] for s in conv_samples if s["converged"]), None)}

            # ---- 读回 watcher ----
            wr = await ev(page, WATCH_READ_JS, timeout_ms=10000)
            REC["watch_read"] = wr

            # ---- 帧解析 + 分解 ----
            frames = parse_frames()
            lo = lsec_epoch(click_wall)
            within = [f for f in frames if our_cherry and f["child"] in our_cherry and lo - 1 <= f["tod"] <= lo + 25]
            REC["c2_frames"] = [{"rel_s": round(f["tod"] - lo, 4), "child": f["child"],
                                 "kernel": f["kernel"], "terminal": f["terminal"]} for f in within]
            decomp = {}
            flip_pnow = (wr or {}).get("first")
            if flip_pnow is not None and t_conv is not None:
                flip_rel = round((flip_pnow - click_pnow) / 1000.0, 4)
                decomp["flip_rel_click_s"] = flip_rel
                decomp["t_conv_py_label_s"] = t_conv
                decomp["probe_label_offset_s"] = round(flip_rel - t_conv, 4)
                decomp["watch_max_tick_gap_s"] = round(((wr or {}).get("maxGap") or 0) / 1000.0, 4)
                # 观测停滞窗（watcher 未采样到的区间端点）
                mg = (wr or {}).get("maxGapAt")
                if mg:
                    decomp["watch_max_gap_window_s"] = [round((mg - (wr.get("maxGap") or 0) - click_pnow) / 1000.0, 3),
                                                        round((mg - click_pnow) / 1000.0, 3)]
                # 状态迁移时间线（rel click）
                marks = (wr or {}).get("marks") or []
                decomp["marks_rel_click"] = [
                    {"rel_s": round((m["pnow"] - click_pnow) / 1000.0, 3), "run": m["running"],
                     "stop": m["stop"], "act": m["act"], "conv": m["conv"]} for m in marks]
                # 各条件首次达成时刻
                def first_where(fn):
                    for m in marks:
                        if fn(m):
                            return round((m["pnow"] - click_pnow) / 1000.0, 3)
                    return None
                decomp["t_running0_s"] = first_where(lambda m: m["running"] == "0")
                decomp["t_badge_cleared_s"] = first_where(lambda m: m["stop"] == 0)
                decomp["t_active0_s"] = first_where(lambda m: m["act"] == 0)
                # C2 帧 → DOM 翻转（产品）：取 t_conv 前最后一帧
                c2 = [f["rel_s"] for f in REC["c2_frames"] if f["rel_s"] <= t_conv + 1.0]
                if c2:
                    frame_rel = max(c2)
                    decomp["c2_last_frame_rel_s"] = frame_rel
                    decomp["product_flip_s"] = round(flip_rel - frame_rel, 4)
                    decomp["seg5_total_s"] = round(t_conv - frame_rel, 4)
                    decomp["seg5_s_by_watcher_s"] = round(flip_rel - frame_rel, 4)
                    if (t_conv - frame_rel) > 0:
                        decomp["product_share_of_labeled_pct"] = round(100.0 * (flip_rel - frame_rel) / (t_conv - frame_rel), 1)
            REC["decomp"] = decomp
            REC["verdict"] = "观测完成"
            log(f"[w11] decomp={json.dumps(decomp, ensure_ascii=False)}")
            # 收尾即清（best-effort）：中断父会话（DUT 子已由点击停止；防残留）
            try:
                code, _ = wlib.http_json("POST", f"{wlib.BRG}/api/session/{kernel_sid}/interrupt", {}, timeout=10)
                REC["cleanup_interrupt_http"] = code
            except Exception as e:  # noqa: BLE001
                REC["cleanup_interrupt_err"] = str(e)[:100]


async def main():
    REC = {"entry": "F20 刺探B ⑤ render 构成分解", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "run_ts": RUN_TS, "i8": [], "notes": []}
    t0 = time.time()
    threading.Thread(target=_watchdog_exit, args=(HARD_EXIT_S,), daemon=True, name="w11-watchdog").start()
    try:
        await asyncio.wait_for(run(REC), timeout=HARD_EXIT_S - 5)
    except asyncio.TimeoutError:
        REC["verdict"] = "中止：单次调用超时（§4.16 v32）"
    except Exception as e:  # noqa: BLE001
        REC["verdict"] = f"异常中止 {type(e).__name__}: {str(e)[:160]}"
    REC["elapsed_s"] = round(time.time() - t0, 1)
    save(f"w11_render_decomp_{RUN_TS}", REC)
    print(json.dumps({"verdict": REC.get("verdict"), "decomp": REC.get("decomp"),
                      "mb2": REC.get("mb2", {}).get("t_conv"),
                      "eval": (REC.get("watch_read") or {}).get("evals")}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
