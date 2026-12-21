# -*- coding: utf-8 -*-
"""salvage：16:52 w6 run（G1-G3 绿）证据抢救——主进程日志 + 核侧 + 桥日志窗口重建。

背景：w6_p1p2.json 被后续重跑覆盖（17:10/17:12 阻断态），16:52 绿态详档丢失；
本档从持久层（主进程日志 / 核 DB / 桥日志）抢救可复原部分，丢失面如实登记。
"""
import json, sys, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f20_live\wave")
from wlib import (core_children, core_busy_ids, core_status, db_rows_by_kernel_ids,
                  main_log_json_lines, latest_main_log, p_lines, read_delta, BRIDGE_LOG,
                  ledger_rows, file_size)

OUT = {}
# 16:52 run 的主会话（控制台记录：kernel_sid=ses_eef963d7fffeyU65lJ4URYnI4n，click 16:52:19.6，convergence 0.585s）
SID = "ses_eef963d7fffeyU65lJ4URYnI4n"
OUT["console_record"] = {
    "ts_click": "2026-10-06 16:52:19", "convergence_s": 0.585,
    "presented_frames_n": 666, "paint_entries_n": 2,
    "clock_bridge_offsets_ms": [89080593.225, 89080593.239], "clock_bridge_consistent": True,
    "i8": {"P1-convergence-2s": "red=PASS green=PASS", "P1-onscreen-frame": "red=PASS green=PASS",
           "P2-dual-face": "red=FAIL green=FAIL（委派 DOM 未物化——无入口）"},
    "gate_verdicts": {"G1_P1_visible_convergence": True, "G2_kernel_all_idle": True,
                      "G3_all_human_aborted": True, "G4_P2_dual_face_consistent": False},
    "note": "证据 JSON 被后续重跑覆盖——本行来自执行器控制台记录（时间线在案）",
}

ch = core_children(SID)
OUT["kernel_children"] = [{"id": c["id"], "agent": c["agent"], "created": c["created"]} for c in ch]
busy = core_busy_ids()
OUT["kernel_now"] = {"all_idle": all(c["id"] not in busy for c in ch), "main_idle": SID not in busy,
                     "sampled_at": time.strftime("%H:%M:%S")}
OUT["db_rows"] = db_rows_by_kernel_ids([c["id"] for c in ch])

# 主进程日志：16:52 窗口的 cascade 行 + P1/P2 行（全量重扫，按 timestamp 过滤）
jl = main_log_json_lines(latest_main_log(), 0)
win = [j for j in jl if "16:52:" in str(j.get("timestamp", ""))]
OUT["main_log_window_n"] = len(win)
OUT["cascade_lines"] = [j for j in p_lines(win, "F20-E1 cascade stop")]
OUT["p1_interrupt_lines"] = [j for j in p_lines(win, "P1 governance child interrupt IPC")]
OUT["r1f1_lines"] = [j for j in win if "F20 R1-F1" in str(j.get("message", ""))]

# 桥日志 16:52 窗口
bl = read_delta(BRIDGE_LOG, 0)
w52 = [l for l in bl if l.startswith("2026-10-06 16:52")]
OUT["bridge_window_n"] = len(w52)
OUT["bridge_interrupts"] = [l[:180] for l in w52 if "interrupt" in l and "POST" in l][:12]

with open("w6_salvage_1652.json", "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: (v if not isinstance(v, list) else f"[{len(v)} items]") for k, v in OUT.items()},
                 ensure_ascii=False, indent=1))
