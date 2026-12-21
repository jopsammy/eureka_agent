# eureka-prokaryon 主策略官指令（v0）

> **身份**：主策略官（只规划/分析/判定，不执行）。执行由隔壁主负责 agent 承接。
> **状态**：对齐完成（Q1–Q3 已裁决）；正式进入 spec 锻造。
> **下游**：`.eureka/specs/eureka-prokaryon/` 四锚 + `note.md`（由 group lead 锻造；执行者另接）。

---

## 0. 一句话

新开 **F 级支线 `eureka-prokaryon`**：以 opencode 为蓝本/兼容接口，构筑 **clean-room 新核**（实践上 fork + 重命名 + 双原核核心重构）；先以 **F34 消费面**做最小实验场，证明**核侧四指标**超越 opencode 原型，再全量构筑 + 接线；顺序：**冻结 F34 → eureka prokaryon → 解冻 → U1+U2+U4 → R11 → F34 收口**。

---

## 1. 已裁决（Q1–Q3）

| # | 裁决 |
|---|---|
| **Q1 实验判据** | **核侧四指标 A/B**：A_main（stop 确证）、100 会话吞吐/队列深度、每会话内存、崩溃隔离/恢复。**B_render 不入核实验**（renderer 后续 U1+U2+U4）。 |
| **Q2 opencode 关系** | **本质 clean-room 新核 + opencode 兼容接口；实践 = fork + 重命名 + 双原核核心重构**。非核心、与意图无关的部分可复用/搬运/参考；以我们的意图为先；不走极端；**实践第一**。 |
| **Q3 支线范围** | **Kernel 支线 + 后续阶段**：F34 冻结 → kernel 构筑+接线 → 解冻 → U1+U2+U4 → R11 → F34 收口。 |

**旧裁决**：D3/U5/U6/U8/D4 子口径在新核 spec 中按新架构重定义，不再单独裁决（视为已被新架构消解；若 spec 中发现确需重开的，按 X4 重开条件登记）。

**命名约定（防 U1/U3 撞名）**：
- `R-U1 / R-U2 / R-U4` = **R11 renderer 候选**（多车道 / 提交帧预算 / 跨会话合拍）；旧文 `U1+U2+U4` 一律指此。
- `M1 / M3` = **Eukaryon 模块1 / 模块3**（治理事件日志 / 控制面闸门）；不得再写 `U1/U3` 指模块。
- `.anchors` = 治理锚点库；与 renderer 候选无关。

---

## 2. 硬事实（不可违背）

1. **F34 的 `B_render=170ms` 是 renderer React 提交，不是核**；核实验只证核侧四指标。
2. 双平面单独：A_main −20～40ms，B_render ≈0，p50 约 320–345；叠加 **U1+U2+U4** 才有 250–300（p95 结构性 >300）。
3. **0.9GB/subagent 是独立进程脚印**；核 private ≈0.1273MB/session；100 in-process ≈7–246MB；**process-per-agent 不可行**。
4. **最大永久税 = 两本账/双轨**：`SessionV1` + `session.next` + Eukaryon 治理账本（`.anchors` + 模块1 事件日志 + 模块3 控制面闸门）；**先定权威层级**，否则双平面会把两本账变成四本账。

---

## 3. 双原核架构草图（spec 的定形面基线）

| 面 | 职责 | 不做什么 |
|---|---|---|
| **执行面（Prokaryon / 技术核）** | session-affine；调模型→用工具→回注；发事实；租约内执行 | 不写裁决、不写终态、不做闭合 |
| **真相热面** | append-only 单写日志；per-session seq；event_id 去重；fencing；ack；outbox | 不做重对账/闭合/GN-004 |
| **真相冷面（Eukaryon 对账/裁决）** | 异步消费日志：对账/闭合/锚点/GN-004/K2C/审计；可并行、可重放 | 不阻塞执行路径 |
| **读模型** | message/tree/archive/search/blackbox/renderer；只读、可重建 | 不作为权威 |

**契约**：`seq / event_id / causation_id / correlation_id / fencing_token / schema_version / durable`；至少一次 + 幂等消费；可重放；背压；outbox；effect token；lease/fencing；读己之写（`as_of_seq`）。

**保留 opencode 契约**：session/message/part schema、tool API/permission、Context Epoch、admit/promote、外部 API 签名；产品面**不出现 opencode 名词**（改名映射 + 兼容测试）。

---

## 4. 最小实验场（popper-sword 六步）

- **基线**：opencode 原型（或直接用 opencode）。
- **处理**：eureka prokaryon 最小核。
- **消费面**：F34 最小消费面（A_main/stop 确证 + 事件面）。
- **四指标**：A_main、100 会话吞吐/队列深度、每会话内存、崩溃隔离/恢复。
- **方法**：同消费面/同负载；**先红后绿**；独立基线；可复算；禁止用推断冒充实测。
- **不在核实验内**：B_render（留给 U1+U2+U4）。

**实验场成功判据（建议，spec 可细化）**：四指标中至少 A_main 与 100 会话吞吐显著优于基线，且内存/隔离不劣化；否则判 eureka prokaryon 未达成，重开架构。

---

## 5. 中层语义层（group lead 自建）

- **Group lead**（子代理承载）：持组级契约、拓扑、口径、收口；不自己干子组正文。
- **子组**：架构/契约、实验场/基准、执行面、真相面、读模型/接线、兼容/改名、F34 映射、renderer U1+U2+U4（后续）、R11 集成。
- **组级产物**：四锚 + note + 实验报告 + R11 输入包。

---

## 6. 锻造流程（显式调用）

- **X4-kongming-spec-forge**：定形→刺探→归类→点级矩阵→冲突图→委派树→调度→四锚落盘→GN-004。
- **popper-sword**：实验场六步（观测面/基线/触发/红/绿/回归）；证据与红归因锚。
- **lelouch（G0）**：group lead 角色、拓扑复核、净收益、自检。
- **写边界**：`.eureka/specs/eureka-prokaryon/`（四锚+note）；不写产品代码/`public/`/核；写门阻塞 ⇒ 闸门包升级，不得绕过；可先在 `.trae/specs/eureka-prokaryon/` 落开发侧草案回退。

---

## 7. 交付

1. `.eureka/specs/eureka-prokaryon/{spec.md,topology.md,tasks.md,checklist.md,note.md}`。
2. 实验场设计（popper 六步）+ 四指标验收 + 红先证。
3. F34 冻结/解冻 + U1+U2+U4 + R11 集成。
4. 永久账单 + 权威层级（V1/session.next/Eureka）+ 禁区。

---

## 8. 非目标

- 本轮不做实现；不做 B_render 核实验；不做 >1000；不做 Canvas/GPU（>500 后）；不做 process-per-agent。
- 不把"核剥离"当 300ms 必然解药；B_render 由 R-U1+R-U2+R-U4 解。

---

## 9. 锻造结果（group lead 已交）

- **Group lead**：`ses_e3cb1fcd9ffezMrXaxjGXLwtSW`（general，中层语义层/主线程）。
- **四锚草案**（`.eureka/specs/eureka-prokaryon/`）：`spec.md`（174 行）、`topology.md`（239 行）、`tasks.md`（108 行）、`checklist.md`（166 行）、`note.md`（98 行）。
- **子任务台账（真实 task_id）**：
  - R-A `ses_e3cafa8cfffeFWo2sjZkUY4S0b`（F34/R10/R11 事实）
  - R-B `ses_e3caf997affe3vTBgApFcRRiBh`（opencode 核源码）
  - R-C `ses_e3caf888affeph962KpLxmcuQM`（消费面 + 权威层级）
  - R-D `ses_e3caf7b6affeopJeHOV5Gm4vXt`（理论 Prokaryon/Eukaryon）
  - P0 = 主线程（group lead）；P1–P15 待执行期回填。
- **实验场**（popper 六步）已设计：基线 opencode / 处理 eureka prokaryon；四指标；**B_render 排除**；红先证；`[UNMEASURED]` 不冒充。
- **关键口径校正**：`B_render p50=231.4`；`170.4` 是 `store→commit` 段。

### 待 [V]（R11/执行前）
- **V1 权威层级**：`SessionV1` / `session.next` / Eukaryon 账本（候选 A：维度分权威）。
- **V2 契约/改名**：opencode 兼容接口 + 改名映射 + 外部 API。
- **V3 四指标验收口径**：A_main / 100 吞吐/队列 / 每会话内存 / 崩溃隔离恢复。
- **V4 F34 解冻**：kernel 构筑+接线+四指标通过后解冻。
- **V5 renderer 范围**：`R-U1/R-U2/R-U4`（R11 renderer 候选），非模块1/2/4。
- **V6 交付**：四锚 + note + 实验报告 + R11 输入。

### 未闭合 / 当前不可判定
- 四指标零基线（100 会话/队列/内存/隔离）`[UNMEASURED]`。
- OF-1（`.anchors/U1/U3` 指称）已按命名约定消解为 `M1/M3`。
- OF-2（新核落点）未闭合，待 V1。
- F34 未全闭合；`R-U1/R-U2/R-U4` 范围待 V5；双路径收敛 / SQLite 单写者 / 改名外部 API 未闭合。

---

## 10. GN-004 T1 审查结果（阻断）

- **审查器**：`ses_e3c9a0ab2ffeSr27wbdbUA4Xz3`（GN-004）。
- **结论**：**阻断**（5 HARD；**不可提呈人类**）。
- **HARD**：
  1. **H-1 模块13 所有权冲突 → 已裁**：既有 `modules/模块13_Homura-s-gun锚点契约/` 与 `工程目录拓扑.md:72` 登记模块13=f37 **不动**。人类裁决：新核 = **`modules/模块i_EurekaProkaryon`**（`i` = **虚数 i**，表示**独立族/正交轴**，**不是顺延 16，也不是占位符**）。四锚须统一此名；新增工作包更新 `工程目录拓扑.md` 登记（含 `模块i` 独立族例外说明）与模块级 AGENTS 生成时机，**P4 前闭合**。
  2. **H-2 V3 零基线不可执行**：`tasks.md` 说 P1 先跑零基线；`topology.md` 说 P1 无装置、P3 只设计；`checklist.md` 证据落点错位；缺“谁跑、用什么装置、证据落哪”的实跑点与独立闭合判据。
  3. **H-3 MIS-1 错误**：`topology.md:178` 把 P1 与其严格后继 P4/P5/P7 放进同一独立集；`:188` 自述依赖却判“无严格依赖 ✓”；“结构宽 5”不可复算。
  4. **H-4 推断冒充已验证**：`topology.md:362` 把“100 in-process 7–246MB”（`wp4:277` 估）与“process-per-agent 128.1–254.8GB”（`[推断]`）列入“已验证”；J11 以推断作架构裁决未标推断。
  5. **H-5 缺 F701 变更档**：`.trae/documents/` 与 `.eureka/documents/` 均无 F701 条目；`checklist` 对照物清单未列“变更记录”；PR-06 红。
- **SOFT**：14 项（禁区计数 10/11/12 不一致；FC↔节点映射余/漏；[V] 半闸门无记录；`A_main` renderer/核侧双义；跨支线协同锚点缺；台账 `subagent_type` 取值；写权表；引用行号漂移等）。
- **动作**：先人类裁 **H-1 模块号**；再 group lead 修 **H-1..H-5 + SOFT**；**完整重审**（不得只审修正点）；**无 HARD 才提呈**。

## 11. GN-004 T1 全量重审（第二轮）结果

- **结论**：**警示放行**（无 HARD；13 SOFT；可提呈人类）。
- **H-1..H-5 已关闭**；PR-03/PR-06 双绿（红先证两跑）。
- **待人类裁**：
  - **S-12**：V1/V3 半闸门追溯口径——接受“先裁后审”并追认本轮审查为半闸门，或重走 [V] 双闸门。
  - **S-13**：P16 工程目录拓扑登记 **owner 具名**（未具名则 P4 永久阻塞）。
  - **H-5**：接受 `spec §十五 + topology §十四` 为等价变更留痕面，或要求 rules-6 标准变更档。
- **执行者必修（不阻断提呈）**：S-1 FC19 载体四文件收敛；S-2 禁区补“自裁 [V]”子句；S-6 `VB-0..VB-15`→`VB-0..VB-17`；S-8 FC20 MD5 对象写死为 `modules/模块13_Homura-s-gun锚点契约/**` + 计数 5/6；S-11 note 降级声明更新。
- **仍未闭合**：P17 基线 `[UNMEASURED]`；F34 未全闭合；`session.next` 事实源接线（P9）；Homura 固定待 [V]。
