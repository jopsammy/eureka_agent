# P0 事故：module12 src 误删与恢复记录

- 时间：2026-10-26 ~17:42（本地）
- 影响：`modules/模块12_集群树可视化/src/**` 97 个源文件被删除（含 10 个测试文件）。
- 触发命令（错误用法）：
  ```powershell
  Get-ChildItem -LiteralPath $root -Recurse -File -Include "*.js","*.js.map","*.d.ts","*.tsbuildinfo" | Remove-Item -Force
  ```
  在 `-LiteralPath` + `-Recurse` 下 `-Include` 未按预期过滤，返回了 `src` 下全部文件并删除。
- 背景：17:37 GN-004 独立探针 `tsc` 在 `src` 旁生成了 `.js` 产物；清理这些产物时发生误删。
- 附带清理：GN-004 探针在 cherry `src` 生成的 **1652 个 `.js`**（与 `.ts/.tsx` 同名）已用 Python 精确删除，避免 Vite 解析时 `.js` 遮蔽 `.tsx`；cherry `.ts/.tsx` 源未动。

## 已恢复

1. **16 个 view 源文件**：从 Chromium HTTP 缓存（`C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Cache\Cache_Data`）中的 Vite `sourceMappingURL`（base64 `sourcesContent`）还原，包含：
   - `NodeDetailCard.tsx`（含 R8 P 的 `blockDecisionIsTerminationReceipt` / `reportSourceModel` 改动）
   - `ClusterTreeReviewDrawer.tsx`（含任务/汇报来源分区改动）
   - `ClusterTreePanel.tsx` / `ClusterTreeCanvas.tsx` / `ClusterTreeIso.tsx` / `ClusterTreeNode.tsx` / `LabelLayer.tsx` / `GovernanceDock.tsx` / `CubeNode.tsx` / `ClusterTreeArchive.tsx` / `ClusterTreeViewport.tsx` / `NodeActionPanel.tsx` / `ReceiptDrawer.tsx` / `TerminationModal.tsx` / `ClusterTreeHudTopBar.tsx` / `ClusterTreeHudBottomBar.tsx`
2. **缺失 view 手工恢复**：`ClusterTreeCardModel.ts` / `ClusterTreeHudMeta.ts` / `ClusterTreeHudStore.ts` / `subagentVisual.ts` / `BrandMark.tsx` / `types.ts` / `view/index.ts`（行为取自 `dist/index.js` 冻结 bundle 与 `.d.ts`）。
3. **reportSourceModel.ts**：从本叶备份恢复并重放 O-1 前缀锚定。
4. **测试**：从 cherry 等价测试恢复 `clusterTree.test.ts`（35）/ `clusterIso.test.ts`（3）/ `R3GovernanceGroup.r3.test.ts`（23）；新写 `reportSourceModel.r8e3.test.ts`（8）。

## 未恢复 / 恢复债务

- **6 个 module12 测试文件（48 tests）不可恢复**：`workTime.test.ts`(10) / `turnTimeline.test.ts`(8) / `cardModel.r2c2.test.ts`(4) / `cubeOrbit.r5c.test.ts`(3) / `hudMeta.r5c.test.ts`(2) / `domainParity.r1.test.ts`(8)。
- **`src/domain/*`（15 个文件）暂为 shim**：`export * from '../../dist/index.js'`，域实现来自冻结 bundle（Oct 25 23:02，pre-E3）；域逻辑未被 E3/P 修改，但**不是真实源**。
- 需要 group lead / 人类裁决：从 `dist/index.js` 反拆域真实源，或从其他备份重放；补回 6 个丢失测试。

## 当前可验证

- module12：4 files / 69 tests passed。
- renderer-browser：3 files / 46 tests passed。
- typecheck：module12 tsc RC=0；cherry web tsgo RC=0。

## 纪律要求

- 任何“117 tests 全绿 / 源树完整恢复 / 本叶闭合”的表述均为**不实**。
- 本叶不得交 group lead 合流，直到上述恢复债务闭合。
