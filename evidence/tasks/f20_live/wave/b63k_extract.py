# -*- coding: utf-8 -*-
"""b63k 样本抽取器（只读）：从 b63k_<ts>.json 汇总每轮 t_conv/相位/污染。"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    files = sorted(glob.glob(os.path.join(HERE, "b63k_*.json")))
    rows = []
    for fp in files:
        base = os.path.basename(fp)
        # 只取整案文件（b63k_<ts>.json），跳过 per-round b63k_rN_<ts>.json
        stem = base[:-5]
        parts = stem.split("_")
        if len(parts) >= 3 and parts[1].startswith("r") and parts[1][1:].isdigit():
            continue
        try:
            j = load(fp)
        except Exception as e:
            print("LOADERR", base, e)
            continue
        ts = j.get("run_ts") or base
        for r in (j.get("rounds") or []):
            if not r.get("click"):
                continue
            mb2 = r.get("mb2") or {}
            g1 = (r.get("verdicts") or {}).get("G1") or {}
            rows.append({
                "file": base, "run_ts": ts, "round": r.get("round"),
                "phase": r.get("phase_wait_s"), "fail": r.get("fail"),
                "t_conv": mb2.get("t_conv"), "stall": mb2.get("stall_s"),
                "mb1_ms": g1.get("mb1_dt_ms"), "mb1_ok": g1.get("mb1_ok"),
                "line": g1.get("mb2_line"),
                "pollution": bool(r.get("pollution")),
                "foreign": (r.get("excl_mid") or {}).get("foreign_busy"),
                "f21_new": (r.get("excl_mid") or {}).get("f21_new_n"),
                "children": len(r.get("task_children") or []),
                "gov": bool(r.get("gov_child")),
                "frames": (r.get("i7", {}).get("frames") or {}).get("presented_n"),
                "mb3": (r.get("verdicts") or {}).get("MB3"),
                "mb4": (r.get("verdicts") or {}).get("MB4"),
                "mb6": (r.get("verdicts") or {}).get("MB6"),
                "aborted": bool(j.get("aborted_budget")),
                "elapsed": j.get("elapsed_s"),
            })
    rows.sort(key=lambda x: (x["run_ts"], x["round"]))
    print("%-34s %-4s %-5s %-7s %-7s %-6s %-6s %-5s %-9s %-7s %s" % (
        "file", "rnd", "phase", "t_conv", "stall", "mb1ms", "poll", "fr(ign)", "children", "frames", "line/fail"))
    clean = []
    for x in rows:
        print("%-34s %-4s %-5s %-7s %-7s %-6s %-6s %-5s %-9s %-7s %s" % (
            x["file"], x["round"], x["phase"], x["t_conv"], x["stall"], x["mb1_ms"],
            "Y" if x["pollution"] else "n", x["foreign"], x["children"], x["frames"],
            x["line"] or x["fail"]))
        if x["t_conv"] is not None and not x["pollution"]:
            clean.append(x)
    allv = [x for x in rows if x["t_conv"] is not None]
    print("\n--- clean samples (t_conv) n=%d ---" % len(clean))
    print([x["t_conv"] for x in clean])
    print("--- all samples (t_conv) n=%d ---" % len(allv))
    print([x["t_conv"] for x in allv])

    def stats(vals):
        if not vals:
            return None
        vals = sorted(vals)
        n = len(vals)
        def pct(p):
            if n == 1:
                return vals[0]
            k = (n - 1) * p
            f = int(k)
            c = min(f + 1, n - 1)
            return round(vals[f] + (vals[c] - vals[f]) * (k - f), 3)
        return {"n": n, "p50": pct(0.5), "p95": pct(0.95), "min": min(vals),
                "max": max(vals), "mean": round(statistics.mean(vals), 3)}

    print("clean stats:", stats([x["t_conv"] for x in clean]))
    print("all   stats:", stats([x["t_conv"] for x in allv]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
