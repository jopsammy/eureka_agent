# f38-b · cui-panguan 最终收口（W100，supersedes CLOSEOUT_W94）

> claim 上限 `model-conditional`；**不宣称产品可用 / 九成 / causal / 已闭合**。
> 本文件是**运行面收口**；研究面（真实数据价值量级）按人类 2026-12-02 裁决"不可穷尽、认可该量级不存在"收口。

## 1 运行面缺口审计（W99 + W100）

| # | 项 | 结论 |
|---|---|---|
| 1 | 开关与回退 | **PASS**：`EUREKA_F1_DISABLE=1`、`--cui-arm S0`、`--no-cui` 三路径实测生效；坏快照/版本不符 → fail-closed S0；未知 arch → b3 |
| 2 | 告警与可观测 | **已修**：`f1_status.json`（每 ~10s + 退出写）+ `f1_events.jsonl`（`f1_stale_q`/`f1_load_failed`/`f1_b4_failclosed`/`f1_producer_restart_exhausted` 发生即落盘） |
| 3 | 运维手册 | **已写**：`E15/RUNBOOK_F1.md`（禁用/回退/切 B3/inline/清理/常见故障） |
| 4 | 配置默认值 | **已核**：快照 `cold_start_v2.json`、`STALE_MAX=max(60,h·(r+2))`、环/批量/心跳；异常值 fail-closed |
| 5 | 文档一致性 | **已修**：模块14 README §0 现状段；变更档 3 份 |
| 6 | 代码卫生 | **已核**：本支线改动面无 TODO/FIXME 遗留；`verified/counted=null` 有权威在 `PublishResult` 的注释 |
| 7 | 启动时序 | **PASS**：桥就绪 → producer → 学习进程；**W100 新增有界看护**（1/2/4/8s，1h≤5 次，超限告警停重试） |
| 8 | 权限与安全 | 登记：继承 ACL；多用户前需收紧 `data_dir`；`--capture-raw` 生产禁用 |

**结论：无阻断性运行缺口。** 登记项 5 条（非阻断/条件性）。

## 2 W100 看护验证

- 硬杀 producer → **1.204s** 重启并继续产出（判据 ≤8s）；
- EOF → rc0 / `exit_reason=eof` / 0.646s；桥不可用 → rc3 / 2.579s（**不挂死**）；
- 反复 EOF → `restart_count=1`，状态同步；
- 5 次后 `exhausted=true`、不再 spawn、发 `f1_producer_restart_exhausted`；
- 重启前精确收割自身 PID 树 + 孤儿 multiprocessing（learner），新 producer 重建学习进程；
- 红先证 6/6；回归 12 + 35 全绿。

## 3 九项验收（手记 §117–130）

| # | 项 | 状态 |
|---|---|---|
| 1 | 正式产品化 | ✅ 默认 F1-v2 + B4；producer/start_dev/看护 |
| 2 | `ℱ₁` 计算方式 | ✅ Beta-Bernoulli → Hawkes v2 |
| 3 | 学习行为工程化 | ✅ Tier-1 剪枝 + 新增 + 活体 |
| 4 | 架构独立 | ✅ B4 独立进程 + 有界看护 |
| 5 | `X*` 逼近度 | ⚠️ 合成 +51~62%；真实 n=30 方向正、不显著、效应量≈+10%（人类裁决：不追） |
| 6 | 性能可测 | ✅ p99 中位 1.08×/合并 1.11×；跨块 p99 PASS，块内 `UNDECIDABLE(env)` |
| 7 | 稀疏 | ✅ `E[p]` 2–7%；实测 p≈2% |
| 8 | 完整接线 | ✅ 后台 + producer + 共享路径 turn_start + UI 回滚 applied |
| 9 | 通道 A + 红队 | ✅ 28/28、24/24、MDLT PASS |

## 4 登记残余（不阻断）

1. 回退非热生效（改 env/flag 需重启 producer/栈）。
2. 文件权限未显式硬化（继承 ACL；多用户前收紧）。
3. `--capture-raw` 落聊天全文（生产禁用）。
4. 共享核/桥 flap（外部；HSG 8779 曾 DOWN）。
5. ARM 弱内存序（B4 栅栏假设 x86 TSO）。

## 5 证据索引

- 架构：`E15/B4_ROLLOUT_W81.md`、`E15/MDLT_PERF_B4_W83.md`
- 通道 A / 红队：`E15/CA_RT_B4_W82.md`、`E15/REDTEAM_V2_W78.md`
- UI：`E15/GUI_TUI_W88.md`、`E15/UI_BLOCKERS_W89.md`、`E15/ROLLBACK_SEMANTICS_W90.md`、`E15/CHERRY_PATCH_W91.md`
- 硬化：`E15/HARDENING_W92.md`、`E15/GN004_FIX_W85.md`、`E15/RUN_GAP_W99.md`、`E15/PRODUCER_WATCHDOG_W100.md`
- 长稳与价值：`E15/SOAK_W93.md`、`E15/P99_CLEAN_W95.md`、`E15/REAL_O5_LONG_W96.md`、`E15/O5_EVAL_FIX_W98.md`
- 运维：`E15/RUNBOOK_F1.md`
- 总报告：`E15/FINAL_REPORT_W86.html`

## 6 一句话

**运行面已收口：无阻断缺口；回退、告警、手册、看护齐备。研究面按人类裁决以"方向为正、量级不可穷尽"收口，不硬撑显著性。**
