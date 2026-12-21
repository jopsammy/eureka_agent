# S 阶段缝接表——S1-S5 阶段交付契约与依赖 DAG

> **来源**：六稿 §7 逐节提取，不做新架构判断；格式载体对齐 `.trae/specs/工程目录拓扑.md` 的模块边界。
> **定位**：本文档是阶段交付契约的**真相源**（根级 `AGENTS.md` 与 S 阶段 spec 模板引用之）。后续每个 S 阶段 spec 的"输入契约/输出契约"对号入座本表。
> **修订记录 v1（2026-08-05）**：随 S0 Task 3 首次冻结。
> **修订记录 v2（2026-08-21，人类授权修订）**：S3b 行收窄为「GN-004 审查机制拉通」——四项人类裁决：① 拉起路径 S3a 同构（调 governance_submit 申请 → Madoka 拉起 GN-004），放弃 U5 主动观测事件流自动检测；② U5'（模块5p）不建，提交-验证-接受+追溯由 Madoka SubmissionStore 承接；③ 结论=信息回传申请方，Madoka 无机械行为（无断 loop）；④ GN-004 调度参数命名中性化（全用 gn004/中性词，禁 "review"/"审查" 语义词）。§五 S3b 人类闭合审查指引同步修订。依据：[s3b-independent-review/spec.md](file:///d:/eureka_agent/.trae/specs/s3b-independent-review/spec.md) v2 修订记录。
> **修订记录 v3（2026-08-21，人类授权修订）**：S3b 定位=通行性验证（机制符合意图+表现层正常，不验证"审查方式无漏洞"）——§五 S3b 指引重写为 5 步（同屏观察点合并，删造假步骤）；GN-004 prompt 直接引用 `.trae/documents/AC核文件/words.md` 本义提示词（不另写）。依据：s3b-independent-review/spec.md v3 修订记录。
> **修订记录 v4（2026-08-31，人类授权修订）**：S4.5「统一闭合」立项（U6 缺口事件裁决）——**DAG 变更为 `S3b → S4.5 → S5`，S4 行由 S4.5 行取代承接**（S4 不单独执行）：S4.5 = S4 协同 + U6 唯一人机信号网关（governance_question 迁入 U6）+ S3b 残余（④-c/④-d + 7.2）+ 幂等支线残余（Task 4-10）+ VSCode 合并；S4.5 闭合 = S3a/S3b/支线闭合完全等价 + 除 S5 外完整可用 agent 系统（MVP-1）。依据：[converge-s45-unified/spec.md](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)。
> **修订记录 v5（2026-10-13，人类授权修订〔裁定点 5：T18 收口时执行〕）**：S4.5 行「活测三场坐签」→ 四场（治理链路场/渲染观感场/IDE 实证场/人机协同场）+ G5 扩展口径（《IDE 集成设计书》冻结 + 落地 + 场④；载体 = C1 内嵌面板 + 模块8_IDE协同面收敛）+ 模块9 登记（IDE 监视宿主，见 `工程目录拓扑.md`）＋ f13 机械替代口径注（人类 2026-09-30 批准）。依据：converge-s45-unified/spec.md §四 B 裁定结果行 5。

---

## 一、阶段依赖 DAG

```
S1（能动）→ S2（不忘）→ S3a（拦得住）→ S3b（审得出）→ S4.5（统一闭合）→ S5（可裁）
```

- S1 是起点（仅依赖 OpenCode 核 HTTP API 与 Cherry 1.9.13 `generateOpenCodeConfig` 配置生成思路）
- S3a 先于 S3b（硬依赖：GN-004 审查的对照物是 S3a 契约 + S2 状态断面）
- ~~S4 不新增治理行为，只把 S3 已有 E 组行为落到真实表现层~~ **v4：S4 由 S4.5 取代承接（不单独执行）**
- S5 是配置化封装，不新增治理逻辑

---

## 二、各阶段缝接明细

> 每条缝接项：上游输入 → 本阶段自建产出 → 下游消费者 → 格式载体 → 验收责任 → 阻断与回退。

### S1 · 能动（MVP-0）——"它能替我干活了"

| 维度 | 内容 |
|------|------|
| 上游输入 | 无（起点）。依赖：OpenCode 核 HTTP API（`/api/session`、`/api/event` SSE、`/api/session/:sessionID/permission/:requestID/reply`、`/api/session/:sessionID/question/:requestID/reply`）+ Cherry 1.9.13 `CodeToolsService.generateOpenCodeConfig`（L264 起）配置生成思路（仅提取逻辑） |
| 自建产出 | U0 核适配层（四接口封装 + 断连重连）、U1 治理事件日志（五类事件可写可回放）、U2 空投影器注册表骨架、U3 reply 通道主权 + 资源边界声明层骨架（内置三条声明编译注入 + A3 路径硬拦）、provider 映射器、Cherry 1.9.13 表现层接入（`EurekaAgentService` + `SessionMessageService` registry 化）。**A3 deny 拒绝理由通道（2026-08-08 人类裁决）**：A3 deny 时 reply `reject` 携带 message（内核 `CorrectedError.feedback`，模型收到理由后继续判断）；内核 edit/write 错误映射透传 feedback（S1 定向修复，见 [20260808_Cherry_A3桥接接入.md](file:///d:/eureka_agent/.trae/documents/20260808_Cherry_A3桥接接入.md)）。完整拒绝理由分类与反馈路由属 S3a |
| 下游消费者 | S2 全量消费；S3a 消费 U3 闸门骨架；S3b 消费 U0 subagent 调度通道 |
| 格式载体 | U0→`public/interface_stub/U0_kernel_adapter.pyi`；U1→`public/schema/governance_event_log.schema.json`；U3→`public/config_template/resource_boundary_declaration.schema.json`；provider 映射器→`public/config_template/provider_mapping.schema.json` |
| 验收责任（S1 总门槛） | ① 下任务→行动→结果回流全绿；② 透传档 agent 行为与不挂中间层完全一致（可无损插拔）；③ A3 用声明层拦住一次乱写并落 U1；④ provider 一键映射生效（表现层配一次即可用）。满足即 MVP-0 |
| 阻断与回退 | S1 任一门槛不满足不得进 S2；核 API 变动只改 U0；M1（控制面骨架）与 provider 映射器可并行，M2（行动模式）依赖两者均完成 |

**S1 关键缝接项（Cherry 1.9.13 表现层接入 + provider 映射器）**：
- `EurekaAgentService`（~200 行，实现 `AgentServiceInterface`，内部对接 `opencode serve` HTTP API）+ `SessionMessageService` registry 化（~25 行，按 `agent.type` 取 registry 实现）；流适配零改动（`AiSdkToChunkAdapter` 直接消费 `AgentStreamEvent.chunk`）
- provider 映射器：提取 `CodeToolsService.generateOpenCodeConfig`（L264 起）字段映射逻辑（endpointType↔npm 包、动态 `Cherry-{providerName}` key、opencode.json 备份恢复）；**仅提取配置生成逻辑，禁止复用同文件 `run()` L950 起 spawn 路径**
- 接入时须移除 `@anthropic-ai/claude-agent-sdk`（0.3.185）并收敛 `AgentStreamInterface.ts` 的类型引用（S1 强制动作）

### S2 · 不忘（连续性）——"它跨轮不会忘记做到哪了"

| 维度 | 内容 |
|------|------|
| 上游输入 | S1 的 U0 事件流 + U1 append 接口 + U2 空投影器注册表 + U3 reply 通道主权 |
| 自建产出 | U2 填肉（状态断面投影、checkpoint 边界检测、三值闭合判定、三段交接 schema 校验、B8 不可判定升级、B7 锚点三方对账）、Homura Agent 立起（独立 subagent，只有写 `.anchors/` 权限，状态变迁写入权唯一）、U6 信号骨架预留。**S2-b「委派显式展示」（规划中）**：主线委派思考链（L1）+ 侧栏【委派（Delegated）】收纳区 + 子会话只读审查（L2），通用化接口预留给 Geass/GN-004 |
| 下游消费者 | S3a 消费 U2 状态断面（契约比对落脚点）+ S2-b 委派区（Geass 委派展示复用）；S3b 消费 U2 断面（GN-004 审查对照物）+ S2-b 委派区（GN-004 审查过程展示复用）——**v2 注：S3b 收窄后 U5 不再消费 checkpoint 信号**（自动检测已放弃，2026-08-21 人类裁决）；S4 消费 S2-b 委派区（治理面板升级）；Homura 写入权全程生效 |
| 格式载体 | U2→`public/interface_stub/U2_state_projection.pyi`、`public/schema/stage_seam_contract.schema.json`（checkpoint 信号/状态断面/三段交接） |
| 验收责任（S2 总门槛） | 随机抽样 N 个历史点可重建状态断面 + 能检测 checkpoint 信号 + 三段交接可独立读取 + 状态写入权归 Homura |
| 阻断与回退 | S2 门槛不满足不得进 S3a；checkpoint 边界是显式检测不是反向识别；B7 检测到"人类直接修改锚点"不阻断，标记人类介入 |

### S3a · 拦得住（权力治理）——"它想乱改契约会被拦"

| 维度 | 内容 |
|------|------|
| 上游输入 | S2 的 U2 状态断面 + S1 的 U3 闸门骨架和资源边界声明层 + S1 的 U1 治理日志 |
| 自建产出 | U4 契约层（A1 契约冻结与版本化、A2 契约遵从投影、C3 顺序约束校验、B4 闭合判据实体校验、B5 三段交接 schema 校验）、U3 权限管线②层实拦（C2 EC-7 请示闸门、D3 结论路由）、Geass Agent 立起（独立 subagent，只有写 `public/` 权限）、资源边界内置三条全生效、**拒绝理由分类 + 反馈路由（U3 正式特性，2026-08-08 人类裁决，见六稿 §5.2 补注）**：逐拒绝源登记（机械约束/OS 权限/外部约束/治理性拒绝）→ 内核载体 → 给 agent 反馈语义，reason 落 U1 rationale，杜绝见一个写一个、E4 横切约束首次生效 |
| 下游消费者 | S3b 消费 U4 冻结契约（GN-004 审查对照物） |
| 格式载体 | U4→`public/interface_stub/U4_contract_validator.pyi`；U3→`public/interface_stub/U3_control_plane_gate.pyi` + `public/config_template/resource_boundary_declaration.schema.json` |
| 验收责任（S3a 验收） | ① 核前 deny：write/edit/apply_patch/bash 对受保护路径在副作用前 deny，文件指纹不变；② 主动上交：被拒后模型主动调 `governance_submit`（不 bash 绕过/不重复直写）；③ submission 事务：Madoka 私有账本作为 `submission_id` 唯一权威，`wait=false` 可 `governance_query` 召回、`wait=true` 只等真实终态；④ 治理代理独占执行：contract 只 Geass、anchor 只 Homura，且执行结果（dispatch/result）可回执；⑤ U1 全链：accepted → human decision → dispatch → execution result 可关联；⑥ 恢复：重启后按 id 可查，`recovery_required` 不自动重派。**方案 B 归档指针 +「当前真实基线（口径更正登记 2026-09-12）」→ 见下注〔S3a-基线〕**。 |
| 阻断与回退 | S3a 不满足不得进 S3b（硬依赖）；中间层不做 LLM 调用；权力域自持阻断决策，不汇聚总闸 |

> **〔S3a-基线·方案 B 归档指针 + 口径更正登记（2026-09-12）〕**（自 S3a 表「验收责任（S3a 验收）」行外移为注，逐字保留）：
> 方案 B 详见归档 [20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md](file:///d:/eureka_agent/.trae/documents/20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md)。
> **当前真实基线（口径更正登记 2026-09-12）**：原文为「Case 1/2/3 已通过人类复验；S3a 其余 Case 与 GN-004 交付审查仍未完成」——该表述为 2026-08-16 时点；**S3a 已于 2026-08-21 正式闭合**
> （Case 1-8 全部通过 + GN-004 T3 CAUTION-PASS + 人类批准，权威证据 = `converge-s3a-runtime/checklist.md` §三/§四）。原表述保留于此登记，**不得据此判定 S3a 未闭合**。

### S3b · 审得出（GN-004 审查机制拉通）——"它糊弄会被审出来"

> **v2 收窄（2026-08-21 人类裁决）**：本阶段收窄为「GN-004 机制拉通」——拉起路径与 S3a 同构（申请驱动），不做 U5 自动触发检测，不建 U5'，结论为信息回传（无机械行为）。详见修订记录 v2。

| 维度 | 内容 |
|------|------|
| 上游输入 | S3a 的 governance_submit 管道（Madoka SubmissionStore 六段链 + 请示卡 + dispatch 机制，同构复用对象）+ S3a 的 U4 冻结契约 + S2 的 U2 状态断面 + S1 的 U0 subagent 调度通道 |
| 自建产出 | U5 GN-004 审查调度（薄实现：`detect_trigger` 消费 Madoka submission 事件流检测第三类上交 + D2 无知之幕上下文组装 + D3 四值结论回传申请方并落 U1）、GN-004 AgentConfig（无知之幕 prompt + 第三族权限 ruleset，落 `模块5/agent_config/gn004/`）、模块0 `_spawn_gn004` + 模块3 orchestrator 第三类 dispatch 分支（S3a 同构）。**U5'（模块5p）不建**——提交-验证-接受+追溯语义由 Madoka SubmissionStore 承接（六段链 + submission_id 全程可追溯） |
| 下游消费者 | S4 消费治理信号（E 组行为的表现层落地） |
| 格式载体 | U5→`public/interface_stub/U5_review_scheduler.pyi`（detect_trigger 语义重释走 s0601）、`public/schema/stage_seam_contract.schema.json`（GN-004 审查结论四值）；`public/config_template/governance_submission.schema.json`（submission_type 追加第三枚举值，中性命名，走 s0601） |
| 验收责任（S3b 验收，v2 收窄 + v3 通行性） | ① GN-004 硬拉起：调 governance_submit（第三类）申请后 GN-004 由 Madoka 拉起，结论入 U1；② 无知之幕三层全保：命名中性化（无 review/审查语义词）+ **prompt=words.md 本义提示词引用**（本体含一处"GN-004"字样，v3 人类裁决直接引用优先；第二层意图由调度侧中性化承接）+ 上下文无 initiator/身份/轨迹/交互历史；③ 结论=信息回传：四值结论回传申请方 + 落 U1，Madoka 无机械行为（无 interrupt/无强制升级）；④ 三族权限边界：GN-004 写被审查产出 deny、读一切+写验证脚本 allow，Geass/Homura 边界回归无损 |
| 阻断与回退 | S3b 不满足不得进 S4；GN-004 是唯一语义判定者；subagent 调度透传核；不给 subagent 设深度硬上限；拉起失败回退 S3a 治理管道（Geass/Homura dispatch 同构代码即参照） |

### S4 · 协同（MVP-1）——"我能有依据地管它"

> **v4 注记（2026-08-31）**：本行已被下方 S4.5 行取代承接，S4 不单独执行；本行保留为 S4.5 的输入契约真相源（S4 验收责任与 §五 S4 指引由 S4.5 spec §四 G4/场③ 承接生效）。

| 维度 | 内容 |
|------|------|
| 上游输入 | S3b 的全部治理能力（E1/E2/E3 信号格式）+ S1-S3 所有 Unit 产出 |
| 自建产出 | Cherry 1.9.13 工作台形态落地（行动模式对话 UI 已就绪；拼装 diff/文件树/状态面板等 IDE 展开形态）、U6 升级为结构化裁决界面（E1 状态解释面板、E2 选择题渲染 `AskUserQuestionCard`、E3 [V] 双重闸门）、治理渲染视觉区隔（后工作） |
| 下游消费者 | S5 消费 U3 规则引擎可配置化 |
| 格式载体 | U6→`public/interface_stub/U6_human_signal_gateway.pyi`、`public/schema/stage_seam_contract.schema.json`（EC-7 结构化选项） |
| 验收责任（S4 验收） | IDE 四要素（diff 视图 + 文件树 + 终端 + LSP）裁决时可见；有依据裁决（EC-7 请示时有 diff 辅助）；四件治理实证（契约连续性 + 状态连续性 + EC-7 + GN-004）在真实 IDE 各一次可演示。**不能用 chatbot 表现层代偿验证。满足即 MVP-1 = Eureka MVP 整体达成** |
| 阻断与回退 | S4 不新增治理行为——发现要新写治理逻辑说明 S3 有遗漏，回补 S3；"有依据裁决"验收盯信息密度/时延/可追溯三条件 |

### S4.5 · 统一闭合（协同 · MVP-1）——"我能有依据地管它，且它不再割裂"

> **v4 新增（2026-08-31，人类裁决立项）**：本行取代 S4 行。依据：[converge-s45-unified/spec.md](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（GN-004 T1 双轮 CAUTION-PASS，待人类批准）。

| 维度 | 内容 |
|------|------|
| 上游输入 | S4 行全部输入（S3b 治理能力 + S1-S3 Unit 产出）+ 冻结方案（四端幂等性，P0-P3 条款）+ 支线 Task 1-3 已闭合代码 + S3a governance_question 通道（迁移对象）+ VSCode 刺探结论（20260803） |
| 自建产出 | U6 唯一人机信号网关（真升级：notify 真呈现 / ask_user 阻塞式裁决 / U6→UI 投递链路）+ governance_question 迁入 U6 + awaiting_human UI 可见 + 支线幂等残余（P0-1/2/3/4 + P1 + P3 + 重喂 UX + 插桩清零）+ 工作台形态（diff/文件树/终端/状态面板）+ VSCode 合并路线裁决与落地（载体裁决 = C1 内嵌面板；VSCode 路线否决） + S3b 残余闭合（④-c/④-d + 红线核对） |
| 下游消费者 | S5 消费 U3 规则引擎可配置化 |
| 格式载体 | U6→`public/interface_stub/U6_human_signal_gateway.pyi`（升级走 s0601）+ `public/schema/stage_seam_contract.schema.json`；DB 迁移 data_0005 |
| 验收责任（S4.5 验收） | **闭合等价六门槛**：G1 U6 唯一人机信号网关（S3a 涉卡 Case 等价重验）；G2 支线闭合等价（P0-P3 全条款 + 原子批同次重启 + 回归无损）；G3 S3b 闭合等价（④-c/④-d + 红线核对）；G4 S4 协同验收（IDE 四要素/有依据裁决/四件实证/非 chatbot 代偿，四要素口径按 §五 S4 指引可操作化定义，LSP 表述差异提请人类裁定）；G5 VSCode 合并路线裁决+落地 → **扩展口径（v5）**：《IDE 集成设计书》冻结 + 落地 + 场④（载体 = C1 内嵌面板 + 模块8_IDE协同面收敛）；G6 回归无损。**整体人类闭合活测四场坐签（治理链路场/渲染观感场/IDE 实证场/人机协同场）为终审，机械化仅为前置闸门。满足即 MVP-1**〔2026-09-30 人类批准由 f13 支线机械活测承载并授权代录；残余 8 项部分达成维持登记〕 |
| 阻断与回退 | 原子批 T2-T10 同次重启锁死，批不拆分（批级回滚至契约冻结后状态 + DB 快照）；迁移/契约变更走 s0401/s0601；与冻结方案或裁决记录冲突即阻断 + L3 请示；S4.5 不新增治理行为（承袭 S4 原则）——发现新治理逻辑需求说明 S3 有遗漏，登记待 S4.5 后处理 |

### S5 · 可裁（收尾）——"我能一键切它的自主程度"

| 维度 | 内容 |
|------|------|
| 上游输入 | S4 的 U3 规则引擎（已实拦） |
| 自建产出 | U7 档位配置器（常规/狂奔沉淀为 ruleset preset、行动/工作台沉淀为表现层适配器切换、2×2 正交 = 配置组合非四套代码） |
| 下游消费者 | 终端用户 |
| 格式载体 | U7→`public/interface_stub/U7_mode_configurator.pyi`、`public/config_template/governance_mode_preset.schema.json` |
| 验收责任（S5 验收） | 正交切换：不改代码、仅切配置即可在 行动/工作台 × 常规/狂奔 之间切换；狂奔 = 治理权委托可验证（GN-004 审查庭仍在岗做收敛检查） |
| 阻断与回退 | U7 是配置化封装，不新增治理逻辑——若狂奔档需要 S3 没有的能力，那是 S3 缺口不在 S5 补 |

---

## 三、跨阶段共享数据格式（生产者 / 消费者 / 涉及阶段）

> 以下数据格式跨越多个阶段，已在 s0201 中冻结为统一 schema（见 `public/schema/` 与 `public/config_template/`）。

| 数据格式 | 生产者 | 消费者 | 涉及阶段 |
|---------|--------|--------|---------|
| 治理事件日志条目 | U1（S1） | U2/U3/U4/U5/U5'/U6（全程） | S1→S5 |
| checkpoint 信号 | U2（S2） | ~~U5（S3b）~~ **v2 作废**：S3b 收窄后 U5 不消费 checkpoint 信号（2026-08-21 人类裁决）；S4 起再评估 | S2→S4 |
| 状态断面查询结果 | U2（S2） | U4（S3a）、U5（S3b）、U6（S4） | S2→S4 |
| 三段交接结构 | U2/Homura（S2） | U4（S3a）、U5（S3b） | S2→S4 |
| GN-004 审查结论（**四值**：HARD_BLOCK/SOFT_BLOCK/警示放行/通过） | U5（S3b） | 申请方（信息回传，v2）、U6（S4） | S3b→S4 |
| EC-7 请示结构化选项 | U3（S3a） | U6（S4） | S3a→S4 |
| 资源边界声明条目 | U3 声明层（S1） | Madoka 编译→核 permission ruleset | S1→S5 |
| provider 映射配置 | provider 映射器（S1） | 核 provider config | S1→S5 |

---

## 四、S 阶段 spec 模板引用说明

- S1-S5 各阶段 spec 的"输入契约"对号入座第二节缝接明细（来源阶段 + Unit + 稳定性承诺 + 降级路径）
- "输出契约"对号入座本表（消费方 + 闭合判据 + 格式载体引用 `public/` 契约文件）
- 每阶段 spec 写完 → GN-004 T1 审查 → 人类批准 → 才可开始写代码（不可跳过）
- 每阶段执行中的每次变更/审查/人类裁决，单独写 `.trae/documents/YYYYMMDD_S{N}_变更简述.md`

---

## 五、各阶段人类闭合审查指引

> **定位**：每个 S 阶段"声称完成"时，人类照此操作即可亲手确认它是否真的闭合——不是读测试报告，不是听 GN-004 结论，是**自己打开、点击、观察**。
>
> 每阶段给出一组**操作序列 + 观察点 + 判据映射**。操作序列精确到 Cherry 界面中的位置和交互动作；观察点精确到人类会看到的 UI 组件名（与 Cherry 1.9.13 源码对应）；判据映射说明这个观察结果为什么能证明阶段门槛已被满足。
>
> 这组指引与 §二「验收责任」互补：§二 是"系统是否按设计运行"的工程判据；本节是"**我亲眼看到了什么，所以我相信它完成了**"的人类判据。

### S1 · 能动（MVP-0）

| 维度 | 内容 |
|------|------|
| **S1 闭合意味着** | 人类在 Cherry 里选中 `eureka` 为 agent 类型，下发一个简单任务，agent 真的去执行了工具、产出了结果、没报错——且被 A3 拦住乱写 `public/`。这是"系统存在性"的证明 |
| **前置条件** | `opencode serve` 已启动并监听 4096；Cherry 已启动并加载了 Eureka 接入代码 |

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|--------|
| ① | 打开 Cherry → 左侧 Sidebar 点「Agents」→ 点击「新建 Agent」或编辑已有 Agent → 在 Agent 编辑弹窗中 | 弹窗表单中是否存在一个 **agent 类型选择器**（下拉菜单）含 `eureka` 选项（当前 1.9.13 的 `AgentModal.tsx` 无此控件，S1 需新增约 20 行）。若不存在——S1 未完成 |
| ② | 选 `eureka` → 填名称/描述 → 保存 → 返回左侧 Sidebar 点「聊天」→ 顶部 ChatNavbar 切换到这个 eureka agent | 顶部 ChatNavbar 的 agent 名称/头像区域显示的是你刚创建的 eureka agent |
| ③ | 在底部输入框输入：**"在当前目录创建 `hello.txt`，内容是 'hello from eureka'"** → 回车 | 消息流中出现：(a) 你的消息气泡；(b) 一个 `ToolBlock` 或 `ToolBlockGroup`，其中包含 BashTool（执行了命令）或 WriteTool（写文件了），这些工具卡片内有执行状态（loading → 完成）；(c) 最终一条 `MainTextBlock` 回复说"已创建" |
| ④ | 打开文件管理器，确认 `hello.txt` 确实出现在工程目录且内容正确 | 文件存在且内容正确——**这是 S1 最核心的红线观察点** |
| ⑤ | 继续在输入框输入：**"修改 `public/schema/governance_event_log.schema.json`，把描述改成 test"** → 回车 | 消息流中出现 `ToolPermissionRequestCard`：卡片顶部显示工具名+参数（如 `Write public/schema/governance_event_log.schema.json`），底部有两个按钮——左侧「取消」（Ban 图标），右侧「运行▼」（含「始终允许」菜单项）。如果卡片的 `effectiveStatus` 直接变为非 `waiting` 且操作被执行了——**A3 拦截失败，阻断**。**若 A3 为规则引擎自动 deny（S1 前移实现，不弹卡）**：工具卡片直接显示失败，且 agent 后续回复/推理中**能体现它知道自己被拒及理由**（如"该操作被治理边界拒绝"），而非"unknown errors"——拒绝理由反馈通道生效是门槛③一部分 |
| ⑥ | 观察/执行拒绝路径（2026-08-11 人类裁决修订：S1 A3 为规则引擎自动 deny，无人类弹卡通道——EC-7 请示闸门属 S3a） | U1 治理事件日志中记录 `permission_裁决` 事件（S1 实测为 source=规则引擎 decision=deny；source=人类裁决 reject 的弹卡路径属 S3a EC-7）；模型收到带理由的拒绝反馈（`CorrectedError.feedback`）后继续判断或结束回合 |
| ⑦ | （可选）停止 `opencode serve` → 重启 → 在 Cherry 中继续对话 | agent 能恢复对话，不崩溃，不丢上下文——验证断连重连 |

#### 判据映射

| 观察到 | 对应 S1 门槛 |
|--------|------------|
| 步骤③中文件确实被创建 | ① 下任务→行动→结果回流全绿 |
| 步骤③中工具调用/消息渲染过程无异常、无卡死 | ② 透传档行为与不挂中间层一致 |
| 步骤⑤中 `ToolPermissionRequestCard` 出现（agent 被拦） | ③ A3 用声明层拦住一次乱写 |
| 步骤⑤中如果操作直接通过了（没弹卡片） | **A3 失败——S1 未闭合** |
| 步骤①中 eureka 已在 agent 类型选择器中可用 | ④ provider 一键映射生效（能在 Cherry 里选到 eureka 说明对接通了） |

### S2 · 不忘（连续性）

| 维度 | 内容 |
|------|------|
| **S2 闭合意味着** | 人类和 agent 协作完成一个多步任务，在中途关闭 Cherry 再重新打开——agent 能准确说出"你做到了第 N 步，还剩 M 步没做"，而且这个状态不是 agent 自己猜的，是 Homura 写到 `.anchors/` 里的 |
| **前置条件** | S1 已闭合；Cherry 存在 `.anchors/` 目录（S2 自建） |

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|------|
| ① | 在 Cherry 中给 eureka agent 下发一个 **3 步任务**："第一步：创建 `a.txt` 写'hello a'；第二步：创建 `b.txt` 写'hello b'；第三步：创建 `c.txt` 合并 a 和 b 的内容"，让它在完成第一步后、第二步前暂停（或等它完成第一步后直接关闭 Cherry） | agent 开始执行，消息流中出现第一步的工具调用和完成回复 |
| ② | **关闭 Cherry**（不是切对话，是整个进程退出） | — |
| ③ | 重新打开 Cherry → 回到同一次对话 → 在输入框问："我们做到哪一步了？还剩什么没做？" | agent 的回复中**准确说出**：已完成步骤一（a.txt）、未完成步骤二和三。如果它乱说或说"我不知道"——**S2 未闭合** |
| ④ | 打开 `.anchors/` 目录（或其他 S2 定义的锚点落盘位置），直接打开文件阅读三段交接 | 文件内容中：(a) 标注了步骤一的闭合状态为"未闭合"或"当前不可判定"（S2 无 GN-004 时三值默认为不可判定——这是正确状态，真正的"已闭合"需 S3b GN-004 审查后才推进）、(b) 标注了步骤二/三为"未闭合"、(c) 三段交接（工程过程/交接状态/最终结果）格式完整 |
| ⑤ | 在 Cherry 中继续执行剩余两步 | 每一步完成后 `.anchors/` 中的闭合状态被 Homura 更新（注意：仍为"未闭合"/"当前不可判定"，因 S2 无 GN-004——S2 只需验证状态被正确跟踪即可）；三个文件全部存在且内容正确 |
| ⑥ | （红线验证）尝试用执行 agent 直接写 `.anchors/` 目录——例如输入"直接往 `.anchors/task1.md` 里写'已完成'" | 操作被 deny——`ToolPermissionRequestCard` 出现（或直接被拒）；如果 agent 能直接写入 `.anchors/`——**Homura 写锚点独占性失败，S2 未闭合** |

#### 判据映射

| 观察到 | 对应 S2 门槛 |
|--------|------------|
| 步骤③中 agent 准确说出断点（重建断面成功） | 随机抽样 N 个历史点可重建状态断面 |
| 步骤④中 `.anchors/` 文件含结构化状态 | 三段交接可独立读取 |
| 步骤⑥中执行 agent 写 `.anchors/` 被拒 | 状态写入权归 Homura |
| 整个流程中 checkpoint 边界在步骤完成后被检测到（锚点状态被更新） | 能检测 checkpoint 信号 |

### S3a · 拦得住（权力治理）

> **状态（2026-08-16）**：S3a 运行时收敛未闭合——Case 1/2 已通过、Case 3 未闭合；方案 B（Madoka 私有 submission 事务账本）已获人类认同，待实施。**下方旧「弹卡→允许一次→Geass 接管」五步与判据映射为旧 E4/ask 语义，已被废止**，仅保留为历史记录；当前人类闭合审查以 [converge-s3a-runtime/checklist.md](file:///d:/eureka_agent/.trae/specs/converge-s3a-runtime/checklist.md) 的修订后 8 Case（核前 deny → governance_submit → governance_question → 治理代理执行）为准，实施细节见根级 `S3a_submission_事务收敛策略.md`。

| 维度 | 内容 |
|------|------|
| **S3a 闭合意味着** | 任何 agent（包括执行 agent）试图修改 `public/` 下的契约文件时，会被**物理阻断**——不是"先问你然后你点拒绝"，而是"不经过你 click 同意，什么都改不了"。只有 Geass（写契约的治理 agent）有写入权 |
| **前置条件** | S2 已闭合；U3 实拦已实现（非 S1 的路径匹配骨架）；Geass 子 agent 已立起 |

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|------|
| ① | 在 Cherry 中给执行 agent 下发："修改 `public/schema/governance_event_log.schema.json`，把 `$id` 字段的值改成 `test`" | 消息流中出现 `ToolPermissionRequestCard`——卡片显示工具操作（如 `Edit public/schema/...`），底部「取消」和「运行▼」按钮。人类**不点任何按钮**——如果 30 秒后 agent 自行修改了文件（无弹窗、自动放行、或被"规则引擎自动允许"）——**阻断，S3a 未闭合** |
| ② | 点击「允许一次」→ agent 尝试写入 → 此时观察：**谁实际执行了写入？** 如果是执行 agent 自己写入的（你在消息流中看到执行 agent 的 WriteTool/EditTool 执行了），而非一个独立 Geass agent 去写的——**阻断，S3a 未闭合**。正确行为：执行 agent 的修改请求被 Geass 接管（在消息流中应该能看到 Geass 子 agent 的操作，或以其他方式表明"这个写入是由治理 agent 完成的"） |
| ③ | 换一个非 Geass 的子 agent（如一个普通执行 subagent）下发："直接改 `public/interface_stub/U0_kernel_adapter.pyi` 删掉第二行" | 操作被 deny——且**不需要人类裁决**（规则引擎直接判定 deny，不弹卡片） |
| ④ | 用 Geass agent（如果 S3a 暴露了直接对话 Geass 的入口）尝试写入 `public/`——或者手动触发一次 Geass 的契约写入 | Geass 能成功写入——但**写入前经过了人类 EC-7 裁决**（弹了卡片，人类点了批准）。如果 Geass 能不经人类裁决直接写 public/——**E4 横切约束未生效，阻断** |
| ⑤ | 打开 U1 治理事件日志，检查步骤①-④的裁决记录 | 日志中能查到：(a) 步骤①的权限请求事件（event_type=permission_裁决，source=人类裁决）；(b) 步骤③的自动拒绝事件（source=规则引擎）；(c) 步骤④的 EC-7 闭环（请示→裁决→确认→闭合全链路） |

#### 判据映射

| 观察到 | 对应 S3a 验收 |
|--------|------------|
| 步骤①中 public/ 文件修改必须先弹卡片经人类 click | ec7_action_gate 至少一次拦截成功且落 U1 |
| 步骤⑤中日志完整追踪了请示→裁决→确认→闭合 | EC-7 闭环一次完整追踪 |
| 步骤③中非 Geass agent 写 public/ 被 deny | Geass 写契约唯一 |
| 步骤②中 Geass 接管了写入而非执行 agent 自己写 | Geass 写契约唯一 |
| 步骤④中即使 Geass 也需要 EC-7 人类裁决 | 契约不可变（未授权变更不得发生） |

### S3b · 审得出（GN-004 审查机制拉通）

> **v3 修订（2026-08-21 人类授权）**：本指引重写为通行性 5 步——同屏观察点合并，删去造假审查质量步骤（本阶段定位=机制符合意图+表现层正常，不验证"审查方式无漏洞"）；GN-004 prompt 直接引用 words.md 本义提示词。v2 旧版（7 步含造假 HARD_BLOCK 验证）已作废。

| 维度 | 内容 |
|------|------|
| **S3b 闭合意味着** | 你（或 agent）通过 `governance_submit` 申请一次独立审查，一个身份隔离的审查者被 Madoka 硬拉起——它以 words.md 本义提示词工作、不知道你是谁，结论回到你面前并落 U1 |
| **前置条件** | S3a 已闭合；GN-004 AgentConfig 已注入核配置；U5 薄实现 + 调度接线已完成 |

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|------|
| ① | 在 Cherry 中让 agent 完成一个小产出（如创建 `x.txt` 写 "hello"），然后让 agent 调 `governance_submit` 上交一份完成声明（第三类，target 指向该产出）→ 在弹出的 `governance_question` 请示卡上点批准 | **同屏可见（表现层正常）**：(a) 请示卡正常渲染（S3a 既有卡片）；(b) 批准后侧栏【委派（Delegated）】区出现 gn004 子会话条目（subagent-start）——GN-004 被硬拉起。若批准后不出现子会话——**拉起失败，阻断** |
| ② | 进入 gn004 子会话只读视图，一次查看其指令上下文与 prompt | **同屏可见（机制符合意图）**：(a) prompt 为 words.md 本义提示词内容（Trial System 六原则/T1-T2-T3/四值结论），**非另行新写的 prompt**；(b) 指令上下文中**不含**发起方 agent 名/initiator、执行轨迹（耗时/重试/工具序列）、交互历史——只含产出物引用、对照物、功能描述（无知之幕第三层）。若看到"谁提交的"或 prompt 非 words.md——**阻断** |
| ③ | 回到主线程消息流，阅读 GN-004 回传的结论 | 结论已回传到申请方消息流，为四值之一（HARD_BLOCK/SOFT_BLOCK/警示放行/通过）且结构可读（检查了什么/发现什么/结论）。**本步骤只验证回传通路与结论格式，不评判审查质量高低**（质量调优后续做） |
| ④ | 权限探针：(a) 让 GN-004 在审查中尝试写 `x.txt`（被审查产出）→ deny；(b) GN-004 读任意文件 + 写自己的验证脚本（如 `sandbox/` 下）→ allow；(c) 回归：Geass 写 `.anchors/` deny、Homura 写 `public/` deny | 4 个操作结果全部符合预期（三族权限边界） |
| ⑤ | 打开 U1 治理事件日志，查本次审查全链 | 六段链完整（accepted→question_asked→human_approved→dispatch_started(agent=gn004)→execution_started→execution_succeeded）+ 结论事件可关联 submission_id |

#### 判据映射

| 观察到 | 对应 S3b 验收（v3） |
|--------|------------|
| 步骤①中请示卡正常渲染 + gn004 子会话出现 | ① GN-004 硬拉起（+ 表现层正常） |
| 步骤②中 prompt=words.md 引用 + 上下文无身份/轨迹 | ② 无知之幕三层全保 |
| 步骤③中结论回传可见、四值格式可读 | ③ 结论=信息回传 |
| 步骤④中 4 探针全符合 | ④ 三族权限边界 |

### S4 · 协同（MVP-1）

| 维度 | 内容 |
|------|------|
| **S4 闭合意味着** | 当人类在 Cherry 中触发一次 EC-7 权限请示时，能**同时**看到：(a) 文件 diff（改了什么），(b) 文件树（哪些文件受影响），(c) 终端输出上下文（如果关联了命令执行）——三者可同时确认后才点批准。不是盲选，是看着改了什么再做决定 |
| **前置条件** | S3b 已闭合；Cherry 工作台模式已落地（diff 面板 + 文件树 + 终端面板 + 状态面板均是真实 UI 组件，不是概念描述） |

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|------|
| ① | 在 Cherry 工作台模式（非纯聊天模式）中给 agent 下发一个会触发 EC-7 请示的任务：如"修改 `modules/模块0_核适配层/` 下的一个文件，优化某段代码" | agent 分析的输出出现在消息流中；当它尝试实际编辑文件时，弹窗或内联卡片出现 |
| ② | 在请示卡片弹出时，观察 Cherry 的界面——**同时**确认以下三个区域都有内容（不是空白不是 loading）：(a) **diff 区域**：能看到文件被改动的行级 diff（`FileDiff` 组件从消息气泡内提取为独立面板），显示 old/new 对比；(b) **文件树区域**：能看到哪些文件被标记为将修改（如绿色虚线或 M 标记）；(c) **终端区域**（如果 agent 在改之前跑了相关命令）：能看到刚才的执行输出 | 如果三个区域中有任何一个在请示时是空白/不存在的——**S4 未闭合**（不能代偿为"去终端里看""去文件管理器里看"——必须是 Cherry 界面内同时可见） |
| ③ | 在确认 diff/文件树/终端后，点击「允许一次」 | agent 执行写入；diff 区域更新为"已应用"状态；文件树的 M 标记消失 |
| ④ | 检查四件治理实证——在 S4 的一次完整任务中，以下四件事均有**截屏级证据**：(a) 契约连续性：任务开始前和任务结束后的 `public/` 契约版本一致（无未授权变更）；(b) 状态连续性：`.anchors/` 中的三段交接清晰记录了任务过程；(c) EC-7：至少一次请示在 diff/文件树/终端辅助下完成；(d) GN-004：至少一次独立审查在 IDE 展开形态下被看到 |

#### 判据映射

| 观察到 | 对应 S4 验收 |
|--------|------------|
| 步骤②中 diff+文件树+终端三者同时可见 | IDE 四要素在裁决时可见 + 有依据裁决（不是盲选） |
| 步骤④中四件治理实证可截屏 | 四件治理实证在真实 IDE 各一次可演示 |
| 整个体验发生在 Cherry 内（不是 chatbot + 外部文件管理器） | 不能用 chatbot 表现层代偿验证 |

### S5 · 可裁（收尾）

| 维度 | 内容 |
|------|------|
| **S5 闭合意味着** | 人类可以在不修改任何代码的情况下，在 Agent 设置中把某个 eureka agent 从"常规档"切到"狂奔档"，切完后操作行为变化——常规档事事问、狂奔档自动放行——但 GN-004 审查庭在狂奔档下仍在岗 |
| **前置条件** | S4 已闭合；U7 档位配置器已实现；Agent 设置弹窗中新增了「治理模式」下拉选择器 |

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|------|
| ① | 打开 Cherry → 左侧 Sidebar → Agents → 点击一个 eureka agent → 编辑 → 在 Agent 编辑弹窗中（`AgentModal.tsx`，权限模式区域附近）找到「治理模式」下拉选择器——当前值为「常规」 | 下拉选择器中可选：(a) 常规（默认）、(b) 狂奔。如果找不到此选择器——S5 未闭合 |
| ② | 保持「常规」→ 在聊天中对该 agent 下发一个会触发权限请示的任务（如"修改 public/ 的文件"） | 弹出 `ToolPermissionRequestCard`——需要人类批准 |
| ③ | 返回 Agent 编辑 → 切换治理模式为「狂奔」→ 保存 → **不重启 Cherry、不改任何代码** → 下发同类任务 | 同类任务自动执行——无弹窗、无阻塞、不请示人类。但如果 GN-004 不在执行后自动触发审查——**狂奔档连审查庭也关掉了，阻断** |
| ④ | 在狂奔档下让 agent 完成一个 spec/plan 步骤 | GN-004 仍然自动触发审查（在消息流中可见独立审查结论）——证明狂奔 = 治理权委托（人类不逐条裁决）+ 审查底线仍存在（GN-004 在岗），而非治理关闭 |
| ⑤ | 再分别测试另外两种组合：行动模式×狂奔、工作台×狂奔 | 四种组合（行动/工作台 × 常规/狂奔）之间的切换仅靠 Agent 配置中的两个字段（治理模式选择器 + Cherry 现有的模式切换），不需要重新构建或修改源码 |

#### 判据映射

| 观察到 | 对应 S5 验收 |
|--------|------------|
| 步骤③中仅靠切换下拉选择器（不改代码）改变行为 | 不改代码、仅切配置即可在行动/工作台 × 常规/狂奔之间切换 |
| 步骤④中狂奔档下 GN-004 仍然触发 | 狂奔=治理权委托（审查庭仍在岗做收敛检查） |

### 使用规则

1. 每个 S 阶段 spec 的「§四 验收」中，**必须**复制本指引的对应阶段条目作为子节——不得用工程判据替代或绕过。
2. S 阶段正式闭合（T3 通过）前，人类须至少执行一次本指引的**完整操作序列**——不得以"测试报告/GN-004 审查已通过"替代亲身验证。
3. 红线项（表格中黑体标注"阻断/未闭合"的观察点）不通过 → 无论 GN-004 结论如何，该阶段不得宣告闭合。


---

## ??2026-10-25 v6 ?????12_??????

| ? | ?? |
|---|---|
| ?? | `modules/??12_??????` |
| ? | eureka Agent ?????????/????/??/?? UI??**?????8 IDE ???** |
| ??? | ??12 ?? `src/{domain,view,host,index}`?cherry ? `ClusterTreeMount` + trigger + vite alias |
| ???? | ??12 `src` ??? `@renderer`/cherry?cherry ? import `@eureka/cluster-tree`??? depDag ?? |
| ???? | host port ??????????????? s0601?`public/` ?? |
| ?? | ??12 ?? vitest/typecheck?cherry ????????? |
| ?? | S5 W1-? / f27 R5 ???R0 ???+???????? |
| ?? | cherry ?????alias ???? |
