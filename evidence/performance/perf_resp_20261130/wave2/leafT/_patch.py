p=r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafT\leafT_probe.py"
c=open(p,encoding="utf-8").read()
for lst in ["tool_rows","tool_slow_rows","sub_rows","long_rows"]:
    old='if time.monotonic() > deadline or avail_mb() < 6144:\n                %s.append({"i": i, "aborted": "deadline_or_avail"}); break'%lst
    new='if time.monotonic() > deadline or avail_mb() < 6144 or not core_alive():\n                %s.append({"i": i, "aborted": "deadline_avail_or_core_down"}); break'%lst
    if old in c:
        c=c.replace(old,new); print("patched",lst)
    else:
        print("MISS",lst, "-> has deadline_or_avail?", ('%s.append({"i": i, "aborted": "deadline_or_avail"})'%lst) in c)
open(p,"w",encoding="utf-8").write(c)
