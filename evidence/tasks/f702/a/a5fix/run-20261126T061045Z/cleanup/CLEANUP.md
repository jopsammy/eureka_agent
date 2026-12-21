# 清场 / 隔离证据

> `cleanup/cleanup_final.json`（机器生成）+ `live/live/cleanup.json` + `live/round-a1reg/summary.json.cleanup` + `live/coldstart-forced2/coldstart_live.json.cleanup`

## 自身实例

| run | kernel PID | bridge | 清场方式 | 端口复核 |
|---|---|---|---|---|
| A5 live（23456/8796） | 13768 | guard 23780 / bridge 25624 | `taskkill /PID 13768 /T /F` + `u0_bridge_standalone --stop`（guard path）rc=0 | 23456/8796 **FREE** |
| A1 live（23457/8797） | 9372 | guard 22640 / bridge 21892 | `taskkill /PID 9372 /T /F` + `--stop` rc=0 | 23457/8797 **FREE** |
| 冷启动 live（23456） | 15868 | 未启桥 | `taskkill /PID 15868 /T /F` | 23456 **FREE** |

- 上述 PID 事后复核：**全部 gone**（`own_pids_still_alive=[]`）。
- 无遗留 `python.exe` 命令行匹配本 run / kernel_instrumented / 23456 / 23457 / 8796 / 8797 / coldstart。
- 清场**只按自身 PID 树**；未按进程名匹配，未触碰他路进程。

## 共享面（全程未启、未触、未重启）

| 端口 | 运行前 | 运行后 |
|---|---|---|
| 4096（旧核） | free | free |
| 8770 / 8779（共享桥/HSG） | INUSE（他方） | INUSE（他方，owner 未变） |
| 23336（共享核） | INUSE（他方） | INUSE（他方，owner 未变） |
| 23333（人类 Cherry） | free | free |

## offset 登记

`test_reports/instances/OFFSET_REGISTRY.md` 已追加：48（A5 live）/ 46（A1 live）**领用 + 释放**各一行，含端口、证据路径与清理方式。

## 资源

- 起栈前 `avail ≥ 12.5GB`（硬门 6144MB）；结束 `avail ≈ 13.0GB`。
- 代码级时间墙：A5 整轮 285s（watchdog → cleanup + `os._exit(97)`）；A1 282s；冷启动 180s；均未触发。
