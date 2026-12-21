# -*- coding: utf-8 -*-
"""O9 机器可读汇总：直接给出回填 表A / 表B 的值。"""
import glob
import hashlib
import json
import os
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from f20_o9_analyze import load_cancels, parse_dev_frames, idle_of  # noqa: E402


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper()


rounds = []
for path in sorted(glob.glob(os.path.join(D, "f20_o9_r[0-9]*.json"))):
    R = json.load(open(path, encoding="utf-8"))
    cw = R["click_wall"]
    frames = parse_dev_frames(cw - 2, cw + 12)
    crit = max(R["stop_ids"], key=lambda s: frames.get(s, [9e9])[0])
    t_idle, wb, _ = idle_of(crit, R["poller_samples"], cw)
    cs = sorted(load_cancels(cw - 1, cw + 8).get(crit, []))
    t_cf = cs[0] if cs else None
    t_fr = frames[crit][0] if frames.get(crit) else None
    rounds.append({"file": os.path.basename(path), "crit": crit, "was_busy": wb,
                   "a": round(t_idle - t_cf, 4) if (t_idle and t_cf) else None,
                   "b": round(t_fr - t_idle, 4) if (t_fr and t_idle) else None,
                   "total": round(t_fr - t_cf, 4) if (t_fr and t_cf) else None,
                   "hb": ((R.get("healthz_before") or {}).get("counters") or {}).get("bridgeCounters"),
                   "ha": ((R.get("healthz_after") or {}).get("counters") or {}).get("bridgeCounters")})
a = [r["a"] for r in rounds if r["a"] is not None]
b = [r["b"] for r in rounds if r["b"] is not None]
t = [r["total"] for r in rounds if r["total"] is not None]
summary = {
    "task": "F20 O9 confirm split",
    "n": len(rounds),
    "a_kernel_settle": {"mean": round(statistics.mean(a), 4), "median": round(statistics.median(a), 4),
                        "min": min(a), "max": max(a), "vals": a,
                        "note": "核 abort->session 退出 busy；采样分辨率中位 ~12-19ms"},
    "b_detection": {"mean": round(statistics.mean(b), 4), "median": round(statistics.median(b), 4),
                    "min": min(b), "max": max(b), "vals": b},
    "confirm_total": {"mean": round(statistics.mean(t), 4), "median": round(statistics.median(t), 4),
                      "vals": t},
    "b_share": round(statistics.mean(b) / (statistics.mean(a) + statistics.mean(b)), 4),
    "bridge_counters": {
        "rejected_delta_all": sorted({(r["ha"].get("rejected", 0) - r["hb"].get("rejected", 0))
                                      for r in rounds if r["hb"] and r["ha"]}),
        "queueDepthMax_all": sorted({r["hb"].get("queueDepthMax") for r in rounds if r["hb"]}),
        "workerBusy_all": sorted({r["hb"].get("workerBusy") for r in rounds if r["hb"]}),
        "workerCapacity": [r["hb"].get("workerCapacity") for r in rounds if r["hb"]][:1],
        "listenBacklog": [r["hb"].get("listenBacklog") for r in rounds if r["hb"]][:1],
    },
    "backfill_tableA_confirm_split": {
        "4a_kernel_settle_s": "≈0.001 (range -0.006~+0.005; 分辨率 ≤0.05)",
        "4a_share": "≈0.0% (≤0.1%)",
        "4b_detection_s": "≈1.63 (n=6)",
        "4b_share": "≈100%",
        "4b1_orchestration_s": "≈0.90 (55%)",
        "4b2_confirm_loop_s": "≈0.73 (45%)",
    },
    "backfill_tableB": {
        "O9": "定因完成：核结算≈0.001s(≈0%) / 检测≈1.63s(≈100%) 主导在检测侧(cherry可压)；n=6 红先证 6/6",
        "O4": "前提未成立(rejected增量=0/queueDepthMax=1/workerBusy≤3/24,LB=128)→收益 downgrade ~0~低；W10-5 已硬化",
        "O5": "confirm 环仅 1~2 拍 → TTL 调参上限 ~0.1~0.2s 低收益",
        "levers": "④ 主战场 = O1/O2/O3(②preflight,与④b-1重叠) + 压中断往返/停链串行(④b-2)",
    },
    "verdict_2s": "乐观路径成立(④非核结算锁定,全部cherry侧可压);保守路径证伪。压缩须靠 O1/O2/O3+编排,非 O4/O5。",
    "rounds": rounds,
}
out = os.path.join(D, "f20_o9_summary.json")
json.dump(summary, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in summary.items() if k != "rounds"}, ensure_ascii=False, indent=1))
print("\nSHAS:")
arti = ["f20_o9_discriminate.py", "f20_o9_analyze.py", "f20_o9_redfirst.py",
        "f20_o9_analysis_out.json", "f20_o9_redfirst_out.json", "f20_o9_summary.json",
        "../b6/b63k4_o9_discriminant_report.md"]
for a_ in arti:
    p = os.path.normpath(os.path.join(D, a_))
    print(sha(p), os.path.relpath(p, D))
for g in sorted(glob.glob(os.path.join(D, "f20_o9_r[0-9]*.json"))):
    print(sha(g), os.path.basename(g))
