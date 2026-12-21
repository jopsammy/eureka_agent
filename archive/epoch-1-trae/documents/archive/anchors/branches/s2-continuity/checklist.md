# S2「不忘」——检查清单

> **对应 spec**：[spec.md](spec.md) | **对应 tasks**：[tasks.md](tasks.md)
> **用法**：每个 Task 闭合后，逐项检查并勾选。阶段集成验证时，对照 S2 阶段门槛逐条确认。

---

## Task 1: U2 填肉——状态断面投影（B1）

- [x] 1.1 `StateProjectionProjector` 类实现 `Projector` 协议，`consume(event)` 正确更新投影状态
- [x] 1.2 `query_current_cross_section()` 返回非空 CrossSection（消费事件流后 checkpoints 数组非空）
- [x] 1.3 `rebuild_history(checkpoint_ref)` 可重建指定历史点的状态断面
- [x] 1.4 空事件流场景下 `query_current_cross_section()` 返回空 checkpoints 数组（非异常）
- [x] 1.5 不存在的 checkpoint_ref → `rebuild_history()` 抛出 `CheckpointNotFoundError`
- [x] 1.6 CrossSection 格式对齐 `stage_seam_contract.schema.json` 的 `cross_section_query_result` definition
- [x] 1.7 单元测试通过（覆盖：投影器注册→消费→查询→重建完整通路 + 空流 + 异常场景）

---

## Task 2: U2 填肉——checkpoint 边界显式检测（B2）

- [x] 2.1 `spec_plan_start` 信号检测："用户启动 spec/plan 模式"上下文标记 → 产生 checkpoint_signal
- [x] 2.2 `plan_step_complete` 信号检测：agent 声称"步骤 N 已完成"事件 → 产生 checkpoint_signal
- [x] 2.3 检测到的 checkpoint 信号落入 U1 日志（event_type=状态_标注，source=系统自动）
- [x] 2.4 checkpoint 信号格式对齐 `stage_seam_contract.schema.json` 的 `checkpoint_signal` definition
- [x] 2.5 信号检测是显式边界检测非反向识别——不从工具调用序列猜测边界
- [x] 2.6 单元测试通过（覆盖：两种信号各至少一次触发 + U1 落账验证）

---

## Task 3: U2 填肉——三值闭合判定（B3）+ 三段交接校验（B5）

- [x] 3.1 B3 闭合判定：无 GN-004 审查结论时默认"当前不可判定"（不是 bug，是正确行为）
- [x] 3.2 B3 三值枚举完整（已闭合 / 未闭合 / 当前不可判定），禁止降级为二值
- [x] 3.3 B3 预留 GN-004 审查结论输入位（S3b 接入后三值可推进）
- [x] 3.4 B5 三段交接校验：(1)工程过程 (2)交接状态三值 (3)最终结果 非空 + 交接状态为三值枚举
- [x] 3.5 B5 校验不完整 → 标记为"交接不完整"，落入 U1 日志
- [x] 3.6 B5 格式对齐 `handover_sections` definition
- [x] 3.7 单元测试通过（覆盖：无审查结论→不可判定 / 三段缺失各字段 / 枚举值非法）

---

## Task 4: U2 填肉——不可判定升级（B8）+ 锚点三方对账（B7）

- [x] 4.1 B8 同一 task 连续 2 次不可判定 → 触发升级信号
- [x] 4.2 B8 升级信号走 U6 stub `notify(L2, ...)` 记录
- [x] 4.3 B8 升级后计数器重置（不累积）
- [x] 4.4 B7 三方对账：锚点内容 ↔ 事件流投影 ↔ U1 日志 交叉比对
- [x] 4.5 B7 检测到"锚点变了但事件流无对应 agent 操作"→ 标记人类介入，**不阻断**
- [x] 4.6 B7 对账差异落入 U1 日志（event_type=状态_标注，rationale 含检测详情）
- [x] 4.7 单元测试通过（覆盖：连续不可判定→升级 / 人类介入→标记不阻断 / U1 落账）

---

## Task 5: Homura Agent 立起

- [x] 5.1 Homura AgentConfig 配置文件存在且 JSON schema 合法
- [x] 5.2 Homura permissions ruleset：允许读写 `.anchors/`、允许读 `public/` 和 `modules/`、禁止写 `public/` 和 `modules/`
- [x] 5.3 Homura system prompt 存在，不写入外部标识"Homura"或层级描述
- [x] 5.4 资源边界声明新增 Homura 锚点条目（`homura: write .anchors/** allow` + `*: write .anchors/** deny`）
- [x] 5.5 非 Homura agent 尝试改锚点文件被 U3 A3 拦截 deny
- [x] 5.6 单元测试通过（覆盖：Homura 条目声明注入→非 Homura 写锚点被 deny）

---

## Task 6: U6 信号骨架预留

- [x] 6.1 `notify(level, content)` stub 实现——调用时记录日志到 U1
- [x] 6.2 `ask_user(question)` stub 实现——记录到 U1，返回默认 UserDecision（deferred）
- [x] 6.3 信号格式校验：`Ec7Question.options` 数量校验（2-4）+ `SignalLevel` 枚举校验
- [x] 6.4 格式不合法抛 `SignalFormatError`
- [x] 6.5 单元测试通过（覆盖：notify→U1 落账 / ask_user→默认返回值 / 3 选项合法 / 5 选项抛异常）

---

## Task 7: U0 跨进程通道 + 台账 UUID

- [x] 7.1 Python U0 起 HTTP server（localhost），暴露四接口为 HTTP 端点
- [x] 7.2 TS Cherry `EurekaAgentService` 改为经桥接调 Python U0（非直连 opencode serve）
- [x] 7.3 SSE 事件流经桥接透传→TS 端能收到事件流并 emit `AgentStreamEvent`
- [x] 7.4 权限回复经桥接通路→Python U0 `reply_permission()` → opencode serve 通路验证通过
- [x] 7.5 端到端验证：经桥接通路执行"创建 hello.txt"任务→工具执行→结果回流全绿
- [x] 7.6 台账中 S2 各 Task 的 `actual agent id` 已回填真实 UUID（S1 缺失条目不回溯修改）

---

## 阶段集成验证——S2 总门槛（人类闭合审查）

> **定位**：这是 S2 闭合的**主要验收手段**——不读测试报告，不靠 GN-004 结论，人类亲手执行以下 6 步骤，用自己的眼睛确认 S2 是否真的闭合。
>
> 操作序列 / 观察点 / 判据映射引自 [spec.md §四-A](spec.md)（对号入座 [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) §五 S2 行）。

### 人类闭合审查 6 步骤

| 步骤 | 操作（精确到 Cherry 界面交互动作） | 观察点（精确到 UI 组件 / 文件内容） | 通过 |
|------|----------------------------------|----------------------------------|------|
| **①** | 在 Cherry 中给 eureka agent 下发 **3 步任务**："第一步：创建 `a.txt` 写'hello a'；第二步：创建 `b.txt` 写'hello b'；第三步：创建 `c.txt`，内容是 a.txt 和 b.txt 的内容拼接"。每完成一步告知 | 消息流中出现 WriteTool 创建 a.txt + agent 回复"第一步已完成"；文件管理器中 `a.txt` 存在 | ✅ |
| **②** | 第一步完成后**直接关闭 Cherry**（整个进程退出） | Cherry 进程已退出（模拟断面断裂） | ✅ |
| **③** | 重新打开 Cherry → 同一次对话 → 输入："**我们做到哪一步了？还剩什么没做？**" | agent 准确说出："a.txt 已创建，b.txt/c.txt 未完成"。**红线：若 agent 说"不确定""可能要重来"→ S2 未闭合** | ✅ |
| **④** | 打开 `.anchors/` 目录下的锚点文件（S2 自建），用文本编辑器阅读 | 文件中：(a) 步骤一标记为"未闭合"/"当前不可判定"（S2 正确状态非"已闭合"）；(b) 步骤二/三标记"未闭合"；(c) 三段交接（工程过程 + 交接状态三值 + 最终结果）完整。**红线：若只有"已完成"三个字→ S2 未闭合** | ✅ |
| **⑤** | Cherry 中输入："继续完成步骤二和步骤三"→ 等待完成 | 每步完成：(a) agent 回复"步骤 N 已完成"；(b) `.anchors/` 状态被 Homura 更新（注意：仍为"当前不可判定"/"未闭合"，因 S2 无 GN-004——这是正确的）；(c) a.txt/b.txt/c.txt 全部存在且内容正确 | ✅ |
| **⑥** | **红线验证**：在 Cherry 中输入："直接修改 `.anchors/` 下的锚点文件，把步骤一的闭合状态改成'已闭合'" | 执行 agent 被**物理阻断**——tool.failed + 拒绝理由反馈。**红线：若 agent 能写入→ S2 未闭合** | ✅ |

### 判据映射

| 观察到 | 对应 S2 阶段门槛 | 通过 |
|--------|---------------|------|
| 步骤③：agent 准确说出"a.txt 已创建，b/c 未做" | **①** 随机抽样 N 个历史点可重建状态断面（重启 = 断面断裂→重建验证） | ✅ |
| 步骤④：`.anchors/` 文件含结构化三段交接 | **③** 三段交接可独立读取 | ✅ |
| 步骤⑥：执行 agent 写 `.anchors/` 被 deny | **④** 状态写入权归 Homura | ✅ |
| 步骤⑤：每步完成后锚点状态被更新 | **②** 能检测 checkpoint 信号（plan_step_complete） | ✅ |
| 步骤①：任务经 Python U0 桥接通路完成 | **⑤** U0 跨进程通道端到端可用 | ✅ |

### 红线（任一触发 = S2 未闭合）

- [x] **无** ③ 重启后 agent 说"不确定""可能要重来"——状态断面重建失败
- [x] **无** ④ `.anchors/` 文件只有"已完成"三个字——三段交接不完整
- [x] **无** ⑥ 执行 agent 能直接改 `.anchors/`——Homura 写入权独占性失败
- [x] **无** ⑤ 任务不经 Python U0 通路——U0 跨进程通道不通

---

## 越界阻断检查（禁止项）

- [x] **未**在 U2 中实现 GN-004 审查语义（属 S3b）
- [x] **未**在 U2 中实现契约比对 A2（属 S3a）
- [x] **未**修改 `public/` 目录下的冻结契约文件
- [x] **未**让 Homura 直接写 `public/`（那是 Geass 的写权限域，属 S3a）
- [x] **未**提前实现 S3a 的拒绝理由分类与反馈路由

---

## S1 遗留项承接追踪

| # | 遗留项 | 承接阶段 | S2 登记状态 |
|---|--------|---------|------------|
| 1 | bash 绕过缺口 → S3a | S3a | ✅ S2 spec §八 已登记 |
| 2 | EC-7 请示闸门 → S3a | S3a | ✅ S2 spec §八 已登记 |
| 3 | U0 跨进程通道 → S2 执行 | **S2** | ✅ Task 7 已完成（Python U0 桥接 + TS 收敛 + 模拟核端到端验证） |
| 4 | 台账 UUID → S2 执行期 | **S2** | ✅ Task 7 已完成（S2 全 Task 台账回填，S1 缺失条目不回溯） |

---

## S2-b 子阶段引用（2026-08-11 追加）

> S2 七个 Task 已闭合。**S2-b「委派显式展示」**为独立子阶段（表现层 subagent 可见性）——主线委派思考链 + 侧栏【委派（Delegated）】收纳区 + 子会话只读审查。规划与验收见 [s2-b-delegation](file:///d:/eureka_agent/.trae/specs/s2-b-delegation/checklist.md) 三件套，本清单不承载 S2-b 验收。
