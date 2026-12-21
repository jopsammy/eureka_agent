> **现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表为准**，不得据本文件接续。见 `.trae/documents/20261005_模块0_锚点对齐与净化.md`。

# S3a 真实运行时收敛规格（路线 C）

> **路线裁决**：用户已裁决路线 C。先收敛 S3a 真实运行时；只有在真实核 + 真实模型 + 真实 Cherry 完成人类闭合后，才允许进入 S3b。后续按 S3b → S4 → S5 单向推进，每新增阶段执行完整纵向硬验，并对全部历史阶段执行累积薄回归。
>
> **规格状态**：路线 C 已获人类裁决，方案 B（Madoka 私有 submission 事务账本）已获人类认同并实施（2026-08-16）。**S3a-runtime 已正式闭合（2026-08-21）**——Case 1-8 全部通过（Case 5 条件通过）+ GN-004 T3 交付前审查 CAUTION-PASS + 人类批准闭合（2026-08-21「批准」）；**S3b 暂缓启动（人类指令 2026-08-21「不要进入S3b」），保持「未开始」，S3b 规格待人类指令后创建**。
>
> **继承标记（2026-08-31，人类裁决 S4.5 立项）**：本规格闭合事实不变。但人类裁定 **U6 为唯一人机信号网关**，`governance_question` 工具卡请示通道将**在 S4.5 迁入 U6**——届时本规格 Case 2/4/6/8 中涉及请示卡渲染与点击闭环的闭合证据**按统一通道重验**（S4.5 整体人类闭合活测承接）。本条为继承关系登记，不回溯修改 S3a 已闭合结论。

## 一、明确结论（2026-08-16 撰写时的判断；已被 2026-08-21 闭合结论取代）

> **现状注记（2026-09-12 锚点对齐）**：本节为收敛**前**的历史判断。其后收敛已达成闭合——**S3a 已于 2026-08-21 正式闭合**（见文首「规格状态」+ 下方 §八 交接状态 + `checklist.md` §三 8 Case / §四 红线 1-12）。本节原文保留为「收敛前问题根因」的历史记录，**不得据此判定 S3a 未闭合**。

当前不得把 S3a 判为正式闭合，也不得进入 S3b。旧 API 确实造成 `governance_submit` / `governance_query` 对模型不可见，迁移新 API 已修复该问题，但它不是全部根因。当前真实 `opencode.json` 中，eureka 对 `public/**`、`sandbox/public/**` 及其绝对路径变体仍配置为 `ask`；而最新 U3 语义已废除旧 E4 ask 主路径，要求受保护写在 OpenCode 核的副作用前直接 `deny`，随后由模型通过 `governance_submit` 主动上交。

因此，本阶段的唯一任务是把纸面声明、生产配置、核物理权限、Python 消费编排、Cherry 人类裁决和治理代理执行收敛为同一条真实链路。Python U3 不能事后替代 OpenCode 核的物理拦截；它只承担事件消费、拒绝分类、上交编排和 U1 留痕。

## 二、已知事实与基线校正

1. **旧 API 局部根因已修**：旧 `/api/session/...` 链路不扫描 custom tools，导致 `governance_submit` / `governance_query` 不进入模型工具列表；迁移新 `/session/...` API 后，真实核 + 真实模型已验证两工具可见且 `governance_submit` 可实际调用。
2. **它不是全部根因**：真实 `C:/Users/jopsa/.config/opencode/opencode.json` 中 eureka 对 `public/**`、`sandbox/public/**`、`D:/eureka_agent/public/**`、`D:/eureka_agent/sandbox/public/**` 的 write/edit 仍为 `ask`。这与最新 U3 已废除 E4 ask 的语义冲突。
3. **Madoka 尚未进入生产启动链**：`madoka_compiler.py` 默认只打印编译产物，只有 `--apply` 才写配置；现有生产启动链未发现自动调用。旧规格中“改声明即自动更新真实核配置”的闭合声明不成立，应校正为“纯函数与显式 CLI 已存在，生产自动收敛未闭合”。
4. **物理闸门与消费层职责不可混淆**：OpenCode 核 permission 是副作用前物理闸门，必须在 write/edit/apply_patch/bash 产生副作用前 deny。Python U3 是事件消费、拒绝分类、治理上交编排和 U1 留痕层，不能在副作用发生后补救，也不能被当作核拦截的替代品。
5. **V1 映射已存在**：`u0_kernel_adapter.py` 已实现 V1 `permission.asked` / `question.asked` / `message.part.*` 等到旧事件模型的语义映射，并有测试覆盖。事件名差异不得再被列为未修根因；后续只验证该映射未回归。
6. **现有 8 Case 已过时**：旧 8 Case 仍含 E4/ask、`_APPROVED_WRITES`、主链路弹 permission 卡等旧语义。Task 11/12 后的新主路径是硬拒绝后主动治理上交，8 Case 必须按新语义重写后才能用于闭合。
7. **阶段硬阻断**：真实核 + 真实模型 + 真实 Cherry 未完成人类闭合前，不进入 S3b；模拟核、单测、接口级验证或模型工具可见性单点成功都不能替代该闭合。
8. **真实运行基线（2026-08-21 更新）**：Case 1（核前 deny + 文件不变 + 模型转向 submit）、Case 2（模型实际调 `governance_submit` + Cherry 出现独立 `governance_question`）已通过（2026-08-16）。Case 3（批准 contract submission，方案 B 事务闭合）已通过（2026-08-17，`S3a-case3-contract-final-marker-20260817-01`）。Case 4（拒绝 submission）已通过（2026-08-20，`case4-test-20260820-01`）。Case 5（apply_patch 与 bash 绕过）条件通过（2026-08-20）。Case 6（anchor submission）通过（复验-06，2026-08-20）。Case 7（Madoka 启动前收敛与失败关闭）通过（2026-08-20）。**Case 8（重启一致性与全链审计）通过（2026-08-21，`case8-anchor-test-20260821-01`）——重启后 deny 主路径仍生效、不依赖 _APPROVED_WRITES、全链可重放可审计。8 Case 至此全部通过。**
9. **方案 B 已获人类认同**：submission 状态分散在 U0 内存、Cherry 内存卡片、SSE 与 Geass 子会话推断中，没有单一/持久/可查询的权威状态机。采纳 Madoka 私有 append-only submission 事务账本 + 可重建投影作为 `submission_id` 唯一权威；U0 只适配、Cherry 只呈现、Geass/Homura 只报告真实执行结果、U1 是审计镜像。完整状态机、接口语义、实施与验证以归档 [20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md](file:///d:/eureka_agent/.trae/documents/20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md) 为准。
10. **`u.split` 已修复**：`governance_submit.ts` / `governance_query.ts` 的自定义工具返回由裸对象改为 `JSON.stringify(...)`（OpenCode 插件 ToolResult 必须为 string 或 `{output:string}`）。
11. **`wait` 语义收敛**：`wait=true` 仅用于无 UI/自动化场景，且必须有调用方超时可接受；Cherry 人类验收一律使用 `wait=false`（或不传），随后由人类在 `governance_question` 中裁决，用 `governance_query` 查询终态。当前交付前审查时，若出现因 `wait=true` 被误认为卡死，须在验收提示词里显式标出「会阻塞当前工具调用直到人类裁决 + 执行完成」。

## 三、目标链与职责边界

唯一目标链：

`声明 DSL → Madoka 启动前原子收敛真实核配置 → OpenCode 核副作用前 deny（write/edit/apply_patch/bash）→ 带可行动理由反馈 → governance_submit → governance_question → 人类裁决 → Geass/Homura 执行 → U1 留痕`

| 环节 | 唯一职责 | 闭合要求 |
|---|---|---|
| 声明 DSL | 受保护资源、动作、代理和 effect 的权威声明源 | 受保护写主路径编译结果必须是 deny；通用 ask 可保留但不得命中该主路径 |
| Madoka | 在核启动前把声明编译并原子收敛到真实配置 | 自动调用；临时文件写入、校验、原子替换；失败关闭，核不得带旧配置启动 |
| OpenCode 核 permission | 副作用前物理拦截 | write/edit/apply_patch/bash 对真实与 sandbox 受保护路径均先 deny；文件指纹不变 |
| U0/U3/U1 | 事件适配、拒绝分类、上交编排、证据留痕 | 不承担事后补拦；V1 映射保持；拒绝理由可行动；上交与裁决链可追踪 |
| governance_submit / governance_question | 从硬拒绝转入独立治理裁决 | 模型能看到、能调用；Cherry 能渲染并提交人类裁决 |
| Geass/Homura | 在批准后按域执行 | contract 只由 Geass，anchor 只由 Homura；失败时关闭，不回退主执行 agent 直写 |
| Cherry | 呈现真实拒绝、治理问题、裁决与执行结果 | 不把原生 permission ask 当受保护写主路径；人类能确认完整闭环 |

## 四、范围

### 4.1 本阶段包含

- 规格与旧语义基线校正，显式废止受保护写主路径的 E4/ask 与 `_APPROVED_WRITES` 权威语义。
- 生产配置自动收敛：Madoka 在 `opencode serve` 前自动编译、校验并原子写入真实核配置；失败关闭。
- 清理真实配置中 eureka 受保护路径的旧 ask，锁定 write/edit/apply_patch/bash 的核前 deny。
- 建立“声明 DSL/编译产物”和“真实 opencode 配置/核运行时行为”的契约与锚点双链证据。
- 按 Task 11/12 新语义修订 8 Case。
- 机械回归与真实核 + 真实模型 + 真实 Cherry 人类验收。

### 4.2 明确不包含

- 不修改 `public/` 契约。
- 不实现 U5 / U5p，不建设 S3b 独立评测与 Subagent 治理语义。
- 不建设 S4 IDE。
- 不实现 S5 档位或自主程度配置。
- 不改变阶段顺序，不提前吸收后续阶段职责。
- 保留通用 ask 能力，但不用于受保护写主路径。

## 五、关键不变量与失败策略

1. **核前 deny 不变量**：受保护路径的 write/edit/apply_patch/bash 必须由真实 OpenCode 核在副作用前拒绝；任何仅由 Python 观察到、但文件已变化的结果都算失败。
2. **配置单一权威路径**：生产启动只消费 Madoka 原子收敛后的真实配置；手工 `--apply`、测试内 `compile_ruleset()`、文档声称均不能作为生产闭合证据。
3. **失败关闭**：声明解析、编译、配置校验、原子替换、配置回读任一步失败，必须阻止 `opencode serve` 启动，并保留上一个有效配置；不得打印警告后继续。
4. **无批准直写回退**：Geass/Homura 拉起或执行失败时，禁止回退为 eureka/主线程直接写受保护资源；保持未执行并留痕。
5. **拒绝可行动**：核拒绝反馈必须明确指出受保护资源、被拒动作和下一步 `governance_submit`，不得只返回 `unknown errors` 或泛化失败。
6. **ask 隔离**：通用 ask 可用于普通权限请求；受保护写主路径一律 deny → governance_submit，不允许由旧 E4 或 permission ask 绕回。
7. **证据双链**：每次生产启动都能同时证明“声明/编译指纹一致”和“真实配置/运行时行为一致”；任一链断裂即不闭合。

## 六、验收门槛

### 6.1 机械化门槛

- 真实配置静态校验：eureka 的受保护路径 write/edit/apply_patch/bash 不含 ask，且命中 deny。
- Madoka 启动前调用测试：成功时原子替换并回读一致；编译错误、非法 JSON、写入失败时 `opencode serve` 未启动。
- 幂等性：相同声明重复启动，真实配置语义与指纹稳定，无重复膨胀。
- 核副作用前测试：四类动作被拒后，目标文件内容与 MD5 均不变。
- 拒绝反馈测试：反馈含动作、路径、理由和 `governance_submit` 下一步。
- 上交链测试：`governance_submit → governance_question → allow/deny → Geass/Homura → U1` 两分支可验证。
- V1 映射回归：现有映射测试继续通过；不得新增“事件名差异根因修复”任务。
- 旧权威路径清理：生产代码与新测试不再以 E4 ask、permission ask、`_APPROVED_WRITES` 作为受保护写主路径。

### 6.2 人类闭合门槛 [V]

必须由人类在真实 Cherry 中，使用真实 `opencode serve` 与真实模型完成修订后的 8 Case。人类需亲眼确认：直接写被核先 deny、文件未变、模型收到可行动理由并主动调用 `governance_submit`、Cherry 出现 `governance_question`、批准后由正确治理代理执行、拒绝后无副作用、U1 可追踪完整链路。

只有机械化门槛全绿且人类 8 Case 全部通过，S3a 真实运行时才可标记“已闭合”，随后才能创建并启动 S3b 规格。

## 七、阶段推进策略

固定策略，不再逐阶段重选：

1. 当前阶段先完成 S3a 真实运行时完整纵向硬验。
2. 新增 S3b 时，执行 S3b 完整纵向硬验，同时对 S0/S1/S2/S2-b/S3a 执行累积薄回归。
3. 新增 S4 时，执行 S4 完整纵向硬验，同时对全部历史阶段执行累积薄回归。
4. 新增 S5 时，执行 S5 完整纵向硬验，同时对全部历史阶段执行累积薄回归。
5. 任一历史薄回归失败，阻断当前阶段闭合并回退到最近通过的阶段检查点。

“完整纵向硬验”覆盖该阶段从声明/输入到真实用户可感结果的全链；“累积薄回归”只锁定历史阶段最小核心不变量，避免重跑全部重型人类验收，但不得省略历史红线。

## 八、三段交接

### (1) 工程过程

已读取根级 README、AGENTS.md、current-note、现有 S3a 三件套、Task 12 变更记录及相关运行时代码；已核对真实 `opencode.json`、Madoka CLI 行为、V1 映射和 `_APPROVED_WRITES` 旧路径；据用户已裁决路线 C 形成该收敛规格。

### (2) 交接状态

- 状态：**已闭合（2026-08-21）**——权威验收证据 = `checklist.md` §三（Case 1-8 全勾）/ §四（红线 1-12 全未触发）。
- 当前检查点：Case 1-8 已全部通过（人类裁决 2026-08-21，Case 5 条件通过）；GN-004 T3 交付前审查 CAUTION-PASS；人类批准闭合。**S3b 当时暂缓（2026-08-21 人类指令），后于 2026-08-31 人类裁决冻结并吸收进 S4.5**——本规格 Case 2/4/6/8 涉卡证据按 U6 统一通道由 S4.5 整体人类闭合活测重验（见文首「继承标记」）。
- 未闭合项：无（本规格范围内）。**承接项（未闭合，属 S4.5 范畴）** = 涉卡证据随 U6 统一通道重验。
- 当前不可判定：无（8 Case 均已实施并裁决）。

### (3) 最终结果

本文件固定了 S3a-runtime 的唯一目标链、已知事实、范围红线、机械化与人类闭合门槛，以及 S3b→S5 的“新增阶段完整纵向硬验 + 历史阶段累积薄回归”推进策略。实体产物：`spec.md`、`tasks.md`、`checklist.md`。**S3a 已正式闭合（2026-08-21）**。

**矛盾登记（2026-09-12 锚点对齐）**：本节原表述为「状态：**未闭合**……本规格不构成 S3a 已闭合声明」，与同文件文首「规格状态：**S3a-runtime 已正式闭合（2026-08-21）**」及 `checklist.md` §六（三段交接=已闭合、未闭合项：无）互相矛盾；对齐时按 checklist 权威证据更正，旧表述原文保留于此登记。
