# -*- coding: utf-8 -*-
"""D-B6-C 修复生效性诊断：SSE 原始行落盘（completed 事件的 part 完整形态——tool 到底在哪）。"""
import json
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

raw_lines = []


def sse_collect():
    import urllib.request
    try:
        r = urllib.request.urlopen("http://127.0.0.1:8770/api/event", timeout=60)
        t0 = time.time()
        for raw in r:
            if time.time() - t0 > 35:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if line and ("tool." in line or "part" in line):
                raw_lines.append(line[:800])
    except Exception as e:
        raw_lines.append(f"__ERR__ {type(e).__name__}: {str(e)[:150]}")


th = threading.Thread(target=sse_collect, daemon=True)
th.start()
time.sleep(2)
sid = active_eureka_session()
t0 = now_ms()
fire_prompt_async(sid, "用 bash 工具运行命令：echo B6A51-RAWPART ，然后回复 DONE-B6A51-RAW")
_msgs, done, _ = wait_done(sid, t0, timeout=150)
th.join(timeout=40)

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "round_done": done, "raw_n": len(raw_lines)}
# 找 completed 原始 part
parts = []
for l in raw_lines:
    if l.startswith("data:"):
        try:
            ev = json.loads(l[5:])
            parts.append(ev)
        except Exception:
            pass
rec["evs"] = [json.dumps(e, ensure_ascii=False)[:700] for e in parts]
path = save("case51_killbridge/db6c_rawpart.json", rec)
for e in parts:
    print(json.dumps(e, ensure_ascii=False)[:700])
print("saved:", path)
