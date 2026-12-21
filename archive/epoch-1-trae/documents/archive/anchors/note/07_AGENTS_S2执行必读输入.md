# note 归档 07：AGENTS.md §6.1/§6.2 S2 执行必读输入（S2 已闭合，历史保真）

> 来源：根级 AGENTS.md §6.1/§6.2，2026-09-04 阶段性优化抽离（S2 已于 2026-08-13 闭合，该节为 S2 执行期输入清单，现状接续不再需要）。**原文搬运未改写**。

## 6.1 S2 执行必读输入

以下文件定义了"**S2 应该建什么、在什么边界内建、拿什么作为事实依据**"——启动 S2 编码前必须逐份读取并对照：

| # | 文件 | 提供什么 | 对应 spec 章节 |
|---|------|---------|--------------|
| 1 | 六稿 §7.2 | U2 填肉 / Homura 立起 / U6 骨架 的工程步定义、Unit 进度/验收表、S2 四门槛（原 S2 spec 以五门槛计，含 U0 跨进程） | §三（内部子步骤）、§四（验收） |
| 2 | 六稿 §5.6 | Checkpoint 边界定义——两种显式信号（spec_plan_start / plan_step_complete），U2 B2 的设计依据 | §三（步骤 2：checkpoint 边界显式检测） |
| 3 | 六稿 §5.9 | 两类状态变更（审查 vs 对齐）、人类直接介入不阻断的原则——U2 B7 三方对账的设计依据 | §三（步骤 4：B7 锚点对账） |
| 4 | 六稿 §3.2 | Homura/Geass/GN-004 三族架构相同、配置不同——Homura 是配置产物，非独立服务 | §三（步骤 5：Homura 立起） |
| 5 | S阶段缝接表.md S2 行（§二 + §五） | 上游输入（S1）/ 自建产出 / 下游消费者 / 格式载体 / 验收责任 / **人类闭合审查 6 步骤** | §一（输入契约）、§二（输出契约）、§四 A（人类闭合审查） |
| 6 | 工程目录拓扑.md §二（所有权表）+ §四（启用表） | **S2 只允许写 U2 填肉（模块2）、Homura 配置（模块2/agent_config/）、U6 骨架（模块6）、U0 跨进程（模块0）**。越界写 U4/U5/U5'/U7 即阻断 | §二——越界阻断清单 |
| 7 | `public/interface_stub/U2_state_projection.pyi` | U2 的 register_projector / query_current_cross_section / rebuild_history 接口签名 | §三（步骤 1-4：U2 填肉） |
| 8 | `public/schema/stage_seam_contract.schema.json` | checkpoint_signal / cross_section_query_result / handover_sections 的完整 JSON Schema | §三（步骤 2-4：信号/断面/三段交接格式） |
| 9 | `public/interface_stub/U6_human_signal_gateway.pyi` | U6 的 notify / ask_user 签名 + Ec7Question 类型 | §三（步骤 6：U6 骨架） |
| 10 | `public/interface_stub/U0_kernel_adapter.pyi` | U0 的 6 接口签名——Task 7 跨进程桥接的契约 | §三（步骤 7：U0 跨进程） |
| 11 | `public/config_template/resource_boundary_declaration.schema.json` | 资源边界声明 DSL（`{agent,action,resource,effect}` 四元组）——Homura 锚点条目格式 | §三（步骤 5：Homura 立起） |
| 12 | `public/schema/governance_event_log.schema.json` | 五类事件 schema——U2 投影器消费的 GovernanceEvent 类型 | §三（步骤 1-4：U2 填肉） |
| 13 | 20260811_S1_阶段集成验证记录.md | S1 闭合证据——确认上游交付物不是"纸面上写了但实际没做到" | §一（输入契约诚实性校验） |
| 14 | current-note.md | S1 遗留项：U0 跨进程通道（**S2 承接**）、台账 UUID（**S2 承接**）、bash 绕过（S3a）、EC-7（S3a） | §八（S1 遗留项承接） |

## 6.2 参考资料——按需读取，不固化到 spec

| 文件 | 用途 |
|------|------|
| 六稿 §7.7（挂载点兑现） | 确认 S1 预留的挂载点（事件投影管道/reply 通道）在 S2 正确接入 |
| 治理行为清册 B 组（8 条行为） | B1-B8 的治理意图——逐条校验实现是否兑现意图时按需读取 |
| `README.md` | 人类向——spec 不应复制其内容 |
