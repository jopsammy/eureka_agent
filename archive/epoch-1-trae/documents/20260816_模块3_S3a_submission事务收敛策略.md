# S3a Submission 事务收敛策略（归档摘要）

> 归档日期：2026-08-17
> 来源：根级 `S3a_submission_事务收敛策略.md`
> 状态：方案 B 已实施；Case 3 已通过人类裁决。本文保留决策边界与最终事实，详细实现与验证见同目录 `20260816_模块3_S3a运行时收敛.md`。

## 工程过程

1. 识别 Case 3 的主根因：submission 状态分散于 U0 内存、Cherry 卡片、SSE 与 Geass 子会话推断，无法作为可重启、可查询的事务权威。
2. 采纳方案 B：Madoka 私有 append-only `SubmissionStore` JSONL 账本与可重建投影，U0 仅适配，Cherry 仅呈现，U1 仅审计镜像。
3. 纠正旧语义：`prompt_async` 仅表示调度接受；人类 `approved` 不表示执行完成；`wait=true` 只等待真实终态。
4. 修复真实运行缺口：治理工具完整事务快照、Geass/Homura 独立子会话终态观察、S3a 受控执行最小提示词。
5. Case 3 最终复验使用 `S3a-case3-contract-final-marker-20260817-01`，通过人类裁决。

## 核心约束

- `wait=false`：持久受理后返回可查询快照。
- `wait=true`：仅在 `execution_succeeded`、`execution_failed` 或 `rejected` 返回；不得把 SSE、批准或 prompt 接受当终态。
- contract 仅 Geass 执行，anchor 仅 Homura 执行；失败不得回退 eureka 直写。
- 终态须关联子会话、目标资源重新读取、MD5/结构证据与 U1 镜像。
- S3a 的 `execution_succeeded` 是受控执行事实，不是 S3b 的语义验收或阶段闭合。

## 最终事实

- Case 1：通过，真实核在副作用前 deny，文件不变。
- Case 2：通过，模型实际调用 `governance_submit`，Cherry 呈现 `governance_question`。
- Case 3：通过，批准后 Geass 执行，主线程获得 `execution_succeeded`，`governance_query` 返回完整 `decision`、`dispatch`、`execution` 与 `version`，U1 留痕完整。
- Case 3 通过不等于 S3a 闭合；后续仍需完成其余人类 Case。

## 接续入口

继续执行 `converge-s3a-runtime/checklist.md` 中尚未完成的 S3a 人类 Case。现行状态与运行证据以 `current-note.md` 和 `20260816_模块3_S3a运行时收敛.md` 为准。
