"""F16 E3 SubTask 3.3/3.4-I7：「是否上屏 / 何时上屏」可判口径（与 E1 送显帧轴自洽）。

用法：python e3_onscreen_criterion.py [--dur 9] [--tag green] [--no-observers]
产出：e3_onscreen_<tag>.json —— marker t0 ↔ paint 证据 ↔ 送显帧时刻对照 + 口径判定 + I7 自检。

口径（v1，供 E4/E5 复用）：
  t0       = marker DOM 注入时刻（performance.now，注入即「发起更新」）
  t_paint  = PerformanceElementTiming.renderTime（elementtiming 属性元素；绘制完成证据，
             observer-only，摘除注册即不可得 ⇒ I8 消融承重点）
  上屏时刻 = E1 送显帧轴（Display::DrawAndSwap，trace ts）上**首个 ≥ t_paint 的帧**，
             经 blink.user_timing Mark 事件把 trace ts 换算进 performance.now 域。
  「发起 ≠ 上屏」区分证据 = (t0, t_paint) 区间内仍出现的送显帧——更新已发起但那些帧不含本 marker。

时钟桥：performance.mark('e3mkX_mark') 同刻产生 ①页内 mark.startTime（pnow 域）②trace
  blink.user_timing 事件（trace ts 域）⇒ offset = trace_ms − pnow_ms，A/B 两桥互验。

复用：e1_cdp_lib（连接/动画驱动）+ e1_tracing_frames（extract_frames/pick_presented_frames，
  CATEGORIES 仅在本进程追加 blink.user_timing，不改 E1 文件）+ e3_render_probes.REGISTER_JS。
"""
import argparse
import asyncio
import json
import time

from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS, connect_page, log
from e1_tracing_frames import CATEGORIES, extract_frames, pick_presented_frames
from e3_lock import acquire, release
from e3_render_probes import REGISTER_JS, DUMP_JS

E3_CATEGORIES = CATEGORIES + ",blink.user_timing"

INJECT_A_JS = r"""(() => {
  const t0 = performance.now();
  performance.mark('e3mkA_mark');
  const d = document.createElement('div');
  d.id = '__e3mkA';
  d.setAttribute('elementtiming', 'e3mkA');
  d.style.cssText = 'position:fixed;left:15vw;top:12vh;width:60vw;height:36vh;font-size:44px;line-height:1.5;color:#0a2a5e;background:rgba(220,235,255,0.93);z-index:2147483647;pointer-events:none;padding:24px;';
  d.textContent = 'E3 marker A: onscreen criterion probe (unblocked injection). t0=' + t0.toFixed(1);
  document.body.appendChild(d);
  const m = performance.getEntriesByName('e3mkA_mark')[0];
  return { t0: t0, markStart: m ? m.startTime : null };
})()"""

INJECT_B_TEMPLATE = r"""(() => {
  const BLOCK = __BLOCKMS__;
  const t0 = performance.now();
  performance.mark('e3mkB_mark');
  const d = document.createElement('div');
  d.id = '__e3mkB';
  d.setAttribute('elementtiming', 'e3mkB');
  d.style.cssText = 'position:fixed;left:20vw;top:58vh;width:50vw;height:22vh;font-size:30px;line-height:1.4;color:#5e0a0a;background:rgba(255,230,230,0.93);z-index:2147483647;pointer-events:none;padding:16px;';
  d.textContent = 'E3 marker B: injected then main thread blocked ' + BLOCK + 'ms. t0=' + t0.toFixed(1);
  document.body.appendChild(d);
  while (performance.now() - t0 < BLOCK) {}
  const m = performance.getEntriesByName('e3mkB_mark')[0];
  return { t0: t0, markStart: m ? m.startTime : null, blockEnd: performance.now() };
})()"""

READ_MARKS_JS = r"""(() => performance.getEntriesByType('mark')
  .filter(e => e.name.startsWith('e3mk')).map(e => ({ name: e.name, startTime: e.startTime })))()"""

CLEANUP_JS = r"""(() => { ['__e3mkA','__e3mkB'].forEach(i => { const d = document.getElementById(i); if (d) d.remove(); }); return { cleaned: true }; })()"""


async def e3_capture(dur=9.0, use_observers=True, inject_at=3.0, block_ms=600):
    """一次同窗运行：observer 注册（可消融）+ E1 式 tracing 抓帧 + A/B marker 注入。
    nonce：marker 标识符逐轮唯一——页内 observer/缓冲跨轮存活，重名会取到陈旧条目。"""
    nonce = f"{int(time.time() * 1000) % 10**8}"
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        if not use_observers:
            await cdp.eval_js("(() => { window.__e3log = null; return { ablated: true }; })()")
        reg = await cdp.eval_js(REGISTER_JS) if use_observers else {"skipped": True}
        log(f"observers: {reg if not use_observers else reg.get('supported')}")
        anim = await cdp.eval_js(ANIM_START_JS)
        log(f"anim driver: {anim}")

        collected = []
        q = cdp.listen("Tracing.dataCollected")
        await cdp.send("Tracing.start", {
            "categories": E3_CATEGORIES, "transferMode": "ReportEvents",
            "options": "sampling-frequency=10000"}, timeout=15)
        log(f"Tracing.start ok (categories={E3_CATEGORIES})")
        collector = asyncio.ensure_future(_collect(q, collected))

        t0 = time.monotonic()
        while time.monotonic() - t0 < inject_at:
            await asyncio.sleep(1.0)
            log(f"pre-inject... elapsed={time.monotonic() - t0:.1f}s")
        mA = await cdp.eval_js(INJECT_A_JS.replace("e3mkA", f"e3mkA_{nonce}"))
        log(f"marker A injected: t0={mA['t0']:.1f}")
        await asyncio.sleep(1.0)
        mB = await cdp.eval_js(
            INJECT_B_TEMPLATE.replace("__BLOCKMS__", str(int(block_ms))).replace("e3mkB", f"e3mkB_{nonce}"),
            timeout=block_ms / 1000 + 15)
        log(f"marker B injected+blocked: t0={mB['t0']:.1f} blockEnd={mB['blockEnd']:.1f} "
            f"(block={mB['blockEnd'] - mB['t0']:.1f}ms)")

        while time.monotonic() - t0 < dur:
            await asyncio.sleep(1.0)
            log(f"post-inject... elapsed={time.monotonic() - t0:.1f}s")
        await asyncio.sleep(0.5)  # LoAF/element 条目冲刷

        obs = json.loads(await cdp.eval_js(DUMP_JS)) if use_observers else None
        marks = await cdp.eval_js(READ_MARKS_JS)
        anim_stat = await cdp.eval_js(ANIM_STOP_JS)
        await cdp.eval_js(CLEANUP_JS.replace("e3mkA", f"e3mkA_{nonce}").replace("e3mkB", f"e3mkB_{nonce}"))
        log(f"anim stop: rafCount={anim_stat.get('rafCount')}")

        qc = cdp.listen("Tracing.tracingComplete")
        await cdp.send("Tracing.end", timeout=15)
        log("Tracing.end sent; waiting tracingComplete...")
        try:
            tracing_complete = await cdp.wait_event(qc, timeout=40, heartbeat_msg="waiting tracingComplete")
        finally:
            cdp.unlisten("Tracing.tracingComplete", qc)
        collector.cancel()
        try:
            await collector
        except asyncio.CancelledError:
            pass
        cdp.unlisten("Tracing.dataCollected", q)
        while not q.empty():
            collected.extend(q.get_nowait().get("value", []))
        log(f"tracingComplete: dataLoss={tracing_complete.get('dataLossOccurred')} events={len(collected)}")

        buckets, cat_dist = extract_frames(collected)
        user_timing = [{"name": ev.get("name"), "ts_ms": round(ev.get("ts", 0) / 1000.0, 3),
                        "ph": ev.get("ph"), "cat": ev.get("cat")}
                       for ev in collected if "user_timing" in (ev.get("cat") or "")]
        return {
            "meta": {"dur_s": dur, "use_observers": use_observers, "block_ms": block_ms,
                     "nonce": nonce,
                     "categories": E3_CATEGORIES, "anim_info": anim,
                     "tracing_complete": tracing_complete, "total_trace_events": len(collected),
                     "observer_supported": reg.get("supported") if use_observers else None},
            "cat_dist": cat_dist,
            "frames_by_type": {k: v for k, v in buckets.items() if v},
            "user_timing_events": user_timing,
            "page_marks": marks,
            "markers": {"A": mA, "B": mB},
            "observers": obs,
            "raf": anim_stat,
        }


async def _collect(q, sink):
    while True:
        params = await q.get()
        sink.extend(params.get("value", []))


def compute_criterion(capture):
    """口径实现：marker → 上屏时刻判定。三值：ok / indeterminate_<reason>。"""
    nonce = capture["meta"].get("nonce", "")
    tagA, tagB = f"e3mkA_{nonce}", f"e3mkB_{nonce}"
    presented = pick_presented_frames(capture)
    seq_trace = presented["sequence_ts_ms"]
    marks_trace = {e["name"]: e["ts_ms"] for e in capture["user_timing_events"]
                   if e["name"] in (f"{tagA}_mark", f"{tagB}_mark")}
    marks_page = {m["name"]: m["startTime"] for m in capture["page_marks"]}
    obs = capture.get("observers") or {}
    element_entries = obs.get("element", [])
    loaf_entries = obs.get("loaf", [])
    out = {"presented": {k: presented[k] for k in ("source_event", "count", "fps_effective", "gap_ms_median")},
           "markers": {}}
    for key, tag in (("A", tagA), ("B", tagB)):
        mk = f"{tag}_mark"
        rec = {"t0": capture["markers"][key]["t0"]}
        if key == "B":
            rec["block_end"] = capture["markers"][key]["blockEnd"]
        if mk not in marks_trace or mk not in marks_page:
            rec.update(status="indeterminate_missing_mark_bridge", bridge_trace=mk in marks_trace,
                       bridge_page=mk in marks_page)
            out["markers"][key] = rec
            continue
        offset = marks_trace[mk] - marks_page[mk]
        rec["offset_ms"] = round(offset, 3)
        et = [e for e in element_entries
              if e.get("identifier") == tag and (e.get("renderTime") or e.get("startTime") or 0) >= rec["t0"] - 1]
        if not et:
            rec.update(status="indeterminate_no_paint_evidence",
                       note="element-timing 条目缺席（observer 未注册或元素未上屏）")
            out["markers"][key] = rec
            continue
        t_paint = et[0].get("renderTime") or et[0].get("startTime")
        rec["t_paint"] = t_paint
        rec["paint_evidence"] = et[0]
        frames_pnow = sorted(round(ts - offset, 3) for ts in seq_trace)
        rec["frames_initiated_not_painted"] = [p for p in frames_pnow if rec["t0"] <= p < t_paint]
        cand = [p for p in frames_pnow if p >= t_paint]
        if not cand:
            rec.update(status="indeterminate_no_frame_after_paint")
            out["markers"][key] = rec
            continue
        onscreen = cand[0]
        rec.update(status="ok", onscreen_pnow=onscreen,
                   latency_ms=round(onscreen - rec["t0"], 3),
                   paint_delay_ms=round(t_paint - rec["t0"], 3),
                   frames_after_paint_before_onscreen=max(0, frames_pnow.index(onscreen) - sum(1 for p in frames_pnow if p < t_paint)))
        loaf_cover = [l for l in loaf_entries if l["startTime"] <= rec["t0"] <= l["startTime"] + l["duration"]
                      or (key == "B" and l["startTime"] <= rec.get("block_end", 0) <= l["startTime"] + l["duration"])]
        rec["loaf_covering"] = loaf_cover
        out["markers"][key] = rec
    offsets = [out["markers"][k]["offset_ms"] for k in ("A", "B") if "offset_ms" in out["markers"][k]]
    out["clock_bridge"] = {"offsets": offsets,
                           "consistent": len(offsets) == 2 and abs(offsets[0] - offsets[1]) < 20}
    return out


def i7_selfcheck(capture, criterion):
    """I7 器械自检：观测动作确实发生。observer 条目计数>0 + 与送显帧计数交叉非空。"""
    obs = capture.get("observers") or {}
    presented_n = criterion["presented"]["count"]
    bridge_ok = criterion["clock_bridge"]["consistent"]
    counts = {k: len(obs.get(k, [])) for k in ("paint", "lcp", "element", "loaf")} if capture["meta"]["use_observers"] else None
    marker_et = sum(1 for e in (obs.get("element", []) if obs else []) if (e.get("identifier") or "").startswith("e3mk"))
    checks = {
        "presented_frames>0": presented_n > 0,
        "trace_events>0": capture["meta"]["total_trace_events"] > 0,
        "raf_count>0": (capture.get("raf") or {}).get("rafCount", 0) > 0,
        "clock_bridge_consistent": bridge_ok,
    }
    if capture["meta"]["use_observers"]:
        checks.update({
            "observer_entries>0": sum(counts.values()) > 0,
            "marker_element_entries>0": marker_et > 0,
            "cross_non_empty": presented_n > 0 and marker_et > 0 and bridge_ok,
        })
    return {"checks": checks, "pass": all(checks.values()),
            "numbers": {"presented": presented_n, "observer_counts": counts,
                        "marker_element_entries": marker_et,
                        "raf": (capture.get("raf") or {}).get("rafCount")}}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=9.0)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--no-observers", action="store_true", help="I8 消融态：不注册任何 observer")
    args = ap.parse_args()
    tag = args.tag or time.strftime("%Y%m%d_%H%M%S")

    if not acquire(f"e3_onscreen({tag})", args.dur + 90, log=log):
        raise SystemExit("lock acquire timeout")
    try:
        t0 = time.monotonic()
        capture = await e3_capture(dur=args.dur, use_observers=not args.no_observers)
        criterion = compute_criterion(capture)
        i7 = i7_selfcheck(capture, criterion)
        out = {"meta": dict(capture["meta"], wall_s=round(time.monotonic() - t0, 2),
                            ts=time.strftime("%Y-%m-%d %H:%M:%S"), tag=tag),
               "criterion": criterion, "i7_selfcheck": i7,
               "markers": capture["markers"], "page_marks": capture["page_marks"],
               "user_timing_events": capture["user_timing_events"],
               "observer_counts": i7["numbers"]["observer_counts"],
               "frame_event_counts": {k: len(v) for k, v in capture["frames_by_type"].items()},
               "cat_dist_top": dict(sorted(capture["cat_dist"].items(), key=lambda kv: -kv[1])[:12]),
               "presented_frames_full": pick_presented_frames(capture)}
        path = f"e3_onscreen_{tag}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        log(f"written {path}")
        log(f"criterion: A={criterion['markers']['A'].get('status')} B={criterion['markers']['B'].get('status')} "
            f"i7={i7['pass']}")
        return out
    finally:
        release(log=log)


if __name__ == "__main__":
    asyncio.run(main())
