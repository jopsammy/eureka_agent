# MANIFEST — A5 修复 run

| 项 | 值 |
|---|---|
| run | `test_reports/f702/a/a5fix/run-20261126T061045Z/` |
| UTC 窗口 | 2026-11-26T06:10:45Z ~ 06:24:38Z |
| 产品改动 | `modules/模块i_EurekaProkaryon/session/router.py`（唯一） |
| sha256 改前/改后 | `B5028316146983889A3A9D9124F0146A3A034296144A97A5274377DB4086494F` / `110C2C095B60BF66DF93717582152AB9D0988F03F2C2BE8B6311E659195249B9` |
| A5 live 隔离栈 | 专用核 23456（instrumented launcher，零产品改动）+ 专用桥 8796；offset 48 |
| A1 live 隔离栈 | 专用核 23457 + 专用桥 8797；offset 46 |
| provider / model | 真实 provider；模型固定 `deepseek-flash`；key 只读注入，未打印/未落盘 |
| 共享面 | 23336/8770/8779/4096 + 人类 Cherry 23333 **未启/未触/未重启**；f42 offset11 未触 |
| 时间墙 | A5 285s / A1 282s / 冷启动 180s（代码级 Timer → cleanup + `os._exit(97)`） |
| 资源门 | 起栈前 avail ≈ 12.5GB（硬门 6144MB）；结束 ≈ 13.0GB |

## 目录

| 路径 | 内容 |
|---|---|
| `p0_red/` | 改前 RED：最小复现（hung/rounds=0）+ stdout + README |
| `p0_green/` | 修复后 GREEN：同一复现 + 16 线程冷启动单飞探针 |
| `fix/` | `IMPLEMENTATION.md`、`diff_router.patch`、改前/后 sha256、复原/修复副本、diff 生成脚本 |
| `live/a5fix_live.py` | A5 + C1 live 装置（复用 l2 骨架，端口/offset/观测适配） |
| `live/kernel_instrumented.py` | 零产品改动观测核启动器（观测 locked 体；可选 poller 首轮延后） |
| `live/coldstart_live.py` | 确定性冷启动 live 装置（核直建会话 + 首条全局 SSE 触发冷启动） |
| `live/a1reg_live.py` | A1 live 回归装置（l1 骨架，n=21） |
| `live/live/` | A5/C1 主跑证据：`a5.json` / `c1.json` / `summary.json` / `kernel_obs.jsonl` / `cleanup.json` |
| `live/coldstart-forced2/` | 确定性冷启动 live 最终 PASS 证据 + `kernel_obs.jsonl` |
| `live/round-a1reg/` | A1 live `summary.json` / SSE 帧 / DB / 清理 |
| `live/LIVE_RESULTS.md` | live 结果与披露 |
| `regress/{a5,a1,c1,c2,e12}/` | 机制级回归输出与 pytest 日志 |
| `regress/REGRESSION.md` | 回归汇总表 |
| `cleanup/` | `CLEANUP.md` + `cleanup_final.json`（端口/PID/共享面复核） |
| `SUMMARY.md` | 叶闭合报告（返回项 1–7） |

## 装置迭代说明

`live/coldstart/`（OBS 跨 run 复用导致前置污染 → BLOCKED）与 `live/coldstart-forced/`（poller 延后窗口未等足 → 投递 0，属装置等待不足）为过程件；最终有效件 = `live/coldstart-forced2/`（PASS）。保留原文，不删除。
