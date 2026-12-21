---
timestamp: "2026-11-21 16:20:00"
issue_id: "模块0-20261121-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/recipes.yaml"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/r17_dtotal_child_stop.md"
  - "d:/eureka_agent/test_reports/r17/_harness/timing_decomp_r17.py"
  - "d:/eureka_agent/test_reports/r17/_harness/stop_pilot_r17.py"
  - "d:/eureka_agent/test_reports/r17_historical21/**"
  - "d:/eureka_agent/test_reports/r17_historical/GATE.json"
  - "d:/eureka_agent/test_reports/r17_historical/REPORT.md"
affected_modules: ["模块0"]
---

# R17-HISTORICAL-21：历史 child-stop 正式 MDLT 注册 + 隔离核 lease 窗口重启 + n≥21 采样

## 第一章：问题分析

### 问题现象

R17-HISTORICAL（2026-11-21）已确认：

1. `stop_pilot_r17.py:619-648` 的 child-stop 四步流程（节点点击 → terminate → modal → confirm）代码级齐备，历史真实活跑 PASS；
2. 历史 child-stop 有效样本 n=4，`D_total` 390.3 / 436.2 / 445.5 / 556.3 ms（p50=440.9，p95=539.7），`<300ms` 未达成；
3. 新一轮活测在 `hist-smoke-001` 因隔离核 agent lease TTL≈30000ms，root 在树长到 child-stop gate 前 `lease_expired` → `invalid(root_idle_before_gate)`；
4. `r17_dtotal_child_stop` recipe 未注册 → 正式 MDLT 证据 `BLOCKED(recipe_unregistered)`。

### 影响范围

- 仅 R17 测量链（`test_reports/r17/**`、`test_reports/r17_historical/**`、offset-77 隔离栈）。
- 产品代码、`public/` 契约、共享核 23336 / 共享桥 8770 均不受影响。

### 根因分析

- **lease 根因**：隔离核 23349 由 `kernel_guardian` 派生，guardian 的 spawn env 未带 `EUREKA_LEASE_TTL_MS`。`session/config.py:138` 以 env 优先、缺省 `lease_ttl_ms=30000`；`aep/controller.py:104` 使用该值。`kernel_guardian` 的 `INSTANCE_ENV_KEYS` 不剥离 `EUREKA_LEASE_TTL_MS`，且支持 CLI `--env KEY=VALUE`（`kernel_guardian.py:3095-3096`）→ 可用 `--env` 让 guardian 的每次 spawn（含 respawn）携带 180000ms。
- **recipe 根因**：`recipes.yaml` 只有 4 条注册项，无 `r17_dtotal_child_stop`。
- **KPI 口径**：`D_total = t_ui(目标节点终态 DOM) - t_decide(confirm 点击)`；`36ms` 是历史 `D_DOM` 片段，不是 `D_total`，不得混用。

## 第二章：修复方案

- **方案 A（采用）**：先落变更档（本文件），再注册 recipe + manifest；随后以 `kernel_guardian --stop`（精确 PID）停旧 guard/核，再以同一参数 + `--env EUREKA_LEASE_TTL_MS=180000`（及 depth/rounds/calls）重启 guardian，使核与后续 respawn 均带长租约；不重启共享面，不碰 offset-59。
- **方案 B（否决）**：直接改 `session/config.py` 默认值 —— 属产品代码改动，越出本轮授权。
- **方案 C（否决）**：只改 `EUREKA_AEP_SETTINGS_PATH` 配置文件 —— 当前核无该配置文件，且 guardian respawn 仍会丢；不如 `--env` 稳。

**风险评估**：重启隔离核会中断该栈现有 kernel 会话运行态（truth DB 保留）；dev-77 为 R17-CLEAN3 借用栈，本轮按人类派发授权接管，释放状态在证物中登记。共享核/桥全程只读。

## 第三章：实现步骤

- [x] 1. 写本变更档（rules-6 前置）。
- [ ] 2. `recipes.yaml` 追加 `r17_dtotal_child_stop` v1.0.0。
- [ ] 3. 新建 `references/manifests/r17_dtotal_child_stop.md`（P0–P3 净 manifest）。
- [ ] 4. 精确停旧 guardian/kernel，带窗口 env 重启 guardian；核 `/api/health` + bridge `kernelChannel=up` 回读。
- [ ] 5. F40 适配器跑首个 child-stop 样本：四项流程 live 可见 + `t_decide=confirm` + 目标 child DOM flip。
- [ ] 6. 串行采样至 n≥21 valid（≤120s/案、≤300s/轮）；统计 `D_total` p50/p95 与 `<300ms` 判定。
- [ ] 7. 独立复核（叶，只读盲复算）；更新 `test_reports/r17/{REPORT.md,GATE.json}` 指针；精确清场。
- [ ] 8. 本文件第四章回填最终结果。

## 第四章：预期效果

- **验证方式**：F40 适配器 `--mdlt-gate hard --recipe r17_dtotal_child_stop`；每个 case 出 `preflight/selfcheck/result/phases/time_wall`；n≥21 后 p50/p95 由独立叶复算。
- **回滚方案**：撤回 recipes.yaml/manifest 追加；guardian 以默认 env 重启（lease 回 30000）；证据目录保留。
