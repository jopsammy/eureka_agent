# -*- coding: utf-8 -*-
"""F17 R6 通道 B：R6 run vs 基线（_burst_all.json）对照表 + commit_fpd 判据汇总。

用法：python r6_compare_baseline.py run_YR6A.json [run_YR6OFF.json ...]
产出：r6/_r6_compare.json + 控制台表——逐 run 逐轮：deltas/w600.n/uob/commit_fpd600/
      fpd600/is_clump600；与基线 clump 名单（YG1-r1/YOFF-r1/YD2-r1/YD4OFF-r1）对照；
      判据汇总：修复臂洪峰轮 commit_fpd600 ≥0.2 达成率；消融臂应保留塌缩（承重对照）。
"""
import io
import json
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r4\d")
sys.path.insert(0, str(HERE))
sys.path.insert(0, r"d:\eureka_agent\test_reports\f17_r4\c")
_ORIG_BUFFER = sys.stdout.buffer
import d_d_analyze_burst  # noqa: E402  （模块链各自包装 stdout——保活防 GC 关闭共享 buffer）
_KEEP_REFS = [sys.stdout]
import f17_r4c_analyze  # noqa: E402
_KEEP_REFS.append(sys.stdout)
d_d_analyze_burst.az = f17_r4c_analyze
az = d_d_analyze_burst

sys.stdout = io.TextIOWrapper(_ORIG_BUFFER, encoding="utf-8", errors="replace")
_KEEP_REFS.append(sys.stdout)

BASELINE_CLUMPS = {"YG1": [1], "YOFF": [1], "YD2": [1], "YD4OFF": [1]}
CLUMP_N = az.CLUMP_N if hasattr(az, "CLUMP_N") else 50


def main():
    paths = [Path(a) for a in sys.argv[1:]]
    out = {"runs": [], "summary": {}}
    fix_burst_rounds = 0
    fix_pass_rounds = 0
    abl_burst_rounds = 0
    abl_clump_rounds = 0
    for p in paths:
        if not p.exists():
            p = HERE / p.name
        scan = az.scan(str(p))
        run = {"file": scan["file"], "tag": scan["tag"], "label": scan["label"], "rounds": []}
        for m in scan["rounds"]:
            if m.get("skip"):
                continue
            w6 = m.get("w600") or {}
            row = {
                "i": m["i"], "sub": m["is_sub"], "deltas": m["deltas_n"],
                "w600_n": w6.get("n"), "fpd600": w6.get("fpd"),
                "uob_burst": m.get("uob_in_burst"), "uob_round": m.get("uob_round"),
                "commit_fpd600": m.get("commit_fpd600"),
                "uob_stretched": m.get("uob_in_burst_stretched"),
                "commit_fpd600_stretched": m.get("commit_fpd600_stretched"),
                "reveal_tail_ms": m.get("reveal_tail_ms"),
                "is_clump600": m.get("is_clump600"), "is_burst600": m.get("is_burst600"),
            }
            run["rounds"].append(row)
            is_burst = bool(w6.get("n") and w6["n"] >= CLUMP_N)
            if is_burst and not m["is_sub"]:
                cfpd = m.get("commit_fpd600_stretched")
                if scan["label"].endswith("OFF"):
                    abl_burst_rounds += 1
                    if row["is_clump600"]:
                        abl_clump_rounds += 1
                else:
                    fix_burst_rounds += 1
                    if cfpd is not None and cfpd >= 0.2:
                        fix_pass_rounds += 1
        out["runs"].append(run)
    out["summary"] = {
        "fix_arm_burst_rounds": fix_burst_rounds,
        "fix_arm_commit_fpd_pass": fix_pass_rounds,
        "ablation_arm_burst_rounds": abl_burst_rounds,
        "ablation_arm_clump_rounds": abl_clump_rounds,
        "baseline_clumps": {k: v for k, v in BASELINE_CLUMPS.items()},
        "note": "修复臂判据 = 洪峰轮（w600.n≥%d 非委派）commit_fpd600 ≥0.2；消融臂期望保留塌缩" % CLUMP_N,
    }
    (HERE / "r6").mkdir(exist_ok=True)
    (HERE / "r6" / "_r6_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for run in out["runs"]:
        print(f"== {run['label']} (tag={run['tag']})")
        for r in run["rounds"]:
            print(f"  r{r['i']} sub={int(bool(r['sub']))} del={r['deltas']} w600n={r['w600_n']} "
                  f"fpd={r['fpd600']} uob={r['uob_burst']} cfpd={r['commit_fpd600']} "
                  f"uobS={r['uob_stretched']} cfpdS={r['commit_fpd600_stretched']} tail={r['reveal_tail_ms']} "
                  f"{'CLUMP' if r['is_clump600'] else ''}{' BURST' if r['is_burst600'] else ''}")
    print("== summary:", json.dumps(out["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
