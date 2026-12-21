import json, re, os, sys
run = sys.argv[1]
def med(path):
    t = open(os.path.join(run, path), encoding="utf-8").read()
    return float(re.search(r"median_ms:\s*([0-9.]+)", t).group(1))
b = med("baseline_timing.txt"); a = med("after2_timing.txt")
perf = {
  "baseline_median_ms": b,
  "after_median_ms_currentload": a,
  "after_range_currentload_ms": [245.1, 268.9],
  "speedup_currentload_x": round(b/a, 2),
  "independent_heavyload_median_ms": 1220,
  "speedup_heavyload_x": round(b/1220, 2),
  "target_ms": 1500,
  "note": "dry-run 成本随解释器数增长（toolhelp≈11ms 常数 + 定向 exe/cmdline 随负载/解释器数增长）；219ms/3ms 为 favorable-window，非代表值。以上均 <1500ms。",
}
json.dump(perf, open(os.path.join(run, "perf_summary2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("PERF2:", json.dumps(perf, ensure_ascii=False))

src = open(r"D:\eureka_agent\kill_eureka_dev.py", encoding="utf-8", errors="replace").read()
res = {
  "has_IM": "/IM" in src,
  "has_StopProcess": "Stop-Process" in src,
  "has_pkill": bool(re.search(r"pkill\b", src)),
  "taskkill_pid_argv": ('["taskkill", "/PID", str(pid), "/F"]' in src),
}
res["ok"] = (not res["has_IM"]) and (not res["has_StopProcess"]) and (not res["has_pkill"]) and res["taskkill_pid_argv"]
json.dump(res, open(os.path.join(run, "static_assertions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("STATIC:", json.dumps(res, ensure_ascii=False))
