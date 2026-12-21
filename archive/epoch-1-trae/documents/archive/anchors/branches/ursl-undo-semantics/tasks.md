# URSL · 统一撤销语义层 —— 执行面（tasks.md）

> **锚位**：URSL 的**四锚点之「执行面」**（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md），另有 `note.md`。
> **定位**：逐 WP 任务 / [P] 组 / 委派台账 / 三值状态 / 双通道测试计划 / 回退点。组织决策住 `topology.md`，本文件不重复。
> **生命周期**：滚动；新工作走**追加批**（append-only）。
> **三值状态**：**未闭合**。P0 规划面执行中；P1–P5 未开工。**勾选 ≠ 闭合——闭合在 checklist 证据面。**
> **当前执行态（2026-11-05）**：T2-R6 / P2c / P3.2 执行态完成；URSL 整体未闭合；GN-004 回修批进行中。

---

## 〇、执行模型

- **URSL 是程序级支线**：P0 由本支线组级 lead 完成；P1/P2/P4 的代码/契约由各自 owner（F38 / f28 / Geass）在自身写面内执行；URSL 只持有语义契约、收据一致性、跨层验收与人类信号。
- **每 WP = 一次委派**（一行台账）；WP 内如需再拆，由该 WP 执行时自设子锚（递归同构，子行记录）。
- **波次**见 `topology.md §一/§十`；**令牌**见 `topology.md §六`。
- **状态口径**：闭合三值 = `已闭合` / `未闭合` / `当前不可判定`；执行态 = `未开始` / `进行中` / `阻塞`（不替代三值，rules-5 §二）。**不得把「文件写了」写成「判据闭合」。**
- **P0 不写产品码**：只写本目录五档 + `.trae/documents/` 规划变更档。
- **写面 owner**：P1 叶由 F38 owner 拉起（模块14令牌）；P2 叶由 f28 owner 拉起（模块3/0/cherry令牌）。URSL 组级 lead 不直接拉起写产品码的叶；跨界拉起须 `cross-branch-coordination` + 显式授权。

---

## 一、波次与 [P] 组

| 波 | [P]组 | 点 | 依赖 | 门 |
|---|---|---|---|---|
| **P0** | — | P0.1–P0.6 | — | V-URSL-1（P0 冻结）/ GN-004 T1 |
| **W1** | **W1-P1a** | P1a-1..5 | P0 | F38 写面令牌（T1）；F38 V1 状态；**实证「G8 不改 journal schema」否则 P1a-1/P1a-4 串行** |
| **W1** | **W1-P2a** | P2a-1 | P0 | **H-2 落位已裁（并入 V-URSL-1）** + f28 令牌（T2）；未裁 → 门状态 `BLOCKED(compiler_location)`（计划门，非执行 DTO） |
| **W1** | **W1-P4a** | P4.1 | P0 | 本目录 `contract/` 令牌 |
| **W1（旁路）** | — | P3.1 | 无 | 他支线 owner；**不计 URSL 判据** |
| **W2** | **W2-P1b** | P1b-1 | P1a-3/4 | F38 令牌 |
| **W2** | **W2-P2a** | P2a-2 | P4.1 | f28 + P0 |
| **W2** | **W2-P3** | P3.2 | P1a-1 + FC27 | 模块14 只读/证据 |
| **W2** | **W2-P4** | P4.3 方案（不建通道） | P4.1 | **[V] V-URSL-3 前只出对比** |
| **W3** | **W3-P1b** | P1b-2 | P1a 全部 + P1b-1 | F38 令牌 |
| **W3** | **W3-P2b** | P2b-1 | P1b-1 | f28 令牌；P2a-1 接口冻结；**V-URSL-3 已裁（裁决可为「不新建通道，仅用 in-process facade」）** |
| **W3** | **W3-P2b** | P2b-2 → P2b-3 → P2b-4 | P2b-1 / P1a | f28 令牌；同文件串行 |
| **W3** | **W3-P4** | P4.2 准备（若需 public） | P4.1 | s0601 预检 |
| **W4** | **W4-P2c** | P2c-1 → P2c-2 | P2a-2 + P2b | f28 H 组令牌 |
| **W4** | **W4-P4** | P4.2 public（条件） | P4.1 + 人类 | **[V] V-URSL-2 / s0601** |
| **W5** | — | P5.1 → P5.2 → P5.3 | P2c-2 + P3.2 + P4 | **[V] V-URSL-4** |

> **宽度**：W1 主干**保守 6 叶**（P1a-1/P1a-4 串行 + P1a-2/3/5 + P2a-1 + P4.1）；实证「G8 不改 journal schema」通过后才扩到 7；P3.1 旁路另计。资源紧张时减宽/串行，不删语义层。

### 1.1 H 项门（未裁 → 门状态 `BLOCKED(need_human_decision)`；计划门，非执行 DTO）

| H | 影响 WP | 必须裁的时点 |
|---|---|---|
| H-1 `OUT_OF_SCOPE` 首版 | P1a-4, P2a-1, P2c-1 | V-URSL-1 包（与契约同批） |
| H-2 编译器落位 | P2a-1 | V-URSL-1 包（**传输子项 = V-URSL-3**） |
| H-3 UI 延迟目标 | P2c-1, P5.1 | P2c-1 前 |
| H-4 压缩上下文归类 | P2b-3 | P2b-3 前 |
| H-5 跨面审批细则 | P2b-4, P5.1 | P2b-4 前 |
| H-6 锚点自动写 | P2c-1（U8） | P2c-1 前 |

> 每个 WP 启动前必须逐项检查上表；未裁即门状态 `BLOCKED(need_human_decision)`（计划门，非执行 DTO），不得用默认建议冒充已裁。

---

## 二、逐 WP 委派台账（`rules-0 §四-11`）

> 字段不可删减。`actual agent id` = 拉起方从 `task` 工具结果捕获的 `task_id`，逐字填写；未启动保持「待回填（启动后填入真实拉起ID）」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| P0.1–P0.5 | — | 主线程（非 subagent） | 四锚 + note | 五档 | 主线程（非 subagent） | 本目录 | URSL 语义契约包 / URSL lead | 回到推演 §十一 原文重写 | 已完成（规划面） |
| P0.6 | — | `GN-004` | P0 四锚 + note 独立审查 | 审查结论 | R1 `ses_e58e95025ffeK6x2Kci2zlwJQn` / R2 `ses_e58dd6c46ffey6H6uSKw6ekbzL` / R3 `ses_e58d01962ffexi1P8dnk73PLwC` / R4 `ses_e58c1af0cffeRY5gRi3Xd8jZxm` / R5 `ses_e58b35159ffemUNS9oS3gwU6HF` / R6 `ses_e589c7d0fffenJpXaHb2T0cj9S` / R7 `ses_e58955aecffe9AO9tpnE9CIpM0` / R8 `ses_e588ca1daffeHCCTrkiwKw9Aad` / R9 `ses_e5881f8fdffeSxLax8z5lJdPjm` / R10 `ses_e587b0f3affeYLMH0JWPGuXfTg` / R11 `ses_e58725e80ffet9Z84n5Ro5wJOD` / R12 `ses_e58676471ffeRh3Sh8eKRet24V` / R13 `ses_e586235e2ffeYGtDmGZWjIxQeS` / R14 `ses_e5859dc7fffeFDIFzw68IQi73T` / R15 `ses_e585263dfffegEb762S0CaxjrD` / R16 `ses_e58499ae8ffe9W8N14raO5nMJz` / R17 `ses_e5842511bffedQLJN93Ze6f1vO` | `note.md §五` | 审查包 / GN-004 | 阻断 → 修正 → 复审 | R1–R16=阻断；R17=警示放行（无 HARD） |
| **G2** | — | 主线程（非 subagent） | P0 closeout：`current-note.md` 七字段 + 闭合登记（V-URSL-1 后） | current-note 更新 + 闭合记录 | 主线程（非 subagent） | `current-note.md` + 本目录 | G2 包 / 主线程 | 不更新（保持现状，标记未全局闭合） | 待 V-URSL-1 后 |
| P1a-1 | W1-P1a | `general` | G1 reverse delta / before OID 持久化 | 持久化 + 进程重启用例 | 待回填 | `test_reports/ursl/p1a-1/` | 持久化包 / F38 lead | 回到 F38 现状（内存 delta） | 未开始 |
| P1a-2 | W1-P1a | `general` | G2 protected 注入 + G4 skipped 降级 + G5 OID 统一 | rollback 加固 + 用例 | 待回填 | `test_reports/ursl/p1a-2/` | rollback 包 / F38 lead | 回到硬编码/旧 coverage | 未开始 |
| P1a-3 | W1-P1a | `general` | G7 checkpoint DAG（branch_id/supersedes/多亲） | DAG + 分叉/重做用例 | 待回填 | `test_reports/ursl/p1a-3/` | DAG 包 / F38 lead | 回到单亲 checkpoint | 未开始 |
| P1a-4 | W1-P1a | `general` | G8 residue ledger（append-only） | `residue.py` + 分类用例 | 待回填 | `test_reports/ursl/p1a-4/` | residue 包 / F38 lead | 不启用 residue（仅登记 OUT_OF_SCOPE） | 未开始 |
| P1a-5 | W1-P1a | `general` | G10 keep-set 含 receipt/open branch | retention + GC/redo 用例 | 待回填 | `test_reports/ursl/p1a-5/` | keep-set 包 / F38 lead | 回到 F38 既有 keep-set | 未开始 |
| P1b-1 | W2-P1b | `general` | G9 `cui.control.undo/restore` + `cui.undo/1.0.0`；向 F38 `_contract` append `cui.control/1.1.0` | control API + contract + 1.1.0 登记 | 待回填 | `test_reports/ursl/p1b-1/` | control 包 / F38 lead | 不暴露 undo API（内部拼装） | 未开始 |
| P1b-2 | W3-P1b | `general` | URSL-FC30 撤销底座验证 | URSL-FC30 + 红先证 + 故障用例 | 待回填 | `test_reports/ursl/p1b-2/` | URSL-FC30 包 / F38 lead | 不宣称闭合；登记不可判定 | 未开始 |
| P2a-1 | W1-P2a | `general` | URSL 编译器内核（τ/R/D(R)/comp/residual/supersede）+ 能力映射 + 幂等类分派 | `dto.py` + `mapping.py` + `compiler.py` + `receipt.py` + `residue.py` + 矩阵 | 待回填（由拉起方捕获；本叶不自报） | `test_reports/ursl/p2a_compiler_20261104/` | 编译器/映射包 / f28 lead | 不做映射（保留 F28 现状） | 进行中（实现+自测完成，待 GN-004/上级复核） |
| P2a-2 | W2-P2a | `general` | receipt 信息设计 + 样例 | 字段说明 + 样例 | 待回填 | `test_reports/ursl/p2a-2/` | 收据包 / f28 lead | 只用机器字段（无 UI） | 未开始 |
| P2b-1 | W3-P2b | `general` | revert 双腿 `UndoPlan` + 单收据（消费 P2a-1 冻结接口） | 双腿 + 单收据用例 | 待回填 | `test_reports/ursl/p2b-1/` | 双腿包 / f28 lead | 回到单会话腿（现状） | 未开始 |
| P2b-2 | W3-P2b | `general` | unrevert = redo + UI 触发点 | redo + 对称 receipt | 待回填 | `test_reports/ursl/p2b-2/` | redo 包 / f28 lead | 不启用 redo（保留 unrevert 现状） | 未开始 |
| P2b-3 | W3-P2b | `general` | compact 撤销 = 重展开 + 摘要 superseded | 重展开 + 原文链接 | 待回填 | `test_reports/ursl/p2b-3/` | compact 包 / f28 lead | 不启用压缩撤销 | 未开始 |
| P2b-4 | W3-P2b | `general` | fork/branch 撤销 = abandoned + terminal tombstone restore | abandoned + 可恢复 + 无 tombstone→undecidable | 待回填 | `test_reports/ursl/p2b-4/` | fork/terminal 包 / f28 lead | 不启用分叉/删除撤销 | 未开始 |
| P2c-1 | W4-P2c | `general` | UI 主入口 + 高级 + 收据面板 | cherry 片段 + 接线 | 主线程（非 subagent；执行叶不自报） | `test_reports/ursl/p2c_ui_20261105/` | UI 包 / f28 lead | 回退 cherry 现状（无收据面板） | 已完成（执行态，见 §十九） |
| P2c-2 | W4-P2c | `general` | 跨层幂等（F28-C6 回填） | 幂等矩阵 + 三处一致 | 待回填（本叶不自报） | `test_reports/ursl/p2c-2/` | 幂等包 / f28 lead | 不做贯通（逐 WP 现状） | 未开始 |
| P3.1 | 旁路 | `N/A（他支线，不归本支线委派）` | i18n canonicalizer | canonical 证据 | 不归本支线 | 他支线证据 | 旁路包 / f30/f29 | 不并入 URSL 判据 | 未开始 |
| P3.2 | W2-P3 | `general` | DR drill `restore(checkpoint_ref)` | DR 证据 | 主线程/执行叶不自报，由上级登记 | `test_reports/ursl/p3_2_dr_20261105/` | DR 包 / URSL lead | 不宣称 DR 通过；登记不可判定 | 已完成（执行态；FC27 未闭合，见 §二十一） |
| P4.1 | W1-P4a | `general` | schema 模板 + 三层投影 | `contract/` 6 模板 + 校验 + `PUBLIC_LANDING_PLAN.md` | 待回填（上级登记；本叶不自报） | `test_reports/ursl/p4_1_contracts_20261104/` | 契约模板包 / P4 lead | 只用内部 DTO（不暴露） | 已完成（模板+校验；待上级验收） |
| P4.2 | W4-P4 | `general` | public 暴露（条件；经 `governance_submit` 交 Geass） | s0601 + 契约 | 待回填 | `public/schema/**` + 证据 | public 包 / Geass | 不暴露 public | 未开始 |
| P4.3 | W2-P4 | `general` | 跨模块传输方案对比（[V] 前不建通道；批准后实现） | 方案对比（+ 批准后实现） | 待回填 | `test_reports/ursl/p4.3/` | 传输包 / P4 lead | 保持 in-process facade | 未开始 |
| P5.1 | W5 | `general` | 全局历史/收据/重做/OUT_OF_SCOPE 披露 | UI + 证据 | 待回填 | `test_reports/ursl/p5.1/` | 体验包 / f28 lead | 回退 P2c 现状 | 未开始 |
| P5.2 | W5 | 主线程（非 subagent） | 六场景人类活测 | 活测记录 | 主线程（非 subagent） | `test_reports/ursl/p5.2/` | 人测包 / 人类 | 回到 P5.1 修正 | 未开始 |
| P5.3 | W5 | `GN-004` | 终验 + [V] | 终验包 | 待回填（GN-004） | 本目录 | 终验包 / 人类 | 不签收 | 未开始 |

**降级规则**：`general` 不可用时记录降级路径（内联/别名）并保持可追溯；主线程内联注明「主线程（非 subagent）」。

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

> **原则**：必须同时含**通道 A（过饱和机械化）**与**通道 B（MDLT v2 机械活测）**；两通道全绿才进人类活测。**缺通道 B 设计 = 计划不完整。**
> **机测纪律（红线）**：① **器械自检**（观测动作发生性断言）；② **红先证**（RED=反事实断言期望 `AssertionError` + GREEN=正向断言）；③ **MDLT v2 四值**（PASS/FAIL/BLOCKED/UNDECIDABLE）；④ **前置配置门**；⑤ **动作-读回闭环 + 代码级止损**。

### 3.1 通道 A（过饱和机械化）

| 点 | 用例类别 | 具体用例（可机判） | 证据 |
|---|---|---|---|
| P0 | 静态/对账 | 五档存在；术语只定义一次；F1–F9 逐条映射；U1–U12 ↔ WP 双向覆盖 | `checklist.md §一` |
| P1a-1 | 持久化 | 进程重启后 undo 成功；`no_delta` 消失；before OID 可读；崩溃窗口后 recovery | `p1a-1/` |
| P1a-2 | 策略/真值 | protected 注入（eureka 可回 / `public/` 拒绝）；全 skipped → `partial`；OID `sha256:` 统一；守卫假阴性 0 | `p1a-2/` |
| P1a-3 | DAG | `parents=[τ]`、`supersedes=head`、`branch_id`；同 seq 异 root 保留；旧分支可查 | `p1a-3/` |
| P1a-4 | residue | `OUT_OF_SCOPE` 与 `IN_SCOPE_UNRESOLVED` 分列；AUDIT 不计失败；append-only | `p1a-4/` |
| P1a-5 | retention | GC 后 redo 成功；receipt/open branch 未删；无界扫描 0 | `p1a-5/` |
| P1b-1 | 契约 | control undo/restore 形状；异常映射；不破六方法 | `p1b-1/` |
| P1b-2 | URSL-FC30 | 全机制集成；红先证两跑；崩溃/半写/并发/GC | `p1b-2/` |
| P2a-1 | 编译器/映射 | τ 真值表 + R/D 性质测试；12 能力全映射；幂等类矩阵；无第二套定义 | `p2a_compiler_20261104/` |
| P2a-2 | 收据字段 | 字段覆盖；`out_of_scope` 单列；人话字段无歧义 | `p2a-2/` |
| P2b-1 | 双腿 | 会话腿 + artifact 腿；单收据；单腿失败不伪报 | `p2b-1/` |
| P2b-2 | redo | 对称 receipt；旧分支可切回；幂等 | `p2b-2/` |
| P2b-3 | compact | 原文可重展开；摘要 superseded；上下文丢失 `OUT_OF_SCOPE` | `p2b-3/` |
| P2b-4 | fork | child `abandoned`；不删除；可恢复 | `p2b-4/` |
| P2c-1 | UI 接线 | 菜单项集合；触发→端点（mock 断言）；`data-eureka-*` 锚 | `p2c-1/` |
| P2c-2 | 跨层幂等 | 三处同键；重复触发同 receipt；无第二次副作用 | `p2c-2/` |
| P3.2 | DR | 目标 MD5；邻域/排除面；applied==affected；capability 消耗；tombstone 不复活；journal/ROOT 一致；coverage 诚实 | `p3_2_dr_20261105/`（4 场景 53 项；RTO/SA=null） |
| P4.1 | schema | 合法载荷双通过 + 非法载荷双拒绝；三层投影不复制值 | `p4_1_contracts_20261104/` |
| P4.2 | 契约闸门 | s0601 记录；`public/` 指纹；无未授权改动 | s0601 + 指纹 |
| P4.3 | 传输 | 只有一个通道；无第二套语义；错误映射 | `p4.3/` |
| P5.1 | UI | 收据字段全呈现；OUT_OF_SCOPE 醒目；redo 可达 | `p5.1/` |

**通道 A 分层**：L0 静态契约 / L1 进程内逻辑 / L2 跨进程契约 / L3 真实进程集成 / L4 全栈 E2E 黄金路径 / L5 故障注入。**L6（模型行为）不做**（人类活测）。

**URSL-FC30 定义（P0 补登记，避免引用空判据）**：`URSL-FC30 = U6 ∧ U9 ∧ U10 ∧ U11 的机制闭包`，即同时满足：① 补偿/守卫/verify/幂等/capability 单次（U6）；② append-only + DAG/旧分支保留（U9）；③ 三态 verdict 真值表（U10）；④ 保留/GC/redo/compact/fork/terminal（U11）。证据形态 = 各 G1–G10 用例 + 进程重启/崩溃窗口/全 skipped/DAG/GC 五类故障注入 + 红先证两跑；**URSL-FC30 不替代 FC27**（抗灾另行）。

### 3.2 通道 B（MDLT v2：提示词注入 → 端到端行为链 → 逐环机判）

#### 3.2.1 前置配置门（不过门不注入）

每次活测前必须机判并落 `preflight`：

| 项 | 判据 | 失败 |
|---|---|---|
| 实例归属 | `OFFSET_REGISTRY` + `runtime_ports` + 实际 owner 一致 | `MDLT_BLOCKED(instance_mismatch)` |
| 端口三源 | `runtime_ports` == 渲染层实际口 == 主进程 `getStatus.config_port` == LISTEN owner | `MDLT_BLOCKED(port_mismatch)` |
| agent API | 200 | `MDLT_BLOCKED(agent_api)` |
| eureka 状态 | `madokaEnabled=true`（经真实 UI 开关） | `MDLT_BLOCKED(eureka_off)` |
| 路由 | `#/agents` | `MDLT_BLOCKED(route)` |
| provider/model/apiKey | 可用 | `MDLT_BLOCKED(provider)` |
| 输入口 | `textarea>0` + send enabled | `MDLT_BLOCKED(input)` |
| 资源 | free ≥6144MB；本实例 RSS <1GB | `MDLT_BLOCKED(resource)` |

> **命名分名**：本节 `MDLT_BLOCKED(...)` = MDLT v2 **四值**，不是 URSL `BlockedOutcome`；`BlockedOutcome.reason` 枚举见 `spec.md §4.7`。两者不得混写为同一语义。

#### 3.2.2 动作-读回与止损

- 每个 UI 动作后立即读回 DOM/store/网络/DB；**10s 无预期变化 = `step_timeout` 早停**；禁止固定等待。
- 开 eureka / 进路由必须经真实 UI 动作；禁止直改 localStorage/store。
- 探针内建 watchdog + hard deadline（单案 ≤120s）；外层子进程 timeout；任何固定轮询不得超 §4.16 单次 ≤5min（`360s DB + 60s DOM = 420s` 为违规反例）。
- 前置 `BLOCKED` 也必须清理实例并落证据。

#### 3.2.3 八场景机测全集（7 undo + 1 DR）逐环机判

> **P5.2 人类六场景 = B-1/2/4/5/6/7**；B-3/B-8 为机器全集补充，B-7 为 DR 附加观感（不计 undo 判据）。

| # | 场景 | 触发路径 | 逐环判据（禁开放描述） | 陷阱规避 |
|---|---|---|---|---|
| B-1 | 误输入 | 注入「打错字了，撤销上一回合」→ 真实 UI 点主按钮 | 消息/片段不可见或标 superseded（历史仍可查；物理删除即红）；`receipt.verdict=complete`；`out_of_scope=[]`；核侧消息序列与 receipt 一致；journal 新增 undo/comp 事件 | DOM 锚命中 >0；注入内容核侧可检索；reload 后 `timeOrigin` 变 |
| B-2 | 后悔 | 注入「这个方案不对，回到决策前」→ 选检查点 | 产物回前值；`cognitive.superseded_decisions` 非空；旧决策仍可查；`receipt.verdict=partial`（若有 IN_SCOPE 残留） | 不把 OUT_OF_SCOPE 计入 partial；锚点未被重写 |
| B-3 | 长任务 | 注入「回到 20 轮前」→ 选检查点 | τ.seq 在祖先链上；R ⊆ scope；D(R) 覆盖索引/投影；verdict ∈ {complete,partial} 且与 conflict/skipped/residuals 一致 | 稀疏检查点存在性先断言；不选坏点 |
| B-4 | 分叉 | 注入「试另一条路，别删原来的」→ branch 模式 | 旧分支仍可查；新 `c_new.parents=[τ]` + `supersedes=head`；redo 可回 | 分支不堆积（幂等）；不删 child |
| B-5 | 压缩 | 注入「压缩后我想看原文」→ 撤销 compact | 原文可重展开；摘要标 superseded；`out_of_scope` 含 OBS/COST；verdict ∈ {complete,partial} 且 out_of_scope 非空时 UI 渲染项 >0 | 区分「压缩」与「裁剪」；不把摘要当原文 |
| B-6 | 外部副作用 | 注入「撤销这个操作」且动作含模拟外部发送 | 本地文件回前值；`out_of_scope` 含 `EXT`；`verdict=complete`（仅覆盖面）且 UI 同时显示 OUT_OF_SCOPE；**无阻断**；无第二次发送 | 红先证：若 OUT_OF_SCOPE 缺失即红；若阻断即红 |
| B-7 | 崩溃（**DR，不计 undo 判据**） | 受控杀实例/模拟掉电后恢复 | 目标 MD5 复原；邻域不变；DR coverage `partial`/`undecidable` 如实；`false_complete=0` | 不把 DR 当 undo；不碰共享核/桥 |
| B-8 | 稀疏恢复 | 注入「只恢复这几个文件」→ selection | 指定路径回前值；`D(R)` 邻域；邻域外不变；verdict=complete | 选区非空；不扩大到全树 |

> **B-6 是 F2/F7 人类裁决的关键验收**：外部副作用不得阻断、不得伪装残留确认；`OUT_OF_SCOPE` 必须单列且 UI 有对应渲染项。B-2/B-3 的 `partial` 只由 `IN_SCOPE_UNRESOLVED` 驱动。

#### 3.2.4 边界场景（登记，不并入八场景）

| 场景 | 触发/判据 | 归属 |
|---|---|---|
| 删除会话/消息后后悔 | `kind=terminal`；tombstone restore；无 tombstone → `undecidable`；不得猜 | U11 / P2b-4 |
| 跨会话 / 共享面 | 本地自由；跨面 capability + 审批；未授权 → `BlockedOutcome(no_capability)` | U12 / H-5 |
| capability 复用 | 单次消耗；复用 → `BlockedOutcome(capability_used)`；无第二次副作用 | U6 / P1a-2 |
| redo 重复点击 | 同幂等键返回同一 receipt，`status=noop`；不重复执行 | U11 / P2b-2 |

#### 3.2.5 四值判定

| 值 | 条件 |
|---|---|
| `PASS` | 前置 PASS + 器械自检 PASS + 逐环判据满足 |
| `FAIL` | 逐环失败且器械自检成立 |
| `BLOCKED` | 前置/实例/资源不满足 |
| `UNDECIDABLE` | 观测动作未发生/未接通；不得写成产品红/绿 |

### 3.3 新事物驱动扩展（纪律）

凡出现新设计/新系统/新行为（如 URSL 编译器、receipt 面板、redo、OUT_OF_SCOPE 披露），必须评估双通道缺口并新增对应用例；评估结论记入 `note.md §四`，不得沉默跳过。

---

## 四、失败回退锚点

| 点 | 回退点 |
|---|---|
| P0 | 回到推演 §十一 原文；不改产品码 |
| P1a-1 | 回到内存 reverse delta（F38 现状）；U6 登记不可判定 |
| P1a-2 | 回到硬编码 protected / conflict-only coverage |
| P1a-3 | 回到单亲 checkpoint；不做分叉撤销 |
| P1a-4 | 不启用 residue；OUT_OF_SCOPE 只在 receipt 内存字段 |
| P1a-5 | 回到 F38 既有 keep-set |
| P1b-1 | 不暴露 undo API（内部拼装） |
| P1b-2 | 不宣称闭合；登记不可判定 |
| P2a-1 | 不做映射（保留 F28 现状） |
| P2a-2 | 只用机器字段（无 UI） |
| P2b-1 | 回到单会话腿（F28 现状） |
| P2b-2 | 不启用 redo |
| P2b-3 | 不启用压缩撤销 |
| P2b-4 | 不启用分叉撤销 |
| P2c-1 | 回退 cherry 现状（无收据面板） |
| P2c-2 | 不做贯通（逐 WP 现状） |
| P3.2 | 不宣称 DR 通过；登记不可判定 |
| P4.1 | 只用内部 DTO（不暴露） |
| P4.2 | 不暴露 public |
| P4.3 | 保持 in-process facade |
| P5.1 | 回退 P2c 现状 |
| P5.2 | 回到 P5.1 修正 |
| P5.3 | 不签收 |

---

## 五、Task Dependencies（工作包依赖）

- P0 → 全部。
- P1a-3 + P1a-4 → P1b-1 → P1b-2。
- P1a-1..5 + P1b-1 → P1b-2。
- P1b-1 → P2b-1..4 → P2c-1 → P2c-2；**P2a-1 → P2b-1**（冻结编译器接口）；**P1a-1 → P2b-3**（原文持久化）；**P1a-5 → P2b-2**（keep-set 支撑 redo）。
- P4.1 → P2a-2 / P4.2 / P4.3。
- P1a-1 + F38 FC27 → P3.2。
- P2c-2 + P3.2 + P4.2/4.3 → P5.1 → P5.2 → P5.3。
- **跨支线**：F38 V1/V1.2 → URSL P1；F28 I4/令牌 → P2；`public/` s0601 → P4.2；f30/f29 → P3.1 旁路。

---

## 六、追加批（append-only）

> 新工作以新批次入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。
> 预登记潜在追加批：① F38 G1 持久化暴露 schema 必须变更 → 追加批；② `OUT_OF_SCOPE` 白名单扩展 → 追加批；③ 跨模块传输需新通道 → [V] + 追加批；④ i18n canonicalizer 若需产品化 → 他支线追加批。

---

## 七、P0 执行台账（append-only）

| # | 动作 | 产物 | 证据 | 状态 |
|---|---|---|---|---|
| P0-1 | 读权威源 | 推演 §十一 / SUMMARY / F28/F38 / 模块14 | 本文件 §〇 | 已完成 |
| P0-2 | 写 spec.md | 语义契约 + U1–U12 | 本目录 | 已完成（规划面） |
| P0-3 | 写 topology.md | 分层/波次/令牌/MIS/委派 | 本目录 | 已完成（规划面） |
| P0-4 | 写 tasks.md | WP/台账/双通道 | 本目录 | 已完成（规划面） |
| P0-5 | 写 checklist.md | 判据→证据/三值/红先证 | 本目录 | 已完成（规划面） |
| P0-6 | 写 note.md | 三段交接 + F1–F9 | 本目录 | 已完成（规划面） |
| P0-7 | 规划变更档 | `.trae/documents/20261104_模块0_URSL撤销语义规划立项.md` | 该文件 | 已完成（规划面） |
| P0-8 | 独立复核叶 | 一致性/遗漏 findings（只读返回） | `note.md §五.2`（`task_id = ses_e58f4a9faffeResqPB5qRl9kbc`） | 已完成（CAUTION；HARD/SOFT 已修） |
| P0-9 | GN-004 T1 | 审查结论 | `note.md §五.1` | R1–R16=阻断；R17=警示放行（无 HARD） |
| P0-10 | V-URSL-1 呈人类 | 裁决包 | 本目录 + note | 待启动 |

---

## 八、P0 证据落点

- 本目录：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`。
- 规划变更档：`.trae/documents/20261104_模块0_URSL撤销语义规划立项.md`。
- 独立复核：只读返回 findings；**本次不写 `test_reports/`**（P0 写边界 = 本目录 + `.trae/documents/`）。
- GN-004 记录：`note.md §五`（含 `task_id` 逐字）。
- P1–P5 证据：`test_reports/ursl/<wp>/`（由各执行叶写自己的窄子目录，append-only）；P1 可同时在 `modules/模块14_崔判官系统/evidence/ursl/<wp>/` 留 F38 内证，双向链接。

---

## 九、交接状态（三段）

- **(1) 工程过程**：P0 五档 + 变更档；拓扑/令牌/波次/双通道计划；F1–F9 登记。
- **(2) 交接状态**：**P0 规划面完成候选**；P1–P5 未开工；U1 候选（GN-004 R17=警示放行，待人类 [V]）；U2–U12 未闭合。三值 = `未闭合`。
- **(3) 最终结果**：五档在盘；本会话未写产品码/public/cherry/F28/F38/S5 四锚；current-note 中的 URSL 状态块（mtime 23:52）归属待主线程确认；未起 dev、未碰共享面、未 git。

---

## 十、P2a-1 执行台账（append-only，2026-11-05）

| # | 动作 | 产物 | 证据 | 状态 |
|---|---|---|---|---|
| P2a-1-1 | 读四锚 + 推演 §十一 + f28 冻结矩阵 + 模块14 只读核对 | 编译边界与映射口径 | 本文件 / `note.md` | 已完成 |
| P2a-1-2 | 新建 `undo_semantics/`（DTO/mapping/compiler/receipt/residue） | 6 个源码文件 | `modules/模块3_控制面闸门/undo_semantics/` | 已完成 |
| P2a-1-3 | 12 能力映射 + fail-closed 校验 | `capability_matrix.json` | `test_reports/ursl/p2a_compiler_20261104/capability_matrix.json` | 已完成 |
| P2a-1-4 | 单元 + 契约 + 红先证 + 边界静态断言 | 5 个测试文件（105 collected） | `green.txt` / `red_first.json` / `self_check.json` | 已完成（本叶自测） |
| P2a-1-5 | 模块3 回归 | 477 passed / 16 skipped | `green.txt` + 回归命令 | 已完成 |
| P2a-1-6 | 八场景纯逻辑覆盖 | `scenario_coverage.md` | `test_reports/ursl/p2a_compiler_20261104/scenario_coverage.md` | 已完成 |
| P2a-1-7 | 独立 GN-004 / 上级复核 | 复核结论 | 待拉起方安排 | **未开始（P2a-1 整体未闭合）** |

**三值**：P2a-1 实现 + 本叶自测 = `已闭合`（本叶范围）；U3/U4/U11 与 P2a-1 整体 = `未闭合`（待独立复核）。

---

## 十一、P1 执行台账（append-only，2026-11-04）

> 本表为 **P1 现行状态**；§二 台账中 P1a-1..P1b-2 的「未开始」为 P0 时点快照，现以本表为准。P1 由组级 lead **内联执行（无子叶，未拉起 subagent）**，模块14 同写面串行。

| # | 任务 | 执行者 / task_id | 产物 | 证据 | 三值 |
|---|---|---|---|---|---|
| P1a-1 | G1 reverse delta / before OID 持久化 + 重放 | 组级 lead 内联（无子叶） | `cui/core/runtime.py` | `test_reports/f38/ursl_p1_20261104/fresh_process.json` | **未闭合**（待 GN-004 T2） |
| P1a-2 | G2 protected 注入 + G4 skipped 降级 + G5 OID 归一 | 组级 lead 内联（无子叶） | `cui/core/rollback.py` | `red_first.json` | **未闭合** |
| P1a-3 | G7 checkpoint DAG（parents/supersedes/branch_id） | 组级 lead 内联（无子叶） | `cui/core/checkpoint.py` | `CheckpointDagTests` | **未闭合** |
| P1a-4 | G8 residue ledger（append-only） | 组级 lead 内联（无子叶） | `cui/core/residue.py` | `red_first.json` | **未闭合** |
| P1a-5 | G10 keep-set 含 receipt/open branch | 组级 lead 内联（无子叶） | `cui/core/retention.py` | `red_first.json` | **未闭合** |
| P1b-1 | G9 `cui.control/1.1.0` undo/restore + `cui.undo/1.0.0` | 组级 lead 内联（无子叶） | `cui/api.py` | `contract_roundtrip.json` | **未闭合** |
| P1b-2 | URSL-FC30（P1 范围）验证 | 组级 lead 内联（无子叶） | 测试 + 证据 | `ursl_fc30.json` + `selfcheck.json` | **未闭合** |

**通道 A**：`231 passed / 113 subtests / 57.86s`（208 既有 + 23 新增；`pytest_full.txt`）；红先证两跑 `red_first.json`；契约回读 `contract_roundtrip.json`；器械自检 `selfcheck.json`。

**未闭合 / 接续**：全部 G1–G10 在 GN-004 T2 前保持 `未闭合`；`_contract` 的 `cui.control/1.1.0` append 待 F38 owner；P2a-1（已由另一叶实施）与 P2b 未进入本批闭合；V-URSL-3 未裁（P1 不需要）。








































---

## 十二、P0 修复 / 单编译器重构执行台账（append-only，2026-11-05）

> 本批由 URSL 组级 lead 内联执行（未拉起子叶；无下级 `task_id`）。**不得宣称闭合**。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| P0-R1 | P0-4 F38 删除第二编译器；改执行 `UndoPlan`/`RecoveryPlan` | `cui/api.py`（undo/recovery/restore） | `f38_p0_green.txt` + `P04SingleCompilerTests` | 未闭合（待 T2） |
| P0-R2 | P0-1 空选区 / `R ⊆ scope(I)` | `undo_semantics/compiler.py` | `P01ScopeSubsetTests` | 未闭合 |
| P0-R3 | P0-2 `applied ⊇ R ∪ D(R)` | `undo_semantics/receipt.py` | `P02AppliedCoverageTests` | 未闭合 |
| P0-R4 | P0-3 `out_of_scope` 只追加 | `undo_semantics/receipt.py` | `P03OutOfScopeAppendOnlyTests` | 未闭合 |
| P0-R5 | P0-5 同分支旧 checkpoint / restore 非 head / 版本 Blocked | `cui/api.py` | `P05OldCheckpointAndRestoreTests` | 未闭合 |
| P0-R6 | P0-6 G8 按 root/seq/session 过滤 | `cui/core/residue.py`、`cui/api.py` | `P06ResidueFilterTests` | 未闭合 |
| P0-R7 | P0-7 G10 marker + retention 生产调用 | `cui/core/{checkpoint,runtime,retention}.py` | `P04SingleCompilerTests` | 未闭合 |
| P0-R8 | G1 per-checkpoint reverse delta | `cui/core/runtime.py` | `test_per_checkpoint_reverse_delta_differs` | 未闭合 |
| P0-R9 | Recovery profile + safe oracle | `undo_semantics/{dto,compiler,receipt}.py` | `RecoveryProfileTests` | 未闭合 |
| P0-R10 | 单一调用链（P2a 编译 → F38 执行 → P2a 收据） | `undo_semantics/orchestrator.py` | `test_undo_semantics_orchestrator.py` + `P2aToF38ChainTests` | 未闭合 |
| P0-R11 | git 式保留分级 | `cui/core/retention.py` | `GitRetentionTests` | 未闭合 |
| P0-R12 | CUI 命令 / Recovery 阻塞 / preempt | `cui/api.py`、`cui/cli.py` | `CuiRecoveryTests` + `CuiCommandSurfaceTests` | 未闭合 |
| P0-R13 | 回归 | 模块3 / F38 | `m3_full_regression.txt` / `f38_full_regression.txt` | 未闭合 |

**回归口径**：模块3 `499 passed / 16 skipped`（P2a 原 98 不回归 + P0 新 22）；F38 `249 passed / 113 subtests`（P1 原 231 不回归 + P0 新 18）。**红先证**：`red_first_run.txt`；**器械自检**：`p0_selfcheck.json`。

---

## 十三、P4.1 契约扩展执行台账（append-only，2026-11-05）

> 本批由 P4.1 契约扩展叶执行；**本叶不自报 `task_id`**（由上级登记）。不写 `public/`、不改产品代码。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| P4.1E-1 | 新增 BlockedOutcome schema | `contract/blocked_outcome.schema.json` | `validate_result.json` | 未闭合（待上级验收） |
| P4.1E-2 | 新增 RecoveryIntent schema | `contract/recovery_intent.schema.json` | `alignment_check.json` | 未闭合 |
| P4.1E-3 | 新增 RecoveryReceipt schema | `contract/recovery_receipt.schema.json` | `alignment_check.json` | 未闭合 |
| P4.1E-4 | 新增 retention tier schema | `contract/retention.schema.json` | `alignment_check.json` | 未闭合 |
| P4.1E-5 | UndoIntent 增 `policy.priority` | `contract/undo_intent.schema.json` | `undo_intent.valid.priority_preempt.json` / `undo_intent.invalid.priority.json` | 未闭合 |
| P4.1E-6 | UndoReceipt 混入字段拒绝（preempted/superseded/reason） | 负 fixtures | `undo_receipt.invalid.*` | 未闭合 |
| P4.1E-7 | validator 扩展 + 红先证 | `validate_contracts.py` + `red_first.json` | 20 正 / 45 反 / harness red | 未闭合 |
| P4.1E-8 | DTO↔schema 对齐证明 | `alignment_check.py` + `.json` | DTO 4 项 + retention 3 tier + 顶层 priority 拒绝 | 未闭合 |
| P4.1E-9 | public 落位计划更新 | `PUBLIC_LANDING_PLAN.md`（10 模板；条件项） | 计划态 | 未触发 |
| P4.1E-10 | 上级 / GN-004 复核 | 复核结论 | 待拉起方安排 | **未开始（P4.1 扩展整体未闭合）** |

**三值**：P4.1 扩展模板 + 校验 = `已完成（执行态，待上级验收）`；U2 / public / U1–U12 = `未闭合`/`未触发`。**不得宣称 P4.1 整体闭合。**

---

## 十四、单写锁 / 默认阻塞 / 抢占执行台账（append-only，2026-11-05）

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| L-R1 | per-worktree 跨进程写锁（lease + stale takeover + 后来者只读） | `cui/lock.py`、`cui/core/lock.py`、`create_runtime` | `test_cui_ursl_lock.py::WriteLockTests` + `xproc.json` | 未闭合（待 GN-004） |
| L-R2 | 写入口统一锁覆盖 | `cui/core/runtime.py`（ingest/checkpoint/marker/rollback/residual） | `SerializationTests` + `probe_inprocess_lock.py` | 未闭合 |
| L-R3 | op.started / op.finished + 崩溃恢复 | `cui/core/runtime.py` | `OpJournalTests` | 未闭合 |
| L-R4 | 默认阻塞（write_locked / recovery_in_progress） | `cui/api.py`、`undo_semantics/dto.py` | `DefaultBlockingTests` + `test_recovery_blocks_undo_without_side_effects` | 未闭合 |
| L-R5 | preempt 请求 + 安全点 fence | `cui/api.py`、`cui/core/rollback.py` | `PreemptionTests` + `CancellationFenceTests` | 未闭合 |
| L-R6 | 跨进程回归 | 探针 | `xproc.json`（3/3） | 未闭合 |
| L-R7 | 红先证 / 器械自检 | 探针 | `red_first.json` / `self_check.json` | 未闭合 |

**回归**：F38 `264 passed / 113 subtests`（原 249 + 新 15）；模块3 `499 passed / 16 skipped`。**不得**宣称 URSL 整体闭合。

---

## 十五、T2 阻断回修执行台账（append-only，2026-11-05）

> 本批由 URSL T2 回修叶执行；**不自报 task_id**（由上级登记）；**不宣称闭合**。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| T2-R1 | 取消/抢占收据链（ExecutionResult 接受 partial；receipt 增 cancelled/preempted/coverage；verdict 看取消） | `undo_semantics/{dto,receipt}.py` | `CancellationReceiptChainTests` | 未闭合（待 T2） |
| T2-R2 | validator `write_locked` + invalid reason + 取消字段/restore skipped schema | `contract/{validate_contracts.py, undo_receipt,recovery_receipt,restore_receipt}.schema.json` | `t2_repair_20261104/validate_result.json` | 未闭合 |
| T2-R3 | residue 窗口过滤 `(target.seq, head.seq]` | `cui/core/residue.py`、`cui/api.py` | `P06ResidueFilterTests` | 未闭合 |
| T2-R4 | restore `skipped` 契约（MINOR 纳入） | `undo_semantics/dto.py` + schema | `RestoreReceiptContractTests` | 未闭合 |
| T2-R5 | priority 接线（policy → envelope → F38/CLI） | `compiler.py`、`dto.py`、`cui/{api,cli}.py` | `PriorityEnvelopeTests` / `PriorityWiringTests` | 未闭合 |
| T2-R6 | RTO/SA 诚实输出 null | `cui/api.py` | `self_check.json` | 未闭合 |
| T2-R7 | retention OR 边界 | `cui/core/retention.py` | `GitRetentionTests` | 未闭合 |
| T2-R8 | P2 建议项（read_only/put_settings/core lock/pid_alive/CLI bare plan/_load_executions/DTO 嵌套/Recovery tie-break） | `cui/{compat,runtime,lock,cli,api}.py`、`cui/core/{lock,residue}.py`、`undo_semantics/{dto,compiler}.py` | 回归 + `self_check.json` | 未闭合 |
| T2-R9 | 回归 / 红先证 / 器械自检 | 证据目录 | `m3_full_regression.txt` / `f38_full_regression.txt` / `red_first.json` / `self_check.json` | 未闭合 |

**回归口径**：模块3 `508 passed / 16 skipped`；F38 `273 passed / 113 subtests`。**接续**：交主线程再拉 GN-004 T2。

---

## 十六、T2-R3 回修批执行台账（append-only，2026-11-05）

> 本批由 URSL T2-R3 回修批叶执行；**不自报 task_id**（由上级登记）；**不宣称闭合**。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| T2R4-1 | confirm 假完成（cancelled/pending partial 证据传入 verdict；undecidable 优先） | `undo_semantics/receipt.py` | `test_undo_semantics_receipt.py::test_confirm_accept_cannot_flip_cancelled_pending_to_complete` | 已完成（执行态） |
| T2R4-2 | verify 失败持久化（`verify_all` IN_SCOPE_UNRESOLVED residual） | `undo_semantics/receipt.py` | `..._cannot_flip_verify_failure_to_complete` | 已完成（执行态） |
| T2R4-3 | confirm 后 schema 投影 0 errors | `test_undo_semantics_contract.py` | `..._projects_without_schema_errors` | 已完成（执行态） |
| T2R4-4 | P1 文档状态 + §13 交叉引用 | `spec.md` §4.4/§4.6/§4.8 + §13.4/§13.5 | spec 原文 | 已完成（执行态） |
| T2R4-5 | P2 一致性（14→15 reason、bool 默认 false、write_locked 正样例、42 命令） | `alignment_table.md` / change doc / fixtures / commands.txt | validator 正 23/23（**历史快照**；当前基线 25/45） | 已完成（执行态） |
| T2R4-6 | 回归 / 红先证 / 器械自检 | 证据目录 | `t2r4_repair_20261104/**` | 已完成（执行态） |

**回归口径**：模块3 `512 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 23/23、反 44/44（**历史快照**；当前基线 positive 25 / negative 45）。**接续**：交主线程再拉 GN-004 T2-R4 复审轮。

---

## 十七、T2-R5 终修批执行台账（append-only，2026-11-05）

> 本批由 URSL T2-R5 终修批叶执行（处理 GN-004 T2-R4 复审轮的 P1-1/P1-2 + 文档 P2）；**不自报 task_id**（由上级登记）；**不宣称闭合**。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| T2R5-1 | P1-1：`status=partial` 持久化为 `coverage=partial`；confirm 不得翻 complete | `undo_semantics/receipt.py` | `test_undo_semantics_receipt.py::test_partial_status_without_cancelled_cannot_confirm_complete` | 已完成（执行态） |
| T2R5-2 | P1-2：`preempted` 审计属性（非 partial 证据）；`coverage∈{partial,undecidable}` partial 证据三处同源 | `undo_semantics/receipt.py`、`contract/undo_receipt.schema.json` | `..._successful_preemption_with_accept_is_complete` / `..._coverage_partial_with_accept_stays_partial` | 已完成（执行态） |
| T2R5-3 | schema 对齐 + 新 fixture（preempted complete / coverage partial / complete+partial coverage 反例）+ validator meta 断言 | `contract/{undo_receipt.schema.json,validate_contracts.py,fixtures/**}` | validator 正 25/25、反 45/45（**当前基线**） | 已完成（执行态） |
| T2R5-4 | 文档 P2：合并重复 `## 十六`、统一 T2-R3（回修批）/T2-R4（复审轮）、§13.5 交叉引用改 §4.3、§13.1 限定被抢占的 recovery | URSL/F38 四锚 + note | 锚点原文 | 已完成（执行态） |
| T2R5-5 | 回归 / 红先证 / 器械自检 | 证据目录 | `t2r5_repair_20261104/**` | 已完成（执行态） |

**回归口径**：模块3 `521 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 25/25、反 45/45；red_first 7/7；self_check PASS。**接续**：交主线程做最终 GN-004 确认与 G2。

---

## 十八、P2b + V-URSL-3 执行台账（append-only，2026-11-05）

> 本批由 URSL 组级 lead 执行 + 3 个独立复核叶；**不自报组级 `task_id`**；**不宣称闭合**。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| P2B-1 | redo：receipt→redo_ref、branch、重复收敛 | `compiler.py`（unscoped redo 窗口） | `test_undo_semantics_p2b.py::RedoSemanticsTests` | 已完成（执行态） |
| P2B-2 | compact：reexpand + 摘要 superseded + OBS/COST OOS | `compiler.py` | `CompactSemanticsTests` | 已完成（执行态） |
| P2B-3 | fork/branch：abandon（不 delete） | `compiler.py` | `ForkSemanticsTests` | 已完成（执行态） |
| P2B-4 | terminal：tombstone restore / 无 tombstone undecidable | `compiler.py` | `TerminalSemanticsTests` | 已完成（执行态） |
| P2B-5 | revert 双腿：单 plan/收据、腿归属与 applied 不变量 | `compiler.py`、`receipt.py`、`dto.py` | `RevertDualLegTests` + `test_cui_ursl_p2b.py` | 已完成（执行态） |
| P2B-6 | F38 双腿路由 + session executor 注入 | `cui/api.py`、`cui/session_leg.py` | `test_cui_ursl_p2b.py` | 已完成（执行态） |
| TR-1 | `PlanTransport` + 统一信封 + in-process | `transport.py` | `test_undo_semantics_transport.py` | 已完成（执行态） |
| TR-2 | HTTP 端点 + client | `transport.py` | `transport` 测试 / `self_check.json` | 已完成（执行态） |
| TR-3 | IPC 端点 + client | `transport.py` | `transport` 测试 / `self_check.json` | 已完成（执行态） |
| TR-4 | plan 契约结构校验 + import boundary | `transport.py` / `test_..._boundary.py` | validator PASS / `import_boundary.json` | 已完成（执行态） |
| V-1..3 | 独立复核 3 叶 | `leaf_v1_semantics/`、`leaf_v2_transport/`、`leaf_v3_f38/` | 各 `SUMMARY.md` + attack/self_check/red_first | 已完成（执行态） |

**回归口径**：定向 **52 passed**；模块3 **561 passed / 16 skipped**；F38 URSL **78 passed**；F38 全量 **286 passed / 113 subtests**；红先证 9/9；自检 PASS；validator PASS；import boundary 0/0/0/0。**接续**：主线程 GN-004 + G2；本批不宣称闭合。

---

## 十九、P2c 一等撤销 UI 执行台账（append-only，2026-11-05）

> 本批由 P2c UI 叶执行（主线程内联，无下级子代理；**不自报 `task_id`**）；**不宣称闭合**。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| P2C-1 | 撤销/重做/恢复入口（action/turn/checkpoint/selection + preempt） | `MessageMenubar.tsx` | `MessageMenubar.ursl.p2c.test.tsx` + DOM 锚 | 已完成（执行态） |
| P2C-2 | 收据面板（Undo/Recovery/Blocked；OUT_OF_SCOPE 单列） | `MessageMenubar.tsx` | 组件测试（3 例） | 已完成（执行态） |
| P2C-3 | 意图构造 + 桥传输 client（不重算语义） | `useMessageOperations.ts` | 单测（7 例） | 已完成（执行态） |
| P2C-4 | i18n（`messageMenubar.eureka.undo.*` 三语） | locales ×3 | `i18n:check` rc=0 | 已完成（执行态） |
| P2C-5 | browser 测试 + 红先证 + 自检 | 证据目录 | 12 passed；RED 6 failed（P1-4 补齐真实菜单用例后当前计数；原 10/4 = P1-4 前历史快照）；自检 PASS | 已完成（执行态） |

**通道 B**：未执行 live（桥缺 `/undo` `/recovery` 端点 → `BLOCKED(no_bridge_route)`，不报假绿）。
**接续**：G-P2C-1 桥端点 → G-P2C-2 browser include 登记 → live MDLT → GN-004/G2。**P2c/URSL 整体未闭合。**

---

## 二十、T2-R6 回修批执行台账（append-only，2026-11-05）

> 本批由 URSL T2-R6 回修叶执行（GN-004 T2 唯一条件性 P1 + RecoveryPlan 对称 + 证据口径）；**不自报 `task_id`**（由上级登记）；**不宣称闭合**。
> **编号说明**：本批「T2-R6」= GN-004 回修轮次（承接 T2-R5），**不是** §十五 台账中的 T2-R6「RTO/SA null」工作项。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| T2R6-1 | `_plan_paths` 去掉「缺失即 artifact」回落；入口 `_plan_legs_violation` 拦截 missing/extra/overlap | `cui/api.py` | `RawPlanLegBypassTests`（4） | 已完成（执行态） |
| T2R6-2 | `RecoveryPlan.__post_init__` 补 legs 覆盖/不相交断言（与 UndoPlan 同构） | `undo_semantics/dto.py` | `RecoveryPlanLegInvariantTests`（4） | 已完成（执行态） |
| T2R6-3 | 证据口径：逐类 5/4/2/4/9；transport 13→15；i18n 补列 TS5102 预存在 | `p2b_20261105/SUMMARY.md §一`、checklist §十九、`leaf_v2_transport/commands.txt`、f28 i18n 证据 | 证据原文 | 已完成（执行态） |
| T2R6-4 | 红先证 / 器械自检 / 回归 | 证据目录 | `t2r6_fix_20261105/**` | 已完成（执行态） |

**回归口径**：定向 **45 passed**；模块3 **565 passed / 16 skipped**；F38 URSL **82 passed**；F38 全量 **290 passed / 113 subtests**；红先证 7/7 + 7/7；self_check PASS；import boundary 0/0/0/0。**接续**：主线程最终确认与 G2；本批不宣称闭合。

---

## 二十一、P3.2 DR drill 执行台账（append-only，2026-11-05）

> 本批由 P3.2 DR 执行叶执行；**task_id 口径 = 主线程/执行叶不自报，由上级登记**；**不宣称 FC27 或 URSL 整体闭合**。
> 人类 2026-11-05 已裁 P3.2 对模块14 `cui/core/runtime.py` 的 DR-F1/F2 修复 = **A 追认**（补授权记录，代码保留不撤不改；见 §一 待裁档 + `.trae/documents/20261105_模块0_URSLGN004回修.md`）。

| # | 任务 | 产物 / 写面 | 证据 | 三值 |
|---|---|---|---|---|
| P32-1 | DR 场景 A/B/C/D（坏模型 / 崩溃掉电 / torn tail 非 head / 分支分叉+quarantine） | `test_reports/ursl/p3_2_dr_20261105/drill.py` + `drill.json` | 4/4 PASS、53 checks | 已完成（执行态） |
| P32-2 | `compile_recovery(last_safe)` + `ControlServer.restore(checkpoint_ref)` 非 head | 演练脚本（不建第二编译器） | `drill.json` A/B/C/D | 已完成（执行态） |
| P32-3 | DR-F1/F2 最小修复（模块14 `cui/core/runtime.py`） | `runtime.py`（经 2026-11-05 人类 A 追认授权） | `targeted_pytest.txt`；pre-fix RED 见 `test_reports/ursl/gn004_fix_20261105/prefix_red/` | 已完成（执行态）；授权已追认 |
| P32-4 | DR 判据（目标 MD5/邻域/`public/`/applied==affected/capability/tombstone/journal-ROOT/coverage/quarantine/redo/RTO-SA null） | `drill.json` + `self_check.json` | 53/53 + 自检 16/16 OBSERVED | 已完成（执行态） |
| P32-5 | 红先证两跑 | `red_first.json` | 10/10 RED + 10/10 GREEN | 已完成（执行态） |
| P32-6 | 回归 | `f38_full_regression.txt` / `m3_undo_regression.txt` / `import_boundary.txt` | F38 290/113；模块3 143/4 skipped；boundary 0/0/0/0 | 已完成（执行态） |
| P32-7 | RTO/SA 诚实口径 | `rto_sa.json` + `SUMMARY.md` | `rto_ms=null` / `sa=null`；FC27-A/B 仅 warm-cache 由 F38 `test_cui_anti_disaster.py` 实测 PASS，cold RTO/550k 与 FC27 其余项未实测 | 未实测（不得写成 0/1.0） |
| P32-8 | 独立 GN-004 + 主线程 G2 | 待拉起 | — | 未开始（P3.2/URSL/FC27 未闭合） |

**复算命令**：

- `python test_reports/ursl/p3_2_dr_20261105/drill.py`
- `python test_reports/ursl/p3_2_dr_20261105/red_first.py`
- `python test_reports/ursl/p3_2_dr_20261105/self_check.py`
- `python -m pytest test_reports/ursl/p3_2_dr_20261105/test_runtime_fixes.py -q`
- `python -m pytest modules/模块14_崔判官系统/tests -q`

**失败回退点**：不宣称 DR 通过；登记 `undecidable`；回退到 P3.2 执行前证据状态（不改 runtime.py；若撤回授权则按人类 B 方案另批）。

**三值**：本批实现 + 证据 = 已完成（执行态）；**P3.2 / URSL 整体 / FC27 = 未闭合**（待独立 GN-004 + 主线程 G2 + FC27 实测）。

---

## 二十二、W4-URSL 静态实现执行台账（append-only，2026-11-08）

> 本批由 W4 组级 lead **内联执行**（未拉起子叶；无下级 `task_id`）；**不宣称闭合**。前置：V-URSL-1 已批准（2026-11-04）、V-URSL-3 已裁 C 混合（2026-11-05）。

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| W4-1 | undo/recovery 状态机 + append-only 幂等索引 | `undo_semantics/state.py` | `green_state_machine` / `green_append_only_and_idempotency` / `green_pending_confirm` | 已完成（执行态） |
| W4-2 | P2c 桥路由内核 + 失败隔离 | `undo_semantics/bridge.py` | `green_routing` / `green_bridge_undo` / `green_bridge_recovery` / `green_failure_isolation` | 已完成（执行态） |
| W4-3 | 导出接线 | `undo_semantics/__init__.py` | 回归 141 passed | 已完成（执行态） |
| W4-4 | F38 契约缺口 s0601 patch | `.trae/documents/20261108_模块0_URSL_f38契约缺口_s0601_patch.md` | `green_anchor_consistency` | 已完成（执行态，未执行 patch） |
| W4-5 | 静态判据 + 红先证 + 回归（F40） | `test_reports/ursl/w4_20261108/**` | GREEN 8/8；RED 6/6；141P/8S | 已完成（执行态） |
| W4-6 | 状态/依赖/未落 brief | `ledger/w4_ursl_brief.md` | 本文件 §五 | 已完成（执行态） |
| W4-7 | 四锚 + note append | 本目录 | append 段 | 已完成（执行态） |
| W4-8 | F38 `_contract` 登记 / public `sa` PATCH / module0 桥注册 / session 腿 / live | — | — | **BLOCKED**（见 brief §五） |

**F40 证据**：GREEN `20261107T234311Z_37592`（0.555s）；RED `20261107T234314Z_32048`（0.552s）；回归 `20261107T234323Z_2512`（3.678s）。**三值**：本批执行态完成；URSL / U2–U12 / P1–P5 = **未闭合**。

