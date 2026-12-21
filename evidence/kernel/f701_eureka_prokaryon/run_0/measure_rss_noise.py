"""E0 鍩虹嚎鑷?RSS 鍣０娴嬮噺锛堜负 M3 mem_threshold 鎻愪緵 noise floor锛涘閮ㄦ帰閽堬級銆?
涓轰粈涔堥渶瑕侊細M3 鐨?per-session 杈归檯 = (median RSS@N 鈭?median RSS@0)/N锛?褰撹竟闄呮湰韬帴杩?0/璐燂紙opencode 浼氳瘽涓昏钀?SQLite锛夋椂锛屽垽鎹垎杈ㄧ巼鐢?**RSS 閲囨牱鍣０** 鍐冲畾銆?M3 缁撴灉 JSON 鍙惤 median锛屼笉钀藉師濮嬫牱鏈?鈫?鏈剼鏈嫭绔嬫祴 蟽_idle锛?0 娆?脳 50ms锛夛紝
鍐欏叆 run_0/baseline/rss_noise.json锛屼緵 make_manifest.py 璇诲彇锛圧4 鐢?sqrt(蟽@N虏+蟽@0虏)/N锛夈€?
绾緥锛氳捣闅旂鍩虹嚎鑷傦紙fake provider锛屾棤瀵嗛挜锛夆啋 閲囨牱 鈫?绮剧‘鍋滆噦锛堟寜璁板綍 PID锛夆啋 鏂█鏃犳畫鐣欍€?"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
ARMS = os.path.abspath(os.path.join(ROOT, "..", "arms"))
METRICS = os.path.abspath(os.path.join(ROOT, "..", "metrics"))
sys.path.insert(0, ARMS)
sys.path.insert(0, METRICS)

import arm_env  # noqa: E402
import probe_lib as lib  # noqa: E402

SAMPLES = int(os.environ.get("RSS_SAMPLES", "40"))
INTERVAL_MS = int(os.environ.get("RSS_INTERVAL_MS", "50"))


def main() -> int:
    run_dir = os.path.join(ROOT, "baseline", "_rss_noise")
    os.makedirs(run_dir, exist_ok=True)
    state = None
    out = {"samples": [], "n": 0, "sigma_bytes": None, "median_bytes": None}
    try:
        state = arm_env.start_baseline(run_dir, offset=49, port=0)
        roots = [int(state["opencode_pid"])]
        # 绋冲畾鏈燂紙绛夐甯?瀛椾綋绛変竴娆℃€у垎閰嶇粨鏉燂級
        lib.Wall(step_s=30, case_s=60, whole_s=90, stall_s=30).sleep(1.5)
        for _ in range(SAMPLES):
            snap = lib.process_tree_rss(roots)
            rss = int(snap.get("rss_total_bytes") or 0)
            out["samples"].append({"t_ms": lib.monotonic_ms(), "rss_bytes": rss})
            time.sleep(INTERVAL_MS / 1000.0)
        vals = [s["rss_bytes"] for s in out["samples"] if s["rss_bytes"] > 0]
        out["n"] = len(vals)
        out["median_bytes"] = float(statistics.median(vals)) if vals else None
        out["sigma_bytes"] = float(statistics.pstdev(vals)) if len(vals) > 1 else 0.0
        out["roots"] = roots
        out["opencode_pid"] = state["opencode_pid"]
    finally:
        cleanup = {}
        if state is not None:
            cleanup = arm_env.stop(state)
        out["cleanup"] = cleanup
        with open(os.path.join(ROOT, "baseline", "rss_noise.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
        print(json.dumps({
            "ok": out["sigma_bytes"] is not None,
            "samples_n": out["n"],
            "median_mb": round((out["median_bytes"] or 0) / 1048576.0, 2),
            "sigma_mb": round((out["sigma_bytes"] or 0) / 1048576.0, 4),
            "cleanup": cleanup,
        }, ensure_ascii=False))
    return 0 if out["sigma_bytes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

