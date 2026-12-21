# C5（F702 面-B · W4-05）P0 取证 —— fresh 消费者显式化 现状量化

> run = `run-20261126T045616Z`；判定 owner ≠ 实现者 → 本件为**实现者自填**，`verdict.md` 标「待独立复核」。
> 证据源：`p0/static_before.json`（改前快照）+ 代码静态对差（行号取自改前 sha `67CBBC71…A669DA`）。

## 0. 写前基线（sha256）

| 文件 | 行数 | sha256（before） |
|---|---|---|
| `EurekaAgentService.ts` | 10231 | `67CBBC719EC1B36E091F011A62A0B197D412867508FB936F53DFD9A17AA669DA` |
| `u0_http_bridge.py`（本叶不改，仅回归） | 9916 | `A42C0A89F57148E870D52E93FCF539C9265796A482B734C3CF872BA3FAE554FC` |

> `u0_http_bridge.py` 的 sha 与 A4 verdict 的 after 值一致（`a42c0a89…E554FC`）⇒ 桥侧 A4 已落地且本叶不动桥，天然保住 A4。

## 1. 缓存与新鲜度参数（现状）

| 参数 | 值 | 位置 |
|---|---|---|
| EAS 停止链快照 TTL `STOP_BUSY_COALESCE_MS` | **120ms** | `EurekaAgentService.ts:203-206` |
| 桥只读微缓存 TTL `BRIDGE_READ_COALESCE_TTL_MS` | **500ms（缺省，保留）** | `u0_capacity_params.py:158` |
| 停止确认节拍 / 预算 | **50ms / 40 拍** | `EurekaAgentService.ts:164-165` |
| 停止有界 fresh 窗口 | **500ms**（`STOP_FRESH_RECHECK_TIMEOUT_MS`） | `EurekaAgentService.ts:246-249` |
| 有界 fresh 复核上限 / 触发拍 | **3 次 / mirror busy ≥2 拍** | `EurekaAgentService.ts:234-248` |

**时延上界（机制推导）**：非 fresh 读在 EAS 120ms TTL 内直接回放旧快照；TTL 过期后新发请求仍可能命中桥 500ms 微缓存 ⇒ 一次「实际已 idle」的读最多可被旧 busy 覆盖约 **120ms（EAS）+ 500ms（桥）** 的陈旧窗，期间停止/级联确认会继续轮询。

## 2. 停止链 `fresh` 消费现状（`getKernelBusySessionIdsCoalesced` 全调用点）

`p0/static_before.json.coalesced_call_sites`（改前 9 处）：

| 行 | 显式 fresh | 归属 | 判读 |
|---|---|---|---|
| 1365 | 否 | 用户取消 `invoke()` 的 pre-interrupt `preBusy` | 缺显式 fresh（有 7877 兜底复核，仅 all-silent 分支） |
| 4569 | `{fresh}` 透传 | `probeKernelBusyNearRealTime` 回退腿（R15 E3） | ✅ 停止链经 `{fresh:true}` 显式 |
| 4634 | **是** | `readKernelBusyFreshBounded`（R15 E11） | ✅ 显式 + 500ms 有界 |
| 4902 | — | 函数定义 | — |
| **5781** | **否** | **`pollKernelSessionIdle`（级联停止空闲确认）** | ❌ **残余缺口：靠缓存偶然失效** |
| 7406 | 否 | `stopSessionCascade` 入口 `preBusyKernelIds` 冻结 | 部分（依赖 7877 兜底） |
| 7837 | 否 | `finalizeHumanGlobalStop` 初始 `preBusy` | 部分（7877 显式 fresh 纠正） |
| 7877 | **是** | `R-ROOT-NOOP` all-silent 前 fresh 复核 | ✅ 显式 |
| **8310** | **否** | **`runSessionCascade` 停止面快照 `busyIds`** | ❌ **残余缺口：停止面目标选择用缓存** |

**结论**：主停止腿（`stopGovernanceChild`：入口 seed `readKernelBusyFreshBounded` + `probeKernelBusyForStop`）自 R15 E11 / round3 F4 起已**显式 fresh**；C5 的残余缺口集中在**级联停止腿**——`pollKernelSessionIdle`（空闲确认）与 `runSessionCascade`（停止面快照）仍走非 fresh 合流缓存。这正是「不依赖缓存偶然失效」要补的两点。

## 3. 失效场景（现状，改前）

- **陈旧终态（idle 已发生但确认滞后）**：子会话 target abort 后实际 idle，但级联腿 `pollKernelSessionIdle` 在 EAS 120ms / 桥 500ms 陈旧窗内继续读到 busy ⇒ 确认推迟，`unknown`/超时风险上升。
- **陈旧 idle 误确认（反向）**：若缓存恰好保留了旧的 idle 快照（停止前采集），`pollKernelSessionIdle` 会据旧空闲当已停——**这是本叶必须消除的「静默把缓存当新鲜」**。
- **fresh 被忽略**：改前若请求未带 `?fresh=1`，桥侧 `_ReadCoalescer.run` 正常命中 500ms 缓存（`readCoalesceCacheHits` 增、`readCoalesceFreshRequests=0`）；仅桥侧 R15 通道存在、调用方未显式用。

## 4. 本叶目标（由 P0 推出）

1. 级联停止链两个关键判定点显式 `?fresh=1`：`pollKernelSessionIdle`、`runSessionCascade.busyIds`；
2. **不动** 500ms 桥缓存 / 120ms EAS TTL / 非 fresh 读者；
3. fresh 不可达 ⇒ 明确 `unknown`（不静默当新鲜）；
4. 冻结区（mirror 4243-4540 / stop-fresh 4573-4765 / 120ms TTL 4942-4946）+ `probeKernelBusyNearRealTime` / `probeKernelBusyForStop` / `readKernelBusyFreshBounded` 逐字不动（`static_before.json.frozen_windows` 留基线 sha，改后比对）。

## 5. 未触碰面（改前基线）

`p0/static_before.json.untouched_files`：`execution.py` / `router.py` / `http_api.py` / `event_port.py` sha 已留；`public/**`：本叶未发起任何 write/edit，工具层 deny 生效（本回合一次含 `public\schema` 的 bash 被规则拒绝，证保护面在）。
