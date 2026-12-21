# -*- coding: utf-8 -*-
"""D-B6-C 归因终刀：核原生 SSE（4096 /event）采集中并行注入 bash 短回合——
tool.called/success 的原生 input 形态（区分「核原生不带 input」vs「桥接透传丢 input」）。只读。"""
import json
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

core_lines = []


def core_sse():
    import urllib.request
    try:
        r = urllib.request.urlopen("http://127.0.0.1:4096/event", timeout=70)
        t0 = time.time()
        for raw in r:
            if time.time() - t0 > 45:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if line and ("tool" in line or "server" in line or "session.status" in line):
                core_lines.append(line[:500])
    except Exception as e:
        core_lines.append(f"__ERR__ {type(e).__name__}: {str(e)[:150]}")


th = threading.Thread(target=core_sse, daemon=True)
th.start()
time.sleep(2)

sid = active_eureka_session()
t0 = now_ms()
fire_prompt_async(sid, "用 bash 工具运行命令：echo B6A51-NATIVE-INPUT-PROBE ，然后回复 DONE-B6A51-NI")
_msgs, done, _ = wait_done(sid, t0, timeout=150)
th.join(timeout=50)

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "sid": sid, "round_done": done,
       "core_tool_lines": core_lines}
tool_lines = [l for l in core_lines if "tool." in l]
rec["tool_called_forms"] = [l for l in tool_lines if "called" in l][:4]
rec["tool_success_forms"] = [l for l in tool_lines if "success" in l or "failed" in l][:4]
rec["n_tool_lines"] = len(tool_lines)

path = save("case51_killbridge/db6c_verdict3_native.json", rec)
print(json.dumps({"round_done": done, "n_tool_lines": len(tool_lines),
                  "called": rec["tool_called_forms"], "success": rec["tool_success_forms"]},
                 ensure_ascii=False, indent=1)[:2600])
print("saved:", path)
