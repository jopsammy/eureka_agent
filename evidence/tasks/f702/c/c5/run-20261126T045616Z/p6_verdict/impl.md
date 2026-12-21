# C5（F702 面-B · W4-05）实现摘要 · fresh 消费者显式化

> 判定 owner ≠ 实现者：本件为实现者自填，闭合待独立复核。
> 写面：`EurekaAgentService.ts`（T-cherry-main）。`u0_http_bridge.py`（T-bridge）**未改**（sha 不变）。

## 1. sha256

| 文件 | before | after |
|---|---|---|
| `EurekaAgentService.ts` | `67CBBC719EC1B36E091F011A62A0B197D412867508FB936F53DFD9A17AA669DA` | `E45E24F2F48A5332CD80D31AA4FDEC2404EE3CA0CBA5F2CAFB75ACDFDDCCCA6F` |
| `u0_http_bridge.py` | `A42C0A89F57148E870D52E93FCF539C9265796A482B734C3CF872BA3FAE554FC` | 同左（未改） |

## 2. diff 摘要（权威重建：`p6_verdict/impl.diff`）

> `c5_make_diff.py` 对**当前文件**反向重放已知改动，重建 before 镜像，其 sha256 与 `p0/static_before.json` 记录值**逐字相等**（`67CBBC71…A669DA`）⇒ diff 非手写、可复算。
> 规模：**6 hunks / +45 −11**。

| # | 位置（after 行号） | 改动 |
|---|---|---|
| 1 | `EurekaAgentService.ts:5773-5815` | `pollKernelSessionIdle` 新增 `fresh` 选项；默认 `fresh=true`，每拍经 `readKernelBusyFreshBounded`（`?fresh=1`，bypass EAS 120ms TTL + 桥 500ms 微缓存，500ms 有界/单在途）；fresh 不可达 ⇒ 不结算、预算耗尽 ⇒ `'unknown'`。新增测试挂钩 `__pollKernelSessionIdleForTest`。 |
| 2 | `:8334-8342`（`runSessionCascade`） | 停止面 `busyIds` 快照改 `getKernelBusySessionIdsCoalesced({ fresh: true })`（显式旁路，不依赖缓存偶然失效）；不可达仍 `null` ⇒ 保守全停。 |
| 3–6 | `:8446-8449 / 8476-8479 / 8518-8521 / 8536-8539` | 四个级联停止空闲确认调用点显式传 `fresh: true`（registry 腿 ×2 + kernel 腿 ×2）。 |

**未改**：`getKernelBusySessionIds*` 定义、`STOP_BUSY_COALESCE_MS`（120ms）缺省、`readKernelBusyFreshBounded`、`probeKernelBusyNearRealTime`、`probeKernelBusyForStop`、桥 `_ReadCoalescer` / `BRIDGE_READ_COALESCE_TTL_MS`（500ms）。

## 3. 冻结区逐字校验（`p0/static_before.json` vs `static_after.json`）

| 冻结窗口 | 结果 |
|---|---|
| EAS `4243-4540`（mirror） | **SAME** |
| EAS `4573-4765`（stop-fresh） | **SAME** |
| EAS `4942-4946`（120ms TTL） | **SAME** |
| EAS `4537-4605`（`probeKernelBusyNearRealTime` 语义窗） | **SAME** |
| EAS `4655-4731`（`probeKernelBusyForStop` 语义窗） | **SAME** |
| EAS `4628-4653`（`readKernelBusyFreshBounded` 语义窗） | **SAME** |

## 4. 契约注释（显式旁路声明）

新代码两处注释明确写死：
> 「fresh 是**显式旁路**，不是全局新默认：500ms 桥缓存 / 120ms EAS TTL 对**非 fresh 读者**（门控 / UI / 普通轮询）保持不变（缓存不删、缺省不改）。」

## 5. 未触碰面

`execution.py` / `router.py` / `http_api.py` / `event_port.py` sha **SAME**（`static_after.json.untouched_files`）。`public/**`：本叶零 write/edit；工具层 deny 生效（本回合一次含 `public\schema` 的 bash 被规则拒绝）。
