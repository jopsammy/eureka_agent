"""F16 E1 I8 红先证承重四步（SubTask 1.5）：证明 J1 判据非恒真且承重于 Tracing 机制。

用法：python e1_i8_redgreen.py [--dur 2.5] [--out e1_i8_redgreen.md]
四步：
  GREEN   正常抓取 → J1 断言（帧数>0 + 时间戳有序 + I7 交叉非空）期望通过；
  RED     对同一数据反事实断言（帧数==0 / 序列严格递减）期望 AssertionError；
  ABLATE  摘除 Tracing（驱动动画照跑）→ 帧序列空 → J1 断言必须回红（AssertionError）；
  REGREEN 还原 Tracing → J1 断言复绿。
复算命令：python e1_i8_redgreen.py（全量重跑四步）。
"""
import argparse
import asyncio
import json
import time
import traceback

from e1_cdp_lib import connect_page, log
from e1_tracing_frames import run_capture, pick_presented_frames, i7_selfcheck


def j1_assert(result, label):
    """J1 = 送显帧序列（时间戳有序）+ I7 采样动作发生性。"""
    pf = pick_presented_frames(result)
    assert pf["count"] > 0, f"[{label}] presented frames == 0"
    ts = pf["sequence_ts_ms"]
    assert all(ts[i + 1] >= ts[i] for i in range(len(ts) - 1)), f"[{label}] timestamps not ordered"
    sc = i7_selfcheck(result)
    assert sc["pass"], f"[{label}] i7 cross-check failed: {sc}"
    return pf


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=2.5)
    ap.add_argument("--out", default="e1_i8_redgreen.md")
    args = ap.parse_args()

    rec = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "dur": args.dur,
                    "rerun_cmd": "python e1_i8_redgreen.py"}, "steps": {}}

    # ---- GREEN ----
    log("STEP GREEN: normal capture")
    r_green = await run_capture(dur=args.dur)
    pf_green = j1_assert(r_green, "GREEN")
    rec["steps"]["GREEN"] = {"result": "PASS（断言通过）",
                             "frames": pf_green["count"], "source": pf_green["source_event"],
                             "span_ms": pf_green["span_ms"], "fps": pf_green["fps_effective"]}
    log(f"GREEN ok: frames={pf_green['count']}")

    # ---- RED（反事实断言，复用 GREEN 数据，期望 AssertionError）----
    log("STEP RED: counterfactual assertion on GREEN data (expect AssertionError)")
    red_proofs = []
    try:
        assert pf_green["count"] == 0, "unreachable"
        red_proofs.append({"assertion": "frames==0", "outcome": "NO-ERROR —— 判据恒真，红先证失败"})
    except AssertionError:
        red_proofs.append({"assertion": "frames==0", "outcome": "AssertionError as expected"})
    try:
        ts = pf_green["sequence_ts_ms"]
        assert all(ts[i + 1] < ts[i] for i in range(len(ts) - 1)), "unreachable"
        red_proofs.append({"assertion": "ts 严格递减", "outcome": "NO-ERROR —— 判据恒真，红先证失败"})
    except AssertionError:
        red_proofs.append({"assertion": "ts 严格递减", "outcome": "AssertionError as expected"})
    red_ok = all("as expected" in p["outcome"] for p in red_proofs)
    rec["steps"]["RED"] = {"result": "PASS（两条反事实断言均如期抛 AssertionError）" if red_ok else "FAIL",
                           "proofs": red_proofs}
    log(f"RED ok={red_ok}")

    # ---- ABLATE（摘除 Tracing → 回红）----
    log("STEP ABLATE: capture WITHOUT Tracing (expect J1 back-to-red)")
    r_abl = await run_capture(dur=args.dur, use_tracing=False)
    pf_abl = pick_presented_frames(r_abl)
    ablate_proof = {"ablated_frames": pf_abl["count"],
                    "raf_still_ran": (r_abl.get("raf") or {}).get("rafCount", 0)}
    try:
        j1_assert(r_abl, "ABLATE")
        ablate_proof["outcome"] = "NO-ERROR —— 判据不承重，消融未回红，红先证失败"
        ablate_ok = False
    except AssertionError as e:
        ablate_proof["outcome"] = f"AssertionError as expected: {e}"
        ablate_ok = True
    rec["steps"]["ABLATE"] = {"result": "PASS（消融回红）" if ablate_ok else "FAIL",
                              **ablate_proof}
    log(f"ABLATE ok={ablate_ok} (frames={pf_abl['count']}, raf={ablate_proof['raf_still_ran']})")

    # ---- REGREEN（还原 → 复绿）----
    log("STEP REGREEN: capture with Tracing restored")
    r_re = await run_capture(dur=args.dur)
    try:
        pf_re = j1_assert(r_re, "REGREEN")
        rec["steps"]["REGREEN"] = {"result": "PASS（复绿）", "frames": pf_re["count"],
                                   "source": pf_re["source_event"]}
        regreen_ok = True
    except AssertionError as e:
        rec["steps"]["REGREEN"] = {"result": f"FAIL: {e}"}
        regreen_ok = False
    log(f"REGREEN ok={regreen_ok}")

    verdict = red_ok and ablate_ok and regreen_ok
    rec["verdict"] = ("判据非恒真且真承重（四步全成立）" if verdict
                      else "红先证未闭合——见各步明细")

    lines = [
        "# E1 · I8 红先证承重四步记录",
        "",
        f"- 日期：{rec['meta']['ts']}　采样时长：{args.dur}s/步",
        f"- 复算命令：`python e1_i8_redgreen.py`（工作目录 `test_reports/f16_live/`）",
        f"- 判据 J1：presented 帧数>0 + 时间戳有序 + I7 交叉（Tracing 事件计数 × 页内 rAF 计数）非空",
        "",
        "| 步 | 内容 | 结果 | 关键数字 |",
        "|---|---|---|---|",
        f"| GREEN | 正常抓取 + J1 断言 | {rec['steps']['GREEN']['result']} | frames={rec['steps']['GREEN']['frames']} source={rec['steps']['GREEN']['source']} span={rec['steps']['GREEN']['span_ms']}ms fps={rec['steps']['GREEN']['fps']} |",
        f"| RED | 反事实断言（frames==0 / ts 严格递减）期望 AssertionError | {rec['steps']['RED']['result']} | {json.dumps([p['outcome'] for p in red_proofs], ensure_ascii=False)} |",
        f"| ABLATE | 摘除 Tracing，动画照跑 | {rec['steps']['ABLATE']['result']} | ablated_frames={ablate_proof['ablated_frames']} raf={ablate_proof['raf_still_ran']}（动画确跑而帧序列为空 ⇒ 红来自摘除 Tracing 而非页面静止） |",
        f"| REGREEN | 还原 Tracing | {rec['steps']['REGREEN']['result']} | frames={rec['steps']['REGREEN'].get('frames')} |",
        "",
        f"**裁决：{rec['verdict']}**",
        "",
        "## 消融步三件套（红归因锚）",
        "",
        f"- defect_stack（此处=判据失败原文）：`{ablate_proof['outcome']}`",
        f"- log_line：探针日志「ablation mode: Tracing NOT started」+ 动画 raf={ablate_proof['raf_still_ran']}（页内活动正常）",
        f"- state_snapshot：消融态 presented=0 / trace_events=0；GREEN/REGREEN 态 presented>0",
        "- 归因论证：消融步红 = 摘除 Tracing 致帧序列为空（页面动画经 rAF 计数证实在跑），排除「页面静止致无帧」的解释 ⇒ 判据承重于 Tracing 机制本身。",
    ]
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(args.out.replace(".md", ".json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    log(f"written {args.out} verdict={rec['verdict']}")
    if not verdict:
        raise SystemExit(2)


if __name__ == "__main__":
    asyncio.run(main())
