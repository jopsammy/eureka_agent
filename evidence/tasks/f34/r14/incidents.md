# R14 事故与偏差登记

> 生成：2026-11-17 · 叶：R14-RUN

## I-1 campaign BLOCKED（resource_avail_low）

- 位置：F40 smoke 案 `p14_smoke_r14_0`，执行 10.758s。
- 现象：适配器资源采样 `avail_mb_min=6067.3 < 6144`，按 §4.13/§4.16 资源门中止，**注入前**。
- 归因：dev-60 自身树 ≈4.1GB（node/vite 2.65GB + electron ≈0.9GB），叠加相邻 dev-58 PERSIST ≈1.1GB
  与多个 opencode 宿主 ≈5.5GB，使 28GB 主机在 smoke 窗口仅剩约 6.0–6.5GB。
- **附加观测**：同一 smoke progress 记录 CDP `WinError 10061`（9393 未就绪），dev stdout 有 `Redux store not ready` / kernel session list HTTP 400；因此是「资源下探 + CDP 未就绪」双条件，资源充足也未必能注入。重跑前须加 CDP 就绪门。
- 处置：按任务边界与 R14_RUN_SPEC §6「F40 前置失败 → BLOCKED，清理，不重试」，清理并终止。
- 影响：R14 有效样本 0；D_total 与 A/B/C/D 均未取得证据（不写 PASS/FAIL）。

## I-2 共享核口径偏差（4096 → 23336）

- spec 期望共享核 `4096`；实测 4096 未监听。
- 共享桥 `8770`（owner 30180）的 `/healthz` 明确报告 `kernel_backend.base_url=http://127.0.0.1:23336`（prokaryon，owner 29576）。
- 处置：按「只读 attach、不重启/不替换共享面」的意图，attach 到 8770 → 23336；owner 前后不变。
- 影响：跨轮可比性受「共享核实例不同（dev-58 持有）」影响；已写入 environment/REPORT 残余。

## I-3 首次 start_dev 失败（sidecar kernelBaseUrl=None）

- 首次 `--start-dev`：start_dev 共享 attach 门从**本实例** sidecar（默认路径）读取 `kernelBaseUrl` → None，
  判「目标核不一致」fail-loud 退出（未起任何实例）。
- 处置：launcher 写入**本实例** sidecar 镜像（复制 live 共享桥 sidecar，仅改 instanceTag/offset），
  **未写入 dev-58 的 sidecar**；重跑成功（READY）。
- 影响：无产品改动；无残留进程。

## I-4 报告构建内部缺陷（已修，自记）

- `make_r14_report.py` 首次构建有两处自身缺陷：`metric_row` 占位符计数错误、`cleanup.json` 读错目录。
- 处置：修复后重建；构建断言（no green chip / baseline id / no PASS）全过。
- 分类：D-T1（oracle/构建断言），不涉及产品判断。
