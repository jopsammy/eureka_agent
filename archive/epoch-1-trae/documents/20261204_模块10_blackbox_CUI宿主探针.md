---
timestamp: "2026-12-04 20:08:00"
issue_id: "模块10-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/handlers.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/__tests__/cuiHandler.test.ts"
affected_modules: ["模块10_黑盒真相感知", "模块0_核适配层"]
---

# blackbox CUI 宿主探针（CUI-PRODUCER internal handler）落位

## 第一章：问题分析

- **问题现象**：`public/schema/blackbox/probes.registry.json` 1.4.0 新增了 `CUI-PRODUCER`（kind=internal，madoka 子部分），但 cherry 主进程 internal handler 组装点未实现对应 handler。探针被编排层调度时 `createInternalExecutor` 找不到 handler → 恒落 `probe_self_failure`（UNKNOWN），黑盒面板无法反映崔判官 CUI checkpoint producer 的真实存活/状态。`HSG-HEALTH` 为 http 探针（http 执行器已通用），无需宿主代码。
- **影响范围**：模块10 黑盒链面「CUI PRODUCER」（chainSegment=null，非生命链成员，仅状态面）；不影响关键路径。生产/debug 观测能力缺口。
- **根因分析**：producer（`模块0_核适配层/u0_cui_producer.py::_write_status`）与 start_dev watchdog 原子写 `<dataDir>/f1_status.json`（含 producer.status_payload + watchdog 字段），但 cherry 侧无只读消费该文件的 handler。

## 第二章：修复方案

- **方案描述**：在 `handlers.ts` 新增 `makeCuiHandler(deps)`（全依赖注入，保持与生产/harness 同码）；在 `index.ts` 的 `createInternalExecutor` 组装点加 `'CUI-PRODUCER'`，并派生 dataDir（`EUREKA_CUI_DATA_DIR` 优先，否则按 aux 同款规则：packaged → `<userData>/eureka/cui`；dev → `<projectRoot>/test_reports/instances/<tag>/cui`，tag = `EUREKA_RUNTIME_TAG` || `EUREKA_INSTANCE_TAG` || `dev-default`）。
- **判读口径（fail-closed，绝不以「在位」冒充「未知」）**：文件缺席（stat/read ENOENT）→ `field_missing(cui_status_absent)`；解析失败/非对象 → `field_missing(cui_status_unparsable)`；mtime 过期（`ageMs > staleMs`，默认 120000ms）→ `field_missing(cui_status_stale)`（UNKNOWN，不判 FAILED）；正常 → `ok` + `status`（`status ?? state ?? null`）+ `ageMs` + `watchdog` + `restartCount`（`restart_count`）；stat/read 其它异常 → `probe_self_failure`。不伪造 ACTIVE。
- **替代方案**：直接在 index 内联实现（否决：违反 handlers.ts「零服务单例 import、注入可测」惯例）；读 producer 进程 PID（否决：跨实例 PID 不可靠，且 registry 语义为文件状态探针）。
- **风险评估**：只读、不创建目录、不触碰 producer；handler 抛错由 `createInternalExecutor` 兜底。低风险。

## 第三章：实现步骤

- [x] `handlers.ts`：新增 `CuiHandlerDeps` + `makeCuiHandler`（`node:path.join` 拼 `f1_status.json`；`isEnoent` 区分 ENOENT 与其它异常）。
- [x] `index.ts`：`node:fs` 引入 `statSync`；引入 `getProjectRoot`（`../../apiServer/portSpectrum`）；新增 `resolveCuiDataDir()`；`makeCuiHandler` 接入 internal handlers（`readFileSync(p,'utf8')` / `statSync(p).mtimeMs` / `Date.now()`）。
- [x] 新增 `__tests__/cuiHandler.test.ts`（7 例，红先证）。

## 第四章：预期效果

- **验证方式**：
  - RED：临时 stub（忽略 deps、恒 ok）→ 7/7 `AssertionError`（真实断言失败，非收集期错误）。
  - GREEN：真实实现后 `node node_modules/vitest/vitest.mjs run --project main src/main/services/blackbox/__tests__/cuiHandler.test.ts`（cwd=cherry-studio-v1.9，经 Python subprocess 调 node）→ 7/7 passed，RC 0。
  - 覆盖：absent（stat ENOENT / read ENOENT）、unparsable、stale、fresh（status/ageMs/watchdog/restartCount 透传）、status→state 回退与缺省 null、非 ENOENT 异常→probe_self_failure。
  - typecheck（`tsgo --noEmit -p tsconfig.node.json`）：本批三文件零新增错误；仓库存在一处**既有**未触及文件 `idepanel/traceAggregator.ts(308)` 的 TS2322（与本变更无关，属既有残差）。
- **残留 / 未闭合**：packaged 形态的 dataDir 派生按 aux 规则实现但未做打包实机验证（F44-E packaging defer 范围内）；`f1_status.json` 的 `status` 字段实际由 producer payload 提供 `arm/strategy_active/disabled` 等，本 handler 按契约以 `status ?? state` 投影（当前 payload 无该键时为 null，如实不伪造）。不宣称整体闭合。
- **回滚方案**：文件级移除 `makeCuiHandler` 与 `'CUI-PRODUCER'` 组装行；contract/registry 不动。工作区非 git，按文件级人工回滚。
