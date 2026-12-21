---
timestamp: "2026-10-27 07:55:00"
issue_id: "模块0-20261027-R9-P4"
status: "已完成（宿主接线 + 通道 A；live / usage UI / P0 回归未做）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterIntentBridge.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx"
affected_modules: ["模块12"]
---

# R9 T2 · P-4 执行报告：宿主接线（相位源 / 入口 chip / intent ghost / 非桶计数）

> **写面**：仅 `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`、新建
> `…/pages/agents/hooks/useClusterIntentBridge.ts`、新建测试
> `…/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx`，以及本报告。
> **未写** `modules/**`、`public/**`、`.trae/**`、`AGENTS.md`、cherry 其它文件；未 build；未启停 dev / 核 / 桥；
> npm/pnpm 全部经 `python D:\eureka_agent\run_pnpm.py`（无窗）。
> **依据**：R9 规划 §2.1/§3.3/§3.4（T2 P-4）· CP-V §3.2/§3.3/§5/§8（人类 [V] 已批准）· P-1 `/p1/REPORT.md` §二 ·
> P-3 `/p3/REPORT.md`（帧实形）。

---

## 一、交付物

| # | 文件 | 性质 | MD5 |
|---|---|---|---|
| 1 | `cherry/…/agents/hooks/useClusterIntentBridge.ts` | 新建（185 行）：旁听桥 + 纯处理 + rAF | `C13FA3680993581515CAEE231FA1C513` |
| 2 | `cherry/…/agents/components/ClusterTreeTrigger.tsx` | 修改：相位源 / chip / shell 透传 / 非桶计数 | `3982CD853760428A2F1D4E74BA61CDC2` |
| 3 | `cherry/…/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx` | 新建（379 行 / 10 例） | `9E516FA4926BCD5B26903D58ADFAD2B9` |

---

## 二、接线点（file:line，改后行号）

### 2.1 `useClusterIntentBridge.ts`

| 位置 | 内容 |
|---|---|
| L72-107 | `applyClusterIntentChunk(state, kernelToCherryId, raw, now)` 纯处理（intent / start / cancelled / 其它 / 非法 ⇒ 原样返回） |
| L57-66 | `rememberKernelToCherry`：值不变则返回原 Map（引用稳定，避免无谓重渲） |
| L121-183 | `useClusterIntentBridge(rootSessionId)`：`useState` + `bridgeRef`（防 stale）+ `useMemo` 派生 |
| L129-152 | 订阅 effect：`window.api.agentSessionStream.onChunk`（**只旁听**）；过滤 `sessionId === rootSessionId` / `type==='chunk'` / `chunk.type==='raw'`；忽略帧返回原 state（no-op 短路）；卸载调用返回的 off；会话切换重置 ghost/映射 |
| L153-177 | rAF effect：仅 `ghosts.size>0` 启动；每帧 `tickGhosts(state, Date.now())`；引用为空即停止；卸载 `cancelAnimationFrame`（**无 setInterval**） |
| L179-181 | `ghosts = mountedGhosts(state)`、`pendingIntents = pendingIntentCount(state)` |

### 2.2 `ClusterTreeTrigger.tsx`

| 位置 | 内容 |
|---|---|
| L28 | 从 `@eureka/cluster-tree` 引入 `deriveRootPhase` / `RootPhase` / `IntentGhostVM` / `KernelToCherryIdMap` |
| L109-112 | `ClusterTreeTriggerProps` 新增 `phase?: RootPhase` / `pendingIntents?: number` |
| L115-125 | `phaseTextOf`：preparing「集群树（准备中）」/ working「集群树（运行中）」/ idle「集群树」 |
| L150-152 | 按钮 add-only：`data-r9-entry-chip="1"` / `data-r9-entry-phase` / `data-r9-entry-pending` |
| L142 | chip 容器（`TriggerShell`）add-only `data-r9-root-phase`（与面板根节点值同源，满足 CP-V §8.1 两处相等） |
| L739-761 | Entry：`useClusterIntentBridge(rootSessionId)` + `rootActive = Boolean(generating) || activity.running>0` + `useRootTurnMeta` + `deriveRootPhase(...)` |
| L745-750 | `turnStartAtMs` 归一：`Date.parse` 非有限 ⇒ `null`（reload / 非法时间回 working，不闪 preparing） |
| L784-792 | `ClusterTreeTrigger` 收到 `phase` / `pendingIntents`；呼吸仍由 `active`（`clusterActivity`）单独决定 |
| L796-805 | 面板打开时把 `{ rootPhase, intentGhosts, pendingIntents, kernelToCherryId }` 传入 `ClusterTreePanelHost` |
| L811-826 | `ClusterTreePanelHostProps`（四项新增） |
| L1105-1112 | `ClusterTreePanelShell` 新增同名 props 并透传 `<Panel>` |
| L419-423 | 面板顶栏非桶小字：`data-cluster-stat-preparing={pendingIntents}` + `data-r9-count`，文本「接入中 N（不计入统计）」；N=0 不渲染；**不进桶 / total / vm.stats** |
| L1257-1269 | `PreparingStat` 样式（左上角小字，不覆盖关闭热区） |

### 2.3 事件序（与 P-1 §2.2 对齐）

```
raw chunk(subagent-intent)
  → ingestIntent(state, frame, now)                 // 新建 hidden ghost
  → kernelToCherry[parentKernelSessionId] = parentSessionId
raw chunk(subagent-start)
  → ingestStart(state, {childKernel, childCherry, restored}, now)  // 同帧删 ghost（restored 亦立删）
  → kernelToCherry[childKernelSessionId] = childSessionId
raw chunk(subagent-intent-cancelled)
  → ingestCancelled(...)                            // hidden 直删 / visible 驻留 220ms 后 120ms 淡出
rAF（仅在 ghost 存在时）
  → tickGhosts(state, Date.now())                   // 150ms 揭示 / 3000ms 超时
每 render
  → mountedGhosts / pendingIntentCount
  → deriveRootPhase({ generating, turnStartAtMs, hasProgress, hasPendingIntent, restored:false })
```

---

## 三、DOM 锚点

| 锚点 | 落点 | 取值 |
|---|---|---|
| `data-r9-entry-chip` | 入口按钮 | `"1"` |
| `data-r9-entry-phase` | 入口按钮 | `preparing｜working｜idle` |
| `data-r9-entry-pending` | 入口按钮（add-only） | 已揭示 ghost 数 |
| `data-r9-root-phase` | chip 容器 + 面板根（P-1） | 两处同源同值 |
| `data-cluster-stat-preparing` | 面板顶栏小字 | 整数 + `data-r9-count`（add-only，非桶） |
| `data-r9-pending-intents` / `data-r9-ghost` | 面板 Canvas（P-1） | 与 `intentGhosts` 逐一对应 |

---

## 四、测试（通道 A · 红先证 + 绿）

### 4.1 运行记录（单文件，均 ≤5min）

| 轮次 | 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| **RED（实现缺席：hook 文件临时移出）** | `python run_pnpm.py exec vitest run --config <temp> --project renderer-browser …/ClusterTreeTrigger.r9intent.test.tsx` | **1** | 1 suite failed / **0 tests**（`Failed to resolve import "…/useClusterIntentBridge"`） | 1.54s |
| **GREEN** | 同上（hook 已还原；末次 no-op 短路后复跑） | **0** | **10 passed / 10** | 2.04–2.21s（进程墙钟 3.79–4.27s） |
| 回归 `ClusterTreeTrigger.test.tsx` | `python run_pnpm.py exec vitest run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx` | **0** | **22 passed / 22** | 5.44s（进程墙钟 6.96s，末次复跑） |
| 追加回归 `ClusterTreeStateIntegration.r1.test.tsx` | 同命令（替换文件） | **0** | **6 passed / 6** | 5.75s（进程墙钟 7.28s，末次复跑） |

### 4.2 用例清单（10）

**纯处理（6）**：intent hidden + 父映射；start 同帧删除 + 子映射（父映射保留）；restored start 立删；cancel 驻留后删除；6 类非法/未知帧原样返回；非法 cancel 不误删。

**Entry 接线（4）**：
1. 初始 preparing → push intent（隐藏期 0 ghost / pending 0 / preparing）→ 揭示后 ghost=1 / working / `data-cluster-stat-preparing=1` / 面板 `data-r9-root-phase=working` → push start ⇒ ghost 0、计数消失；同时断言 `subscribe` / `unsubscribe` **从未调用**（旁听纪律）。
2. 关闭面板不丢 bridge：ghost 显形后关闭面板，`data-r9-entry-pending` 仍为 1；start 仍能清空（验证 Entry 常驻持有）。
3. cancel：显形后 cancel，驻留期 pending 仍 1，随后归零（无失败立方体 / 无 ErrorBoundary）。
4. 非法帧 / 非 raw / 非本会话帧不建 ghost（300ms > reveal 后仍 0），随后合法 intent 能建 ghost（正控制，证明观测动作发生）。

### 4.3 红先证

- **文件级 RED**：移出 `useClusterIntentBridge.ts` 后 rc=1、0 tests、import 解析失败；还原后 MD5 一致（`50066CB7B89B79E0B5E298F5199FCEAE`；其后为避免忽略帧触发无效重渲追加一处 `setState` no-op 短路，当前 MD5 = `C13FA3680993581515CAEE231FA1C513`，GREEN 已在该版本上复跑 10/10）。
- **用例级反事实断言**：各纯处理用例内置 `expect(() => expect(<正确期望取反>).toThrow()`；集成用例对「隐藏期判 working」「揭示后仍 preparing / ghost=0」均附反事实断言（判据非恒真）。

### 4.4 工具链口径（重要残余）

新测试文件**未注册**到 `cherry-studio-v1.9/vitest.config.ts` 的 `renderer-browser.test.include`（该文件为共享单点登记面，按本叶写面约束**未修改**）。因此任务书原命令在当前工作区会报 `No test files found`。本叶为执行验证使用**仓库外临时配置**（`C:\Users\jopsa\AppData\Local\Temp\opencode\r9p4.vitest.config.mts`：import 原 config + 向 `renderer-browser` include 追加本测试一行），未落任何仓库文件。**合流前置**：主线程在 `vitest.config.ts` 追加一行即可让标准命令生效。

---

## 五、残余 / 明确未做（不得视为闭合）

| # | 项 | 归属 |
|---|---|---|
| R1 | **usage UI 未接**：跨回合实例 / HUD 区间 / 归档口径属 P-2，本叶未接 | P-2 / 后续 |
| R2 | **live 未跑**：无 CDP、无提示词注入；V2b（ghost）/ V3（跨回合）未执行 | V-L（G-T2 后） |
| R3 | **P0 未回归**：未触碰 P0 六文件，也未跑 V1 终止链 live | P0 / V-L |
| R4 | **vitest 注册残余**：新测试未写入 `vitest.config.ts`（写面外）；标准命令需一行登记 | 主线程 |
| R5 | **孙辈先到无 anchor**：沿用 P-1 单级 `anchorOf`；父本身 pending 时 ghost 不挂载（chip `pendingIntents` 仍计入，面板 DOM 计数可低于 chip） | P-1 R5/R8 / 后续 |
| R6 | **hover 5 条轮播文案**未实现（P-1 只做不可点击 + 半透明） | 后续 |
| R7 | **未跑 typecheck / build**：只跑相关 browser 测试；`tsc=0` 属 R9 后置批 | 后置批 |
| R8 | 根相位 `delegating` 不存在（O-1 定稿 3 值）；chip 呼吸仍只看 `clusterActivity`，preparing 可能「有文案不呼吸」（CP-V §3.3 允许） | 设计已容 |

---

## 六、三段交接

- **(1) 工程过程**：读规划 §2.1/§3.3/§3.4、CP-V §3.2/§3.3/§5/§8、P-1/P-3 报告、module12 view 导出面、既有 Trigger / Runtime / RootTurnMeta / 测试风格 → 新建旁听桥（纯处理 + hook）→ 接线 Entry chip / 相位 / 面板四 props / 非桶计数 → 写 10 例测试 → 文件级 RED（hook 移出，rc=1）→ 还原 → GREEN 10/10 → 既有 Trigger 22/22 + R1 6/6 回归 → 追加忽略帧 no-op 短路后复跑 GREEN 10/10。
- **(2) 交接状态**：**P-4 范围内已完成**（相位源 + chip + ghost/映射 / 过滤接入 + 面板透传 + 非桶计数）；**未闭合**：usage UI / live / P0 回归 / vitest 注册 / typecheck。
- **(3) 最终结果**：3 个文件落盘；R9 新增 10 例全绿（RED 证据见 §4.1/§4.3）；既有 22 + 6 例零新红；`pendingIntents` 严格不进桶 / total / vm.stats；`subscribe` / `unsubscribe` 零调用（旁听）。
