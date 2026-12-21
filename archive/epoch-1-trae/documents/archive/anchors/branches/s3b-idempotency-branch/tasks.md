# Tasks — S3b 修正分支「四端幂等性架构增强」

> 有序、可验证的工作项列表。Task 1-10 严格对应冻结方案 §四 的 10 步落地顺序表（人类终裁 2026-08-31，**顺序不得重排**；归因锚定：回归挂时可归因到具体 P）。Task 11 为人类活测（第七轮）+ 回 S3b 主线。
>
> **冻结约束**：①原子性锁死——Task 4/5/6（P0/P1，F-Q）与 Task 7（P3，F-N）必须同批原子交付，同一次重启 dev 生效，不得拆分上线；②Task 7 必须在 Task 4-6 之后；③先红后绿——Task 2/4/5/7 先写失败复现测试再修（popper-sword-coding 工艺）；④方案条款冲突即阻断 + L3 请示，不得擅改冻结方案。
>
> 依据文档：[方案文档（已冻结）](file:///d:/eureka_agent/.trae/documents/20260831_模块0_四端幂等性设计勘察与增强方案.md)。
>
> **转籍声明（2026-09-12 锚点对齐）**：本分支已被 **S4.5「统一闭合」吸收（2026-08-31 人类裁决）**——**Task 1-3 已闭合，保留为 S4.5 输入资产**；**Task 4-11 已转籍 S4.5**。因此，本文件下半部的 Task 4-11 明细与台账「待启动」栈**不构成当前推进依据、也不构成未完成项**；实际进度以 `.trae/specs/converge-s45-unified/tasks.md` 为准。本文件冻结，不据此推进至 Task 11 活测。

## 任务列表

- [x] **Task 1：P2-3 事件 id 合规化 + 吞异常上浮（纯 PY，零行为变更）**
  - [x] 1.1 `evt_guidance_miss_*` / `evt_geass_deny_*` / `evt_gn004_dispatch_failed_*` / `evt_agent_checkpoint_*` 四处事件 id 改 uuid4（u0_governance_consumer.py:1780/644/770/1814）——磁盘复核：四处均已是 `str(uuid.uuid4())`（18:28 落盘）
  - [x] 1.2 `_log_guidance_miss` 的 LedgerWriteError 吞异常点（:1783 附近）改 warn 日志上浮——磁盘复核 :1783-1784 已 `logger.warning` 上浮
  - [x] 1.3 F-P 加重项 U1 留痕 UUID 缺陷（bridge.log:4216）归属核对：即为 `evt_guidance_miss_*` 拒写，已被 1.1 覆盖，无残留
  - [x] 1.4 桥接单测 + 人为触发 guidance_miss 验证：U1 events.jsonl 701→702 行，新记录 `TEST-P2-3-20260831` id=UUID4 校验通过（此前同类零记录）
  - **闭合判据**：单测绿；U1 新记录可查；modules 回归无损——**实测 pytest modules 全量 808 passed/14 subtests = 基线精确一致（2026-08-31 21:2x）**

- [x] **Task 2：P2-1 治理拉起在飞注册表 + P2-2 B2 checkpoint ref 级幂等键（裁决点 1 提前入批）**
  - [x] 2.1 **先红**：双拉起复现测试——红实锤 4 failed（`AssertionError: 2 != 1` 双拉起/双锚点写入/双落账），落点 test_u0_governance_consumer.py:721/740 + test_u2_b2.py:450/468/481；变更文档 [20260831_模块0_P2双拉起修复.md](file:///d:/eureka_agent/.trae/documents/20260831_模块0_P2双拉起修复.md)
  - [x] 2.2 `_PENDING_ANCHORS` 加 `in_flight`：登记点吸收（u0_governance_consumer.py:1718-1730）、结算跳过（:1766-1768）、显式上报 upsert 置位（:1836-1848）
  - [x] 2.3 B2 ref 级幂等键：`_ROUND_EMITTED_REFS` + `reset_checkpoint_round()`（u2_checkpoint_detection.py:293-298/:355-360），step.ended 回合边界 reset（U0 :1745）；U1 零改动
  - [x] 2.4 转绿 + modules 回归——主线程独立复跑 **813 passed/14 subtests**（基线 808+新增 5，对账吻合）
  - **闭合判据**：先红测试转绿（断言单拉起 + 单锚点写入）；modules 回归无损 ✅

- [x] **Task 3：P2-4 governance_submit 504 结构化 + U6 信号网关注入 awaiting_human**
  - [x] 3.1 超时判别去字符串匹配（u0_http_bridge.py:708-729）：改结构化判据（`status` 键存在 = 核确认事务仍处理中 = 504 + `error.code=SUBMISSION_PENDING_TIMEOUT`），字符串匹配仅作旧版核响应兜底并注释标注；变更文档 [20260831_模块0_P2-4与U6网关注入.md](file:///d:/eureka_agent/.trae/documents/20260831_模块0_P2-4与U6网关注入.md)
  - [x] 3.2 U6 信号网关注入：`set_signal_gateway` 鸭子类型注入（:286-335）+ 进入等待/超时/失败/终态四时点 L2 信号（:699-704/:719-723/:730-732/:735-738）+ run_bridge 编排层接线（:1102-1109），三级降级不阻断治理主链路
  - [x] 3.3 桥接单测：新增 TestS3bStructuredTimeoutAndU6Injection 7 用例（test_u0_timing.py:349-511）全绿
  - **闭合判据**：单测绿（主线程独立复跑 **820 passed/14 subtests** = 813+7 对账吻合）✅；awaiting_human UI 目视待第七轮活测——**新发现：U6→UI 消费链路不存在（TS 侧零 U6 消费代码），已作 L3 请示人类裁决（见 spec §七观察项登记）**
  - **闭合判据备注**：单测绿；awaiting_human UI 可见性待第七轮活测目视（机械化部分闭合即勾）

- [ ] **Task 4：P0-3 阶段 1 灰度计数 + P0-2 registerChildSession 幂等化（TS 主进程）**
  - [ ] 4.1 **先红**：双注册复现测试——同一 childKernelSessionId 两次 registerChildSession → 断言当前实现插入两行
  - [ ] 4.2 P0-2：insert 前按 `agent_session_id=?` 查重，命中返回既有 cherryId；并发竞态由 UNIQUE 兜底（catch 唯一冲突 → 重查返回）——与 SubmissionStore 内容指纹闸同构
  - [ ] 4.3 P0-3 阶段 1：resolveGovernanceChildId（EurekaAgentService.ts:2420-2433，调用方仅 3 处 L2315/L2442/L2462）解析不到时 error 日志 + 计数落盘但**维持透传**（行为不变，收集误伤证据）；阶段 2 翻转不在本批
  - [ ] 4.4 转绿 + 主进程回归（vitest main 经 pnpm）
  - **闭合判据**：先红转绿（单行 + 同 cherryId 返回）；main 回归无损（基线 936 passed/8 skipped）

- [ ] **Task 5：P1 事件归属寻址（生产侧 + 消费侧 + 缺键过渡语义）**
  - [ ] 5.1 **先红**：模拟广播 subagent-start 到两个存活父上下文 → 断言当前实现两个父上下文各自具现一次副作用
  - [ ] 5.2 P1-1：生产侧 subagent-start/finish 载荷注入 `sessionID`（= 父核会话 id，u0_governance_consumer.py:372-379 已有 parentSessionId，复制为 `sessionID`）；GlobalEventStream dispatch 广播分支对治理事件关闭
  - [ ] 5.3 P1-3：桥接 `session_id` 参数注入载荷（u0_http_bridge.py:141 现状只选 sink 不注入）
  - [ ] 5.4 P1-2：消费侧归属断言——turn 路径（EurekaAgentService.ts:1156-1206）与 relay 路径（L2229-2251）处理 subagent-start 前断言 `event.parentSessionId == 自身 kernelSessionId`，不命中跳过 + debug 日志
  - [ ] 5.5 P1-4 缺键过渡语义：无 `sessionID` 且无 `parentSessionId` 的治理事件 = 透传 fail-open、具现 fail-closed——一切具现副作用消费必须跳过 + warn 落盘（含事件 type 与可得键）
  - [ ] 5.6 转绿 + PY+TS 双侧重放测试 + 双端回归
  - **闭合判据**：先红转绿（仅真父具现）；缺键事件具现 fail-closed 有 warn 落盘证据；双端回归无损

- [ ] **Task 6：P0-1 data_0005 迁移（UNIQUE 约束 + 3 对脏行合并）【s0401 写前闸门】**
  - [ ] 6.1 迁移前复制 DB 文件快照（回滚锚点）
  - [ ] 6.2 data_0005 迁移：`sessions.agent_session_id` 加 UNIQUE 约束；迁移脚本幂等可重入（UNIQUE 已存在则跳过、已合并对跳过）
  - [ ] 6.3 3 对脏行按修订后合并语义处理：引用勘察先行（messages/channels/tasks 外键 + Dexie 缓存 + bus 频道键 + relay 内存映射）→ 逐对定主行（按实际引用载荷）→ 另一行 messages/tasks 外键 **UPDATE 重指主行后删除**（**顺序硬约束**：messages FK onDelete cascade，不重指直接删 = 消息行被级联静默删除）→ 渲染层缓存失效重建（以核快照为权威源回填）
  - [ ] 6.4 验证：迁移前后消息行数守恒 + 「先重指后删除」日志留痕 + 3 对合并对引用重指核验
  - [ ] 6.5 回滚演练一次（整库回滚快照）
  - **闭合判据**：守恒断言过 + 日志留痕 + 引用重指核验过 + 回滚演练成功

- [ ] **Task 7：P3 F-N 渲染层反应式幂等【必须在 Task 4-6 之后、同批；s0402 三重闸门】**
  - [ ] 7.1 **先红**：effect 循环复现测试——GetHistory 调用计数断言（**阈值钉死**：同一 topic 在连续流式事件窗口内全量 GetHistory ≤ 2 次/分钟——初始挂载 1 次 + dirty 补偿至多 1 次；红测试断言修复前实现 ≥ 20 次/分钟窗口，复现 2076 次/10 分钟、608 次/小时实测形态）
  - [ ] 7.2 P3-1：AgentSessionMessages.tsx L105 deps 移出 `messageIdsByTopic` 整表 identity，改订阅本 topic 的消息计数/版本标量
  - [ ] 7.3 P3-2：dirty 清除与快照拉取定序——先 `clearSessionDirty` 再 `GetHistory`（或拉取完成后 clear），消灭「clear 在飞、effect 重跑读 dirty 仍为 true」竞态窗口
  - [ ] 7.4 P3-3：relay 置脏边沿化——dirty 从「每帧置位」改「false→true 边沿置位 + 有订阅者不置位」
  - [ ] 7.5 转绿 + s0402 三重闸门（单测 → E2E → Mock 回归，证据落盘 `.trae/documents/test_reports/`）
  - **闭合判据**：先红转绿（GetHistory 计数 ≤ 2 次/分钟/topic）；renderer 回归无损（基线 3089 passed）；s0402 三重闸门证据落盘

- [ ] **Task 8：P0-4 废除登记失败回退两处**
  - [ ] 8.1 废除 L2250 字面回退（`registered ?? childKernelSessionId`）与 L1181-1182 语义等价形态（`if (registered) childSessionId = registered`，失败沿用 kernel id）——登记失败 = 显式失败关闭，不得键空间混用
  - [ ] 8.2 登记失败路径测试断言显式报错
  - **闭合判据**：测试断言显式报错通过；主进程回归无损

- [ ] **Task 9：重喂 UX 显式标记（裁决点 2 定案）【s0402 三重闸门】**
  - [ ] 9.1 阻塞中会话的新消息允许另开会话，UI 显式标记「前会话仍在阻塞」
  - [ ] 9.2 renderer 测试 + s0402 三重闸门
  - **闭合判据**：renderer 测试绿；目视验证待第七轮活测（机械化部分闭合即勾）

- [ ] **Task 10：插桩移除 + 三套件回归对账**
  - [ ] 10.1 移除 7 处 `[INST-F-` 插桩（搜 `[INST-F-` 定位：sessionStreamIpc 订阅生命周期 + dirty 判定 + EurekaAgentService relay 置脏 ×3 等）
  - [ ] 10.2 三套件回归（modules / main / renderer + integration），数字与基线对账（936 / 3089 / 808+14sub / 12，新增用例另计并登记）
  - **闭合判据**：`[INST-F-` grep 零命中；回归无劣化

- [ ] **Task 11：第七轮活测（人类闭合审查，spec §四 A 5 步）+ 回 S3b 主线**
  - [ ] 11.1 重启 dev（本批全部改动同一次重启生效——原子性锁死实证）
  - [ ] 11.2 人类执行 spec §四 A 操作序列 ①-⑤（流式目视 / Homura 单拉起 / awaiting_human 可见 / 重喂标记 / 账本日志抽查）
  - [ ] 11.3 变更留痕收口：方案文档 status 推进 + 最终结果填写；current-note 断面带更新；本分支三件套三段交接补齐
  - [ ] 11.4 回 S3b 主线：④-c/④-d 权限探针 → Task 7.2 红线核对 → S3b 闭合
  - **闭合判据**：人类亲手重跑 5 步全过；S3b 主线接续无阻断

## 任务依赖

- Task 1/2/3（PY 侧）互不依赖但**同文件串行合入**（均触 u0_governance_consumer.py / u0_http_bridge.py）
- Task 4（TS 主进程）无硬依赖，按冻结顺序在 Task 3 之后落地
- Task 5 依赖 Task 4 完成（消费侧断言建立在幂等注册之上；冻结顺序 4→5）
- Task 6 依赖 Task 4/5（UNIQUE 约束为最后保险，须幂等化先行；冻结顺序 5→6）
- Task 7 依赖 Task 4/5/6（**原子性锁死：同批交付**，不得先行上线）
- Task 8 依赖 Task 4（登记失败语义建立在幂等化之后；冻结顺序 7→8）
- Task 9 依赖 Task 3（awaiting_human 可见性先行；冻结顺序 8→9）
- Task 10 依赖 Task 1-9 全部
- Task 11 依赖 Task 10

## 并行组 [P]

> 冻结顺序为可归因性服务，落地顺序不得重排。**本分支实施全程严格串行**（GN-004 T1 修-2 定案：不为交叠引入 [P] 标记，消灭并行标记不一致）——每 Batch 单任务、无并行组；同文件改动（Task 1/2/3 均触 u0_governance_consumer.py / u0_http_bridge.py）天然串行合入。

- **Batch 1**：Task 1（P2-3）
- **Batch 2**：Task 2（P2-1/P2-2）——Task 1 合入后启动（同文件）
- **Batch 3**：Task 3（P2-4 + U6）——Task 2 合入后启动（同文件）
- **Batch 4**：Task 4（P0-2/P0-3）——Task 3 合入后启动
- **Batch 5**：Task 5（P1）——Task 4 合入后启动
- **Batch 6**：Task 6（P0-1 迁移）——Task 5 合入后启动
- **Batch 7**：Task 7（P3）——Task 6 合入后启动；**与 Task 4-6 同批原子交付**（同一次重启 dev 生效）
- **Batch 8**：Task 8 → Task 9 → Task 10 串行
- **Batch 9**：Task 11（人类活测）

## Subagent 调度台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| Task 1 | — | general_purpose_task | P2-3 落地 + 桥接单测 | 缺失（网络中断致中断前 subagent 报告丢失，rules-0 §四-11 缺失登记；18:28 落盘改动经主线程磁盘核验 + U1 实写触发 + pytest 808/14sub 实证闭合） | 方案文档 §四 步骤 1 行 + current-note | 无前置（首批） | 已完成 |
| Task 2 | — | general_purpose_task | P2-1/P2-2 落地 + 先红后绿双拉起测试 | 缺失（平台未向主线程暴露 subagent 内部 UUID，rules-0 §四-11 缺失登记口径；产出经主线程磁盘核验 + 独立复跑 813/14sub 实证闭合） | 方案文档 §四 步骤 2 行 + current-note | Task 1 已合入态 | 已完成 |
| Task 3 | — | general_purpose_task | P2-4 + U6 网关注入 + 单测 | 缺失（平台未暴露 subagent UUID；产出经主线程磁盘核验 + 独立复跑 820/14sub 实证闭合） | 方案文档 §四 步骤 3 行 + current-note | Task 2 已合入态 | 已完成 |
| Task 4 | — | general_purpose_task | P0-2/P0-3 落地 + 先红后绿双注册测试 | 待回填 | 方案文档 §四 步骤 4 行 + current-note | Task 3 已合入态 | 待启动 |
| Task 5 | — | general_purpose_task | P1 全条款 + 双侧重放测试 | 待回填 | 方案文档 §四 步骤 5 行 + current-note | Task 4 已合入态 | 待启动 |
| Task 6 | — | general_purpose_task | data_0005 迁移 + 合并留痕 + 回滚演练 | 待回填 | 方案文档 §四 步骤 6 行 + current-note | DB 快照（整库回滚） | 待启动 |
| Task 7 | — | general_purpose_task | P3 落地 + 先红后绿循环测试 + s0402 证据 | 待回填 | 方案文档 §四 步骤 7 行 + `.trae/documents/test_reports/` | Task 4-6 已合入态 | 待启动 |
| Task 8 | — | general_purpose_task | P0-4 落地 + 显式报错测试 | 待回填 | 方案文档 §四 步骤 8 行 + current-note | Task 7 已合入态 | 待启动 |
| Task 9 | — | general_purpose_task | 重喂 UX 标记 + renderer 测试 + s0402 证据 | 待回填 | 方案文档 §四 步骤 9 行 + `.trae/documents/test_reports/` | Task 8 已合入态 | 待启动 |
| Task 10 | — | general_purpose_task | 插桩移除 + 三套件回归对账 | 待回填 | current-note | Task 1-9 已合入态 | 待启动 |
| Task 11 | — | 主线程（非subagent，人类活测协同） | 第七轮活测证据 + 留痕收口 | 主线程（非subagent） | 方案文档 + current-note + 本分支三件套 | Task 10 | 待启动 |
