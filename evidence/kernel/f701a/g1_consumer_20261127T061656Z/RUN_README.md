# F701-a G1=A 消费者侧收口证据索引

| 文件 | 内容 |
|---|---|
| `AUDIT.md` | 桥侧 + 渲染侧链路审计（file:line 调用链、结论） |
| `CHERRY_FOLLOWUPS.md` | 渲染侧 follow-up 清单（只读审计产出，未改 cherry） |
| `red_run.log` | RED 两跑之前臂（3 failed / 1 passed）原文 |
| `green_run.log` | GREEN 原文（4 passed） |
| `regression_run.log` | 未隔离账本的回归（12 failed = 既有账本序列损坏，非本改动） |
| `regression_isolated.log` | 隔离提交账本后的回归（192 passed / 14 subtests） |
| `preexisting_ledger_anomaly.json` | 生产账本重复 sequence=6 的取证 |
| `adapter_20261127T0620Z/` | 适配器（唯一入口）3 case PASS 的证据与 summary.json |
| `adapter_run/` | 预检 BLOCKED（approval_required）的留痕，不构成产品结论 |
| `COMMANDS.md` | 全部命令原文与结果 |
| `SHA256.txt` | 改动文件 / 测试 / 日志 / 报告哈希 |

## 判定（四值）

- 新判据：**PASS**（RED 可红 + GREEN 通过 + 反侧守卫通过）。
- 回归（隔离账本）：**PASS**（192 passed）。
- 未隔离账本：**BLOCKED（环境）** —— 生产账本序列损坏，与本改动无关，转 follow-up。
- 渲染侧：只读审计结论 = 已当终态，reason 区分能力由本次桥侧修复提供；R1/R2/R3 见 `CHERRY_FOLLOWUPS.md`。
