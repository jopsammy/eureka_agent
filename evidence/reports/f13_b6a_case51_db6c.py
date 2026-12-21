# -*- coding: utf-8 -*-
"""D-B6-C 归因判决实验（案51 R4 承载）：
① blackbox eventTail.channelAlive（GlobalEventStream.isConnected 读取面）
② 桥接 /api/event SSE 直采 8s——bash 工具事件形态（type 前缀 vs TraceAggregator 过滤器）
③ 开面板 → bash 真跑 → 帧增量观测（面板开态三源：timeline/xterm/gate）
证据 → evidence/B6/case51_killbridge/db6c_verdict.json
"""
import json
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import open_panel, panel_snap, save  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

SH = "d:/eureka_agent/sandbox/b6a_case50_run.sh"
PROMPT = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6A51-DB6C"

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# ① channelAlive（连接态）
rec["eventTail_alive"] = cdp_eval_sync(
    "(async () => { try { const s = await window.api.blackbox.getSnapshot();"
    " const tail = (s.snapshot || {}).eventTail || {};"
    " return JSON.stringify({channelAlive: tail.channelAlive, lastEventAt: tail.lastEventAt,"
    " types: tail.types || null, cursor: tail.cursor || null, keys: Object.keys(tail)});"
    " } catch(e) { return JSON.stringify({err: String(e).slice(0,120)}); } })()")

# ② 桥接 SSE 直采（后台线程，8s 窗）
sse_lines = []


def sse_collect():
    import urllib.request
    try:
        r = urllib.request.urlopen("http://127.0.0.1:8770/api/event", timeout=12)
        t0 = time.time()
        for raw in r:
            if time.time() - t0 > 8:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if line:
                sse_lines.append(line[:260])
    except Exception as e:
        sse_lines.append(f"__ERR__ {type(e).__name__}: {str(e)[:150]}")


th = threading.Thread(target=sse_collect, daemon=True)
th.start()

# ③ 开面板 + bash 真跑 + 帧采样（SSE 线程并行采）
rec["open_panel"] = open_panel(settle_s=4)
snap0 = panel_snap()
rec["panel_before"] = {k: snap0.get(k) for k in ("panelOpen", "timelineItems", "xtermTextLen", "xtermRows", "terminalEmpty")}

sid = active_eureka_session()
rec["sid"] = sid
t0 = now_ms()
rec["fire"] = fire_prompt_async(sid, PROMPT)
samples = []
for _ in range(7):
    time.sleep(3)
    s = panel_snap()
    samples.append({k: s.get(k) for k in ("timelineItems", "xtermTextLen", "xtermRows")})
rec["panel_samples"] = samples
th.join(timeout=14)

_msgs, done, _ = wait_done(sid, t0, timeout=200)
rec["round_done"] = done
snapz = panel_snap()
rec["panel_after"] = {k: snapz.get(k) for k in ("panelOpen", "timelineItems", "xtermTextLen", "xtermRows", "terminalEmpty")}

# SSE 事件形态归类
types = {}
for l in sse_lines:
    if l.startswith("data:"):
        try:
            ev = json.loads(l[5:])
            t = ev.get("type") or (ev.get("event") or {}).get("type") or "?"
            types[t] = types.get(t, 0) + 1
        except Exception:
            types["__unparsable__"] = types.get("__unparsable__", 0) + 1
rec["sse_lines_n"] = len(sse_lines)
rec["sse_types"] = dict(sorted(types.items(), key=lambda kv: -kv[1]))
rec["sse_tool_samples"] = [l for l in sse_lines if "tool" in l][:6]
rec["sse_head"] = sse_lines[:8]

path = save("case51_killbridge/db6c_verdict.json", rec)
print(json.dumps({k: rec.get(k) for k in ("eventTail_alive", "panel_before", "panel_samples", "panel_after",
                                          "round_done", "sse_lines_n", "sse_types", "sse_tool_samples")},
                 ensure_ascii=False, indent=1)[:3600])
print("saved:", path)
