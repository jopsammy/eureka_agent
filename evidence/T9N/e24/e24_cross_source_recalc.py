# -*- coding: utf-8 -*-
"""E24 复算脚本（纯只读）：对 e24_cross_source.json 执行 J1/J2 机器判定。
J1：证伪 (a)——静默窗内 watcher 强度存在 + APP 事件循环延迟分位非 200s 量级。
J2：检验 (b)——第二轮指令发出后 10s 窗内核侧无记录 ⇒ 未送达。
用法：python evidence/T9N/e24/e24_cross_source_recalc.py   （退出码 0 = 判定成立）
"""
import json, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
SRC = Path(__file__).with_name('e24_cross_source.json')
d = json.loads(SRC.read_text(encoding='utf-8'))

fails = []

# ---- J1：证伪 (a) ----
bk = d['blackbox_incident_readings']
rate = bk['watcher_rate_per_s']
elp99 = bk['app_eventloop_delay']['elP99Ms']
# 反事实期望（若 (a) 成立）：窗内 watcher 帧不可能经主进程流动（≈0），且 elP99 应呈 200s 量级
expected_if_a = {'watcher_rate_per_s': 0, 'elP99Ms_ge': 100_000}
j1_refuted = (rate > 0.5) and (elp99 < 1000)
print('J1  (a) 证伪：')
print(f'   反事实期望(若a成立) watcher≈0 / elP99≳{expected_if_a["elP99Ms_ge"]}ms')
print(f'   实测            watcher={rate}/s / elP99={elp99}ms  → 与期望矛盾')
if not j1_refuted:
    fails.append('J1 未证伪 (a)')

# ---- J2：检验 (b) ----
bridge_no_prompt = (d['independent_sources']['bridge_log']['incoming_prompt_post_in_window'] is False)
kernel_lines_zero = (d['independent_sources']['kernel_opencode_log']['lines_between'] == 0)
kernel_user_zero = (d['independent_sources']['kernel_db']['message_table']['user_msgs_in_window'] == 0)
j2_not_delivered = bridge_no_prompt and kernel_lines_zero and kernel_user_zero
print('J2  (b) 检验：')
print(f'   桥窗内入站 prompt POST = {not bridge_no_prompt}（期望窗内应为 True 才算送达）')
print(f'   内核窗内轮次日志行数        = {d["independent_sources"]["kernel_opencode_log"]["lines_between"]}')
print(f'   内核窗内 user 消息数        = {d["independent_sources"]["kernel_db"]["message_table"]["user_msgs_in_window"]}')
print(f'   → 第二轮指令未送达内核：{j2_not_delivered}')
if not j2_not_delivered:
    fails.append('J2 未成立 (b)')

# ---- 现场活测（GREEN 侧对照）----
lr = d['live_reproduction']
print('现场活测对照：')
print(f'   p2_admit_latency_s = {lr["p2_admit_latency_s"]}（≤10s ⇒ J2 断言现场通过，说明稳态可送达）')
print(f'   phenomenon_reproduced = {lr["phenomenon_reproduced"]}')

print()
if fails:
    print('RECALC: FAIL ->', fails)
    sys.exit(1)
print('RECALC: PASS —— J1 (a) 证伪成立；J2 (b)「未送达内核」成立（事故窗）')
sys.exit(0)
