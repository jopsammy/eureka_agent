# -*- coding: utf-8 -*-
"""f43 S1 —— 启动基线复算脚本。读 baseline_{warm,cold}.jsonl，输出统计与分阶段中位数。

用法（复算命令）：
  python test_reports/f43/speed/compute_baseline.py \
      --warm test_reports/f43/speed/baseline_warm.jsonl \
      --cold test_reports/f43/speed/baseline_cold.jsonl \
      --out-json test_reports/f43/speed/BASELINE_stats.json

纪律：只把 verdict==PASS 的 wall_ms 计入统计；FAIL/BLOCKED/UNDECIDABLE 单列，不混入均值。
      任何被排除的行都在 failures 清单里（不静默丢弃）。
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import OrderedDict
from pathlib import Path

PHASES = ("boot", "config_seed", "preflight", "disk_gate", "kernel", "bridge",
          "dev_spawn", "vite", "api", "runtime_ports", "hsg", "ports_ready",
          "renderer_interactive")


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return float(sorted_vals[f])
    return float(sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f))


def bootstrap_ci(vals, stat_fn, iters=5000, seed=430043):
    if len(vals) < 2:
        return None
    rng = random.Random(seed)
    n = len(vals)
    samples = []
    for _ in range(iters):
        res = [vals[rng.randrange(n)] for _ in range(n)]
        samples.append(stat_fn(res))
    samples.sort()
    return [round(percentile(samples, 2.5), 1), round(percentile(samples, 97.5), 1)]


def summarize(rows):
    passes = [r for r in rows if r.get("verdict") == "PASS" and r.get("wall_ms") is not None]
    walls = sorted(float(r["wall_ms"]) for r in passes)
    others = [r for r in rows if r.get("verdict") != "PASS"]
    out = {
        "n_total": len(rows),
        "n_pass": len(passes),
        "n_excluded": len(others),
        "failures": [
            {"round": r.get("round"), "verdict": r.get("verdict"),
             "reason": r.get("reason"), "ts": r.get("ts")}
            for r in others
        ],
    }
    if walls:
        out["wall_ms"] = OrderedDict([
            ("p50", round(percentile(walls, 50), 1)),
            ("p95", round(percentile(walls, 95), 1)),
            ("mean", round(statistics.fmean(walls), 1)),
            ("std", round(statistics.pstdev(walls), 1) if len(walls) > 1 else 0.0),
            ("min", round(walls[0], 1)),
            ("max", round(walls[-1], 1)),
            ("n", len(walls)),
            ("bootstrap_ci95_median", bootstrap_ci(walls, statistics.median)),
            ("bootstrap_ci95_mean", bootstrap_ci(walls, statistics.fmean)),
        ])
        # 分阶段中位数（只统计 PASS 行，缺该阶段的行忽略）
        phase = OrderedDict()
        for ph in PHASES:
            vals = sorted(float(r["phase_ms"][ph]) for r in passes
                          if r.get("phase_ms", {}).get(ph) is not None)
            if vals:
                phase[ph] = OrderedDict([
                    ("median", round(percentile(vals, 50), 1)),
                    ("p95", round(percentile(vals, 95), 1)),
                    ("n", len(vals)),
                ])
        out["phase_median_ms"] = phase
        # 最大三个阶段（按中位数）
        top = sorted(((k, v["median"]) for k, v in phase.items()),
                     key=lambda kv: kv[1], reverse=True)[:3]
        out["top3_phases"] = [{"phase": k, "median_ms": m} for k, m in top]
        # ports_ready / renderer 参考
        pr = sorted(float(r["ports_ready_ms"]) for r in passes
                    if r.get("ports_ready_ms") is not None)
        if pr:
            out["ports_ready_ms"] = {"p50": round(percentile(pr, 50), 1),
                                     "p95": round(percentile(pr, 95), 1), "n": len(pr)}
        pe = sorted(float(r["parent_elapsed_ms"]) for r in passes
                    if r.get("parent_elapsed_ms") is not None)
        if pe:
            out["parent_elapsed_ms"] = {"p50": round(percentile(pe, 50), 1),
                                        "p95": round(percentile(pe, 95), 1), "n": len(pe)}
    return out


def load(path):
    p = Path(path)
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--warm", default="test_reports/f43/speed/baseline_warm.jsonl")
    ap.add_argument("--cold", default="test_reports/f43/speed/baseline_cold.jsonl")
    ap.add_argument("--out-json", default="test_reports/f43/speed/BASELINE_stats.json")
    opts = ap.parse_args()

    result = OrderedDict()
    for mode, path in (("warm", opts.warm), ("cold", opts.cold)):
        rows = load(path)
        result[mode] = summarize(rows)
    Path(opts.out_json).write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
