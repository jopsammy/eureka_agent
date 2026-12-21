# 根 `public/schema/CHANGELOG.md` 追加条目（**草案，未落盘**）

> 追加到 `public/schema/CHANGELOG.md` 顶部（现有倒序惯例）。**Geass 执行；TX 侧不写。**

```markdown
## 2026-11-16 —— F701-a TX 终止事务契约族首发（`schema/terminal/` 1.0.0 + `U0_kernel_adapter.pyi` 2.0.0 → 2.1.0 MINOR，经 s0601，**人类 V2 批准**；含 E-9 修正）

> 授权链：人类 V2 裁决（`Q1=A`；`D1=256` / `D2=best_effort 关闭` / `D3=600000` / `D4=conflict_scope 可选` / `D5=全字段 required+显式 null` / `D6=scope.targets[] required` / `D7=不加新成功码`；`Q3=B` 锁 C-1）；E-9 修正提交 `f701a-v2-terminal-20261115-02`（`content_hash 75469517…06c26`）；落盘 = Geass。材料包 = `test_reports/f701a/tx/V2_LANDING_PACKAGE/`；草案/证据 = `test_reports/f701a/tx/contract/**`；落盘前校验 = `test_reports/f701a/tx/v2_landing_precheck_20261116/REPORT.md`（G-5 已修复并复跑）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/`（10 文件） | **1.0.0（全新增）** | 7 份 JSON Schema（Draft-07，`additionalProperties:false`，全字段 required + 可空显式 `null`）+ `terminal_error_codes.json` + 规范性校验器 `validate_contract.py` + 族内 `CHANGELOG.md`。五态事务机、四时间语义、scope/cascade 边界、逐目标 `scope.targets[]`、20 错误码、fencing/lease 前置与写权；`session_state_view.terminal` 以 `$ref` 引用 `terminal_view`（单一源）。**E-9**：`terminal_event.causation_id/correlation_id` 允许 `null`（required 保留，空串仍拒）。 | F701 新核已有 durable terminal/`/state`/active set，但无公共契约权威（`AGENTS.md §4.12` + rules-3）。 | 新增目录，零存量消费者；既有 `schema/subagent/**`（f39 2.0.0）等逐字节未变。必须同步：U0 适配层、BP 投影（须调 `validate_contract`）、IS 最小终态、INT 对账、f39 记录 `confirmedAt` 来源（V3）。 |
| `interface_stub/U0_kernel_adapter.pyi` | 2.0.0 → **2.1.0（MINOR）** | 新增 `TerminationScope/Cascade/Request/Result`、`TerminalRef`、`SessionStateView`、`SessionTerminalEvent`、`TerminalView`、`TerminationError` 与 4 个函数（`request_termination` / `fetch_session_state` / `fetch_terminal` / `replay_session_events`）；`interrupt_session` 签名不变（仅 docstring 补「受理 ≠ 终止」）。`on_missing` 仅 `fail_closed`（D2）；两因果字段 `Required[Optional[str]]`（E-9）。 | 契约需可被 U0 实现强制匹配（rules-3 §二）。 | MINOR（新增类型 + 新增函数）→ 通知依赖模块，不阻断；旧调用零影响。 |

**契约测试**：schema meta 7/7；合法示例 **11/11**；非法 fixture **33/33** 精确拒绝；语义层反例（时间顺序/计数一致/集合对账）全拒；错误码目录 ↔ 信封 20/20 + retryable 绑定；状态机 ↔ 人工 oracle 25 对一致（合法 6）；**RED 17/17 + GREEN 22/22（= 17/22）**；器械自检 3/3；`validate_contract.py` 一致性（G19）。F40 证据：`test_reports/f701a/tx/contract/evidence/TX1-E9-01/**`、`TX1-E9-02/**`。

**落盘校验（G-5 后）**：10 个新文件 sha256 与 `V2_LANDING_PACKAGE/MANIFEST.json` 逐一致；`validate_contract.py` 在扁平布局可直接运行（null 合法 / 空串拒）；pyi 头 `# @version 2.1.0` 且 diff 仅新增。

**回滚**：删除 `public/schema/terminal/` 10 文件 + 还原 `U0_kernel_adapter.pyi` 至 2.0.0（按 `pre_snapshot.json`）+ 撤销本条；既有契约无需还原。详见 `V2_LANDING_PACKAGE/LANDING_STEPS.md §回滚`。
```
