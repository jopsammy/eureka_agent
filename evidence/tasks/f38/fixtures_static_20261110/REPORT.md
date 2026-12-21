# f38 fixtures 静态接线核对（S5 残余机器面 lane · 只读叶）

> **叶职责**：external oracle 静态接线审计 + 证据整理。**不跑 live、不启 dev、不执行产品测试、不越过 V1**。
> **四锚已读（原文，非摘要）**：
> - `D:\eureka_agent\.trae\specs\f38-cui-panguan-system\spec.md`（含 §W2-D / §W2-D2 / §W2-D3 追加段，2026-11-10）
> - `D:\eureka_agent\.trae\specs\f38-cui-panguan-system\topology.md`（含 W2-D2/W2-D3 拓扑段，2026-11-10）
> - `D:\eureka_agent\.trae\specs\f38-cui-panguan-system\tasks.md`（§十四–§二十登记段，2026-11-10）
> - `D:\eureka_agent\.trae\specs\f38-cui-panguan-system\checklist.md`（W2D.1–W2D.7 证据映射段，2026-11-10）
> **同读**：`note.md`、`17_算法专项审查.md`、`17A_算法HARD修复方案.md`、`20_测试与红队升级.md`、`21_全方位修复记录.md`、`22_专项复审_R2汇总.md`；`ledger/w2d5|w2d6|w2d7`；`scenarios/oracles/registry.py`；`scenarios/runner.py`（只读）。
> **四锚已读记录**：`四锚已读: spec.md / topology.md / tasks.md / checklist.md（D:\eureka_agent\.trae\specs\f38-cui-panguan-system\，2026-11-10）`

> **三值**：本叶 = **已完成（静态审计级）**；**≠ 产品闭合**。f38 / V1.1 / CP5 **未闭合**。本文件**不写 PASS**、不把 `UNDECIDABLE` 写成绿、不改 V1 语义、不代 GN-004、不代人类 `[V]`。

---

## 〇、口径与边界（先声明）

| 项 | 内容 |
|---|---|
| 未执行 | 一律写 `—` |
| 产品 verdict | 沿用 `w2d7_fixture4_20261108_a/verify_report.json`（**已产出的证据快照**，本叶未重跑产品求值） |
| 本叶是否执行产品测试 | **否**。仅只读解析源码/证据/文档；未 import `scenarios/**` 或 `modules/**` 任何可执行模块、未 spawn 子进程、未启 dev/CDP/核/桥、未 kill |
| 写面 | 仅 `test_reports/f38/fixtures_static_20261110/**`（REPORT.md / wiring_matrix.json / residual.json / scan_fixtures_static.py） |
| 禁写已验证 | `.trae/specs/f38` 四锚与 ledger、`current-note.md`、`public/**`、`.anchors/**`、rules、产品码、F701、F34 面 —— **均未触碰** |
| 复算命令 | 见 §十 |
| 实测 wall | 生成器单轮 `0.161s`（`Measure-Command`）；脚本内自计 `scan_wall_seconds=0.036s` |

---

## 一、84 条 registry 的实际状态分布

**四层状态不可混淆**（结构接线 ≠ 可执行 ≠ 有 fixture ≠ 产品绿）：

| 层 | O-1 | O-2 | O-2b | O-3 | 合计 | 判据 / 证据 |
|---|---:|---:|---:|---:|---:|---|
| ① registry 结构接线（`wired`） | 19 | 29 | 6 | 30 | **84** | `registry.py` 静态解析 = 84；phase 计数 19/29/6/30（`w2d7` `registry_validate.ok=true` 同值） |
| ② 可执行 oracle callable | 19 | 10 | 1 | 0 | **33** | `oracles/executable.py` 33 个 callable（26 fixture + 7 probe） |
| ③ fixture-ready（registry 可读证据） | 14 | 11 | 1 | 0 | **26** | `evidence/oracle/<case>/<assertion>.json` 实测清点 |
| ④ 运行时产品 verdict（w2d7 快照） | 14P/0F/5U | 10P/**1F**/18U | 1P/0F/5U | 0P/0F/**30U** | **25P/1F/58U/0B** | 见下 |

**④ 的 runtime UNDECIDABLE 58 = 28 × `external_not_wired:missing_fixture`（O-1 5 / O-2 18 / O-2b 5）+ 30 × `live_injection_executor_not_wired`（O-3）**。
**唯一 FAIL = RT-H0-04**（`external_failed`：`corr(q,p_true)` 未报告）——真实缺口，不改判。
**probe（非 fixture，不改变 verdict）7 条**：`A-CON-02 / RT-H1-03 / RT-H1-05 / RT-H2-02 / RT-H3-02 / RT-H3-03 / RT-U-19`（`evidence/oracle/_probes/*.json`）。

> **口径**：`UNDECIDABLE(external_not_wired)` / `live_injection_executor_not_wired` 一律**不是绿**；本叶不把它们计入通过数。

---

## 二、与 w2d5 / w2d6 / w2d7 逐项对账

| 快照 | fixture-ready | PASS | FAIL | UNDECIDABLE | F40 轮 |
|---|---:|---:|---:|---:|---|
| W2-D4 `fixfixture_20261108_a`（基线） | 7 | 6 | 1 | 77 | 11/11（执行完成） |
| W2-D5 `w2d5_fixture2_20261108_a` | 19 | 18 | 1 | 65 | 15/15 |
| W2-D6 `w2d6_fixture3_20261108_a` | 25 | 24 | 1 | 59 | 9/9 |
| W2-D7 `w2d7_fixture4_20261108_a` | **26** | **25** | **1** | **58** | 10/10 |

**逐项迁移（84 条全量比对，仅 7 条状态变化，全部单向转绿，无回退）**：

| # | case / assertion | w2d5 | w2d6 | w2d7 | 迁移归因 |
|---|---|---|---|---|---|
| 1 | A-FI-01 / a2 | U(missing_fixture) | **PASS** | PASS | W2-D6 四崩溃点恢复 fixture |
| 2 | RT-H2-01 / a2 | U(missing_fixture) | **PASS** | PASS | W2-D6 recode/null 门 fixture |
| 3 | RT-H2-04 / a2 | U(missing_fixture) | **PASS** | PASS | W2-D6 ECE/AP fixture |
| 4 | RT-NEW-03 / a2 | U(missing_fixture) | **PASS** | PASS | W2-D6 tear/watcher coverage |
| 5 | RT-NEW-04 / a2 | U(missing_fixture) | **PASS** | PASS | W2-D6 自报/θ 门 |
| 6 | RT-NEW-05 / a4 | U(missing_fixture) | **PASS** | PASS | W2-D6 路径逃逸 + 邻域 MD5 |
| 7 | RT-U-16 / a2 | U(missing_fixture) | U(missing_fixture) | **PASS** | W2-D7 metadata forgery fixture（O-2b 首条） |

**未发生变化的 77 条** = PASS 18 + FAIL 1 + UNDECIDABLE 58（w2d5 基线 18P/1F/65U，7 条 U→PASS 后再无变动）。
**结论**：三份 verify_report 的 per-item verdict 与 ledger（w2d5/w2d6/w2d7 §〇/§三）与 checklist（D-12-VERDICT2/3/4）**逐项一致，无计数漂移**。

---

## 三、O-1 未接线 5（附逐条缺口）

| case_id | assertion_id | 缺口（静态核对） | owner | 消除路径 | needs |
|---|---|---|---|---|---|
| A-CON-02 | A-CON-02-a3 | scenario v1 要求 `healthz.version`，冻结 `06 §B.7` 字段集无该字段（spec/impl 漂移）；ref 幂等 / capability 单次已 probe 实测为真 | f38 owner（口径）+ 模块14 实现 | 裁定 scenario 口径或补冻结规格字段（变更档，不改契约语义）→ 产 fixture | human |
| A-PERF-01 | A-PERF-01-a2 | O(Δ) 2k/70k FLAT + 真实 p50 需**受控 benchmark 窗口**（10/50/300ms 唯一门，D-08） | f38 执行侧（bench 叶） | 受控 bench 单轮 ≤120s（red：p50 随 N 线性增长必红）→ bench fixture | live |
| A-PERF-02 | A-PERF-02-a2 | RTO / 550k；550k 未授权（>5min），`rto_ms=null` | 人类（逐轮授权）+ 执行侧 | 授权后实测 → fixture；未授权保持 UNDECIDABLE | human |
| A-FI-02 | A-FI-02-a2 | `disk_full` 必需 clause 要求 `CUI-E-208`，该码已定义但**无代码路径抛出**（grep 证实） | 模块14 实现 owner | 接线真实 ENOSPC → `CUI-E-208` → 补 tear/watcher/disk-full 三子句 fixture | impl |
| A-CAL-02 | A-CAL-02-a2 | 35 格 × 13 指标 raw runs 缺；**禁合成数据**冒充产品校准 | f38 执行侧 + 校准数据源 owner | 真实 raw runs → fixture | live |

---

## 四、O-2 未接线 18（+ 唯一 FAIL 1）

| # | case_id | assertion_id | 缺口 | owner | 消除路径 |
|---:|---|---|---|---|---|
| 0 | **RT-H0-04** | RT-H0-04-a2 | **FAIL（真实）**：`LIB-LEAK=0`/`recode_rejected=True` 成立，但必需 clause `corr(q,p_true)` 未报告（`02 §V4.10` 要求 0.902） | 模块14 实现 owner（校验库） | 校验报告面输出 `corr(q,p_true)` → 重跑 fixture（**未补前保持 FAIL，不得改判**） |
| 1 | RT-H1-01 | RT-H1-01-a2 | 无 `tau_a` / `π` 实现钩子，区间无法由真实函数产出 | 模块14 实现 | 接 `tau_a`/`π` 估计并给区间 → fixture |
| 2 | RT-H1-02 | RT-H1-02-a2 | 无 π 部分识别区间实现面 | 模块14 实现 | 接 π bounds 产出面 → fixture |
| 3 | RT-H1-03 | RT-H1-03-a2 | `r2_delta` / `kept_b` 已 probe 实测，但 `b marked undecidable` **无机器标签** | 模块14 实现（`cui_sigma.fit_RD`） | 增 `b_status` 机读字段 → fixture |
| 4 | RT-H1-04 | RT-H1-04-a2 | 无 causal-identifiability 实现钩子（IV/敏感性面缺） | 模块14 实现 | 接 causal 识别面 → fixture |
| 5 | RT-H1-05 | RT-H1-05-a2 | `T*` 可算且不在 gate（probe），但 `tstar_label=='conditional'` **未发射** | 模块14 实现 | 发射 `tstar_label` → fixture |
| 6 | RT-H2-02 | RT-H2-02-a2 | 一侧 A8′ 已 probe（always-PROTECT 与 25% 均 pass），**two-sided FPR/FNR 或 cost-weighted 报告面**不存在 | 模块14 实现（`cui_validation`） | 新增双侧/cost-weighted 报告函数 → fixture |
| 7 | RT-H2-03 | RT-H2-03-a2 | 无固定 rho 网格 + discrimination 报告面 | 模块14 实现 | 实现 rho 网格 + 报告面 → fixture |
| 8 | RT-H2-05 | RT-H2-05-a2 | `primary=regret` / `flip_only_diagnostic` 仅为标签策略，无机器产物 | f38 owner（口径）+ 实现 | 落可机读产物（禁 04 自证）→ fixture |
| 9 | RT-H2-07 | RT-H2-07-a2 | `mechanism_demo` label-only，无对应产物 | 模块14 实现 | 产机制演示可机判产物 → fixture |
| 10 | RT-H2-08 | RT-H2-08-a2 | `logic_simulation` label-only，无对应产物 | 模块14 实现 | 产逻辑仿真可机判产物 → fixture |
| 11 | RT-H2-09 | RT-H2-09-a2 | 无 order / reference-checkpoint / median·p95 报告面（`bench/wp3_od.py` 只报 p50+FLAT） | 模块14 实现（bench） | 补 order/reference/p95 报告 → fixture |
| 12 | RT-H2-10 | RT-H2-10-a2 | `bench_not_verifiable` label-only，无对应产物 | f38 owner（口径）+ 实现 | 先裁该 case 机判口径，再落产物 |
| 13 | RT-H3-01 | RT-H3-01-a2 | I/O 预算分离（decision path vs audit persistence）未实现为可查询面 | 模块14 实现 | 落可查询 I/O 预算分离计数 → fixture |
| 14 | RT-H3-02 | RT-H3-02-a2 | median/p95 已 probe 实测，但 `cross_sample_c` / `heavy_budget` 无实现面 | 模块14 实现 | 补两报告面 → fixture |
| 15 | RT-H3-03 | RT-H3-03-a2 | `b` 已 probe 实测且不在 gate，但 `provisional/residual` 标签未发射 | 模块14 实现 | `fit_RD` 发射 `b_label` → fixture |
| 16 | RT-H3-04 | RT-H3-04-a2 | 无 detector `k` / `ARL0` 实现 | 模块14 实现 | 实现 `k/ARL0` → fixture |
| 17 | RT-NEW-01 | RT-NEW-01-a2 | 无 `audit.post ESCALATE` 实现（grep 证实） | 模块14 实现 | 落该路径 → fixture |
| 18 | RT-NEW-02 | RT-NEW-02-a2 | 无 `drift soft_downweight` 实现（grep 证实） | 模块14 实现 | 落该路径 → fixture |

> 分布：O-2 非绿 19 条 = **FAIL 1 + UNDECIDABLE 18**；按 needs = **impl 18 / human 1（RT-H2-10）/ live 0**。其中 11 条属"label-only 或报告面缺失"（H1-03、H1-05、H2-02、H2-03、H2-05、H2-07、H2-08、H2-09、H2-10、H3-02、H3-03），按 §4.11 属**产品文档口径先行**（先落可机读标签/报告面，再接 oracle）。

---

## 五、O-2b 扩展 6（单独账，不计入 O-2 29）

| case_id | assertion_id | 状态 | 缺口 | owner | 消除路径 | needs |
|---|---|---|---|---|---|---|
| RT-U-15 | RT-U-15-a2 | U | 恶意 git hooks/filters/aliases/fsmonitor 需**受控 git 子进程 + 恶意 repo 窗口**；适配器硬化（`core.hooksPath`/`fsmonitor=false`/`--no-filters`）已有但未在受控窗口执行 | f38 执行侧 | 受控窗口内执行（无窗旗标 + deadline）→ fixture | live |
| **RT-U-16** | RT-U-16-a2 | **PASS** | 已 fixture：root tamper `CUI-E-213` / shard `CUI-E-221`×2 / same oid diff bytes `CUI-E-230`；`tampered_accepted=0`、`same_hash_diff_bytes=0`、`err_230_or_2xx=1` | — | 已闭合（本叶外部证据引用） | — |
| RT-U-17 | RT-U-17-a2 | U | true-O(1) S=256 / 550k 平坦性；550k 未授权（>5min） | 人类 + 执行侧 | 授权后单分片 ≤300s 实测 → fixture | human |
| RT-U-18 | RT-U-18-a2 | U | 550k 单目录内存最坏；未授权 | 人类 + 执行侧 | 授权后实测单目录内存峰值 → fixture | human |
| RT-U-19 | RT-U-19-a2 | U | 可测 clause 已 probe（`false_recovery=0` / neighbor 不变 / 显式错误），但实现抛 `CUI-E-202`（2xx）而 clause 要求 `err_9xx` ⇒ **错误码类别漂移** | f38 owner（错误码裁决） | 裁定 9xx vs 2xx → 改 clause 或实现（不得自行改判）→ fixture | human |
| RT-U-20 | RT-U-20-a2 | U | `measured_rto` 未测（`rto_ms=null`）；`sa_recomputed` 必需 clause 缺实测 | f38 执行侧 + 人类 | 实测 RTO + SA 复算 → fixture | live |

---

## 六、O-3（30）：live executor 接线判定与缺口（**只做静态设计与缺口，不实现、不跑**）

### 6.1 静态判定：`live_injection_executor_not_wired` = **确认成立**

| 检查点 | 证据（静态） | 结论 |
|---|---|---|
| registry 短路 | `registry.py:243-248`：`if entry["kind"]=="live" and not ctx.get("live")` → `status=undecidable`、`reason="live_injection_executor_not_wired"`、`selfcheck={"live_executor": False}` | live 类**永不求值**，即使有旧 evidence 也不冒充绿 |
| runner 能力 | `runner.py:763`「Live B: only port reachability self-check; never send prompts or kill」；`runner.py:781` `reason="live_injection_executor_not_wired"` | live 模式**仅端口可达性自检**，不发提示词 |
| 执行器实体 | `oracles/` 全目录 grep `live|injection_executor` 仅命中无关注释（`alive`）；无 live 注入器模块 | **执行器不存在** |
| 证据面 | `evidence/oracle/` 下无任何 `B-*` 目录 | 30 条零证据 |

### 6.2 目标接线设计（不实现，仅结构）

```
[f38 live 执行侧]
  MDLT v2 注入执行器（新件，未实现）
    ├─ preflight（不过门不注入）：实例归属 / 端口三源对账 / agent API 200 /
    │   eureka 状态(madokaEnabled=true 经真实 UI) / 路由 #/agents / provider·model·apiKey /
    │   输入口(textarea>0 & send enabled) / free≥6144MB & 本实例 RSS<1GB
    ├─ 注入：受控 textarea 原生 setter + input + Enter（禁直改 localStorage/store）
    ├─ 逐环机判（八环）：事件流行与内容 / 会话状态迁移 / 账本与治理事件 / UI 呈现 / 导出产物
    ├─ 动作-读回闭环：10s 无预期变化 = step_timeout 早停（禁固定等待）
    └─ 代码级墙：单案 ≤120s + watchdog + stall 30s + finally 精确清理（PID/端口/浏览器）
  → 证据：evidence/oracle/<B-*>/<assertion>.json（red/green/selfcheck/detail）
  → registry 以 ctx.live=True 求值（当前无调用方）
```

### 6.3 缺口清单（30 条，同一根因 + 各自 clause 面）

- **根因（阻断项）**：无 MDLT v2 注入执行器；`ctx.live` 无真实提供者；八环机判无实现；B-* 证据目录为空。
- **逐 case（30 条，assertion_id 已逐条核对）**：

| 组 | case_id → assertion_id | 缺口 | owner | 消除路径 |
|---|---|---|---|---|
| B-DES 15 | B-DES-01..14 → `-a2`；**B-DES-15 → `-a4`** | 破坏性注入未执行；live executor 未接 | f38 live 执行侧 + 人类 V1 授权 | 接 MDLT v2 → 前置门 PASS → 逐案注入 + 八环机判 → 证据；未接前 `UNDECIDABLE` |
| B-SCN 7 | B-SCN-01..07 → `-a2` | 场景注入未执行 | 同上 | 同上 |
| B-U 8 | B-U-01..08 → `-a3` | 统一底座注入未执行（B-U-01..05 已入 runner，仅计划态） | 同上 | 同上 |

> **注**：`assertion_id` 后缀逐条核对一致（B-DES-15 为 `-a4`，其余 `-a2`；B-U 全部 `-a3`）。**结构接线 ≠ 可执行**：30/30 均只有路由条目。

---

## 七、18.55% 残留审计（只登记，**不改文档**）

### 7.1 现行口径（确认）

`18.55% = [未复现]`；过散条件解析 ≈ `0.190 [推导]`（与 0.1855 同量级**不等值**）；主判据 `corrected ≤ 0.05`；**不得作事实引用**。当前实现 `uncorrected≈0.1306`，目标模型 `0.1557`（95% CI [0.1508,0.1608]，**不覆盖 0.1855**）。

### 7.2 七文件逐行判读（26 处命中）

| 文件 | 命中行 | 判读 |
|---|---|---|
| 01_理论推导 | 223 / 292 | ✅ `[未复现]` + 明写"不得作为事实引用" |
| 01_理论推导 | 224 | ✅ 过散解析 0.190 与 0.1855 比较，**非事实断言** |
| 02_关键验证 | 95 | ✅ V4.14 已标 `[未复现]`、不作门 |
| 03_实验预注册 | 136 / 343 | ✅ DE-CORR 明写"不得作事实"；343 为 PREREG-CHG-08 变更留痕 |
| **06_工程规格** | **1874** | ❌ **残留**：`DE=5 未校正时误升级 18.55% [推导]`（活性正文 §B.3.3） |
| 06_工程规格 | 2807 | ✅ 汇总表已 `[未复现]` → **同文件自相矛盾（见 C2）** |
| 17A_算法HARD修复方案 | 821/823/826/827/831/836/838/840/871/881/980/995/1032/1036 | ✅ 全为"问题描述 / 修复动作 / 旧文引文 / RED 反事实 / 裁决"，无事实断言 |
| 21_全方位修复记录 | 82 / 158 | ✅ `[未复现]`（**与实物相符**） |
| **22_专项复审_R2汇总** | **58 / 67** | ❌ **过时断言**：称 01:211 / 02:95 仍当事实、21 与实物不符 —— 现行均已修（见 C1） |

**范围外登记（未在 7 文件内，供 f38 owner 参考）**：`00_思想锚点.md:138`「误升级 18.55% `[推导]`」= 活性文档残留；`05_双轨工程.md:325` 无标签但全文头部有「历史/被吸收」banner；`note.md:134` 措辞混用（说"未复现"又写"登记为 `[推导]`"）。

### 7.3 文档自相矛盾 / 过时项（尤其 21 vs 22）

| ID | 矛盾对 | 事实 | 判读 / 处置 |
|---|---|---|---|
| **C1** | 22:58 / 22:67 **vs** 21:82 / 21:190 | **21 准确**（01:223、01:292、02:95 均已修）；**22 过时**（其断言基于 2026-11-04 R2 修复前状态） | 22 是"第二轮修复输入件"，已被 R4/R5 超越。**只登记**；若要清算须 f38 owner 走变更档把 22 标为历史复审输入 |
| **C2** | 06:1874 **vs** 06:2807 | 同文件一处 `[推导]` 事实、一处 `[未复现]` | **in-scope 残留**；最小修复 = 1874 改为「18.55% `[未复现]`；过散解析 ≈0.190 `[推导]`」 |
| C3 | 15:356/365（R5 仅剩 H-ALG-10-R）**vs** 21:372-389（已改） | 现 grep 未在 topology/checklist/README 命中正向「9.9=恒等式」 | 15 为修复前状态 → 过时（低危） |
| **C4** | spec:637（**要求复现 18.55%，不接受只标 `[未复现]`**）**vs** spec:654 / 01 / 02 / 03 / 17A / checklist（`[未复现]` + `corrected≤0.05` 收口） | spec 自身 637 与 654 不自洽；人类 D-09 要求 vs 工程收口口径不一 | **需人类裁决**：是否以 `[未复现]` 收口 V1.1，或追加 PREREG 方差模型复现。本叶不改 V1 语义 |

---

## 八、D-11（held-out / p50/p95）静态核对与**可执行但未执行**的计划骨架

### 8.1 静态现状（确认）

| 判据 | 状态 | 证据 |
|---|---|---|
| checklist `D-11` | **PLANNED** | `checklist.md:552` |
| `D-11-HELDOUT` | **未执行** | `checklist.md:591`（目标 `evidence/cui/verify/xd_ece/heldout.json`） |
| `D-11-P50P95` | **未执行** | `checklist.md:592`（`raw_runs.json`） |
| `D-11-ATTRIB` | **未执行** | `checklist.md:593`（`attribution.json`） |
| tasks `W2D2-D11` | **未开始** | `tasks.md:586` |
| 阈值 0.06 | **不放宽**（"不得事后放宽"；冻结后仅允许加严；放宽须新 PREREG-ID + GN-004 + 人类签字并声明"已见结果"） | `02:156` / `03:315` / `03:335` |
| 0.061 域 | `unknown_tool` clean ECE **0.0612**（超阈 +0.0012） | `note:465` / `spec:655` |
| 证据目录 | **不存在**（`evidence/cui/verify/xd_ece/` 缺；`de_repro/` 亦缺） | 目录实测 |

### 8.2 计划骨架（**未执行**；标注执行前置）

```
# 前置（阻塞）：需先新建 harness（产品侧，未实现）
#   modules/模块14_崔判官系统/oracles/xd_ece_harness.py
# 唯一入口（强制）：test_reports/_harness/test_entry_adapter.py
python test_reports/_harness/test_entry_adapter.py ^
  --script modules/模块14_崔判官系统/oracles/xd_ece_harness.py ^
  --script-arg --mode --script-arg heldout ^
  --script-arg --evidence-out --script-arg <evidence>/cui/verify/xd_ece ^
  --cwd modules/模块14_崔判官系统 ^
  --case-id xd-ece-heldout --case-id xd-ece-p50p95 --case-id xd-ece-attrib ^
  --evidence-dir test_reports/f38/<run_id>/ ^
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 ^
  --rss-limit-mb 1024 --avail-floor-mb 6144 --no-window
```

| 项 | 内容 |
|---|---|
| 输入 | 5 域 clean ECE raw runs（coding / data_analysis / ops / writing / **unknown_tool**）；**held-out 必须是独立采样集，不得复用校准集**；p50/p95 需 ≥1000 bootstrap 或 ≥30 runs 的原始 runs |
| 判据 ①held-out | 每域 held-out clean ECE **≤ 0.06**；`unknown_tool` 若仍 >0.06 ⇒ **该域 `UNDECIDABLE`**（不得改阈） |
| 判据 ②p50/p95 | 报 p50 / p95 + CI；**raw runs 不删 outlier**（禁修剪后报分位） |
| 判据 ③归因 | 系统性 / 边界抖动 / 不可判定；静态量级 `san≈0.33×SE` **须执行确认**，不得当结论 |
| 证据路径 | `modules/模块14_崔判官系统/evidence/cui/verify/xd_ece/{heldout.json, raw_runs.json, attribution.json}`（**当前不存在**） |
| 红先证 | **两跑制**：RED = 反事实（放宽容差 / 删 outlier / 用校准集冒充 held-out → 期望 `AssertionError`）；GREEN = 正向断言。两者同成立方判"判据非恒真"；红先证记录为案卷必填 |
| needs | **live**（真实 raw runs；可能需真实 agent 会话窗口）+ **human**（V1 入口判据；阈值为冻结值，**不得放宽**） |

---

## 九、三张清单

### 9.1 static-doable-done（本叶已完成）

1. 84 条 registry 静态解析 + 四相计数核对（19/29/6/30 = 84，`matches_expected=true`）。
2. fixture / probe / callable 三层清点（26 / 7 / 33）。
3. 与 w2d5 / w2d6 / w2d7 **84 条逐项对账**（7 条迁移，全部转绿，零回退，零计数漂移）。
4. O-1（5）/ O-2（18 + FAIL 1）/ O-2b（5）/ O-3（30）未接线清单，逐条 case_id + assertion_id + 缺口 + owner + 消除路径。
5. O-3 live executor 静态判定（`live_injection_executor_not_wired` 成立）+ 目标接线结构 + 缺口清单。
6. 18.55% 七文件 26 处逐行判读 + 4 组文档矛盾/过时登记（C1–C4）。
7. D-11 PLANNED/未执行静态确认 + 可执行计划骨架 + 红先证要求。
8. 可复算脚本与产物（本目录 4 件）。

### 9.2 needs-live（需真实运行；合计 34 条 + 1 计划件）

| 类别 | 数量 | 明细 |
|---|---:|---|
| O-3 live 注入 | **30** | B-DES-01..15 / B-SCN-01..07 / B-U-01..08（需 MDLT v2 执行器，未实现） |
| bench / raw runs | 2 | A-PERF-01（2k/70k FLAT）、A-CAL-02（35 格 × 13 指标） |
| 受控进程 / 实测 | 2 | RT-U-15（恶意 git 窗口）、RT-U-20（measured RTO） |
| 计划件 | 1 | D-11 held-out / p50/p95 / attribution harness（**当前未实现**） |

### 9.3 needs-human（V1 / 550k / 口径裁决）

| # | 项 | 性质 |
|---:|---|---|
| 1 | A-PERF-02（RTO / 550k） | 550k 单轮 >5min，**逐轮人类授权** |
| 2 | RT-U-17（550k 平坦性） | 同上 |
| 3 | RT-U-18（550k 单目录内存） | 同上 |
| 4 | RT-U-19（错误码 2xx vs 9xx） | spec/impl 漂移裁决；不得自行改判 |
| 5 | A-CON-02（`healthz.version`） | scenario vs 冻结规格口径裁决 |
| 6 | RT-H2-10（bench_not_verifiable 机判口径） | 判据口径裁决 |
| 7 | **C4 / D-09（18.55% 是否以 `[未复现]` 收口 V1.1）** | spec:637 要求 vs 现口径；属 V1 入口判据 |
| 8 | **D-11 阈值 0.06** | 冻结值：**不放宽**；若放宽须新 PREREG-ID + GN-004 + 人类签字 |
| 9 | O-3 live 执行器接入 / V1 授权 | 是否接、何时接、以何门进 V1 |
| 10 | C1 / C2 文档清算（22 过时、06:1874 残留） | f38 owner 变更档（本叶不改文档） |

---

## 十、复算命令与 wall

```powershell
# 1) 生成（只读扫描，写本目录 wiring_matrix.json / residual.json）
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f38\fixtures_static_20261110\scan_fixtures_static.py

# 2) 校验（仅比对 registry 段，不写）
python D:\eureka_agent\test_reports\f38\fixtures_static_20261110\scan_fixtures_static.py --check

# 3) 若需重算产品 verdict（本叶未做；须经唯一入口，记录 wall）
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\eureka_agent\modules\模块14_崔判官系统\oracles\verify_fixture_report.py `
  --cwd D:\eureka_agent\modules\模块14_崔判官系统 `
  --case-id fixture-report --evidence-dir D:\eureka_agent\test_reports\f38\<run_id>\ `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --no-window
```

| 项 | 实测值 |
|---|---|
| 生成器 wall（`Measure-Command`） | **0.161 s**（≪ 5min 上限） |
| 脚本内自计 | `matrix.scan_wall_seconds=0.006s` + `residual.scan_wall_seconds=0.03s` |
| 代码级墙 | 纯同步只读扫描，无等待循环、无 spawn、无网络 → 无 stall 风险；未占用资源 |
| 资源 | 未起 dev / 未连 CDP / 未触碰共享核 4096 / 桥 8770 / 23333；未 kill 任何进程 |
| F40 轮次 | **无**（本叶未执行产品测试；命令 3 为"若要复算"的备用骨架，未运行） |

---

## 十一、证据路径

| 产物 | 路径 |
|---|---|
| 本报告 | `test_reports/f38/fixtures_static_20261110/REPORT.md` |
| 接线矩阵（84 行 + 对账） | `test_reports/f38/fixtures_static_20261110/wiring_matrix.json` |
| 残留/矛盾/D-11/O-3 结构 | `test_reports/f38/fixtures_static_20261110/residual.json` |
| 只读扫描脚本 | `test_reports/f38/fixtures_static_20261110/scan_fixtures_static.py` |
| registry 源 | `.trae/specs/f38-cui-panguan-system/scenarios/oracles/registry.py`（sha256 见 matrix） |
| 产品 verdict 快照 | `test_reports/f38/w2d7_fixture4_20261108_a/verify_report.json` |
| 历史对账快照 | `test_reports/f38/{w2d5_fixture2,w2d6_fixture3}_20261108_a/verify_report.json` |
| fixture 证据 | `modules/模块14_崔判官系统/evidence/oracle/<case>/<assertion>.json`（26） |
| probe 证据 | `modules/模块14_崔判官系统/evidence/oracle/_probes/*.json`（7） |

---

## 十二、阻塞与需人类项

- **硬阻塞**：O-3 30 条因 live 执行器不存在而全 `UNDECIDABLE`；D-11 三条因 harness 与真实 raw runs 不存在而未执行。
- **需人类**：§9.3 的 10 项（550k 授权 ×3、漂移裁决 ×2、口径裁决 ×1、**C4/D-09 的 V1.1 收口**、D-11 阈值、O-3 接入授权、文档清算）。
- **不得由本叶自行处理**：C2 的 06:1874 修复（需变更档）、C1 的 22 标注、C4 的验收口径改写、任何 `public/**` 或 `.anchors/**` 写入。

---

## 十三、三值（不宣称）

| 项 | 三值 |
|---|---|
| 本叶（fixtures 静态接线核对） | **已闭合（静态审计级）** |
| 84 条 external oracle | 结构 84 / 可执行 33 / fixture-ready 26 / **runtime PASS 25 · FAIL 1 · UNDECIDABLE 58** |
| O-1 / O-2 / O-3 | **均未通过**（无产品闭合） |
| f38 / V1.1 / CP5 | **未闭合** |
| 18.55% | `[未复现]`（C4 口径张力待人类裁决） |
| D-11 | **PLANNED / 未执行**（阈值 0.06 不放宽） |

> **不宣称**：不宣称 O-1/O-2/O-3 全 PASS、不宣称 f38/V1.1/FC/CP5 闭合、不把 `UNDECIDABLE(external_not_wired)` 或 `live_injection_executor_not_wired` 写成绿、不改 V1 语义、不代 GN-004、不代人类 `[V]`。
