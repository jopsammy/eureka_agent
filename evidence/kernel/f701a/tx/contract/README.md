# F701-a TX-1 契约草案（索引）

> **状态**：`草案（V2 待批，未冻结）`。**不在 `public/`**；本目录为证据域草案（写面 = `test_reports/f701a/tx/contract/**`）。
> **上游**：`F701-a-TX spec v1.1` §四/§五/§六；F701 核 spec §7.1/§7.2/§九、I-5、J3、J12。
> **下游**：TX-2..7、BP（I-01）、IS（I-02/I-03）、INT（I-05）。
> **一句话**：把"终止"从 `abort 回执 + idle 推断"升级为**可确认一次、可重放、可对账**的 durable 事务契约——但**尚未在真实核上验证**。

## 一、怎么用本目录

| 你是 | 先读 |
|---|---|
| 人类 / V2 裁决 | `V2_PACKAGE.md`（裁决选项 + 影响 + 证据索引） |
| BP / IS 实现者 | `consumer_matrix.md` → `schema/terminal_event.schema.json` + `schema/terminal_view.schema.json` + `time_semantics.md` |
| TX-2..7 执行者 | `state_machine.md` + `state_machine.json` + `fencing_lease_write_rights.md` + `scope_cascade_matrix.md` |
| INT / 对账 | `consumer_matrix.md §四` + `alignment_existing_termination_contracts.md §三`（C-4 对账公式） |
| GN-004 / 审查 | 本文件 → `V2_PACKAGE.md §五`（主张-证据表）→ `evidence/**` 复算 |

## 二、文件清单

| 文件 | 内容 |
|---|---|
| `schema/termination_request.schema.json` | `TerminationRequest`（命令，非 durable） |
| `schema/terminal_transaction.schema.json` | `TerminalTransaction`（五态控制记录） |
| `schema/terminal_event.schema.json` | `TerminalEvent`（`session.terminal`，终止真相） |
| `schema/terminal_view.schema.json` | `TerminalView`（读模型） |
| `schema/session_state_view.schema.json` | `SessionStateView`（`/state`） |
| `schema/terminal_error.schema.json` | 错误/受理信封 |
| `schema/terminal_error_codes.schema.json` + `error_codes.json` | 错误码目录（20 条） |
| `state_machine.md` / `state_machine.json` | 五态 + 6 条合法转移 + 守卫 + 幂等回放 + 恢复 |
| `oracle/transitions_expected.json` | **独立人工 oracle**（spec §4.2 转写，25 对矩阵） |
| `scope_cascade_matrix.md` | scope(node/subtree/set) × cascade 四字段边界 + 非法组合 |
| `time_semantics.md` | accepted/terminal/committed/confirmed 四时间 + 顺序不变量 |
| `fencing_lease_write_rights.md` | 提交前置 5 条 + 接管规则 + 写权表 |
| `consumer_matrix.md` | 谁能读什么 / 不得写什么 / 单向流 |
| `schema_version_policy.md` | MINOR/MAJOR/PATCH 判定 + 严格 null 策略代价 |
| `pyi_diff_proposal.md` | `U0_kernel_adapter.pyi` 2.0.0→2.1.0 提案（不落 public） |
| `CHANGELOG_entry_proposal.md` | 根 CHANGELOG 追加条目草稿 |
| `alignment_existing_termination_contracts.md` | **与 f39 终止契约的对齐与 4 处张力（C-1..C-4）** |
| `examples/**`（10） | 合法载荷（subtree/cascade 全链 + 错误 + 回放） |
| `fixtures/invalid/**`（28）+ `fixtures/semantic/**`（3） | 反例（schema 层 28 + 语义层 3） |
| `tests/tx1_contract_redgreen.py` | 离线校验 + 红先证两跑（经 F40 执行） |
| `validate_contract.py` | **规范性语义校验器**（schema + 四时间顺序 + 计数/集合不变量）；**下游必调** |
| `review/A/**`、`review/B/**` | 外置独立复核与对抗审计（A：盲复算/复跑；B：找洞与修复复核） |
| `evidence/**` | F40 证据（九件套 + TX 追加 `assertions/red_green/fixture`） |
| `V2_PACKAGE.md` | **V2 人类裁决材料** |

## 三、复算命令（离线；无 dev / 无核 / 无桥）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/tx/contract/tests/tx1_contract_redgreen.py `
  --script-arg --out --script-arg test_reports/f701a/tx/contract/evidence/<CASE>/<CASE> `
  --case-id <CASE> --evidence-dir test_reports/f701a/tx/contract/evidence/<CASE> `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

> 现行通过证据：`evidence/TX1-E9-01/**`（PASS，RED 17/17 + GREEN 22/22（= 17/22），wall 0.55s）。
> 已知 BLOCKED 记录：`evidence/TX1-CONTRACT-OFFLINE-01/**`（`whole=300s` 未带审批 → 适配器拒绝 spawn；保留作为审批门生效证据）。
> **契约不变量（四时间/计数/集合）不在 JSON Schema 里**：draft-07 无法表达；权威执行点 = `validate_contract.py`，测试 G16–G19 与 `review/B` 均以其为准。

## 四、明确不主张

- 不主张核侧已实现 `session.terminal` / `/state`；
- 不主张 BP/IS 已可消费（TX-CP1 未过）；
- 不主张 exactly-once / confirmedAt / scope-cascade 已证明（属 TX-2/3/4）；
- 不主张 TX 或 F701-a 闭合；R14 未跑。
