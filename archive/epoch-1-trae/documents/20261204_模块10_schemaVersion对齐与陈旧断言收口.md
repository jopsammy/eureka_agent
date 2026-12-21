---
timestamp: "2026-12-04 20:30:00"
issue_id: "模块10-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/shared/lexicon.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/types.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/orchestrator.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/e35errsem.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/e50.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/e57.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/collector.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/eventFlow.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/m13Cancelled.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/shared/__tests__/lexicon.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/ui/__tests__/blackboxHostPromptSubmitWiring.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/ui/__tests__/blackboxHostIdeActivityWiring.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/ui/__tests__/panelModel.test.ts"
affected_modules: ["模块10"]
---

# 模块10 schemaVersion 对齐与陈旧测试断言收口

## 第一章：问题分析

- **问题现象**：契约已升级（`probes.registry.json` 1.4.0 / probes 13、`snapshot.schema.json` 1.10.0），但 module10 全量测试 6 个文件 8 条用例失败；同时运行时 `SnapshotMeta.schemaVersion` 仍产出 `'1.9.0'`，与 schema const `'1.10.0'` 不一致。
- **影响范围**：模块10 `src/collector`（orchestrator 产出 / types 投影）、`src/shared`（探针动作短语词本）、以及断言版本与探针数的测试。
- **根因分析**：
  1. 陈旧断言：`REGISTRY_VERSION`/探针数/schema `const` 仍钉旧值；
  2. 运行时版本漂移：`orchestrator.ts` 与 `types.ts` 未随契约同步到 1.10.0；
  3. 词本缺口：`PROBE_ACTION_PHRASE` 未补 1.4.0 新增 `HSG-HEALTH`/`CUI-PRODUCER`，逐项覆盖双射红；
  4. 接线形态演进：`blackboxHost.ts`（cherry）已改动态 `import('@ide-panel')`，静态 import 断言过时。

## 第二章：修复方案

- **方案描述**：
  - 测试陈旧断言同步到当前契约（版本 1.10.0 / 探针 13），探针数用硬字面量（非恒真）；
  - 运行时产出与类型投影统一到 `'1.10.0'`（orchestrator / types），并同步所有断言运行时产出及 fixture 的测试；
  - `lexicon.ts` 补两条非链探针短语（不改既有 11 条）；
  - `blackboxHostIdeActivityWiring` 断言改为动态 import + `getIdeActivityProbe()?.snapshot() ?? null` 形态，保留「模块8 依赖 + readIdeActivity 上报」原意。
- **替代方案**：弱化双射（如过滤新探针）→ 否决（放水，削弱测试意图）。
- **风险评估**：仅版本号与词本数据变更，不改判定逻辑；`types.ts` 字面量升级会连带 fixture 类型，已同步修改两处 fixture。

## 第三章：实现步骤

- [x] `src/shared/lexicon.ts:115-116` 补 `HSG-HEALTH` / `CUI-PRODUCER` 两条短语。
- [x] `src/collector/types.ts:22` 与 `src/collector/orchestrator.ts:1405` `schemaVersion` → `'1.10.0'`。
- [x] 同步测试：`collector.test.ts:369/677`、`eventFlow.test.ts:408`（+401 标题）、`e50.test.ts:260`（+257 标题）、`e57.test.ts:112-115`（标题/产出）、`m13Cancelled.test.ts:59`、`panelModel.test.ts:59`、`blackboxHostPromptSubmitWiring.test.ts:80`。
- [x] `e35errsem.test.ts:74/78` 版本 1.4.0、探针数 13；`lexicon.test.ts:87` 探针数 13。
- [x] `blackboxHostIdeActivityWiring.test.ts:36/43` 更新为动态 import 形态。
- [x] `python launcher.py pnpm build` 重建 dist。

## 第四章：预期效果

- **验证方式**：module10 全量 `vitest run` 0 failed；`pnpm build` 成功产出 dist。
- **回滚方案**：恢复上述文件的版本号/短语与测试断言为改前值。

## 最终结果

- module10 全量测试：**37 files passed (37) / 433 tests passed (433)，0 failed**。
- `pnpm build` 成功：`dist/index.js` 253,068 B / `index.cjs` 171,190 B / `index.d.ts` 838 B（mtime 2026-12-04 20:30:06，dist 文件合计 425,096 B）。
- 残余：无测试失败；本次不宣称整体工程闭合。
