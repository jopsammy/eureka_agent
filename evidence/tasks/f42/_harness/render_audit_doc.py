#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Render _ledger/SCRIPT_DISCIPLINE_AUDIT.md from _audit_raw.json + curated facts.

Pure file IO (no subprocess, no unbounded loop). Walled by run_with_wall(60).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _harness.deadline import run_with_wall  # noqa: E402

F42 = Path(r"D:\eureka_agent\test_reports\f42")
RAW = F42 / "_ledger" / "_audit_raw.json"
DOC = F42 / "_ledger" / "SCRIPT_DISCIPLINE_AUDIT.md"

# --- curated: files this task refactored (code-level wall + summary) ----------
REFACTORED = {
    "mdlt/w1_prompt_adapter.py": ("400", "len(rows)"),
    "mdlt/w2_stream_sync_adapter.py": ("400", "len(rows)"),
    "mdlt/w3_session_view_adapter.py": ("2400", "len(rows)"),
    "mdlt/w3_session_view_rerun.py": ("2400", "len(out)"),
    "mdlt/w4_chrome_adapter.py": ("2400", "len(rows)"),
    "mdlt/w4_shell_adapter.py": ("2400", "len(rows)"),
    "mdlt/w5_dialog_adapter.py": ("2400", "len(rows)"),
    "mdlt/w6_crosscut_adapter.py": ("2400", "len(rows)"),
    "mdlt/w7_ime_adapter.py": ("700", "len(rows)"),
    "mdlt/run_baseline_via_adapter.py": ("2400", "len(flat)"),
    "mdlt/harness/runner.py": ("300*", "len(results)"),
}
REFACTORED_NOTE = (
    "—（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止）"
)
BASELINE = {
    "_harness/deadline.py": "本任务基建：Deadline/watchdog/run_with_wall，自带硬墙",
    "_harness/audit_scripts.py": "本任务基建：静态审计扫描，外层 run_with_wall(90)",
    "_harness/render_audit_doc.py": "本任务基建：文档渲染，外层 run_with_wall(60)",
}

WALL_ORDER = {"adapter": 0, "harness": 1, "script": 2, "generator": 3,
              "probe": 4, "evidence": 5, "historical-run": 6, "lib": 7}


def load_rows():
    d = json.loads(RAW.read_text(encoding="utf-8"))
    return d


def render_table(rows):
    out = []
    out.append("| 文件 | 类型 | 墙判定 | 缺什么 | 风险 |")
    out.append("|---|---|---|---|---|")

    def key(r):
        p = r["path"]
        is_ref = p in REFACTORED or p in BASELINE
        return (0 if is_ref else 1, WALL_ORDER.get(r["kind"], 9), p)

    for r in sorted(rows, key=key):
        if "error" in r:
            out.append("| `%s` | — | 读取失败 | %s | — |" % (r["path"], r["error"]))
            continue
        p = r["path"]
        if p in REFACTORED:
            wall = "有墙(代码级·已改造)"
            miss = REFACTORED_NOTE
        elif p in BASELINE:
            wall = "有墙(代码级·基建)"
            miss = "—（" + BASELINE[p] + "）"
        else:
            wall = r["wall"]
            miss = "、".join(r["missing"]) if r["missing"] else "—"
        risk = r["risk"]
        if p.endswith("f42_bridge_8774.py"):
            risk = "高（本次事故脚本）"
        out.append("| `%s` | %s | %s | %s | %s |"
                   % (p, r["kind"], wall, miss, risk))
    return "\n".join(out)


def render_refactor_list():
    out = ["| 文件 | WALL_S 默认 | iterations 字段 | 改动 |", "|---|---|---|---|"]
    for f, (wall, it) in REFACTORED.items():
        change = ("加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；"
                  "写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；"
                  "`WALL_S` 可由 env `F42_WALL_S` 覆盖")
        if f.endswith("runner.py"):
            change = ("`main` 外层 `run_with_wall(..., RUNNER_WALL)`；summary 加 "
                      "`deadline_s/iterations/wall_ms/runner_wall_s`；`--self-test`；"
                      "`RUNNER_WALL=env F42_WALL_S or F42_RUNNER_WALL_S`")
        out.append("| `%s` | %s | `%s` | %s |" % (f, wall, it, change))
    out.append("| `_harness/deadline.py` | — | — | 新建共享助手（Deadline/watchdog/run_with_wall/supervise + 自测） |")
    out.append("| `_harness/audit_scripts.py` | 90 | — | 新建静态审计扫描（本表中数据来源） |")
    out.append("| `_harness/render_audit_doc.py` | 60 | — | 新建本文档渲染器 |")
    return "\n".join(out)


def main():
    d = load_rows()
    rows = d["rows"]
    wc = d["wall_counts"]
    rc = d["risk_counts"]
    total = d["total"]
    f42_py = sum(1 for r in rows if not r["path"].startswith("<TEMP>"))
    temp_py = total - f42_py

    parts = []
    parts.append("# f42 脚本纪律审计（SCRIPT_DISCIPLINE_AUDIT）")
    parts.append("")
    parts.append("> 2026-11-27 · f42 支线 7D-1（脚本纪律改造叶）。")
    parts.append("> 依据：`_ledger/SCRIPT_DISCIPLINE.md`（7C-1 事故后立）+ AGENTS §4.16「代码级时间墙」。")
    parts.append("> 只读审计 + 最小侵入改造；本任务只写 `test_reports/f42/**`，未改产品代码。")
    parts.append("")
    parts.append("## 一、审计统计")
    parts.append("")
    parts.append("| 指标 | 数值 |")
    parts.append("|---|---|")
    parts.append("| 扫描 .py 总数 | **%d**（仓内 f42=%d + `%%TEMP%%\\opencode\\f42_*.py`=%d） |"
                 % (total, f42_py, temp_py))
    parts.append("| 有墙(代码级) | %d |" % wc.get("有墙(代码级)", 0))
    parts.append("| 有墙(协作式) | %d |" % wc.get("有墙(协作式)", 0))
    parts.append("| 仅外部 timeout（=不足） | %d |" % wc.get("仅外部timeout", 0))
    parts.append("| 无墙 | %d |" % wc.get("无墙", 0))
    parts.append("| N/A（库/被导入模块） | %d |" % wc.get("N/A(库)", 0))
    parts.append("| 风险高 / 中 | %d / %d |" % (rc.get("高", 0), rc.get("中", 0)))
    parts.append("| 本任务已改造 | **11**（10 个 MDLT 适配器 + harness/runner 入口） |")
    parts.append("")
    parts.append("> 判定口径：`有墙(代码级)` = 线程/Timer/watchdog/`run_with_wall`；"
                 "`仅外部timeout` = 只有 `subprocess.run(timeout=)`/`Popen.wait(timeout)`"
                 "（按纪律不得单独作为时间墙）；`无墙` = 皆无；`协作式` = deadline 变量 + 每轮 check。")
    parts.append("")
    parts.append("## 二、审计表（逐文件）")
    parts.append("")
    parts.append("> `WALL = 有墙(代码级)` / `COOP = 有墙(协作式)`；"
                 "本表由 `_harness/audit_scripts.py` 静态生成，"
                 "「缺什么」按 summary 字段（deadline_s/wall_ms/iterations）、"
                 "无界 while/迭代上限、finally 清理三类判定。")
    parts.append("")
    parts.append(render_table(rows))
    parts.append("")
    parts.append("## 三、改造清单")
    parts.append("")
    parts.append(render_refactor_list())
    parts.append("")
    parts.append("> 设计取舍：适配器多为「批量编排 + `subprocess.run(timeout=)`」形态，"
                 "外部 timeout 已在超时**杀掉子进程**（不产生孤儿）。本轮最小侵入做法 = "
                 "在 `main()` 外层加**整体硬墙**（`run_with_wall` 用 daemon `threading.Timer`，"
                 "超时 `os._exit(124)`），并让每个适配器支持 `--self-test`（不驱动 TUI，"
                 "仅证明墙）与 `F42_WALL_S` 覆盖（供 1ms 红先证）。单轮真正的墙仍是"
                 "`subprocess.run(timeout=)` + runner 的 per-case deadline（≤120s）；"
                 "整体硬墙是**防挂死上限**（多批聚合脚本整轮本就 >300s，pre-existing "
                 "`--approved-overrun`）。")
    parts.append("")
    parts.append("## 四、验证证据")
    parts.append("")
    parts.append("### 4.1 共享助手自测（红先证，`_harness/deadline.py`）")
    parts.append("")
    parts.append("命令：`python test_reports/f42/_harness/deadline.py`")
    parts.append("")
    parts.append("```")
    parts.append("[green] no false raise: iterations=3 wall_ms=31.4")
    parts.append("[red-coop] DeadlineExceeded after wall_ms=54.3")
    parts.append("[red-hard] child rc=124 wall_ms=2074.7 -> OK")
    parts.append('{"selftest": "PASS", "wall_ms": 2160.4, "deadline_s": 5.0}')
    parts.append("```")
    parts.append("")
    parts.append("- GREEN：正常短任务不误抛。")
    parts.append("- RED-coop：0.05s 协作式墙，忙轮询 `check()` 必抛 `DeadlineExceeded`。")
    parts.append("- RED-hard：子进程内 `time.sleep(10)` 套 2s 硬墙 → 子进程 rc=124、"
                 "约 2.07s 退出（阻塞 sleep 无法被协作中断时，Timer 硬墙生效）。")
    parts.append("")
    parts.append("### 4.2 三个代表脚本 · 绿灯自测（不驱动 TUI）")
    parts.append("")
    parts.append("命令：`python <script> --self-test`（w1 适配器 / w4_shell 批量适配器 / harness runner）")
    parts.append("")
    parts.append("```")
    parts.append('{"self_test": "PASS", "deadline_s": 400.0, "iterations": 0, "wall_ms": 51.2}')
    parts.append('{"self_test": "PASS", "deadline_s": 2400.0, "iterations": 0, "wall_ms": 51.1}')
    parts.append('{"self_test": "PASS", "deadline_s": 300.0, "iterations": 0, "wall_ms": 51.5}')
    parts.append("GREEN rc=(0,0,0) total_ms=524")
    parts.append("```")
    parts.append("")
    parts.append("### 4.3 红先证：把墙人为设成 1ms（`F42_WALL_S=0.001`）必须 fail-fast")
    parts.append("")
    parts.append("```")
    parts.append("[wall] self-test exceeded 0.001s -> hard exit(124)   # w1_prompt_adapter")
    parts.append("[wall] self-test exceeded 0.001s -> hard exit(124)   # w4_shell_adapter")
    parts.append("RED-1ms rc=(124,124,0) ms=(128,114,204)")
    parts.append("# runner 首跑因读 F42_RUNNER_WALL_S 未命中 -> 补 F42_WALL_S 回退后复测：")
    parts.append("[wall] self-test exceeded 0.001s -> hard exit(124)")
    parts.append("RED-1ms runner rc=124 ms=140")
    parts.append("```")
    parts.append("")
    parts.append("结论：墙为 1ms 时三脚本全部在 ~0.1–0.2s 内以 rc=124 fail-fast，未挂死；"
                 "正常默认墙下自测 rc=0。红先证成立。")
    parts.append("")
    parts.append("## 五、未改造项及理由")
    parts.append("")
    parts.append("最低覆盖范围（`mdlt/**` 全部适配器 + `harness` 入口 + `wiring/**` 全部脚本）"
                 "已全部完成：")
    parts.append("")
    parts.append("- `mdlt/*_adapter.py`（w1–w7）、`run_baseline_via_adapter.py`、"
                 "`w3_session_view_rerun.py`：10 个适配器已加墙+summary。")
    parts.append("- `mdlt/harness/runner.py`：harness 入口已加整体硬墙+summary（其 per-case "
                 "deadline 与 `PtyDriver` 墙已存在）。")
    parts.append("- `wiring/**`：**无 .py 脚本**（仅 .md/.json 与 evidence 子目录），"
                 "故「wiring 全部脚本」为空集，无需改造。")
    parts.append("")
    parts.append("其余未改造项（按目录归类，理由如下）：")
    parts.append("")
    parts.append("| 范围 | 数量 | 现状 | 未改造理由 / 处置 |")
    parts.append("|---|---|---|---|")
    parts.append("| `phase1/**` 探针（_CHERRY / _LIVE / _GROUP / p1_0） | 49 | "
                 "40 仅外部timeout、9 无墙 | Phase1 期一次性历史探索探针（回放/诊断/构建），"
                 "非 `mdlt` 适配器/harness 入口；多为一次性已执行。**重跑前须先套 "
                 "`_harness/deadline.py`**；本轮不逐一改写以免扰动历史证据。 |")
    parts.append("| `mdlt/build_coverage.py` / `build_reports.py` / `_w2_update_defects.py` | 3 | "
                 "无墙（纯文件 IO，无子进程/无循环） | 报告/清单生成器，挂死风险低；非适配器/harness 入口。 |")
    parts.append("| `mdlt/recipes/scenarios/_gen_scenarios.py` | 1 | 无墙 | 剧本生成器，一次性。 |")
    parts.append("| `mdlt/runs/**` 内脚本 | 5 | 无墙 | run-scoped 历史证据产物，应保持原样（证据不可变）。 |")
    parts.append("| `evidence/**` | 3 | 1 仅外部timeout、2 无墙 | 历史证据采集脚本。 |")
    parts.append("| `semantics/_gen_gaps.py` | 1 | 无墙 | 一次性 gap 生成器。 |")
    parts.append("| `tier1_ablation/setup_and_measure.py` | 1 | 仅外部timeout | 单次测量脚本。 |")
    parts.append("| `%TEMP%\\opencode\\f42_*.py` | 6 | 5 无墙、1 协作式 | 仓外一次性临时探针，不入仓、不改写。"
                 "其中 **`f42_bridge_8774.py` = 本次违规事故脚本**（无墙 server，任务取消后滞留 8774，"
                 "已由主线程按 PID 清除）；**建议不再复用并删除**。 |")
    parts.append("")
    parts.append("## 六、其它潜在挂死点（勘察结论）")
    parts.append("")
    parts.append("1. **适配器外部 timeout 语义**：`subprocess.run(timeout=320/330/340)` 已在超时杀子进程，"
                 "但它是「第二层」。本轮已加整体硬墙覆盖非子进程 hang；未把 `subprocess.run` "
                 "替换为 `supervise()`（Timer 杀子）——因 `subprocess.run` 自身已杀子且孤儿风险低，"
                 "列为可选强化项。")
    parts.append("2. **无墙探针**：`phase1/_GROUP/_gate_check.py`、`_LIVE/tools/b2_input_latency.py`、"
                 "`r2_registry.py`、`s2_registry.py`、`v2_paste_ime.py`、`p1_5/landing/_meta_check.py` "
                 "等**无墙**；若被重跑可能挂，已要求重跑前套 `deadline.py`。")
    parts.append("3. **有界但长**：`w3_session_view_rerun.py` 的 `for attempt in range(6)` + "
                 "`while a < FLOOR+300 and waited < 20` 均有界（已确认）。")
    parts.append("4. **PTY / replay**：`PtyDriver.close()` 的 grace 循环有界；`ReplayServer` "
                 "gate 等待上限 20s、keepalive 由 `_stop` 终止——均非无界。")
    parts.append("5. **网络调用**：f42 内仅 `evidence/p0_drive.py` 用 `urlopen(..., timeout=15)`；"
                 "**未发现 httpx / requests 无超时调用**。")
    parts.append("6. **多批聚合脚本整轮 >300s**：为设计使然（每批 `--whole-timeout-s 290`、"
                 "per-case 90–120s，`--approved-overrun` 既有授权）；整体硬墙仅作防挂死上限，"
                 "非单轮时限。")
    parts.append("")
    parts.append("## 七、未闭合 / 边界")
    parts.append("")
    parts.append("- 本审计为**静态扫描**（`audit_scripts.py`）；未对每个脚本做真实驱动复跑"
                 "（避免并发起多实例/端口冲突，且多数为历史一次性件）。改造脚本的「真跑」"
                 "行为不变（仅在入口外包墙），已用 `--self-test` + 1ms 红先证证明墙生效。")
    parts.append("- `rg` 级「无限重试 / 无超时 httpx」检索未命中（见 §六-5）。")
    parts.append("- 本任务自身脚本（deadline/audit/render）均带代码级墙，"
                 "单条命令 ≤120s、整轮 ≤300s，临时进程按 PID 清理（本次 red-first 不产生子进程孤儿）。")
    parts.append("")
    parts.append("## 八、复算命令")
    parts.append("")
    parts.append("```")
    parts.append("python test_reports/f42/_harness/deadline.py")
    parts.append("python test_reports/f42/_harness/audit_scripts.py")
    parts.append("python test_reports/f42/_harness/render_audit_doc.py")
    parts.append("python test_reports/f42/mdlt/w1_prompt_adapter.py --self-test")
    parts.append('$env:F42_WALL_S="0.001"; python test_reports/f42/mdlt/w1_prompt_adapter.py --self-test  # expect rc=124')
    parts.append("```")
    parts.append("")

    DOC.write_text("\n".join(parts), encoding="utf-8")
    print(json.dumps({"wrote": str(DOC), "rows": len(rows),
                      "wall_counts": wc, "risk_counts": rc}, ensure_ascii=False))


if __name__ == "__main__":
    run_with_wall(main, 60, label="render_audit_doc")
