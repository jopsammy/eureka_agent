# RD_PREREG — Rd 刺探轮 R0 预注册（定义冻结 / 授权记录）

> **Episode**：M4-RD-20261120｜**阶段**：R0（定义冻结）｜**owner**：Rd R0 冻结叶（leaf）｜**整合方**：group lead
> **性质**：R0 冻结件。本文件记录「人类 R0 已批」的执行授权、consent、阈值与样本的**预注册占位**、隐私最小化、止损。**本文件不执行 trace、不跑回滚、不启动任何进程/端口、不改产品代码。**
> **执行态迁移**：`BLOCKED / 未进入执行` → **`AUTHORIZED-R0`**（仅 R0 定义冻结获批；R1–R6 逐门仍需各自授权，见 `RD_FULL_PLAN.md §S2`）。
> **上游冻结件**：`RD_FULL_PLAN.md`、`RD_DESIGN.md`、`leaves/_SHARED_SCHEMA.md`、`leaves/L1_trace.md`（§3.a–§3.h）、`leaves/L5_classify_action.md`（§9）。
> **主 MD 指针**：`RD_FULL_PLAN.md` 头部 `执行态：R0 AUTHORIZED（2026-11-20；见 RD_PREREG.md）`。

---

## 召回记录（本节点三项纪律逐项点名）

> 合并为一段口令，但每项点名；未点名 = 未召回。本节点角色 = **叶**（上级链显式指定；覆盖 G0 默认主线程锚定）。

- **我是谁**：Rd R0 冻结叶（leaf），负责 R0 定义冻结与授权记录，产物交 group lead 整合。
- **当前节点**：R0——写 `RD_PREREG.md` / `RD_TRACE_SCHEMA.md` / `RD_DECISIONS.md` / consent 记录 / `RD_EVIDENCE_INDEX.md` 骨架，建 `run/**` 目录，并在主 MD 头加 R0 授权指针行。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：我是**执行叶**（非父中层，不创建代表、不主持协商、不裁定）。执行节点网格的「召回 + 本节点产物 + 证据落点」纪律；本节点产物 = 上述 R0 文件集；证据落点 = 各文件 + `RD_EVIDENCE_INDEX.md`。继续向下传递本召回块（本叶暂无下级；如有，未含 = 委派无效）。
- **② 石心十人（TSL = cross-branch-coordination）**：我是「同类供料叶」语境下的**只读/写自身目录叶**（不发起 episode、不停手他人、不裁定跨线争议）。遵循 I-1（锚点先行：以 `RD_FULL_PLAN`/`_SHARED_SCHEMA`/`L1`/`L5` 为准）、I-7（各锚其锚：只写 `test_reports/f38/rd_20261120/**`，不越界）。本节点无涉争执行面、无跨线共享写面冲突，无停手登记需求。证据落点 = 本文件「残差/仍待人类项」。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：角色按委派契约为**叶**。本叶闭合 = 最小可验收单元（R0 定义冻结文件集）；自建产物（阈值/样本占位、schema 冻结、consent 记录）→ 标注「计划占位」并交人类 R0 冻结 + 交 group lead / GN-004 独立审查（**不自我闭合、不越级宣称 R1–R6 可执行、不宣称产品可用**）。证据落点 = 本文件「五项自查」+ `RD_EVIDENCE_INDEX.md`。

> **委派召回块继承声明**：本叶接收的委派块已含三项纪律召回；本叶未向下委派；后续任何下级委派须按 M4 §三·补 重嵌召回块，未含 = 委派无效。

---

## 一、R0-DECISION-20261120（人类 R0 批准 → 执行态迁移）

| 项 | 内容 |
|---|---|
| decision_id | `R0-DECISION-20261120` |
| 批准范围 | **Full Rd（R0–R6）**（非「半 Rd」） |
| 暂停解冻范围 | `cui-panguan` **仅在本 Rd 范围内解冻**；Rd 之外的 `cui-panguan` 暂停状态不受本授权改变 |
| 执行态迁移 | `BLOCKED / 未进入执行` → **`AUTHORIZED-R0`**（R0 定义冻结获批） |
| 已批（逐字） | ① 范围=**Full Rd（R0–R6）**；② trace=**opt-in 真实 trace**；③ 阈值/样本=**用计划占位值** |
| 未单独批准项（按计划保守默认） | session-leg=**artifact-only**；S3 随机化=**不允许**（causal 留空）；**G2a 与 R1 并行**；样本**先 pilot 再预注册 main n** |
| 逐门授权边界 | R0 = 已授权（本文件）；**R1–R6 执行仍需各自门（G1–G6）与运行时前置**；本授权不代替各门 Go 判定，也不把 `AUTHORIZED-R0` 读作「R1–R6 可跑」 |
| 授权方 | 人类（产品 owner） |
| 登记时间 | 2026-11-20（decision 日期；文件落盘 2026-11-23） |

> **口径**：本授权 = 「允许开始 R0 定义冻结并允许后续按门推进」；**不是**「产品可用」，**不是**「阈值即真实承诺」，**不是**「trace 已采集」。R0 产物之阈值与样本量一律为「计划占位值」，见 §三/§四。

---

## 二、consent_record（opt-in 真实 trace 的采集前置硬门）

> **硬门（非事后过滤）**：**无 `consent_record`（或失效/过期/scope 不符）→ 不采集**。trace 是 R4/R5 主证据源；拿不到 opt-in 真实 trace → R4/R5 分类 `BLOCKED`（`leaves/L1_trace.md §3.a/§3.h`；`RD_FULL_PLAN.md §S3`）。

```yaml
consent_record:
  consent_id: "consent-rd-20261120-01"
  user_token: "local-human-rd-20261120"   # 脱敏 token（非用户原始 id；无密钥）
  consent_version: "1.0.0"
  scope: "live-optin eureka sessions for Rd"
  granted_at: "2026-11-20"
  expiry: "2026-11-27"
  revocable: true
  source: "live-optin"
```

| 字段 | 值 | 说明 |
|---|---|---|
| `consent_id` | `consent-rd-20261120-01` | 每次 trace run 携带 `consent_ref` 指向本记录；无 `consent_ref` = 采集无效 |
| `user_token` | `local-human-rd-20261120` | **脱敏 token**，非用户原始 id；不落姓名/邮箱/密钥 |
| `consent_version` | `1.0.0` | 与 `RD_TRACE_SCHEMA.md` schema 版本分离登记 |
| `scope` | `live-optin eureka sessions for Rd` | 仅覆盖本 Rd 的 eureka 会话 opt-in trace；越 scope 不采集 |
| `granted_at` | `2026-11-20` | 人类知情显式 opt-in（正选，非预设勾选） |
| `expiry` | `2026-11-27` | 到期即视为失效 → 停止新采集（续期须新 consent_record） |
| `revocable` | `true` | 可随时撤回 |
| `source` | `live-optin` | 唯一可作生产分布/分类证据的来源；`replay-private` 不得携带本 consent |

**采集前置判定（逐条）**：
1. 存在 `consent_record` 且未过期 → 否则**不采集**（采集前置门）。
2. 当前 session 落入 `scope` → 否则**不采集**。
3. `source=live-optin` 必带 `consent_ref`；`source=replay-private` 不得伪装携带真实用户 consent（`RD_TRACE_SCHEMA.md §3`）。
4. **撤回** → **立即停采** + 按 `consent_ref` / `run_id` 精确删除既有 trace（登记 `revoked_at`、`purge_ref`，见 §五删除流程）。

> 脱敏副本落盘：`test_reports/f38/rd_20261120/consent/consent_record.json`（无密钥、无明文凭据）。

---

## 三、阈值冻结表（R0 预注册 · **计划占位值，非产品默认/非真实九成承诺**）

> **性质声明**：下表全部为 **R0-PLACEHOLDER（计划占位值）**，用于让 R4/R5 的分类判据「可算」，**不是产品阈值、不是真实九成承诺、不是对任何模型的性能声明**。阈值在**见任何结果之前**于本 PREREG 锁定；**事后看结果再改 = 该 PREREG `BLOCKED`（须新 episode）**（`RD_FULL_PLAN.md §S10`）。

| 阈值 | 值 | 单位 / 口径 | 标签 | 来源/依据 |
|---|---|---|---|---|
| `ε_fp` | `0.01` | false_protection 单侧上界（观测 0 事件 + 上界 ≤ ε_fp） | `R0-PLACEHOLDER` | `RD_FULL_PLAN §S7.1`；`L1 §3.f.1` |
| `C_min` | `0.90` | coverage@loss 下置信界下限 | `R0-PLACEHOLDER` | `RD_FULL_PLAN §S7.1` |
| `ρ_max` | `1.0` | 额外点 / 窗口上限（density 预算门） | `R0-PLACEHOLDER` | `RD_DESIGN §四`；`RD_FULL_PLAN §S6` 预算阶梯上沿 |
| `B_max` | `65536` | logical bytes / window 成本上限 | `R0-PLACEHOLDER` | 提案占位（更保守备选 `32768`；**本 PREREG 锁定 65536**，见结果前锁定，事后不可改） |
| `R_min` | `0.95` | recovery_success（有安全点时回滚恢复成功比例）下限 | `R0-PLACEHOLDER` | `RD_FULL_PLAN §S7.1` |
| `F_min` | `0.95` | event_fidelity 下限 | `R0-PLACEHOLDER` | `RD_FULL_PLAN §S7.1` |
| `E_low` | `2` | engineer-days（B 类低代价调优上界 / C 类判别下界） | `R0-PLACEHOLDER` | `RD_FULL_PLAN §S8 PKG-B`；`RD_DESIGN §五.3` |

> **`B_max` 决策留痕**：计划原文（`RD_FULL_PLAN §S6/S7`）以 `cost ≤ B_max` 表达预算门而无具体值；本 PREREG 取 `65536`（logical bytes/window）作为提案占位，并评估过更保守的 `32768`。**在未见任何采集结果前锁定 65536**；两值均为占位，非产品阈值。锁定后不得事后调整「凑绿」。
>
> **七门分类前置（关键）**：`ε_fp + C_min` **仅支持** `false_protection` / `coverage` **两项指标的部分评估**；**A/B/C 正式分类需 §七门阈值全部冻结且硬门齐备**（`RD_FULL_PLAN §S7.1`；GN-004 SB-3）。D①/D② 属结构性判定、与阈值无关。

---

## 四、样本计划（pilot → main；**占位，正式 n 人类 R0 冻结**）

### 4.1 pilot（只作字段/映射/方差，不作分类证据）

| 项 | 值 | 用途 | 不作什么 |
|---|---|---|---|
| `n_pilot` | **12 sessions / ≥24 windows** | schema 完整性、request↔window 映射验证、`features` 方差与缺失率、`DEFF/ICC` 粗估 | **不作红/绿**、**不作分类证据**、不升级 claim |

> pilot 只用真实 opt-in trace（`source=live-optin`）或私有 replay（`source=replay-private`，仅机制/映射，不外推分布）。pilot 的机制/回滚类可含私有 workspace（`L1 §3.g`）。

### 4.2 main n（**PENDING-PILOT**，pilot 后按 `L1 §3.f` 公式预注册）

| 项 | 状态 | 公式/口径（占位参数） |
|---|---|---|
| `n_main` | **PENDING-PILOT** | `n_main = max(n_fp·DEFF, n_cov·DEFF, Σ_c n_c)` 向上取整（`L1 §3.f`）；参数 `DEFF/ICC/p̂/h_cov/min_c/ε_c` 由 pilot 估后**再行预注册** |
| trace/策略样本（事件面） | 占位 | `n_cov ≥ z²·p̂(1−p̂)/h²`，再乘 `DEFF = 1+(m̄−1)·ICC`；灾类分层每类 `n_c ≥ max(min_c, DEFF·ln α_c/ln(1−ε_c))` |
| 回滚试验样本（G2a/G2b 行面） | **确定性试验 → `DEFF=1`** | `n_fp ≥ ceil(ln α_fp / ln(1−ε_fp))`；抽样单位 = 故障类 × 试验复本（**种子由 PREREG 在执行前记录**；真值表 `_SHARED_SCHEMA §五.2` 行本身不含 seed 列）；**不乘 trace DEFF、不并入 `n_main`** |

> **两抽样空间分列（不得混入同一 `max()`）**（GN-004 SB-1）：trace/策略样本（事件面，`DEFF>1` 可能）与回滚试验样本（truth-table 行面，`DEFF=1`）**分开**登记。
> **不搬 29/29 或 200/臂**（`RD_DESIGN §六`；`_SHARED_SCHEMA §三.8`）。

### 4.3 分类门（硬口径）

- **`n_main` 未预注册前，R5 不得正式分类**；只能 `U`（`U-BLOCKED` 或 `U-UNDECIDABLE`），**不得写红/绿**（`RD_FULL_PLAN §S2.2 R5`；`_SHARED_SCHEMA §三.7`）。
- pilot 结果**不构成** main 分类证据；main 分类证据须真实 opt-in trace + 预注册的 `n_main`。

---

## 五、隐私 / 脱敏 / 最小化（必采 vs 禁采，逐条引用 L1 §3.b）

> **最小化原则**：字段「默认不采，证明为策略所需才采」；每次 schema 变更复核是否新增超最小集字段（`L1 §3.b`）。

| 面 | 规则（引用 `L1 §3.b`） |
|---|---|
| **必采（仅策略所需最小可观测面）** | session 骨架（`session_id` 哈希/token）、window 起止与 `close_reason`、step 级 `tool_name/kind/phase/seq`、`write.bytes_logical/paths_scope/covers_public`、`bash.seen`、`checkpoint.emitted/trigger_id/coverage`、`timepoint.name`、`cost`、`features`（仅 `POLICY_FEATURE_KEYS` 子集） |
| **禁采（禁止落盘）** | 密钥 / token / 凭据；完整 bash 命令明文（只存 `cmd_hash`）；prompt 全文（只存 `prompt_hash`）；完整文件内容（只存字节/scope/哈希）；任何 truth key（`p_true/pi0/pi1/label` 等 → `LeakageError`，另存 eval 面） |
| **`cmd_hash` 而非明文** | `bash.cmd_hash = sha256(规范化命令)`；明文命令**绝不**入 trace；`bash.safe_unknown` 标「无法安全归类」的保守态 |
| **`prompt_hash` 而非全文** | `request.prompt_hash = sha256(规范化 prompt)`；trace 中无 prompt 明文 |
| **路径 scope 化** | `tool.path_scope` / `write.paths[]` 只存**工作区相对、scope 化**路径（或 `<workspace>/...` 归一），不落用户绝对家目录/临时机密路径；`covers_public` 标识是否触及受保护区 |
| **归因盲区诚实** | `out_of_band.oob` 不可判定时 `attribution=unknown`，不伪造 in/out（`L1 §3.e`） |

**trace 私有存储 / 访问 / 删除（L1 §3.g）**：

| 面 | 规则 |
|---|---|
| **路径** | **`test_reports/f38/rd_20261120/run/trace/`**（独立于用户工作区、独立于 `public/`）；每 run 一个 **run-scoped 唯一目录**（如 `run/trace/run-<UTC ts>-<runid>/`；禁固定文件名、禁跨 run 覆盖） |
| **保留期** | 占位 `retention_days`（人类 R0 冻结）；到期自动清理 + 删除台账 |
| **访问控制** | 仅 Rd 授权执行者 + GN-004 独立审查按需只读；写权单写者 |
| **删除流程** | 用户撤回 / 保留期到 / run 结束 → 按 `consent_ref` 或 `run_id` **精确删除**；删除登记 `purge_ref` 落台账 |
| **`source` 区分** | `live-optin`（必带 `consent_ref`，唯一可作生产分布/分类证据）/ `replay-private`（显式标、不混 live、只服务机制/回滚/策略 screen）；物理目录与访问控制分离（见 `RD_TRACE_SCHEMA.md §3`） |

---

## 六、止损 / 时间墙 / 资源门（R1–R6 执行时强制；R0 本身不执行）

> R0 为纯文档冻结，**不触发**下列执行门；下列为 R1–R6 正式执行的硬约束，R0 先行预注册以免事后放松。

| 项 | 限制 | 超限动作 |
|---|---|---|
| 单案（case） | ≤ **120s** | 超即停、落 partial、不得重试悬挂 |
| 整轮（round） | ≤ **300s** | **>300s 须人类显式授权该特定轮次**；未获批超墙 = P0 工程事故 |
| 单步（step）/ stall 窗 | ≤ **30s** | 无可观测进展即判 `STALL` 并落盘 |
| 系统内存 `avail` | ≥ **6144MB**（目标 8192MB） | 低于硬门 → 立即停手、不叠加负载、上报 |
| 本进程 RSS | ≤ **1GB**（重载运行器 2048MB 仅限已获批者） | 超门 → 立即停手、上报 |
| 唯一入口 | 一切正式执行/复跑/取证经 **`test_reports/_harness/test_entry_adapter.py`**（F40） | 直跑探针/vitest/playwright 不构成证据 |
| 代码级时间墙 | 脚本内部 watchdog + 可中断等待 + finally 清理 | 仅外部 `subprocess.run(timeout=)` 不算墙 |
| 清理 | 只按适配器记录的自身 PID 树精确清理 | 禁按名/按端口模糊杀；不碰共享核/桥、他人实例、人类 Cherry |

> 依据：`AGENTS.md §4.13`（MDLT 语义指针）+ `.opencode/rules/rules-MDLT.md`；`AGENTS.md §4.16`；`RD_FULL_PLAN §S10`；`L5 §10`。

---

## 七、R0 自查（五项无缺口）

| 项 | 结论 | 证据/落点 |
|---|---|---|
| **授权** | ✅ 无缺口：`R0-DECISION-20261120` 记 Full Rd + 暂停仅本 Rd 解冻 + 执行态→`AUTHORIZED-R0` + 逐门边界 | §一 |
| **隐私** | ✅ 无缺口：必采/禁采逐条引用 `L1 §3.b`；trace 私有 run-scoped 目录；不落密钥/prompt 全文/bash 明文/文件内容/truth key | §五 |
| **阈值** | ✅ 无缺口：七阈值全冻结为 `R0-PLACEHOLDER` + 明标非产品值/非真实九成 + 事后不可改 + `B_max` 锁定 65536 留痕 | §三 |
| **样本** | ✅ 无缺口：`n_pilot=12 / ≥24 windows`（不作分类证据）；`n_main=PENDING-PILOT`；未预注册前 R5 只准 U/BLOCKED；两抽样空间分列 | §四 |
| **止损** | ✅ 无缺口：单案120s/整轮300s/step·stall30s/avail6144MB/RSS1GB；>300s 须人类授权；F40 唯一入口 | §六 |

**未把占位写成产品值**：全文阈值/样本均带 `R0-PLACEHOLDER` / `PENDING-PILOT` 标签，且声明「非产品默认/非真实九成承诺」。
**不启动任何测试**：R0 只写文档与目录；未起 trace、未跑回滚、未起进程/端口。

---

## 八、残差 / 仍待人类项（不越界，交 group lead）

1. **`retention_days` 未定**：trace 保留期仍为占位，需人类 R0 补冻结（`L1 §3.g`）。
2. **`n_main` 及其方差参数**：`DEFF/ICC/p̂/h_cov/min_c/ε_c` 待 pilot 后估，`n_main=PENDING-PILOT`，**pilot 后才能预注册**。
3. **阈值值本身仍为占位**：`ε_fp/C_min/ρ_max/B_max/R_min/F_min/E_low` 是「让分类可算」的计划值，**产品 owner 若要求不同真实阈值，须在本 PREREG 之外另行冻结**（不得在结果出来后回调）。
4. **`B_max` 保守档**：本 PREREG 锁 65536；若人类坚持更保守，可在**见结果前**另立新 PREREG 取 32768（不得本文件内改）。
5. **R1–R6 逐门未授权**：R0 授权不等于 R1–R6 可跑；各门（G1–G6）与运行时前置仍需各自判定与授权。
6. **session-leg / S3 / 并行 / 样本**：均按「计划保守默认」（artifact-only / 不允许 / 并行 / pilot→main），**未见人类单独批准**，本文件按默认登记（`RD_DECISIONS.md` 逐项状态）。
7. **`schema_version=rd-trace-1.0.0` 起点值**：见 `RD_TRACE_SCHEMA.md`；若 group lead/人类定为其他起点，由 `RD_TRACE_SCHEMA.md` 单点改（本 PREREG 引用之，不重复声明）。

---

## 九、证据索引（本域）

| 内容 | 路径 / 行 |
|---|---|
| 主 MD（执行态、阶段门、阈值表、样本、止损） | `test_reports/f38/rd_20261120/RD_FULL_PLAN.md` §S2/§S3.1/§S3.3/§S7.1/§S9/§S10 |
| 设计稿（claim 阶梯、四类、未决、Rn 口径） | `test_reports/f38/rd_20261120/RD_DESIGN.md` §一/§五/§六/§十 |
| 共享冻结 schema | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md` §二/§三/§五.1 |
| trace consent/隐私/最小化/样本/存储/删除 | `test_reports/f38/rd_20261120/leaves/L1_trace.md` §3.a–§3.h |
| R0 决策清单 / 风险止损 | `test_reports/f38/rd_20261120/leaves/L5_classify_action.md` §9/§10 |
| 本文件配套冻结件 | `RD_TRACE_SCHEMA.md` / `RD_DECISIONS.md` / `RD_EVIDENCE_INDEX.md` / `consent/consent_record.json` |
| 执行/资源/时间墙规则 | `AGENTS.md §4.13/§4.16`；`.opencode/rules/rules-MDLT.md` |
