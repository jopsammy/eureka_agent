"""F16 E1 备径探针：Page.startScreencast 抓送显帧（SubTask 1.2）。

用法：python e1_screencast.py [--dur 4] [--out e1_screencast_<ts>.json] [--quality 60]
口径：Page.enable → startScreencast(format=jpeg, everyNthFrame=1) → 每帧回 screencastFrameAck；
      帧自带 metadata.timestamp（合成器产出时刻，秒，float）。data(base64) 只计字节数不落盘（开销度量）。
      同期跑 ANIM 驱动 + rAF 计数（I7 交叉）。
产出：e1_screencast_*.json —— 帧序列（ts 有序）/ 帧率 / 字节开销 / rAF 交叉 / 与主径时间轴自洽性备注。
"""
import argparse
import asyncio
import json
import statistics
import time

from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS, connect_page, log


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=4.0)
    ap.add_argument("--quality", type=int, default=60)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    frames = []          # {ts_s, sessionId, data_bytes, deviceWidth, deviceHeight}
    ack_errors = 0
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        await cdp.send("Page.enable")
        q = cdp.listen("Page.screencastFrame")

        anim_info = await cdp.eval_js(ANIM_START_JS)
        log(f"anim driver: {anim_info}")
        await cdp.send("Page.startScreencast", {
            "format": "jpeg", "quality": args.quality, "everyNthFrame": 1,
        })
        log(f"startScreencast ok (jpeg q={args.quality})")

        t0 = time.monotonic()
        deadline = t0 + args.dur
        first_frame_at = None
        while time.monotonic() < deadline:
            try:
                params = await asyncio.wait_for(q.get(), timeout=max(0.1, deadline - time.monotonic()))
            except asyncio.TimeoutError:
                break
            if first_frame_at is None:
                first_frame_at = time.monotonic() - t0
            md = params.get("metadata", {})
            frames.append({
                "ts_s": md.get("timestamp"),
                "sessionId": params.get("sessionId"),
                "data_bytes": len(params.get("data", "")),
                "deviceWidth": md.get("deviceWidth"), "deviceHeight": md.get("deviceHeight"),
                "pageScaleFactor": md.get("pageScaleFactor"),
            })
            try:
                await cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]}, timeout=5)
            except Exception as e:
                ack_errors += 1
                log(f"ack error: {e}")
            if len(frames) % 60 == 0:
                log(f"frames={len(frames)} elapsed={time.monotonic() - t0:.1f}s")

        await cdp.send("Page.stopScreencast")
        # drain
        await asyncio.sleep(0.3)
        while not q.empty():
            p = q.get_nowait()
            md = p.get("metadata", {})
            frames.append({"ts_s": md.get("timestamp"), "sessionId": p.get("sessionId"),
                           "data_bytes": len(p.get("data", "")),
                           "deviceWidth": md.get("deviceWidth"), "deviceHeight": md.get("deviceHeight"),
                           "pageScaleFactor": md.get("pageScaleFactor")})
            try:
                await cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}, timeout=5)
            except Exception:
                ack_errors += 1
        cdp.unlisten("Page.screencastFrame", q)

        anim_stat = await cdp.eval_js(ANIM_STOP_JS)
        log(f"stop: frames={len(frames)} raf={anim_stat.get('rafCount')} ack_errors={ack_errors}")

    ts = [f["ts_s"] for f in frames if f["ts_s"] is not None]
    ts_sorted = sorted(ts)
    gaps = [(ts_sorted[i + 1] - ts_sorted[i]) * 1000.0 for i in range(len(ts_sorted) - 1)]
    ordered = ts == ts_sorted
    total_bytes = sum(f["data_bytes"] for f in frames)
    result = {
        "meta": {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "dur_s": args.dur,
                 "format": f"jpeg/q{args.quality}", "anim_info": anim_info,
                 "first_frame_delay_s": round(first_frame_at, 3) if first_frame_at else None,
                 "ack_errors": ack_errors},
        "frames_count": len(frames),
        "timestamps_ordered": ordered,
        "span_s": round(ts_sorted[-1] - ts_sorted[0], 3) if len(ts_sorted) > 1 else 0,
        "fps_effective": round((len(ts_sorted) - 1) / (ts_sorted[-1] - ts_sorted[0]), 1) if len(ts_sorted) > 1 and ts_sorted[-1] > ts_sorted[0] else None,
        "gap_ms_median": round(statistics.median(gaps), 2) if gaps else None,
        "gap_ms_max": round(max(gaps), 2) if gaps else None,
        "payload_total_kb": round(total_bytes / 1024.0, 1),
        "payload_per_frame_bytes": round(total_bytes / len(frames), 0) if frames else None,
        "raf_count": anim_stat.get("rafCount"),
        "raf_dur_ms": round(anim_stat.get("durMs", 0), 1),
        "frames": frames,
    }
    out = args.out or f"e1_screencast_{time.strftime('%Y%m%d_%H%M%S')}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"written {out} frames={len(frames)} ordered={ordered} "
        f"fps={result['fps_effective']} payload={result['payload_total_kb']}KB")


if __name__ == "__main__":
    asyncio.run(main())
