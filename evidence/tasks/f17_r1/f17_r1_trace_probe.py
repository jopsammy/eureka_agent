# -*- coding: utf-8 -*-
"""F17 R1 trace 类别消融：验证去掉 cc.debug 后 DrawAndSwap 仍可采 + 量测事件量/冲刷时长。"""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from f17_r1_seq import launch, read_runtime, wait_cdp_target, shutdown_own, RP_FILE  # noqa: E402

sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live")
import e1_cdp_lib  # noqa: E402
from e1_cdp_lib import connect_page, log  # noqa: E402
from e1_tracing_frames import CATEGORIES, extract_frames, pick_presented_frames  # noqa: E402
from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS  # noqa: E402

CATS_FULL = CATEGORIES + ",blink.user_timing"
CATS_LEAN = "devtools.timeline,cc,viz,gpu,blink.user_timing"


async def one_trace(tcdp, categories, dur, tag):
    collected = []
    q = tcdp.listen("Tracing.dataCollected")
    await tcdp.send("Tracing.start", {"categories": categories, "transferMode": "ReportEvents",
                                      "options": "sampling-frequency=10000"}, timeout=15)
    t0 = time.monotonic()
    while time.monotonic() - t0 < dur:
        await asyncio.sleep(1.0)
    qc = tcdp.listen("Tracing.tracingComplete")
    t_end = time.monotonic()
    await tcdp.send("Tracing.end", timeout=15)
    while True:
        try:
            await asyncio.wait_for(qc_q_get(qc), timeout=2.0)
            break
        except asyncio.TimeoutError:
            if time.monotonic() - t_end > 300:
                return {"tag": tag, "error": "tracingComplete 300s 超时",
                        "events_so_far": len(collected)}
    flush_s = round(time.monotonic() - t_end, 1)
    tcdp.unlisten("Tracing.tracingComplete", qc)
    tcdp.unlisten("Tracing.dataCollected", q)
    while not q.empty():
        collected.extend(q.get_nowait().get("value", []))
    buckets, _ = extract_frames(collected)
    presented = pick_presented_frames({"frames_by_type": {k: v for k, v in buckets.items() if v}})
    return {"tag": tag, "categories": categories, "capture_s": dur,
            "total_events": len(collected), "flush_wait_s": flush_s,
            "frame_counts": {k: len(v) for k, v in buckets.items() if v},
            "presented_source": presented["source_event"], "presented_count": presented["count"],
            "fps_effective": presented["fps_effective"]}


def qc_q_get(qc):
    async def _inner():
        return await qc.get()
    return _inner()


async def main():
    tag = "TPROBE"
    try:
        RP_FILE.unlink()
    except OSError:
        pass
    launch(tag)
    ports = read_runtime()
    wait_cdp_target(ports["cdp"])
    await asyncio.sleep(20)
    import e1_cdp_lib
    e1_cdp_lib.CDP_HTTP = f"http://127.0.0.1:{ports['cdp']}/json"
    results = []
    async with connect_page(url_hint="517") as tcdp:
        await tcdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        anim = await tcdp.eval_js(ANIM_START_JS)
        log(f"anim: {anim}")
        for cats, tag2 in ((CATS_FULL, "full(+cc.debug)"), (CATS_LEAN, "lean(-cc.debug)"),
                           (CATS_LEAN, "lean2(-cc.debug)")):
            r = await one_trace(tcdp, cats, 6.0, tag2)
            log(json.dumps(r, ensure_ascii=False)[:400])
            results.append(r)
        stat = await tcdp.eval_js(ANIM_STOP_JS)
        log(f"anim stop raf={stat.get('rafCount')}")
    Path(r"d:\eureka_agent\test_reports\f17_r1\trace_probe.json").write_text(
        json.dumps({"raf": stat.get("rafCount"), "results": results}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    shutdown_own(tag, ports)


if __name__ == "__main__":
    asyncio.run(main())
