# -*- coding: utf-8 -*-
"""D-B6-C 修复生效链：重启桥（restart_bridge 规程）→ bash 真跑 → SSE 实采 tool.success
带 tool+input + 面板 xterm/时间线 bash 帧到场复验。证据 → case51_killbridge/db6c_postfix.json"""
import json
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save  # noqa: E402
from test_reports.f13_b6a_lib import restart_bridge, brg_checkpoint  # noqa: E402

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# ① 重启桥（python 进程——修复即时生效）
rec["restart"] = restart_bridge()
rec["checkpoint_after"] = brg_checkpoint()

# ② SSE 实采（后台）+ bash 真跑（前台）
sse = []


def sse_collect():
    import urllib.request
    try:
        r = urllib.request.urlopen("http://127.0.0.1:8770/api/event", timeout=60)
        t0 = time.time()
        for raw in r:
            if time.time() - t0 > 40:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if line and "tool." in line:
                sse.append(line[:400])
    except Exception as e:
        sse.append(f"__ERR__ {type(e).__name__}: {str(e)[:150]}")


th = threading.Thread(target=sse_collect, daemon=True)
th.start()
time.sleep(2)

snap0 = panel_snap()
rec["panel_before"] = {k: snap0.get(k) for k in ("panelOpen", "timelineItems", "xtermTextLen")}
sid = active_eureka_session()
rec["sid"] = sid
t0 = now_ms()
rec["fire"] = fire_prompt_async(
    sid, "用 bash 工具运行命令：echo B6A51-POSTFIX-PROBE ，然后回复 DONE-B6A51-PF")
_msgs, done, _ = wait_done(sid, t0, timeout=150)
rec["round_done"] = done
th.join(timeout=45)

snapz = panel_snap()
rec["panel_after"] = {k: snapz.get(k) for k in ("panelOpen", "timelineItems", "xtermTextLen")}
rec["xterm_delta"] = (rec["panel_after"]["xtermTextLen"] or 0) - (rec["panel_before"]["xtermTextLen"] or 0)
rec["timeline_delta"] = (rec["panel_after"]["timelineItems"] or 0) - (rec["panel_before"]["timelineItems"] or 0)

# 时间线 bash 条目在场
from test_reports.f13_b5_lib import cdp_eval_sync
rec["timeline_kinds_tail"] = cdp_eval_sync(
    r"""(() => JSON.stringify([...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')]
  .slice(-25).map(e => e.getAttribute('data-kind') || (e.textContent||'').slice(0,40))))()""")

# SSE tool 事件形态（修复后应带 tool+input）
parsed = []
for l in sse:
    if l.startswith("data:"):
        try:
            parsed.append(json.loads(l[5:]))
        except Exception:
            pass
rec["sse_tool_events"] = [{"type": e.get("type"),
                           "tool": (e.get("data") or {}).get("tool"),
                           "input": (e.get("data") or {}).get("input"),
                           "has_result": "result" in (e.get("data") or {})}
                          for e in parsed]

path = save("case51_killbridge/db6c_postfix.json", rec)
print(json.dumps({k: rec.get(k) for k in ("restart", "checkpoint_after", "round_done",
                                          "panel_before", "panel_after", "xterm_delta", "timeline_delta",
                                          "timeline_kinds_tail", "sse_tool_events")},
                 ensure_ascii=False, indent=1)[:3000])
print("saved:", path)
