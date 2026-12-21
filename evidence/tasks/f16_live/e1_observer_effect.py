"""F16 E1 观测者效应对照（SubTask：观测者效应记录）：Tracing 开/关对渲染节律的影响。

用法：python e1_observer_effect.py [--dur 3] [--rounds 2] [--out e1_observer_effect.json]
设计：交替 A/B——A=动画+rAF 采样（无 Tracing）；B=动画+rAF 采样（Tracing 开启，同 E1 categories）。
      比较两轮 A 均值 vs 两轮 B 均值的 rAF 间隔（median/p90）与有效 fps。
      交替序抵 drift（ABBA 共 4 段）。
落盘：每段 rAF 统计 + 对比结论（开销量化）→ 供 craft 候选报告（手册 §二 新陷阱条目素材）。
"""
import argparse
import asyncio
import json
import statistics
import time

from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS, connect_page, log
from e1_tracing_frames import CATEGORIES


def raf_stats(intervals):
    s = sorted(intervals)
    n = len(s)
    return {"n": n, "median_ms": round(statistics.median(s), 3),
            "p90_ms": round(s[9 * n // 10], 3),
            "mean_ms": round(statistics.fmean(s), 3),
            "fps": round(1000.0 / statistics.fmean(s), 1)}


async def one_leg(cdp, dur, tracing):
    anim = await cdp.eval_js(ANIM_START_JS)
    q = None
    if tracing:
        q = cdp.listen("Tracing.dataCollected")
        await cdp.send("Tracing.start", {"categories": CATEGORIES, "transferMode": "ReportEvents"}, timeout=15)
        collector = asyncio.ensure_future(_drain(q))
    t0 = time.monotonic()
    while time.monotonic() - t0 < dur:
        await asyncio.sleep(1.0)
        log(f"  leg tracing={tracing} elapsed={time.monotonic() - t0:.0f}s")
    stat = await cdp.eval_js(ANIM_STOP_JS)
    if tracing:
        qc = cdp.listen("Tracing.tracingComplete")
        await cdp.send("Tracing.end", timeout=15)
        from e1_cdp_lib import CDP  # noqa
        t1 = time.monotonic()
        while True:
            try:
                await asyncio.wait_for(qc.get(), timeout=2.0)
                break
            except asyncio.TimeoutError:
                if time.monotonic() - t1 > 30:
                    raise TimeoutError("tracingComplete timeout")
                log(f"  waiting tracingComplete ({time.monotonic() - t1:.0f}s)")
        collector.cancel()
        cdp.unlisten("Tracing.dataCollected", q)
        cdp.unlisten("Tracing.tracingComplete", qc)
    return stat


async def _drain(q):
    while True:
        await q.get()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=3.0)
    ap.add_argument("--rounds", type=int, default=2, help="ABBA 半轮数（总段数=2*rounds）")
    ap.add_argument("--out", default="e1_observer_effect.json")
    args = ap.parse_args()

    legs = []  # (tracing: bool, stat)
    order = [False, True] * args.rounds  # ABAB
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        for i, tr in enumerate(order):
            log(f"leg {i}: tracing={tr}")
            stat = await one_leg(cdp, args.dur, tr)
            stat["tracing"] = tr
            stat["raf_stats"] = raf_stats(stat["intervals"])
            stat.pop("intervals")
            legs.append(stat)
            log(f"  leg done: raf={stat['rafCount']} median={stat['raf_stats']['median_ms']}ms "
                f"p90={stat['raf_stats']['p90_ms']}ms fps={stat['raf_stats']['fps']}")

    off = [l["raf_stats"] for l in legs if not l["tracing"]]
    on = [l["raf_stats"] for l in legs if l["tracing"]]
    cmp_ = {
        "off": {"median_ms": round(statistics.fmean(x["median_ms"] for x in off), 3),
                "p90_ms": round(statistics.fmean(x["p90_ms"] for x in off), 3),
                "fps": round(statistics.fmean(x["fps"] for x in off), 1)},
        "on": {"median_ms": round(statistics.fmean(x["median_ms"] for x in on), 3),
               "p90_ms": round(statistics.fmean(x["p90_ms"] for x in on), 3),
               "fps": round(statistics.fmean(x["fps"] for x in on), 1)},
    }
    cmp_["overhead_pct_p90"] = round((cmp_["on"]["p90_ms"] / cmp_["off"]["p90_ms"] - 1) * 100, 1)
    cmp_["fps_drop_pct"] = round((1 - cmp_["on"]["fps"] / cmp_["off"]["fps"]) * 100, 1)

    result = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "dur_s": args.dur,
                       "order": ["OFF" if not t else "ON" for t in order],
                       "categories": CATEGORIES},
              "legs": legs, "compare": cmp_}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"written {args.out} compare={cmp_}")


if __name__ == "__main__":
    asyncio.run(main())
