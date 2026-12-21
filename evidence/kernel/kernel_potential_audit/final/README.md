# 核潜力审计 · 最终包（final）· v1.3

> 目的：把「核潜力审计」波 1 基线 + 波 2 深挖 + 波 4 覆盖补齐 + 波 5a/5b 时钟与人类轴心，合成一份人类可判断的报告；并给隔壁主线程（R15 后）一份可执行的适配路线。
> 版本：**v1.3**（2026-11-19）。v1.2 → v1.3：合并人类轴心 UI 测量（S1/S2）+ 新增 P0 **G20**（文本映射契约缺口）+ F34 对照。
> 性质：只读审计汇总；**审计对象源码零改动**；`modules/` 下运行时 data/ 与他支线活动不属本审计改动；本包不启动核/桥/实例、不跑 live。

## 1. 先看哪个

1. **人类阅读**：`REPORT.html`（单文件、离线、无外链；首屏 v1.3 横幅含 G20 与人类轴心数字；表格可按 P 级/类型过滤）。
2. **引用**：`REPORT.md`（同源同结论，含全部表格、裁决、路线、变更记录）。
3. **机器消费**：`metrics.json`（T1/T3 + `human_axis` + `g20` + `f34_reference` + B4/B8 校准）、`gaps.json`（T2 + 假象 + 未判定 + 覆盖/并入映射）。
4. **复核/审计**：`VERIFY.md`、`VERIFY_leaf*.md`。
5. **原始证据**：`../wave4_coverage/**`、`../wave5a_clock/**`、`../wave5b_humanaxis/**`。

## 2. 文件

| 文件 | 内容 |
|---|---|
| `REPORT.html` | v1.3 核心：G20/人类轴心横幅、三个数字、D1–D5、覆盖矩阵、四层图、T1/T2/T3、路线、证据、口径、复核、变更记录 |
| `REPORT.md` | 同源文本版；适合引用 |
| `metrics.json` | v1.3：T1 + T3 + B4/B8 校准 + D_total + `human_axis`(S1/S2) + `g20` + `f34_reference` |
| `gaps.json` | **29 条产品缺口（P0 4 / P1 10 / P2 15）** + 3 器械假象 + 5 判定而非缺陷 + 21 未判定 + 覆盖/并入映射（42 卡 + G20） |
| `VERIFY.md` | v1.0 复核 + GN-004 + v1.1/v1.2/v1.3 合并说明 |
| `VERIFY_leaf*.md` | 复核叶原始意见 |
| `scripts/build_metrics.py` | 从 wave1 汇总 + B3 raw 重建 `metrics.json`（只读） |

> **计数不变量**：`declared == array.length`：`meta.counts.undecidable_items == undecidable_items.length`（当前 **21**）；`len(gaps) == product_gaps_total == sum(by_type) == sum(by_priority)`（当前 **29 = 4+10+15 = 8+3+8+4+5+1**）。

## 3. 复算

```powershell
python test_reports/kernel_potential_audit/final/scripts/build_metrics.py
```

数据源：T1 `wave1_baseline/summary.json`；B4 同窗 `wave5a_clock/reconcile/README.md` + `raw/leafB.json`；B8 5 轮 `wave5a_clock/raw/_leaf{A,B}/**`；人类轴心 `wave5b_humanaxis/{s1_scale,s2_scale,s2_scale_fixed}/**`；T2 `wave2_deepdive/**/findings.json` + `wave4_coverage/addendum_gaps.json`。

## 4. 读图约定

- **实心** = 已实测；**斜纹** = 估算；**虚线** = UNDECIDABLE（G18/W4-12 单列）。
- B4 为历史窗口、已从 Δ 图撤下；B9 仅内核侧停止腿。
- 人类轴心数字是 **UI 可见端点**，不是后台帧；H4 = 点击 UI 停止→终止可见（D_total 同义）。

## 5. 关键口径（v1.3）

1. **新核核内更快**：同窗 0.69–0.95s vs 旧核 0.92–1.18s，约 **25%**。
2. **但人类可见文本在新核上不可达（G20）**：S2 H1/H2 = `BLOCKED(renderer_event_contract_mismatch)`，n=0（**不得写 0**）；`.message-assistant=0`，store block `unknown`；核侧 user+1/assistant+1 已完成（681/855/867ms）。根因：prokaryon `part.text`/`message.assistant` 未被桥 `DELTA_EVENT_TYPES`（`u0_http_bridge.py:2843-2848`）与主进程 `TYPE_MAPPERS`（`EurekaAgentService.ts:785-813`）识别，且 `session.idle` 后不重取 GetHistory。
3. **旧核 UI 人类可见约 1.9s**：S1 H1 p50 **1914.4ms** / p95 2129.1（n=21）；H2 **2165.0** / 2303.2（n=21）；H4 **1602.0** / 2135.1（n=5）。核内 ~0.92s ⇒ UI 层多约 **1.0–1.26s**。
4. **新核 H4 = 1068.9ms**（p95 1131.4，n=5），比旧核 **−533.1ms**；但 H4 不能代替文本可见性。
5. **2.24s 是 11-18 18:32 窗口历史值**，已降级；B4 不是停止，是自然回合完成。停止见 B9。
6. **B8 = 5 轮串行工具任务总时长**，不是单次工具调用：eureka 14.6–19.3s / bare 8.2–11.3s / 新核 8.4s；单轮 ~3s / ~0.95s。
7. **F34 对照**：S1 H4 1.6s vs F34 `D_total` ~0.35s ⇒ **UNDECIDABLE(instance/predicate差异，待分解)**，不得说谁错。
8. **D_total** = F34 `t_ui − t_click`；不得用 B9（abort→terminal）冒充。
9. 工具轮现状 3/4 硬截断；**D1 裁决默认无上限 + 非计数型安全阀**。
10. `current-note` 已有 11-18 段，但计数仍 v1.0 的 18；建议 closeout 同步 v1.3 的 29。

## 6. 与 R15 的协同

- 除 **G05** 外，本包所有落地项与 R15 写面重叠（`session/**`、`aep/**`、`contracts/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、cherry mirror/stop、模块12）；必须串行。
- **G20** 与 R15 重叠：`u0_http_bridge.py`（E1/E6/E10）、`session/**`（E7/E9）、`EurekaAgentService.ts`（E2/E3/E11）。
- A-2/A-3 已于 16:28 独立栈复测 n=21 并 FAIL（A-2 `fast_terminal` 0/21；A-3 p95 196ms）；G01 不是该次复测的阻塞项。

## 7. 审计台账

| 角色 | 标识 | 产物 |
|---|---|---|
| 报告编制中层 | 本会话（主线程派发） | `REPORT.*` / `metrics.json` / `gaps.json` / `VERIFY.md` / `README.md` |
| 独立复核叶 | `ses_e112c9d57ffeKpcCH2WduCJRGB` | 首轮 FAIL 6 / PASS 1；第二轮 10 PASS |
| GN-004 | 治理返回 | CAUTION + 局部 HARD 1；处置见 `VERIFY.md §8` |
| 波 1 / 2 / 4 | 见各自 README/FINDINGS | 9 格 × 21；事件/能力；W4 12 卡 |
| 波 5a 时钟 | `wave5a_clock/reconcile/README.md` | 2.24s 窗口归因；B8 5 轮 |
| 波 5b 人类轴心 | `wave5b_humanaxis/{s1_scale,s2_scale,s2_scale_fixed}/**` | S1/S2 UI 端点；G20 根因；F34 对照 |

## 8. 不能拿这份包做什么

- 不能把 G20 的 S2 H1/H2 写成 0ms；状态是 BLOCKED，n=0。
- 不能把 H4 当文本可见性，也不能把 B9 当 D_total。
- 不能把 B4 当停止，不能把 2.24s 当旧核通用基线。
- 不能把 B8 当单次工具调用。
- 不能把 UNDECIDABLE 项写成 PASS/FAIL；不能用本包替代 s0601。
