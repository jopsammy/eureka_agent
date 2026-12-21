# fix_t2 — 渲染层「传输：连接异常」假警 / 未观测态修复报告

- 日期：2026-12-16
- 角色：实施叶（T2）
- 范围：渲染层 hook / 模块12 纯投影与呈现组件 / AgentSessionMessages 透传；**未改 `public/**`、`.eureka/**`、桥/内核代码；未构建 cherry `out/`、未重载 live 栈**
- 变更档：`.trae/documents/20261216_模块12_会话传输轴误报与未观测态修复.md`
- 补充轮次（2026-12-16 22:2x）：响应独立复核 `05_p0_fix_verification.md` §3.4-1/3/4 缺口——合成 `unwired/no_sample_yet` 占位归未观测、sessionId 变化重置、模块12 `dist/` 重建。

## 1. 改前根因

1. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts`
   - 初始快照 `transport: 'abnormal'`，首屏/读失败即渲染「连接异常」。
   - kernel `/state.axes.transport` 无论是否真实观测（live 恒 `abnormal` + `transport_health.reason='no_transport_sample'` / `channel_id='unknown'` / `channels={}`，合成占位）都执行 `next.transport = derived.transport`，每 6s 覆盖 `/healthz.comm` 聚合值。
   - `/healthz.comm` 读成功但无通道样本时也会 `aggregateTransportHealth(undefined)` → `abnormal`。
2. 模块12 `sessionStatusView.ts` / `SessionStatusStrip.tsx` 无「传输已观测」维度，未观测态无法与真实 `abnormal` 区分；`AgentSessionMessages` 未传递 observed 状态。

## 2. 改法（方案 A + C，不改 public schema）

- **hook**：
  - 新增快照 `transportObserved: boolean`（初始 `false`；additive）。
  - 新增 `hasObservedCommChannels(channels)`：仅当默认主通道（`cherry_to_bridge` / `bridge_to_kernel`）存在信号对象时才聚合 comm（healthy→normal，真实 unknown→abnormal，dead→disconnected_confirmed），并置 `transportObserved=true`；无样本/读失败保留上一帧。
  - 新增 `hasObservedAxesTransport(data)`：仅当 `axes.transport_health` 在场、`reason !== 'no_transport_sample'`，且非 `channel_id='unknown'|''` 且无任何通道样本时，才允许 `axes.transport` 覆盖 comm 聚合值并置 `transportObserved=true`。合成 axes 一律忽略。
- **模块12 领域**：`SessionStatusInput` 增加可选 `transportObserved?: boolean`（缺省 `true`，旧调用语义不变）；`SessionStatusView` 增加 `transportObserved`；`transportObserved=false` 时屏蔽传输横幅、传输不置 `degraded`。冻结枚举 `TransportHealth`、`mapCommStateToTransport('unknown')='abnormal'`、`transportLabel('abnormal')='连接异常'` 均未改。
- **模块12 组件**：`SessionStatusStripProps` 增加可选 `transportObserved`（缺省 `true`）。未观测时传输 chip 中性显示「传输：检测中…」、`data-transport="pending"`、`data-transport-observed="false"`，不显示「连接异常」/「连接正常」、无传输横幅；生命周期徽标不变。
- **AgentSessionMessages**：`sessionStatusStripProps` 透传 `transportObserved: sessionStatus.transportObserved`。
- **补充（复核缺口）**：
  - `hasObservedCommChannels` 曾仅查通道对象存在 → 桥旧版/接线失败 `reason='kernel_channel:up;unwired'`、首样本前 `no_sample_yet`、`no_transport_sample` 被误判已观测。新增 `isSyntheticCommSignal`（reason 含三者之一且 `sampled_at_ms` 缺失/null；`transportHealthz` 归一会剥离 `sampled_at_ms` 故缺失同样命中；带数值 `sampled_at_ms` 不算占位）与 `filterObservedCommChannels`（仅保留真实主通道后聚合，避免混合通道被占位拉成 abnormal）。真实 unknown（`no_success_in_window` 等）与 T1 真实 healthy（reason=`ok`）不受影响。
  - `sessionId` 变化：`AgentChat.tsx:563` 主视图与 `:1409-1412` 子会话均有 `key` 重挂载；仍将 hook state 改为 `{sessionId, snapshot}`，`sessionId` 变化时立即返回安全初值（observed=false/starting），tick 合并按 session 隔离，旧会话结果不泄漏。
  - 模块12 `dist/`：经 `node node_modules/vite/bin/vite.js build`（cwd 模块12）重建（22:23:51，含 `transportObserved` 与「检测中」）。

## 3. 改动文件与 SHA-256（改后）

| 文件 | SHA-256 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts` | `10797930c35eb35883aa3043e6121613e9aa1a6b5c01c41370664a2f204076c6` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx`（本轮未再改） | `3683e4b5df2849924efe2adb21b9f3b98315844f66acf559bc8b0c733437f47b` |
| `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts`（本轮未再改） | `38dd8d0e3208606ea63b3db2c2f23e11498315f2bfddb1cd8ca81b352c2facd6` |
| `modules/模块12_集群树可视化/src/view/SessionStatusStrip.tsx`（本轮未再改） | `a55ceb1f1bb9561287c82519b47299ef022a0ae484e8f78fc2e36c896ea530f8` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/useSessionStatusView.transportTruth.test.ts`（新，补 8 用例） | `58686d5ee0d693106f69aa9016ee716f414d88758024908fc968929ea04031b1` |
| `modules/模块12_集群树可视化/src/__tests__/sessionStatusView.transportObserved.test.tsx`（新） | `0067c20c281a0c66efb525807ca3a049cc1e8361002dfb3ec4c484b60e83251e` |
| `modules/模块12_集群树可视化/dist/index.js`（重建，4,456,069B，22:23:51） | `1c53eb16ac27b14adafc79a96104291baeda937a09acc2a5597f25214257112e` |
| `modules/模块12_集群树可视化/dist/domain/sessionStatusView.d.ts` | `7466c137c0674b07815a4e7ee79646bbb549d2951478afacb1ce52f929acca91` |
| `modules/模块12_集群树可视化/dist/view/SessionStatusStrip.d.ts` | `63c6c0ac8c1b9e32bbf4e02f359e25a733d1c826d883ae4a9f41714406a6d3f5` |
| `modules/模块12_集群树可视化/dist/sessionStatus.d.ts` | `127b6243698ab51b5c43ee44000d8c175322312da5699159f68cb59c3ce3df31` |

## 4. 红先证（改前实测）

- cherry hook：
  - 命令：`node node_modules/vitest/vitest.mjs run --project renderer src/renderer/src/pages/agents/hooks/__tests__/useSessionStatusView.transportTruth.test.ts`（cwd `cherry-studio-v1.9`，经 Python subprocess 调 node.exe）
  - 结果：**9 tests | 9 failed**
    - `comm bridge_to_kernel=healthy + kernel axes no_transport_sample`：expected `'abnormal'` to be `'normal'`（合成 axes 覆盖 comm 真值，缺陷复现）
    - `comm healthy + channel_id=unknown 空 channels`：收到 `'abnormal'` 而非 `'normal'`
    - `comm healthy + 缺 transport_health`：收到 `'abnormal'` 而非 `'normal'`
    - 其余 `transportObserved` 断言：expected `undefined` to be `true/false`
- 模块12：
  - 命令：`node node_modules/vitest/vitest.mjs run src/__tests__/sessionStatusView.transportObserved.test.tsx`（cwd `modules/模块12_集群树可视化`）
  - 结果：**6 tests | 3 failed**
    - `transportObserved` undefined（纯投影缺观测态）
    - 缺省 observed 断言未建立（expected undefined to be true）
    - 组件未观测态 `data-transport-observed` 为 null（仍渲染「连接异常」）
- 补充轮红先证（改前实测，新增 8 用例，文件共 17 用例）：
  - 命令：同 cherry hook 命令（仅 `useSessionStatusView.transportTruth.test.ts`）。
  - 结果：**17 tests | 7 failed**
    - 桥 `_fill` 原始形态（`unwired` + `sampled_at_ms=null`）→ expected true to be false（误判 observed）
    - `transportHealthz` 归一后仅 `state/reason`（`unwired`）→ observed 误为 true
    - `no_sample_yet`（归一后 / 带 `sampled_at_ms=null`）→ observed 误为 true
    - `no_transport_sample` 合成占位 → observed 误为 true
    - mixed（`cherry_to_bridge` healthy + `bridge_to_kernel` unwired）→ 聚合 `abnormal` 而非 `normal`
    - sessionId 切换（hook 不重挂载）→ 继承上一会话 `transportObserved=true`（期望 false）
    - 真实 unknown（有样本、无占位标记）用例改前即通过（保持 abnormal 回归锚）

## 5. 绿跑（改后实测）

- cherry renderer（新 + 既有 hook 回归）：
  - 文件：`useSessionStatusView.transportTruth.test.ts` / `.anyaforger.test.ts` / `.canonicalAxes.test.ts`
  - 结果：**3 files passed，56 tests passed**（新 17 + 旧 39）
- 补充轮绿跑（hook 新文件）：`17 tests passed`（含真实 unknown→observed=true/abnormal、真实 healthy→normal、unwired/no_sample_yet/no_transport_sample→observed=false、mixed→normal、sessionId 切换→重置 observed=false/starting）。
- 模块12（新 + 既有状态视图回归）：
  - 文件：`sessionStatusView.transportObserved.test.tsx` / `sessionStatusView.anyaforger.test.tsx` / `sessionStatusView.canonicalAxes.test.ts` / `sessionStatusView.axes.test.ts` / `sessionStatusStrip.axes.test.tsx`
  - 结果：**5 files passed，62 tests passed**（新 6 + 旧 56）
- 类型检查：
  - 模块12：`node node_modules/typescript/bin/tsc --noEmit` → **exit 0（0 error）**
  - cherry：`node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false` → 本改动相关文件 **0 error**；全量 20 条错误均在既有无关文件（`AgentChat.tsx`、`SemGuiSidebar.f702.test.tsx`、`AgentSessionMessages.optimisticProtect.test.tsx`、`SemGuiInputbarTools.f702.test.tsx`、`remarkClickableFilePaths.test.ts`、`projectionReducer.independent.test.ts`、`stateIdempotency.redteam.test.ts`、`messageThunk.optimisticProtect.test.ts`），未在本次可写范围/授权内处理。

## 6. 覆盖判据对照

| 判据 | 测试 |
|---|---|
| 旧逻辑下 synthetic axes 覆盖 comm healthy → abnormal（红） | hook 第 1–3 用例（红跑 3 失败；绿跑 normal） |
| 修复后 comm healthy + synthetic axes → normal | hook `comm bridge_to_kernel=healthy + kernel axes no_transport_sample ⇒ normal` |
| comm 真实 unknown/abnormal → 仍 abnormal | hook 真实 unknown `abnormal`、真实 dead `disconnected_confirmed` |
| 初始未观测不显示连接异常 / 读失败不上翻异常 | hook 初始 observed=false、双读失败 observed=false；模块12 纯投影无横幅/不降级、组件中性「检测中…」且无「连接异常/连接正常」 |
| 真实 axes transport_health 非 no_transport_sample 仍可覆盖 | hook 真实 normal 覆盖 comm dead、真实 reconnecting 覆盖 comm healthy（真实异常不被吞） |
| 冻结映射不变 | 模块12 用例断言 `unknown→abnormal`、`transportLabel('abnormal')='连接异常'`、四值枚举字段保留；既有回归全绿 |
| 合成 unwired/无样本占位归未观测 | hook 5 形态占位（原始/归一后 `unwired`、`no_sample_yet`、`no_transport_sample`）→ observed=false；mixed 仅聚合真实通道→normal |
| 真实 unknown 不吞 / 真实 healthy→normal | hook 真实 unknown（`no_success_in_window`+`sampled_at_ms`）→ observed=true/abnormal；comm healthy→normal |
| sessionId 变化重置 | hook 不重挂载切 sessionId→observed=false/lifecycle=starting；生产调用链 `AgentChat.tsx:563`、`:1409-1412` 另有 key 重挂载 |

## 7. 残余 / 未闭合

- 按委派契约**未构建 cherry `out/`、未重载 live**：真实 UI 生效需主线程统一构建重载后由独立复核/D3 再验（当前仅代码 + 单测/组件测 + typecheck 证据）。
- cherry 全量 `tsconfig.web.json` 仍有 20 条既有无关文件类型错误（见 §5），本次未触碰。
- 桥侧真实 `/healthz.comm.channels.bridge_to_kernel=healthy` 由并行叶 T1 接线；本次渲染层已确保收到 healthy 即 normal 且不被 synthetic axes/`unwired` 占位覆盖，但 T1 未落地/桥未 reload 前 live 仍可能维持真实 unknown（按冻结映射显示异常属正确行为）。
- 模块12 `dist/` 已重建（含本次 `transportObserved`），但 cherry `vitest`/electron-vite 仍 alias 到模块12 `src`（既有口径），dist 仅作 package exports 一致；未触碰 public/**。
- sessionId 切换重挂载：生产调用链已有 key（`AgentChat.tsx:563` 主视图 / `:1409-1412` 子会话）作为第一证据；hook 侧 state 按 sessionId 隔离为双保险，已新增不重挂载 red→green 用例。
- 模块12 目录文件在 git 状态为 untracked（既有工程状态），未做提交/暂存；仅修改上述文件与 dist。
