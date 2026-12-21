# -*- coding: utf-8 -*-
"""f13 B6C 案49 · 超限：多窗口语义（Electron 多窗口或形式化登记）。
CDP /json 列 targets → page 型 target 判真实窗口；单窗口环境 → 形式化登记
「单窗口环境不可测 + 原因 + 影响 + 单窗口等价面已测项（B5 案33/35 指针）」。
证据 → evidence/B6/case49_multiwindow/
"""
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import save  # noqa: E402

tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
pages = [t for t in tabs if t.get("type") == "page"]
real_pages = [p for p in pages if (p.get("url") or "").strip()]

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "targets_n": len(tabs),
       "pages": [{"title": p.get("title"), "url": (p.get("url") or "")[:80]} for p in pages],
       "real_window_pages_n": len(real_pages)}

rec["multi_window_testable"] = len(real_pages) >= 2
if not rec["multi_window_testable"]:
    rec["formal_registration"] = {
        "conclusion": "当前不可测（单窗口环境）",
        "reason": ("dev 实例仅 1 个真实窗口 page target（Cherry 主窗）；无第二 BrowserWindow 可开"
                   "（无「新窗口」产品入口；CDP targets 中其余为空白 page/service_worker 非真实窗口）"),
        "impact": ("多窗口并发语义（两窗口各自的面板 store/gate/会话状态独立性、跨窗口信号路由）"
                   "未获实机验证——理论风险：模块8 idePanelStore 为渲染进程单例，若未来开第二窗口"
                   "各窗口独立渲染进程，状态天然隔离；同进程多窗口（webContents 复用）形态工程未出现"),
        "equivalent_faces_covered": [
            "B5 案33（D-B5-3a 并发注入：两会话并行 + 状态互不覆盖）",
            "B5 案35（D-B5-3c 双任务并发：任务互不串台）",
            "B6 案44（多 root/gov-block 独立性——DOM 语义面）",
        ],
        "verdict_three_value": "当前不可判定（环境不可测，形式化登记）",
    }
    rec["verdict"] = "当前不可判定（单窗口环境不可测——形式化登记 + 等价面指针）"
else:
    rec["note"] = "发现 ≥2 真实窗口——补充窗口独立性采样（gate/panel/会话）"
    rec["verdict"] = "待补测"

path = save("case49_multiwindow/r1.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:1800])
print("saved:", path)
