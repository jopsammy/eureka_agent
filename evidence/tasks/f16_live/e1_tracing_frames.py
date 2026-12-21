"""F16 E1 主径探针：CDP Tracing 抓送显帧序列（SubTask 1.1 + I7 自检证据）。

用法：python e1_tracing_frames.py [--dur 4] [--out e1_frames_<ts>.json] [--no-anim]
产出：e1_frames_*.json —— meta / 候选事件计数 / 送显帧序列（ts 有序，单位 ms）/ rAF 交叉计数 / I7 自检。
纪律：每步 deadline（B-1）、心跳（B-2）、超时显式失败不冒充空（B-4）。
"""
import argparse
import asyncio
import json
import time

from e1_cdp_lib import (ANIM_START_JS, ANIM_STOP_JS, FRAME_EVENT_CANDIDATES,
                        CDP, connect_page, log)

CATEGORIES = "devtools.timeline,cc,viz,gpu,disabled-by-default-cc.debug"


def extract_frames(events):
    """从 trace 事件流提取送显帧候选序列（ts 单位 us → ms）。"""
    buckets = {name: [] for name in FRAME_EVENT_CANDIDATES}
    cat_dist = {}
    for ev in events:
        name = ev.get("name", "")
        cat_dist[ev.get("cat", "?")] = cat_dist.get(ev.get("cat", "?"), 0) + 1
        if name in buckets:
            buckets[name].append({
                "ts_ms": round(ev.get("ts", 0) / 1000.0, 3),
                "ph": ev.get("ph"), "pid": ev.get("pid"), "tid": ev.get("tid"),
                "dur_ms": round(ev.get("dur", 0) / 1000.0, 3) if ev.get("dur") else None,
                "args_keys": sorted((ev.get("args") or {}).keys())[:8],
            })
    for v in buckets.values():
        v.sort(key=lambda e: e["ts_ms"])
    return buckets, cat_dist


async def run_capture(dur=4.0, do_anim=True, use_tracing=True, heartbeat_every=1.0):
    """一次抓帧运行。返回 dict（含 I7 自检原始计数）。use_tracing=False 即 I8 消融态。"""
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})  # §二陷阱：失焦 rAF 节流

        anim_info = None
        if do_anim:
            anim_info = await cdp.eval_js(ANIM_START_JS)
            log(f"anim driver: {anim_info}")

        collected = []
        q = None
        if use_tracing:
            q = cdp.listen("Tracing.dataCollected")
            await cdp.send("Tracing.start", {
                "categories": CATEGORIES,
                "transferMode": "ReportEvents",
                "options": "sampling-frequency=10000",
            }, timeout=15)
            log(f"Tracing.start ok (categories={CATEGORIES})")
            collector = asyncio.ensure_future(_collect(q, collected))
        else:
            log("ablation mode: Tracing NOT started")

        t0 = time.monotonic()
        while time.monotonic() - t0 < dur:
            await asyncio.sleep(heartbeat_every)
            log(f"capturing... elapsed={time.monotonic() - t0:.1f}s trace_events={len(collected)}")

        anim_stat = await cdp.eval_js(ANIM_STOP_JS) if do_anim else None
        log(f"anim stop: rafCount={anim_stat and anim_stat.get('rafCount')} "
            f"durMs={anim_stat and round(anim_stat.get('durMs', 0), 1)}")

        tracing_complete = None
        if use_tracing:
            qc = cdp.listen("Tracing.tracingComplete")
            await cdp.send("Tracing.end", timeout=15)
            log("Tracing.end sent; waiting tracingComplete...")
            try:
                tracing_complete = await cdp.wait_event(qc, timeout=30,
                                                        heartbeat_msg="waiting tracingComplete")
            finally:
                cdp.unlisten("Tracing.tracingComplete", qc)
            collector.cancel()
            try:
                await collector
            except asyncio.CancelledError:
                pass
            cdp.unlisten("Tracing.dataCollected", q)
            # drain 残留
            while not q.empty():
                collected.extend(q.get_nowait().get("value", []))
            log(f"tracingComplete: dataLossOccurred={tracing_complete.get('dataLossOccurred')} "
                f"collected_events={len(collected)}")

        buckets, cat_dist = extract_frames(collected)
        counts = {k: len(v) for k, v in buckets.items() if v}
        return {
            "meta": {
                "dur_s": dur, "use_tracing": use_tracing, "do_anim": do_anim,
                "categories": CATEGORIES if use_tracing else None,
                "anim_info": anim_info,
                "tracing_complete": tracing_complete,
                "total_trace_events": len(collected),
                "cdp_event_counters": cdp.counters,
            },
            "cat_dist": cat_dist,
            "frame_event_counts": counts,
            "frames_by_type": {k: v for k, v in buckets.items() if v},
            "raf": anim_stat,
        }


async def _collect(q, sink):
    while True:
        params = await q.get()
        sink.extend(params.get("value", []))


PRESENTED_PRIORITY = ["DrawFrame", "Display::DrawAndSwap", "SwapBuffers"]


def pick_presented_frames(result):
    """送显帧主序列：按本实例可得性回退（Chrome/146 实测 DrawFrame=0，DrawAndSwap 在用）。"""
    for name in PRESENTED_PRIORITY:
        evs = result["frames_by_type"].get(name)
        if evs:
            ts = [e["ts_ms"] for e in evs]
            gaps = [round(ts[i + 1] - ts[i], 3) for i in range(len(ts) - 1)]
            import statistics
            return {
                "source_event": name,
                "count": len(ts),
                "span_ms": round(ts[-1] - ts[0], 1) if len(ts) > 1 else 0,
                "fps_effective": round((len(ts) - 1) / ((ts[-1] - ts[0]) / 1000.0), 1) if len(ts) > 1 and ts[-1] > ts[0] else None,
                "gap_ms_median": round(statistics.median(gaps), 3) if gaps else None,
                "gap_ms_max": round(max(gaps), 3) if gaps else None,
                "sequence_ts_ms": ts,
            }
    return {"source_event": None, "count": 0, "sequence_ts_ms": []}


def i7_selfcheck(result):
    """I7 器械自检：采样动作发生性。帧数>0 且 Tracing 事件计数与页内 rAF 计数交叉非空。"""
    presented = pick_presented_frames(result)
    total = result["meta"]["total_trace_events"]
    raf = (result.get("raf") or {}).get("rafCount", 0)
    checks = {
        "presented_frames>0": presented["count"] > 0,
        "trace_events>0": total > 0,
        "raf_count>0": raf > 0,
        "cross_non_empty": presented["count"] > 0 and total > 0 and raf > 0,
    }
    return {"checks": checks, "pass": all(checks.values()),
            "numbers": {"presented_frames": presented["count"],
                        "source_event": presented["source_event"],
                        "trace_events": total, "raf": raf}}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=4.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-anim", action="store_true")
    ap.add_argument("--no-tracing", action="store_true", help="I8 消融态：不启动 Tracing")
    args = ap.parse_args()

    t0 = time.monotonic()
    result = await run_capture(dur=args.dur, do_anim=not args.no_anim,
                               use_tracing=not args.no_tracing)
    result["meta"]["wall_s"] = round(time.monotonic() - t0, 2)
    result["meta"]["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
    if not args.no_tracing:
        result["presented_frames"] = pick_presented_frames(result)
        result["i7_selfcheck"] = i7_selfcheck(result)

    out = args.out or f"e1_frames_{time.strftime('%Y%m%d_%H%M%S')}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"written {out} frames_counts={result['frame_event_counts']}")


if __name__ == "__main__":
    asyncio.run(main())
