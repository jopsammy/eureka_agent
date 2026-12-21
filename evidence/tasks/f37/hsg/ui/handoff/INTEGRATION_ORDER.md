# G-2 交接单（F37-UI · 快照注入）——可直接执行

> 执行方：**集成叶**（cherry token 单写）。本 lane **未写 cherry**。
> 目标：让产品 `HsgUI` 打开时消费 **H-14 真实语料**（44 active），而不是归档 86；可一键回退。

---

## 〇、前置（已在模块13 侧完成，勿重复）

1. `modules/模块13…/ui/h14_snapshot.py` 已存在并能产 `hsg-ui-snapshot/v1`（`--selfcheck` PASS）。
2. `modules/模块13…/ui/react/src/components/HsgEntry.tsx` 已支持可选 `snapshot` / `loader` prop（dist 已重建；`vitest 36/36`）。
3. 已生成快照：`test_reports/f37/hsg/ui/snapshots/h14_live_snapshot.json`（44/0/44，五视图 284 nodes/318 edges）。

---

## 一、执行步骤（按序）

| # | 动作 | 命令/内容 | 期望 |
|---:|---|---|---|
| 1 | 复制资源 | 把 `test_reports/f37/hsg/ui/snapshots/h14_live_snapshot.json` 复制为 `cherry-studio-v1.9/src/renderer/src/assets/h14_live_snapshot.json` | 文件存在，字节一致（sha256 相同） |
| 2 | 改 `HsgEntry.tsx`（3 行） | 见 §二 片段 | `tsc` 通过 |
| 3 | 构建/类型 | cherry 既有 `typecheck:web` 流程 | 0 error |
| 4 | 单元/渲染自检 | cherry 既有 vitest（若覆盖该组件） | 不回归 |
| 5 | 产品 dev 复验（人类窗口） | 打开 HSG overlay | 断言见 §三 |
| 6 | 回退演练 | 移除 `snapshot` prop → 重新打开 | 回到 archive 86 |

> 步骤 5 需 dev 实例；本交接单不代跑（禁 dev）。

---

## 二、片段（3 行改动）

文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx`

```tsx
import h14Snapshot from '@renderer/assets/h14_live_snapshot.json'   // +1
// ...
      <HsgUiEntry madokaEnabled={madokaEnabled} className={className} snapshot={h14Snapshot} />  // 改 1 行
```

- 若 `@renderer` alias 不可用于 JSON → 用相对路径 `../../../assets/h14_live_snapshot.json`（按实际层级）。
- **不要**改 `hsgHost.ts`（portal/boundary 与数据源无关）。
- **不要**新增 alias（仍消费 `@eureka/hsg-ui`）。

---

## 三、自检断言（产品 dev，DOM 级）

| # | 断言 | 期望 |
|---:|---|---|
| A1 | `document.querySelectorAll('[data-hsg-trigger]').length` | `1` |
| A2 | 打开 overlay 后 `[data-hsg-overlay]` | 存在，`role=dialog`、`aria-modal=true` |
| A3 | HUD `data-hsg-source` | `live` |
| A4 | HUD counts 文本/属性 | `44 / 0 / 44` |
| A5 | 五视图节点/边 | constellation 46/44 · task 47/46 · evidence 98/140 · time 45/44 · responsibility 48/44 |
| A6 | family 计数 | state 36 / craft 5 / structural 3 |
| A7 | 锚点文档链接 | ≥44，且指向 `.../h14/documents/<slug>.md` |
| A8 | legacy 痕迹 | DOM 中 `legacy.` id = **0**；无 `86 gems` / `archive 86` 文案 |
| A9 | 关闭后焦点 | 回到 trigger |

> **器械自检（必须）**：A1/A2 命中数为 0 时先判「观测失败」（选择器/挂载），**不得**判产品红。

---

## 四、回退

1. 删除 `snapshot={h14Snapshot}` 与 import（两处）→ 重新构建；
2. 组件回到 bundled `live_snapshot.json`（archive 86），**零分支、零开关**；
3. 如需保留资源文件不影响行为（未被引用即不打包/不生效）。

---

## 五、登记（集成叶填）

| 项 | 值 |
|---|---|
| 执行人 / `task_id` | 待填 |
| 资源文件 sha256 | 待填（应 = `test_reports/f37/hsg/ui/snapshots/h14_live_snapshot.json` 的 sha256） |
| 构建/类型结果 | 待填 |
| 产品 dev 断言 A1–A9 | 待填 |
| 回退演练 | 待填 |

---

## 六、已知风险

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 静态快照随构建固化，`.trae` 变化不自动刷新 | 需要时重跑 `h14_snapshot.py` 并重新复制（记 as-of） |
| R2 | 快照体积 ≈105 KB | 可接受；若在意体积，改用方案 B（运行时 loader，需主进程通道） |
| R3 | 术语：`source=live` 表示「活跃锚点集」，不是「实时从核拉取」 | 已在 `ui/snapshots/README.md` 声明 |
| R4 | 与 archive 86 并存时可能混淆 | 二选一注入；archive 路径不受影响 |
