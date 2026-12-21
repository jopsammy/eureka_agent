# F37-UI · 集成叶片段（G-1~G-4）——**未应用，交集成叶**

> 本文件是**片段与需求**，不是已落改动。本 lane 未写 cherry host。
> 前置事实（本轮已完成，模块13 侧）：
> 1. `modules/模块13…/ui/h14_snapshot.py`：真实语料快照生产者（`--selfcheck` / `--red` 均 PASS）；
> 2. 组件库 `HsgEntry` 已支持注入 `snapshot` / `loader`（本轮新增**可选 prop**，向后兼容；`typecheck 0`、`build 0`、`vitest 36/36`）。

---

## 一、写权与现状（只读核对）

| # | 文件 | 归属 | 现状 | 本轮结论 |
|---|---|---|---|---|
| G-1 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/hsgHost.ts` | f37 组 E（只读避让） | portal host + error boundary | **无需改动**（与数据源无关） |
| G-2 | `…/components/HsgEntry.tsx` | f37 组 E | `<HsgUiEntry madokaEnabled={...} />` | **需改**：注入 snapshot 或 loader |
| G-3 | `…/components/AgentChatNavbar/AgentContent.tsx` | f37 组 E | 旧入口已移除 | **无需改动** |
| G-4 | `electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` / `AgentNavbar.tsx` | **集成叶单写** | 已挂 `@eureka/hsg-ui` alias | **无需新 alias**（同一包，仅新增可选 prop） |

---

## 二、G-2 片段（三选一，需集成叶选型）

### 方案 A（推荐 · 静态注入，零网络、零 IPC）

`HsgEntry.tsx`（cherry）新增：

```tsx
import { HsgEntry as HsgUiEntry } from '@eureka/hsg-ui'
import h14Snapshot from '@renderer/assets/h14_live_snapshot.json' // 由模块13生产者产出的 JSON（构建期静态资源）
import { useAppSelector } from '@renderer/store'
import { HsgHost } from './hsgHost'

const HsgEntry = ({ className }: { className?: string }) => {
  const madokaEnabled = useAppSelector((state) => state.settings.madokaEnabled)
  return (
    <HsgHost>
      <HsgUiEntry madokaEnabled={madokaEnabled} className={className} snapshot={h14Snapshot} />
    </HsgHost>
  )
}
export default HsgEntry
```

- **需要集成叶**：把 `test_reports/f37/hsg/ui/snapshots/h14_live_snapshot.json` 复制为 `cherry-studio-v1.9/src/renderer/src/assets/h14_live_snapshot.json`（新增资源文件，属 alias token 组之外，但仍是 cherry 写面 → **集成叶**执行）。
- 代价：快照随构建静态化（不随 `.trae` 变化刷新）；体积 ≈ 220 KB。
- 性质：`source=live`、44 active、`archive` 缺省 → 组件按「活跃集」渲染五视图。

### 方案 B（运行时 loader，可刷新）

```tsx
<HsgUiEntry
  madokaEnabled={madokaEnabled}
  className={className}
  loader={async () => (await fetch('eureka://hsg/h14-live-snapshot')).json()}
/>
```

- **需要**：主进程/协议提供一个只读通道（`hsgHost` 之外，属主进程写面）→ 不在本轮范围。
- 优点：快照可刷新；缺点：新增 IPC/协议面，需 GN-004 + 回退开关。

### 方案 C（先不切源）

保持现状（archive 86），等 CH-HSG-2 落位 + H-14f 人类审阅通过后再选 A/B。

---

## 三、切换后的期望（供集成叶自检）

| 断言 | 期望 |
|---|---|
| HUD `data-hsg-source` | `live`（方案 A/B） |
| counts | active **44** / archived **0** / total 44 |
| 五视图 nodes/edges | constellation 46/44 · task 47/46 · evidence 98/140 · time 45/44 · responsibility 48/44 |
| family 计数 | state 36 / craft 5 / structural 3 |
| 无 legacy | DOM 中无 `legacy.` id、无 "86 gems"/"archive 86" 文案 |
| 回退 | 移除 `snapshot`/`loader` prop 即回到 bundled archive 86（零代码分支） |

---

## 四、本 lane 已交付的模块13 侧改动（非 cherry）

| 文件 | 性质 | 验证 |
|---|---|---|
| `modules/模块13…/ui/h14_snapshot.py`（新增） | 真实语料快照生产者（自包含） | `--selfcheck` PASS、`--red` 4/4 |
| `modules/模块13…/ui/react/src/components/HsgEntry.tsx`（改） | 新增可选 `snapshot` / `loader` prop，转发给 `HsgOverlay` | `tsc --noEmit` 0；`vite build` 0；`vitest 36/36` |
| `modules/模块13…/ui/dist/**`（重建） | 构建产物更新（含新 prop 类型） | 同上 |

> 回滚：删除 `h14_snapshot.py` + 还原 `HsgEntry.tsx` 两处 prop + 重建 dist 即可；无行为变化（缺省行为与旧版一致）。

---

## 五、待集成叶登记

| 项 | 状态 | 备注 |
|---|---|---|
| G-2 选型（A/B/C） | **待集成叶/人类** | 推荐 A（零网络、零 IPC、可回退） |
| 资源文件落 cherry | **待集成叶** | `src/renderer/src/assets/h14_live_snapshot.json`（写权不在本 lane） |
| 产品 dev 复验 | **待人类窗口** | 五视图 + 44 active；红先证沿用 H-13d 探针 |
| G-1/G-3/G-4 | **无需改动** | 见 §一 |
