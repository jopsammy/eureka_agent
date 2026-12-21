# R2-4 · f34 final（部分）· 叶交付报告

> 叶：W1-β / G2 / **R2-4**（general subagent）；组 lead = G2 主会话。
> 日期：2026-10-24。第二落点：`test_reports/f27/r2r3/g2/wp-4/`。
> **本叶范围**：代码 + 单测（f34 guard 投影 / 主进程 action server）。**不含**内核 M13 修改、真机窗口。

---

## (1) 工程过程（按序）

1. 读组级契约 `test_reports/f27/r2r3/g2/GROUP_CONTRACT.md`、M13 契约
   `test_reports/f27/v10_3_contract/m13/contract.md`（§2.3/§3.2/§8）、批档
   `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §2.1 R2-4、f34 四锚。
2. 核对 R2-1 已落改动（`f34_hang_guard.py:94` 含 `human`；`f34_eureka_guard.py` 已 add-only 透传 `record`）——
   **本叶不重复改语义**。
3. 主进程 action server：`parseTerminateRequest` 增可选 `idempotencyKey/note/tags/reasonCode`；
   default handler 以第 4 实参透传；响应原样回传 `record`。
4. f34 guard：新增 `_terminal_projection`；`_construct_cancel_reason` 增可选 `terminal`；
   receipt / terminate result / 事件 add-only 携带；`_post_terminate` 在有 record 时跳过父 prompt fallback
   并落 `parent_notification_skipped`；无 record 时 fallback 保留但标 `recordAbsent/parentState=unknown`；
   root repacing 事件补 `syntheticContinuation/newTurn/originSource`。
5. 测试：主进程 vitest（18 例）、f34 pytest（23 例）、hang guard logic+integration（37 例）；
   全部含 RED→GREEN（`red_green` 两跑制）。
6. T2/T3 证据域文档 + 静态可复算脚本（只读历史证据，未跑真机）。

### 改动文件（file:line）

| 文件 | 关键点 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts` | `:33` reasonCode 类型/枚举；`:166` `optionalNonEmptyString`；`:176` `optionalTerminateNote`（≤120）；`:194` `optionalStringArray`；`:214` `optionalTerminalReasonCode`；`:231` `parseTerminateRequest`；`:347` `terminate: async`（第 4 实参 options） |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts` | 新增 6 例（旧载荷兼容 / 可选字段透传 / 空 options / 400 负例 / record 原样回传 / 无 record 不伪造） |
| `modules/模块0_核适配层/f34_eureka_guard.py` | `:96` `FALLBACK_RETIRED_CONDITION`；`:718` `_terminal_projection`；`:732` `_construct_cancel_reason(terminal=)`；`:778` `_notify_parent_fallback`（`recordAbsent/parentState`，`:868` 起）；`:898` `_root_repacing_event`（synthetic 标记，`:910-916`）；`:1041` `_emit_parent_fallback_skipped`；`:1070` `_post_terminate`（record ⇒ 跳过 fallback）；`:1116` `terminate_session`（receipt/result terminal） |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | R2-4 四例（record 投影 + fallback 退役 / 无 record unknown / root synthetic / CANCEL_SOURCES 幂等） |
| `modules/模块0_核适配层/f34_hang_guard.py` | **本叶未改**（`CANCEL_SOURCES` 的 `human` 为 R2-1 改动；本叶仅补测试断言） |
| `test_reports/f34/r2r4/**` | `T2_STREAM_EVIDENCE.md`、`T3_TERMINAL_PROJECTION.md`、`verify_r2r4_static.py`、`STATIC_CHECK.json`、`logs/static_check.log` |
| `test_reports/f27/r2r3/g2/wp-4/**` | 本 REPORT + `logs/`（4 份测试日志 + typecheck 日志） |

### 关键语义（复述契约，不扩张）

- 有 `record` ⇒ `terminal` 子集（7 必填 + `note/tags/reasonCode`）进入 `cancelReason` / terminate 结果 /
  观察事件；同 `frameId`；**父 prompt fallback 不调用**（结构化投影已具备）。
- 无 `record` ⇒ fallback **保留**（内核 M2/M3 未落地），事件显式 `recordAbsent=true` /
  `parentState='unknown'`；**不得**伪造已终止。
- fallback 退役条件 = `M2/M3_landed`（当前未满足）。
- root 自身 continuation 标 `syntheticContinuation=true` + `newTurn=false` +
  `originSource='synthetic_inherited'`；child 无此标记；f34 不写渲染层 VM、不伪造 `originInputId`。
- 旧 3 字段 `/terminate` 载荷仍合法；非法可选值 400。

---

## (2) 交接状态

| 项 | 状态 |
|---|---|
| R2-4 代码（f34 guard 投影 + main action server） | **已实现，通道 A 绿** |
| 单测 / 契约测试 | **全绿**（见下） |
| T2/T3 证据域文档 | **已落**（明确标注非实测） |
| 内核 M13（M2 `CancelReason.terminal`/`source=human`、M3 `task.ts`） | **未启动（不属本叶）→ 当前不可判定** |
| 真机窗口（MDLT/CDP/共享核桥） | **未执行 → 当前不可判定** |
| 渲染层 VM（originInputId / newTurn） | **不属本叶 → 当前不可判定** |

### 测试 rc / 通过数

| 测试 | 命令 | rc | 结果 | 日志 |
|---|---|---|---|---|
| main vitest | `vitest run --project main ... F34EMainActionServer.test.ts` | **0** | **18 passed / 18** | `logs/main_F34EMainActionServer.log` |
| f34 eureka | `python -m pytest test_f34_eureka_guard.py -q` | **0** | **23 passed**（36.05s） | `logs/pytest_f34_eureka_guard.log` |
| f34 hang guard | `python -m pytest test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py -q` | **0** | **37 passed**（8.99s） | `logs/pytest_f34_hang_guard.log` |
| R2-4 定向 | `pytest -k "terminal_projection or record_absent_fallback or root_repacing_marks or cancel_sources_include_human_idempotent"` | **0** | **4 passed / 4**（5.87s） | `logs/pytest_r2r4_targeted.log` |
| 静态证据复核 | `python test_reports/f34/r2r4/verify_r2r4_static.py` | **0** | `allStaticChecksOk=true`；`liveExecutedInThisLeaf=false` | `test_reports/f34/r2r4/logs/static_check.log` |
| typecheck:node | `tsgo --noEmit -p tsconfig.node.json --composite false` | **2** | **唯一错误非本叶文件**：`channels/__tests__/clusterActionsContract.test.ts(291,9) TS6133`；本叶改动文件无错误 | `logs/typecheck_node.log` |

RED 优先证明：新判据全部走 `red_green()` 两跑制（先反事实 `AssertionError` 再正向），
落账 `test_reports/f34/f34e/main_action/red_green.jsonl` 与 `.../selfcheck.jsonl`。

---

## (3) 最终结果

### 产出物清单

- 代码：上表 4 个文件（2 生产 + 1 测试 + 1 未改声明）。
- 证据文档：
  - `test_reports/f34/r2r4/T2_STREAM_EVIDENCE.md`
  - `test_reports/f34/r2r4/T3_TERMINAL_PROJECTION.md`
  - `test_reports/f34/r2r4/STATIC_CHECK.json`（+ `verify_r2r4_static.py`、`logs/static_check.log`）
- 测试日志：`test_reports/f27/r2r3/g2/wp-4/logs/`（5 份）。

### 验证结论（三值）

| 面 | 结论 | 依据 |
|---|---|---|
| 主进程 `/terminate` 可选字段 + 第 4 实参 + record 原样回传 | **已闭合（通道 A）** | vitest 18/18 rc0 |
| f34 `terminal` 投影 / fallback 退役 / unknown 标注 / root synthetic 标记 | **已闭合（通道 A）** | pytest 4/4 定向 + 23/23 全量 |
| 内核 M2/M3 投影到达父 LLM | **当前不可判定** | 未改 `opencode/**`（不属本叶），G-M13-08/G-M13-09 仍开放 |
| 真机 stream / terminate 端到端（T2/T3） | **当前不可判定** | 未跑 MDLT/CDP、未启 dev、未重启共享核桥 |
| 渲染层 VM（origin / newTurn 呈现） | **当前不可判定** | H3=D 归渲染层，f34 只落事件标记 |

### fallback 退役条件（显式）

- `FALLBACK_RETIRED_CONDITION = "M2/M3_landed"`（`f34_eureka_guard.py:96`）。
- 现状：内核 `CancelReason` 无 `terminal`/`source=human`、`task.ts` 后台注入无
  `cancelled/taskResult/frameId` ⇒ **fallback 代码保留**，仅在有 `TerminalRecord` 时跳过并落
  `parent_notification_skipped`。
- 退役前提：M2/M3 落地 + 真机双通道（A+B）复跑通过；本叶不满足、也不声称满足。

### 回退路径

- 改前快照：`test_reports/f27/r2r3/snapshots/pre/g2/`（`MANIFEST.json`，含 sha256/size/mtime）。
- 本叶改动文件的前快照 sha256：
  - `F34EMainActionServer.ts` `91d8c4fb…cdb81d`（16957B）
  - `__tests__/F34EMainActionServer.test.ts` `fd074bb2…4edec3`（13113B）
  - `f34_eureka_guard.py` `80236825…3ab179a`（50686B）
  - `test_f34_eureka_guard.py` `bdfc9c74…86d557`（70068B）
  - `f34_hang_guard.py` 快照 `36e91246…7e6a4`（100930B）→ 现 `2c6352c4…45036`（100939B）：
    **差异由 R2-1（CANCEL_SOURCES 加 `human`）产生，不是本叶改动**。

### 残余 / 需 lead 裁决

1. 本叶**无需 lead 裁决的阻塞**；无写面越界（未触 `public/**`、`.trae/specs/**`、`AGENTS.md`、
   `current-note.md`、`vitest.config.ts`、`clusterTree.ts`、`subagentState.ts`；未改 `opencode/**`；
   未重启共享核/桥/dev）。
2. **提请 lead 注意（非阻塞）**：
   - `typecheck:node` 全仓红 = `channels/__tests__/clusterActionsContract.test.ts(291,9)` TS6133，
     属 G2 其它叶写面，需由对应 owner 处理，避免合并批复跑时归因到 R2-4。
   - 本叶把「有 record ⇒ 跳过父 prompt fallback」实现为**按 record 存在性**判定，而不是按
     `M2/M3_landed` 开关；理由是契约要求「有 record ⇒ 结构化投影已具备」。若 lead 认为在 M2/M3
     未落地期间仍需保 fallback 双保险，请回退该 gate（一行判断），本叶按裁决调整。
   - 内核 M2/M3 与真机窗口仍为 infra train 前置，本叶不得计入 T2/T3 闭合。
