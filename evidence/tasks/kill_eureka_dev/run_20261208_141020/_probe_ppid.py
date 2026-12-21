import time, psutil
pids = psutil.pids()
print("pids_count", len(pids))
# targeted ppid for all
t = time.time(); ok = 0
for pid in pids:
    try:
        psutil.Process(pid).ppid(); ok += 1
    except Exception:
        pass
print("targeted_ppid_all_ms", round((time.time()-t)*1000,1), "ok", ok)
# targeted name+exe+cmdline for all (worst case)
t = time.time(); ok2 = 0
for pid in pids:
    try:
        pr = psutil.Process(pid); pr.name()
    except Exception:
        pass
print("skip")
# process_iter oneshot trick?
t = time.time(); n = 0
for p in psutil.process_iter(["pid", "ppid", "name"], ad_value=None):
    n += 1
print("iter_ppid_name_ms", round((time.time()-t)*1000,1), "n", n)
