# laneE 结果摘要（BLOCK-2 + R-4-b）

run: `test_reports/f702/residual/laneE/run-20261126T101114Z/`

## 1) BLOCK-2
- 判定：**产品正确，测试陈旧** → 仅改测试（产品 0 改动）。
- 改动：`modules/模块0_核适配层/test_u0_bridge_terminal_routes.py`
  - `test_green_no_bridge_aggregation_or_aep`：判据收敛为「全局列表不聚合 + AEP 不暴露」，移出 children。
  - `test_red_list_children_must_not_be_bridge_aggregated`：反事实重定义为「children 必须按 parentID 归约」。
  - fake 核补 `GET /session` 方言 + `sessions` 状态。
- 3 连跑：`block2/adapter_run1..3` 全 PASS（rc=0）；全文件 31/31 OK；`red_non_tautological=true`。
- sha256：before `3A8F31…9CA9` → after `C00625…1CE2`。

## 2) R-4-b（不改产品）
- 分解：冷首调 1.9s ≈ ① TCP/状态读取 ~3ms（不可压缩，真实 RTT）+ ② 首次 replay 客户端构造主导
  （本机实测 ~400ms/构造，`_TERMINAL_REPLAY_TIMEOUT` profile 未预热）+ ③ steady ~3~30ms（真实 RTT）。
- 不可压缩占比 ≈ **1.5%–2%**（≈steady RTT / 1915.8ms）；可压缩 ≈ **98%**（HTTP client 构造 + 启动预热竞态）。
- 建议（未落地）：`prewarm()` 追加预热 `_TERMINAL_REPLAY_TIMEOUT`（及 SSE profile）；桥就绪闸门等预热完成。
- 证据：`r4b/modeA.json` `r4b/modeB1.json` `r4b/modeB2.json` `r4b/DECOMPOSITION.md`。

## 3) 未触碰证据
- `meta/sha256_before.txt` vs `meta/sha256_after.txt`：仅 `test_u0_bridge_terminal_routes.py` 变化；
  `u0_http_bridge.py / u0_kernel_adapter.py / u0_gb2_endpoints.py / execution.py / router.py / http_api.py` 全等。
- 未写 `public/**`、EAS、execution/router/http_api、adapter；未占 offset；未启真核/桥/dev/electron；
  未触共享核桥 / 人类 Cherry / 他支线。

## 4) BLOCK-1
- **仍在**：`modules/模块3_控制面闸门/data/submission_events.jsonl` 中 `gn004-f702-faceE-20261126-02`
  有两条 `sequence=6`（line 4123 `recovery_required` / 4125 `execution_succeeded`）。
- `SubmissionStore` 载入即抛 `SubmissionStoreError: 事件序列不连续` → 桥/治理消费启动失败。
- 本叶对 R-4-b 的**桥全栈 live** 腿标 `BLOCKED(shared_ledger_corrupt)`，**未绕改账本**；
  R-4-b 分解改走 adapter 冷路径（不启桥、不加载账本）。
- 证据：`r4b/block1_verify.json`。
