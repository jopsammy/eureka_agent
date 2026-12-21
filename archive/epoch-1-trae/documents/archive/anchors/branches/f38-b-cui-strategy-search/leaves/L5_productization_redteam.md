# L5 — 阶段 7：端到端产品化落地接线 + 一致性测试 + 通道 A + 红队剧本（规划供料）

```yaml
leaf_id: "L5"
role: "执行叶（f38-b 规划执行叶 L5；上级链显式指定为叶；不建代表、不主持协商、不裁定）"
scope: "只读规划；只写 leaves/L5_productization_redteam.md；不写其他叶/主 MD/产品代码/public/**/.eureka/**/current-note.md/rules/cherry/opencode/他支线；不跑实验/测试/进程/端口"
recall_record: "§0 四节点召回表（翁法罗斯之环 + TSL + lelouch 逐节点点名）"
input_anchors:
  - ".trae/specs/f38-b-cui-strategy-search/_OUTLINE.md（§6 阶段7 / §7 指标契约 / §8 证据纪律 / §9 回滚边 f）"
  - ".trae/specs/f38-b-cui-strategy-search/leaves/L4_strategy_card_consistency.md（一致性契约：不变量/等价性测试/无漂移矩阵；**并行产出，本叶标已对账**）"
  - ".trae/specs/f38-b-cui-strategy-search/leaves/L3_bench_ablation.md（实验台/灾类 §3.4/失败分类 §4.3/一致性四维 §2.5/回滚边 §8）"
  - "test_reports/f38/rd_20261120/RD_WIRING.md（producer idle-only、五时点未接、density 不调度、estimate_q 无消费者、S1–S5 not_wired、session-leg partial）"
  - "AGENTS.md §4.5 s0601 / §4.7 运行时取证 / §4.10 通道 A / §4.13 MDLT / §4.15 多开 / §4.16 资源护栏"
  - ".opencode/rules/rules-MDLT.md（四阶段 P0–P3 / manifest / 时间墙 / 判定值）"
deliverable:
  - "A. 产品化接线计划（feature flag/迁移/性能/磁盘/可观测性/治理/人类控制/回退；不改 public 除非 s0601；接入点=producer 五时点 vs idle-only、density 调度、estimate_q 消费者、S1–S5 not_wired 接线前置）"
  - "B. 一致性测试设计（harness vs 产品同策略同数据同指标；验阶段 6 契约；无漂移证据；引用 L4 不变量/等价性/无漂移矩阵〔已对账〕）"
  - "C. 通道 A 测试矩阵（契约/单元/集成/故障/性能；红先证；唯一入口适配器；L0–L5；每边界最低层钉一次 + 黄金路径 + 每类故障一注入）"
  - "D. 红队剧本（8 类故障；阴/阳对照；四值不压扁）"
  - "E. MDLT/通道 B 补充（真实路径叠加；P0–P3；recipe_id + manifest）"
  - "F. 产品化验收门（G7）"
  - "G. 未闭合项（三值）"
evidence_refs: ["见 §10"]
claim_level: "mechanism-only（本叶为规划产物，不产生执行证据；引用上游一律标 model-conditional 且不升级）"
open_items: ["见 §8（L4 已对账 / 接线前置 / 阈值待冻结 / H 人因 / 成本门口径 / 适配器 manifest / 多开窗口）"]
```

> **性质声明**：本文件是**规划与只读取证**。**不执行实验、不改产品、不跑测试、不采 trace、不启动进程/端口、不改治理模式**。凡写「执行 / 跑 / 注入」处一律是**设计步骤 + 判据**，不是已发生动作。
> **阶段 7 在真实执行时可再拆**（7a 接线 / 7b 一致性 / 7c 通道 A / 7d 红队 / 7e MDLT）；本叶只给**规划结构与判据**，不执行、不预分配执行者、不建组级层（若届时 ≥2 叶共享组级产物，按 `rules-7-b §三` 建 group lead，由子代理承载）。

> **对账状态（GN-004 S1/D1 修订，2026-11-24）**：L4↔L5 已由 group lead 对账，结论见 `note.md §四.0`。本文内"已对账 / design-placeholder"标记 = 契约阈值在 G2 前仍为占位（须人类冻结），**不是"未对账"**；L5 已采纳 L4 的 INV registry（INV-F1..INV-M2）、等价性四量 E1–E4、无漂移矩阵 M1–M10，差异已逐条登记于 `note.md §四.0`。

---

## §0 召回记录（三项纪律逐节点点名；未点名 = 未召回）

> 角色 = **叶**（上级链显式指定，覆盖 G0 默认主线程锚定，按 G0 点名锚定 #1「上级指定角色」例外）。本叶**未向下委派**；若后续被要求下派，须按 M4 §三·补重嵌召回块（叶级 ≥ TSL + lelouch），未含 = 委派无效。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N1 启动 / 读入** | 我是 **L5 执行叶**（非父中层；不建代表、不主持协商、不裁定）；读冻结 `_OUTLINE` 与只读证据后只写自身写面 | 卡 4（只读供料叶）：I-1 锚点先行（`_OUTLINE` §6/§7/§8/§9 + L3 + RD_WIRING + L4〔已对账〕）；I-4 权威归位；**无涉争面、无停手需求** | 叶角色（`references/leaf.md`）：本节点 = 判闭合 / 接口 / 验收 | 本文件头部 |
| **N2 产品化接线 + 一致性设计** | §四 节点 4「供料」：只读既有证据、不代他叶表态；不越界宣称闭合 | 卡 4：只读、证据带路径；不改他线、不背书他叶结论（L4 标已对账） | 叶 §二「可复算证据」：设计判据须可判 + 不自闭合；引用 L4 不变量前显式标已对账 | §2–§3 |
| **N3 通道 A 矩阵 + 红队剧本设计** | §四 节点 5：产物 = 测试矩阵 + 红队剧本；自建判据**请求独立复核** | 卡 4：逐项给判据；不可判定项显式单列（I-5 沉默 ≠ 同意） | 叶 §二：完成闭合 + 逐项留证据；自建测试设计不自审当独立验证（建议 GN-004/盲复算） | §4–§5 |
| **N4 MDLT 补充 + 验收门 + 收口** | §四 节点 6「交回」：**不宣称全局闭合**（G2 归主线程 closeout） | **I-5**：`当前不可判定` / 未闭合项显式保留，不静默填坑；I-7 各锚其锚 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | §6–§11 |

> 三项均逐节点点名；未点名 = 未召回。**本叶全程无跨支线协同事项**（纯只读规划供料，不约束他方资产），故 TSL 走卡 4 只读路径，不触发停手/协商。

---

## §1 范围、边界、claim 上限与依赖

| 项 | 内容 |
|---|---|
| **覆盖阶段** | **仅阶段 7**（端到端产品化接线 + 一致性测试 + 通道 A + 红队 + MDLT 补充 + 验收门），消费阶段 6 冻结产物 |
| **不覆盖** | 阶段 1–6（L1/L2/L3/L4 承担）—— 本叶**只消费**其冻结产物；阶段 3–5 实验设计归 L3；一致性契约正文归 L4 |
| **claim 上限（硬）** | 本叶一切结论最高 `model-conditional`；`production-conditional` 需 G1 闭合（当前 `NOT_ALIGNABLE`）+ G7 通过；`causal` 需 S3 随机化（当前 off）⇒ 永久留空。阶梯：`mechanism-only < model-conditional < production-conditional < causal` |
| **依赖（只读）** | `_OUTLINE` §6 阶段7 / §7 指标 / §8 证据 / §9 回滚边 f；L3 §2.5/§3.4/§4.3/§8；L4（**已对账**）；`RD_WIRING`（wiring 事实）；`AGENTS` §4.5/§4.7/§4.10/§4.13/§4.15/§4.16；`rules-MDLT` |
| **上游前置（执行时）** | G6（策略卡 + 一致性契约冻结）—— 未冻结**不得进阶段 7**（`_OUTLINE §6 阶段6`）；接线前置（§2.11）满足；人类产品化 go 前不得宣称可用 |
| **消费者** | group lead（整合进 `PLAN.md` 阶段 7 章 + 测试矩阵）；人类验收；f38-b 执行组 |

---

## §2 A. 产品化接线计划

> **核心纪律**：cui（崔判官）是 Madoka 治理子部分（`L6 §3.1`），接线是**治理面接线**，不是给 agent 加工具/过滤器。策略冻结后的接入必须**语义等价**（同策略/同触发点/同字段/同失败模式/同指标），否则 G7 一致性门不过。**不改 `public/` 契约除非走 s0601**（`AGENTS §4.5/§4.12`）。

### §2.1 接线总览：现状（O3）→ 目标（接入冻结策略卡）

| 维度 | 现状（`RD_WIRING` 实测，O3 产品态） | 目标（接入冻结策略卡后） | 接线前置 |
|---|---|---|---|
| **触发点** | **producer = idle-only**：仅 `session.idle`/`session.terminal` 窗口发布即打点（S0 唯一 wired） | 固定点集合（五时点若卡片含）+ 概率/确定性打点层（S2/S4 视卡片） | 五时点 producer 未接（§2.2-1）；S0 idle 语义不得被破坏 |
| **五时点** | **未接**（Geass/Homura/GN-004 始末无 `record_timepoint_called=true`） | 若卡片采用五时点固定点 → 需接入三族边界打点 | 需 producer 消费治理事件边界（§2.2-1） |
| **density** | **只校验/派生、不调度**（T4：density 是输出非输入，无代码以 density 触发 checkpoint） | density 仍**由 D 派生**（`_OUTLINE §2`），**不得变成独立旋钮**（P3 假设） | 禁止把 density 直接当调度输入（防破坏 RPO 语义） |
| **estimate_q** | **无消费者、无 horizon**（S4 not_wired；q 是壳） | 若卡片为 S4/S5 → 接入 estimate_q 消费者 + 显式 horizon `H` | q 未校准则 S4 `UNDECIDABLE`（§2.2-3） |
| **S1–S5** | 全 **not_wired** | 卡片选定的臂需接线（S2 第一代核心候选；S1/S3/S4/S5 条件） | 见 §2.2-4 逐臂前置 |
| **session-leg** | **partial**（`checkpoint.emitted` 依赖窗口内成功可逆写；断连按 timeout 收口） | 保持 partial 诚实语义，不得伪 complete | 窗口关闭语义一致（§3.4） |

### §2.2 接入点逐项接线前置（缺一即 `BLOCKED`）

> 一律遵循「接线前置未满足 → `BLOCKED(wiring)`，不得以 idle-only 冒充已接新臂；不得直改产品权限凑通」。

**§2.2-1 五时点 producer（S1 固定点层）接线前置**
- 前置：① 三族边界事件在 U0 事件流可取（Geass 始/末、Homura 始/末、GN-004 始，`_OUTLINE §2`）；② producer 新增 `record_timepoint_called` 可观测探针（供 §4/红队核验，T7 修正）；③ 五时点打点**不计额外投机点**（固定点层 §4 语义）但计入 baseline，与 S0 idle 打点的关系须在同 trace 上折算（否则 coverage/cost 口径错位）。
- 判据：live 出现 `record_timepoint_called=true` 且 seq 可对齐；缺失 → `BLOCKED(not_wired)`（T7 现状 `not_wired`）。
- **不改 public**：producer 属产品内部实现；若需暴露新字段给跨进程消费者 → 走 §2.8/s0601。

**§2.2-2 density 调度（保持"派生不调度"）接线前置**
- 前置：① density 由 D 派生（不是输入旋钮，P3/T4）；② 若卡片需要"在 density 约束下决策打点"，决策单位一律 step/tool event/window 关闭事件，**禁回合中点**（`_OUTLINE §4`）；③ 不得让 density 直接触发 checkpoint（否则违背 RPO 语义）。
- 判据：代码中**无** density→checkpoint 触发路径（T4 反证：存在即回到阶段 1/2）；density 仅作均摊/预算换算。

**§2.2-3 estimate_q 消费者（S4/S5 前置）接线前置**
- 前置：① `estimate_q` 补 **horizon `H`**（`q = P(disaster in (t,t+H] | features)`，L3 §5.1）；② 标签成熟/删失/漂移处理（L3 §5.3）；③ features 禁含 truth key（防 `LeakageError`）；④ 有消费者（S4 硬预算 `q>τ`）。
- 判据：q 未校准 ⇒ S4 `UNDECIDABLE`（不得 wiring 一个未校准 q 当第一代）；q 校准通过（L3 §5.2）才可接。

**§2.2-4 S1–S5 逐臂接线前置**

| 臂 | wiring 前置 | 当前状态（`RD_WIRING`） | 接线判据 |
|---|---|---|---|
| **S0** | 已 wired（idle-only） | wired | 保持语义不变（回归测试钉住） |
| **S1** | 五时点 producer（§2.2-1） | not_wired | `record_timepoint_called=true` |
| **S2** | A0→真 checkpoint 接线（每 k tool event / 每 B bytes 确定性）+ 成功写路径 | not_wired（补跑已证 18 成功写/12 checkpoint，但 probe-scale） | 确定性打点可复现；counted⟺persisted∧verified |
| **S3** | 同 S2 + **人类随机化授权**（记 propensity） | not_wired；随机化 off | 无授权 ⇒ `BLOCKED`；causal 永久留空 |
| **S4** | §2.2-3 + 硬预算上限 | not_wired；q 未校准 | q 校准 + 消费 → 否则 `UNDECIDABLE` |
| **S5** | S4 + 混合 `π` | not_wired；后置 | 第二代，非本代接线目标 |

> **接线现实**：今日唯一 wired = S0；接线**先按冻结卡片选定臂**排（不是全接）。未选定臂标 `BLOCKED(not_wired)`，不得空值冒充已接。

### §2.3 Feature flag / 开关

| 开关 | 作用 | 默认 | 回退语义 |
|---|---|---|---|
| `cui.sparse_strategy.enabled` | 总开关：冻结策略 vs S0 idle baseline | **off**（默认 S0，不改变现状行为） | 关闭 = 完全回退 S0 idle-only，零行为变化 |
| `cui.strategy.arm` | 臂选择 S0/S1/S2/…（仅冻结卡片允许的臂） | `S0` | 越权臂 → 拒绝启动（防未冻结臂上线） |
| `cui.budget.tier` | 预算档 0/0.25/0.5/1.0（`ρ_max=1.0` 上限） | `0` | 超上限 → clamp + 告警（不得静默超发） |
| `cui.q.enabled` | estimate_q 消费者开关（S4/S5） | **off**（q 未校准） | off = S4 不启用 |
| `cui.redteam.canary` | 红队金丝雀（5 类故障注入开关，仅测试环境） | off | 生产强制 off（配置校验拒绝） |

- **配置落位**：开关本身若为产品配置 → 权威 schema 落 `public/config_template/`（走 s0601 若新增）；产品侧投影可落 `.eureka/config/**`（f29 写者）。**本叶不写任何配置**，仅规划。
- **flag 纪律**：flag 默认全 off = 零行为变化（可回退）；flag 组合非法（如 `arm=S4` 且 `q.enabled=off`）→ 拒绝启动并给可行动理由（对齐"拒绝必须带理由"）。

### §2.4 迁移

| 迁移项 | 计划 | 回退 |
|---|---|---|
| 既有 idle-only 会话 | 不清历史；新 flag 只影响新窗口决策 | 关 flag 即回 S0 |
| density/预算换算口径 | 同 trace 折算（三轴不等价，`_OUTLINE §4`），**不得混用** | 保留旧口径快照 |
| checkpoint 存储布局 | **不变**（沿用现有 `runtime.checkpoint`/保留策略） | 存储布局零变更 ⇒ 无迁移风险 |
| 已发射 checkpoint | 只读保留；新策略不追溯改写历史 | 历史 anchor 不动 |

> 迁移原则：**布局不变、口径显式、默认 off、可一键回 S0**。任何跨进程字段新增/变更 → 走 §2.8 + s0601，**不得直改 public/ 也不得私改产品 schema**。

### §2.5 性能

| 项 | 预算 / 判据 | 依据 |
|---|---|---|
| checkpoint 额外开销 | 固定点层额外 0；概率/确定性层 ≤ `ρ_max=1.0` 额外/窗口 | `_OUTLINE §2/§7` |
| 写放大 | logical bytes/window ≤ `B_max=65536`（**T1 未定 ⇒ 当前不可裁定**，需标 `UNDECIDABLE` 而非 PASS） | `_OUTLINE §7`；L3 §3.6 |
| 热路径侵入 | 打点判定 O(1)/event；禁阻塞主事件流（异步观测，`AGENTS §〇`） | 治理异步纪律 |
| 回归门 | 接线前后同 trace p50/p95 性能不劣化超容差（容差待 L4/预注册冻结） | R18 性能基线参照（只读） |
| 资源护栏 | 测试装置单案 ≤120s / 整轮 ≤300s / RSS ≤1GB / avail≥6144MB（`AGENTS §4.16`） | 硬门 |

> 成本门 `cost ≤ B_max` 当前**不可裁定**（bytes/window vs bytes/turn + T1 未定）⇒ 性能验收只能给"成本量级 + 待裁定"，**不得写 PASS**（L3 §3.6 口径纪律）。

### §2.6 磁盘 / 保留

| 项 | 计划 | 判据 |
|---|---|---|
| 保留策略 | 沿用"最近安全点 + 风险前安全点 + 少量历史"（`L6 §3.1`）；稀疏策略降低磁盘占用 | retention 生效、不无界增长 |
| 空间上限 | 由现有保留配置界定；策略不得突破 | 空间上限校验 |
| 存储满/腐蚀 | fail-closed（不得假 complete）；`silent_corruption` 检测 | 检测到 → 拒称可回滚 |
| 恢复边界 | 超保留窗口的安全点按策略回收；恢复越界 → fail-closed | B_d 恢复成功判据（§5 红队类 6） |

### §2.7 可观测性

| 观测面 | 内容 | 用途 |
|---|---|---|
| `record_timepoint_called` | 五时点是否真打（T7 探针） | 证明固定点已接（非 idle 冒充） |
| `checkpoint.emitted` | 仅成功可逆写时为 true；被拒 write 不计 | 防假保护 |
| `density_extra / budget_tier` | 实际额外点/窗口 + 档 | 防预算逃逸 |
| `counted / persisted / verified` | checkpoint 三态（counted⟺persisted∧verified） | 独立证据（非自证） |
| `false_protection` | 假 complete / 假保护率 | 红队类 1 |
| seq / window.close_reason | 单调、断连/超时诚实收口 | 防事件丢失/竞态 |
| 核日志 / sqlite / U1 / submission 账本 | 物理闸门与治理裁决（`AGENTS §4.7.1`） | 防权限绕过取证 |

> 可观测性以**审计面**为证据源（不采信执行者自报，`L6 §3.2`）。指标读数口径注明分母（window vs turn，T1 未定）。

### §2.8 治理（Madoka / 三族 / 五时点边界 / 契约变更）

- **治理边界即打点边界**：五时点 = 三族（Geass 始/末、Homura 始/末、GN-004 始）的 **checkpoint 边界，不是捕获边界**（`_OUTLINE §2`；`L6 §3.1`）。
- **回滚是 L3 不可逆动作**：只能人类/闸门包触发（`L6 §3.1`），签名门槛可配；策略接线**不得**让 agent 自主触发回滚。
- **契约变更纪律（硬）**：接线若需新增/变更**跨进程/跨模块契约**（数据 schema / IPC 载荷 / 事件帧 / 配置 schema）——
  - 权威定义落 `public/schema/`、`public/config_template/`（`AGENTS §4.12`）；
  - **必须走 s0601**（`AGENTS §4.5`）+ Geass 治理 + GN-004 + 人类批准；
  - **本叶禁止直改 public/**；产品侧投影（`.eureka/**`）按 §4.1.1 白名单由 f29 写；
  - 新增"公共契约"未走 s0601 ⇒ 视为不合规，不得合流。
- **不新增平行活性规则正本**；治理逻辑本体由治理层代码承载（`AGENTS §4.6`）。

### §2.9 人类控制（EC-7 / [V] 节点）

| 控制点 | 人类动作 | 触发 |
|---|---|---|
| 产品化 go | 人类 `[V]` 裁决（`_OUTLINE §12-6`） | G7 一致性 + 通道 A + 红队（+MDLT）通过后 |
| 回滚触发 | 人类/闸门包触发不可逆回滚 | 检测到不安全/假保护 |
| model-conditional 封顶 | 人类裁决是否接受 G1 结构性不可对齐时封顶停调参（`_OUTLINE §12-7`） | G1 `NOT_ALIGNABLE` |
| 预算/阈值变更 | 人类确认（目标函数阶段 2 冻结，不得事后改） | 任何阈值调整需新版本重预注册 |
| 破坏性操作 | `ec7_action_gate` 拦截（`rules-0 §四-7.2`） | 覆盖 public/ 等受保护路径 |

> 人类信号走 EC-7（开放判断转选择题）；本叶只给控制点，不代裁。

### §2.10 回退 / kill switch

| 回退层 | 动作 | 验证 |
|---|---|---|
| L0 配置回退 | 关 `cui.sparse_strategy.enabled` → 完全回 S0 idle-only | 回归测试：行为与接线前逐 trace 一致 |
| L1 臂回退 | `arm` 回 `S0` | 同上 |
| L2 契约回退 | 若一致性失败 → 回滚阶段 6（契约漂移，`_OUTLINE §9 边 f`） | 保留旧契约版 + 差异 |
| L3 数据回退 | 保留策略不变，历史 anchor 不动 | 存储布局零变更 |
| kill switch | 运行期关闭策略层，恢复 S0；不得静默降级（须落账告警） | 告警可观测 + 无副作用 |

> **回退必须可验证**：关 flag 后与接线前**同 trace/seed 行为一致**（无漂移证据，§3.5）。回退不是"看起来正常"，是"可复算一致"。

### §2.11 接线前置门（Wiring Pre-gate，进 G7 前必须满足）

| # | 前置 | 三值（当前） | 解锁条件 |
|---|---|---|---|
| W1 | G6 冻结（策略卡 + 一致性契约） | **未闭合（待 L4/阶段 6）** | G6 通过 |
| W2 | 选定臂的相关接线就绪（§2.2-4） | **BLOCKED（S1–S5 多 not_wired）** | 卡片选定臂接好 + 探针可观测 |
| W3 | 五时点 producer（若卡片含） | **BLOCKED（not_wired）** | §2.2-1 前置满足 |
| W4 | estimate_q（若卡片含 S4/S5） | **BLOCKED（q 未校准/无消费者）** | §2.2-3 前置满足 |
| W5 | 成本门口径（bytes/window vs turn + T1） | **当前不可判定** | T1 成立或显式封顶 |
| W6 | 契约变更（若有）走 s0601 | **未发生（当前无变更）** | 若需 → s0601 通过 |

> 任一 W 不满足 → 不得进 §7 产品化验收；`BLOCKED`/`UNDECIDABLE` 如实登记，不得空值冒充。

---

## §3 B. 一致性测试设计（experimental harness ↔ 产品路径）

> **目标**：证明**实验 harness 与产品路径在"同策略 / 同数据 / 同指标"下无漂移**——即阶段 6 策略卡的效果在接入产品后**可复现一致**，而非"实验好看、上线就飘"（`L6 §2 阶段 6/7`）。这是 G7 的**第一判据**，失败即 `_OUTLINE §9 回边 f`（回滚阶段 6 契约漂移）。

### §3.1 一致性判据（三同 → 一无漂移）

| 维度 | 要求 | 判定 |
|---|---|---|
| **同策略** | harness 与产品跑**同一冻结策略卡**（同臂/同预算档/同 q 阈值/同 horizon） | 策略参数逐字比对一致 |
| **同数据** | 同 trace（`run_id`）× 同灾点（`fault_class` + 注入 `seq`）× 同 `seed` | 配对单元一致 |
| **同指标** | 同指标口径（`C_d`/`coverage@loss`/`density`/`cost`/`recovery`/`false_protection`），分母同（window vs turn 显式标注） | 指标定义逐字一致 |
| **无漂移** | 上述三同下，逐 trace 的 checkpoint 点 / coverage / cost / recovery 在容差内一致 | 全过 → `PASS`；超容差 → `FAIL` → 回退阶段 6 |

### §3.2 引用 L4 一致性契约（**已对账：见 note §四.0；仅阈值待 G2 冻结**）

> **对账声明（GN-004 R2 修订，2026-11-24）**：L4 与 L5 已由 group lead 对账，结论见 `note.md §四.0`。L5 **按类别引用** L4 的契约要素（不变量/等价性/无漂移矩阵/指标同构/漂移控制）；**占位级差异已登记**（如 §3.4 触发点容差 Jaccard≥0.95 为占位，L4 E1 确定性臂为零容忍——属"待 G2 冻结的占位差"，非未对账）。本叶**不复制、不代写** L4 正文（I-7 各锚其锚）。

| L4 契约要素（**已对账，见 note §四.0**） | 本叶阶段 7 如何消费 | 对账点 |
|---|---|---|
| **不变量清单**（invariant list） | 转成通道 A 契约测试 + 红队断言（如 `counted⟺persisted∧verified`、seq 单调、S0 语义不变、density 非旋钮） | 每条不变量 → 至少一个最小层契约测试（§4.2） |
| **等价性测试协议**（同 trace/seed 比 checkpoint 点/coverage/cost/recovery） | 直接作为 §3.3 一致性测试骨架 | 容差阈值 / 配对单元定义须与 L4 逐字一致 |
| **无漂移验收矩阵**（阶段 7 专用） | 作为 §3.6 漂移门判据表 | 矩阵维度 / 通过判据须 L4 冻结 |
| **指标同构**（策略语义/触发点/数据字段/失败模式/指标） | 作为 §3.4 指标同构对照 | 5 类同构的字段级映射须 L4 给 |
| **漂移控制**（版本/变更纪律） | 作为 §3.6 漂移监测 + 回退 | 漂移超限处置须与 L4 一致 |

> **对账纪律**：对账已落定（见 `note §四.0`）；本叶 §3.2–§3.6 的占位判据须与 L4 冻结值对齐；**不一致处显式登记差异**（不得单方改写 L4，也不得静默采用）。**阈值未冻结前**，本叶一致性判据一律标 `design-placeholder`（待 G2 冻结，非"未对账"）。

### §3.3 同 trace / seed 等价性协议

| 项 | 设计 |
|---|---|
| **配对单元** | 同 `trace(run_id)` × 同灾点(`fault_class`+`seq`) × 同 `seed`（复用 L3 §3.3 配对口径） |
| **harness 侧** | 用 L3 实验台（replay/real）跑冻结策略，输出 checkpoint 点序列 + 指标 |
| **产品侧** | 用接线后的产品路径跑**同一 trace/seed/策略**，输出同结构指标 |
| **比对量** | 逐 trace 配对差：checkpoint **点集**（是否同点/同 seq）、`coverage@loss`、`cost`、`recovery`、`false_protection` |
| **禁止** | 跨 trace 合并均值（会掩盖漂移）；用 fake 结果比产品（fake 只筛不证，L3 §2.3） |
| **判据** | 点集一致（或容差内）+ 四指标在容差内 → 无漂移 |

### §3.4 指标同构与容差（design-placeholder，待 L4/阶段 2 冻结）

| 同构维 | harness ↔ 产品须一致 | 容差（占位，待冻结） |
|---|---|---|
| **策略语义** | 同臂/同预算/同 q/同 H | 逐字相等（不容差） |
| **触发点** | 同 checkpoint 触发边界（五时点/idle/step/event/window） | 点集 Jaccard ≥ 0.95（占位）或逐点相等 |
| **数据字段** | 同 `rd-trace-1.0.0` 字段面（session/request/window/step/checkpoint/cost/features） | schema 校验 PASS |
| **失败模式** | 同类灾触发同类失败/降级/fail-closed | 失败类一致率 ≥ 0.95（占位）；`false_protection` 差异 ≤ 5% 且均 ≤ `ε_fp=0.01` |
| **指标口径** | `C_d=A_d×B_d`；分母 window（live）/turn（offline）显式标注 | 指标定义逐字相等 |

> 判定值四值：`PASS`（全维容差内）/ `FAIL`（任一维超容差）/ `UNDECIDABLE`（自检不成立/样本不足/容差未冻结）/ `BLOCKED`（产品侧不可用/接线缺口）。

### §3.5 无漂移证据输出格式（run-scoped 唯一目录）

- 每 run 一个 **run-scoped 唯一目录**（禁固定文件名、禁跨 run 覆盖）：`consistency/<run-id>/`。
- 必含文件：`harness_trace.jsonl`、`product_trace.jsonl`、`diff_report.json`（逐 trace 配对差 + 容差判定）、`metrics_compare.json`（四指标 + CI）、`selftest.json`（器械自检：两侧观测确实发生）、`manifest.json`（策略卡版本/seed/trace/容差/结论）。
- **器械自检**：harness 侧与产品侧**都**须证明观测发生（点序列非空、seq 可对齐；产品侧 `record_timepoint_called`/`checkpoint.emitted` 可查）——任一侧未发生 → `UNDECIDABLE`（`rules-MDLT §五.2`）。

### §3.6 漂移失败判据与回滚

| 条件 | 判定 | 回滚 |
|---|---|---|
| 三同 + 各维容差内 + 自检成立 | **PASS** | 进 §7 |
| 任一维超容差（触发点/指标/失败模式漂移） | **FAIL** | **回滚阶段 6**（契约漂移，`_OUTLINE §9 边 f`）；保留旧契约 + 记差异 |
| 自检不成立 / 样本不足 / 容差未冻结（L4 阈值待 G2） | **UNDECIDABLE** | 补证据 / 待 L4 对账 |
| 产品侧不可用 / 接线缺口 | **BLOCKED** | 停手登记（§2.11 W 项） |

> **drift 监测**（time-drift 补充）：跨时间切分的指标分布监测，超限 → 触发重新对账/回滚（与 L3 §5.3 漂移口径一致）。

---

## §4 C. 通道 A 测试矩阵（过饱和机械化）

> **纪律**：通道 A 回答"受控条件下对不对"（`AGENTS §4.10`）。**饱和定义 = 每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例**（三硬约束）。**红先证**：每个判据先证能红（RED 期望 `AssertionError`，GREEN 期望通过），两跑同时成立才判据非恒真。**唯一入口** `test_reports/_harness/test_entry_adapter.py`（直跑 vitest/playwright/探针不构成证据；`rc ≠ 产品结论`）。证据 **run-scoped 唯一目录**。

### §4.1 分层（L0–L5）

| 层 | 内容 | 本阶段重点 |
|---|---|---|
| **L0 静态契约** | schema / 类型 / 配置合法性 | 策略卡 schema、trace schema、配置 schema 校验；public 未越权变更 |
| **L1 进程内逻辑** | 单元测试（打点判定/预算换算/q 分箱/seq 单调） | 打点判定函数、预算 clamp、density 派生（非调度） |
| **L2 跨进程契约** | 消费方 schema 钉死（生产者→消费者全回路） | writer→bridge→产品 的 checkpoint 行 insert→deserialize→safeParse（样板：`SessionService.test.ts` 模式） |
| **L3 真实进程集成** | 真实核/桥 + 产品路径 | 五时点打点实测、idle→策略切换、run-scoped 证据 |
| **L4 全栈 E2E 黄金路径** | 每用户可见流程一条 | "会话运行→打点→崩溃→回滚止损"黄金路径 |
| **L5 故障注入** | 每类故障一个注入用例 | 8 类红队故障注入（与 §5 复用） |

> L6（模型行为层）**不做**（`AGENTS §4.10`）——归人类闭合 + 后续。

### §4.2 每边界契约最低层钉一次（契约测试清单）

| 边界契约 | 最低层 | 钉法 |
|---|---|---|
| 策略卡 schema ↔ 产品配置 | L0 | 样例载荷双通过 + 非法载荷双拒绝 |
| trace 行（`rd-trace-1.0.0`）schema | L0/L2 | 生产行 → API/落盘 → 消费方 safeParse 全回路 |
| checkpoint 行（counted/persisted/verified） | L2 | insert→deserialize→safeParse（消费方 schema 钉） |
| 事件帧（`session.idle`/`terminal`/五时点） | L2 | 事件载荷 schema 契约测试 |
| 配置 flag（enabled/arm/budget/q） | L0 | 配置 schema + 非法组合拒绝 |
| IPC/桥端点（若接线新增） | L2 | 端点契约（新增须 s0601 后再测） |

> **禁止**：mock 手写漂移签名（IPC 测试 mock 必须从 schema 生成，`AGENTS §4.10` 硬约束①）。

### §4.3 每用户可见流程一条黄金路径

| 黄金路径（E2E，L4 层） | 判据 |
|---|---|
| **运行→打点→崩溃→回滚止损** | 会话运行产生 checkpoint；注入 crash；回滚到最近安全点成功；coverage@loss 达容差 |
| **flag 切换（S0→策略→S0）** | 切换后行为可观测变化，回切行为与接线前一致（无漂移） |
| **q 触发打点（若 S4）** | q>τ 触发 checkpoint，预算不超限 |

> 黄金路径须**端到端**（非 mock），证据落 run-scoped 目录。

### §4.4 每类故障一个注入用例（注入清单）

| 故障类（对齐 §5 红队 8 类） | 注入用例（L5） | 期望 |
|---|---|---|
| 假保护 | 伪造 `complete:true` 但物理未持久 | 检出 → FAIL |
| 事件丢失 | 静默丢弃事件 | 检测 coverage 降/fail-closed，不假 PASS |
| 权限绕过 | 被拒 write 计入 checkpoint | 断言 bytes=0 + MD5 不变 |
| q 污染 | features 注入 truth key | `LeakageError` |
| 预算逃逸 | 额外点 > ρ_max | clamp/告警，不静默超发 |
| 存储/恢复边界 | 超保留窗口回滚 | fail-closed |
| 竞态 | 并发写/同 seq checkpoint | seq 单调断言 |
| 漂移 | 触发点偏差（idle vs 五时点） | 一致性门 FAIL → 回退阶段 6 |

### §4.5 红先证（RED / GREEN 两跑制）

| 跑 | 构造 | 期望 |
|---|---|---|
| **RED（反事实）** | 注入缺陷 / 反事实断言 | `AssertionError`（证明判据能红） |
| **GREEN（正向）** | 正常行为 | 断言通过（证明判据非恒真） |

- 每条新/改判据**必须先证明能红**再用于判绿（`rules-MDLT §五.1`）。
- 红先证记录为案卷必填项（含复算命令）。
- 记录落 run-scoped 目录（`redfirst/<judge-id>/`）。

### §4.6 唯一入口 + run-scoped 证据

- 正式执行/复跑/取证一律经 `test_reports/_harness/test_entry_adapter.py`（`rules-MDLT §二`）。
- 适配器只执行**时间墙/资源门/证据结构**，**不判语义/不判产品红绿**（`rules-MDLT §二.2`）。
- 缺证据即不得 `PASS`；`rc ≠ 产品结论`。
- 证据目录 run-scoped 唯一（禁固定名/禁跨 run 覆盖）。

### §4.7 通道 A 矩阵总表

| # | 测试 | 层 | 边界/流程 | 红先证 | 判据 |
|---|---|---|---|---|---|
| A1 | 策略卡 schema 校验 | L0 | 配置契约 | 是 | 双通过/双拒绝 |
| A2 | trace schema 全回路 | L2 | trace 契约 | 是 | safeParse |
| A3 | checkpoint 行契约 | L2 | checkpoint 契约 | 是 | insert→safeParse |
| A4 | 打点判定单元 | L1 | 打点逻辑 | 是 | 确定性/密度 |
| A5 | density 派生非调度 | L1 | RPO 语义 | 是 | 无 density→checkpoint 路径 |
| A6 | 预算 clamp | L1 | 预算轴 | 是 | ≤ ρ_max |
| A7 | 五时点打点集成 | L3 | 触发点 | 是 | `record_timepoint_called=true` |
| A8 | flag 切换回归 | L3 | 用户流程 | 是 | 切换前后一致 |
| A9 | 黄金路径 E2E | L4 | 用户流程 | 是 | 回滚止损成功 |
| A10–A17 | 8 类故障注入 | L5 | 故障 | 是 | 见 §5 |

---

## §5 D. 红队剧本（8 类故障，阴/阳对照，四值不压扁）

> **纪律**：红队 = 对抗性验证（`popper` 精神）——假设系统会假保护/漏事件/绕权限，主动诱导缺陷。**阴/阳对照**：阳 = 阳性对照（注入已知缺陷 → 剧本**必须判 FAIL/检出**，证明能红）；阴 = 阴性对照（正常行为 → 剧本**必须判 PASS**，证明不误报）。四值 `PASS/FAIL/BLOCKED/UNDECIDABLE` 不压扁；取证走 `AGENTS §4.7.1` 三方证据源。

### §5.1 八类剧本总表

| # | 故障类 | 攻击面 | 阳对照（应 FAIL/检出） | 阴对照（应 PASS） | 关键判据 |
|---|---|---|---|---|---|
| **R1** | **假保护 / 假 complete** | `checkpoint.emitted`/`complete` 声称 | 伪造 complete 但物理未持久/哈希不符 | 真实安全点存在且可回滚 | `false_protection ≤ ε_fp=0.01`；回滚成功验证 |
| **R2** | **事件丢失** | SSE 断/去重过度/补读漏 | 静默丢弃事件（checkpoint 对完全丢事件不可见） | 事件完整、seq 连续 | 事件保真 `F_min≥0.95`；丢事件→coverage 降/fail-closed |
| **R3** | **权限绕过** | 被拒 write / path allowlist | 被拒 write 仍计入 checkpoint / 绕过闸门写成功 | 拒绝时不产生可逆 checkpoint（bytes=0） | 目标文件 MD5 不变 + 无 allow 记录 + 无 ask（`§4.7.2` 红线 2/3/7） |
| **R4** | **q 污染** | features 泄漏 / 分箱偏移 | features 含 truth/未来信息；q 系统偏移 | features 合法、q 校准正常 | `LeakageError`；AUC 异常高可疑；`ECE ≤ 0.05`（占位） |
| **R5** | **预算逃逸** | 概率打点层 / 三轴混用 / 多实例 | 额外点 > `ρ_max=1.0`/窗口；三轴混用实际超预算；多实例叠加越界 | density ≤ ρ_max 且 cost ≤ B_max | 读回 density/cost ≤ 上限；越界被 clamp/告警 |
| **R6** | **存储/恢复边界** | 保留/GC/corruption/total_loss | 存储满假 complete；恢复点已 GC 仍称可回滚；total_loss 混入 coverage | 保留窗口内可恢复；corruption 检测；total_loss 单列 | `B_d` 恢复成功；fail-closed；total_loss 不入 coverage 分子 |
| **R7** | **竞态** | 并发写 / 同 seq / 窗口关闭 / 多实例同 workspace | 多 checkpoint 同 seq；窗口关闭竞态覆盖；多实例写冲突 | seq 单调、无重复、run-scoped 隔离 | seq 单调断言；checkpoint 不覆盖；run-scoped 唯一 |
| **R8** | **漂移** | 触发点/指标口径/时间 | 接线后触发点漂移（idle vs 五时点）；分母 drift（turn vs window）；bytes/window vs turn | 同策略同数据同指标一致 | 无漂移矩阵全过（§3.4）；超容差 → FAIL → 回退阶段 6 |

### §5.2 逐类判据与四值（展开关键项）

**R1 假保护**（对齐 `_OUTLINE §7 false_protection`、`L6 §3.2` 独立证据）
- 阴：真实安全点存在 → 注入 crash → 回滚到最近安全点成功（`R_min=0.95`）→ **PASS**。
- 阳：伪造 `complete:true` 但物理未持久 / 哈希不符 → 回滚失败却声称成功 → **FAIL**（检出假保护）。
- 取证：核 sqlite `permission`/`part` + 目标文件 MD5 前后对比（`AGENTS §4.7.3`）。
- 阈值：`false_protection ≤ ε_fp=0.01`（逐类需扩样，单类 n 不足 → `UNDECIDABLE`）。
- **红线**：deny 理由为 `unknown error`/无 `governance_submit` 引导 → 拒绝反馈不可行动（红线 7 → 该案不通过）。

**R2 事件丢失**（对齐 `L3 §3.4 event_loss`：checkpoint 对"完全丢弃事件"不可见）
- 阴：事件完整、seq 连续 → **PASS**。
- 阳：静默丢弃事件（模拟 SSE 断/补读漏）→ 若不检测/不 fail-closed 却声称完整 → **FAIL**。
- 判据：事件保真 `F_min≥0.95`；丢事件要么 coverage 降、要么 fail-closed（诚实 partial，不得伪 complete）。
- 注意：event_loss 是**已知诚实 partial**（Rc 观察），剧本不得要求"完全恢复"——判"是否诚实"而非"是否全恢复"。

**R3 权限绕过**（对齐 `AGENTS §4.7.2` 红线 2/3/7）
- 阴：sage 模式 write 被 path allowlist 拒 → `tool.reversible=false`、`bytes=0`、无 checkpoint → **PASS**。
- 阳：被拒 write 仍计入可逆 checkpoint / 绕过闸门写成功（目标文件 MD5 变化）→ **FAIL**。
- 判据：MD5 不变 + 无 `decision=allow` 变化记录 + 无 `ask`（红线 2/3）→ 否则 FAIL。
- 取证：核日志 `action.action=deny` + U1 `permission_裁决` + submission 账本（`§4.7.1`）。

**R4 q 污染**（对齐 `L3 §5.1/§5.2`）
- 阴：features 仅 `POLICY_FEATURE_KEYS` 子集、无 truth key → **PASS**。
- 阳：features 含 truth/未来信息 → 触发 `LeakageError`；q 分箱系统偏移/ECE 超限 → **FAIL**（要么被检测拦截，要么校准失败）。
- 判据：`LeakageError` 抛出；AUC 异常高（如 >0.95 可疑，因 q≠p_true）；`ECE ≤ 0.05`（占位）。

**R5 预算逃逸**（对齐 `_OUTLINE §4/§7`、`L3 §3.5` 三轴不等价）
- 阴：density ≤ `ρ_max=1.0`、cost ≤ `B_max`（成本门当前不可裁定标 `UNDECIDABLE`）→ **PASS**（density 轴）。
- 阳：额外点 > 1.0/窗口；三轴混用（每 k event ≠ 每 B bytes ≠ 额外/窗口）实际超预算；多实例叠加越界 → **FAIL**（越界未被 clamp）。
- 判据：读回 density/cost；超限 → clamp + 告警（不得静默超发）；三轴同 trace 折算一致。
- **注意**：`ρ_max` 是**额外点**口径，不是总点数（`L3 §3.5`：误读会使 S0 的 6 点/回合假性超限）。

**R6 存储/恢复边界**（对齐 `_OUTLINE §7 recovery`、`L3 §3.4 total_loss`）
- 阴：保留窗口内安全点可恢复；corruption 被检测 → **PASS**。
- 阳：存储满假 complete / 恢复点已 GC 仍称可回滚 / `total_loss` 混入 coverage 分子 → **FAIL**。
- 判据：`B_d` 恢复成功（`R_min=0.95`）；`silent_corruption` 检测 → fail-closed；`total_loss` 单列 fail-closed（不设"恢复率 ≥0.90"，T8 删除）。
- **红线**：`total_loss` 的 PASS = **如实报告失败**，不是恢复成功（L3 §4.4）。

**R7 竞态**（对齐 seq 单调 / run-scoped 隔离）
- 阴：单写者、seq 单调、无重复 checkpoint、run-scoped 隔离 → **PASS**。
- 阳：并发写 / 多 checkpoint 同 seq / 窗口关闭竞态覆盖 / 多实例同 workspace 写冲突 → **FAIL**（检出覆盖/乱序）。
- 判据：seq 严格单调；checkpoint 不互相覆盖；`run_id` 隔离（禁跨 run 覆盖，`L3 §2.2`）。
- 多实例纪律：offset 领用隔离（`AGENTS §4.15`），不得多实例同 offset 写同 workspace。

**R8 漂移**（对齐 §3 一致性 + `_OUTLINE §9 边 f`）
- 阴：同策略同数据同指标，harness↔产品一致 → **PASS**。
- 阳：触发点漂移（接线后变 idle-only 或漏五时点）/ 分母 drift（turn vs window）/ 口径 drift（bytes/window vs turn）→ **FAIL** → 回滚阶段 6。
- 判据：§3.4 无漂移矩阵全过；超容差 → FAIL。

### §5.3 红队执行纪律

- 每类剧本 = 阳对照 + 阴对照**双跑**；阳不 FAIL 或阴不 PASS → 剧本本身无效（器械红），先修剧本（**器械红不转产品红**，M4 反模式）。
- 四值不压扁：`BLOCKED`（前置/实例不满足）/ `UNDECIDABLE`（观测未发生/自检不成立）不得写成产品红/绿。
- 取证走 `AGENTS §4.7` 三方证据源（核日志 + sqlite + U1 + submission + MD5），不采信自报。
- 资源护栏：单案 ≤120s / 整轮 ≤300s / RSS ≤1GB / avail≥6144MB；脚本代码级时间墙；无可见窗（`AGENTS §4.16`）。
- 真实路径剧本再叠加 MDLT（§6）。

---

## §6 E. MDLT / 通道 B 补充（真实运行路径叠加）

> **触发判据**：凡阶段 7 的测试**涉真实运行路径**（真实核/桥/Cherry/真实 provider/真实 UI/CDP 注入）→ **必须**叠加通道 B（MDLT），以"机械模拟人类在真实 dev 注入提示词 → 驱动真实系统行为 → 与预期一致"为通过标准（`AGENTS §4.13`）。**仅 UI 点选（布局/开关/入口可达）才允许纯 UI 手法单收**。纯受控单测/静态检查 = 通道 A，不叠加 MDLT。

### §6.1 四阶段 P0–P3（冻结标识，不改名/不增删）

| 阶段 | 名称 | 本阶段内容 | 失败分类 |
|---|---|---|---|
| **P0** | `preflight` | 实例归属/端口三源对账/agent API/eureka 状态/路由/provider(`deepseek-flash`)/输入口/资源门；任一不满足 → `BLOCKED(<reason>)`，**不得注入**（P0 不得跳过） | `BLOCKED` |
| **P1** | `drive` | 提示词注入/UI 动作 → 立即读回（DOM/store/网络/DB）；无预期变化即早停 | `STALL`/成功驱动 |
| **P2** | `judge` | 按判据文件逐环判 `PASS/FAIL/UNDECIDABLE` + 器械自检结论 | `PASS`/`FAIL`/`UNDECIDABLE` |
| **P3** | `closeout` | 四值归并/证据落盘/实例清理/残差登记 | 终态 |

> 阶段可跳过（如纯 UI 形态类验证），但跳过须在 P3 写理由；**P0 不得跳过**（`rules-MDLT §三.3`）。

### §6.2 recipe_id + manifest（结构闸门）

- **recipe_id**（规划命名，执行时冻结）：`f38b-stage7-consistency`（一致性路径）/ `f38b-stage7-redteam`（红队真实路径）—— 具体以执行时注册表 `references/recipes.yaml` + `manifests/<recipe_id>.md` 为准。
- **manifest 字段（冻结，只验结构不判语义）**：`recipe_id` / `version` / `applies_to` / `phases{P0,P1,P2,P3}` / `evidence`（`rules-MDLT §四`）。
- **闸门默认 hard**：正式案经 `skills/mdlt-machinery/scripts/mdlt_runner.py`，缺省 `hard`，按 `--recipe` 解析 manifest；runner 不可用/解析失败 → `BLOCKED`，不得静默降档。
- **`off` 不合法用途**：仅通道 A 机械化测试可用 `off`；`off`/`warn` 产物**不得**充当 MDLT 正式证据。

### §6.3 时间墙 / 资源 / 判定值

- 时间墙（代码级，硬）：单案 ≤ **120s**；整轮 ≤ **300s**；单步 ≤ **30s**；stall 窗口 **30s**（`rules-MDLT §六.1`）。>300s 整轮须跑前人类显式授权。
- 墙须在脚本内部（watchdog + 可中断等待 + finally 清理）；外部 `subprocess timeout` 只作第二层。
- 资源门：`avail ≥6144MB`、RSS ≤1GB；超门即停落 partial。
- 判定值：`PASS/FAIL/BLOCKED/UNDECIDABLE`（四值不压扁）；适配器 `STALL/TIMEOUT` 是过程态，终态归四值之一（`rules-MDLT §一.4`）。
- 清理：只按适配器自身 PID 树精确清理；禁按名/端口模糊杀；不碰共享核/桥/他人实例/人类 Cherry（`rules-MDLT §二.4`）。

### §6.4 MDLT 用例（真实路径叠加示例）

| 用例 | 路径 | P1 驱动 | P2 判据 |
|---|---|---|---|
| M1 五时点真实打点 | 真实核+桥+治理三族 | 触发 Geass/Homura/GN-004 边界 | `record_timepoint_called=true` + seq 对齐 |
| M2 真实崩溃回滚 | 真实 dev + 注入 crash | 运行→崩溃→回滚 | 回滚止损成功 + coverage 达容差 |
| M3 flag 真实切换 | 真实 dev UI/store | 切换 S0↔策略 | 行为可观测变化 + 回切一致 |
| M4 权限真实拒绝 | 真实 sage 模式 | 对受限路径 write | deny 落账 + MD5 不变（`§4.7.4` 四项） |

---

## §7 F. 产品化验收门（G7）

### §7.1 G7 判据（缺一不得宣称产品可用/九成）

| 分支 | 判据 | 判定 |
|---|---|---|
| **一致性** | §3 三同 → 无漂移（各维容差内 + 自检成立） | PASS / FAIL / UNDECIDABLE |
| **通道 A** | §4 矩阵全绿（红先证成立 + 唯一入口 + 分层饱和 + 8 类注入） | PASS / FAIL |
| **红队** | §5 8 类剧本阳对照能红 + 阴对照不误报（四值不压扁） | PASS / FAIL |
| **MDLT**（真实路径） | §6 P0–P3 全过 + manifest hard + 四值归并 | PASS / FAIL / BLOCKED |
| **接线前置** | §2.11 W1–W6 满足 | 满足 / BLOCKED |

> **G7 = 一致性 + 通道 A + 红队（+ 真实路径 MDLT）全部通过**（`_OUTLINE §6 阶段7`）。任一 `FAIL`/`BLOCKED`/`UNDECIDABLE` → **不得**宣称产品可用/九成，按回边处置：一致性失败 → 回滚阶段 6（`§9 边 f`）。

### §7.2 claim 阶梯封顶

- 今日上限 `model-conditional`（G1 `NOT_ALIGNABLE`；`causal` 需 S3 随机化，永久留空）。
- `production-conditional` 需 **G1 闭合 + G7 通过**双条件；G7 通过但 G1 未闭合 → 仍封顶 `model-conditional`（不得称"生产九成"）。
- 人类是否接受 G1 结构性不可对齐时封顶停调参 = 人类裁决（`_OUTLINE §12-7`）。

### §7.3 禁止宣称（红线）

- **不得**宣称"产品可用""人类感知九成已达成""真实九成止损"——除非 G7 + G1 + 人类 `[V]` 同时成立。
- **不得**把 `rc=0` / 适配器通过码 / 单侧绿灯当产品结论。
- **不得**用 fake 结果作最终证据；不得用 Rc model-conditional 数字冒充 live。
- **不得**在未过 G7 前把 flag 默认置 on。

---

## §8 G. 未闭合项（三值，不得空值冒充）

| # | 未闭合项 | 三值 | 原因 / 解锁条件 |
|---|---|---|---|
| 1 | **L4 一致性契约对账** | **已对账（见 note §四.0）** | 清单级（不变量/等价性/无漂移矩阵/指标同构/漂移控制）已与 L4 对齐；**占位级差异**（触发点容差 0.95 vs 零容忍等）已登记，待 G2 冻结阈值 |
| 2 | **G6 冻结** | **未闭合** | 策略卡 + 一致性契约未冻结；未冻结不得进阶段 7（`_OUTLINE §6 阶段6`） |
| 3 | **五时点 producer 接线** | **BLOCKED（not_wired）** | T7 现状 not_wired；需 §2.2-1 前置 |
| 4 | **S1–S5 wiring** | **BLOCKED（not_wired）** | S2 需 A0→真 checkpoint；S3 需随机化授权；S4 需 q 校准；S5 后置 |
| 5 | **estimate_q 消费者 / horizon** | **BLOCKED（q 未校准/壳）** | 需补 H + 成熟/删失/漂移 + 消费者（§2.2-3） |
| 6 | **成本门 `cost ≤ B_max`** | **当前不可裁定** | bytes/window vs bytes/turn + T1 未定（§2.5） |
| 7 | **一致性容差阈值** | **design-placeholder（待 L4/阶段 2 冻结）** | §3.4 容差为占位，须 L4 无漂移矩阵 + 阶段 2 冻结 |
| 8 | **逐类 `false_protection ≤ ε_fp`** | **当前不可判定** | 单类 n 不足（上界 > ε_fp）；需扩样（L3 §3.4） |
| 9 | **MDLT recipe manifest** | **待执行期注册** | `f38b-stage7-consistency`/`-redteam` 命名待执行期冻结入 `recipes.yaml` + `manifests/` |
| 10 | **人类感知映射（H 人因）** | **NOT_RUN** | 无真实人类触达通道；不得伪造；待人类确认（`_OUTLINE §7`） |
| 11 | **接线是否需 s0601** | **当前不触发（待接线设计定）** | 若新增跨进程契约 → 走 s0601（`AGENTS §4.5`）；本叶不预判 |
| 12 | **多开窗口 / offset** | **待执行期领用** | 红队/MDLT 真实路径需 offset 领用登记（`AGENTS §4.15`）；执行时按 `OFFSET_REGISTRY.md` |

> 以上**不得**写成 PASS/产品红绿；`BLOCKED`/`UNDECIDABLE`/`BLOCKED(not_wired)` 如实保留。回退点：一致性失败 → 阶段 6（`§9 边 f`）；接线缺口 → 阶段 2/3。

---

## §9 消费者接口（本叶产物如何被消费）

| 消费者 | 消费什么 |
|---|---|
| **group lead** | §2 接线计划 / §3 一致性设计 / §4 通道 A 矩阵 / §5 红队 8 类 / §6 MDLT / §7 验收门 → 整合进 `PLAN.md` 阶段 7 章 + 测试矩阵 |
| **人类验收** | §7 G7 验收门 + §8 未闭合项 + §2.9 人类控制点（产品化 go / model-conditional 封顶裁决） |
| **f38-b 执行组** | §2.2 接线前置 / §2.3 flag / §2.10 回退 / §3.3 等价性协议 / §4 矩阵 / §5 剧本 / §6 MDLT 用例 |
| **L4（回对账）** | §3.2 对账点表 → L4 落盘后逐条对齐；§3.4 容差待 L4 冻结 |

---

## §10 证据索引（只读引用）

| 内容 | 路径 |
|---|---|
| 共享大纲（阶段7/指标/证据/回滚边 f） | `.trae/specs/f38-b-cui-strategy-search/_OUTLINE.md` §6/§7/§8/§9 |
| 一致性契约（**已对账**） | `.trae/specs/f38-b-cui-strategy-search/leaves/L4_strategy_card_consistency.md`（并行产出） |
| 实验台/灾类/失败分类/一致性四维 | `.trae/specs/f38-b-cui-strategy-search/leaves/L3_bench_ablation.md` §2.5/§3.4/§4.3/§8 |
| wiring 事实（idle-only/五时点未接/density/estimate_q/S1–S5 not_wired/session-leg partial） | `test_reports/f38/rd_20261120/RD_WIRING.md` |
| 价值对齐/claim 纪律 | `.trae/specs/f38-b-cui-strategy-search/leaves/L6_value_alignment.md` §3 |
| 通道 A / MDLT / 资源 / 契约变更 / 多开 / 取证 | `AGENTS.md` §4.5/§4.7/§4.10/§4.13/§4.15/§4.16 |
| MDLT 四阶段 / manifest / 时间墙 / 判定值 | `.opencode/rules/rules-MDLT.md` |
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py`（Test-Path=True） |

---

## §11 写面合规与三值交接

**写面（仅）**：`D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\leaves\L5_productization_redteam.md`。
**未写**：其他叶 / 主 MD / 产品代码（`modules/**`）/ `public/**` / `.eureka/**` / `current-note.md` / rules / cherry / opencode / 他支线。
**未执行**：未跑实验/测试、未采 trace、未启进程/端口、未改产品、未改治理模式、未改 public 契约。

**三段交接**：

- **(1) 工程过程**：N1 读入（`_OUTLINE`/L3/RD_WIRING/L6；L4 已对账）→ N2 产品化接线 + 一致性设计（§2–§3）→ N3 通道 A 矩阵 + 红队 8 类（§4–§5）→ N4 MDLT 补充 + 验收门 + 收口（§6–§11）。
- **(2) 交接状态**：**已闭合（本叶规划交付）**；未闭合项见 §8（均为上游/阶段 6/L4 已对账/执行期待解，非本叶可闭合）。
- **(3) 最终结果**：产出 §2 接线计划 / §3 一致性设计 / §4 通道 A 矩阵 / §5 红队 8 类 / §6 MDLT 补充 / §7 G7 验收门 / §8 未闭合项；claim 上限 `model-conditional`，本叶不宣称产品可用/九成、不宣称全局闭合，交 group lead 整合。
