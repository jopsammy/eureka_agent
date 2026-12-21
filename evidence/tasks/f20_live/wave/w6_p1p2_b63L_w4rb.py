# -*- coding: utf-8 -*-
"""F20 W0 器械校准 + W3/O12-phase1 ⑤ 分解（只读观测；不改产品/桥/他线锚点；不重启栈）。

背景（协同 MD §11.4/§13/§14 + 刺探 B 报告）：
- 探针旧 t_conv 标签（b63k2 采样循环：先记 dt 再 await ev(MB_JS)）系统性偏早 ~0.38s
  （提交期主线程忙 ⇒ CDP eval 被拖后返回）。W0 = 用 in-page watcher（performance.now
  分辨率）改采「点击 → DOM 实际翻转」端到端口径，同轮记录旧标签以展示偏移。
- W3/O12-phase1 = 把 ⑤ 拆 t0~t6；t5 分两锚（块级终态翻转 vs 组级收敛翻转）判定同
  commit / 被受理串行隔开的两 commit；对 subagentTerminal.ts:161-204「逐块 await
  persistFields 串行化」+ onChunk 位序做观测/消融证伪。

t0~t6 观测能力（本会话约束：只读 + 禁重启 + 无 subagentTerminal.ts 产品 toggle）：
- t0 C2 帧 dev stdout 锚：可测（dev 日志解析）。
- t1 onChunk 收帧入口 / t2 handleSubagentTerminal 入口 / t3 dispatch / t4 React 起渲：
  产品 bundle 内部，无插桩点 ⇒ 本会话**当前不可判定**；以 store 订阅者（dispatch 级
  可观测 = t3 代理）与 React commit = DOM 锚（t5）间接界分。
- t5 commit / DOM 锚（块级 + 组级）+ t6 观测回调：可测（MutationObserver + store 订阅）。
- 主线程忙窗：watcher maxGap / longtask / rAF gap：可测。
- 消融（--ablate-ms N）：page 内 IDB 层对 message_blocks 单 store 注入延迟（不触产品源、
  不重启、可恢复）；验证「块间 ~0.2s 是否随 persist 延迟同步增长」以证伪/坐实串行化。

纪律：单次 ≤5min（§4.16 v32）；无 spawn 残留；不新增产品/桥代码；收尾按 PID 精确。
用法: python -X utf8 w6_p1p2_b63L.py [--ablate-ms N]
产物：w6L_{RUN_TS}.json（每轮一份；聚合见 wL_aggregate.py）。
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
HARD_EXIT_S = 280.0

ABLATE_MS = 0
for _i, _a in enumerate(sys.argv[1:]):
    if _a == "--ablate-ms" and _i + 2 <= len(sys.argv) - 1:
        ABLATE_MS = int(sys.argv[_i + 2])
SERIAL = "--serial" in sys.argv[1:]

# ============================================================================
# in-page watcher（W0 校准 + W3 分解核心）：performance.now 分辨率
# 记录：状态迁移时间线 / 块级终态翻转序列（store 订阅）/ 组级收敛翻转 /
#       块级 DOM 锚（data-subagent-stopping 撤场）/ 主线程忙窗（maxGap / longtask / rAF）。
# 判据等价 b63k2.mb_converged（running==0 ∧ stopping 缺 ∧ 块全终态 ∧ n>0）。
# ============================================================================
WATCH_JS = r"""(() => {
  const OUR = __OUR__;
  const CHILD = Array.isArray(OUR) ? OUR : [];
  const TERM = new Set(['success','error','failed','done','cancelled','unknown','succeeded']);
  window.__wL_cfg = { ablate_ms: __ABLATE__ };
  // 清理**全部**历史 watcher（防跨轮订阅者/定时器/MO 泄漏污染 blockTermSeq/storeEv）——观测隔离纪律。
  window.__wL_cleanups = window.__wL_cleanups || [];
  for (const fn of window.__wL_cleanups) { try { fn(); } catch (e) {} }
  window.__wL_cleanups = [];
  function storeBlocks() {
    const st = window.store.getState();
    const out = {};
    for (const [bid, b] of Object.entries(st.messageBlocks.entities || {})) {
      if (b && b.type === 'subagent' && b.childSessionId && CHILD.includes(b.childSessionId)) {
        out[b.childSessionId] = (b.status || '').toLowerCase();
      }
    }
    return out;
  }
  function pred() {
    const g = document.querySelector('[data-gov-block="delegation-group"]');
    const running = g ? g.getAttribute('data-delegation-running') : null;
    const badge = document.querySelector('[data-delegation-stopping]');
    const subStop = document.querySelectorAll('[data-subagent-stopping]').length;
    const sts = storeBlocks();
    let act = 0, n = 0;
    for (const cid of Object.keys(sts)) { const s = sts[cid]; n++; if (!(TERM.has(s) || s === '')) act++; }
    return { conv: (running === '0' && !badge && act === 0 && n > 0),
             running, stop: badge ? 1 : 0, subStop, act, n, sts };
  }
  window.__wLpred = pred;
  const w = { installPnow: performance.now(), anchor: Date.now() - performance.now(),
              pre: pred(), first: null, marks: [], evals: 0, prevTick: null, maxGap: 0,
              maxGapAt: null, last: null, samples: [],
              blockTermSeq: [], blockFirstTerm: {}, storeEv: [],
              running0: null, delegStopClearPnow: null, subStopClearFirst: null,
              firstConvMark: null,
              lt: [], longtaskN: 0, longtaskMax: 0,
              rafGaps: [], lastRaf: null, rafMax: 0,
              recon: {}, ablate: null, cfg: window.__wL_cfg };
  window.__wL = w;
  w.lastSts = storeBlocks();
  // ---- store 订阅者：dispatch 级观测（t3 代理；块级终态翻转序列 + 受理间隔）----
  try {
    w.unsub = window.store.subscribe(() => {
      const t = window.__wL; if (!t) return;
      const pnow = performance.now();
      const sts = storeBlocks();
      const changed = [];
      for (const cid of Object.keys(sts)) {
        const prev = t.lastSts ? t.lastSts[cid] : undefined;
        if (prev !== sts[cid]) changed.push({ cid, from: prev === undefined ? null : prev, to: sts[cid] });
      }
      t.lastSts = sts;
      if (changed.length) {
        const ev0 = { pnow: Math.round(pnow), changed };
        if (t.storeEv.length < 300) t.storeEv.push(ev0);
        for (const c of changed) {
          if (TERM.has(c.to) && !(c.cid in t.blockFirstTerm)) {
            t.blockFirstTerm[c.cid] = pnow;
            if (t.blockTermSeq.length < 100) t.blockTermSeq.push({ child: c.cid, pnow: Math.round(pnow), from: c.from, to: c.to });
          }
        }
      }
    });
    window.__wL_cleanups.push(() => { try { w.unsub && w.unsub(); } catch (e) {} });
  } catch (e) {}
  // ---- 主线程 longtask ----
  try {
    w.ltObs = new PerformanceObserver((list) => {
      const t = window.__wL; if (!t) return;
      for (const e of list.getEntries()) {
        t.longtaskN++; t.longtaskMax = Math.max(t.longtaskMax, e.duration);
        if (t.lt.length < 60) t.lt.push({ start: Math.round(e.startTime), dur: Math.round(e.duration) });
      }
    });
    w.ltObs.observe({ entryTypes: ['longtask'] });
    window.__wL_cleanups.push(() => { try { w.ltObs.disconnect(); } catch (e) {} });
  } catch (e) {}
  let lastKey = null;
  function tick() {
    const t = window.__wL; if (!t) return;
    const pnow = performance.now(); t.evals++;
    if (t.prevTick !== null) { const g = pnow - t.prevTick; if (g > t.maxGap) { t.maxGap = g; t.maxGapAt = pnow; } }
    t.prevTick = pnow;
    const r = pred();
    if (t.samples.length < 500) t.samples.push({ p: Math.round(pnow), run: r.running, stop: r.stop, sub: r.subStop, act: r.act });
    const key = r.running + '|' + r.stop + '|' + r.subStop + '|' + r.act + '|' + r.n;
    if (key !== lastKey) {
      lastKey = key;
      if (t.marks.length < 250) t.marks.push({ pnow: Math.round(pnow), running: r.running, stop: r.stop,
        subStop: r.subStop, act: r.act, n: r.n, conv: r.conv, sts: r.sts });
      if (t.first === null && r.conv) { t.first = pnow; t.firstConvMark = { pnow: Math.round(pnow) }; }
    }
    if (t.running0 === null && r.running === '0') t.running0 = pnow;
    if (t.delegStopClearPnow === null && r.stop === 0) t.delegStopClearPnow = pnow;
    if (t.subStopClearFirst === null && r.subStop === 0) t.subStopClearFirst = pnow;
  }
  try {
    w.mo = new MutationObserver(tick);
    w.mo.observe(document.body, { childList: true, subtree: true, attributes: true, characterData: true });
    window.__wL_cleanups.push(() => { try { w.mo.disconnect(); } catch (e) {} });
  } catch (e) {}
  w.iv = setInterval(tick, 8);
  window.__wL_cleanups.push(() => { try { clearInterval(w.iv); } catch (e) {} });
  const raf = (tsArg) => {
    const t = window.__wL; if (!t) return;
    if (t.lastRaf !== null) { const g = tsArg - t.lastRaf; if (g > t.rafMax) t.rafMax = g; if (t.rafGaps.length < 300) t.rafGaps.push(Math.round(g)); }
    t.lastRaf = tsArg;
    t.rafId = requestAnimationFrame(raf);
  };
  try { w.rafId = requestAnimationFrame(raf); } catch (e) {}
  window.__wL_cleanups.push(() => { try { cancelAnimationFrame(w.rafId); } catch (e) {} });
  tick();
  return { installed: true, pre: w.pre, installPnow: w.installPnow, ablate_ms: w.cfg.ablate_ms };
})()"""

WATCH_READ_JS = r"""(() => { const w = window.__wL; if (!w) return null;
  return { pre: w.pre, first: w.first, firstConvMark: w.firstConvMark, evals: w.evals,
           marks: w.marks, maxGap: w.maxGap, maxGapAt: w.maxGapAt, anchor: w.anchor,
           installPnow: w.installPnow, now: performance.now(),
           blockTermSeq: w.blockTermSeq, blockFirstTerm: w.blockFirstTerm, storeEv: w.storeEv,
           running0: w.running0, delegStopClearPnow: w.delegStopClearPnow,
           subStopClearFirst: w.subStopClearFirst,
           lt: w.lt, longtaskN: w.longtaskN, longtaskMax: w.longtaskMax,
           rafMax: w.rafMax, ablate: w.ablate, recon: w.recon, cfg: w.cfg,
           samples: w.samples }; })()"""

# 消融：page 内对 message_blocks 单 store 的 IDB 写/读注入延迟（不触产品源、不重启、可恢复）。
ABLATE_INSTALL_JS = r"""(() => {
  const D = __D__; if (!D) return { installed: false, reason: 'delay=0' };
  if (window.__wL_ablate) return { already: true, calls: window.__wL_ablate.calls };
  const st = { installed: true, delay_ms: D, calls: 0, orig: {}, targets: [] };
  window.__wL_ablate = st;
  const wrap = (req) => {
    if (!req || typeof req !== 'object') return;
    try {
      let _ok = null;
      Object.defineProperty(req, 'onsuccess', {
        configurable: true,
        get() { return _ok; },
        set(fn) {
          if (typeof fn === 'function') {
            _ok = function (ev) { st.calls++; setTimeout(() => { try { fn.call(this, ev); } catch (e) {} }, D); };
          } else { _ok = fn; }
        }
      });
    } catch (e) {}
    // Dexie 经 addEventListener('success') 挂载——同法延迟。
    try {
      const origAdd = req.addEventListener.bind(req);
      req.addEventListener = function (type, fn, opts) {
        if (type === 'success' && typeof fn === 'function') {
          return origAdd(type, function (ev) { st.calls++; setTimeout(() => { try { fn.call(this, ev); } catch (e) {} }, D); }, opts);
        }
        return origAdd(type, fn, opts);
      };
      const origRem = req.removeEventListener.bind(req);
      req.removeEventListener = function (type, fn, opts) { return origRem(type, fn, opts); };
    } catch (e) {}
  };
  for (const m of ['put', 'add']) {
    const orig = IDBObjectStore.prototype[m];
    if (typeof orig !== 'function') continue;
    st.orig[m] = orig;
    IDBObjectStore.prototype[m] = function (...a) {
      const req = orig.apply(this, a);
      try { if (this && this.name === 'message_blocks') { st.targets.push(m); wrap(req); } } catch (e) {}
      return req;
    };
  }
  return { installed: true, delay_ms: D, methods: Object.keys(st.orig) };
})()"""

ABLATE_READ_JS = r"""(() => { const s = window.__wL_ablate; if (!s) return null;
  return { installed: s.installed, delay_ms: s.delay_ms, calls: s.calls, targetsN: s.targets.length }; })()"""

ABLATE_UNINSTALL_JS = r"""(() => { const s = window.__wL_ablate;
  if (!s || !s.orig) return { uninstalled: false };
  for (const m of Object.keys(s.orig)) { try { IDBObjectStore.prototype[m] = s.orig[m]; } catch (e) {} }
  const calls = s.calls; window.__wL_ablate = null;
  return { uninstalled: true, calls }; })()"""


def _watchdog_exit(max_s):
    time.sleep(max_s)
    try:
        lk = r"D:\eureka_agent\test_reports\f16_live\cdp_run.lock"
        j = json.load(open(lk, encoding="utf-8"))
        if j.get("owner") == "f20_wL_calib":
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


def _round_stats(decomp, wr, conv_samples, t_conv, our_cherry):
    """从 watcher + 采样计算 W0/W3 派生量（按当轮 our_cherry 过滤，防历史 watcher 污染）。"""
    our = set(our_cherry or [])
    d = dict(decomp)
    # t5 两锚：块级终态翻转（首块）/ 组级收敛翻转（running→0 且 stopping 撤场且块全终态）
    bseq = [x for x in ((wr or {}).get("blockTermSeq") or []) if x.get("child") in our]
    bseq = sorted(bseq, key=lambda x: x["pnow"])
    d["block_term_seq_rel"] = [{"child": x["child"][-8:], "rel_s": round((x["pnow"] - decomp["_click_pnow"]) / 1000.0, 4),
                                "to": x["to"]} for x in bseq]
    if bseq:
        d["t5_block_first_rel_s"] = round((bseq[0]["pnow"] - decomp["_click_pnow"]) / 1000.0, 4)
        d["t5_block_last_rel_s"] = round((bseq[-1]["pnow"] - decomp["_click_pnow"]) / 1000.0, 4)
        d["block_interval_s"] = round((bseq[-1]["pnow"] - bseq[0]["pnow"]) / 1000.0, 4)
        d["n_block_term_flips"] = len(bseq)
    if wr and wr.get("first") is not None:
        d["t5_group_conv_rel_s"] = round((wr["first"] - decomp["_click_pnow"]) / 1000.0, 4)
        if bseq:
            d["anchor_gap_group_minus_block_s"] = round(
                (wr["first"] - bseq[-1]["pnow"]) / 1000.0, 4)
    # 组级子锚（running→0 / delegation-stopping 撤场 / subagent-stopping 撤场）
    for k, sk in (("running0", "t_group_running0_rel_s"), ("delegStopClearPnow", "t_group_delegstop_clear_rel_s"),
                  ("subStopClearFirst", "t_block_substop_clear_rel_s")):
        v = (wr or {}).get(k)
        if v is not None:
            d[sk] = round((v - decomp["_click_pnow"]) / 1000.0, 4)
    # 主线程忙窗
    if wr:
        d["longtask_n"] = wr.get("longtaskN")
        d["longtask_max_ms"] = round(wr.get("longtaskMax") or 0, 1)
        d["raf_max_gap_ms"] = wr.get("rafMax")
        d["storeev_n"] = len(wr.get("storeEv") or [])
    return d


async def run(REC):
    async with cdp_lock("f20_wL_calib", expected_seconds=1200,
                        note="F20 W0 校准 + W3 ⑤ 分解"):
        if not b63.ports_selfcheck(REC):
            REC["verdict"] = "当前不可判定：端口自检不符"
            return
        REC["i7"] = {"dev_window": ensure_dev_window_visible()}
        async with pw_connect() as w:
            page = w.page
            # ---- 观测隔离：起始整页 reload（清除历史 watcher 僵尸订阅者/定时器；非重启栈）----
            try:
                t0_before = await ev(page, "performance.timeOrigin", timeout_ms=10000)
                await page.reload(timeout=60000, wait_until="domcontentloaded")
                await asyncio.sleep(6)
                t0_after = await ev(page, "performance.timeOrigin", timeout_ms=10000)
                REC["reload"] = {"timeOrigin_changed": bool(t0_before != t0_after)}
                await wlib.install_trust_probe(page)
            except Exception as e:  # noqa: BLE001
                REC["reload"] = {"err": str(e)[:160]}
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
            REC["scenario_children_n"] = len(our_cherry)

            # ---- 装 in-page watcher（点击前）+ pre 必须为 false ----
            watch = await ev(page, WATCH_JS.replace("__OUR__", json.dumps(sorted(our_cherry)))
                             .replace("__ABLATE__", str(ABLATE_MS)), timeout_ms=20000)
            REC["watch_install"] = watch
            if watch.get("pre", {}).get("conv"):
                REC.setdefault("notes", []).append("点击前 pred.conv=True（基线异常，watch 不可用）")

            ablate = None
            if ABLATE_MS:
                ablate = await ev(page, ABLATE_INSTALL_JS.replace("__D__", str(ABLATE_MS)), timeout_ms=20000)
                REC["ablate_install"] = ablate
                if not ablate.get("installed"):
                    REC.setdefault("notes", []).append(f"消融未装：{ablate}")

            if SERIAL:
                REC["w3_serial_inject"] = await ev(page, "(() => { globalThis.__f20_term_serial = true; return { serial: true }; })()", timeout_ms=10000)
            click_pnow = await ev(page, "performance.now()", timeout_ms=10000)
            click_wall = time.time()
            from pw_e2lib import click_rect_of
            click = await click_rect_of(page, b63.FIND_PAUSE_JS_LOCAL)
            REC["click"] = {"result": click, "pnow": click_pnow, "wall": click_wall}
            log(f"[wL] stop clicked pnow={click_pnow:.0f} wall={click_wall:.3f} ablate={ABLATE_MS}")

            # ---- Python 采样循环（与 b63k2 同构：旧标签 t_conv 口径）----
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
            dts = [s["dt"] for s in conv_samples]
            gaps = [round(dts[i + 1] - dts[i], 3) for i in range(len(dts) - 1)]
            REC["old_label"] = {"t_conv": t_conv, "n_samples": len(conv_samples),
                                "gaps_s": gaps,
                                "median_gap_s": (sorted(gaps)[len(gaps) // 2] if gaps else None),
                                "max_gap_s": (max(gaps) if gaps else None),
                                "first_converged_dt": next((s["dt"] for s in conv_samples if s["converged"]), None)}

            # ---- 读回 watcher ----
            wr = await ev(page, WATCH_READ_JS, timeout_ms=10000)
            REC["watch_read"] = {k: v for k, v in (wr or {}).items() if k != "samples"}
            if wr and wr.get("samples"):
                REC["watch_samples"] = wr["samples"]

            # ---- 帧解析 + 分解 ----
            frames = parse_frames()
            lo = lsec_epoch(click_wall)
            within = [f for f in frames if our_cherry and f["child"] in our_cherry and lo - 1 <= f["tod"] <= lo + 25]
            REC["c2_frames"] = [{"rel_s": round(f["tod"] - lo, 4), "child": f["child"][-8:],
                                 "terminal": f["terminal"]} for f in within]

            decomp = {"_click_pnow": click_pnow}
            flip_pnow = (wr or {}).get("first")
            if flip_pnow is not None and t_conv is not None:
                flip_rel = round((flip_pnow - click_pnow) / 1000.0, 4)
                decomp["calibrated_t_conv_s"] = flip_rel          # W0 校准口径：点击→DOM 实际翻转
                decomp["old_label_t_conv_s"] = t_conv
                decomp["probe_label_offset_s"] = round(flip_rel - t_conv, 4)  # 旧标签偏早量（正=偏早）
                decomp["watch_max_tick_gap_s"] = round(((wr or {}).get("maxGap") or 0) / 1000.0, 4)
                c2 = [f["rel_s"] for f in REC["c2_frames"] if f["rel_s"] <= flip_rel + 1.0]
                if c2:
                    frame_rel = max(c2)
                    decomp["t0_c2_last_frame_rel_s"] = frame_rel
                    decomp["product_flip_from_c2_s"] = round(flip_rel - frame_rel, 4)  # ⑤ 产品段（C2→DOM）
                marks = (wr or {}).get("marks") or []
                decomp["marks_rel_click"] = [
                    {"rel_s": round((m["pnow"] - click_pnow) / 1000.0, 3), "run": m["running"],
                     "stop": m["stop"], "sub": m["subStop"], "act": m["act"], "conv": m["conv"]} for m in marks]

            # ---- W3 派生（两锚 / 块间 / 忙窗）----
            REC["decomp"] = _round_stats(decomp, wr, conv_samples, t_conv, our_cherry)
            if ablate is not None:
                REC["ablate_read"] = await ev(page, ABLATE_READ_JS, timeout_ms=10000)
                REC["ablate_uninstall"] = await ev(page, ABLATE_UNINSTALL_JS, timeout_ms=10000)

            # ---- 器械自检（观测动作发生性）----
            sc = {
                "watcher_evals_gt0": bool((wr or {}).get("evals", 0) > 0),
                "pre_conv_false": not bool((watch.get("pre") or {}).get("conv")),
                "has_conv_mark": any(m.get("conv") for m in ((wr or {}).get("marks") or [])),
                "c2_frames_eq_children": (len(REC["c2_frames"]) == len(our_cherry)),
                "click_hit": bool((click or {}).get("hit")),
                "click_found": bool((click or {}).get("found")),
            }
            sc["all_ok"] = all(sc.values())
            REC["selfcheck"] = sc
            REC["verdict"] = "观测完成" if sc["all_ok"] else "观测完成（自检项有缺，逐条登记）"
            log(f"[wL] decomp={json.dumps(REC['decomp'], ensure_ascii=False)}")
            log(f"[wL] selfcheck={sc}")

            # 收尾即清（best-effort）：中断父会话
            try:
                code, _ = wlib.http_json("POST", f"{wlib.BRG}/api/session/{kernel_sid}/interrupt", {}, timeout=10)
                REC["cleanup_interrupt_http"] = code
            except Exception as e:  # noqa: BLE001
                REC["cleanup_interrupt_err"] = str(e)[:100]


async def main():
    REC = {"entry": "F20 W4 回退态对照(W1/W2 off + W3 serial)", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "run_ts": RUN_TS, "ablate_ms": ABLATE_MS, "i8": [], "notes": []}
    t0 = time.time()
    threading.Thread(target=_watchdog_exit, args=(HARD_EXIT_S,), daemon=True, name="wL-watchdog").start()
    try:
        await asyncio.wait_for(run(REC), timeout=HARD_EXIT_S - 5)
    except asyncio.TimeoutError:
        REC["verdict"] = "中止：单次调用超时（§4.16 v32）"
    except Exception as e:  # noqa: BLE001
        REC["verdict"] = f"异常中止 {type(e).__name__}: {str(e)[:160]}"
    REC["elapsed_s"] = round(time.time() - t0, 1)
    save(f"w6Lrb_{RUN_TS}", REC)
    d = REC.get("decomp") or {}
    print(json.dumps({"verdict": REC.get("verdict"),
                      "calibrated_t_conv": d.get("calibrated_t_conv_s"),
                      "old_label": d.get("old_label_t_conv_s"),
                      "offset": d.get("probe_label_offset_s"),
                      "block_interval": d.get("block_interval_s"),
                      "two_anchor_gap": d.get("anchor_gap_group_minus_block_s"),
                      "selfcheck": REC.get("selfcheck")}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
