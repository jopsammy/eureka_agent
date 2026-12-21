# 模块12 R0 冻结契约（行为中性）

> 2026-10-25 人类批准：P0 = 迁移 + 端口化 + 行为中性拆分；R5-01..R5-26 唯一编号。
> 本文件先冻结接口/所有权；R1 再按切片落地。

## 1. 迁移三分表

| 依赖 | 处置 | 说明 |
|---|---|---|
| `clusterTree.ts` / `clusterIso.ts` / `clusterIsoGeometry.ts` / `labelSolver.ts` / `turnArchive.ts` / `governanceGroup.ts` | **迁移** | 纯 TS，进 `src/domain` |
| `subagentState` / `subagentTree` / `subagentSpec` / `arbitrationState` / `subagentVisual` | **保留 + port** | 全局状态机/仲裁/语义仍归 cherry；VM 投影经 host port，禁止模块12 反向 import `@renderer` |
| `useRootTurnMeta` / `useClusterChildDetail` / `useClusterTreeActions` / `useDelegatedSessions` / `useRootInputId` | **宿主适配** | cherry `ClusterTreeMount` 调 hooks，向模块12 传值/回调 |
| `ClusterTreeTrigger.tsx` | **拆分** | cherry 保留 trigger 按钮 + Mount；框架/拖拽/Guard 进模块12 view |
| `ClusterTreeCard.tsx` | **预拆** | `NodeDetailCard` / `NodeActionPanel` / `cardModel`；单一 owner 先做，禁止 C/V/S 并行改 |
| `ClusterTreeHud.tsx` | **预拆** | topbar / bottombar / fsStore / camStore / meta；`identityOf`/`archiveHistory`/`insets` 进 port |
| `formatClock` / `formatDuration` | **迁移** | 纯函数进 domain，view 不再依赖 cherry hook |

## 2. VM v2 字段（冻结名，nullable 语义显式）

```ts
interface ClusterTreeNodeVMV2 {
  // 既有
  id: string
  parentId: string | null
  children: string[]
  state: SubagentState
  displayName: string
  depth: number
  originInputId: string | null
  originSource: ClusterOriginSource
  syntheticContinuation: boolean
  newTurn: boolean
  arbitration?: ArbitrationProjection
  // R5 新增（无源 = null，禁止 0/‘—’ 伪造）
  turnKind?: 'root' | 'governance-continuation' | 'delegation' | 'unknown'
  startedAt?: string | null
  endedAt?: string | null
  elapsedMs?: number | null
  workTimeMs?: number | null
  lastTool?: string | null
  toolCount?: number | null
}
```

`turnKind`/`startedAt`/`endedAt` 只由 host 注入；domain 不读 cherry store。
治理族 subagent（Geass/Homura/GN-004/未知族）一律 `turnKind='governance-continuation'`，**不产生新的 origin**（#21 人类裁决）。

## 3. Host port（渲染层内部，不升 public）

```ts
export interface ClusterTreeHostPort {
  vm: ClusterTreeVM
  layout: ClusterTreeLayout
  turn: ClusterTreeTurnMeta
  archiveHistory: readonly TurnArchiveRecord[]
  identityOf?: (id: string) => unknown
  detailOf?: (id: string) => NodeDetailSource | undefined
  actions?: ClusterTreeActions
  enableChildDetail?: boolean
  onNavigate: (id: string) => void
  onClose?: () => void
}
```

`insets` 由 Panel 内部计算并下传 Canvas/Label：`{ top: 40, bottom: 40, right: fullDetail ? 360 : 0 }`；compact 不扣 right。
`fsStore` / `camStore` 由模块12 view 内部持有；cherry trigger 不再直接写 fs 单例。

## 4. 所有权（R1/R2 同文件不并写）

| Owner | 写面 | 条目 |
|---|---|---|
| D 域 | `src/domain/**` + 域测试 | R5-01/10/16/17/18(模型)/21/22(分类) |
| H 宿主 | `src/host.ts`、`src/index.ts`、cherry `ClusterTreeMount.tsx`/`Trigger` | R5-02/16/17(数据供给) |
| S 舞台 | `Panel/Iso/Archive/Viewport` | R5-03(接线)/08(布局)/09/14/15/24 |
| C 卡片/动作 | `CardShell/NodeActionPanel/Node/Review/Termination/Receipt/GovernanceDock` | R5-04/05/06/07/09/10/12/13/24/25 |
| V 画布/视觉 | `Canvas/CubeNode/LabelLayer` | R5-03(fit)/18/19/20/21/23/24/25 |
| U 顶栏/品牌 | `Hud` + logo | R5-16/17/21/26 |
| M 消息/终止 | `useClusterTreeActions` + main/preload | R5-11/22/07(禁用数据) |
| B 基建 | cherry vite/vitest/tsconfig + 模块12 build | 迁移/alias/test |
| E 证据 | `test_reports/f27/**` | R5-02/21/通道B |

## 5. 冻结点

- F1（R0）：本文件 §2/§3 + `TerminalRecord` + insets + 排序/续接口径。
- F2（R1 出口）：回合原点/续接语义 + #21 三方时间线结论。
- F3（R2 入口）：`detailMode=compact|full` 契约（Panel 定位置，Card 渲内容）。

## 6. R0 进度

- [x] 模块12 骨架（package/vite/vitest/tsconfig/index）
- [x] cherry `@eureka/cluster-tree` source alias（dev/vitest/browser）
- [x] alias smoke 1/1
- [x] FIX_SPEC3 与唯一编号
- [x] 工程目录拓扑 v6 / f27 topology v5
- [x] Card/HUD 预拆（单 owner；131 tests）
- [x] domain 迁移（69/69；cherry 定向 106/106）\r\n- [x] view 迁移 + 每片 parity（19 组件；cherry shim；10/10 + 18/18）
- [x] 模块12 独立 typecheck/build/test 门（tsc 0 / build 0 / 86 tests）

