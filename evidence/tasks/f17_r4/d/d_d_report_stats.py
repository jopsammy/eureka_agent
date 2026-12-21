# -*- coding: utf-8 -*-
"""F17 clump 刺探轮 · 全量聚合（c/ 批次 C 两 run + d/ 本批 run）→ 统一表 + 统计。

用法：python d_d_report_stats.py
输出：_burst_all.json（全量）+ 控制台表（报告数据源）。
"""
import json
import sys
from pathlib import Path

D = Path(r"d:\eureka_agent\test_reports\f17_r4\d")
C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
sys.path.insert(0, str(D))
sys.path.insert(0, str(C))
import d_d_analyze_burst as ab  # noqa: E402

RUNS = [
    ("YG1", C / "run_YG1.json", "C-origin5174"),
    ("YOFF", C / "run_YOFF.json", "C-origin5174"),
    ("YD1", D / "run_YD1.json", "d-origin5175"),
    ("YD2", D / "run_YD2.json", "d-origin5175"),
    ("YD3OFF", D / "run_YD3OFF.json", "d-origin5175"),
    ("YD4OFF", D / "run_YD4OFF.json", "d-origin5175"),
]


def main():
    out = {"runs": [], "rounds": []}
    for tag, p, batch in RUNS:
        if not Path(p).exists():
            out["runs"].append({"tag": tag, "missing": True})
            continue
        o = ab.scan(str(p))
        o["batch"] = batch
        out["runs"].append({"tag": tag, "batch": batch,
                            "selfcheck": o["selfcheck"],
                            "asserts": ab.az.load(p).get("asserts")})
        for m in o["rounds"]:
            m2 = dict(m)
            m2["tag"] = tag
            m2["batch"] = batch
            out["rounds"].append(m2)
    # 统计
    rs = [r for r in out["rounds"] if not r.get("skip") and r.get("deltas_n")]
    clump = [r for r in rs if r.get("is_clump600")]
    burst = [r for r in rs if r.get("is_burst600")]
    out["stats"] = {
        "rounds_total": len(rs),
        "rounds_with_deltas": len(rs),
        "clump_rounds": [f"{r['tag']}-r{r['i']}" for r in clump],
        "burst_rounds": [f"{r['tag']}-r{r['i']}" for r in burst],
        "clump_rate": round(len(clump) / len(rs), 3) if rs else None,
        "burst_rate": round(len(burst) / len(rs), 3) if rs else None,
        "first_rounds": [f"{r['tag']}-r1" for r in rs if r["i"] == 1],
        "first_round_clumps": [f"{r['tag']}-r1" for r in clump if r["i"] == 1],
    }
    (D / "_burst_all.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("%-7s %-2s %-5s %-4s %-48s %-7s %-4s %-6s %-6s %s" %
          ("run", "r", "sub", "del", "types", "span_ms", "w600n", "fr600", "fpd600", "CLUMP"))
    for r in out["rounds"]:
        if r.get("skip"):
            print("%-7s %-2s %-5s SKIP %s" % (r["tag"], r["i"], r.get("is_sub"), r["skip"]))
            continue
        print("%-7s %-2s %-5s %-4s %-48s %-7s %-4s %-6s %-6s %s" % (
            r["tag"], r["i"], r.get("is_sub"), r.get("deltas_n"), json.dumps(r.get("types"), ensure_ascii=False),
            r.get("span_ms"), r.get("w600", {}).get("n"), r.get("w600", {}).get("frames_in"),
            r.get("w600", {}).get("fpd"), "CLUMP" if r.get("is_clump600") else ""))
    print("\nstats:", json.dumps(out["stats"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
