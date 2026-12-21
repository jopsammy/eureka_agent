---
timestamp: "2026-12-04 20:41:00"
issue_id: "模块10-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/__tests__/export.e57.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/__tests__/runtime.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/__tests__/export.test.ts"
affected_modules: ["模块10"]
---

# cherry blackbox 测试收口（probes 1.4.0 / snapshot 1.10.0 契约升级连带）

## 第一章：问题分析

### 问题现象

契约升级后（probes.registry.json `1.4.0`：13 条探针，新增 `HSG-HEALTH` http tier3、
`CUI-PRODUCER` internal tier3；snapshot schema `1.10.0`），cherry blackbox 套件 3 个测试文件失败：

- `export.e57.test.ts`：`expected '1.10.0' to be '1.9.0'`（L136；fixture L166 亦为旧值）。
- `runtime.test.ts`：`expected 10 to be 20`（10 拍 http）、`expected 4 to be 3`（open=true internal）。
- `export.test.ts`：`expected '# blackbox bringup log…' to contain 'status=complete'`。

### 影响范围

`cherry-studio-v1.9` 主进程 blackbox 服务测试（`--project main`）。不影响产品运行时行为。

### 根因分析

1. **export.e57**：测试断言与 fixture 硬编码旧 snapshot schemaVersion `1.9.0`；实现输出已升 `1.10.0`（dist `buildSnapshot` 写 `schemaVersion: "1.10.0"`）。
2. **runtime.test**：
   - tier3 新增 2 条探针：`HSG-HEALTH`（http）→ tier3 http 5→6；`CUI-PRODUCER`（internal）→ tier3 internal 0→1。open=true 用例 internal 期望仍为 3，实际 4。
   - **额外发现（fixture 缺口，非断言放宽）**：`makeFixture.runtimeParams` 只解析 `runtime.bridgeActualBase`，未解析 `runtime.kernelActualBase`。故 `KRL-HEALTH`（tier2 http）落 `not_instrumented→UNKNOWN`、**不执行 http executor**，导致 tier2 http 实为 1/拍（非文档所称 N1/KRL=2），10 拍用例期望 20 与实测 10 冲突。生产 `bridgeRuntimeParams` 双注入桥/核 base，fixture 缺核 base 属测试替身不完整。
3. **export.test**：`buildBringupLog` 以「五成员均获非 UNKNOWN 就绪判定」判 `status=complete`。同一根因——`makeBridgeDeadHost.runtimeParams` 未解析核 base → `KRL` 落 `UNKNOWN` → `allReady=false` → `status=incomplete`。该用例断言注释「五成员均获非 UNKNOWN 判定」与判据①`// 桥接死：BRG/KRL 诚实 FAILED` 均表明**本意是 KRL 也获判定（FAILED）**，故为 fixture 缺口，非 export 源 bug。

## 第二章：修复方案

- **不为绿改弱/删断言**：保留强度，优先补齐 fixture 缺口使其符合文档本意与生产装配。
- export.e57：schemaVersion 断言 / fixture 旧值 `1.9.0` → `1.10.0`。
- runtime.test / export.test：fixture `runtimeParams` 增加 `runtime.kernelActualBase`（对齐生产双注入），使 KRL-HEALTH 真实执行。
- runtime.test：按 tier 逐条统计更新 tier3 期望（http 5→6、internal 0→1），并在注释注明「probes 1.4.0 新增 HSG/CUI tier3」。注释/用例标题同步。

### 替代方案与否决理由

- 直接把 runtime 10 拍 http 断言 20→10、export `status=complete`→`incomplete`：会顺应 fixture 缺口、降低覆盖（KRL 不再被探测），且与文件既有注释/判据本意相悖——否决。
- 改 export 源：`buildBringupLog` 逻辑正确（complete iff 全成员获就绪判定），无需改动——否决。

### 风险评估

仅改测试替身与期望值，不动实现、不动 public/、不动模块10 src/start_dev。低风险。

## 第三章：实现步骤

- [x] `export.e57.test.ts:136` schemaVersion `1.9.0` → `1.10.0`；`:166` fixture 同改。
- [x] `runtime.test.ts:14-15` 头注释补 tier3 探针清单（+HSG/CUI，probes 1.4.0）。
- [x] `runtime.test.ts:53-59` fixture `runtimeParams` 增 `runtime.kernelActualBase`。
- [x] `runtime.test.ts` open=true 用例：标题改 6 http+1 tcp+1 internal；http `2+5`→`2+6`；internal `3`→`3+1`；注释注明 1.4.0 新增。
- [x] `runtime.test.ts` open=false 增量用例：internal `3+4*3`→`4+4*3`（基线含面板 CUI 1）；http 仍 `httpAt+4*2`（链层 2/拍）。
- [x] `export.test.ts:51-59` `makeBridgeDeadHost.runtimeParams` 增 `runtime.kernelActualBase`。

## 第四章：预期效果

### 验证方式

```
python -c "subprocess.run([node,'node_modules/vitest/vitest.mjs','run','--project','main','src/main/services/blackbox'], cwd='cherry-studio-v1.9')"
```

实测：**Test Files 16 passed (16)**；**Tests 130 passed (130)**；RC=0。

### export.test 甄别结论

`status=complete` 断言**正确**（非陈旧断言、非 export 源 bug）：`buildBringupLog` 语义正确，
失败根因是 fixture 未注入核 base 导致 KRL 无法判定。修 fixture 后 KRL 获 `FAILED` 判定，
`allReady=true` → `status=complete`，与判据①注释「BRG/KRL 诚实 FAILED」一致。

### 回滚方案

还原上述 3 个测试文件即可（无实现/契约改动）。

## 残余

- 未宣称整体闭合；仅本叶范围（3 测试文件）收口到 0 failed。
- fixture 现显式解析核 base（23336）；若未来真实装配改用不同 source 名，需同步。
