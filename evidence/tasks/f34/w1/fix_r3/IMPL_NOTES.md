# f34 守卫归因 + T3-1 严格收口 · 实现说明（IMPL_NOTES）

- 叶：GL-S5-W1-INFRA / f34「守卫归因 + T3 严格收口」叶
- 变更档：`.trae/documents/20261103_模块0_f34_守卫归因与T3严格收口.md`（issue_id `模块0-20261103-05`）
- 本轮范围：**代码 + 离线单测**；live 由 GL 合窗排程（未起 dev / 未连 CDP / 未碰 4096 / 8770）

## 一、改前 / 改后 SHA256

| 文件 | 改前 | 改后 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `3E14F7144685A1A01BCE6562D510EB46AAEBE1B3BC7CC7039104A2E4E32F3431` | `956E4A8E9F0F28E19970B6200E545BDD6D8C76ABF69E5A428AC52B122B5FA63D` |
| `cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts` | `AB910080EA3A7E0D148A148A2ADB01B943DB5E71C57483C049E2E5964A1F4E2B` | `E1AE9941048870EAAD5E7E43B30F954B5AD8F8CA830D5F0CBA25C47A0C9ECFD1` |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts` | `58F56F0EBD2A0DE061D7BFF5798C0D3E27BBF6A4A85442EA36E39B5C06879163` | `77A7E59253F341251B0428F3C88B441E49B94B37CCE57267C5C8AB03D65F53B5` |
| `modules/模块0_核适配层/f34_eureka_guard.py` | `117349CA822DDEF0A9F3E11DF6F67F6F3DE46C3B2C3DCE5B1191820FFC6213BB` | `712E598B57609196165026BC52BC65C70974406BA7718DCF5DC0E0C488E660FF` |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | `86357286234739EF4129AB2879938D0AE808900446047BE706974382DC0B40C7` | `2547491FFAEE2664A6FF803B07D61AC750CFA59E9273D3A5C021185FCD017FF8` |
| `test_reports/f34/w1_live/guard_map_20261103/guard_case.py` | `FF5C663FC5F6F8D9AFF4656710A53F2F40116ADC93A4BE35A4293B29FDE7A32C` | `A2CC12B7DC191260CAAF594449FB1DDAB7D4E4B61116314B55B87047B819A47E` |

## 二、A. record 归因（逐文件 + 行号）

### 1. `EurekaAgentService.ts`（I 组；仅归因区段）

| 位置 | 改动 |
|---|---|
| `:4975-4999` | 新增 `ClusterTerminateDriver = 'human' \| 'guard'`、`TerminalAttribution`、`HUMAN_TERMINAL_ATTRIBUTION`、`GUARD_TERMINAL_ATTRIBUTION`、`CLUSTER_TERMINATE_DRIVERS`、`resolveTerminalAttribution()` |
| `:5395-5401` | `ClusterTerminateOptions` 新增 `driver?`（缺省 = human） |
| `:5612-5617` | `assertClusterTerminateOptions`：`driver` 闭集校验（非法值 fail-loud） |
| `:5682` | `terminateClusterNode`：`const attribution = resolveTerminalAttribution(options?.driver)`（只解析一次） |
| `:5728-5734` | `terminalContext` 的 `actor/state/cause` 改用 `attribution` |
| `:5773-5797` | 返回态改为 `terminalContext.state`（human → `cancelled`；guard → `failed`）；record 传入 `attribution` |
| `:5544-5574` | `buildHumanTerminalRecord` 增加 `attribution` 参数并落 record 三元组（evidence/15 字段结构不变） |
| `:5233-5236` | `stopGovernanceChild`：仅 human（`cancelled + human_terminated`）向协调器传 `terminal`；guard 不传（协调器缺省即 failed，其文档语义「guard/system/全局停止」） |
| `:5339-5342` | 第二终态帧发射加 `emittedTerminalContextFrame` 抑制（guard 已由终止上下文帧发射，不重复；`succeeded` 竞态仍发） |

**human 路径是否守住**：是。缺省 `driver`（或 `driver:'human'`）→ `HUMAN_TERMINAL_ATTRIBUTION`；
`terminalContext`、`stopGovernanceChild` 的 terminal 选项、record、返回态、终态帧全部与改前同值；
`EurekaAgentService.f27ClusterActions.test.ts`（43）、`m13AbortTerminal`（6）、
`terminalFrame`（11）、`e1e2`（8）共 **68 passed** 佐证。

### 2. `F34EMainActionServer.ts`（I 组；仅必要区段）

| 位置 | 改动 |
|---|---|
| `:33-34` | `F34ETerminateDriver = 'human' \| 'guard'` + 闭集常量 |
| `:78` | `F34EMainActionTerminateRequest.driver?` |
| `:237-248` | `optionalTerminateDriver`（出现时校验；缺省不写键） |
| `:267/:272` | `parseTerminateRequest` 解析并按需展开 `driver` |
| `:378` | 默认 handler：`if (request.driver !== undefined) options.driver = request.driver` |

未改其它路由 / token / sidecar / 错误映射。

### 3. `f34_eureka_guard.py`（守卫侧驱动标记）

| 位置 | 改动 |
|---|---|
| `:108-112` | 新增 `GUARD_DRIVER = "guard"`（与 `GUARD_TERMINAL_*` 闭集同区） |
| `:511` | `MainActionClient.terminate` 的 `/terminate` payload 增加 `"driver": GUARD_DRIVER` |

守卫归因投影 `_guard_terminal_projection` / `_construct_cancel_reason` **未改**：
真实 record 变为 guard 归因后，投影与 record 同值，`mismatch` 自然为 `False`
（`test_guard_attributed_record_yields_mismatch_false` 钉死）。

## 三、B. T3-1 ≥2 次终止（只做驱动/计量，不放宽阈值）

### `guard_case.py`

| 位置 | 改动 |
|---|---|
| `:596-601` | 新增 `terminated_all`：统计**全树** `kind=="arbitration" && status=="terminated"`（原 `arb["terminated"]` 只含目标会话） |
| `:692-703` | `T3_1_layered`：`terminated_events = len(terminated_all)`；阈值改为正本 `>= max(2, target_depth)`（depth2 ⇒ ≥2）；保留 `target_terminated_events` 供对照 |

- **未改** `v4_probe.py`；**未改** t3 提示词（既有 A→B→C1/C2 两分支驱动）；
- 这是「计量位置 + 阈值对齐正本」，不是放宽（原 `>=1` 才是被 GN-004 判定的自定义放宽）。
- 守卫本身已具备逐层终止能力（deepest-first，一 tick 一目标）；新增
  `test_t3_1_depth2_chain_emits_two_terminated_events` 证明 depth2 链实际产生 ≥2 条 terminated 事件。

## 四、验证结果

| 项 | 结果 | 证据 |
|---|---|---|
| RED（改前模拟，同断言） | **2 failed**（driver 透传 + guard record） | `RED_run.log` |
| RED 内 human 防回归 | **通过**（汇总 `2 failed \| 2 passed`） | `RED_run.log` |
| GREEN（改后全文件） | **22 passed** | `GREEN_run.log` |
| 主进程相关回归 | **68 passed**（f27ClusterActions 43 / m13AbortTerminal 6 / terminalFrame 11 / e1e2 8） | `vitest_regression.log` |
| guard pytest | **86 passed**（eureka_guard 29 / logic 29 / integration 8 / mapping 20） | `pytest_all_f34.log` + 分文件日志 |
| `typecheck:node` | 退出码 2，唯一错误在**未改动**的 `EurekaAgentService.R9BusContract.test.ts:140`（`TS18046`，既有基线）；本次两文件无类型错误 | `typecheck_node.log` |

## 五、闸门（有/无 + 精确路径）

**有（已在授权内执行，非新闸门）**：§4.2.1 I 组三文件（2026-11-03 批#4 人类裁「严格：≥2 + 改 cherry」）：

- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
- `cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts`
- `cherry-studio-v1.9/src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts`

改动仅限「终止 record 归因（guard/failed/arbitrated）与主行动 id 映射」区段；
未改 `opencode/**`、其它 cherry、`public/**`、`.eureka/**`、`AGENTS.md`、f27/f36 锚点、s5-finalization；未 git 写。

**新增需人类裁决**：无。

## 六、live 合窗前置与建议步骤（GL 排程）

1. **窗口**：按 `LIVE_PREREQ.md §1`（f27 R9 / f36 W6 ack 不重叠、共享核/桥不重启）+ §2（offset 领用，CDP 不用 9333）。
2. **构建**：主进程 bundle 不热加载——必须重启 dev 实例以载入本次 `EurekaAgentService` / `F34EMainActionServer` 改动。
3. **守卫参数**：沿用 `guard_case.py`（`--agents-db` 建议显式；`--event-path /event`；短窗参数）；守卫会自动携带 `driver=guard`。
4. **T3-4 期望**：`arbitration.result.terminal = guard/failed/arbitrated`，
   `terminalAttribution.record = guard/failed/arbitrated`，`mismatch = false`（或不再出现 override）。
5. **T3-1 期望**：`T3_1_layered.terminated_events >= max(2, depth)`，且 `terminated_session_ids` 覆盖多层；
   若 depth2 链仍只出现 1 条，先查守卫是否在 post 窗口内继续 tick（`heartbeat.stats.ticks`）与后代 busy 状态，不判产品红。
6. **T3-5**：按 N6/N7 既有口径，不新造；本批不改变其判定。
7. **不得**以本轮离线绿替代 live 三值：T3-4 / T3-1 在 live 前仍为「未闭合 / 当前不可判定」。
