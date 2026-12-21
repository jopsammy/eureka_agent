# -*- coding: utf-8 -*-
"""D-B5-1 r2 分歧归因补采：终态 DOM 块计数（稳定窗口）。"""
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import deleg_count_dom, deleg_zone_dom, subagent_block_dom  # noqa: E402

time.sleep(2)
print('subagent_block_dom:', subagent_block_dom())
print('deleg_count:', deleg_count_dom())
z = deleg_zone_dom()
print('zone found:', z.get('found'), 'items:', len(z.get('items') or []))
