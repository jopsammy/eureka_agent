# f27 R5 · R1 视图层迁移报告（R1 view owner）

- 日期：2026-10-25
- 唯一 owner：R1 视图层迁移（`src/view` 单一 owner）
- 目标：集群树 view 从 cherry 迁至模块12；`src/view` / `src/domain` 不出现 `@renderer` / `@main` / `cherry-studio`；cherry 仅保留 Trigger/Mount 宿主 + re-export shim
- 纪律：未启动 dev、未改 `public/`、未改主进程、未改 `current-note.md`、未触碰 R5-01..R5-26 功能语义；所有子进程 `creationflags=0x08000000`，单轮 ≤ 10s（上限 5min）

---

## 1. 文件清单

### 1.1 迁入模块12 `src/view/`（19）

| 文件 | 说明 |
|---|---|
| `ClusterTreePanel.tsx` | Panel；子会话详情改为宿主注入 |
| `ClusterTreeIso.tsx` | Iso 舞台 |
| `ClusterTreeCanvas.tsx` | Canvas + fs 再导出 |
| `ClusterTreeNode.tsx` | 行节点 |
| `ClusterTreeViewport.tsx` | 窗口容器 |
| `ClusterTreeArchive.tsx` | 归档/空态/大 N 回退 |
| `ClusterTreeCardModel.ts` | 纯辅助 |
| `ClusterTreeHudMeta.ts` | HUD 常量/回合 meta |
| `ClusterTreeHudStore.ts` | fs/camera 单例与命令总线 |
| `ClusterTreeHudTopBar.tsx` | 顶栏 |
| `ClusterTreeHudBottomBar.tsx` | 底栏 + 统计行 |
| `ClusterTreeReviewDrawer.tsx` | 审阅抽屉 |
| `TerminationModal.tsx` | 终止确认 |
| `ReceiptDrawer.tsx` | 终止回执 |
| `GovernanceDock.tsx` | 治理 dock / 仲裁徽标 |
| `CubeNode.tsx` | 立方体视觉 |
| `LabelLayer.tsx` | 标签层 |
| `NodeActionPanel.tsx` | 节点动作控制器 |
| `NodeDetailCard.tsx` | 详情卡 |

### 1.2 模块12 新增（5）

| 文件 | 职责 |
|---|---|
| `src/view/types.ts` | 本地结构类型：`ClusterChildDetail` / `ClusterTreeActions` / `TerminalRecord` / `NodeDetailSource` 等（不复用 cherry import） |
| `src/view/subagentVisual.ts` | role → 图标/强调色查表（lucide + domain `visualMarkOf` / `colorForRole`） |
| `src/view/index.ts` | view 公共面：Panel、NodeDetailCard/NodeActionPanel、HUD store/meta、`G4_TOKENS`、host 类型 |
| `src/domain/time.ts` | `formatClock` / `formatDuration` 纯函数（原 cherry hook 迁出） |
| `src/domain/navPath.ts` | `isLegalNavPath` 等纯函数（Panel 导航链校验用；原 cherry `services/subagent/navPath`） |

### 1.3 模块12 修改（5）

| 文件 | 变化 |
|---|---|
| `src/index.ts` | 导出 `./view`；`CLUSTER_TREE_MODULE_STATUS = 'migrating'` |
| `src/domain/index.ts` | 增加 `navPath` / `time` 导出；清理注释中的宿主框架字样 |
| `src/domain/arbitration.ts` | 增加 `ARBITRATION_STATUSES` / `ARBITRATION_STATUS_LABELS`（view 用） |
| `src/domain/identity.ts` | 增加 `visualMarkOf` / `colorForRole`（纯查表） |
| `package.json` | 增加 `lucide-react` peer/dev 声明 |

### 1.4 cherry 侧（宿主 + shim）

| 文件 | 变化 |
|---|---|
| `pages/agents/components/ClusterTreeTrigger.tsx` | 保留宿主；Panel/类型/store 改从 `@eureka/cluster-tree` 导入；选中态上提 + `useClusterChildDetail` 注入；删除重复 Panel props 定义 |
| `pages/agents/hooks/useRootTurnMeta.ts` | `formatClock` / `formatDuration` 改为从模块12 `src/domain/time` 导入并再导出（单一实现） |
| `pages/agents/components/ClusterTreePanel/Iso/Canvas/Node/Viewport/Archive/CardModel/HudMeta/HudStore/HudTopBar/HudBottomBar/ReviewDrawer/TerminationModal/ReceiptDrawer/GovernanceDock/CubeNode/LabelLayer/NodeActionPanel/NodeDetailCard` | 原文件改为 re-export shim（19 个；有 default 的保留 default 导出） |
| `pages/agents/components/ClusterTreeCard.tsx` / `ClusterTreeHud.tsx` | 原再导出壳路径改指模块12 view（保持既有测试 import 面） |
| `pages/agents/components/__tests__/Module12Alias.r0.test.ts` | STATUS 期望 `skeleton` → `migrating` |
| `tsconfig.web.json` | 补 `react` / `react/jsx-runtime` / `react-dom` / `styled-components` / `lucide-react` paths，供模块12源码 typecheck（运行时仍走 cherry 既有 node_modules） |

---

## 2. Props / 行为面变化

### 2.1 `ClusterTreePanel`

| 项 | before | after |
|---|---|---|
| `useClusterChildDetail` | Panel 内部调用（`enableChildDetail` 控制） | **移除**；改为可选 `childDetail?: ClusterChildDetail` 宿主注入 |
| `enableChildDetail` | 控制内部 hook | 保留字段但标记 `@deprecated`（Panel 不再使用；旧调用面不炸） |
| `onSelectedChange` | 无 | 新增 `(id: string \| null) => void`；选中/关闭/回放清空时上报 |
| 其余 props | `vm/layout/actions/onNavigate/archive/identityOf/detailOf/archiveHistory/onClose/turn` | 不变 |

### 2.2 cherry `ClusterTreePanelHost`（Trigger 内）

- 新增 `selectedId` 状态；
- `useClusterChildDetail(selectedId, { enabled: selectedId !== null, running: selectedNode?.state === 'running' })` 在宿主计算；
- 把 `childDetail` + `onSelectedChange={setSelectedId}` 传给 Shell → Panel；
- 其余数据适配（`useRootTurnMeta` / `useClusterTreeActions` / `useDelegatedSessions` / `useRootInputId` / `useClusterTurnHistory` / 仲裁订阅 / VM 构建）原样保留。

### 2.3 行为不变量

- DOM 锚点、样式、文案、事件、z-index、`document.body` fs 副作用、fs/camera 单例语义**未改**（源码按字节搬移后仅改 import / props 接线）。
- `ClusterTreePanel` 的选中/聚焦/开卡、Esc 分层、归档/回放、治理 dock、终止/回执链路均未改逻辑。
- 26 条功能未触碰。

---

## 3. Re-export shim 面

所有 shim 形如（有 default 者追加第二行）：

```ts
export * from '../../../../../../../modules/模块12_集群树可视化/src/view/<Name>'
export { default } from '../../../../../../../modules/模块12_集群树可视化/src/view/<Name>'
```

- 覆盖 19 个迁移文件；另 `ClusterTreeCard.tsx` / `ClusterTreeHud.tsx` 保留原多文件再导出形状，仅把源路径指向模块12。
- 既有测试 import 面（`../ClusterTreePanel` / `../ClusterTreeCard` / `../ClusterTreeHud` / `../CubeNode` / `../ClusterTreeCanvas` 等）**零改动**。
- 模块12 `src/index.ts` 导出 `./domain` + `./view`；`@eureka/cluster-tree` 可直接取 Panel、类型、fs store、`G4_TOKENS`、`ClusterTreeTurnMeta`。

---

## 4. 验证结果

命令形态（每文件一轮，Python `subprocess` → `node.exe`，`creationflags=0x08000000`，cwd = `d:/eureka_agent/cherry-studio-v1.9`）：

```
node node_modules/vitest/vitest.mjs run --project renderer-browser <test-file>
```

### 4.1 任务指定定向测试 + STATUS 同步 alias（10/10 绿）

| # | 测试文件 | rc | Test Files | Tests | 墙钟 |
|---|---|---|---|---|---|
| 1 | `R4Integration.r4.test.tsx` | 0 | 1 passed | 6 passed | 9.7s |
| 2 | `R4CameraLayout.r4.test.tsx` | 0 | 1 passed | 8 passed | 4.2s |
| 3 | `R4CardJump.r4.test.tsx` | 0 | 1 passed | 31 passed | 5.0s |
| 4 | `R4Hud.r4.test.tsx` | 0 | 1 passed | 11 passed | 4.1s |
| 5 | `R4ArchiveGovernance.r4.test.tsx` | 0 | 1 passed | 16 passed | 4.1s |
| 6 | `ClusterTreePanelF6.f27f6.test.tsx` | 0 | 1 passed | 1 passed | 3.6s |
| 7 | `ClusterTreeDetail.r5b.test.tsx` | 0 | 1 passed | 9 passed | 3.3s |
| 8 | `R5bChrome.r5b.test.tsx` | 0 | 1 passed | 4 passed | 3.8s |
| 9 | `R5bTerminationPortal.r5b.test.tsx` | 0 | 1 passed | 5 passed | 4.1s |
| 10 | `Module12Alias.r0.test.ts`（STATUS 同步） | 0 | 1 passed | 1 passed | 3.2s |

合计：**91 个指定用例 + 1 个 alias 用例**，0 failed。

### 4.2 追加回归（视图面直接受影响，18/18 绿）

| 测试文件 | rc | Tests |
|---|---|---|
| `R4CubeGrammar.r4.test.tsx` | 0 | 19 passed |
| `R4LabelMotion.r4.test.tsx` | 0 | 11 passed |
| `R5VisualFidelity.r5.test.tsx` | 0 | 11 passed |
| `R5bBackground.r5b.test.tsx` | 0 | 3 passed |
| `R2TerminationAtomic.r2.test.tsx` | 0 | 18 passed |
| `ClusterTreeReplay.r5b2.test.tsx` | 0 | 9 passed |
| `ClusterTreeDragGuard.r5b2.test.tsx` | 0 | 6 passed |
| `ClusterTreeActions.f27f.test.tsx` | 0 | 9 passed |
| `ClusterTreeArbitration.f27b6.test.tsx` | 0 | 5 passed |
| `ClusterTreePanel.f27b1.test.tsx` | 0 | 10 passed |
| `R0RedF2ClickV103.r0red.test.tsx` | 0 | 10 passed |
| `ClusterTreeViewport.f27e.test.tsx` | 0 | 8 passed |
| `ClusterTreeReuse.r5b.test.tsx` | 0 | 3 passed |
| `ClusterTreeTurnMeta.r5b.test.tsx` | 0 | 8 passed |
| `ClusterTreeTrigger.test.tsx` | 0 | 14 passed |
| `ClusterTreeStateIntegration.r1.test.tsx` | 0 | 6 passed |
| `useClusterTreeActions.test.tsx` | 0 | 10 passed |
| `R3GovernanceGroup.r3.test.ts` | 0 | 23 passed |

合计 **183 passed**，0 failed。全部单轮 ≤ 11.5s。

### 4.3 typecheck web

```
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false
```

- **rc = 0**（首轮暴露宿主依赖解析问题，补 `tsconfig.web.json` paths 后全绿；模块12 源码自身无类型错误）。

### 4.4 禁止导入扫描

扫描范围：`modules/模块12_集群树可视化/src/view/**`、`src/domain/**`、`src/index.ts`
模式：`@renderer` / `@main` / `cherry-studio`

- 结果：**0 命中（CLEAN）**。

### 4.5 lint

```
node node_modules/eslint/bin/eslint.js --fix <cherry 改动文件>
```

- rc = 0；0 errors（仅既有 5 条 warning：`no-restricted-syntax` 日志 + `react-hooks/exhaustive-deps`，均非本次引入）。
- 模块12 无独立 eslint 配置，未跑模块12 lint（见残余 3）。

---

## 5. 残余 / 风险

1. **模块12 独立构建 / typecheck（R3 门）未做**：模块12 `package.json` 已声明 `lucide-react`，但本机 `modules/模块12_集群树可视化/node_modules` 未安装依赖；目前依赖 cherry 工程解析（Vite/vitest 与 tsconfig paths 均实测可用）。R3 切 dist 时必须 `install` 后跑模块12 自身 `tsc/vite build`。
2. **`tsconfig.web.json` 新增 5 条 paths**（react/react-jsx-runtime/react-dom/styled-components/lucide-react）：仅解决**跨目录源码 typecheck**；运行时解析未变（cherry node_modules）。若后续模块12 独立发包，可移除这些宿主 paths。
3. **模块12 自有测试未在本轮运行**：该目录未安装 vitest 依赖（仅 `.vite` 缓存）；域测试未受本次迁移实质影响（domain 改动为新增导出/纯函数），cherry 侧 `R3GovernanceGroup` 23/23 通过。建议 R3 安装依赖后补跑模块12 `src/__tests__`。
4. **`useRootTurnMeta` 通过深相对路径引用模块12 domain/time**：保证 `formatClock` / `formatDuration` 单一实现；若后续路径调整需同步该 import（测试 `ClusterTreeTurnMeta.r5b` 已覆盖行为）。
5. **同名单例唯一性**：fs store / camera / `VM_INDEX` 只存在于模块12 一份；cherry shim 仅再导出，未产生第二实例（相关测试全绿）。
6. **无因 cherry 依赖而保留的 view**：19 个 view 全部去 cherry 运行时依赖；`subagentVisual` 的 lucide 图标表按纯呈现复制入模块12（domain 取 role 轴），无 `@renderer` 回引。

---

## 6. 下一步

1. R2/R3：按 R0_CONTRACT §4 继续 S/C/V/U/M 分域功能演进；R1 已把 view 写面收敛到 `modules/模块12_集群树可视化/src/view/`。
2. B 基建：模块12 安装依赖并跑独立 `typecheck` / `vite build`（R3 切 dist 前）。
3. 视觉/行为回归：本轮未启动 dev，建议后续人类活测前按 §4.13 双通道补充通道 B 探针（本报告仅通道 A + 定向组件测试）。
