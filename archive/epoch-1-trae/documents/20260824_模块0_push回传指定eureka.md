---
timestamp: "2026-08-24 23:50:00"
issue_id: "模块0-20260824-08"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_governance_consumer.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_governance_consumer.py"
affected_modules: ["模块0"]
---

# push 回传注入显式指定 agent=eureka（修复主会话卡死）

## 第一章：问题分析

### 问题现象

2026-08-24 23:39 步骤④r2 期间：gn004 结论（SOFT_BLOCK）push 回传主会话后，主会话
处理该 push 的回合调用了原生 `question` 工具并挂起（23:38:28→23:39:29），
人类随后输入的消息已落核 DB 但排队不被处理，最终核收到 cancel 将整回合
`error=Aborted`，排队消息随之丢弃——人类感知为「第二条输入卡住没反应」。

### 根因（核日志 + 核 SQLite 交叉实证）

`u0_governance_consumer.py::_push_gn004_conclusion` 调 `prompt_fn(parent_session, text)`
**未传 agent 参数** → 核按默认 `build`（mode=primary，无 eureka 治理约束提示词）
处理该 push 回合（核日志 15:37:38Z `agent=build mode=primary` 实证）。

build agent 面对 SOFT_BLOCK 结论时自行决定调原生 `question` 工具向人类请示
「是否补做探针动作」——而 eureka 提示词中的治理协议（不用原生 question、
走治理上交/直接呈报）对 build 不生效。原生 question 在 Cherry 侧不构成可操作
的治理请示卡（该通道是 S3a 为治理请示专设的 governance_question，非核原生
question），回合挂起等待核侧答复，人类输入排队，cancel 后全部 abort。

时序证据（核 `opencode.log` run=577c330d，UTC+8 换算）：
- 23:37:38 push 回合启动，`agent=build mode=primary`
- 23:38:28 step 3 处理中（question 工具调用，`Agent Tool execution aborted`）
- 23:39:12 人类第二条消息落盘（核 DB user 消息存在）
- 23:39:29 `cancel` → `error=Aborted` → 排队消息丢弃

### 影响范围

所有 wait=false 的 gn004 上交的 push 回传回合。结论为「通过」时 build 多半直接
总结不调工具（x10 即如此，未暴露）；SOFT_BLOCK/警示放行等需要决策的结论会
诱发 build 调 question → 卡死。

### 连带事实（实体核验，非自述）

- 真实 schema 未被修改（三维度互独立实证）：
  1. `public/` 全目录 mtime 扫描：2026-08-24 22:30 后零改动；
     `governance_submission.schema.json` mtime=2026-08-21 19:44（S3b s0601 落地时点）。
  2. U1 `events.jsonl` 今晚 22:00 后 16 条 permission_裁决全部归属三笔 gn004 上交；
     `step4-contract-20260824-2300` 仅 `accepted:awaiting_human`——未批准、
     未 dispatch、Geass 今晚零拉起。
  3. 账本：`step4r2-contract` 从未被提交（23:39:12 消息 abort 前未执行工具调用）。
- 悬挂事务：`step4-contract-20260824-2300`（23:05，awaiting_human）为废弃探针
  遗留，留在账本中不回溯改写（不可变事件），后续提示词用新 submission_id 区分。
- gn004 本轮 SOFT_BLOCK 判定正确（声明的两个探针动作无实体证据，SB-B 成立）——
  「审得出」机制真实生效；未闭合根因在提示词措辞（what 被当作核验对象声明，
  而非给验证者的执行指令），④r3 提示词修正措辞另随人类裁决交付。

## 第二章：修复方案

`_push_gn004_conclusion` 的 `prompt_fn` 调用显式传 `agent="eureka"`：

- push 回合由 eureka（带治理约束提示词：禁原生 question、治理事项走上交/直接
  呈报）处理，与主会话正常回合 agent 一致；
- `send_prompt` 既有签名已支持 agent 参数（S3a 调度接线同构用法：
  `send_prompt(..., agent="gn004")`），零契约变更；
- 测试：既有 push 用例断言 `prompted` 三元组第三元素（agent）== "eureka"。

### 替代方案（否决）

- push 内容改写成「不需要决策的纯通知」诱导 build 不调工具：不可靠，模型行为
  不可约束，否决。
- Cherry 渲染层补原生 question 卡：扩大范围，且与治理通道设计（governance_question
  专用卡）语义重叠，否决。

### 风险评估

- eureka 的 permission 含 `.anchors/**` deny 等治理约束——push 回合由 eureka 处理
  后，其任何工具行为与主会话正常回合同边界，无新增风险面。
- 若未来主会话以非 eureka agent 发起上交（当前无此路径），push 固定回 eureka
  可能错配；登记为已知限制（当前 eureka 是唯一发起面）。

## 第三章：实现步骤

- [x] 1. `u0_governance_consumer.py`：`_do_push` 内 `prompt_fn(parent_session, text, agent="eureka")`
- [x] 2. `test_u0_governance_submission.py`：push 用例断言 `push_calls[0][2] == "eureka"`
- [x] 3. pytest 回归：模块0 145 passed + 14 subtests；模块5 102 passed；模块3 核心 115 passed
       （模块3 全量从工程根跑有 `test_provider_mapper.py` 收集错误，为**既有** sys.path
       问题，与本次改动无关——从其模块目录内运行正常）
- [x] 4. 桥接（8770）已重启生效（2026-08-25 00:05，预热完成）；渲染层/主进程零改动

## 第四章：预期效果

- **验证方式**：核日志 push 回合 `agent=eureka mode=all`（对比本轮 `agent=build`）；
  主会话新输入即时响应；单测断言通过。
- **回滚方案**：单行参数回退（去掉 `agent="eureka"`）即还原现状。

## 最终结果

- **修复已落地**：`_push_gn004_conclusion` 显式 `agent="eureka"`；新增断言通过；
  三模块回归全绿（145+14 / 102 / 115）；桥接 00:05 重启生效。
- **待人类全活验证**：④r3 重跑时若 gn004 再出 SOFT_BLOCK，push 回合应由 eureka
  处理（核日志 `agent=eureka mode=all` 对照本轮 `agent=build`），不再调原生
  question 挂起，后续输入即时响应。
- **遗留登记**：① `step4-contract-20260824-2300`（23:05，awaiting_human）悬挂事务
  为废弃探针，不回溯改写；② push 固定 agent="eureka" 的已知限制（当前 eureka
  是唯一发起面）已录入第二章。
