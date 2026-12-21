# f34 RootTerminalRecord 契约落位（s0601 MINOR 1.1.0 → 1.2.0）

- 提交：`f34-root-terminal-record-1.2.0-20261104`
- 人类裁决：2026-11-04 显式批准（chat「批准」）
- 执行：Geass（契约管理者）
- 落位时间：2026-11-04
- 自校验：`validation.json`（34/34 checks，`all_ok=true`）

## 一、写入文件与 SHA256

### 变更后（public）

| 文件 | 版本 | 大小 | SHA256 |
|---|---|---|---|
| `public/schema/subagent/root_terminal_record.schema.json` | 1.0.0（新增） | 3662 B | `0121136c9c5f8df7891f2725802fb610499ba860df89adc5d927e7fd7a8d8b75` |
| `public/schema/subagent/subagent_cluster_actions.schema.json` | 1.1.0 → 1.2.0 | 16876 B | `49e3545aa2b12172c1324ce9192411d22b5ee807cb01ea6787788f2337a00589` |
| `public/schema/subagent/CHANGELOG.md` | 新增 1.2.0 条目 | 14370 B | `3f491fc16f49a4ea922695d046b4f5517eba085f01eac82bbfdc40b73ff0b00b` |
| `public/schema/CHANGELOG.md` | 新增 2026-11-04 条目 | 59096 B | `cb8cf026cc52a50ea6d8403053d7b508dfd1fee952a76796fa49036236a322cb` |

### 变更前（快照 `pre/`）

| 文件 | SHA256 |
|---|---|
| `pre/subagent_cluster_actions.schema.json` | `77769025a4fc0b8ad48b1fccf94ba4ab385bbae0a9dd86370d4c64ed8b84c130` |
| `pre/subagent_CHANGELOG.md` | `97018468f552896c9eb5e5d741a817072222a4a45c6a3b05f929bdf373b349e0` |
| `pre/root_CHANGELOG.md` | `e692fd9914faaf16469ab09aca77a2e058165fb3ced5c05ff65552d94277c197` |

## 二、变更内容（精确 diff）

`subagent_cluster_actions.schema.json` 仅 3 处变化（见 `schema.diff`）：

1. `$comment`：@version 1.1.0 → 1.2.0，追加 1.2.0 变更说明，保留 1.1.0/1.0.0 历史文本。
2. `ClusterTerminateResult.record`：`$ref TerminalRecord` → `oneOf [TerminalRecord, RootTerminalRecord]`，描述补充 1.2.0 分形判别。
3. `ClusterTerminateResult.description`：补充 1.2.0 根记录说明。

**未改动**：`definitions.TerminalRecord`（M13 15 字段 / `parentSessionId` 必填非空 / `scope=node|subtree` / `allOf` 约束）逐字不变；`TerminalEvidence` / `TerminalReasonCode` / `TerminalCause` / `TerminalState` / `TerminalActor` / `ClusterTerminateScope`、`namespace`、`invokeHandlers`、`errorCodes` 均不变（JSON 深比对通过）。

## 三、校验结果

`validation.json` 34 项全过：

- JSON parse：2/2；
- Draft-07 meta 自校验：2/2；
- @version：1.2.0 / 1.0.0 各 1；
- `oneOf` 唯一命中：root → RootTerminalRecord（valid）+ TerminalRecord（invalid）；child → TerminalRecord（valid）+ RootTerminalRecord（invalid）；`ClusterTerminateResult` 全量：root/child/缺省合法、空 record 拒绝；
- 红先证（反事实必须被拒）：`parentSessionId=self` / `parentSessionId=""` / `actor=human` / `scope=subtree` / `state=cancelled` / `cause=human_terminated` / `evidence<2` / 额外属性，8/8 拒绝；
- M13 回归：`definitions.TerminalRecord` 等 7 项定义 + `errorCodes` / `namespace` / `invokeHandlers` 逐字不变；子记录在 pre/post 两侧均通过。

## 四、回滚

```powershell
# 1) 删除新增文件
Remove-Item -LiteralPath "D:\eureka_agent\public\schema\subagent\root_terminal_record.schema.json"
# 2) 还原主契约与两份 CHANGELOG
Copy-Item -LiteralPath "D:\eureka_agent\test_reports\f34\w1\root_semantics_20261104\geass_landing_20261104\pre\subagent_cluster_actions.schema.json" -Destination "D:\eureka_agent\public\schema\subagent\subagent_cluster_actions.schema.json" -Force
Copy-Item -LiteralPath "D:\eureka_agent\test_reports\f34\w1\root_semantics_20261104\geass_landing_20261104\pre\subagent_CHANGELOG.md" -Destination "D:\eureka_agent\public\schema\subagent\CHANGELOG.md" -Force
Copy-Item -LiteralPath "D:\eureka_agent\test_reports\f34\w1\root_semantics_20261104\geass_landing_20261104\pre\root_CHANGELOG.md" -Destination "D:\eureka_agent\public\schema\CHANGELOG.md" -Force
```

无数据迁移、无实现代码改动；回滚后 1.1.0 契约与 M13 子节点语义完全恢复。

## 五、下游适配提示（仅登记，不扩展分析）

- `cherry-studio-v1.9/.../EurekaAgentService.ts` / `F34EMainActionServer.ts`：`record` 消费需容忍 `scope=root` / `parentSessionId=null`。
- 模块0 guard `f34_eureka_guard.py`：`_terminal_projection` 已按字段子集工作；根路径 `parentSessionId=null` 不转空串。
- f27 集群树：不消费 root 记录；人类 root 树终止仍 FORBIDDEN。
- M2/M3/M4/M9/M10 对 subagent record 投影不变。
- f34 变更档 §5.4 残余「public 契约待 Geass s0601 MINOR 落位」现可更新为已落位（由 f34 支线自行更新，本域不代写）。

## 六、治理口径说明

`governance_query f34-root-terminal-record-1.2.0-20261104` 返回 `awaiting_human`；`submission_events.jsonl` 当前仅见 `accepted` + `question_asked`，未见 `human_approved`/`human_rejected` 事件。本次写入依据 = 人类在本任务中显式「已批准」指令；建议主线程/治理面补记裁决事件，使账本与执行状态一致。
