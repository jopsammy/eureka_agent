# -*- coding: utf-8 -*-
"""F16 E5 对抗用例 · 渲染断裂（fracture）：流式渲染中途送显帧不得停止超阈值。

不变量断言句（三选一 · 反模式拦截形态）：
  「持续渲染驱动下，送显帧序列按 200ms 感知窗聚合（E1 口径），
    stall_max_ms（连续无进展窗×200）必须 < 400ms；≥400ms = 感知窗断裂（红）。」

窗口标定（可复算）：
  阈值 400ms = 实测正常最大帧间隔 103.04ms（e1_frames_main.json，n=320，p99=21.16ms）× ~4 安全系数；
  感知窗 W=200ms 取自 E1 人类感知窗（100–200ms 上界，e1_perception_window.py）。
  缺陷注入 1200ms 主线程同步阻塞 ⇒ 实测 600ms 阻塞产 595.24ms 送显间隙（e3_onscreen_i8green.json）
  ⇒ 1200ms 阻塞产 ~1200ms 间隙 ⇒ stall_max ≥ 800ms = 阈值 2 倍余量。

缺陷注入（页内桩，零产品码改动）：捕获中段经 CDP evaluate 注入 1200ms 同步忙等
  （模拟流式渲染中途提交停止——主控 §1.3「中断/滞留」族的送显帧形态）；run 间隙自愈（阻塞结束即恢复送帧），
  本案正是要检出「窗口内断裂」这一瞬态。

复用：e1_cdp_lib（连接/动画驱动）+ e1_tracing_frames（CATEGORIES/extract_frames/pick_presented_frames）
      + e1_perception_window.aggregate（感知窗聚合，只读 import）。
"""
import asyncio
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS, connect_page, log
from e1_perception_window import aggregate
from e1_tracing_frames import CATEGORIES, extract_frames, pick_presented_frames
from e2_human_input import cdp_lock
from e5_case_lib import (_assert, base_doc, ensure_dev_window_visible,
                         expect_assert, record, write_redgreen)

BLOCK_JS = r"""(() => {
  const t0 = performance.now();
  while (performance.now() - t0 < __MS__) {}
  return { blockStart: t0, blockEnd: performance.now(), dur: performance.now() - t0 };
})()"""

STALL_THRESHOLD_MS = 400
PERCEPTION_W_MS = 200


async def fracture_capture(dur=6.0, use_tracing=True, block_at=None, block_ms=1200):
    """一次送显帧捕获；block_at 秒处注入 block_ms 主线程阻塞（缺陷态）。"""
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        anim = await cdp.eval_js(ANIM_START_JS)
        log(f"anim driver: {anim}")
        collected = []
        if use_tracing:
            q = cdp.listen("Tracing.dataCollected")
            await cdp.send("Tracing.start", {
                "categories": CATEGORIES, "transferMode": "ReportEvents",
                "options": "sampling-frequency=10000"}, timeout=15)
            collector = asyncio.ensure_future(_collect(q, collected))
        else:
            q = None
            log("ablation mode: Tracing NOT started")

        t0 = time.monotonic()
        blocked = None
        while True:
            el = time.monotonic() - t0
            if el >= dur:
                break
            if block_at is not None and blocked is None and el >= block_at:
                blocked = await cdp.eval_js(BLOCK_JS.replace("__MS__", str(int(block_ms))),
                                            timeout=block_ms / 1000 + 15)
                log(f"DEFECT injected: busy block {blocked['dur']:.0f}ms at +{el:.1f}s")
            await asyncio.sleep(0.5)
            log(f"capturing... elapsed={time.monotonic() - t0:.1f}s trace_events={len(collected)}")

        stat = await cdp.eval_js(ANIM_STOP_JS)
        log(f"anim stop: rafCount={stat.get('rafCount')}")
        tracing_complete = None
        if use_tracing:
            qc = cdp.listen("Tracing.tracingComplete")
            await cdp.send("Tracing.end", timeout=15)
            tracing_complete = await cdp.wait_event(qc, timeout=30, heartbeat_msg="waiting tracingComplete")
            cdp.unlisten("Tracing.tracingComplete", qc)
            collector.cancel()
            try:
                await collector
            except asyncio.CancelledError:
                pass
            cdp.unlisten("Tracing.dataCollected", q)
            while not q.empty():
                collected.extend(q.get_nowait().get("value", []))

        buckets, cat_dist = extract_frames(collected)
        fake = {"frames_by_type": {k: v for k, v in buckets.items() if v}}
        presented = pick_presented_frames(fake)
        return {"meta": {"dur_s": dur, "use_tracing": use_tracing,
                          "block_ms": block_ms if block_at is not None else None,
                          "block": blocked, "total_trace_events": len(collected),
                          "tracing_complete": tracing_complete},
                "presented": presented, "raf": stat, "cat_dist": cat_dist}


async def _collect(q, sink):
    while True:
        params = await q.get()
        sink.extend(params.get("value", []))


def fracture_verdict(cap):
    """三值：ok / red_fracture / indeterminate_no_frames。"""
    ts = cap["presented"]["sequence_ts_ms"]
    if not ts:
        return "indeterminate_no_frames", None
    agg = aggregate(ts, PERCEPTION_W_MS)
    verdict = "red_fracture" if agg["stall_max_ms"] >= STALL_THRESHOLD_MS else "ok"
    return verdict, agg


def green_assertions(cap, verdict, agg, evidence, step):
    checks = [
        ("presented>0(I7)", cap["presented"]["count"] > 0),
        ("raf>0(I7)", cap["raf"].get("rafCount", 0) > 0),
        ("trace_events>0", cap["meta"]["total_trace_events"] > 0),
        ("stall_max<400ms", agg is not None and agg["stall_max_ms"] < STALL_THRESHOLD_MS),
        ("coverage==1.0", agg is not None and agg["coverage"] == 1.0),
    ]
    return record(evidence, step, checks,
                  key_numbers={"presented": cap["presented"]["count"],
                               "stall_max_ms": agg and agg["stall_max_ms"],
                               "gap_ms_max": cap["presented"].get("gap_ms_max")})


def defect_assertions(cap, verdict, agg, evidence):
    blk = cap["meta"].get("block") or {}
    checks = [
        ("红_stall_max>=400ms", agg is not None and agg["stall_max_ms"] >= STALL_THRESHOLD_MS),
        ("阻塞确实注入(>1100ms)", blk.get("dur", 0) > 1100),
        ("间隙含阻塞窗", cap["presented"].get("gap_ms_max", 0) > 1000),
        ("阻塞后恢复送帧(断裂为瞬态)", agg is not None and agg["coverage"] > 0.5),
        ("raf>0(驱动存活)", cap["raf"].get("rafCount", 0) > 0),
    ]
    return record(evidence, "③DEFECT缺陷注入红", checks,
                  red_attribution_anchor={
                      "defect_stack": [f"页内桩：主线程同步忙等 {blk.get('dur', 0):.0f}ms @ +{cap['meta']['dur_s']}s 捕获中段"],
                      "log_line": [f"stall_max_ms={agg and agg['stall_max_ms']} gap_ms_max={cap['presented'].get('gap_ms_max')}"],
                      "state_snapshot": [f"presented={cap['presented']['count']} raf={cap['raf'].get('rafCount')} "
                                          f"coverage={agg and agg['coverage']} ⇒ 驱动存活、断裂限阻塞窗"],
                      "attribution": "间隙≈阻塞时长且阻塞后恢复 ⇒ 红归因于注入的提交停止（瞬态断裂），判据正确检出",
                  })


def ablation_assertions(cap, verdict, evidence):
    checks = [
        ("presented==0(探针摘除)", cap["presented"]["count"] == 0),
        ("判据回红_indeterminate", verdict == "indeterminate_no_frames"),
        ("raf>0(页面仍活动)", cap["raf"].get("rafCount", 0) > 0),
    ]
    return record(evidence, "⑤摘除探针⇒回红", checks,
                  attribution="摘除 Tracing ⇒ 送显帧序列空 ⇒ 断裂判据不可判（非绿）⇒ 探针承重")


async def run():
    doc = base_doc(
        "fracture",
        invariant=f"持续渲染驱动下，200ms 感知窗聚合的 stall_max_ms 必须 < {STALL_THRESHOLD_MS}ms；≥阈值 = 渲染断裂（红）",
        defect_injection="页内桩：捕获中段 CDP evaluate 注入 1200ms 主线程同步忙等（模拟流式渲染中途送显提交停止）",
        calibration={
            "stall_threshold": f"{STALL_THRESHOLD_MS}ms = 实测正常最大帧间隔 103.04ms（e1_frames_main.json n=320 p99=21.16）×~4 安全系数",
            "perception_window": f"{PERCEPTION_W_MS}ms = E1 人类感知窗上界（e1_perception_window.py）",
            "defect_dose": "1200ms 阻塞 ⇒ ~1200ms 送显间隙（实测 600ms 阻塞产 595.24ms 间隙，e3_onscreen_i8green.json）⇒ stall_max ≥ 800ms = 阈值 2 倍余量",
        })
    ev = doc["evidence"]
    doc["env_preflight"] = ensure_dev_window_visible()
    async with cdp_lock("e5_case_fracture", expected_seconds=240):
        log("=== ① GREEN（持续驱动，无阻塞）===")
        g = await fracture_capture(dur=6, use_tracing=True, block_at=None)
        vg, ag = fracture_verdict(g)
        r1 = green_assertions(g, vg, ag, ev, "①GREEN")

        log("=== ② RED（反事实断言，期望 AssertionError）===")
        r2 = expect_assert(lambda: _assert(ag["stall_max_ms"] >= STALL_THRESHOLD_MS,
                                           "counterfactual held: stall < threshold"),
                           "②RED反事实(stall>=400)", ev)
        r2 &= expect_assert(lambda: _assert(g["presented"]["count"] == 0,
                                            "counterfactual held: presented > 0"),
                            "②RED反事实(presented==0)", ev)

        log("=== ③ DEFECT（中段 1200ms 阻塞注入）===")
        d = await fracture_capture(dur=6, use_tracing=True, block_at=2.5, block_ms=1200)
        vd, ad = fracture_verdict(d)
        r3 = defect_assertions(d, vd, ad, ev)

        log("=== ④ 消融缺陷注入⇒回绿（不再阻塞，重跑）===")
        rs = await fracture_capture(dur=6, use_tracing=True, block_at=None)
        vrs, ars = fracture_verdict(rs)
        r4 = green_assertions(rs, vrs, ars, ev, "④消融桩⇒回绿")

        log("=== ⑤ 摘除探针⇒回红（Tracing 消融）===")
        ab = await fracture_capture(dur=6, use_tracing=False, block_at=None)
        vab, _aab = fracture_verdict(ab)
        r5 = ablation_assertions(ab, vab, ev)

    doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2, "3_defect_red": r3,
                        "4_ablate_defect_restore_green": r4, "5_ablate_probe_back_indeterminate": r5}
    doc["overall"] = all([r1, r2, r3, r4, r5])
    path = write_redgreen("fracture", doc)
    log(f"overall={doc['overall']}")
    return doc, path


if __name__ == "__main__":
    doc, _ = asyncio.run(run())
    raise SystemExit(0 if doc["overall"] else 1)
