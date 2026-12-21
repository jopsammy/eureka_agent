# GB-A1 · channel A static · known_diffs（vs f24 R-00 / f24 channelA）

> 产出：GB-A1 静态叶（2026-11-07）。**只写 `test_reports/f24gb/channelA/static/**`。**
> 口径：执行判定 = F40 六值（PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT）。**known-red / known-flake 不等于产品绿，也不强行改绿。**

## 一、FAIL 逐条（4）

| 片 | 六值 | 计数 | 归因（D-T） | owner | 失效条件 |
|---|---|---|---|---|---|
| L0-a | FAIL | collected 114 / 109P+5F | **D-T5 契约漂移**：`tests/contract/blackbox` snapshot 样本 `schemaVersion='1.8.0'`，schema const 已 `1.9.0`（`'1.9.0' was expected`）。f24 历史 9F → 现 5F（漂移缩小，同类） | module10/test（blackbox fixtures） | 样本更新至 1.9.0 |
| L2-c-1 | FAIL | collected 114 / 109P+5F | **D-T5**：同 L0-a（`tests/contract` 复用） | module10/test | 同上 |
| L1-a-1 | FAIL | 281P+1F (+14 subtests) | **D-T5 路由冻结漂移**：`test_u0_blackbox.py::TestRouteFreeze::test_existing_17_routes_frozen_verbatim` 期望 35 路由，实际 38（冻结后新增 3 条）。f24 历史 12F → 现 1F | module0/test | 路由冻结断言更新到 38 |
| L0-d-pyguards | FAIL(flake→rerun PASS) | collected 42 / 41P+1F | **D-T4 Windows 临时目录清理竞态**：`test_bridge_supervisor.py::test_attach_refreshes_stale_sidecar_r9b` 在 `TemporaryDirectory` cleanup 抛 `WinError 145 目录不是空的`；**单文件重跑 PASS**（`evidence/L0_supervisor_rerun`）——非产品红 | f39/f34 test owner | tempdir 清理加固/隔离 |

## 二、BLOCKED（14）——系统性根因：F40 默认 child-RSS 门 1024MB

所有 node/vitest 与 tsgo 腿在默认 `--rss-limit-mb 1024` 下被子进程树 RSS 触发 `resource_rss_high`。实测峰值：

| 片/腿 | child_rss_max | 说明 |
|---|---|---|
| L0-c-m10 depDag | 1104.2MB | BLOCKED |
| L0-d m9 asserts | 1087.2MB | BLOCKED |
| L0-d cherry mock guard | 1083.3MB（仪器探针 1568.9MB） | BLOCKED |
| L0-e node (tsgo) | 1042.9MB | BLOCKED；基线红 R7 `TS18046@140,26` 本门内不可复现 |
| L0-e web (tsgo) | 1320.5MB | BLOCKED；**正是 spec 的 1536 重载例外类**（本轮人类未批 → 未用） |
| L1-b-1 (m8) | 1079.7MB | BLOCKED |
| L1-c-1 (m9) | 1033.1MB | BLOCKED（注意 L0-c m9 depDag 单文件 939MB 可过） |
| L1-d-1 (m10) | 1151.3MB | BLOCKED |
| L1-e-1 (cherry main) | 1280.1MB | BLOCKED |
| L1-f-2 (aiCore) | 1295.6MB | BLOCKED |
| L1-g (renderer-browser 81 文件) | 1014.7MB（slice1:2） | BLOCKED；已执行 2/81 代表，其余 79 同因 |
| L2-c-2 (protocol/registry contract) | 1073.1MB | BLOCKED |
| L2-d-1 (cherry main ×4) | 1171.3MB | BLOCKED |
| R0*/Fva* 4 files/6 tests | — | BLOCKED（known-red 残余，node/vitest 同门；未重执行） |

> **归因**：D-T2（器械/配置边界，非产品红）。**1536 重载例外仅 spec 允许 cherry renderer-browser / web typecheck，且须人类审批；本轮委派明确不启用**。BLOCKED 保留为待裁决残余，未改写成 PASS。

## 三、PASS（16）

L0-b(6P)、L0-c-m9-depDag(1F/4T)、L1-a-2/a-3/a-4/a-5/a-6/a-7/a-8、L1-f-1(4F/61T)、L1-f-3(6F/141T)、L2-a-1(59P)/a-2(101P)/a-3(72P)/a-4(16P)/b-1(84P)。

## 四、数字链 vs f24

- L0-a：f24 `105P+9F` → 现 `109P+5F`（同类 D-T5，漂移缩小）。
- L1-a-1：f24 12F → 现 1F（其余 a 批绿）。
- **结构性差异**：f24 原始跑无 F40 适配器 RSS 门；本轮经适配器，node 腿在 1024MB 门被 BLOCKED。此为**判据闸门差异**（D-T2），非产品劣化。

## 五、复用前置门

本轮为**全新执行**（未复用 f24 证据），`reuse_gate = N/A`。契约 @version 相关证据来自现场 pytest 报错（schema const `1.9.0`）。`public/**` 读取被治理层拦截，故未计算 schema SHA-256；因无复用，不影响本轮判定。
