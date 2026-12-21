# F702 残差收尾叶 C · run 装置 Manifest

> run = `test_reports/f702/residual/laneC/run-20261126T090739Z/`
> 判定 = `verdict.md`（待独立复核）；事故 = `meta/cross_branch_incident.md`；EAS = `meta/eas_observation.md`。

## 隔离栈

| 项 | 值 |
|---|---|
| offset | **53**（`test_reports/instances/OFFSET_REGISTRY.md` 领用/释放各一行） |
| 专用核 | port **23453**（prokaryon `start_dev.PROKARYON_SERVER`，独立 truth DB） |
| 专用桥 | port **8809**（`u0_bridge_standalone`，`EUREKA_KERNEL_BACKEND=prokaryon` → 23453） |
| 无 | dev/electron/vite/cdp（纯核+桥+真模型） |
| 模型 | `deepseek:deepseek-flash`（密钥只读注入，不打印/不落盘） |
| 共享面 | 共享核 4096 / 桥 8770 / HSG 8779 / 人类 Cherry 23333 **未触/未重启** |

## 产物

| 路径 | 内容 |
|---|---|
| `r4_live.py` | R-4 A/B 采集装置（`--stop-mode on/off` → 桥 env `EUREKA_TX_REPLAY_STOP_ON_TERMINAL`） |
| `r4-stop-off-before/` `r4-stop-on-after/` | R-4 两臂 summary（cold / steady / 200 / terminal） |
| `r4_compare.json` | R-4 对比（steady p50/p95、cold、首调 p95） |
| `r9/e2live.py` `r9/aggregate.py` | R-9 两臂采集/聚合（offset/墙已参数化，加适配器心跳） |
| `r9_kernel_short.py` | R-9 短段 kernel-only 探针（桥被跨支线事故阻断时的替代取证） |
| `arm-delta-long-d1/d2` `arm-legacy-long-l1/l2` | R-9 long 两臂 n=21 |
| `arm-delta-short-s1` `arm-legacy-short-s1` | R-9 短段（写放大工作负载短段） |
| `stats.json` | R-9 聚合（p50/p95、短段、prereg/纯长写放大、fencing、四值） |
| `evidence/r4-*` `evidence/r9-*` | 适配器证据目录（preflight / phases / resources / stdout / result） |
| `meta/sha256_before.txt` `meta/sha256_after.txt` `meta/sha256_assets_after.txt` | 写前/写后哈希 |
| `unit/terminal_adapter/` | adapter 契约套件证据（31/31 RED + 34/34 GREEN） |
| `arm-legacy-short-s1_STALL_partial` `arm-legacy-short-s1_BRIDGE_BLOCKED` | 未采信的过程证据（STALL / 桥阻断），保留不删 |

## 时间墙 / 资源门 / 清理

- 适配器：`--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref laneC-residual-whole-300 --rss-limit-mb 1024`。
- 脚本内代码级 watchdog（R-4 `WALL_S=115`；R-9 `WALL_S=115/CASE_S=90`；kernel-short `WALL_S=115`）+ 超时 finally 清理。
- 资源门：avail ≥6144MB（起栈前 ~9–15GB）；一次 delta-short 因并发 `avail` 瞬降触发 `BLOCKED(resource_avail_low)`（证据 `evidence/r9-delta-short-s1`），未强行 spawn；恢复后复跑成功。
- 清场：kernel 精确 `taskkill /PID /T /F`；bridge `--stop`（guard path）；收尾 23453/8809 no-listen。

## 判读

- R-4：固定 0.5s SSE 回放空等已移除；steady p95 543→33ms；冷首调残差单列。
- R-9：prereg 写放大 +7.58%/+4.72%（≤10% PASS），首可见 p50 195.8ms（≤424.5 PASS）；纯长 +71.43%/+31.02% 未达 ≤10%，出帕累托 + 推荐口径。
- R-1-b：spawn 显式出现 / 缺省不伪造 / misattributed 不回归。
