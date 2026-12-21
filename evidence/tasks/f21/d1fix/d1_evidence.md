# F21 D1 修复批证据汇总（d1fix）

> 立案：rverifyB §五 D1（`test_reports/f21/live/rverifyB/rverifyB_report.md`）。
> 方法：popper-sword-coding（证据勘察 → 真实信封 RED → 最小外科 → 反事实两跑 → 全量回归）。
> 范围纪律：仅改 `traceAggregator.ts` + 其测试文件；零 public/、零桥接、零核、零模块8；未重启 dev、未清场、未 spawn、未 reload。

## 1. 缺陷与根因（file:line）

- 根因：`cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts` 原 `:165`
  `const sessionId = asString(event.sessionID)` —— 单读顶层，无 data 层回退。
- 真实信封：`modules/模块0_核适配层/u0_kernel_adapter.py:970-972`（`_mk_mapped_event` = `{id,type,data}`）+
  `:1087-1092`（base 内 `sessionID`）——顶层恒无 `sessionID` ⇒ live 帧 `session_id` 恒空。
- 对照口径：`EurekaAgentService.ts:224-229` `fieldOf()`（data 优先、顶层兜底）。
- 修复点：`traceAggregator.ts:172` `asString(data.sessionID) || asString(event.sessionID)`（修复后行号；原 :165）。

## 2. 红归因锚（三件套）

- **defect_stack（缺陷栈）**：
  - `AssertionError: expected { session_id: '', …(6) } to match object { session_id: 'ses_main', …(3) }`（既有用例①，帧其余字段全对）；
  - `frame term:k-27 须取 data.sessionID 真值: expected '' to be 'ses_main'`（新用例①）；
  - `expected '' to be 'ses_A'`（新用例②，跨会话）。
  - 原文 → `red_real_envelope.txt`。
- **log_line（系统侧可观测）**：rverifyB §五 D1 live 实测——所有终端帧 `session_id=''`、分组 `data-session-id=""`、
  9 tab 混组（含并行分支 `sleep(240)`）、xterm agent 标签 `(未命名)`（同报告 groups 字段与帧 `r1b_g4g5_maximized_full.png`）。
- **state_snapshot（注入前后）**：
  - 注入（真实信封，sessionID 仅在 data）→ 修复前：`session_id: ''`；
  - 修复后：`'ses_main'` / 跨会话 `'ses_A'` vs `'ses_B'`（组内单值、组间互异）；
  - 反事实：故意断言跨会话同值 → `expected 'ses_A' to be 'ses_B'`（AssertionError）。
- **归因论证**：`frame.session_id` 的唯一生产者 = `traceAggregator.handleKernelEvent` 单点读取（旧 :165）；
  RED 中帧其余字段（command/agent/exit_code/帧序）全对 ⇒ 空值只能来自该读取；22 用例收集执行、
  18 通过 ⇒ 排除「测试未加载被测文件」的器械解释。

## 3. 两跑制（RED → GREEN）与反事实

| 跑 | 命令（`run_vitest.py`，python subprocess，cwd=cherry realpath） | 结果 | 证据 |
|---|---|---|---|
| RED（未修） | `… run --project main src/main/services/idepanel/__tests__/traceAggregator.test.ts` | **4 failed / 18 passed (22)** | `red_real_envelope.txt` |
| GREEN（修复后） | 同上 | **22 passed (22)** | `green_traceAggregator.txt` |
| 反事实 RED-B | 临时件 `d1cf.tmp.test.ts`（跑毕即删，不入库） | **2 failed（均 AssertionError）** | `redB_counterfactual.txt` |

RED 失败形态（4）：既有用例①（session_id 空）、既有用例④子会话（resolveAgent 收 '' → 'eureka'≠'GN-004'）、
新用例①（真实信封取值）、新用例②（跨会话隔离）。新用例③（顶层兜底）/④（双缺→空串）两态皆绿 = 兼容守卫。

## 4. 回归与静态检查

| 项 | 数字 | 证据 |
|---|---|---|
| cherry idepanel 全量（含 traceAggregator 22 / e7Adversarial 12 / idePanelContract 66） | **25 文件 / 273 passed**（基线 269 + 4 新增，零劣化） | `regression_cherry_idepanel.txt` |
| cherry typecheck:node（tsgo） | **EXIT 0（零诊断）** | `typecheck_cherry_node.txt` |

## 5. 文件哈希（改前 → 改后）

| 文件 | SHA256（改前） | SHA256（改后） |
|---|---|---|
| `traceAggregator.ts` | `F88006F1B8F7760157AF4249451DEF20A06470143E5002F5C0A7A88E40509166` | `954596757057EE8A8779DD4D5714EAE8D5B1068C909396336D67578D946C108A` |
| `traceAggregator.test.ts` | `609CEC1E8DCDFFA43E39DB3942FAF6C9E0697CFF40FDB41B1F387B76E6552C36` | `73E0FBCB979AB5A93FEF34DA91C7EC59AB8C05AB2CF8C1DA4AF06E5FD1882888` |

## 6. 未闭合项（遗留登记）

1. **live 复验**：终端分组 `data-session-id` 非空 + 跨会话隔离需 **dev 重启消费新代码**后由统一活测批复核——
   当前 dev 被并行分支（F17/F19/F20）活跃使用，本批禁重启（预期遗留，非缺陷）。
2. 并行分支同文件写冲突核对：F17/F19/F20 spec/evidence 均未列 `traceAggregator.ts` 为写面；
   改前 mtime = 2026-10-06 18:39:03（B1 批产物），与 rverifyB 记录一致，无变更冲突迹象。

## 7. 证据清单（本目录）

`run_vitest.py` · `red_real_envelope.txt` · `green_traceAggregator.txt` · `redB_counterfactual.txt` ·
`regression_cherry_idepanel.txt` · `typecheck_cherry_node.txt` · 本文件。
