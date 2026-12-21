"""F16 E1 人类感知窗聚合（SubTask 1.4）：送显帧序列 → 「每 100/200ms 的可见进展」序列。

用法：python e1_perception_window.py [--input e1_frames_main.json] [--out e1_perception_window.json]
算法：
  输入 = presented 帧 ts 序列（ms，有序）。
  窗口 W ∈ {100, 200}ms；以首帧 ts 为原点分桶（floor((ts-t0)/W)）。
  每窗产出：frames_in_window、visible_progress(=frames>0)、win_max_gap_ms（窗内相邻帧最大间隔）。
  汇总：coverage=有进展窗数/总窗数、stall_windows=连续无进展窗的最长串（×W=最长感知停滞 ms）。
  「可见进展」语义：该窗内至少有 1 个新送显帧 ⇒ 人类在该窗内看到画面有更新（内容是否变化另属 E3）。
"""
import argparse
import json
import time


def aggregate(ts_ms, window_ms):
    if not ts_ms:
        return {"window_ms": window_ms, "windows": [], "coverage": 0, "stall_max_ms": 0}
    t0 = ts_ms[0]
    buckets = {}
    for t in ts_ms:
        buckets.setdefault(int((t - t0) // window_ms), []).append(t)
    n_win = int((ts_ms[-1] - t0) // window_ms) + 1
    windows = []
    stall_run = 0
    stall_max = 0
    for w in range(n_win):
        ts_in = sorted(buckets.get(w, []))
        gaps = [round(ts_in[i + 1] - ts_in[i], 2) for i in range(len(ts_in) - 1)]
        has = len(ts_in) > 0
        stall_run = 0 if has else stall_run + 1
        stall_max = max(stall_max, stall_run)
        windows.append({
            "w": w, "t_start_ms": round(w * window_ms, 1),
            "frames": len(ts_in), "visible_progress": has,
            "win_max_gap_ms": max(gaps) if gaps else None,
        })
    coverage = sum(1 for w in windows if w["visible_progress"]) / len(windows)
    return {
        "window_ms": window_ms, "n_windows": len(windows),
        "coverage": round(coverage, 4),
        "stall_max_ms": stall_max * window_ms,
        "windows": windows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="e1_frames_main.json")
    ap.add_argument("--out", default="e1_perception_window.json")
    args = ap.parse_args()

    d = json.load(open(args.input, encoding="utf-8"))
    ts = d["presented_frames"]["sequence_ts_ms"]
    src = d["presented_frames"]["source_event"]
    result = {
        "meta": {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "input": args.input,
                 "source_event": src, "frames": len(ts),
                 "algorithm": "bucket by floor((ts-t0)/W); visible_progress = frames>0"},
        "by_window": {str(w): aggregate(ts, w) for w in (100, 200)},
    }
    for w in ("100", "200"):
        agg = result["by_window"][w]
        log_line = (f"W={w}ms windows={agg['n_windows']} coverage={agg['coverage']} "
                    f"stall_max={agg['stall_max_ms']}ms")
        print(log_line, flush=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"written {args.out}", flush=True)


if __name__ == "__main__":
    main()
