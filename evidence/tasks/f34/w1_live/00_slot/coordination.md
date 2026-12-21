# f34 W1 live — 窗口协同与前置记录

- 授权来源：GL-S5-W1-INFRA 下达的「f34 共享面窗口执行」叶任务（人类已给 S3 自主排程；本轮真 live 零停机）。
- 窗口起止：**2026-11-02 22:46 → 2026-11-02 23:16**（约 30 分钟）。
- 窗口类型：只读 attach 共享核 4096 + 只读观测桥 8770 + 1 个 offset 24 实例；**未重启/未停止/未替换共享核与桥**。
- offset 领用：`offset=24`，计划 vite 5197 / cdp 9357 / api 23357（**申请单写 23557，实测 runtime_ports 为 23357**，以运行期事实面为准）。
- 领用/释放登记：`test_reports/instances/OFFSET_REGISTRY.md`（append：领用行 + 释放行）。

## 前置快照（22:46，pre_snapshot.json）

| 项 | 值 |
|---|---|
| FreePhysicalMemory | 8,118 MB（≥6144 资源门） |
| 4096 LISTEN owner | **34132**（opencode.exe，parent 8348） |
| 8770 LISTEN owner | **12320**（python u0_http_bridge） |
| kernel lease | `state=ready` / `actualPort=4096` / `pid=34132` / `asOf=2026-11-02T22:43:23+08:00` |
| 5197 / 9357 / 23557 | 均 FREE |

## 后置快照（23:16，post_snapshot.json）

| 项 | 值 |
|---|---|
| FreePhysicalMemory | 10,936 MB |
| 4096 LISTEN owner | **34132**（与前置一致） |
| 8770 LISTEN owner | **12320**（与前置一致） |
| 5197 / 9357 / 23357 | 均 FREE（实例已按精确 PID 清理） |

## 偏差与风险登记

1. **api 端口**：申请单写 23557，实际 `23333+24=23357`；preflight 对 23557 的 FREE 判定无意义，但三口实测 `23357` 也是 FREE，不构成撞号。以 `runtime_ports_dev-24.json` 为权威。
2. **f27 写面**：首次 `--selftest-judge` 未带 `--out`，探针默认写入 `test_reports/f27/r9/t3t5/probes/out/_selftest_v4_p2.json`（非锚点文件）。随后以 `--out` 重跑并落本叶证据目录；未改 f27 探针源码。按「不得写 test_reports/f27/**」登记为流程偏差。
3. **探针 id 空间缺陷**：f34_t3 live 路径把 kernel `ses_*` 传给按 DOM id 索引的 `judge_all_descendants_terminal`，导致 `descendants_also_terminal` 假红（详见 `T3/descendants_recheck*.json` 与 `99_closeout/SUMMARY.md`）。
