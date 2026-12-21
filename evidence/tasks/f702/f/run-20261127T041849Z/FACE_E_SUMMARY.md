# 面-E · 测量链波-2 F2/F4 — 总 SUMMARY（dev-17 单栈 full 隔离）

> 人类授权：波-2 全速（补 F2 八段插桩并重跑；冻结 F4 prereg 起跑 n=31）。
> 证据根：`test_reports/f702/f/run-20261127T041849Z/`（`f2/` `f4/` `P0_preflight.json` `cleanup.json`）。
> 判定值不压扁：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。

## 一、四值总表

| 点 | 四值 | 关键结论 | 证据 |
|---|---|---|---|
| **F2** 八段计时 | **BLOCKED** | 5/8 段非侵入不可得（main/bridge-recv/kernel-recv/store/commit 跨进程/产品内部）；20ms 门需统一时基。已出精确插桩清单（6 项，含时基统一），需面-B/授权越面。**不擅改产品语义** | `f2/instrument_audit.json` + `f2/VERDICT.md` |
| **F4 prereg** | **已 FROZEN** | 15 字段 + metric_defs（BC1–BC6 逐格）+ bc_distribution（6/6/6/6/4/3=31）；prereg.mtime 04:19:38Z **先于**首次采样 | `f4/prereg.json` |
| **F4 Baseline v1** | **UNDECIDABLE** | n_valid=20<31、cells_met=3/6；BC1/2/3 干净，BC4 flaky(2/15)、BC5 超墙、BC6 未触发委派；无污染；不写 PASS | `f4/samples.jsonl` + `f4/coverage.json` + `f4/VERDICT.md` |

## 二、关键数

- **F2**：`required=8 present=4`（click/DOM/terminal/kernel-terminal-coarse），`missing=5`（main/bridge-recv/kernel-recv/store/commit）；R18 `commit_seq=null,runId=null`（product_seq_mark_absent）。3 段 DECOMP（A_kernel/B_bridge/C_render）构造恒等，**不得替 8 段 Σ**。
- **F4（真实采样）**：
  - BC1 create_latency_ms p50 1151.7 / p95 1251.5（6/6）
  - BC2 first_visible_ms p50 2384.0 / p95 3070.4；done_ms p50 4820.4 / p95 5340.2（6/6）
  - BC3 done_ms p50 4569.1 / p95 12559.7；bridge_traversed + kernel needle 6/6
  - BC4 D_total_ms p50 375.4 / p95 387.8（仅 2/15 有效；pause affordance flaky）
  - BC5 0（5 轮单案 >120s 墙，模型延迟后段恶化）；BC6 0（truth DB 仅 message.user，无 assistant/task/child）

## 三、F2 插桩清单（该插哪 + 最小改法）

1. **main**：`cherry-studio-v1.9/.../channels/sessionStreamIpc.ts` cluster-terminate IPC 入口 `recv_epoch_ms=Date.now()`。
2. **bridge-recv**：`modules/模块0_核适配层/u0_http_bridge.py` `interrupt_session` 路由入口 `recv_epoch_ms=time.time()*1000`。
3. **kernel-recv**：`modules/模块i_EurekaProkaryon/session/router.py:607 interrupt()` 入口 `recv_epoch_ms`。
4. **store-update**：`cherry-studio-v1.9/.../hooks/useClusterTreeActions.ts:420 applyTerminalRecordToRenderer` `store_apply_ms=performance.now()`。
5. **commit**：`modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx` 终态 commit effect `commit_ms=performance.now()`。
6. **共同时基（强制）**：renderer page clock→epoch via `timeOrigin`；Python `time.time()*1000`；跑往返标定估偏斜。**无此 20ms 门无效**。

> 全部 additive-only 观测、不改语义；但触及产品文件 = 跨面，本测量叶标 `BLOCKED(需面-B/授权越面)`，不擅改。

## 四、实例 / 端口 / offset
- **dev-17**（EUREKA_ISOLATION=full，own kernel/bridge/hsg/truth DB）：vite 5190 / cdp 9350 / api 23350(+1 23351) / kernel 23353 / bridge 8787 / hsg 8796。
- P0：kernel `/healthz` 200；bridge `/healthz` 200 kernelChannel=up→23353；CDP 200；provider present（seed deepseek-flash）；madoka=true；textarea 2；avail 8093MB。
- **启动残差（如实登记，非本叶修复）**：前两次 full boot 在桥 fail（`bridge_healthz_timeout`）——根因 = `u0_bridge_standalone.sanitize_launcher_env` 剥离 `EUREKA_SUBMISSION_LEDGER_PATH`（INSTANCE_ENV_KEYS）→ 桥回落读**全局损坏 submission ledger**（`gn004-prokaryon-lease-heartbeat-20261127-01` 序列断，7 命中，f701a redteam 残差）→ 桥崩。用 `EUREKA_LEGACY_BRIDGE_GUARD=1` 回退（in-stack 继承 per-instance ledger）后 READY。**全局 ledger 与 guard 隔离缺陷未修复**（共享治理账本/产品代码，需面-B/协同）。
- offset 17：`OFFSET_REGISTRY.md` 已登记 **IN USE → RELEASED**。

## 五、清理证据（按自身 PID 树）
- `start_dev --stop`（offset17/full）：killed start_dev child 3020 / dev 38640 / bridge 9972 / hsg 25980；`guard_stops` kernel+bridge rc=0；`ports_released=true`。
- 实测 own 7 口 **全 FREE**（5190/9350/23350/23351/23353/8787/8796）。
- **共享面未触**：5173=28160 / 8770=28544 / 8779=27472 / 23333=32644 / 23336=4556 / offset11 5184=26584 / 9344=8784 / 23344=8784（前后不变）。
- 证据：`cleanup.json`。

## 六、红线遵守
- 四值不压扁；BLOCKED/UNDECIDABLE 不写 PASS；F4 不凑数（n_valid=20 如实，未补造）；key 不落盘；未动产品语义（F2 仅出清单标 BLOCKED）。
- 发布显著性判据（F4 相对基线显著性）**留人类 [V]**，本叶不判绿。

## 七、三段交接
- **(1) 过程**：F2 器械审计（read-only）→ BLOCKED+清单；冻结 F4 prereg → 起 dev-17 full（两次桥 fail→legacy guard 回退）→ P0 healthy → 写 F4 sampler（复用 f1 CDP 驱动）→ adapter hard 采 BC1/2/3（18 干净）→ BC4(2/15 flaky) → BC5(超墙) → BC6(未观测) → 覆盖汇总 → 按自身 PID 树清理 → 释放 offset17。
- **(2) 交接状态**：F2 = BLOCKED（需跨面插桩）；F4 prereg = FROZEN；F4 baseline = UNDECIDABLE(insufficient_cells)；dev-17 已清理、offset17 RELEASED。**待主线程 G2/独立复核**（本叶不写 current-note）。
- **(3) 结果**：见上四值总表 + 证据路径；未伪造 PASS、未凑数、未触共享面。
