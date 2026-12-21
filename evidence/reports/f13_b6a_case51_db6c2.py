# -*- coding: utf-8 -*-
"""D-B6-C 归因第二刀：① 时间线条目 kind 分布（bash trace 帧到场性）
② 桥接 /api/event 透传链 input 空的源头定位（u0_http_bridge.py vs 核原生 SSE）。只读。"""
import json
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# ① 时间线条目 kind/summary 采样（面板开态）
rec["timeline_items"] = cdp_eval_sync(
    r"""(() => {
  const items = [...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')];
  return JSON.stringify({
    n: items.length,
    kinds: items.slice(-40).map(e => e.getAttribute('data-kind') || (e.textContent||'').slice(0, 50))
  });
})()""")

# ② 核原生 SSE 直采（绕过桥接——核 4096 /event？opencode v2 端点=GET /event）
core_lines = []


def core_sse():
    import urllib.request
    try:
        r = urllib.request.urlopen("http://127.0.0.1:4096/event", timeout=10)
        t0 = time.time()
        for raw in r:
            if time.time() - t0 > 5:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if line:
                core_lines.append(line[:300])
    except Exception as e:
        core_lines.append(f"__ERR__ {type(e).__name__}: {str(e)[:150]}")


th = threading.Thread(target=core_sse, daemon=True)
th.start()
th.join(timeout=9)
rec["core_sse_n"] = len(core_lines)
rec["core_sse_head"] = core_lines[:10]

path = save("case51_killbridge/db6c_verdict2.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:2600])
print("saved:", path)
