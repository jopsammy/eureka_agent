# -*- coding: utf-8 -*-
"""案52 补强二：时间线条目文本格式勘察（判别指纹闸门归并 vs 渲染不含 path）。只读。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

txt = cdp_eval_sync(
    r"""(() => JSON.stringify([...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')]
  .slice(-20).map(e => ({kind: e.getAttribute('data-kind'), text: (e.textContent||'').trim().slice(0,90)}))))()""")
rec = {"items": json.loads(txt)}
path = save("case52_reconnect_replay/r2b_timeline_texts.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:2400])
print("saved:", path)
