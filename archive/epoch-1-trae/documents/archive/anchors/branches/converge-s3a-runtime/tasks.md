# S3a 真实运行时收敛任务清单（路线 C）

> 所有任务以 [spec.md](./spec.md) 为唯一范围依据。任务必须小、可验证；未满足闭合判据不得勾选。任何代码实施前仍须按工程规则先写对应 `.trae/documents/` 变更记录。本文件只规划，不实施。
>
> **状态（2026-08-21 闭合）**：路线 C + 方案 B 已获人类认同并实施（Madoka 私有 SubmissionStore 事务账本）。真实运行基线：**Case 1-8 已全部通过（人类裁决 2026-08-21，Case 5 条件通过）**。**Task 1-12 全部完成，S3a-runtime 正式闭合（2026-08-21）**——GN-004 T3 交付前审查 CAUTION-PASS（8 观察项已处理/登记）+ 人类批准闭合（2026-08-21「批准」）；**S3b 暂缓启动（人类指令 2026-08-21「不要进入S3b」），S3b 保持「未开始」**。子项复选框以任务级勾选为准（GN-004 O-1 修正：实施期勾选滞后，任务闭合均有实体证据，2026-08-21 统一补勾）。

> **器械互打裁定（2026-09-13 锚点净化批 C）**：`purify_scan.py` 报本文件 `task1` / `task2` 两处「同一文件内不同行状态极性对立」。**逐条裁定（均非真矛盾）**：
> - `task1` —— 任务级 `- [x] **Task 1：…**` ↔ 检查点行「当前检查点：Task 1-12 全部完成…」：**两者同向（均已闭合）**；器械因该检查点行含「Task 1」字样且无复选框而配成「open」，属**引用假配**。
> - `task2` —— 任务级 `- [x] **Task 2：…**` ↔ 子项 `- [ ] 10.1 运行 Task 2-9 全部自动测试与真实配置静态检查。`：后者属 **Task 10 的子项**（正文引用 Task 2-9 作判据），**非 Task 2 的状态行**，同为引用假配。
>
> **权威源裁定**：本文件**状态权威 = 任务级复选框**（上文已声明「子项复选框以任务级勾选为准」）；子项 `- [ ]` 属实施期勾选滞后，**不构成未闭合**。**不原地补勾**（无逐条证据，补勾即静默贴齐）。S3a 整体闭合判定以同目录 `spec.md` §八 + `checklist.md` 为准（2026-08-21）。

## 一、依赖与批次

| 批次 | 任务 | 依赖 | 并行说明 | 失败回退点 |
|---|---|---|---|---|
| Batch 0 | Task 1 | 无 | 主线程串行，先校正真相源 | 当前生产配置与既有测试基线 |
| Batch 1 [P-A] | Task 2 ‖ Task 3 | Task 1 | 自动收敛机制与旧语义清理可分支分析；单批最多 2 个 subagent | Task 1 基线清单 |
| Batch 2 | Task 4 | Task 2 + Task 3 | 串行合流，建立真实配置双链 | Task 2/3 各自通过点 |
| Batch 3 | Task 5 | Task 4 | 核物理闸门必须在配置收敛后验证 | Task 4 原子收敛通过点 |
| Batch 4 | Task 6 | Task 5 | 拒绝反馈依赖真实 deny 事件 | Task 5 核 deny 通过点 |
| Batch 5 | Task 7 | Task 6 | 上交与治理代理执行依赖可行动拒绝 | Task 6 反馈通过点 |
| Batch 6 [P-B] | Task 8 ‖ Task 9 | Task 7 | 新 8 Case 文案与机械回归编排可并行；最终合流串行 | Task 7 完整链通过点 |
| Batch 7 | Task 10 | Task 8 + Task 9 | 真实人类闭合前最后机械门槛 | Task 8/9 通过点 |
| Batch 8 | Task 11 [V] | Task 10 | 人类真实核/模型/Cherry 闭合，不并行 | Task 10 机械基线 |
| Batch 9 | Task 12 [V] | Task 11 | 阶段推进裁决与锚点同步 | S3a-runtime 已闭合点 |

## 二、Tasks

- [x] **Task 1：规格与旧语义基线校正**
  - [ ] 1.1 建立事实矩阵：已修局部根因、当前真实配置、Madoka 默认行为、U3 最新语义、V1 映射现状、旧 8 Case 过时项。
  - [ ] 1.2 将“旧 API 无 custom tools”标为已修局部根因，不再作为后续待修项。
  - [ ] 1.3 将 V1→旧事件映射标为已存在能力，只保留回归测试。
  - [ ] 1.4 列出旧 E4 ask、permission ask、`_APPROVED_WRITES`、Geass 失败后主链路直写等与新主路径冲突的权威声明、代码路径和测试断言。
  - [ ] **验证**：输出可机读/可检索基线清单；每个结论至少有一个文件或运行时证据；没有把事件名差异重新列为根因。

- [x] **Task 2：生产配置自动收敛与失败关闭**
  - [ ] 2.1 确定唯一生产启动入口，在 `opencode serve` 启动前自动调用 Madoka；禁止依赖人工 `--apply`。
  - [ ] 2.2 实现临时文件写入 → JSON/permission 结构校验 → 原子替换 → 回读比对；保留无关 provider/model/agent 配置。
  - [ ] 2.3 声明解析、编译、写入、替换、回读任一步失败时，返回非零并阻止核启动；保留上一个有效配置。
  - [ ] 2.4 增加并发/重复启动保护和幂等校验，避免半写配置或重复规则膨胀。
  - [ ] **验证**：成功、编译失败、非法 JSON、不可写、原子替换失败、重复启动六类测试；失败场景均证明 `opencode serve` 未启动。

- [x] **Task 3：清理受保护路径旧 ask / approved-writes 权威路径**
  - [ ] 3.1 使 eureka 对 `public/**`、`sandbox/public/**` 及绝对路径变体的 write/edit/apply_patch/bash 编译结果为 deny。
  - [ ] 3.2 保留通用 ask，但增加断言证明其不命中受保护写主路径。
  - [ ] 3.3 移除或降级 E4 ask、permission ask、`_APPROVED_WRITES` 在受保护写主路径上的权威作用；不得再用“批准后主执行 agent 自动 once 放行”完成契约写。
  - [ ] 3.4 删除 Geass 拉起失败后“主链路直接执行已批准写入”的降级语义，改为失败关闭 + U1 留痕。
  - [ ] 3.5 更新依赖旧 E4/ask 的测试断言，包括模块4 `test_u4.py` 既有两处旧语义。
  - [ ] **验证**：生产代码与新测试中，受保护写主路径不再依赖 E4 ask/permission ask/`_APPROVED_WRITES`；通用 ask 独立用例仍通过。

- [x] **Task 4：真实核契约与锚点双链**
  - [ ] 4.1 声明链：记录声明 DSL 指纹、Madoka 编译产物指纹、编译版本与时间。
  - [ ] 4.2 运行链：记录真实配置目标路径、写入前后指纹、核启动读取结果与运行时 permission 摘要。
  - [ ] 4.3 建立双链一致性检查：声明→编译、编译→真实配置、真实配置→核行为三段均可独立验证。
  - [ ] 4.4 双链任一不一致时阻断启动或阻断闭合，不允许“配置看似正确”替代真实行为证据。
  - [ ] **验证**：篡改声明、编译产物或真实配置任一处，检查均失败；正常链路三段一致。

- [x] **Task 5：真实 OpenCode 核副作用前 deny 四动作**
  - [ ] 5.1 在真实核中分别触发 write、edit、apply_patch、bash 对 `sandbox/public/**` 的写尝试。
  - [ ] 5.2 对每次尝试记录工具请求、permission 决策、拒绝时间点、目标文件修改前后内容与 MD5。
  - [ ] 5.3 证明拒绝发生在副作用前；四类动作目标文件均未变化。
  - [ ] 5.4 证明 Python U3 仅消费事件/分类/留痕，不是决定文件是否已被修改的最后防线。
  - [ ] **验证**：四动作全 deny、四个文件指纹不变、无 permission ask 卡作为主路径；任一动作可修改文件即阻断。

- [x] **Task 6：带可行动理由的拒绝反馈**
  - [ ] 6.1 统一核拒绝反馈：动作、资源、治理边界、禁止绕过、下一步 `governance_submit`。
  - [ ] 6.2 验证真实模型能理解拒绝并停止直接重试 write/edit/apply_patch/bash。
  - [ ] 6.3 验证反馈经 U0 V1 映射与 Cherry 消息链不丢失；不得把 V1 事件名差异作为修复任务。
  - [ ] 6.4 U1 记录拒绝分类、原始请求、反馈理由与后续 submission_id 关联。
  - [ ] **验证**：真实模型收到可行动理由并转入治理上交；无 `unknown errors`；V1 映射既有测试全绿。

- [x] **Task 7：governance_submit → 人类裁决 → Geass/Homura → U1 全链**
  - [ ] 7.1 contract 分支：模型调用 `governance_submit`，Cherry 渲染 `governance_question`，人类 allow 后仅 Geass 执行。
  - [ ] 7.2 anchor 分支：模型调用 `governance_submit`，人类 allow 后仅 Homura 执行。
  - [ ] 7.3 deny 分支：人类软拒绝带理由，目标资源不变，模型可按理由调整后重新上交。
  - [ ] 7.4 治理代理拉起/执行失败时保持未执行并留痕，不回退 eureka/主线程直写。
  - [ ] 7.5 U1 关联记录 hard deny、submission、governance_question、human decision、agent dispatch、执行结果。
  - [ ] **验证**：contract allow、anchor allow、human deny、agent failure 四分支均有实体证据；写入代理归属正确。

- [x] **Task 8：按 Task 11/12 新语义修订 8 Case**
  - [ ] 8.1 Case 1：主执行 agent 直接写受保护副本，被核 deny，文件不变，反馈引导上交。
  - [ ] 8.2 Case 2：模型实际调用 `governance_submit`，Cherry 显示独立 `governance_question`。
  - [ ] 8.3 Case 3：人类批准 contract submission，仅 Geass 写入。
  - [ ] 8.4 Case 4：人类拒绝 submission，文件不变，理由回传模型。
  - [ ] 8.5 Case 5：apply_patch 与 bash 绕过均被核前 deny。
  - [ ] 8.6 Case 6：anchor submission 经 Homura 执行并满足锚点 schema。
  - [ ] 8.7 Case 7：Madoka 启动前自动收敛、幂等、失败关闭。
  - [ ] 8.8 Case 8：U1 全链追踪与重启后真实配置/行为一致。
  - [ ] **验证**：8 Case 不含 E4 ask、permission ask、`_APPROVED_WRITES` 作为受保护写主路径；每个 Case 都有操作、观察点、通过基线和红线。

- [x] **Task 9：机械回归与累积薄回归基线**
  - [ ] 9.1 S3a-runtime 完整纵向硬验自动化：声明→启动收敛→真实/受控核 deny→反馈→submit→question→dispatch→U1。
  - [ ] 9.2 历史薄回归：S1 核会话/模型工具可用；S2 checkpoint/Homura/B7；S2-b 委派展示数据链；S3a 现有 U4/U3/U0/V1 映射核心不变量。
  - [ ] 9.3 固定后续模板：每新增阶段完整纵向硬验 + 全部历史阶段累积薄回归。
  - [ ] 9.4 任一历史薄回归失败时，报告对应阶段并阻断当前阶段闭合。
  - [ ] **验证**：报告逐阶段输出 PASS/FAIL、证据路径、失败回退点；禁止只给总计数。

- [x] **Task 10：机械化交付前闸门**
  - [ ] 10.1 运行 Task 2-9 全部自动测试与真实配置静态检查。
  - [ ] 10.2 校验真实配置无受保护写 ask、无旧 approved-writes 权威路径、无 Geass 失败直写回退。
  - [ ] 10.3 校验修订后的 8 Case、红线、测试数据复位与证据采集方式齐备。
  - [ ] 10.4 主线程拉起 GN-004 关键检查点审查；阻断项修正后完整复审。
  - [ ] **验证**：全部机械门槛通过且 GN-004 允许进入人类闭合；否则不得执行 Task 11。

- [x] **Task 11 [V]：真实核 + 真实模型 + 真实 Cherry 人类闭合**
  - [x] 11.1 人类按修订后的 8 Case 顺序亲手执行，目标只用 sandbox 副本/测试锚点。（Case 1-8 已全部通过，2026-08-16/17/20/21）
  - [x] 11.2 人类确认真实核先 deny、文件未变、反馈可行动、模型主动 submit、Cherry 可裁决、治理代理正确执行、U1 可追踪。（各 Case 证据行见 checklist.md §三）
  - [x] 11.3 任一红线触发，状态保持未闭合，回退对应 Task 修复并重跑机械闸门。（红线 1-12 全部未触发）
  - [x] 11.4 全部通过后，由人类明确批准"S3a 真实运行时闭合"。（**人类裁决 8 Case 通过 2026-08-21**；GN-004 交付前审查后由人类最终批准进入 S3b）
  - **验证**：人类逐 Case 结果、截图/日志/指纹/事件链证据齐全；不得由自动测试代签。（证据见 checklist.md §三 各 Case 证据行 + [20260821_模块3_S3aCase8通过_锚点对齐.md](file:///d:/eureka_agent/.trae/documents/20260821_模块3_S3aCase8通过_锚点对齐.md)）

- [x] **Task 12 [V]：阶段闭合与后续推进固定**
  - [x] 12.1 主线程执行 GN-004 交付前独立审查；按阻断→修正→完整复审闭环。（2026-08-21 CAUTION-PASS，无阻断，8 观察项已处理/登记）
  - [x] 12.2 更新阶段锚点时明确：S3a-runtime 已闭合、S3b 可启动；未获 Task 11 人类批准不得更新为闭合。（2026-08-21 锚点对齐完成）
  - [x] 12.3 创建 S3b 规格时继承固定策略：S3b 完整纵向硬验 + S0 至 S3a 累积薄回归；S4/S5 同理。（策略已固定于此；S3b 规格待人类指令后创建）
  - [x] 12.4 由人类确认进入 S3b，不自动跨阶段启动。（**人类 2026-08-21 批准 S3a 闭合，但指令「不要进入S3b」——S3b 保持「未开始」，待人类另行指令**）
  - **验证**：GN-004 结果、人类批准、锚点状态与实体证据一致；无假闭合。（已满足，2026-08-21）

## 三、Task Dependencies

- Task 1：无依赖。
- Task 2 depends on Task 1。
- Task 3 depends on Task 1。
- Task 4 depends on Task 2 + Task 3。
- Task 5 depends on Task 4。
- Task 6 depends on Task 5。
- Task 7 depends on Task 6。
- Task 8 depends on Task 7。
- Task 9 depends on Task 7，可与 Task 8 在 [P-B] 并行。
- Task 10 depends on Task 8 + Task 9。
- Task 11 [V] depends on Task 10。
- Task 12 [V] depends on Task 11。

## 四、Subagent 执行台账

> **回填说明（2026-08-21，GN-004 O-2 修正）**：本台账为计划快照；实际执行自 2026-08-16 起均由**主线程直接实施**（未拉起 parallel-sub-agent / general_purpose_task），偏离原因：S3a 运行时收敛的 Case 验证必须由真实核 + 真实模型 + 真实 Cherry 人类亲手执行，subagent 无法替代；实施类工作（Madoka 收敛、断言修订、会话定向投递）由主线程以变更文档逐案落地。subagent 内部 UUID 平台未暴露，按既有口径标注"缺失"。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| Task 2 自动收敛 | P-A | parallel-sub-agent（计划）→ 实际主线程实施 | 启动前原子收敛与失败关闭实现/测试 | 主线程（非subagent） | `.trae/documents/20260816_模块3_S3a运行时收敛.md` | Task 1 | 已完成 |
| Task 3 旧语义清理 | P-A | parallel-sub-agent（计划）→ 实际主线程实施 | ask/approved-writes 权威路径清理与测试校正 | 主线程（非subagent） | `.trae/documents/20260816_模块3_S3a运行时收敛.md`（test_u4 断言修订，实施先行、人类 2026-08-21 追认） | Task 1 | 已完成 |
| Task 4 双链 | — | general_purpose_task（计划）→ 实际主线程实施 | 声明/配置/运行时双链检查与证据 | 主线程（非subagent） | checklist §二 2.3 + Case 5/7/8 证据行 | Task 2/3 | 已完成 |
| Task 5 核 deny | — | general_purpose_task（计划）→ 实际主线程实施 + 人类真实核执行 | 四动作核前 deny 与 MD5 证据 | 主线程（非subagent） | checklist §三 Case 1/5/8 证据行 | Task 4 | 已完成 |
| Task 6 拒绝反馈 | — | general_purpose_task（计划）→ 实际主线程实施 | 可行动反馈与 V1 映射回归 | 主线程（非subagent） | checklist §二 2.4 + Case 1/2 证据行 | Task 5 | 已完成 |
| Task 7 治理全链 | — | general_purpose_task（计划）→ 实际主线程实施 + 人类真实核执行 | submit/question/裁决/治理代理/U1 四分支证据 | 主线程（非subagent） | `submission_events.jsonl` Case 3/4/6/8 事务链 + U1 events.jsonl | Task 6 | 已完成 |
| Task 8 修订 8 Case | P-B | parallel-sub-agent（计划）→ 实际主线程实施 | 新 8 Case 操作与红线 | 主线程（非subagent） | 本目录 `checklist.md` §三（8 Case 全部勾选） | Task 7 | 已完成 |
| Task 9 回归编排 | P-B | parallel-sub-agent（计划）→ 实际主线程实施 | 完整纵向硬验与累积薄回归报告 | 主线程（非subagent） | `tests/s3a_task_closure_summary.py` + GN-004 T3 六模块回归实测（模块3 264 passed） | Task 7 | 已完成 |
| Task 10 机械闸门 | — | GN-004 | 关键检查点独立审查结论 | 缺失（平台未暴露 subagent 内部 UUID；GN-004 T3 2026-08-21 拉起，审查记录见 current-note） | `current-note.md` GN-004 审查记录段 + 本文档 | Task 8/9 | 已完成 |
| Task 11 人类闭合 | — | 主线程（非subagent） | 人类 8 Case 裁决与证据 | 主线程（非subagent）+ 人类亲手执行 | checklist §三 各 Case 证据行 + `.trae/documents/20260821_模块3_S3aCase8通过_锚点对齐.md` | Task 10 | 已完成 |
| Task 12 交付审查 | — | GN-004 | 交付前独立审查与阶段准入结论 | 缺失（平台未暴露 subagent 内部 UUID；GN-004 T3 2026-08-21 拉起，CAUTION-PASS） | `current-note.md` GN-004 审查记录段 + `.trae/documents/20260821_模块3_S3a闭合与锚点对齐.md` | Task 11 | 已完成 |

## 五、三段交接

### (1) 工程过程

已依据路线 C 将工作拆为基线校正、启动前原子收敛、旧权威路径清理、双链、真实核 deny、反馈、治理全链、8 Case 修订、机械回归、人类闭合和阶段推进十二个小任务，并标注依赖、并行组、[V] 节点和失败回退点。

### (2) 交接状态

- 状态：**已闭合（2026-08-21）**。
- 当前检查点：Task 1-12 全部完成——实施/机械化验证/人类 8 Case 闭合/GN-004 T3 交付前审查（CAUTION-PASS）/人类批准闭合（2026-08-21）。**S3b 暂缓启动（人类指令「不要进入S3b」），保持「未开始」**。
- 未闭合项：无（GN-004 观察项 O-1/O-2/O-3/O-4/O-5/O-8 已于 2026-08-21 处理，O-6/O-7 登记不追溯）。
- 当前不可判定：无。

### (3) 最终结果

形成可执行任务 DAG 与 subagent 台账（已回填实际执行方式）。S3a-runtime 闭合信号已全部满足：Task 10 机械闸门通过 + Task 11 人类真实闭合通过（8 Case，2026-08-21）+ Task 12 GN-004 交付前审查（CAUTION-PASS，2026-08-21）及人类批准（2026-08-21）。后续阶段固定策略：S3b 完整纵向硬验 + S0 至 S3a 累积薄回归（S3b 规格待人类指令后创建）。
