import json, re, os, sys
run = sys.argv[1]
src = open(r"D:\eureka_agent\kill_eureka_dev.py", encoding="utf-8", errors="replace").read()
res = {}
res["has_IM"] = "/IM" in src
res["has_StopProcess"] = "Stop-Process" in src
res["has_pkill"] = bool(re.search(r"pkill\b", src))
# every taskkill argv must be a /PID form
tk_lines = [l.strip() for l in src.splitlines() if "taskkill" in l and '"' in l and "/PID" not in l and "/F" in l]
res["taskkill_nonpid_argv_lines"] = tk_lines
res["taskkill_pid_argv"] = ('["taskkill", "/PID", str(pid), "/F"]' in src)
res["ok"] = (not res["has_IM"] and not res["has_StopProcess"] and not res["has_pkill"]
             and not tk_lines and res["taskkill_pid_argv"])
json.dump(res, open(os.path.join(run, "static_assertions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))

# lingering sandbox procs
import psutil
rr = json.load(open(os.path.join(run, "sandbox_result.json"), encoding="utf-8"))
tok = rr["token"]
left = []
for p in psutil.process_iter(["pid", "name", "cmdline"]):
    try:
        cmd = " ".join(p.info.get("cmdline") or [])
    except Exception:
        continue
    if tok in cmd:
        left.append([p.info.get("pid"), p.info.get("name")])
print("LINGERING_SANDBOX_PROCS:", left)
json.dump({"token": tok, "lingering": left},
          open(os.path.join(run, "leftover_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# perf summary
def med(path):
    t = open(os.path.join(run, path), encoding="utf-8").read()
    m = re.search(r"median_ms:\s*([0-9.]+)", t)
    return float(m.group(1)) if m else None
b = med("baseline_timing.txt"); a = med("after_timing.txt")
summary = {"baseline_median_ms": b, "after_median_ms": a,
           "speedup_x": round(b / a, 2) if b and a else None,
           "target_ms": 1500, "meets_target": (a is not None and a < 1500)}
json.dump(summary, open(os.path.join(run, "perf_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("PERF_SUMMARY:", json.dumps(summary, ensure_ascii=False))
