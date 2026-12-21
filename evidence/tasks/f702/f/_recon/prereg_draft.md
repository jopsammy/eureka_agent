# 面-E · F1/F2/F4/F5 预注册草案（DRAFT · 未冻结 · 不采样）

> **状态徽标（全篇适用）**：**草案 · 未冻结 · 不采样 · 待采样前才冻结为生效 prereg**。
> 本文件**不是**生效 prereg：不写入 `prereg.json`、不派生 `threshold_manifest.json`、不启动任何 P0–P4、不连端口、不 spawn/停止任何进程、不跑 pytest/vitest/playwright/探针/采样。
> **owner**：面-E leader（验收·残差·发行面，叶：F1/F2/F4/F5 测量点预注册草案）。
> **唯一可写**：`test_reports/f702/f/_recon/prereg_draft.md`（本文件）。只读消费：`.eureka/specs/**`、`test_reports/f702/residual/**`（laneA/laneB/laneC 在飞、文件级隔离、绝不写/改）、各分支 spec。
> **写面隔离**：落 `test_reports/f702/f/_recon/`（面-E 写面 `test_reports/f702/f/**` 内），与在飞 `test_reports/f702/residual/laneA|laneB` 及 f38/f42 进程**零接触**。

---

## 〇、字段定义来源与计数口径（先登记不确定点）

**15 字段定义来源（原文，只读引用）**：

- `spec.md:330`（F702 主 spec，§十三-6）：`exp_id/round · hypothesis(H0/H1) · baseline/treatment fingerprint · N_plan(n_sweep×n_min) · unlock_gate · wall · metrics · thresholds(或 UNMEASURED+threshold_source_plan) · statistics · contamination_policy · red_first · go_no_go · independence(判定≠实现) · stop_conditions · fallback · evidence_root`。**实际枚举 = 16 个 token，但标注「15 字段」。**
- `tasks.md:303-306`（§9.5 模板注释）：`H0/H1, N/n 计划, unlock_gate, wall, metrics, thresholds(或 UNMEASURED+threshold_source_plan), statistics, contamination_policy, red_first, go_no_go, independence, stop_conditions, fallback, evidence_root`。**实际枚举 = 14 项，仍标注「15 字段」。**

**口径差异登记（不确定点，草案内显式声明，不静默消解）**：三处标注均为「15 字段」，但 spec 列 16、tasks 列 14。本草案的**解释性对齐**（待采样前冻结时由面-E leader + 独立复核确认）：

- `exp_id/round` 视为 **run 级头部元数据（不计入"测量字段"）**——理由：它是 run 标识，非可测量判定对象。
- 其余 **15 个 token 即 15 个测量字段** = tasks §9.5 的 14 项 **+** `baseline/treatment fingerprint`（spec §330 列、tasks 注释漏列）。
- ⇒ 三处计数在此解释下一致（16 − exp_id/round = 15 = 14 + baseline/treatment fingerprint）。

> **本草案每点统一采用下列 15 字段编号**（下文逐点表格逐字段填写）。若采样前冻结时人类/独立复核裁定不同拆分口径，以冻结裁定为准（本草案不生效）。

| # | 字段 | 冻结占位 |
|---|---|---|
| 1 | hypothesis (H0/H1) | — |
| 2 | baseline / treatment fingerprint | — |
| 3 | N_plan (n_sweep × n_min) | — |
| 4 | unlock_gate | — |
| 5 | wall | — |
| 6 | metrics | — |
| 7 | thresholds (或 UNMEASURED + threshold_source_plan) | — |
| 8 | statistics | — |
| 9 | contamination_policy | — |
| 10 | red_first | — |
| 11 | go_no_go | — |
| 12 | independence (判定≠实现) | — |
| 13 | stop_conditions | — |
| 14 | fallback | — |
| 15 | evidence_root | — |
| + | run 头元数据：`exp_id/round` | `F{1,2,4,5}-r0`（草案，未冻结） |

**两门分离（全点共用，硬）**：`G1 门 = prereg.mtime < P1 首次采样 start`；`阈值门 = 仅当 thresholds=UNMEASURED 时 P1.end < threshold_manifest.mtime < P3.start`；prereg 只写 procedure，**禁 derived_from 进 prereg**。

**判定值（冻结，不压扁）**：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（定义见 `.opencode/rules/rules-MDLT.md` §一）。过程态（STALL/TIMEOUT）归并为四值之一，不得新增第五值。

---

## 一、F1 · S2 H1/H2 可达率（草案）

> **状态：草案·未冻结·不采样。**（run 头元数据：`F1-r0`）

| # | 字段 | 草案内容 |
|---|---|---|
| 1 | hypothesis (H0/H1) | **H1**：S2 场景 H1/H2 可达率 = 21/21 且全程非 BLOCKED，root p50/p95 相对 S1 参照 1914.4ms **仅记录**（不跨窗硬比）。**H0**：可达率 < 21/21，或出现任一 BLOCKED，或（若人类后续裁为硬阈）p50 > S1 1914.4ms 参照。 |
| 2 | baseline / treatment fingerprint | **baseline=S1 参照 1914.4ms**（跨窗，仅作记录锚，**不跨窗比较 B4**——面红线）；**treatment=S2 H1/H2 运行**（DEV-SI 独占实例指纹 w/ `runtime_ports*.json` + 实例 offset 登记）。 |
| 3 | N_plan (n_sweep×n_min) | **n_sweep=5 → 21**（P1 n=5 可达探测 → P3 n=21）；n_min=5。n=样本数（非并发 N）。 |
| 4 | unlock_gate | 面-B 面级闭合 + 面-D 渲染 UI 可达 + DEV-SI 独占窗口空出 + C4a/C4b/D5。**现全不满足 ⇒ 至多 BLOCKED**。 |
| 5 | wall | 单案 ≤120s、整轮 ≤300s；>5min 单轮须人类跑前显式授权。运行期代码级时间墙（脚本内 watchdog + 可中断等待 + finally 清理）。 |
| 6 | metrics | (a) 可达率 `reachable/total`（目标 21/21）；(b) `blocked_count`；(c) root `p50` / `p95`(ms)，对齐 S1 1914.4ms 仅记录。 |
| 7 | thresholds (或 UNMEASURED+plan) | 可达率 **21/21 = 硬（已裁，计数门）**；性能阈 = **UNMEASURED + threshold_source_plan**（P1 仅记录 p50/p95，阈值由 P1.end 后派生，`P1.end < threshold_manifest.mtime < P3.start`）。 |
| 8 | statistics | 可达率 = 确定性计数比（21/21，非统计）；性能 = 描述统计 p50/p95（**不跨窗做显著性/硬比**）。 |
| 9 | contamination_policy | DEV-SI 独占，避 f38核24814/桥24815、f42 dev-11核23336 在飞；记录 `avail≥6144MB`、RSS≤1GB；检出污染（他路占窗/资源越门）⇒ 该轮 **BLOCKED(v0 方向性不发布)**，重开新 round。 |
| 10 | red_first（两跑） | **RED**：反事实断言 `assert reachable == 20`（真实应 21）**期望 AssertionError**；**GREEN**：`assert reachable == 21 and blocked_count == 0` **期望通过**。两跑均落盘 `f1/red/`。 |
| 11 | go_no_go | **GO** = 21/21 且 blocked=0（非 BLOCKED）；**NO-GO** = 任一 BLOCKED 或 <21/21 或污染未清。 |
| 12 | independence (判定≠实现) | 判定 owner（独立复核叶 / 盲复算）**≠** 实现/注入者；自审不算。 |
| 13 | stop_conditions | `avail<6144MB` / 本进程 RSS>1GB / stall 窗口 30s 无进展 / 单案>120s / 整轮>300s / 多实例窗口冲突 ⇒ 停手落 partial。 |
| 14 | fallback | **BLOCKED 如实登记**（不写 PASS/0/空）；污染 ⇒ 回退 `v0 方向性` 并重开 round（旧轮结果保留 FAIL/BLOCKED 不编辑）。 |
| 15 | evidence_root | `test_reports/f702/f/f1/**`（run-scoped 唯一目录，禁固定文件名）。 |

---

## 二、F2 · H4 八段计时和 ≈ D_total（草案）

> **状态：草案·未冻结·不采样。**（run 头元数据：`F2-r0`）

| # | 字段 | 草案内容 |
|---|---|---|
| 1 | hypothesis (H0/H1) | **H1**：child-stop 场景下八段计时之和 Σ 与总时延 D_total 近似，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`。**H0**：`|Σ−D_total| > max(20ms, 5%·D_total)`（段分解漏段/重叠/口径不符）。 |
| 2 | baseline / treatment fingerprint | **child-stop only**（不混 root-stop）；段定义与 D_total 取自同一 child-stop 运行链指纹（实例 offset + 版本）。 |
| 3 | N_plan (n_sweep×n_min) | child-stop 单场景分段测量；n_sweep 记录（P1 探测 → P3 复跑），n_min 依 P0 冻结时定（草案不锁死）。 |
| 4 | unlock_gate | 面-B 核心闭合（child-stop 路径存在且可观测）+ DEV-SI 窗口。**现不满足 ⇒ 至多 BLOCKED**。 |
| 5 | wall | 单案 ≤120s、整轮 ≤300s；代码级时间墙 + 可中断 + finally 清理。 |
| 6 | metrics | 八段各段耗时（8 值）、`Σ`(ms)、`D_total`(ms)、`|Σ−D_total|`(ms)。 |
| 7 | thresholds (或 UNMEASURED+plan) | **固定门（已裁）**：`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；非 UNMEASURED。 |
| 8 | statistics | 差值 `|Σ−D_total|` 的逐样本分布（child-stop 单场景），与门比较；描述 + 门内/门外计数。 |
| 9 | contamination_policy | **child-stop only，禁混 root-stop**（混入即 invalid）；记录 `avail`/RSS；混入或资源越门 ⇒ 该样本作废/该轮 BLOCKED。 |
| 10 | red_first（两跑） | **RED**：构造超阈场景，断言 `assert abs(sigma - d_total) <= max(20, 0.05*d_total)` **期望 AssertionError**；**GREEN**：门内样本断言**期望通过**。两跑落盘 `f2/red/`。 |
| 11 | go_no_go | **GO** = 全有效样本 within 门；**NO-GO** = 任一样本超门（P2 分析定修 → 回 P0 新 round）。 |
| 12 | independence (判定≠实现) | 判定 owner ≠ 实现/测段植入者；独立复核叶或盲复算。 |
| 13 | stop_conditions | 段不全 / child-stop 不可得 / stall 30s / 资源门越阈 / 时间墙；触发即停手落 partial。 |
| 14 | fallback | 八段不可得或 child-stop 不可得 ⇒ **UNDECIDABLE**（不得写 PASS/FAIL）。 |
| 15 | evidence_root | `test_reports/f702/f/f2/**`（run-scoped 唯一目录）。 |

---

## 三、F4 · Baseline v1（n=31、BC1–BC6、污染检查）（草案）

> **状态：草案·未冻结·不采样。**（run 头元数据：`F4-r0`）**专项红线：`pre_reg.mtime` 必须先于基线采样；禁改判据凑绿。**

| # | 字段 | 草案内容 |
|---|---|---|
| 1 | hypothesis (H0/H1) | **H1**：可采得干净 Baseline v1（n=31、4 核心格改名 BC1–BC4 + BC5 长任务 / BC6 嵌套、无污染），且后续优化相对该基线**具统计学显著性（显著性达标）**。**H0**：基线污染 / n≠31 / 结果不显著 / 以固定倍数硬门替代显著性。 |
| 2 | baseline / treatment fingerprint | **baseline = Baseline v1**：4 核心格改 `BC1–BC4` + `BC5 长任务` + `BC6 嵌套`（V6→预注册、V10 已裁，消歧同名异义）；**treatment = 优化后实现**；**`pre_reg.mtime < 基线采样 start`（硬门）**。 |
| 3 | N_plan (n_sweep×n_min) | **n=31（V10 已裁）**；解锁梯 **n=20→50→100**（源自 F701_eureka-prokaryon，非 F701-a）。 |
| 4 | unlock_gate | C4a/C4b/D5（Baseline 前置）+ DEV-SI 独占；**预注册先于基线采样**。现不满足 ⇒ 至多 BLOCKED。 |
| 5 | wall | 单案 ≤120s、整轮 ≤300s（n=31 拆分为多案/多轮，各自 ≤120s）；代码级时间墙。 |
| 6 | metrics | BC1–BC4 核心格各指标 + BC5 长任务 / BC6 嵌套指标 + 相对基线差值（每格）。 |
| 7 | thresholds (或 UNMEASURED+plan) | 发布判据 = **相对基线统计显著性达标**（**非 p95×1.10 硬门**）；阈值 = **UNMEASURED + threshold_source_plan**（基线后派生，`P1.end < threshold_manifest.mtime < P3.start`）。 |
| 8 | statistics | 显著性检验（如 bootstrap 95% CI / 配对检验，具体方法冻结时定），n=31；**「显著性达标」即发布判据**（属后续轮 / 人类 [V]）。 |
| 9 | contamination_policy | 污染检查（环境 / 多实例在飞 / `avail` 带 / 版本指纹）；检出污染 ⇒ 回退 **v0 方向性基线**（不发布）；污染记录随证据落盘。 |
| 10 | red_first（两跑） | **RED**：反事实构造不显著 / 污染样本，断言「显著性达标且无污染」**期望 AssertionError**；**GREEN**：干净且显著达标断言**期望通过**。两跑落盘 `f4/red/`。 |
| 11 | go_no_go | **GO** = 基线干净（n=31、BC1–BC6、无污染）+ 优化显著达标 → 提交后续轮 / 人类 [V]；**NO-GO** = 污染或未显著（**禁改判据凑绿**：P2 fail → 回 P0 新 round，旧轮保留 FAIL/BLOCKED）。 |
| 12 | independence (判定≠实现) | 判定 owner ≠ 实现/优化者；**发布判据=人类 [V]**（面人裁点），独立复核叶盲复算。 |
| 13 | stop_conditions | 污染检出 / n 不足 31 / `pre_reg` 晚于基线采样（=F4 invalid）/ stall / 资源门 / 时间墙；触发即停并落 partial。 |
| 14 | fallback | 污染 ⇒ **v0 方向性基线**（不宣称发布）；`pre_reg` 晚于采样或 BC 同名异义 ⇒ **F4 invalid**（BLOCKED）；不伪 PASS。 |
| 15 | evidence_root | `test_reports/f702/f/f4/**`（run-scoped 唯一目录；含污染检查记录）。 |

---

## 四、F5 · 桥内排队（loop lag / executor / admission / dropped）（草案）

> **状态：草案·未冻结·不采样。**（run 头元数据：`F5-r0`）**专项红线：无 profile → UNDECIDABLE（不报红）。**

| # | 字段 | 草案内容 |
|---|---|---|
| 1 | hypothesis (H0/H1) | **H1**：桥内排队四门全内 = `loop lag p95≤50ms` ∧ `executor p95≤50ms` ∧ `admission p95≤100ms` ∧ `dropped=0`。**H0**：任一超阈或 `dropped>0`。 |
| 2 | baseline / treatment fingerprint | 桥内排队 **profile**（5×30s 采样窗口）；**无 profile ⇒ UNDECIDABLE（不报红/绿）**；桥实例指纹（`/healthz` `bridgeCounters` + offset）。 |
| 3 | N_plan (n_sweep×n_min) | **5×30s**（5 个 30s 子步；每子步 ≤120s 合规，整轮 150s ≤300s 合规）。 |
| 4 | unlock_gate | 桥可用且 profile 可采 + **只读错峰（RO-BR）**，避免与面-D RB≤2 共享窗冲突（§4.15 错峰）。 |
| 5 | wall | 5×30s（整轮 150s ≤300s）；单子步 30s ≤120s；代码级时间墙 + finally 关闭连接。 |
| 6 | metrics | `loop_lag_p95`(ms) / `executor_p95`(ms) / `admission_p95`(ms) / `dropped`(count)。 |
| 7 | thresholds (或 UNMEASURED+plan) | **固定门（已裁）**：loop lag p95 ≤50 / executor p95 ≤50 / admission p95 ≤100 / dropped = 0；非 UNMEASURED。 |
| 8 | statistics | 各指标 p95（over 5×30s）+ dropped 计数；门内/门外逐门判定。 |
| 9 | contamination_policy | 只读错峰、避面-D RB 共享；记录 `avail`/RSS；**无 profile（观测动作未发生）⇒ UNDECIDABLE**（不报红/绿）。 |
| 10 | red_first（两跑） | **RED**：构造超阈（如 loop lag p95=60），断言 `assert loop_lag_p95 <= 50` **期望 AssertionError**；**GREEN**：四门全内断言**期望通过**。两跑落盘 `f5/red/`。 |
| 11 | go_no_go | **GO** = 四门全过；**NO-GO** = 任一超；**UNDECIDABLE** = 无 profile。 |
| 12 | independence (判定≠实现) | 判定 owner ≠ 实现/探针装置作者；独立复核叶或盲复算。 |
| 13 | stop_conditions | 无 profile / stall 30s / 资源门越阈 / 时间墙 / 与面-D 装置窗冲突（错峰失败）⇒ 停手；无 profile 直接归 UNDECIDABLE。 |
| 14 | fallback | **UNDECIDABLE（不报红/绿）**；装置窗冲突 ⇒ 按 §4.15 错峰重排（不删点）。 |
| 15 | evidence_root | `test_reports/f702/f/f5/**`（run-scoped 唯一目录）。 |

---

## 五、跨点共性��明（草案，供冻结时统一）

- **失败分类四值**：`BLOCKED`（前置/资源/实例不满足，未进被测路径）/ `UNDECIDABLE`（观测未发生 / 器械自检不成立）/ `PASS`（前置+自检成立+逐环满足）/ `FAIL`（自检成立且某环不满足）。**禁止**把 BLOCKED/UNDECIDABLE 写成 PASS/0/空。
- **红先证两跑**：每 metric 一条 RED（反事实断言期望 AssertionError）+ GREEN（正向断言通过），两跑落盘；缺 = UNDECIDABLE。
- **判定 owner ≠ 实现者**：每点判定由独立复核叶 / 盲复算承担；自审不算。
- **证据落点**：`test_reports/f702/f/f{1,2,4,5}/**`，run-scoped 唯一目录，禁固定文件名、禁跨 run 覆盖。
- **唯一入口**：采样冻结后正式执行须经 `test_reports/_harness/test_entry_adapter.py`（本草案阶段不执行）。
- **面红线复述**：不把 BLOCKED/UNDECIDABLE 写成 PASS；不跨窗比较 B4；Baseline 只记录不自发 PASS；发布判据=显著性达标（人类 [V]）；无 profile 不报红；禁改判据凑绿；装置按自身 PID 树清理；RB 与面-D 错峰。

---

## 六、未闭合项 / 不确定点（草案自曝）

1. **15 字段计数差异**（§〇）：spec §330 列 16 token、tasks §9.5 注释列 14 项，均标「15 字段」。本草案按「`exp_id/round` 作 run 头元数据不计入 ⇒ 15 测量字段」解释对齐；**冻结前须由面-E leader + 独立复核确认**（若裁定不同拆分，以冻结裁定为准）。
2. **F5 5×30s 与单案 ≤120s 的关系**：草案按「每子步 30s ≤120s、整轮 150s ≤300s」合规处理；若不拆子步则 150s 超单案 120s——冻结时须明确子步粒度。
3. **F2 / F4 的 `n_sweep` 具体取值**：草案未锁死（依赖 P0 冻结时的装置窗与解锁梯），避免草案期预支判据。
4. **F4 显著性检验具体方法**：草案仅声明「显著性达标是发布判据、非 p95×1.10 硬门」，具体统计方法（bootstrap / 配对）留待冻结 + 人类 [V]。
5. **依赖现状**：面-B 面级闭合 = `未闭合`、面-D 未起、RC 未就绪、DEV-SI 窗被 f38/f42 占 ⇒ 四点在当前断面均只能 `BLOCKED(core_dependency)`，不可采样。

---

## 七、三段交接（强制）

- **(1) 工程过程**：读面-E 5 锚点包（face-spec/checklist/tasks/topology/INDEX）+ F702 主 spec §330 / tasks §9.5（15 字段来源）+ current-note R18 基线摘要；对齐已于 `_recon/FACE_E_RECON_20261126.md` 登记的并发写面与在飞实例事实。
- **(2) 交接状态**：**草案完成 · 未闭合 · 不采样 · 未冻结生效**。四点为 F1/F2/F4/F5 各 15 字段草案，均标「草案非生效」。
- **(3) 最终结果**：本文件 `prereg_draft.md` 在案；唯一可写路径已用；未 spawn/停止进程、未连端口、未跑测试/采样、未触碰 residual/**；接续 = 待面-E leader 在（面-B/面-C 核心 + 面-D 渲染 + DEV-SI 窗空出）后，按本草案冻结为生效 `prereg.json` 再进 P0。

---

> **变更区（append-only）**
> - v0（2026-11-26）：F1/F2/F4/F5 四点 15 字段预注册草案首版；标注 15 字段计数差异与未闭合项。
