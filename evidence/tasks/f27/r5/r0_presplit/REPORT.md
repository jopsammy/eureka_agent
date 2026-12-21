# f27 R5 · R0 行为中性预拆报告（Card / HUD）

- 日期：2026-10-25
- 唯一 owner：R0 预拆（单一 owner 写面，未与 C/V/S 并行）
- 范围：**只改 cherry 现有集群树组件**（`cherry-studio-v1.9/src/renderer/src/pages/agents/components/`）
- 未改：`modules/模块12_集群树可视化/**`、`FIX_SPEC3`、`current-note.md`、`public/**`
- 未启动 dev、未开可见窗口；所有子进程 `creationflags=0x08000000`

---

## 1. 文件清单

### 1.1 新增（7）

| 文件 | 职责 |
|---|---|
| `ClusterTreeCardModel.ts` | 纯辅助：`errorMessageOf` / VM 索引（`VM_INDEX` + `registerClusterVm` + `clusterVmOf`）/ `countDescendants` / `recordStateLabel` / `outputKindOf` / `previewOf` / `branchOf` / `createdLabelOf` |
| `NodeActionPanel.tsx` | 终止动作控制器（原 `NodeActionPanel` + `ReceiptEntry` / `Feedback` 样式） |
| `NodeDetailCard.tsx` | 详情卡主渲染 + 全部卡片样式；`NodeDetailCardProps` / `NodeDetailSource` |
| `ClusterTreeHudStore.ts` | fs 单例（snapshot/subscribe/set/toggle + `useBodyFullscreen`）+ camera 商店与命令总线（含 `EMPTY_CAM`） |
| `ClusterTreeHudMeta.ts` | `CLUSTER_INSET_TOP/BOTTOM` / `ClusterScene` / `ClusterTreeTurnMeta` / `headerMetaOf` / `anomalyCountOf` / 6 桶词表与判据 / `hasText` |
| `ClusterTreeHudTopBar.tsx` | 顶栏 `ClusterTreeTopBar`（+ 兼容导出 `ClusterTreeHeader`） |
| `ClusterTreeHudBottomBar.tsx` | 底栏 `ClusterTreeBottomBar` + `ClusterTreeStatsRow` + 筛选全局样式 |

### 1.2 改为再导出壳（2）

| 文件 | 变更 |
|---|---|
| `ClusterTreeCard.tsx` | 仅 `export ... from`，既有 import 面不变 |
| `ClusterTreeHud.tsx` | 仅 `export ... from`，既有 import 面不变 |

### 1.3 内部 import 更新（7）

| 文件 | 变化 |
|---|---|
| `ClusterTreeCanvas.tsx` | `NodeActionPanel` → `./NodeActionPanel`；`countDescendants` → `./ClusterTreeCardModel`；HUD 常量 → `./ClusterTreeHudMeta`；fs/cam → `./ClusterTreeHudStore`；`clusterFsSnapshot` 等再导出源改为 store |
| `ClusterTreeIso.tsx` | `registerClusterVm` → model；`TopBar/BottomBar` → 各自视图文件；insets 类型 → meta |
| `ClusterTreePanel.tsx` | `NodeDetailCard` → `./NodeDetailCard`；fs/cam → store；场景/回合类型 → meta |
| `ClusterTreeNode.tsx` | `NodeActionPanel` → `./NodeActionPanel` |
| `ClusterTreeTrigger.tsx` | `NodeDetailSource` → `./NodeDetailCard`；fs → store；`ClusterTreeTurnMeta` → meta |
| `ClusterTreeCanvas.tsx` / 其余 | 仅 import/export 排序（`eslint --fix`） |

测试文件**未改动**：`R4CardJump` / `R4Hud` 继续从 shell（`../ClusterTreeCard` / `../ClusterTreeHud`）导入，用于验证再导出壳兼容。

---

## 2. 导出面 before / after

### 2.1 `ClusterTreeCard.tsx`（shell 前后完全一致）

| before | after |
|---|---|
| `errorMessageOf` | ✅ 同 |
| `registerClusterVm` | ✅ 同 |
| `countDescendants` | ✅ 同 |
| `NodeActionPanel` | ✅ 同 |
| `NodeActionPanelProps`（type） | ✅ 同 |
| `outputKindOf` | ✅ 同 |
| `NodeOutputKind`（type） | ✅ 同 |
| `NodeDetailCard` | ✅ 同 |
| `NodeDetailCardProps`（type） | ✅ 同 |
| `NodeDetailSource`（type） | ✅ 同 |

新增内部导出（不经 shell）：`clusterVmOf` / `recordStateLabel` / `previewOf` / `branchOf` / `createdLabelOf`（`ClusterTreeCardModel`，供拆分后的兄弟文件使用）。

### 2.2 `ClusterTreeHud.tsx`（shell 前后完全一致）

| before | after |
|---|---|
| `CLUSTER_INSET_TOP` / `CLUSTER_INSET_BOTTOM` | ✅ 同 |
| `ClusterScene`（type） | ✅ 同 |
| `clusterFsSnapshot` / `subscribeClusterFs` / `toggleClusterFs` / `setClusterFs` | ✅ 同 |
| `ClusterCanvasCamState`（type） | ✅ 同 |
| `clusterCamSnapshot` / `subscribeClusterCam` / `publishClusterCam` | ✅ 同 |
| `ClusterCamCommands`（type） | ✅ 同 |
| `registerClusterCamCommands` / `zoomClusterCamBy` / `fitClusterCam` / `resetClusterCamFocus` | ✅ 同 |
| `ClusterTreeTurnMeta`（type） | ✅ 同 |
| `ClusterTreeTopBar` / `ClusterTreeTopBarProps` | ✅ 同 |
| `ClusterTreeStatsRow` | ✅ 同 |
| `ClusterTreeBottomBar` / `ClusterTreeBottomBarProps` | ✅ 同 |
| `ClusterTreeHeader` | ✅ 同（保留在 `ClusterTreeHudTopBar.tsx`） |

新增内部导出（不经 shell）：`useBodyFullscreen` / `EMPTY_CAM` / `HeaderMeta` / `hasText` 等（拆分文件内部使用）。

### 2.3 行为不变量

- DOM 锚点、样式、文案、事件、z-index、`document.body` 副作用、单例语义（同值不通知、fs `data-fs` 写入）均原样搬移，未改写。
- `ClusterTreeCanvas` 对 `clusterFsSnapshot/setClusterFs/subscribeClusterFs/toggleClusterFs` 的既有再导出保留（源改指 `ClusterTreeHudStore`）。

---

## 3. 测试结果

命令形态（每个文件一轮，均经 Python `subprocess` 调 `node.exe`，`creationflags=0x08000000`，cwd = `d:/eureka_agent/cherry-studio-v1.9`）：

```
node node_modules/vitest/vitest.mjs run --project renderer-browser <test-file>
```

### 3.1 定向测试（任务要求）

| # | 测试文件 | rc | Test Files | Tests | 墙钟 |
|---|---|---|---|---|---|
| 1 | `R4CardJump.r4.test.tsx` | 0 | 1 passed | 31 passed | 9.3s |
| 2 | `R4Hud.r4.test.tsx` | 0 | 1 passed | 11 passed | 8.3s |
| 3 | `R5bChrome.r5b.test.tsx` | 0 | 1 passed | 4 passed | 8.1s |
| 4 | `ClusterTreeDetail.r5b.test.tsx` | 0 | 1 passed | 9 passed | 3.1s |
| 5 | `R4Integration.r4.test.tsx` | 0 | 1 passed | 6 passed | 9.5s |

### 3.2 追加回归（受拆分面直接影响，加测）

| # | 测试文件 | rc | Tests | 墙钟 |
|---|---|---|---|---|
| 6 | `R2TerminationAtomic.r2.test.tsx` | 0 | 18 passed | 8.5s |
| 7 | `ClusterTreeDragGuard.r5b2.test.tsx` | 0 | 6 passed | 7.9s |
| 8 | `R5bTerminationPortal.r5b.test.tsx` | 0 | 5 passed | 7.9s |
| 9 | `ClusterTreeReplay.r5b2.test.tsx` | 0 | 9 passed | 7.8s |
| 10 | `R4ArchiveGovernance.r4.test.tsx` | 0 | 16 passed | 8.1s |
| 11 | `R4CameraLayout.r4.test.tsx` | 0 | 8 passed | 8.2s |
| 12 | `ClusterTreeTurnMeta.r5b.test.tsx` | 0 | 8 passed | 7.2s |

合计：12 文件 / **131 tests passed** / 0 failed。单轮均 ≤ 10s（远低于 5min 上限）。

> 注：`R4CardJump` 与 `R4Hud` 在 `eslint --fix`（仅 import/export 排序）后已复跑通过；其余用例在该次排序前执行，排序不改变语义。

### 3.3 typecheck web

```
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false
```

- rc = **2**
- 唯一报错：
  ```
  src/renderer/src/pages/agents/components/__tests__/Module12Alias.r0.test.ts(1,73):
  error TS2307: Cannot find module '@eureka/cluster-tree' or its corresponding type declarations.
  ```
- 归因：**R0 既有 alias 缺口，非本次拆分引入**——`tsconfig.web.json` 的 `paths` 尚未登记 `@eureka/cluster-tree`（vite/vitest alias 已登记，vitest smoke 1/1 通过）。本次未改 `tsconfig.web.json`（属 B 基建写面，且任务限定只改集群树组件/测试）。
- 本次新增/修改的组件文件在 tsgo 下**无错误**（首轮暴露的 `toggleClusterFs` 未使用已修复）。

### 3.4 lint

```
node node_modules/eslint/bin/eslint.js --fix <14 个改动文件>
```

- rc = 0，0 errors / 4 warnings（均在 `ClusterTreeTrigger.tsx`，为既有 `no-restricted-syntax` 日志与 `react-hooks/exhaustive-deps` 警告，非本次引入）。
- `simple-import-sort` / `unused-imports` 已自动修正。

---

## 4. 未拆项 / 循环依赖登记

**无因循环依赖而保留的段落。** 具体落点说明：

| 项 | 处置 | 理由 |
|---|---|---|
| `ClusterTreeHeader`（legacy） | 落在 `ClusterTreeHudTopBar.tsx`，由 shell 再导出 | 顶栏域，且仍被 shell 导出面要求 |
| `StatusFilterGlobalStyle` + `ClusterTreeStatsRow` | 同留 `ClusterTreeHudBottomBar.tsx` | 二者同属底栏筛选语义，拆开会产生无收益跨文件往返 |
| `ClusterScene` / `CLUSTER_INSET_*` | 落 `ClusterTreeHudMeta.ts` | 顶/底栏与 Iso/Canvas 共用的纯常量/类型；放 store 会让纯类型消费者引入单例模块 |
| `VIRTUAL` 节点状态词 `CARD_STATE_LABELS` | 留 `NodeDetailCard.tsx` | 原文件即刻意就地留副本，避免 `ClusterTreeNode` ⇄ 卡片反向导入（AGENTS §4.8 TDZ） |
| `useBodyFullscreen` | 落 `ClusterTreeHudStore.ts` | 顶/底栏共享同一订阅 hook；非 shell 导出面 |

---

## 5. 风险与注意事项

1. **再导出壳的 tree-shaking / 引用路径**：内部消费已直连新文件，壳仅服务外部既有 import（含测试）。若后续 R1 迁移到模块12，壳可作为过渡删除点（需单独任务）。
2. **同名单例的唯一性**：`VM_INDEX`、fs、camera 均仍为单模块单例；拆分后仅模块路径变化，未产生第二份实例（`NodeActionPanel` 与 `ClusterTreeIso` 都从 `ClusterTreeCardModel` 取同一 `VM_INDEX`）。
3. **typecheck web 仍红**：唯一错误为既有 `@eureka/cluster-tree` tsconfig alias 缺口；建议 B 基建单点补 `paths` 后复跑，不应由 C/V/S 或本预拆顺手改。
4. **`ClusterTreeCanvas` 再导出面保留**：`clusterFsSnapshot/setClusterFs/subscribeClusterFs/toggleClusterFs` 仍从 Canvas 可取（源改指 store），避免既有测试/下游断裂；后续可另行收敛。
5. **未做行为变更**：未改 DOM 锚点 / 样式 / 文案 / 事件 / z-index / 单例通知语义；所有验证均为现有断言通过。

---

## 6. 下一步

1. 在 R1 迁移切片开始前，把本报告作为 Card/HUD 的 owner 冻结基线（R0_CONTRACT §6「Card/HUD 预拆（单 owner）」可勾选，但**该文件属模块12，本任务未改**）。
2. B 基建补 `tsconfig.web.json` 的 `@eureka/cluster-tree` paths，使 `typecheck:web` 恢复全绿（独立小任务）。
3. R1 起按 R0_CONTRACT §4 分域（D/H/S/C/V/U/M）推进迁移；Card/HUD 不再并行改，避免与本次壳/新文件冲突。
