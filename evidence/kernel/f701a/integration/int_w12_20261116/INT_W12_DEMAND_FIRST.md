# F701-a INT-W12 · Demand-First 消费者核查（只读静态；不跑 live）

> 叶：INT-W12（F701-a / W12）。日期：2026-11-16。
> 角色：叶；**未自闭合**（INT / FC5 / F701-a 均未闭合；R14 未跑）。
> 边界：**只读产品代码与 W11 报告**；只写 `test_reports/f701a/integration/int_w12_20261116/**`；
> **未跑 live / MDLT / 通道 B**；**未 spawn dev**；**未重启共享核/桥**；
> **未写** `public/**`、`modules/**`、cherry 产品码、`.eureka/**`、`.trae/**`、`current-note.md`。
> 方法：popper-sword（观测面=静态调用图/字符串检索；参照通道=W11 基线矩阵；demand-first 判据=真实产品消费者）。
> task_id：本会话未见自身 `task_id` → **当前不可判定**（按 rules-7-a 不伪造）。

## 〇、输入与只读指纹（复核 W11）

| 项 | 值 | 与 W11 关系 |
|---|---|---|
| adapter `u0_kernel_adapter.py` | 188615 B / 2026-11-16 19:41:09 / sha256 `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708` | **一致**（本叶 `Get-FileHash` 只读复算） |
| bridge `u0_http_bridge.py` | 355911 B / 2026-11-16 20:09:05 / sha256 `5a30ce852e29e78c390bb7ee0950dd426a93167db45aea8647877b621924bd2b` | **一致**（同上） |
| W11 矩阵 | `test_reports/f701a/integration/int_w11_20261116/{INT_MATRIX.md,int_matrix.json,INT_CLOSEOUT_INPUTS.md}` | 本叶基线（已读原文） |

## 一、判据（demand-first，先于“接口存在”）

**真实产品消费者**必须同时满足：

1. **非测试**：不在 `__tests__/`、`*.test.*`、`*.spec.*`；
2. **非探针/wire harness**：不是 `test_*` 脚本、不是模块 i `wire/u0_client.py`（该文件是**核侧生产者客户端**，不是桥端点的产品消费者）；
3. **语义匹配**：真正传输/消费 F701 语义字段（`status/confirmed/integrity/source/terminal_id` 或 `SessionStateView` / active 集合），而非仅同名字符串；
4. **可达生产路径**：从 cherry/模块12 真实渲染或主进程路径可达（不是“导出了但无人 import”）。

任一不满足 → 不构成消费者；按 W11 口径记 **`UNCLOSED(demand_first_no_consumer)`**，**不得**以测试/wire harness/f39 同名字段冒充。

## 二、逐项结论

### 1. `TerminalView` / `applyTerminalView` —— **无真实产品消费者**

**定义（只读）**

- `modules/模块12_集群树可视化/src/domain/isObjectModel.ts:458`：`TerminalViewLike`（`status/confirmed/integrity/source/terminal_id`）
- `modules/模块12_集群树可视化/src/domain/isObjectModel.ts:479`：`applyTerminalView(snapshot, view)`（K-11 幂等状态机；仅接受 `confirmed && verified && kernel && terminalId`）

**调用点计数（grep，模块12 `src/**`）**

| 模式 | 非测试 | 测试 |
|---|---|---|
| `applyTerminalView(` | **1**（仅定义行 479） | **8**（`src/__tests__/isObjectModel.test.ts:262,265,268,269,270,272,275,278`） |
| `TerminalViewLike` | **3**（`isObjectModel.ts:35` 元数据字符串、`:458` 声明、`:479` 参数类型） | 3（`isObjectModel.test.ts` + `isTerminalFirst.test.ts` 自带本地同名接口） |

**非测试调用点 = 0**（除定义与元数据字符串外）。

**导出面佐证**：`src/domain/index.ts` 未 `export * from './isObjectModel'`；`src/view/index.ts`、`src/index.ts` 亦不导出 `applyTerminalView`/`TerminalViewLike`。即使想消费也无公开入口（只能深路径 import）。

**相关但不同的“已成形消费面”**：`ClusterTreeCanvas.terminalFacts`（`src/view/ClusterTreeCanvas.tsx:557`）与 `IsTerminalFact`（`:561`）是 F701 形状的 UI 事实，但——

- `terminalFacts=` 传参：非测试 **0**、测试 **1**（`src/__tests__/isTerminalPriority.test.tsx:86`）；
- 生产链路 `ClusterTreePanel`（`:326` 渲染 `ClusterTreeIso`）与 `ClusterTreeIso`（`:626-647` 渲染 `ClusterTreeCanvas`）**均无 `terminalFacts` 属性**；cherry 宿主 `ClusterTreeTrigger.tsx:1705-1728` 也未传；
- ⇒ 生产 Canvas 的 `terminalFacts` 恒 `undefined`，`terminalFactOf()` 恒返回 `undefined`（`:619-630`），IS-5 终态优先通道在生产中**未接通**。

**结论：`UNCLOSED(demand_first_no_consumer)`**。`applyTerminalView` 仅测试调用；`IsTerminalFact` 仅测试注入。

---

### 2. `GET /api/session/{id}/state` —— **无真实产品消费者**

**生产端（只读，W11 已判 PASS，本叶仅定位）**

- 路由：`modules/模块0_核适配层/u0_http_bridge.py:4042`（`_BP2_NATIVE_ROUTES`；W11 引用的 `:4041` 是列表声明行）
- handler：`u0_http_bridge.py:5023`（`_handle_native_session_state`；透传 + 消费方契约校验）
- adapter：`u0_kernel_adapter.py:4015`（`fetch_session_state`）

**消费端扫描（排除 node_modules/dist/__tests__/`*.test.*`/`.pyc`）**

| 扫描域 | `api/session/.../state` 命中 |
|---|---|
| `cherry-studio-v1.9/src/**`（非测试） | **0** |
| `modules/模块1..模块15`（非测试） | **0** |
| `modules/模块0_核适配层`（非测试） | 仅生产端自身（bridge:4042/5023 + adapter:4015） |
| `modules/模块i_EurekaProkaryon` | 核**生产者** `/session/{id}/state`（`session/http_api.py:24`、`readmodel/query.py:156`、`wire/u0_client.py:189` 等）——**不是**桥 `/api/session/{id}/state` 的消费者 |

**结论：`UNCLOSED(demand_first_no_consumer)`**。桥端点在产品侧零调用点。

---

### 3. `GET /api/session/active` —— **无真实产品消费者**

**生产端（只读，W11 已判 PASS）**

- 路由：`u0_http_bridge.py:4043`（`^/api/session/active$`）
- handler：`u0_http_bridge.py:5061`（`_handle_native_active_sessions`；`active set = 核 busy 集`，与旧 `/api/session/status` 同源同缓存键）

**消费端扫描**

| 扫描域 | 命中 |
|---|---|
| `cherry-studio-v1.9/src/**`（非测试） | **0** |
| `modules/模块1..模块15`（非测试） | **0** |
| 测试（非产品） | `test_u0_bridge_compat_reconcile.py:640/701/728/743/772/773/804/805`；`test_u0_bridge_terminal_routes.py:527/551/556/561/571` |
| 日志（非产品） | `modules/模块0_核适配层/data/logs/bridge.log:13507/13515/13529`（2026-11-15 三次 `404`，早于路由可用；属手工/测试请求，不构成消费者） |

**旧门控仍在用 `/api/session/status`**（W11 INT-FC5-19 同证据）：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4240`；`src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:114`；`src/main/services/idepanel/gateState.ts:50`（注释）、`idePanelWiring.ts:61`。

**结论：`UNCLOSED(demand_first_no_consumer)`**。

---

### 4. 现有 `terminalFacts` 是否 f39 谱系、是否等价 V2 `TerminalView` —— **是 f39；不等价；不得冒充**

**f39 谱系证据**

- `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts:17`：`type TerminalFactState = 'cancelled' | 'failed'`
- `terminalFacts.ts:19-34`：`TerminalFact { state, endedAt, reasonCode, note, frameId, actor, scope, runStartedAt, runId, supersededAt }`
- 文件头注释：`R7` / `f27 R8 E4` / `f39 W2`（run 维度、validity gate）——**f39 谱系**
- `subagentTerminal.ts:93`：「只桥接 `cancelled` / `failed`（terminalFacts 值域）；`confirmedAt` 非法 ⇒ 不桥接」
- 模块12 侧同谱系：`src/view/types.ts:31` `TerminalRecordState = 'cancelled' | 'failed'`；`:78-94` `TerminalRecord`（f39 run 字段 + `confirmedAt/reasonCode/evidence`）

**与 V2 `TerminalView` 的字段差异（不等价）**

| V2 `TerminalViewLike`（F701） | f39 `TerminalFact` |
|---|---|
| `status: none/pending/confirmed/failed/aborted` | 无 `status`（仅 `cancelled/failed`） |
| `confirmed: boolean` | 无 `confirmed`（以 `endedAt` + 有效性门表达） |
| `integrity: verified/unverified/corrupt` | 无 |
| `source: kernel/bridge_compat` | 无（来源=宿主 record） |
| `terminal_id`（幂等键） | `frameId/idempotencyKey`（不同语义） |

⇒ **f39 `terminalFacts` 不能被计为 F701 `TerminalView` 的消费者**，也不能直接灌入 `IsTerminalFact`（字段/语义均需显式映射，且 `confirmed` 须由 BP 真值保证，UI 不得本地推断）。

**f39 实际消费面（与 F701 无关）**：`ClusterTreeTrigger.tsx:845/1174`（`useClusterTerminalFacts`）、`:706/712/817-831/996-999/1324/1361/1408-1426/1451/1570-1585`（活动/详情/子树探测）。均**未**汇入 `ClusterTreeCanvas.terminalFacts`。

## 三、计数汇总（本叶只读复算）

| 项 | 非测试命中 | 测试命中 | 真实产品消费者 |
|---|---|---|---|
| `applyTerminalView(` | 1（定义） | 8（调用） | **无** |
| `terminalFacts=`（Canvas prop 传参，模块12） | **0** | 1 | **无** |
| `/api/session/{id}/state`（桥端点消费） | **0** | 0（桥侧生产端除外） | **无** |
| `/api/session/active`（桥端点消费） | **0** | 13（两个 Python 测试文件） | **无** |
| f39 `terminalFacts`（cherry 非测试出现） | 95（活动/详情/状态机用途） | — | **非 F701 消费者** |

## 四、建议集成点（**仅建议，本叶未实施、未写产品码**）

> 原则：**不得新建平行 UI**；应复用已有成形面并补齐“数据源→宿主→消费面”的缺口。

1. **`TerminalView` → UI**：已有形状最接近的落点是模块12 `ClusterTreeCanvas.terminalFacts`（`IsTerminalFact`）。若本波次要求真接线，需 **host owner** 完成两段：
   - 模块12：为 `ClusterTreePanelProps` / `ClusterTreeIsoProps` 增加 `terminalFacts` 透传（当前 Panel→Iso→Canvas 链缺该属性）；`applyTerminalView` 可作为宿主侧幂等状态机，而非 UI 直接计算 `confirmed`；
   - cherry 宿主：由 `ClusterTreeTrigger`（或主进程 `EurekaAgentService`）从 `GET /api/session/{id}/state` 的 `terminal` 字段构造 `Record<id, IsTerminalFact>`，并显式映射 `TerminalViewLike → IsTerminalFact`（`terminal_id→terminalId`；`integrity/source/confirmed` 原样；UI 不推断 confirmed）。
   - **禁止**复用 f39 `terminalFacts` 充当该数据源。
2. **`/state` 消费**：自然消费者 = cherry 主进程 `EurekaAgentService`（已轮询 `/api/session/status` 的会话状态路径附近，`:4226-4240`）或新增 renderer hook；由 cherry/main 或模块12 host owner 决策。
3. **`/active` 消费**：最低风险 = 把旧门控/活动探测迁到 `/active`（与 `/status` 同源）：`EurekaAgentService.ts:4240`、`turnConvergenceSentinel.ts:114`、`gateState.ts:50`/`idePanelWiring.ts:61`；属 cherry main owner 决策，本叶不改。
4. **范围问题**：以上三条是**架构/范围**决策（本波次是否要求真接线 / 或以 `[V]` 记录“端点就绪、消费面待后续波次”），本叶不自行裁决。

## 五、不能宣称

- 不得宣称 INT 闭合、FC5 全过、CP3 过、F701-a 闭合、R14 完成。
- 不得把 `UNCLOSED(demand_first_no_consumer)` 改写为产品红/绿。
- 不得把测试 / wire harness / f39 `terminalFacts` 当作 F701 消费者。
- S3/S4 维持 `UNDECIDABLE`（通道 B）。

## 六、写面合规

- 写入：`test_reports/f701a/integration/int_w12_20261116/INT_W12_DEMAND_FIRST.md`、`int_matrix_w12.json`、`INT_W12_CLOSEOUT_INPUTS.md`。
- **未写**：`public/**`、`modules/**`、cherry 产品码、`.eureka/**`、`.trae/**`、`current-note.md`。
- 是否触碰禁止写面：**否**。

## 七、只读复算命令（均 ≤30s）

```powershell
# 1) 指纹
Get-FileHash "modules\模块0_核适配层\u0_kernel_adapter.py","modules\模块0_核适配层\u0_http_bridge.py" -Algorithm SHA256

# 2) applyTerminalView 非测试/测试计数
$m12='modules\模块12_集群树可视化\src'
Get-ChildItem $m12 -Recurse -Include *.ts,*.tsx -File | Where-Object { $_.FullName -notmatch '__tests__|\.test\.|\.spec\.' } | Select-String 'applyTerminalView\('
Get-ChildItem $m12 -Recurse -Include *.ts,*.tsx -File | Where-Object { $_.FullName -match '__tests__|\.test\.|\.spec\.' } | Select-String 'applyTerminalView\('

# 3) 桥端点消费者（期望 0）
Get-ChildItem modules,cherry-studio-v1.9\src -Recurse -Include *.ts,*.tsx,*.py -File |
  Where-Object { $_.FullName -notmatch 'node_modules|\\dist\\|__tests__|\.test\.|\.spec\.|__pycache__' } |
  Select-String '/api/session/active|api/session/.*/state'

# 4) f39 terminalFacts 值域
Select-String cherry-studio-v1.9\src\renderer\src\services\subagent\terminalFacts.ts -Pattern "TerminalFactState|interface TerminalFact"
```
