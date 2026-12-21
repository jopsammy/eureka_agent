# R8 P 绿侧（GREEN）——含 P0 事故后状态

> **重要**：本文件前半为 P 修复的原始绿侧（事故前）；后半为 2026-10-26 源删除事故后的恢复状态。
> 事故详情：`test_reports/f27/r8/p/INCIDENT.md`。

## A. P 修复原始绿侧（事故前）

```text
# module12（jsdom）
node node_modules/vitest/vitest.mjs run
=> Test Files 10 passed (10); Tests 117 passed (117)

# renderer-browser（Chromium headless）
3 files => 45 passed
```

## B. 事故后恢复状态（当前可验证）

```text
# module12（jsdom）——恢复的 4 个测试文件
node node_modules/vitest/vitest.mjs run
=> Test Files 4 passed (4); Tests 69 passed (69)
   - reportSourceModel.r8e3.test.ts (8)
   - clusterTree.test.ts (35，从 cherry 等价测试恢复)
   - clusterIso.test.ts (3，从 cherry 等价测试恢复)
   - R3GovernanceGroup.r3.test.ts (23，从 cherry 等价测试恢复)

# renderer-browser（Chromium headless）
3 files => 46 passed (46)
   - ClusterTreeDetail.r5b (13)
   - ClusterTreeTrigger (22)
   - NodeDetailReportSource.r7 (11)

# typecheck
module12 tsc --noEmit => RC 0
cherry tsgo -p tsconfig.web.json => RC 0
```

**丢失**：`workTime` / `turnTimeline` / `cardModel` / `cubeOrbit` / `hudMeta` / `domainParity` 6 个测试文件（48 tests）不可恢复；`src/domain/*` 目前 re-export `dist/index.js`，域实现未恢复为真实源。**不得宣称 117 tests 全绿。**

## C. 红→绿对照（P 判据，事故前原始结果）

| 判据 | RED | GREEN |
|---|---|---|
| 末条空 assistant 不抹掉更早汇报 | `1 failed` | `13 passed` |
| 终止回执/状态戳不冒充 block | `3 failed` | `22 passed` |
| 任务/汇报来源分区独立 | `1 failed` | `10 passed` |
| 真实生产回执形态 | `8 failed` | `21 passed` |
