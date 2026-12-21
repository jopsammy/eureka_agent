"""F16 E1 I7 器械自检证据装配（SubTask 1.5）：从主径/备径证据重算自检项，落 e1_i7_selfcheck.json。

用法：python e1_i7_selfcheck.py [--frames e1_frames_main.json] [--screencast e1_screencast_main.json]
自检项（手册 C-2-1「观测动作发生性」本案化）：
  ① 主径帧数>0；② Tracing 总事件数>0；③ 页内 rAF 计数>0；④ 三者交叉非空；
  ⑤ 备径 screencast 帧数>0 且 ack_errors==0（备径观测动作发生性）；
  ⑥ 主备径有效帧率同数量级（时间轴自洽粗查）。
任一项不成立 ⇒ 结论只能「当前不可判定」（C-2-1 降级规则）。
"""
import argparse
import json
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="e1_frames_main.json")
    ap.add_argument("--screencast", default="e1_screencast_main.json")
    ap.add_argument("--out", default="e1_i7_selfcheck.json")
    args = ap.parse_args()

    fr = json.load(open(args.frames, encoding="utf-8"))
    sc = json.load(open(args.screencast, encoding="utf-8"))
    pf = fr["presented_frames"]
    raf = (fr.get("raf") or {}).get("rafCount", 0)
    total_ev = fr["meta"]["total_trace_events"]
    fps_main = fr["presented_frames"]["fps_effective"]
    fps_sc = sc["fps_effective"]
    ratio = (max(fps_main, fps_sc) / min(fps_main, fps_sc)) if fps_main and fps_sc else None

    checks = {
        "1_presented_frames>0": pf["count"] > 0,
        "2_trace_events>0": total_ev > 0,
        "3_raf_count>0": raf > 0,
        "4_cross_non_empty": pf["count"] > 0 and total_ev > 0 and raf > 0,
        "5_screencast_frames>0_and_ack_ok": sc["frames_count"] > 0 and sc["meta"]["ack_errors"] == 0,
        "6_main_vs_backup_fps_same_order": ratio is not None and ratio < 2.0,
    }
    result = {
        "meta": {"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                 "sources": [args.frames, args.screencast],
                 "recompute_cmd": "python e1_i7_selfcheck.py"},
        "checks": checks,
        "pass": all(checks.values()),
        "numbers": {
            "presented_frames": pf["count"], "source_event": pf["source_event"],
            "trace_events": total_ev, "raf_count": raf,
            "screencast_frames": sc["frames_count"], "ack_errors": sc["meta"]["ack_errors"],
            "fps_main_tracing": fps_main, "fps_backup_screencast": fps_sc,
            "fps_ratio": round(ratio, 2) if ratio else None,
        },
        "verdict": "观测动作发生性成立" if all(checks.values()) else "当前不可判定（见失败项）",
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({"pass": result["pass"], "numbers": result["numbers"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
