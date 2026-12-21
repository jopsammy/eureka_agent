import time, psutil
t0 = time.time()
names = {}
for p in psutil.process_iter(["pid", "ppid", "name"]):
    try:
        names[p.info["pid"]] = (p.info.get("name") or "").lower()
    except Exception:
        pass
t1 = time.time()
def is_cand(n):
    return (n.startswith(("python", "node", "electron", "bun", "deno")) or "cherry" in n)
sub = [pid for pid, n in names.items() if is_cand(n)]
print("total_procs", len(names))
print("candidate_subset", len(sub))
print("phase1_pidppidname_ms", round((t1 - t0) * 1000, 1))
t2 = time.time()
ok = 0
err = {}
for pid in sub:
    try:
        pr = psutil.Process(pid)
        _ = pr.exe(); _ = pr.cmdline(); ok += 1
    except Exception as e:
        err[type(e).__name__] = err.get(type(e).__name__, 0) + 1
t3 = time.time()
print("phase2_ok", ok, "phase2_ms", round((t3 - t2) * 1000, 1),
      "per_proc_ms", round((t3 - t2) * 1000 / max(1, len(sub)), 2))
print("phase2_errors", err)
print("candidate_names_sample", sorted(set(names[pid] for pid in sub))[:20])
