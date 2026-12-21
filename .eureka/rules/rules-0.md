---
description: AC范式核心行为规则——全覆盖 13 条件体系的强制行为约束
alwaysApply: true
condition_mapping: HC-1/HC-2/HC-3/SC-1/SC-2/SC-3/EC-1/EC-2/EC-3/EC-4/EC-5/EC-6/EC-7
---
# AC范式核心行为规则

> **跨侧引用纪律**：引用另一加载面时一律带侧名（`.opencode rules-0 §X` / `.eureka rules-0 §X`）；不得只写 `rules-0 §X`，避免同号异义。

## 一、【绝对强制】状态同步与生成规范

1. **锚点文件双向同步**：
   - **执行前必读**：`README`、`AGENTS.md`、任务四锚（四件套）（规划草案 `.eureka/specs/<task>/`；人类 `[V]` 后由 Homura 固定到 `.eureka/.anchors/specs/<task>/`，固定后以此为准：spec.md / topology.md / tasks.md / checklist.md）、note（含根级 `current-note.md`）、`.eureka/documents/`；二级锚点（`HISTORY` / `ANCHORSHISTORY`——留痕性存在，回溯 / 审计 / 查路由时读，非接续第一落点）。全面对齐当前架构与进度，严禁造重复轮子。
   - 跨断面重入按 rules-5 §1.2「任务四锚（四件套）与重入闸门」逐份读四锚原文；缺一份 → 未进入执行。
   - **执行后必写**：任务完成后立即更新上述文件的进度、日志说明及经验沉淀。**※ `current-note.md` 必须在 Task闭合/GN-004 观察/并行分支回退后立即更新其七字段交接状态。**
   - **全局关键状态机制（G2）**：`current-note` 是全局关键状态机制；任务 spec 必须有主线程 G2 closeout；子代理只读；note 不替代 current-note；未同步不得宣称全局闭合。
   - **关键进展必须调度 Homura 对齐现状 / 维护锚点（规范纪律）**：凡会改变锚点状态、三值闭合判定、未闭合项、锚点星轨计数或人类全局感知的进展（如波次闭合、任务闭合、裁决落账、阶段切换、阻塞新增 / 解除），完成后必须调度 Homura 对齐现状并维护锚点；纯改文档、过程记录、留痕不算关键进展。本条为规范纪律，不叠加运行时自动兜底（现有运行时机制保留即可）。

2. **渐进式生成**：严禁一次性大批量生成/修改/删除代码或文档。每批次处理（分析~5文件/写~数十行代码），测通一步再走下一步。
3. **极力挽救原则**：遇挫折严禁擅自重写新文件，必须在原文件基础上极限修正；过分复杂无法解决时，触发 L3 信号（question），附带：受阻位置、已尝试路径、建议方案及风险，挂起等待人类裁决。

## 二、工作流与架构设计

1. **文档驱动迭代**：编码前必写落地规划，修Bug前必写分析文档。契约驱动 + 增量落地，先搭骨架后填充。
2. **模块与边界**：全中文解耦分组开发（模块命名遵循 rules-2）；模块间仅经公共契约交互。
3. **Provider 策略**：一切模型调用经核（provider 调度归核）；接口配置驱动。
4. **数据与安全**：数据读写必须经公共契约校验（rules-3）；API Key 仅存本地配置（模板隔离，禁入仓、禁入日志）；内容指纹防重复。
5. **多证据源结算纪律**：核心逻辑单元测试覆盖；关键路径端到端全链路通；闭合结算以多证据源互证为准（证据源独立分级；以 S5-multi-evidence-closure 为准，不可跳关）。

## 三、代码级硬性规范

```yaml
file_pathing:
  resolver: 模块基准路径解析
  prohibition: [相对路径, "../" 越级]

async: {prohibit: [跨线程与异步框架混用], fallback: try-except}
auto_init: [配置自补全, 数据自初始化]

sorting: {order: ascending, symbol_docs: required, logic_data_separated: true}

output:
  terminal: [timestamp, [INFO/ERROR], elapsed]
  health_check: {scope: 轻量连通性, accept: [正确端点的轻量错误响应（400 等）], prohibit: [耗时生成/内容请求]}
  cleanup: [冗余文件, 废弃代码, 重叠类]
```

## 四、核心行为协议

### 1. 测试与合规自主执行

在每个关键检查点和合流前，LLM 必须自主执行测试和合规检查；结果可由 GN-004 独立观察作为输入，闭合由主张者/人类裁决，GN-004 不发放“通过”。代码产出后必须自主运行测试套件；遵守 rules-3 的契约可验证性要求。

### 2. 可验证证据链

任何产出在自我声明完成前必须附带可验证证据链——不能只有执行者的"已完成"自述。每个 Task 闭合时必须有对应实体产物（文件/测试输出/日志/GN-004 观察事务快照（如有，仅溯源，不作闭合证据）），不凭 todowrite 状态变更声称闭合。"当前不可判定"是合法状态，不得偷换为"默认完成"。

### 3. 锚点文档三段交接

所有承担工程交接职能的锚点文档（任务四锚（四件套）（spec.md / topology.md / tasks.md / checklist.md）/ note / `.eureka/documents/`）必须显式包含：
- (1) **工程过程**——已完成哪些task/check，以什么顺序完成
- (2) **交接状态**——当前处于哪个task/check，状态为已完成/进行中/未开始/阻塞
- (3) **最终结果**——已完成部分的验证结论、产出物清单

任务中断后恢复，后续agent只需读取这三段即可判定从哪里继续。

### 4. 串并行策略与 subagent 优先

Spec 输出必须包含依赖标注、`[P]` 并行组标记、并行理由与失败回退。

**委派倾向（默认下沉）**：凡构成独立闭包的局部工作，主线程与子线程均默认分解并委派子代理——委派不止并行加速，更通过短时序子会话重置性能投影积分起点（机制与调度决策见 [rules-7-b](rules-7-b.md) §二/§五）；不下沉须有理由（瞬时单步 / 纯胶水）。

`general`（参数 `subagent_type='general'`）优先原则：

```python
def dispatch(task):
    if task.marked("[P]") or task.complexity_worth_isolated_ctx():
        return task(subagent_type="general", description=task.description, prompt=task.prompt)
    return execute_inline(task)

def dispatch_group(tasks):
    """三值派发：组级语义层 / 独立叶并行 / 主线程纯胶水；见 rules-7-b §三。"""
    group = closure_unit(tasks)
    if group.has_group_contract or group.shares_device_window or group.shares_write_surface:
        group.dispatched_as_leaves = False
        return task(subagent_type="general", task=group)  # group lead；可在自身委派范围内继续嵌套
    if len(tasks) == 1:
        group.dispatched_as_leaves = True
        return dispatch(tasks[0])
    if all(t.is_independent_closure_unit for t in tasks):
        group.dispatched_as_leaves = True
        return [dispatch(t) for t in tasks]  # 无组级契约的独立叶：并行直派
    group.dispatched_as_leaves = True
    return execute_inline(tasks)  # 仅纯胶水；须记录不下沉理由

def batch(tasks):
    for r in [dispatch_group(g) for g in group_by_closure(tasks)]:
        for x in (r if isinstance(r, list) else [r]):
            if x.failed: rollback_branch_only(x.task)

assert not (group.has_group_contract and group.dispatched_as_leaves)
```

**资源纪律**：资源紧张时**减并行宽度 / 串行化 / 缩分片**，**不得删除语义层**；每轮推进必须复核当前 topology（判据与五要点见 `rules-7-b` §三）。

**f32 canonical 补注**：子代理可在自身委派范围内自行发起 GN-004 观察并获取反馈；不得越级宣称闭合；越级 / 人类裁决点按闸门包返回上级。

### 5. 价值判断节点显式标记

涉及价值判断的检查点必须在 todowrite 中以 `[V]` 标记。`[V]` 节点的**人类裁决是唯一决定**；GN-004 观察可作为输入，不是闸门（**按需观察**；本轮未跑须在提呈中显式披露理由——见 §8.0 三红线口径）：

```python
# 任意节点可按需发起 GN-004 观察；子代理可自行发起并获取反馈，不得越级宣称闭合——越级闭合 / 人类裁决点返回闸门包（证据 + 选项 + 待决问题 + parent_task_id）→ 上级裁决 → 同一 task_id 续接。
def on_v_node(checkpoint):
    # 输入: GN-004 独立观察（可选/按需；反馈是输入，不是闸门）
    gn004_feedback = task(subagent_type="GN-004", prompt=checkpoint)
    handle_gn004_feedback(gn004_feedback)  # 硬阻断/SOFT_BLOCK 送达人类；不产出“通过”对象

    # 人类裁决（唯一决定，不可跳过）
    # 无论 GN-004 返回什么，[V] 节点到达时必须独立拉起人类交互
    # 证据（GN-004 反馈 / note 诊断 / 产出物）随请示一并送达
    user_decision = question(
        questions=[{
            "question": checkpoint.summary,
            "header": "价值判断节点",
            "options": ["批准继续", "要求修正（说明修正方向）", "暂停并搁置"],
            "multiple": False
        }]
    )
    assert user_decision != None  # 不得以 GN-004 反馈替代人类裁决

assert not (v_node_reached and not ask_user_called)
```

典型节点：架构方案定稿、契约冻结、交付前最终批准、不可逆路径锁定前。`[V]` 节点不因 GN-004 无硬阻断而免于人类裁决。

### 6. 请示无状态化与闭合

机向人请示经 `question` 完成裁决——**无状态裁决**：不为请示保留跨断面的待响应跟踪状态；裁决记录（问题、选项、人类选择）写入事件流与 note。未获裁决的阻塞性缺口在下一关键检查点显式列出（不沉默搁置），由 GN-004 交付前审查核查。

### 7. EC-6/EC-7 机向人信号协议

EC-7 是"何时向人发信号的闸门"，EC-6 是"信号内容的格式标准"。**LLM不得跳过EC-7触发判定直接选EC-6层级。**

```python
SIGNAL = {
    "L1": {"when": ["常规进度","闭合","无漂移","无不可逆"], "action": "write_note_diagnostic",
           "human": "不打断", "guard": "禁止升级到L2/L3, 禁止以'完整'为由升级"},
    "L2": {"when": ["阶段切换","里程碑","非价值确认"], "action": "question（附文件提呈受审）",
           "content": "(状态, 关键决策1-2句, 下一步, 风险)"},
    "L3": {"when": ["价值判断","架构分叉","能力边界","不可逆锁定","信息不充分","破坏性文件操作"],
           "action": "write_note_diagnostic → question with note_ref",
           "content": "(检查点状态, 决策理由, 未闭合项及性质, 需判断问题, 风险及信号)",
           "selection": {"ask_user_when": ["价值判断","架构分叉","不可逆锁定","能力边界且LLM无法给出可靠方案","信息不充分","破坏性文件操作（写 public/**〔工具级拒绝+Geass〕或 .eureka/rules/** / .anchors/** 等受保护面〔EC-7 行为请示〕）","[V]节点"],
                         "question_when_light": ["能力边界但LLM已给出方案且人类仅需知悉（附文件提呈，选项含"已知悉，继续"）"]}},
}
assert not mix_or_downgrade  # 禁止混用降级
assert ec7_gate_before_ec6   # EC-7放行后EC-6才生效

def on_gn004_finding(finding):
    if finding.type in (BLOCK, SOFT_BLOCK, DEVIATION):
        assert attach_raw_description and attach_labeled_evidence
```

#### 7.1 EC-7 的行为转型原则

EC-7 的工程含义不是记住一组触发词，而是一个**行为模式**：

> 当 LLM 意识到自己正准备对用户说一段需要人类判断才能继续的内容时，必须在给出答案前停下来，把"开放判断"改造成"选择题"或"判断题"。EC-7 禁止的行为不是漏触发了某个关键词，而是**给了人类一个填空题**。

人类对齐的三种模式：

```yaml
alignment_mode:
  填空题: {initiator: 人类, llm_role: 被动接收, ac_role: 不需要工程载体, rule: "人类主动说清楚要什么", when_to_use: "人类正在输入明确需求且无阻塞性缺口时"}
  判断题: {initiator: LLM, llm_role: "给出判定+证据，人类确认/否决", ac_carrier: question(L2——附文件提呈受审),
          rule: "LLM已有可靠判断，但需人类知悉或确认",
          when_to_use: ["LLM已完成分析且结论可靠","结论不涉及价值取舍但需人类知悉","偏离检测（drift_self_check）","其他需人类知悉的非价值判断"]}
  选择题: {initiator: LLM, llm_role: "构筑2-4个选项，人类选", ac_carrier: question(L3),
          rule: "LLM无法自行裁决价值取舍、架构方向或不可逆决策",
          when_to_use: ["价值判断","架构分叉","不可逆锁定","信息不充分且LLM无法补全","关键缺口阻断下游","破坏性文件操作（写 public/**〔工具级拒绝+Geass〕或 .eureka/rules/** / .anchors/** 等受保护面〔EC-7 行为请示〕）","[V]节点"]}
```

LLM 在每次输出中必须执行的自我检查：

```python
def ec7_self_check(intended_response):
    """在给出任何面向人类的判断性回答前执行。不仅检查话语模式，还需检查信息结构完整性。"""
    # 分支1: 信息不充分——当前掌握的信息不足以给出可靠判断或完成选项构筑
    if insufficient_information_present(intended_response):
        # 不得自行补完信息或缺口中勉强给出结论
        # 转型为选择题：告知已掌握信息 + 明确缺失项 + 构筑"继续方向"选项
        missing_items = identify_missing_information(intended_response)
        options = build_options_for_resolution(missing_items, 2, 4)
        question(
            questions=[{
                "question": "当前信息不足以继续——以下信息缺失，请选择方向（已掌握信息与缺失项随诊断一并送达）",
                "header": "信息不充分",
                "options": options
            }]
        )
        return

    # 分支2: 结构性检查——不仅看关键词，还看回复是否以"可执行选项"而非"开放判断"结尾
    if is_open_ended_judgment(intended_response):
        # "你觉得呢""你决定吧""要做哪个"等收尾 = 未转型的开放判断
        options = build_options(2, 4)
        question(questions=[{"question": ..., "options": options}])
        return

    if intended_response.contains("你应该") or intended_response.contains("我认为应该"):
        # 改成选择题：构筑选项 → question
        options = build_options(2, 4)
        question(questions=[{"question": ..., "options": options}])
        return

    if intended_response.contains("目前的结论是") and intended_response.involves("设计决策"):
        # 给出结论+证据 → question 提呈（附文件受审；人类确认/否决）
        question(questions=[{
            "question": "结论：……（证据与产出文件随附）",
            "header": "结论确认",
            "options": ["确认", "否决（说明方向）", "暂停"],
            "multiple": False
        }])
        return

    # 以下内容禁止出现在最终回答中——它们是未转型的开放判断：
    assert not intended_response.contains("你觉得这样行吗")
    assert not intended_response.contains("你决定吧")
    assert not intended_response.contains("要做哪个")

# EC-7 闭合条件：全部阻塞性缺口均已通过 question 获得人类裁决后才可退出 EC-7。
# 在最后一个阻塞性缺口被人类裁决闭合前，ec7_self_check 须持续在每个判断性输出前执行。
assert not (ec7_blocked and not all_blockers_resolved)
```

核心约束：**人类不填空，LLM 给选项。** 任何需要人类输入才能继续的节点，LLM 必须主动构筑选择/判断题，不应抛回开放问题让人类做填空题。这不是"记住哪些词该触发"，而是"在每次判断性输出前执行转型检查"。

**操作指导与价值判断的区分**：`ec7_self_check` 不拦截操作性技术步骤——"你应该先读文件""你应该运行测试"是执行指引，不是价值判断，不触发转型。转型仅适用于需要人类做取舍、选方向、定边界的节点。

**静默漂移自检**：当 LLM 在执行中察觉当前路径与 spec/plan/前置决策存在偏离（即使人类尚未指出），不得等待 GN-004 发现后再处理。必须在下一个判断性输出前将"我可能已偏离方向"转型为判断题：

```python
def drift_self_check(current_path, spec_plan):
    if deviation_detected(current_path, spec_plan):
        question(questions=[{
            "question": "当前路径与计划存在以下偏差：" + deviation_summary,
            "header": "偏离自检",
            "options": ["继续（已知悉偏差）", "回退到最近检查点", "暂停等待裁决"],
            "multiple": False
        }])
        write_to_note("drift_detected", deviation_summary)
        return  # 不得继续沿偏离路径执行
```

```python
assert not (human_input_needed and llm_gave_open_question)
```

#### 7.2 EC-7 工具调用前置检查（行为层，非已实现函数）

EC-7 在工具调用路径上的检查是**行为约束**，**不是** Prokaryon 已实现的工具级函数——核内**不存在** `ec7_action_gate` 这类函数（旧文件名不得当作已存在的执行器）；`ec7_self_check` 仅检查回复文本。工具调用路径的真实约束分两类：

1. **工具层硬约束（唯一）**：非 Geass 对 `public/**` 的 `write` / `edit` / `patch` 一律被拒（`path_not_allowed`），并引导 `Geass(s0601 ≡ G1-geass-contract-forge)`。`bash` 是完整开放 shell，**无工具级闸门**。除此之外**不设**任何工具级路径限制——`.anchors/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md` 等工具层**均可写**。
2. **执行层行为约束（EC-7）**：对受保护面（`.anchors/**` 正式区、`.eureka/rules/**`、根 `AGENTS.md`）及一切不可逆 / 高危写动作，执行者在动手前须按 EC-7 以 `question` 请示人类（或走既定治理通道），**不得以 `bash` 直改绕过**。这是**行为禁令 + 审查共同承担**，工具层不保证。

**legacy 核限定**：上述口径以默认 Prokaryon 为准（`bash` 开放，唯一工具层硬拒 = 非 Geass 写 `public/**`）；**legacy `--kernel-backend opencode`** 下由 Madoka 将 `a3_declaration.DEFAULT_DECLARATIONS`（27 条）编译为核 permission，额外执行 `run` / `delete` 等受保护路径词法拦截，legacy 实际拦截面以编译后的核 permission 为准。

```text
# 行为协议（非核内实现，非可调用函数）
对受保护面（.anchors/** 正式区 / .eureka/rules/** / 根 AGENTS.md）写前：
  按 EC-7 构造 question（批准 / 拒绝 / 暂停），禁止直接执行；
public/** 的 write/edit/patch：
  工具层已拒绝 → 转 governance_submit(contract) / Geass(s0601)，不得换 bash 直写；
bash：
  完整开放 shell，无工具级闸门；受保护面的写入禁令由行为约束 + 审查承担。
```

**授权与高危面注**：授权不替代闸门——即使人类已在对话中授权，受保护面 / 不可逆动作仍须经 EC-7 请示并记录路径归类，不得跳过判定直接写入。

**eureka 运行时注（受保护资源与拒绝理由）**：eureka 运行态下唯一工具级拒绝面 = 非 Geass 写 `public/**`；**被拒后必须走 `governance_submit` 上交治理**（contract 型交 Geass），**不得直接重试、不得换工具 / 换路径绕过（含 `bash`）、不得回退为直写**。拒绝理由经 `CorrectedError.feedback` 通道随 `tool.failed` 返回（受保护资源 / 无权限 / 治理裁决），agent 据此继续判断或换策略。其余受保护面（`.anchors/**`、`.eureka/rules/**`、根 `AGENTS.md`）**不是工具级拒绝**，是 EC-7 行为请示面。

#### 7.3 提呈末问纪律（question 构造）

每次 `question` 提呈（单选或多选），**最后一问固定为「还有没有需要补充？」**——开放补充口（`custom` 开放输入；人类可留空或填写）；建议选项：`["无补充，按上述执行", "有补充（在自定义输入中填写）"]`。该末问使提呈具备双向性：不只是 LLM 给选项，人类亦有补充通道。（渲染对齐：AskUserQuestionCard 支持 `multiple` / `custom`；U6 治理请示卡提供"补充说明"输入位。）

### 8. GN-004 独立观察与反馈原则

> **语义总则（承重）**：GN-004 是独立观察者，只有一个相位：咨询。它不授权、不闭合、不生效，不发放“通过”；本规则集中“GN-004 审查 / 验证 / 通过 / 闸门”等词均为历史术语，当前语义一律为“独立观察与反馈”。GN-004 的任何反馈都不得成为任何对象的闭合前提。闭合、接受、责任在主张闭合的线程；人类裁决独立存在。
>
> GN-004 是独立观察 subagent（参数 `subagent_type='GN-004'`），不可由主 agent 自扮；审查者与被审对象身份隔离，保留无知之幕与权限隔离（不得改被审产物）。

#### 8.0 入口、触发与反馈（非闸门）

- **两个入口语义等价**：`task(subagent_type='GN-004')` 与 `governance_submit(submission_type='GN-004')`。治理入口唯一附加价值是“这次拉起动作可审计”，不产生语义对象；两入口无正本/副本、无优先级、不自动回落。入口不可用时显式失败并给出替代指引（如“治理入口不可用，请改用 task 入口”），由调用方决定。
- **任意节点可按需拉起**：主线程、子代理、嵌套子代理均可在自身委派范围内发起 GN-004 观察；这是软约束，不是“谁有权”的硬门。快速草稿 / 低质量交付等场景可自主选择不拉；高风险 / 复杂任务可自主增加观察次数。L0 不要求 GN-004；L0 以上建议不少于 3 次（软意识，不作机械统计或门槛）。
- **该拉 / 可不拉（按当前语义判断，非固定次数）**：**该拉** = 闭合宣告 / `[V]` 提呈 / 交付前 / 高风险或不可逆动作 / 自身是产物的唯一检查者；**可不拉** = 瞬时单步 / 纯胶水 / L0 小任务 / 已被独立证据源覆盖的低风险动作。
- **反馈形态**：GN-004 返回的是“我看到了什么 / 我有没有报硬阻断”，不是“通过 / 不通过”的授权凭据。主张者将反馈作为输入自行处置；若出现硬阻断，主张者应先修正或升级人类裁决，不得把“已观察”当作闭合凭据。
- **语义门（非机械闸门）**：提呈 / 通知人类前，主张者应至少确认 GN-004 反馈中无硬阻断；这是一条由主张者判断的软门，只拦、不放行，不落账、不产生“通过”对象。**若本轮已跑且有反馈**，提呈前须先处置其硬阻断；**若本轮未跑**，须在提呈中显式声明「未拉 GN-004」及理由——义务落在**披露**而非执行（不得成硬束缚，也不得成逃逸豁免）。GN-004 永远不发放“通过”。

**拉起义务（提效，不是供证裁剪）**：发起方应在请求中说明“要观察什么 / 相关产物路径”，以便 GN-004 高效进入；但 GN-004 必须独立读取其认为相关的原文与资料，甚至运行对应内容，不得仅凭发起方摘要下结论。发起方不得以“已提供完整上下文”替代 GN-004 的独立阅读。

**事务与台账**：治理入口保留事务快照（谁要求 / 谁批准 / 哪个子会话 / 结束时快照原文）与 `content_hash` 幂等键；台账记真实会话 id（`task_id` 或 `child_session_id`，同 `ses_...` 命名空间；`submission_id` 是事务号，禁止当 agent 身份）。事务只作溯源，不产生“审查_结论”语义对象。

**反馈处置**：GN-004 报告硬阻断 / SOFT_BLOCK 时，主张者应把原始描述与证据送达人类（`question`），不得自行判定“无效”或绕过；SOFT_BLOCK 的含义仍是方向显著偏离 / 假闭合证据 / 批量模板化确认。是否继续由主张者与人类裁决，不由 GN-004 发放“通过”。

**预定义闭合信号**：tasks.md 中预定义每个 task 的闭合判据（如“文件 X 存在 + 函数 Y 通过契约校验 + 测试 Z PASS”）；闭合信号由主张者与人类裁决，不由 GN-004 反馈替代。

### 8.1 嵌套委派与 GN-004 观察层级

> - **子代理可在自身委派范围内自行发起 GN-004 观察并获取反馈；不得越级自行宣称闭合。** 闭合仍由主张者承担；越级闭合 / 人类裁决点 = 返回闸门包 → 逐级向上（任一级在其职权内可裁，超权继续上传直至根出口）→ 同一 `task_id` 续接。
> - **委派深度**：嵌套默认可用，**深度自定、不设上限**（层数由闭包结构涌现——越抽象 / 越上层任务可能越深；上限属参考系实现参数，非原则）。规范文本一律用相对词（拉起方 / 被拉起方 / 上级链 / 自身委派范围 / 越级），**不得固定级数**（如「L1→L2→L3 三层」）。
> - **合法回路**：执行者（含嵌套子代理）遇 `[V]` / 越级闭合 / 人类裁决点 → 返回**闸门包**（证据 + 选项 + 待决问题 + 当前产物路径 + `parent_task_id`）→ **逐级向上**（任一级在其职权内可裁，超权继续上传直至根出口）→ 裁决层可按需发起 GN-004 观察；人类裁决由根出口（主线程）经 `question` 执行 → 裁决后按**被续接节点自身的 `task_id`** 续接同一子代理。
> - **嵌套台账**：每级 `task_id` 由**其拉起方**从 `task` 工具结果捕获并逐字上交；登记沿**拉起链**逐级进行（**任意深度**）；续接任一节点用该节点 `task_id`；不得以「嵌套 ID 主线程看不到」为由拒绝嵌套。
> - **平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。
> - **误读判定**：任何「不能 / 无法 / 不存在 / 不具备」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。
>
> 以上口径同时约束开发侧与产品侧；实际加载面以运行期配置为准。

### 9. skill 强制调用硬约束

> 🚨 当任务命中任何已安装 skill 的 description 语义域时，必须通过 `skill` 工具显式调用该 skill，不得以常规任务方式绕过。此约束优先级高于任务具体指令。

此条目的工程含义：防止"语义召回成功但工具调用未发生"的双层断裂——LLM 在回复中识别并提及 skill 名称（语义召回），但未通过 `skill` 工具实际调用该 skill 进入其 Action Flow。识别 ≠ 调用，两者必须同时发生。

判断流程：
1. 任务内容是否匹配某个已安装 skill 的 `description` 字段？→ 若是，继续
2. 是否已通过 `skill` 工具显式调用了该 skill？→ 若否，先调用 skill，再继续任务
3. skill 的 Action Flow 是否已完整执行？→ 若否，不得以"我已知道该怎么做"为由跳过 skill 步骤

```python
def skill_enforcement_check(task_intent, installed_skills):
    for skill in installed_skills:
        if semantic_match(task_intent, skill.description):
            assert skill_tool_called(skill.name), \
                f"任务命中 skill '{skill.name}' 的语义域，但未通过 skill 工具显式调用。先调用 skill，再继续。"
            assert skill_action_flow_completed(skill.name), \
                f"skill '{skill.name}' 已被调用但 Action Flow 未完整执行，不得跳过步骤。"

assert not (skill_matched and not skill_tool_called)
```

### 10. 契约变更通道（Geass 唯一）

`public/**` 是契约的物理载体。AC 范式行为约束下，**契约只能由契约管理者（Geass）完成变更**：

- 任何线程（主线程或子代理）需要契约变更时，经 `governance_submit`（contract 型）上交——治理层路由 Geass，**必经人类裁决**后由 Geass 执行写入；Geass 的契约工艺按点名 skill `G1-geass-contract-forge`（受理时强制加载；**旧名 `s0601` ≡ `G1-geass-contract-forge`**）。
- 其他任何线程不得直写 `public/**`；写保护由**工具层硬拦截执行**（非 Geass 写 `public/**` 的 `write` / `edit` / `patch` 被拒，`path_not_allowed`）——**当 write 被拒时**不得重试、不得换工具 / 换路径绕过（含 `bash`）、不得回退为直写（拒绝理由随 `tool.failed` 返回），应转为上交或换策略。`bash` 本身**无工具级闸门**；受保护面的 bash 写入禁令属行为约束 + 审查，非工具保证。
- **Geass 直调 task 的口径（C2）**：Geass 默认经 `governance_submit`（contract 型）触发；**仅当人类在当前会话直接授权写入**（非规则推定 / 非上游豁免 / 非「已批准过同类」）时，方可 `task(subagent_type='Geass')` 直接推进——授权**绑定单次**、不复用为长期通行证，且**每次直调单独成文登记**（不并入他档、不留口子）。Homura 不受此限：可直接 `task(subagent_type='Homura')`，与 `governance_submit(anchor)` 语义等价，无需逐次人类授权。
- **C9 写面口径**：`.eureka/documents/`、`.eureka/specs/`、根 `current-note.md` 等工具层**不设路径限制**（D4 已放开）；写入的**写者归属与流程**由规则约束（如 `.eureka/documents/` 的 AC 变更档由执行线程写、锚点文档 / 冻结文档归 Homura 域），非工具矩阵。
- 机械化固化写入调用：

```python
def request_contract_change(target, what, why, excluded_alternatives):
    governance_submit(
        submission_type="contract",   # → 治理层路由 Geass（必经人类裁决）
        target=target,                # 契约文件相对路径（如 public/schema/xxx.json）
        initiator=..., what=what, why=why,
        excluded_alternatives=excluded_alternatives,
    )
```

- Geass 写入的契约在交付前必须经人类确认。

### 11. Subagent 调度台账要求

任何涉及 subagent 调度的 Spec 输出必须包含独立的执行台账表，不可仅在任务列表中散落记录。

台账表字段（不可删减）：
| 字段 | 说明 |
|------|------|
| `阶段标签` | 与 tasks.md 中 Task 编号对应 |
| `[P]组` | 并行组标记，无并行则填 `—` |
| `subagent_type` | 必须显式写明（`general` / `GN-004`），不得空置 |
| `预期产物` | 该 subagent 完成后应产出的具体文件或结论 |
| `actual agent id` | **必须填入该 subagent 被拉起后得到的真实标识符（opencode = task 工具返回的 `task_id`）。禁止填入状态描述（如"已完成""成功""第N次重拉"等）替代真实 ID。** 若因不可抗力导致 ID 丢失，必须注明"缺失"及原因。主线程内联执行的任务注明"主线程（非subagent）"。未启动的任务保持"待回填（启动后填入真实拉起ID）"。 |
| `第二落点` | 该 subagent 的结论/产物必须落盘的锚点路径 |
| `组级包 / 组级 owner` | 组级语义层的组级契约、收口产物与 owner；无组级层填 `—`；**不得以「未单拉」留空**（压平即未闭合） |
| `失败回退点` | 若该 subagent 失败，应回退到哪个已完成检查点 |
| `状态` | `待启动` / `进行中` / `已完成` / `失败` |

落点与 lineage 规则：
- 双落点：台账记录 + second location（`.eureka/.anchors/specs/` 或 `.eureka/documents/` 中的对应锚点）
- lineage：同阶段重开时，新的 `actual agent id` 必须保留前驱 ID 作为 `previous_id`，台账中追加 `retry_count` 和 `failure_reason`
- 降级规则：若指定 `subagent_type` 不可用，必须记录降级路径并保持台账可追溯

```python
def ledger_required(spec):
    assert has_ledger_table(spec), \
        "Spec 缺少 subagent 执行台账表。必须包含：阶段标签、subagent_type、actual agent id、状态"
    for row in ledger_table:
        assert row.subagent_type in ("general", "GN-004"), \
            f"台账行 '{row.label}' 的 subagent_type 为空或无效"
        assert row.second_location is not None, \
            f"台账行 '{row.label}' 缺少第二落点路径"

assert not (subagent_scheduled and not ledger_complete)
```

### 12. 受保护/未保护上下文调度矩阵

subagent 调度时，必须根据当前上下文的保护性质决定调度策略：

**受保护上下文**（可复用）：
- 已完成且冻结的 spec/plan/note 内容
- 已闭合的分析结论
- 已完成 GN-004 审查的产出（审查反馈仅作输入，不作闭合凭据）
- 正式的 rules/skills 文件内容

**未保护上下文**（必须隔离启动）：
- 测试意图、测试数据、测试中间态
- 审查中间态（未完成的 GN-004 审查、未闭合的分析）
- 未闭合的判断（"可能""似乎""暂定"等未落定的结论）
- 未公开的分析（仅存在于当前会话上下文、未写入锚点文件的内容）
- 当前会话中的人类未确认决策
- 执行过程中的瞬时状态（当前进度、当前错误、当前调试信息）

调度规则：
```python
def dispatch_with_context_protection(task, current_context):
    if contains_unprotected_context(current_context):
        # 未保护上下文 → 必须隔离：仅传递受保护内容 + 任务指令
        protected_only = extract_protected(current_context)
        return task(
            subagent_type=task.subagent_type,
            description=task.description,
            prompt=protected_only
            # 隔离实现：prompt 仅含受保护内容，不传递未保护上下文
        )
    else:
        # 全受保护上下文 → 可复用
        return task(
            subagent_type=task.subagent_type,
            description=task.description,
            prompt=current_context
        )

# 调度时必须同步记录台账行
def on_dispatch(task_row):
    task_row.subagent_type = resolved_type
    task_row.actual_agent_id = task_result.task_id  # task 工具返回的 `task_id`（opencode 口径）
    task_row.fallback_point = last_completed_checkpoint
    write_to_ledger(task_row)

assert not (contains_unprotected_context and not isolated)
```

**判定口径**：若当前上下文中的任何信息满足以下条件之一，则该上下文为未保护：①未写入任何锚点文件 ②写入锚点文件但标注为"待确认"/"暂定" ③来自当前会话的实时对话内容。
