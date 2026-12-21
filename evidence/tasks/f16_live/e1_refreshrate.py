"""F16 E1 刷新率探测（SubTask 1.3）：页内 rAF 间隔采样 >=1s，取中位数/众数推显示器刷新率。

用法：python e1_refreshrate.py [--dur 3] [--rounds 2] [--out e1_refreshrate.json]
口径：focus emulation 开启（规避失焦 rAF 节流陷阱，手册 §二）；采样期间无 Tracing（干净基线）。
判定：中位间隔映射常见档位（60Hz≈16.7 / 75Hz≈13.3 / 90Hz≈11.1 / 120Hz≈8.3 / 144Hz≈6.9），
      就近 ±0.8ms 内命中给档位，否则标「当前不可判定」（禁编造）。
"""
import argparse
import asyncio
import json
import statistics
import time

from e1_cdp_lib import connect_page, log

RAF_SAMPLE_JS = r"""(() => {
  const durMs = %DUR%;
  return new Promise(resolve => {
    const ts = [];
    function tick(t) {
      ts.push(t);
      if (t - ts[0] < durMs) requestAnimationFrame(tick);
      else {
        const intervals = [];
        for (let i = 1; i < ts.length; i++) intervals.push(ts[i] - ts[i - 1]);
        resolve({ samples: ts.length, span_ms: ts[ts.length - 1] - ts[0],
                  visibility: document.visibilityState, hasFocus: document.hasFocus(),
                  intervals: intervals });
      }
    }
    requestAnimationFrame(tick);
  });
})()"""

REFRESH_TABLE = [(16.67, 60), (13.33, 75), (11.11, 90), (8.33, 120), (6.94, 144), (10.0, 100)]


def infer_hz(median_ms):
    best = None
    for ref_ms, hz in REFRESH_TABLE:
        if abs(median_ms - ref_ms) < 0.8 and (best is None or abs(median_ms - ref_ms) < abs(best[0] - ref_ms)):
            best = (ref_ms, hz)
    return best[1] if best else None


def analyze(intervals):
    """刷新率判读：rAF 间隔是 vsync 周期的整数倍——丢帧产生 2x/3x 倍量把中位数拉高，
    故主指标取 p10（最快可持续间隔≈vsync 周期）与众数，中位数仅辅。"""
    s = sorted(intervals)
    n = len(s)
    mode = statistics.mode([round(x, 1) for x in intervals])
    med = statistics.median(s)
    p10 = s[n // 10]
    hz_p10, hz_mode, hz_med = infer_hz(p10), infer_hz(mode), infer_hz(med)
    # 判定优先级：p10 与 mode 一致 → 采信；不一致 → 标部分置信
    if hz_p10 and hz_p10 == hz_mode:
        hz, conf = hz_p10, "p10+mode-agree"
    elif hz_p10:
        hz, conf = hz_p10, "p10-only(丢帧疑)"
    else:
        hz, conf = hz_med, "median-fallback(弱)" if hz_med else None
    return {
        "n": n,
        "median_ms": round(med, 3),
        "mode_ms_rounded_0.1": mode,
        "mean_ms": round(statistics.fmean(s), 3),
        "p10_ms": round(p10, 3),
        "p90_ms": round(s[9 * n // 10], 3),
        "min_ms": round(s[0], 3), "max_ms": round(s[-1], 3),
        "inferred_hz": hz, "inference_confidence": conf,
        "hz_by": {"p10": hz_p10, "mode": hz_mode, "median": hz_med},
        "jank_budget_ms": round(1000.0 / hz, 2) if hz else None,
    }


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=3.0, help="每轮采样秒数（>=1s）")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--out", default="e1_refreshrate.json")
    args = ap.parse_args()

    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "rounds": []}
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        for r in range(args.rounds):
            t0 = time.monotonic()
            data = await cdp.eval_js(RAF_SAMPLE_JS.replace("%DUR%", str(int(args.dur * 1000))),
                                     timeout=args.dur + 15)
            a = analyze(data["intervals"])
            a.update({"round": r, "samples": data["samples"], "span_ms": round(data["span_ms"], 1),
                      "visibility": data["visibility"], "hasFocus": data["hasFocus"],
                      "wall_s": round(time.monotonic() - t0, 2)})
            log(f"round {r}: n={a['n']} median={a['median_ms']}ms mode={a['mode_ms_rounded_0.1']} "
                f"hz={a['inferred_hz']} vis={a['visibility']}/{a['hasFocus']}")
            result["rounds"].append(a)

    hz_set = {r["inferred_hz"] for r in result["rounds"]}
    if len(hz_set) == 1 and None not in hz_set:
        hz = hz_set.pop()
        result["conclusion"] = {"refresh_hz": hz, "confidence": "rounds-agree",
                                "jank_budget_ms": round(1000.0 / hz, 2),
                                "evidence": [{"p10": r["p10_ms"], "mode": r["mode_ms_rounded_0.1"],
                                              "median": r["median_ms"], "by": r["hz_by"],
                                              "conf": r["inference_confidence"]} for r in result["rounds"]]}
    else:
        result["conclusion"] = {"refresh_hz": None, "confidence": "当前不可判定",
                                "reason": f"rounds disagree: {[ (r['p10_ms'], r['mode_ms_rounded_0.1'], r['hz_by']) for r in result['rounds'] ]}"}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"written {args.out} conclusion={result['conclusion']}")


if __name__ == "__main__":
    asyncio.run(main())
