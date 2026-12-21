# f34 C-f34-3 根会话语义 · 闸门包（GN-004 + 人类 [V]）

> 提交方：f34 实现叶（2026-11-04）
> 回修：2026-11-04 GN-004 CAUTION-PASS 后（P1-3 措辞精确化 + P2 修复/登记；产品语义未改）
> 变更档：`.trae/documents/20261104_模块0_f34根会话语义特殊处理.md`
> 证据根：`test_reports/f34/w1/root_semantics_20261104/`

## 一、结论摘要

- 人类授权已落地：eureka 根 = 一等会话；`parentSessionId=null` 合法；guard 发起 root 终止走**专用门**并产出 `RootTerminalRecord`。
- dev-41 live（真实 eureka 根 + 受控 provider 挂起）：root strict → main-action 终止 → 起搏 → 恢复，**三路同帧 PASS**，`mismatch=false`，无 fallback。
- 人类自控 root 仍 FORBIDDEN；f27 集群树语义不变；M13 子代理 record 15 字段不变。

## 二、证据索引

| 证据 | 路径 |
|---|---|
| live 摘要 | `live/SUMMARY.md` |
| live 逐项 checks + red-first + selfcheck | `live/live_root_strict.json` |
| live 原始观测 | `live/result.json` |
| guard 事件 | `live/CASE_ROOT/guard/events.jsonl` |
| 清理 | `live/cleanup_dev41.json` |
| cherry 单测 | `vitest_root_terminal.log` |
| cherry 回归 | `vitest_regression.log` |
| guard pytest（4 文件 91 例） | `pytest_f34_guard.log` |
| typecheck:web / node | `typecheck_web.log` / `typecheck_node.log` |
| 契约正/反样例 | `contract_check.py` / `contract_check.log` |
| P1/P2 处置单 | `DISPOSITION.md` |
| 契约提案包 | `contract_package/root_terminal_record.schema.json` |

## 三、待裁问题（选择题）

**Q1（契约）**：是否批准 `RootTerminalRecord` 作为 M13 `TerminalRecord` 的新增兄弟契约（MINOR 1.2.0），交 Geass 落位 `public/schema/subagent/root_terminal_record.schema.json`，并在 `ClusterTerminateResult.record` 扩为 `oneOf [TerminalRecord, RootTerminalRecord]`？
- A1 批准（推荐）：Geass s0601 MINOR 落位 + 重跑 public 契约测试。
- A2 要求修改：请指出字段/约束。
- A3 暂停：保持提案包，代码暂以本地类型运行。

**Q2（三路同帧口径）**：是否接受 root「三路同帧」= **1 个 frameId + ②③ 两份 guard 投影**（不是三个独立本源）——① `result.terminal` = `RootTerminalRecord.frameId`；② `cancelReason.terminal` 为同一记录投影；③ `kernelSessionTerminal.terminal` 由 guard **再次 `terminate`** 取得核 session-level 回应后附着同一记录投影（核端点硬编码 `reason=hung`/`source=arbiter`，无 native terminal/frameId，故 `nativeTerminalPresent=false` + `terminalOrigin=guard_projection_attached`）；父 task part = N/A？
- B1 接受（推荐）。
- B2 要求改为「核原生 terminal」：需改内核（基线零改动红线），本叶不做。
- B3 其他：请说明。

**Q3（C-f34-3 推进）**：是否接受在 T1/T8 另行核算的前提下，以「root-auto 行为 + root/child 主行动 TerminalRecord」技术面推进到人类终签？
- C1 接受（推荐）。
- C2 要求本批补 T1/T8：请给窗口。
- C3 保持未闭合。

**Q4（f27 边界确认）**：确认 f27「人类不得 root 树终止」语义未变（human root 仍 FORBIDDEN；仅 `driver=guard` 专用门开放）？
- D1 确认（推荐）。
- D2 要求变更：需另立 f27 批。

**Q5（typecheck 预存在错误）**：是否接受 `typecheck:node` 的 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046` 与 `typecheck:web` 的 `R2C1DetailSafe.r2c1.test.tsx(17,10/28) TS2305` 均为**预存在、非本批写面**，不在本批修复、留待独立支线？（本批未修改这两个测试文件，文件 mtime 为 2026-10-27 / 2026-10-25。）
- E1 接受（推荐）：独立支线修复。
- E2 要求本批修复：请授权写面（本叶当前不持有这两个文件的写权）。

## 四、已知残余（不阻塞技术签收）

1. `public/**` 未写（契约交 Geass）。
2. `typecheck:node` 剩预存在 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`；`typecheck:web` 剩预存在 `R2C1DetailSafe.r2c1.test.tsx(17,10/28) TS2305`。两者均早于本批、非本叶写面（见 Q5）。
3. root 第③路 terminal 为 guard 同帧投影：由 guard 再次 `terminate` 取得核 `cancelReason`（端点硬编码 `reason=hung`/`source=arbiter`），核原生无 terminal/frameId，故 `nativeTerminalPresent=false`；父 task part N/A。**不是三个独立本源**。
4. C-f34-3 / CP-f34-2 / CP-f34-final 三值 = **未闭合**（待本闸门 + T1/T8 核算）。
