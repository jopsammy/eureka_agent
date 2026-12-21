# H-13 · @eureka/hsg-ui 产品化契约（GL-0 预定义，2026-10-30）

> H-13a 实现本契约；H-13b 只通过 `@eureka/hsg-ui` alias 消费，禁止 import 模块13 src。
> H-13c 产出真实 `hsg-ui-snapshot/v1`；H-13d 验证。

## 包与导出

- 包名：`@eureka/hsg-ui`（模块13 `ui/package.json`）。
- 构建：vite lib，`react/react-dom/styled-components` externalize。
- 导出（`ui/react/src/index.ts`）：
  - `HsgEntry`（default 或 named）：trigger + overlay 的完整产品入口。
  - `HsgOverlay`（named）：overlay shell（便于测试）。
  - `HsgButton`（named）：仅 trigger（便于测试）。
  - 类型 `HsgUiSnapshot`、`HsgUiSource`。

### HsgEntry props

```ts
type HsgEntryProps = {
  madokaEnabled?: boolean       // false/undefined → 不渲染 trigger
  className?: string
  buttonRef?: React.Ref<HTMLButtonElement>
}
```

- trigger：`button[data-hsg-trigger]`，图标 + 文字/tooltip「星座」；`aria-label` 明确。
- overlay：`role="dialog" aria-modal="true"`，`data-hsg-overlay`，z-index **2100**（低于终止确认 3000）；默认全屏。
- 关闭：`[data-hsg-close]` X + Esc；关闭后焦点归还 trigger。
- 内部 loading / error / empty / refresh；局部 error boundary 不炸主聊天。
- 不依赖 8779；P0 使用 bundled `hsg-ui-snapshot/v1`。
- `madokaEnabled` 由 cherry HsgEntry 传入（`settings.madokaEnabled`）。

## 快照契约 `hsg-ui-snapshot/v1`

```json
{
  "schema": "hsg-ui-snapshot/v1",
  "source": "live|archive",
  "generated_at": "ISO-8601",
  "seq": 0,
  "counts": {"active": 0, "archived": 86, "total": 86},
  "views": {
    "constellation": {"view":"constellation","nodes":[],"edges":[],"root":"sha256:...","omitted":0,"note":"","legend":{},"budget":8},
    "task": {}, "evidence": {}, "time": {}, "responsibility": {}
  },
  "push": {"ok": true, "status": "nominal", "lines": [], "items": [], "root": "sha256:...", "meaning": "...", "action": "..."}
}
```

- `source`/`generated_at`/`seq` 必须在 UI 顶部 badge 可见。
- 无活跃 claim：`counts.active=0`，明确显示「无活跃锚点 / 归档 86」，不得 fixture 冒充。
- `views` 必须是 H-09 `ViewGraph.to_dict()` 形态；UI 不重算 fold/root/state/meaning。
- H-13c 写入 `modules/模块13_Homura-s-gun锚点契约/ui/snapshots/live_snapshot.json`；H-13a 以 bundled import 消费。

### archive 扩展（additive；active=0 时必须提供）

```json
"archive": {
  "mode": "archive",
  "total": 86,
  "root": "sha256:...",
  "buckets": {"legacy_placeholder": 62, "legacy_unbacked": 12, "legacy_open": 12},
  "status_counts": {"当前不可判定": 74, "未闭合": 8, "已闭合": 4},
  "clusters": [{"key":"f37/b7::closure","scope":"f37/b7","claim_type":"closure","members":86,"status_counts":{},"bucket_counts":{}}],
  "claims": [{
    "id":"legacy.xxx","anchor_id":"...","scope":"f37/b7","claim_type":"closure",
    "status":"archived","asserted_status":"当前不可判定","bucket":"legacy_placeholder",
    "source_file":"xxx.json","evidence_ref":".anchors/xxx.json","evidence_hash":"sha256:..."
  }],
  "views": {
    "constellation": {"view":"constellation","nodes":[],"edges":[],"root":"sha256:...","omitted":0,"note":"","legend":{},"budget":8},
    "task": {}, "evidence": {}, "time": {}, "responsibility": {}
  }
}
```

- 归档视图是**独立的只读 archive projection**：`status=archived`、`authority=none`、永不 `SUPPORTED`；不得把 archived 写成 active，不得改变 H-08/H-09 活跃集语义。
- `archive.root` 用 H-07a `MerkleDAG` 对 archived leaves 计算；`archive.views` 节点/边覆盖 86 claims（星座可有簇+宝石；五视图可分组但都必须有真实数据）。
- H-13a：`source=archive` 时优先消费 `archive.views`，banner 显示「归档（非活跃）· 86」；`archive.total=0` 才允许「当前无簇」。

## H-13b 薄挂点

- 新增 `cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx`（薄包装，读 `settings.madokaEnabled`）。
- 新增 `.../hsgHost.ts`（portal host / error boundary / 生命周期）。
- `AgentNavbar.tsx` 一行挂载 `<HsgEntry />`（全局右侧）。
- 移除 `AgentContent.tsx` 旧 `data-eureka="hsg-constellation-trigger"`/`window.open` 入口，保留一处语义。
- alias：`@eureka/hsg-ui` → 模块13 `ui/dist/index.js`；tsconfig paths → `ui/dist/index.d.ts`；vitest alias 同步。
- 禁止 cherry import 模块13 `ui/react/src`；禁止 `data-insp-path` 绝对路径。

## 验收

- 入口：madokaEnabled 时任意页面/无会话可见 `data-hsg-trigger`；点击应用内 overlay（非系统浏览器）。
- 关闭：X/Esc；焦点归还；z=2100；不炸主聊天。
- 数据：真实 archive/live badge + seq/generated_at；无活跃时「无活跃锚点 / 归档 86」。
- 测试：真实挂载（非 jsdom-only）、真实 pointer、关闭焦点、真实数据、红先证/自检。
