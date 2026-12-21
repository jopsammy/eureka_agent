# -*- coding: utf-8 -*-
import time, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp, psutil

for i in range(3):
    t = time.monotonic()
    v = cdp.evaluate("document.getElementsByTagName('*').length", port=9674)
    dt = time.monotonic() - t
    print("eval", i, "nodes", v, "dt_ms", round(dt * 1000, 1))

main = None
for c in psutil.net_connections(kind="inet"):
    if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == 23674:
        main = c.pid
print("main pid", main)
if main:
    for ch in psutil.Process(main).children(recursive=True):
        cl = " ".join(ch.cmdline() or [])
        role = "renderer" if "--type=renderer" in cl else ("gpu" if "--type=gpu" in cl else None)
        if role:
            print(role, "pid", ch.pid, "rss_mb", round(ch.memory_info().rss / 1048576, 1), "threads", ch.num_threads())
    print("main rss_mb", round(psutil.Process(main).memory_info().rss / 1048576, 1))
print("avail_mb", round(psutil.virtual_memory().available / 1048576, 1))
