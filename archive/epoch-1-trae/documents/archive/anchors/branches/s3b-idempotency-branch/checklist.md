# Checklist — S3b 修正分支「四端幂等性架构增强」

> 验证清单。机械化检查点由执行者按序勾选（附证据）；人类闭合审查点（§三）仅人类可勾。依据：冻结方案 §四 10 步表 + spec §四 门槛 B1-B6。
> 回归基线（2026-08-30/31 锚点互证）：vitest main 936 passed/8 skipped（75 文件）｜renderer 3089 passed（174 文件）｜modules 808 passed/14 subtests｜integration 12 passed。
> **转籍声明（2026-09-12 锚点对齐）**：本分支已被 **S4.5「统一闭合」吸收（2026-08-31 人类裁决）**——Task 1-3 已闭合（保留为 S4.5 输入资产）；**Task 4-10 与 §三 第七轮活测已转籍 S4.5**。本清单下半部的未勾项**不构成未完成项**；实际进度以 `.trae/specs/converge-s45-unified/checklist.md` 为准。

## 一、机械化检查点（按 Task 顺序）

### Task 1（P2-3 事件 id 合规化）
- [x] 四处 `evt_*` 事件 id 已改 uuid4（u0_governance_consumer.py 原 :1780/644/770/1814 处 grep 复核——磁盘实测四处均 `str(uuid.uuid4())`）
- [x] `_log_guidance_miss` 吞异常点已改 warn 上浮（:1783-1784 `logger.warning` 磁盘复核在位）
- [x] F-P 加重项 U1 UUID 缺陷（bridge.log:4216）覆盖归属已核对并登记——即 `evt_guidance_miss_*` 拒写，被 1.1 覆盖
- [x] 人为触发一次 guidance_miss，U1 可查新记录（events.jsonl 701→702，`TEST-P2-3-20260831` id 为合法 UUID4；modules 回归 808/14sub = 基线一致）

### Task 2（P2-1/P2-2 双拉起根治）
- [x] 先红测试已入库（text.ended 再登记 + step.ended 结算 → 修复前断言双拉起；红实锤 4 failed `2 != 1`）
- [x] 转绿：同 ref 同回合断言单拉起 + 单锚点写入（定向套件 9 passed）
- [x] `_PENDING_ANCHORS` in_flight 状态落地（登记吸收 :1718-1730 / 结算只在无 in-flight 且锚点未写时触发 :1766-1768 / 显式上报置位 :1836-1848）
- [x] modules 回归无损（主线程独立复跑 813 passed/14 subtests = 基线 808+新增 5）

### Task 3（P2-4 + U6 网关）
- [x] u0_http_bridge.py 超时判别已去字符串匹配，改结构化错误码（:708-729 `status` 键判据 + `error.code=SUBMISSION_PENDING_TIMEOUT`，字符串匹配仅旧核兜底）
- [x] U6 信号网关注入 awaiting_human（机械化部分：注入链路存在（set_signal_gateway :286-335 + 四时点注入 + run_bridge 接线）+ 单测绿（新增 7 用例）；modules 回归 820/14sub = 813+7 对账吻合）
- [x] 桥接单测绿（test_u0_timing.py TestS3bStructuredTimeoutAndU6Injection 全绿）
- [ ] ⚠️ 新发现待人类裁决：U6→UI 消费链路不存在（TS 侧零 U6 消费代码）——第七轮活测步骤③「UI 可见等待人类裁决」在此链路缺失下不可达成，已 L3 请示（选项见对话）

### Task 4（P0-2/P0-3 阶段 1）
- [ ] 先红测试已入库（同一 childKernelSessionId 两次注册 → 修复前两行）
- [ ] 转绿：断言单行 + 同 cherryId 返回 + UNIQUE 冲突兜底重查路径
- [ ] resolveGovernanceChildId 灰度计数落盘在位且行为不变（解析不到仍透传）
- [ ] vitest main 回归无损

### Task 5（P1 事件归属寻址）
- [ ] 先红测试已入库（广播 subagent-start 到两个父上下文 → 修复前各自具现）
- [ ] 转绿：仅真父具现
- [ ] 生产侧载荷带 `sessionID`；GlobalEventStream 广播分支对治理事件关闭
- [ ] 桥接 `session_id` 注入载荷
- [ ] 消费侧归属断言在位（turn 路径 + relay 路径，不命中跳过 + debug 日志）
- [ ] P1-4 缺键事件具现 fail-closed 有 warn 落盘证据；透传 fail-open 回归不破
- [ ] **H2 跟踪点**：subagent-finish 广播错归属（勘察隐患 H2）随 P1 一并覆盖——重放测试中含 finish 事件归属断言（方案 P4 节明言 H2 随 P1 闭合）
- [ ] PY+TS 双侧重放测试绿

### Task 6（P0-1 迁移）
- [ ] 迁移前 DB 快照已复制（回滚锚点记录路径）
- [ ] `sessions.agent_session_id` UNIQUE 约束在库；迁移脚本幂等可重入
- [ ] 3 对脏行合并：「先重指后删除」日志留痕在位
- [ ] 迁移前后消息行数守恒断言通过
- [ ] 3 对合并对引用重指核验通过（messages/channels/tasks 外键）
- [ ] 渲染层缓存失效重建机制在位（核快照权威源回填）
- [ ] 回滚演练一次成功

### Task 7（P3 F-N，同批原子交付）
- [ ] 先红测试已入库（红断言修复前 ≥ 20 次/分钟窗口，复现 2076 次/10 分钟自激循环）
- [ ] 转绿：GetHistory 计数 ≤ 2 次/分钟/topic（初始挂载 1 次 + dirty 补偿至多 1 次）
- [ ] effect deps 已改标量（不再含 `messageIdsByTopic` 整表 identity）
- [ ] dirty 清除与快照拉取已定序
- [ ] relay 置脏已边沿化（false→true 边沿 + 有订阅者不置位）
- [ ] s0402 三重闸门证据落盘（单测 → E2E → Mock 回归）
- [ ] **原子性核验：Task 4/5/6 与 Task 7 同批合入，未拆分上线**

### Task 8（P0-4）
- [ ] 两处登记失败回退已废除（原 L2250 / L1181-1182 形态 grep 复核零残留）
- [ ] 登记失败路径测试断言显式报错通过

### Task 9（重喂 UX）
- [ ] 阻塞中会话另开会话时 UI 显式标记「前会话仍在阻塞」（机械化：renderer 测试绿）
- [ ] s0402 三重闸门证据落盘

### Task 10（插桩移除 + 回归对账）
- [ ] `[INST-F-` grep 零命中
- [ ] 三套件 + integration 回归数字与基线对账无劣化（新增用例另计并登记）

## 二、分支门槛汇总（机械化部分全部闭合后才可提请活测）

- [ ] B1 G1 实体身份单一注册表（Task 4/6/8 证据）
- [ ] B2 G2 事件归属寻址（Task 5 证据 + Task 4 灰度计数）
- [ ] B3 G3 副作用幂等键（Task 1/2 证据）
- [ ] B4 原子性锁死（Task 4-7 同批核验）
- [ ] B5 回归无损（Task 10 对账）
- [ ] B6 插桩清零（Task 10）

## 三、人类闭合审查（第七轮活测，spec §四 A）——仅人类可勾

- [ ] 步骤① 子会话逐字流式 + 会话列表单行（F-Q/F-K 观感修复）
- [ ] 步骤② Homura 单次拉起 + U1 事件可查
- [ ] 步骤③ awaiting_human 状态 UI 可见
- [ ] 步骤④ 重喂另开会话显式标记「前会话仍在阻塞」
- [ ] 步骤⑤ U1/bridge.log 抽查无双注册行对、无双锚点写入、无丢流异常爬升
- [ ] 红线复核：spec §〇 红线七项全未触发

## 四、收口与回主线

- [ ] 方案文档 status 推进 + 最终结果填写（rules-6 §5.3 状态机）
- [ ] current-note 断面带更新（七字段）
- [ ] 本分支三件套三段交接补齐（spec §八）
- [ ] S3b 主线接续无阻断确认（④-c/④-d → Task 7.2 → S3b 闭合路径）
