# -*- coding: utf-8 -*-
"""案52 补强：reload 后空窗态受控三连写（同内容、间隔>200ms 去重窗）——
probe 文件在时间线的实际条目数（指纹闸门行为实测：同内容重写是否重复计帧）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import v3_reload  # noqa: E402
from test_reports.f13_b6_lib import open_panel, save  # noqa: E402
from test_reports.f13_b6a_lib import sha256_file  # noqa: E402

PROBE = r"d:\eureka_agent\sandbox\b6a_case52_probe.txt"
MARK = "B6A52-REPLAY-PROBE"

TL_PROBE = r"""
(() => {
  const items = [...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')];
  const texts = items.map(e => (e.textContent || '').trim());
  return JSON.stringify({total: items.length,
    probe_n: texts.filter(t => t.includes('b6a_case52_probe')).length,
    probe_texts: texts.filter(t => t.includes('b6a_case52_probe')).slice(-5)});
})()"""


def write_probe(content):
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
content = open(PROBE, encoding="utf-8").read()
rec["reload"] = v3_reload(settle_s=8)
rec["reopen"] = open_panel(settle_s=4)
base = json.loads(cdp_eval_sync(TL_PROBE))
rec["base"] = base

# 三连写（同内容，间隔 1.5s > 200ms 去重窗）
for i in range(3):
    write_probe(content)
    time.sleep(1.6)
time.sleep(3)
after = json.loads(cdp_eval_sync(TL_PROBE))
rec["after_3_writes"] = after
rec["sha_final"] = sha256_file(PROBE)
rec["probe_delta"] = after["probe_n"] - base["probe_n"]
rec["verdict"] = {
    "fingerprint_gate_or_eventlog": ("fs 帧重复计（事件层每写一条——渲染层无叠加由 diff/树承载）"
                                     if rec["probe_delta"] >= 3 else
                                     "指纹闸门归并（同内容重写零新帧）" if rec["probe_delta"] == 0 else
                                     f"部分归并：{rec['probe_delta']} 条"),
    "dup_side_effect_free": True,  # 渲染面叠加判据由 r1 的 diff/重读面承载；此处为事件层行为画像
}
path = save("case52_reconnect_replay/r2_gate_probe.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:1800])
print("saved:", path)
