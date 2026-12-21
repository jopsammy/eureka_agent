# A3 闸门包（K4/K7：写面未授权 → 停手返回，不自行裁决）

> 返回对象：主线程（delegator）。触发规则：任务硬约束「写前读 `cherry-write-surface.md`，确认每个待改 cherry 文件在授权清单内；不在清单内 → 停手返回闸门包（不得以「同类文件」外推）」。
> 触发时刻：2026-12-10 ~14:10（开工核对，未写任何 A3 文件）。

## 证据（file-level 核对结果）

A3 需「主进程 + 渲染层双镜像同步补词表」。逐文件核对 `cherry-write-surface.md`（83+ 行，组 I..AT）：

| 目标文件 | 在册？ | 命中条目 |
|---|---|---|
| `R/services/subagent/subagentState.ts`（渲染镜像） | ✅ 在册 | K/f39、S/R15.5g、V/F702 |
| `R/services/subagent/__tests__/subagentState.test.ts` | ✅ 在册 | S/R15.5g（断言区段） |
| `src/main/services/agents/services/channels/subagentState.ts`（主进程镜像） | ❌ **不在册** | 全表无此文件（最接近仅 `channels/sessionStreamIpc.ts`、`channels/ChildSessionCoordinator.ts`） |
| `src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts`（对应测试） | ❌ **不在册** | 同上 |

`cherry-write-surface.md` 禁止项第 2/3 条：「任何未在上表列名的 cherry 文件——无授权」「以泛化路径代替逐文件列名」。故主进程镜像不可写。

## 为何不能只改渲染侧（A3 不能拆半）

`mapMadokaStatus` 双镜像由**同表不变量**守护（渲染侧 `subagentState.test.ts` 与主进程 `subagentState.main.test.ts` 各自比对同一字面表）。只补渲染侧 ⇒ 主进程 T-03 反查（`EurekaAgentService.startChildStreamBridge` :4609 / `invoke` :4609，消费 `channels/subagentState.mapMadokaStatus`）仍 no-op，且双镜像漂移破坏守护测试。故 A3 必须双侧同改 ⇒ 主进程文件未授权 ⇒ **A3 整体暂不实施**。

## 请求裁决（选择题）

- **选项 ①（推荐）**：主线程在 `cherry-write-surface.md` 追加本修复组条目，登记 `channels/subagentState.ts` + `channels/__tests__/subagentState.main.test.ts`（及本轮 `EurekaAgentService.ts` 的 `registerChildRelay`/`emitChildTerminalFrame` 区段 + `terminalFrame.test.ts` 断言区段），随后同一 task 续接落地 A3（含一次只读抓取桥 `data.status` 真实词表）。
- **选项 ②**：A3 降级为「仅渲染侧 + 桥侧归一」另立支线（需桥 `u0_*` 写面，成本更高）。
- **选项 ③**：确认 A3 暂不做，本批仅 A1+A2（自然完成补发自然终态帧 + 发射幂等），A3 作为后续 follow-up。

## 当前进度（不受 A3 阻塞的部分已推进）

A1+A2 在授权文件内，已按红先证实施（见变更档与 `fix/` 证据）；**A3 未动任何文件**（含渲染侧——避免破坏双镜像不变量）。
