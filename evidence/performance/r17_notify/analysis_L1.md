# R17-NOTIFY-FIX · L1 叶报告（只读静态分析 + 既有证据数据挖掘）

> 角色：R17-NOTIFY-FIX / L1 叶（只读；未起实例、未杀进程、未改产品代码）。
> 召回：G0（lelouch/Zero）leaf 版 + popper-sword 六步 + popper-sword-coding 域适配，逐节点显式召回。
> M4-ringofamphoreus：单线执行，**不适用**（已记录）。TSL `cross-branch-coordination`：单线只读叶、无跨线共享面，**不适用**（已记录）。
> 写面：仅本文件。证据源：`test_reports/r17_clean2/measure/cases/*/timing_decomp.json`（9 valid） + `test_reports/r17/arms/clean/userData-77/logs/app.2026-11-20*.log`（JSON lines，含 `atMs`）+ 产品源码 file:line。
> 判定纪律：四值不压扁；无证据写「当前不可判定」；探测候选只作候选，不写成结论。

---

## 0. 样本口径（先钉分母）

`ANALYSIS.json` 的 clean 代：`valid=9 / valid_strict=9`（5×C2 + 4×C0）。逐样本（`samples[]`，`gen='clean'`）：

| # | case | token | D_total | A_main | B_render | notify_gap | render_ms |
|---|---|---|---:|---:|---:|---:|---:|
| 1 | cl2e-101-c2 | C2 | 776.0 | 138.8 | 637.2 | 522.9 | 114.3 |
| 2 | cl2e-104-c0 | C0 | 1415.5 | 234.3 | 1181.2 | 758.8 | 422.4 |
| 3 | cl2f-105-c2 | C2 | 1044.3 | 206.3 | 838.0 | 772.3 | 65.7 |
| 4 | cl2f-106-c0 | C0 | 974.7 | 119.2 | 855.5 | 673.6 | 181.9 |
| 5 | cl2g-107-c2 | C2 | 946.4 | 199.0 | 747.4 | 764.3 | -16.9 |
| 6 | cl2g-108-c0 | C0 | 1484.2 | 738.9 | 745.3 | 284.5 | 460.8 |
| 7 | cl2g-109-c2 | C2 | 925.2 | 514.7 | 410.5 | 242.4 | 168.1 |
| 8 | cl2h-111-c0 | C0 | 1002.5 | 152.2 | 850.3 | 748.9 | 101.4 |
| 9 | cl2h-112-c2 | C2 | 1830.0 | 150.7 | 1679.3 | 1593.0 | 86.3 |

时间锚声明（不混用）：
- **root 主进程锚 = `terminal_record.confirmedAt`（= `t_main`）**。`t_main_source = terminal_record.confirmedAt`（9/9）。
- **sibling 主进程锚 = F20 日志 `atMs`（`Date.now()`，`EurekaAgentService.ts:6372`）**，与 `confirmedAt` 同为 epoch ms，可直接相减。
- 渲染器锚 = `capture.f02m.*`（`f02Probe.ts:38` `performance.timeOrigin + performance.now()`，epoch ms）。

---

## 1. A 项：四段延迟量化（9 样本逐行）

四段定义：
- **S1 = 主进程 emit → renderer 首次触达**（root：`t_main` → `f02m.evt[root]`；sibling：F20 `atMs` → `evt`）。
- **S2 = renderer 首次触达 → store_post**（`evt`→`store_post`）。
- **S3 = store_post → render_start(root)**。
- **S4 = render_start(root) → t_ui**（= `render_ms`）。

主表（ms，1 位小数；`notify_gap = S1+S2+S3 = render_start(root) − t_main`）：

| case | t_main | root evt | store_post | render_start(root) | t_ui | S1 | S2 | S3 | S4 | notify_gap | Σ前序 sibling cycle(rst→iso) | ratio Σ/ng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cl2e-101-c2 | 1795167124001.0 | 1795167124520.7 | 1795167124520.8 | 1795167124523.9 | 1795167124638.2 | 519.7 | 0.1 | 3.1 | 114.3 | 522.9 | 215.3 | 0.41 |
| cl2e-104-c0 | 1795167261158.0 | 1795167261908.0 | 1795167261908.0 | 1795167261916.8 | 1795167262339.2 | 750.0 | 0.0 | 8.8 | 422.4 | 758.8 | 222.0 | 0.29 |
| cl2f-105-c2 | 1795167419995.0 | 1795167420760.5 | 1795167420760.6 | 1795167420767.3 | 1795167420833.0 | 765.5 | 0.1 | 6.7 | 65.7 | 772.3 | 409.4 | 0.53 |
| cl2f-106-c0 | 1795167498414.0 | 1795167499082.3 | 1795167499082.4 | 1795167499087.6 | 1795167499269.5 | 668.3 | 0.1 | 5.2 | 181.9 | 673.6 | 211.8 | 0.31 |
| cl2g-107-c2 | 1795167568132.0 | 1795167568701.6 | 1795167568701.6 | 1795167568896.3 | 1795167568879.4 | 569.6 | 0.0 | 194.7 | -16.9 | 764.3 | 163.8 | 0.21 |
| cl2g-108-c0 | 1795167649382.0 | 1795167649641.3 | 1795167649641.4 | 1795167649666.5 | 1795167650127.3 | 259.3 | 0.1 | 25.1 | 460.8 | 284.5 | 227.5 | 0.80 |
| cl2g-109-c2 | 1795167725853.0 | 1795167726079.6 | 1795167726079.6 | 1795167726095.4 | 1795167726263.5 | 226.6 | 0.0 | 15.8 | 168.1 | 242.4 | 137.5 | 0.57 |
| cl2h-111-c0 | 1795167807644.0 | 1795167808381.6 | 1795167808381.7 | 1795167808392.9 | 1795167808494.3 | 737.6 | 0.1 | 11.2 | 101.4 | 748.9 | 437.1 | 0.58 |
| cl2h-112-c2 | 1795167871255.0 | 1795167872832.0 | 1795167872832.1 | 1795167872848.0 | 1795167872934.3 | 1577.0 | 0.1 | 15.9 | 86.3 | 1593.0 | 621.5 | 0.39 |

四段统计（n=9）：

| 段 | p50 | min | max | mean |
|---|---:|---:|---:|---:|
| **S1 主进程 emit→renderer 首次触达** | **668.3** | 226.6 | 1577.0 | 674.8 |
| S2 首次触达→store_post | 0.1 | 0.0 | 0.1 | 0.1 |
| S3 store_post→render_start | 11.2 | 3.1 | 194.7 | 31.8 |
| S4 render_start→t_ui | 114.3 | -16.9 | 460.8 | 176.0 |
| **notify_gap（=S1+S2+S3）** | **748.9** | 242.4 | 1593.0 | 706.7 |
| Σ前序 sibling cycle | 222.0 | 137.5 | 621.5 | 294.0 |
| 主→首个 sibling render_start（pre） | 192.6 | -168.2 | 438.9 | 183.6 |
| 末个 sibling cycle→root render_start（post） | 129.4 | 65.5 | 478.2 | 208.7 |

**主导段 = S1**：p50 668.3 / notify_gap p50 748.9 = **89.2%**；S2+S3 p50 仅 11.3ms。
**但 S1 不是纯 IPC 传输**：S1 内部可再分解为 `pre（主→首个 sibling render_start）+ Σ sibling render cycle + post（末 cycle→root render_start）`；三者 mean 之和 183.6+294.0+208.7 = 686.3 ≈ notify_gap mean 706.7（残差 ~20ms）。即 S1 大部分是**渲染器主线程上的串行渲染工作**，而非主进程→渲染器的传输本身。

sibling 逐 id（cycle = `f02m.render_start→iso_layout`；lab = `label_end→label_layout`）：

| case | 前序 sibling（emit→evt） | cycle | lab |
|---|---|---:|---:|
| cl2e-101-c2 | wgx2kiwke 552.6；rzj23pauy 无 render 段 | 215.3 | 160.1 |
| cl2e-104-c0 | uxgujypso 778.2；mrg8ht5i0 无 render 段 | 222.0 | 170.9 |
| cl2f-105-c2 | je76ancfs（succeeded）；zkm6t480x 765.6 | 224.2 / 185.2 | 171.4 / 139.6 |
| cl2f-106-c0 | 4y4z9o4w4 242.8；ikscwxdrz 673.9；kunbs9896 690.1 | 211.8 | 160.6 |
| cl2g-107-c2 | e0icfhtsa 568.5；jy1ipdjdy 602.9；9u8ntynp8 574.3 | 163.8 | 122.2 |
| cl2g-108-c0 | 8nl4k5ffa 310.0；3mpp1aip1 311.9；jhu9p7ah3 312.1 | 227.5 | 173.0 |
| cl2g-109-c2 | qv669t03p 349.6；755uaw947 227.3 | 137.5 | 112.9 |
| cl2h-111-c0 | fhnn2espd（F20@7590，无 evt）；i6g0bq5ss 741.0；9lg3usshd 737.4 | 233.1 / 204.0 | 185.6 / 180.9 |
| cl2h-112-c2 | o27xtl8ej（succeeded）；mknac0i2a 848.9；d6umi9hg5 1577.7 | 352.6 / 268.9 | 273.3 / 230.1 |

> 注：`cl2h-111-c0` 的 `fhnn2espd` 在 F20 有 emit（7590）且 f02m 有 render_start/commit，但 `capture.events` 无其 `evt`（只记到 `i6g0/9lg3usshd/root`）。表按 f02m 的 render_start 计入其 cycle，属**证据缺口**（不影响 cycle 数值，影响 evt 列）。

`capture.records`（root record）`recvAt` 对照：`cl2h-111` root record recvAt=1795167808390.8，而 `f02m.evt[root]`=1795167808381.6（**evt 早于该 record 监听器 recvAt 9.2ms**）。这与「同一 record push 的同步投影过程中先派发 `eureka:cluster-terminal`、监听链后段才记 recvAt」一致；**是否存在第二条 root 投递路径（`terminateNode` IPC 返回）当前不可判定**（`capture.records` 只证明某监听器被调用的时刻，不能区分路径）。

### 1.1 frameId 对齐（`t_main` ↔ f39 root record；逐案命中）

| case | root record frameId（= `t_main` 的 frameId） | f39 `global stop root human record produced` timestamp（秒级） | affectedRuns |
|---|---|---|---:|
| cl2e-101-c2 | trm_7d2a38af-9bb9-4d2a-8fae-2ffff9b274b7 | 2026-11-20 17:32:04 | 2 |
| cl2e-104-c0 | trm_eca69036-71f0-4766-b459-06b432acc7fd | 2026-11-20 17:34:21 | 2 |
| cl2f-105-c2 | trm_a476bfa7-2c5d-4b6c-9585-fdc22d7ff6b0 | 2026-11-20 17:36:59 | 1 |
| cl2f-106-c0 | trm_06c1b7f6-9684-44d8-941e-86059e1b9a4b | 2026-11-20 17:38:18 | 3 |
| cl2g-107-c2 | trm_a1983af6-740c-4554-b5a2-298857ffe899 | 2026-11-20 17:39:28 | 3 |
| cl2g-108-c0 | trm_a5069eba-ee7b-4c4e-aa1a-3bf75548b9eb | 2026-11-20 17:40:49 | 3 |
| cl2g-109-c2 | trm_99fb5219-b127-4d83-b6a8-e45bcdf06fe9 | 2026-11-20 17:42:05 | 2 |
| cl2h-111-c0 | trm_d03dd645-ba61-4ba9-b792-0a3e3ed9817b | 2026-11-20 17:43:27 | 2 |
| cl2h-112-c2 | trm_1d0b70ed-5b59-4f88-b52e-59eaf4fdc066 | 2026-11-20 17:44:31 | 2 |

> f39 行**无 `atMs`（秒级）**，故 root 的「实际 send 时刻」不能由它取得——这是 §6 建议补 `send_at` 的直接原因；sibling 的对齐用 F20 `atMs`（毫秒，9/9 命中）。

---

## 2. 中层假设裁决（证实 / 证伪，用数）

假设：**renderer 串行处理每个终态事件，每次 commit 触发 ~200ms 集群树 label/DOM 布局；root 排在 3 个 sibling 之后，故 notify_gap ≈ Σ 前序 commit 成本。**

结论：**机制方向部分证实；等式「notify_gap ≈ Σ前序 commit」被证伪。**

1. **「串行 + 每次 ~200ms」证实**：每样本可观察到 1–3 个 `render_start→iso_layout` 周期 = **137.5–352.6ms**（`lab` = `label_end→label_layout` = **112.9–273.3ms**，12 个周期 p50 **171.2ms**）。且多个样本的 sibling `render_start` **早于 `t_main`**（cl2g-108 pre=−24.2、cl2g-109 pre=−168.2），证明 root record 确认时渲染器已在渲染前序 sibling，root 必须排在其后——串行性成立。
2. **「root 排最后」证实**：root 的 `render_start`/`commit` 恒在 sibling `iso_layout` 之后（cl2h-111：siblings 8063.5/8327.4 → root render_start 8392.9、commit 8492.8）。
3. **「notify_gap ≈ Σ前序 commit」证伪（作等式）**：逐案 `Σ cycle / notify_gap` = 0.21/0.29/0.31/0.39/0.41/0.53/0.57/0.58/0.80，**p50 = 0.41**，均值 0.42；`pearson(notify_gap, Σcycle)=0.819`（强相关、非恒等）。剩余部分由 `pre`（p50 192.6）与 `post`（p50 129.4，最大 478.2）填充，二者不在「Σ sibling cycle」内。
4. **反例（无 sibling 仍大）**：9 个 valid 中**无零 sibling 样本**（每个 stop 至少 1 个前序节点）→ 该反例**当前不可判定**（缺单节点 stop 样本）。最接近的单 sibling 样本 `cl2g-109-c2`：Σcycle=137.5，notify_gap=242.4（S1=226.6，94%），说明**即使仅一个前序节点，主体延迟仍在 S1**；延迟落在「主→首个 render_start（pre）+ 该 sibling cycle + post」而非大量 sibling 累加。
5. **最强反例（Σ 解释力最低）**：`cl2h-112-c2` notify_gap=1593.0，Σcycle=621.5（39%）；`pre=433.9`、`post=454.6`、区间缝 ~83 → **约 56% 未被 sibling cycle 解释**，其中 post 段（mknac0i2a iso 72393.4 → root render_start 72848.0）**454.6ms 无 f02m 阶段记录**。该段成因**当前不可判定**（缺 `ipc_recv` / 事件循环 lag 锚）。

→ 对中层假设的精确表述应为：**notify_gap = 主进程确认→渲染器首个前序渲染启动 + Σ前序 sibling 渲染周期 + 周期缝；root 最后渲染。Σ sibling commit 只解释约 41%（p50），不是全部。**

---

## 3. B.1 主→renderer 终态投递全 hop（file:line，同步/异步、队列/去重/TTL）

### 3.1 主进程侧
| 步骤 | 位置 | 同步性/行为 |
|---|---|---|
| child 终态帧发射 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:6346` `emitChildTerminalFrame` | 同步；**去重** `emittedChildTerminalFrames` key=`childSessionId\0terminal`（`:6350-6357`），**无 TTL**；`atMs=Date.now()`（`:6372`） |
| 帧封装 + 发布 | 同上 `:6378-6394`（`type:'raw'`, `rawValue`；`sessionStreamBus.publish`） | 同步 publish |
| root/子树 record 产生 | 同上 `:7539-7551`（node legacy）/`:7576-7589`（root record）/`:7591-7604`（子树 record）→ `emitTerminalRecord` | 异步 build 后同步 emit |
| record 分发 | 同上 `:7736-7755` `emitTerminalRecord` → `terminalRecordListeners` | 同步遍历 listener；无队列/去重/TTL |
| terminal 帧 → 主窗口 | `.../channels/sessionStreamIpc.ts:257-259` `sendToMainWindow` → `sessionStreamDelivery.dispatch` | `dispatch` 同步入队/直发 |
| 投递调度 | `.../channels/sessionStreamDelivery.ts:177-202` | **文本 delta 队列** `flushMs=16`（`:3`）、上限 2000（`:4`）；**terminal 帧不排队、直发**（`:181-192`）；无 terminal 去重/TTL |
| terminal 专用通道 | `sessionStreamIpc.ts:122-143` `sendTerminalFrameNow` → `wc.send('...:terminal-frame')` | 同步 send；能力未握手/异常 ⇒ 回退 chunk（`:126`,`:136-142`） |
| root record 推送 | `sessionStreamIpc.ts:146-158` `onTerminalRecordProduced` → `mainWindow.webContents.send('...:terminal-record', record)` | 同步 send；异常隔离（`:152-157`）；**无队列/去重/TTL** |

### 3.2 preload / IPC 面
- `cherry-studio-v1.9/src/preload/index.ts:747-751` `onTerminalRecord` → `ipcRenderer.on('agent-session-stream:terminal-record')`。
- 同上 `:757-761` `onTerminalFrame` → `ipcRenderer.on('agent-session-stream:terminal-frame')`；`:765-766` 能力握手 `setTerminalFrameChannel`。
- 普通 chunk 面：`onChunk`（由 `AgentSessionMessages.tsx:532` 订阅）。

### 3.3 renderer 侧
| 入口 | 位置 | 行为 |
|---|---|---|
| root record 桥 | `src/pages/agents/AgentChat.tsx:295` `installTerminalRecordBridge()`；实现 `src/pages/agents/hooks/useClusterTreeActions.ts:401-412` | 收到 record → `applyTerminalRecordToRenderer`（`:407`） |
| record → 事件 | `useClusterTreeActions.ts:344-395`；逐 terminal id 同步 `window.dispatchEvent('eureka:cluster-terminal')`（`:392`）与 `'eureka:session-terminal'`（`:393`） | **同步**；root 例外补根自身（`:358-360`）；root 在 Map 里是**最后**加入（affectedRuns/affected 先） |
| 子终态帧 | `src/pages/agents/components/AgentSessionMessages.tsx:388-408` `handleTerminalRaw`；chunk 路径 `:594-599`；专用通道 `:670-676` | 进入 `handleSubagentTerminal`（`:405`），**async 但收敛段同步** |
| 帧 → 事件桥 | `src/services/subagent/subagentTerminal.ts:96-120` `bridgeTerminalFrameFact` → `window.dispatchEvent('eureka:cluster-terminal')`（`:106`） | **每帧一次**；同 record 的 failed/cancelled 两帧会各派发一次（去重只在主进程按 child+terminal） |
| 事件 → store | `src/services/subagent/clusterTerminalFactsStore.ts:230-301` `onTerminalEvent`：`f02Mark('evt')`（`:247`）→ `blockCreatedAtOf`（`:262`，**:58-89 全量扫 messageBlocks**）→ 写 raw+localStorage（`:287-292`）→ `f02Mark('store_post')`（`:293`）→ `f02CommitMarkNotified`（`:299`）→ `refreshAllBuckets(true)`（`:300`） | **同步、无队列/去重/TTL**；`rebuildBucket` 用 `sameFacts` 挡内容不变的通知（`:172-178`） |
| hook 订阅 | `src/pages/agents/hooks/useClusterTerminalFacts.ts:373`；`useSyncExternalStore`（`:396`） | 每次 notify → hook 重渲染 |

**结论（B.1）**：投递链**没有队列/TTL/节流**；唯一去重是主进程 `childSessionId+terminal`（不按 record/frameId，故同一 record 的 `failed`+`cancelled` 会各发一次）。`evt→store_post` 实测 p50 0.1ms（含 `blockCreatedAtOf` 全量扫描），故**渲染器 store 处理不是瓶颈**；瓶颈在其后的 React/label 渲染与「事件回调本身被前序渲染阻塞」。

---

## 4. B.2 terminal 事实变化 → 集群树重渲染传播链（哪一处使 terminal-only 也重跑昂贵布局）

链路（file:line）：
1. `clusterTerminalFactsStore.ts:300` `refreshAllBuckets(true)` → `:180-182` → `:162-170` `notifyBucket` → `useClusterTerminalFacts.ts:396` `useSyncExternalStore` 触发重渲染。
2. `ClusterTreeTrigger.tsx:1237` `useClusterTerminalFacts(rootSessionId)`；`vm` useMemo `:1565-1606`，**deps 含 `terminalFacts`（`:1605`）** → 每个终态事实产生**新 vm 对象**（N++ 的 `reuseEqualClusterNodes` 只复用未变节点，状态变化时 vm 值不等 ⇒ 新引用）。
3. `ClusterTreeTrigger.tsx:1213` `f02Mark('render_start')` 在 panel host render 体开头 —— 即 `f02m.render_start(root)` = 面板重渲染起点。
4. `LabelLayer.tsx:729` `memberIds` useMemo **deps 含 `vm`**；`:700-716` 把 `failed/cancelled`（`ANOMALY_STATES`，`:114`）加入全屏成员 → **每个 sibling 终态都会改变 `memberIds`**。
5. `LabelLayer.tsx:432-449` `r13LabelSolveKey` 含 `memberIds`/`forcedIds`/`structuralKeyOf`/`pointSignatureOf`；`:460-479` 键变 ⇒ 重解全量 label。
6. `LabelLayer.tsx:757-775` placement useMemo **deps 含 `vm`（`:775`）**；即使缓存命中，`:768` 仍在 render 体里调用 `overlayRef.current?.getBoundingClientRect()`（**强制同步布局**）；legacy 路径 `:750` 同样。
7. `LabelLayer.tsx:816-830` `useLayoutEffect` deps `[followMeasureKey, camera, viewport]`（`followMeasureKey = nplusPlacement.key`，`:783`）；**键变时对 `[data-label]` 全量 `getBoundingClientRect` 重测**（`:821-829`）。
8. `ClusterTreeIso.tsx:384-388` 每次 commit 执行 `r12Mark('iso_layout')`（无 deps，仅自增 frame，轻）。
9. `ClusterTreeCanvas.tsx:619` `canvas_start`；`:647-659` 每次 commit 遍历 `terminalFacts`（轻）。

**判定：是的——terminal-only 事实变化会重跑昂贵布局。** 确切承重点：
- `LabelLayer.tsx:700-716` + `:729` + `:432-449`：**每个终态节点加入 anomaly label 成员 ⇒ placement 键变**（这是「终态专属」也触发全量重解的直接原因）。
- `LabelLayer.tsx:816-830`：键变即**全量 `getBoundingClientRect` 重测**。
- `LabelLayer.tsx:768`（render 体强制 reflow）：**只要 `vm` 身份变就执行**，与缓存命中无关。
- `ClusterTreeTrigger.tsx:1605`（vm deps 含 `terminalFacts`）：**每个事实都换 vm 身份**，是上述一切的起点。
- `clusterTerminalFactsStore.ts:300`：**每个事件各 notify 一次**，故 N 个 sibling 终态 = N 次 vm 重建 + N 次 label 重测（串行，实测每周期 ~140–350ms）。

---

## 5. B.3 最小、低风险修复候选（按收益/风险排序；不重写布局）

> 共同不变量：terminal 事实**恰好 1 次**、root DOM flip、ids 唯一、commit_seq、exactly-once、C2 per-node 订阅不误伤。

| # | 候选 | file:line / 改法 | 预期收益 | 风险与不变量 |
|---|---|---|---|---|
| **1** | **终态通知按帧合并（N 事件 → 1 次 commit）** | `clusterTerminalFactsStore.ts:300`（及 `:185-188` `onFactsChanged`）：把 `refreshAllBuckets(true)` 改为**挂起到下一 `requestAnimationFrame`/宏任务只 flush 一次**；事实写入（`:287-292`）保持同步不变 | 最大：把 N×~200ms 串行渲染压成 1×~200ms；直接压 S1/notify_gap | **低**。事实落盘与 `rememberTerminalFact` 不变（exactly-once/commit_seq 仍按 id）；DOM flip 延后 ≤1 帧（~16ms）；不丢事件（只合并 notify） |
| **2** | **root 事件优先派发** | `useClusterTreeActions.ts:344-394`：`scope==='root'` 时把 `targetId` 放到 `terminalBySession` **首位**再进 `:388-394` 派发循环（当前 root 最后，`:358-360`） | 中：root 在 record 内先 flip；对多 affected 的 root record 有效 | **低**。事件顺序非契约；每 id 仍各派发一次；不改 record 内容。注意：child 帧先于 record 到达时收益有限 |
| **3** | **去掉 render 体强制 reflow + 收窄全量重测** | `LabelLayer.tsx:768`（及 `:750`）：把 `getBoundingClientRect()` 移出 placement useMemo 的每次执行路径（按 overlay 尺寸/结构键缓存）；`LabelLayer.tsx:816-830`：仅在确实新增/移动 label 时重测该 label，或在 `followMeasureKey` 不变时跳过 | 中：削每周期 label 段（lab p50 172ms）中的强制布局 | **低**。`overlay` rect 仍供 solver（缓存需在 resize/结构变化失效）；`data-follow-error` 是诊断属性，不影响终态语义 |
| **4** | **同 record 重复帧消费侧去重** | `subagentTerminal.ts:96-120` 以 `projection.frameId`（或 `confirmedAt`）为键去重；或主进程 `EurekaAgentService.ts:6350-6357` 把键扩为 `childSessionId+frameId`（而非 terminal） | 低-中：省掉同 record 的 `failed`+`cancelled` 第二次 `blockCreatedAtOf` 扫描与 notify 尝试 | **中**。必须按 frameId/record 去重，**不得**按 session+state 去重（会吞新 run 终态）；不得改 `rememberTerminalFact` 单调语义。当前 store `sameFacts` 已挡重复 notify，故净收益可能小 |
| 5 | 主进程侧「先发 root record / 合并 child 帧」 | `EurekaAgentService.ts:7539-7604` + `:6346` | 待证：若探针证明延迟在主进程 send 侧，才需要 | **高（改产品投递顺序/契约面）**；未取证前**不采用** |

**禁止（会改变产品语义）**：
- 为省渲染而**丢弃**任何终态事实/事件、或跳过任一 sibling 的终态 DOM flip。
- 「root 优先」实现成**不更新 sibling**（只允许调整同批派发顺序，不允许跳过）。
- 改 `rememberTerminalFact` 的单调/run 门语义、改 `commit_seq`/exactly-once 口径。
- 用 `session+state` 去重吞掉新 run 的合法终态。
- 改 `public/**` / C2 per-node 订阅语义。

---

## 6. B.4 红先证判据 / 探针建议（区分「IPC 到达 vs renderer 忙」）

**缺的时间锚**：现有 `f02m` 只有 `evt`（store 处理入口，已在 renderer 主线程上，被前序 commit 推迟），**缺 `ipc_recv`（renderer 侧最早收包时刻）与主进程 `send_at`（root record 实际 send 时刻）**。三者加上**事件循环 lag**，才能把 S1 拆成「传输 / 主进程 send 延迟 / renderer 忙」。

建议最小插桩（全部 instrument 门控、只读、可整体移除）：
1. **主进程 send_at**：`sessionStreamIpc.ts:146-158` 的 record push 处记 `Date.now()` 并写日志（现仅 `frameId`，无时间）；child 帧已有 `atMs`（`EurekaAgentService.ts:6372`）。
2. **preload 收包**：`preload/index.ts:748`（record）与 `:758`（terminal-frame）/ chunk listener **首行** `ipcRenderer.send('eureka:probe-ipc-recv',{kind,id,t:Date.now()})`，主进程落日志（主/渲染同 epoch）。
3. **renderer 最早锚**：`AgentSessionMessages.tsx:595`/`:674` 与 `useClusterTreeActions.ts:404` 在进入处理前 `f02Mark('ipc_recv', id)`。
4. **事件循环 lag**：renderer 新增 instrument 门控 `setInterval(…,10)` 采样 `performance.now()` 漂移，写 `__f02lag`（max/窗口）；或复用 blackbox 心跳（`preload/index.ts:717 onPulse`）若已含 lag。
5. **可选独立时钟**：Web Worker 心跳（独立线程）对比主线程 tick，量化主线程阻塞时长。

**判据（红先证，两跑制）**：
- RED：注入对照（人为在 renderer 主线程插入 busy-loop，或关闭合并）⇒ `ipc_deliver = ipc_recv − send_at` 与 `lag` 同时变大、`evt − ipc_recv` 变小 ⇒ 证明 S1 由 renderer 忙贡献。
- GREEN：修复后同一注入下 lag 回落、`notify_gap` p50 下降、且 9/9 不变量（terminal_count=1 / root flip / ids unique / commit_seq / identity_ok）保持。
- 归因三件套：缺陷栈（f02m 数值）+ 日志行（`F20 terminal frame emitted atMs` / 新 `send_at` / `probe-ipc-recv`）+ 状态快照（`__f02m`/`__f02lag`/`__r17commit` 前后）。

**当前不可判定（不写成结论）**：
- `cl2h-112` 的 `post=454.6ms`（无 f02m 阶段）成因 → 需上述 `ipc_recv`+lag。
- 「单终态、无 sibling 时 notify_gap 仍大」→ 9 valid 无零 sibling 样本，需单节点 stop 样本。

---

## 7. 残差与证据落点

- 未做：live、实例启停、进程 kill、产品代码修改、`public/**`/`modules/**`/cherry 源码写入。
- 证据缺口：`cl2h-111 fhnn2espd` 无 `evt`；root record 的 `f39 ... produced` 日志仅秒级（无 `atMs`），root「实际 send 时刻」当前不可判定（用 `confirmedAt` 代锚，已在 §1 声明）。
- 原始证据：`test_reports/r17_clean2/measure/cases/<case>/timing_decomp.json`；日志 `test_reports/r17/arms/clean/userData-77/logs/app.2026-11-20{,.1,.2}.log`。
- 本报告路径：`test_reports/r17_notify/analysis_L1.md`。
