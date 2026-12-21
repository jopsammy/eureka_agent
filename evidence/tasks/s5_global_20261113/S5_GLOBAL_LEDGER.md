# S5-GLOBAL · 静态收口批（2026-11-13）· 组账

> 角色：S5-GLOBAL group lead（中层；可向下建叶）。本批**只做不抢 R13 live 窗口的静态收口**。
> 性质：执行级证据与候选登记；**不含任何闭合声明**；三值以各支线四锚/note 原文为准。
> 写面：`test_reports/s5_global_20261113/**` + 对应支线 `note.md`/`tasks.md` append-only。
> 未宣称：**S5 未闭合**；f38/f24/f31/f36/f29/f39/URSL/F701 均未闭合。

---

## 〇、环境与硬约束（实测）

| 项 | 实测（2026-11-13 03:40~04:30） |
|---|---|
| avail | 15874MB → 13641MB（≥6144 硬门） |
| 核 4096 | LISTEN pid=29028 `opencode`（共享面，未触碰） |
| 桥 8770 | LISTEN pid=17960 `python`（共享面，未触碰） |
| Cherry 23333 | LISTEN pid=32184（未触碰） |
| 5173 / 4097 / 23336 | FREE |
| R13 live 窗口 | **他方占用；本批不启 dev / 不跑 live / 不抢占** |

- 本批**未启 dev、未跑 live/CDP、未跑 550k、未碰共享核/桥/23333、未改 F34 代码 / `r12_equiv3` / `_freeze`**。
- `public/**` 未直写（V2 仅经 governance 通道；当前仍 `awaiting_human`，见 §二）。

---

## 一、task_id 链（拉起方逐字捕获）

| 节点 | subagent_type | task_id（逐字） | 用途 | 状态 |
|---|---|---|---|---|
| S5-GLOBAL group lead（本节点） | —（本会话） | 由上级拉起方捕获回填；本文件不编造 | 组级调度/整合 | 执行中 |
| f38 W6 L1 | general | `ses_e2eb642baffeuXKkN9cu1uVcuZ` | O-1 残余 4 条 | 已完成（执行级） |
| f38 W6 L2 | general | `ses_e2eb62784ffem8xUurwleycMlY` | H1 5 + H3 4 | 已完成（执行级） |
| f38 W6 L3 | general | `ses_e2eb60944ffe2gh91aAMg1Ay6Z` | H2 7 + NEW 2 | 已完成（执行级） |
| f38 W6 L4 | general | `ses_e2eb5edf9ffeKNFiXsHPHwaGcm` | O-2b 4 | 已完成（执行级） |
| f24 B-07b 静态执行 | general | `ses_e2ea3fe76ffej9f2MHvX76cB7d` | 31 条静态执行 | 已完成（执行级） |
| f31 CP6 静态候选 | general | `ses_e2ea3e143ffeMRXfPSICbPAA4m` | 53 条候选登记 | 已完成（执行级） |
| 人类门材料 | general | `ses_e2ea3bcaeffeOMM42wZ9tXFLgN` | f36/f29/f38/f39/URSL dossier | 材料完成；裁决未开 |

> 全部叶 prompt 逐字含 lelouch 强制召回块；叶首动作均已显式加载 `G0-zero-mask-meta-discipline-ritual`。7 叶均未建下级（无链式 task_id）。

---

## 二、F701 V2 落盘（关键：**未落盘**，非 Geass 不可用）

### 2.1 事实

- 五件契约 `f701-a0-compat-v2-001..005` 于 2026-11-11 已提交治理，当前状态均 = **`awaiting_human`（version 2）**；`public/schema/prokaryon/` **不存在**。
- 2026-11-12 人类已口头批准（current-note），但**治理记录未推进到批准/派发**；本次不得绕过治理直写 public。
- 重复提交同 ID（含补充 source 路径/hash 的 `what`）被治理拒绝：`同一 submission_id 的内容摘要不一致`（内容摘要一致性保护）；按纪律**不重试覆盖**。
- 结论：**V2 = `BLOCKED(governance_human_approval)`**，非 Geass 不可用；`public/` 零写入。

### 2.2 public 写入前后哈希 / 校验（pre-state）

- `public/schema/prokaryon` 目录：**不存在**（pre；结构证据）。
- 候选正本（`modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/`，全部 json draft-07 校验 PASS）：

| 文件 | bytes | sha256 |
|---|---:|---|
| event_envelope.schema.json | 15783 | `c2ebd741666e4a18a5565119d5cc82dd8f5fae798c43591998153cecb15f4009` |
| session_state.schema.json | 7689 | `0fba71db2590e2c6e9f31f2fc36f1891ebc7457c5fbfe7d86781af5a5a5e9838` |
| http_api.schema.json | 26388 | `b696cff53567fc5de2dd9a273dd5b5d5c0d844e1adc1799411b5a78794bf0943` |
| config_keys.schema.json | 12202 | `57c1ce723f76acfb9048cc2b44370bd65284e948584885c361750de97d8aa350` |
| CHANGELOG.md | 3273 | `887ac5f0e4aca5c7d4c69700b9409d1db496727de759dab3fab5913babb9c551` |

- **D-T5 陈旧文档（已登记，不静默）**：`V2_PREP.md` 记录 `http_api.schema.json` = 25663B / 生成于 01:07；实际正本 26388B / mtime 2026-11-11 01:54（晚于 V2_PREP）。当前正本 draft-07 校验 PASS；落盘前须由人类/Geass 知悉该差异。
- 证据：`test_reports/s5_global_20261113/v2/{pre_validate.json, validate_v2.py}`。
- **after 哈希 = 不适用**（public 未写）。

### 2.3 解除条件（人类门）

1. 人类在治理通道批准 5 件（当前 `awaiting_human`）；
2. Geass 派发后逐文件写入 `public/schema/prokaryon/`（写前 `ec7_action_gate` + s0401）；
3. 写后复算 5 文件 sha256 与上表一致，并登记 `public/schema/CHANGELOG.md` 是否同步（A-5 需单独授权）。
- G-6（`public/interface_stub/U0_kernel_adapter.pyi` 2.0.0）保持 deferred，不并入。

---

## 三、f38 fixtures W6（4 叶并行，静态）

| 项 | 基线（W5） | W6 结果 |
|---|---:|---:|
| registry 结构接线 | 84 | **84**（独立复跑 `registry_validate.ok=true`） |
| fixture-ready | 28 | **28（+0）** |
| 产品 verdict | 27P·1F·56U·0B | **27P·1F·56U·0B**（未变） |
| 真实 probe | 26 | **26（全部刷新/补全）** |
| 新增 fixture | — | **0** |

- 26 条残余（O-1 4 / O-2 18 / O-2b 4；O-3 30 live 排除）**全部独立重评后仍不可静态构造成 fixture**，逐条写入更完整的真实 probe（含真实 witness、原始实测值、逐条 `missing_clauses`）。
- **RT-H0-04 仍真实 FAIL（`external_failed`）**，未触碰、未改判。
- 独立复跑：`test_reports/s5_global_20261113/f38_w6/merge_verify_20261113.json`（`python modules/模块14_崔判官系统/oracles/verify_fixture_report.py`，EXIT=0；84 结构 / 28 ready / probes=26）。
- 叶 wall：L1 9.551s(4/4) · L2 5.537s(10/10) · L3 19.249s(11/11) · L4 99.036s(5/5)；均 ≤300s，RSS≤975.8MB，orphans=[]，no_window。
- 关键残余（全部 impl/human/live，非本批可动）：
  - O-1：A-CON-02 `healthz.version` 缺失；A-PERF-02 550k 未授权；A-FI-02 `CUI-E-208` 无 raise 路径 + 真实 ENOSPC 不可制造；A-CAL-02 无 35×13 raw runs。
  - O-2：H1/H2/H3/NEW 均缺机器标签/报告面/实现钩子（8 impl + 1 human 口径）；H2-02 前两子句实测为假，补报告面只会得 FAIL，不得为涨 PASS 改判。
  - O-2b：U-17/U-18 550k；U-19 2xx vs 9xx 待 owner 裁决（保持 UNDECIDABLE）；U-20 RTO/SA 实现面缺失。
- 证据：`test_reports/s5_global_20261113/f38_w6/{GROUP_CONTRACT.md,L1..L4/**,merge_verify_20261113.json}`；probe 更新落 `modules/模块14_崔判官系统/evidence/oracle/_probes/**`（未改产品码）。

---

## 四、f24 B-07b · 31 条静态可执行项（已实际执行）

| 三值 | 数 |
|---|---:|
| PASS | **25** |
| FAIL | **2** |
| BLOCKED | **4** |
| UNDECIDABLE | 0 |
| 未执行（live） | 72（等 R13 窗口后） |
| 未执行（restricted） | 5（需人类 + SI 私有栈） |

- **FAIL（均为器械/判据缺陷，非产品红）**：
  - `case20`：D-T1 复算 oracle 缺陷（matrix 键按轮次文本聚合致 `len(matrix)>=6` 恒不可满足；终态比较对象错位）；product_red=false，判据级复算 5/5 通过。
  - `CS-15`：D-T5 夹具陈旧（`test_u0_timing.py` 8P/8F，`_SubmitHandlerHost` 缺 `_reject_if_madoka_off`）——产品红未成立。
- **BLOCKED**：
  - `OB-31/32/33`：D-T5 源码行号漂移（OB-32 已由 E26 加 `sessionId` 并修正）；只读定位，未改产品码。
  - `CS-14`：`BLOCKED(resource_rss_limit)`，vitest 子进程 RSS 1102.66MB > 1024；按 §4.13 重载例外需人类审批后 1536MB 复跑，未擅放宽。
- 红先证：5 类判据两跑制均有区分力（`redfirst.json`，经 F40 PASS）。
- wall：逐案合计 45.6s（单案最长 4.4s）；零 orphans；recalc 的 `EV_ROOT` 已重定向到本叶，`outside_writes=[]`。
- 证据：`test_reports/s5_global_20261113/f24_b07b_exec/{RUN_REPORT.md,three_value_exec.json,three_value_exec.md,redfirst.json,gen_*.py,f40_*/**,recalc_out/**}`。
- **不宣称 B-07b / f24 闭合**；72 live + 5 restricted 未执行、未改判。

---

## 五、f31 CP6 · 53 条「可静态关闭候选」（仅登记）

| 项 | 数 |
|---|---:|
| 剩余（59） | 54 核侧 + 5 渲染侧 |
| `candidate_static` | **53** |
| `candidate_needs_human`（范围外） | 5（A-020/B-086/B-089/B-098/B-091） |
| `candidate_invalid(stale/dup)`（范围外） | 1（B-082 不在盘） |

- 53/53 复核为静态可关候选；但**「技术可关 ≠ CP6 已关」**：53 项全部位于 `opencode/**` 禁写面，正确处置 = **登记 = 无动作/保留**，不得申请写权；G1/G2 签收属人类。
- 计数三源一致（59 = 53+5+1；54+5；brief 43+11=54）；3 处口径/路径差异已登记不改数（D1 路径简写、D2「保留 58」≠static 数、D3 行号换行口径）。
- F40：GREEN 5/5（1.076s）/ RED 4/4（0.542s）；orphans=[]；禁写面 0 写操作；53 对象近 1h mtime 无变化。
- 证据：`test_reports/s5_global_20261113/f31_cp6_static_candidates/{candidates.json,REPORT.md,candidates_check.json,verify_candidates.py}`。
- **不宣称 CP6/f31 闭合；不接受人类签收（接受 ≠ 闭合）。**

---

## 六、人类门材料（只整理，不代裁）

- 交付：`test_reports/s5_global_20261113/human_gates/{MANIFEST.json,f36.md,f29.md,f38_v1_550k.md,f39.md,ursl.md}`。
- 规模：**44 待裁项 / 129 选项 / 93 证据引用**。
- 重要事实校正（材料内已写，供人类门批次采用）：
  - **f38：V1 已于 2026-11-03 批准；当前待裁 = V1.1（D-01..D-15）**；`current-note:111` 的「V1 待裁」为 stale。550k 未授权未执行。
  - **f39：V1/V2 已由 D-PL-2（2026-11-08）确认终态，不再待裁**；剩 V3/V5/V4 + JOINT-F34 + f34 N6/N13。
  - **URSL：V-URSL-1 / V-URSL-3 / H-1~H-6 已裁/采用，不重开**；剩 V-URSL-2、状态归一、P5.3、live。
  - **f36：W6 已于 2026-11-08 在 D-PL-4 授权下执行 R1–R8（R5a=UNDECIDABLE，其余 PASS）**；仍未闭合（GN-004 T3 / 人类 final / 锚点回写）。
- **现在禁止开启**：f36 共享核停机窗口（本批硬约束；任何新窗口须新授权 + 协同 ack + 资源门 + 先写 `pre/window.md`，共享面 PID 已变须重采）；f38 550k；f29 WP8 live；f39 WP3/4/5；URSL public PATCH/live。
- 共享面只读快照：4096=29028 / 8770=17960 / 23333=32184；avail 13641MB（**与新窗口须重采，禁止沿用旧 PID**）。

---

## 七、残余（显式）

1. **F701 V2**：5 件 `awaiting_human`；public 未写；http_api 正本 26388B（V2_PREP 25663B 为陈旧记录）；G-6 deferred。
2. **f38**：28/84；26 条残余全为 impl/human/live；O-3 30 需 live 执行器；V1.1 与 550k 待人类。
3. **f24**：25P/2F/4B（31 条静态）；72 live 等 R13；5 restricted 等人类；CS-14 1536MB 复跑待审批。
4. **f31**：53 候选仅登记；SD-2 人类裁未开；CP6 未闭合。
5. **人类门**：44 项待裁；f36 窗口、f38 550k、URSL live 等禁止开启。
6. **本批未做**：任何 live / dev / 550k / 共享核桥操作；任何闭合宣称。

---

## 八、三值

| 项 | 三值 |
|---|---|
| 本批（S5-GLOBAL 静态收口） | **执行级完成（证据落盘）**；≠ 产品闭合 |
| F701 V2 | **BLOCKED(governance_human_approval)**（public 未写） |
| f38 | **未闭合**（28/84；RT-H0-04 仍 FAIL） |
| f24 B-07b | **未闭合**（31 静态执行完成；72 live + 5 restricted 未执行） |
| f31 CP6 | **未闭合**（53 候选登记；不签收） |
| 人类门材料 | 材料完成；裁决**未开始** |
| **S5** | **未闭合** |
