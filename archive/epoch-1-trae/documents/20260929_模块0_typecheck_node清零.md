---
timestamp: "2026-09-29 12:20:00"
issue_id: "模块0-20260929-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/tsconfig.node.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/ipc.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/gateState.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.governance.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.timing.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.delegationBackfill.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/sessionBaseline.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelIpc.test.ts"
affected_modules: ["模块0"]
---

# 20260929_模块0_typecheck_node清零（T9-M / OB-24）

## 第一章：问题分析

- **问题现象**：ledger/20 OB-24 登记 `pnpm typecheck:node` 长期 **47 errors / exit=2**
  （G.4 时点 probe 全量原文 = `evidence/T9G/g4_typecheck_node_probe.txt`）。各批回归
  走「零新增」相对口径，绝对清零从未纳入批次闭合判据 → 长期红未被看管。GN-004
  `ledger/39` 对未闭合项⑮裁定倾向 = 立项清零（循 OB-22 处置先例 25→0）。
- **影响范围**：typecheck:node 闸门长期红——main 侧 18 文件（8 测试 + 5 产品
  idepanel/watcher 文件 + 5 零编辑的 idepanel 测试文件）类型欠债不可见；产品构建
  与 typecheck:web 不受影响（tsconfig.web.json 独立）。
- **根因分析**（逐项定性台账 = `evidence/T9M/m1_triage_ledger.md`，47 条全覆盖）：
  1. **类型环境差异 15 条**：`@watcher-host` ×14（TS2307）——运行时 alias 在
     electron.vite.config.ts:39 一直健康（vitest/构建均过），tsconfig.node.json 类型
     映射缺失（`@ide-panel` 模块8 先例同构欠账）；`@types/agent` TS2307 ×1 同理。
  2. **真实静态缺陷 32 条**：测试器械类型欠账（mock 无参签名空 tuple TS2493、
     unknown 直传 TS2345、MockInstance 兜底重载 TS2322 及其 TS2339 连带、死绑定/
     死导入/死变量 TS6133、null 断言转换 TS2352、测试名内嵌未转义引号把 it() 首参
     切成除法表达式 TS2362/2363/2769、`@types/` 前缀说明符形态性触发 TS6137）；
     产品码类型面欠账（gateState 本地窄化漏 error.code 分流形状 TS2339 ×2、
     traceAggregator deps 交叉类型未收窄可选键 TS2722/TS2532 ×6、ipc.ts 死命名导入
     TS6133 ×1）。
  3. 47 条多为历史存量（OB-24 登记「非 T9 各批新引入」），本批零新增。

## 第二章：修复方案

- **方案描述**：逐项最小修复，全部纯类型面/测试面/配置映射面，**零运行时行为变更**：
  1. tsconfig.node.json paths 增补一条 `"@watcher-host": ["../modules/模块9_IDE监视宿主/dist/index.d.ts"]`
     （任务纪律授权的最小增补；与运行时 vite alias 同目标；tsconfig.web.json 不触碰）。
  2. SessionService.test.ts import 改 main 侧先例相对路径
     （`../../../../../renderer/src/types/agent`，apiServer/services/models.ts:3 同构）
     ——`@types/` 前缀说明符形态性触发 TS6137，paths 映射救不了（§四实验）。
  3. mock 形参补全（`_where/_cond/_fields: unknown` 下划线豁免 + 必选形参恢复 1 元
     tuple）、`String()` 包裹 JSON.parse 实参、`MockInstance<typeof fetch>` 具体签名、
     `as unknown as` 双重断言、死绑定/死导入/死变量删除、测试名引号转义。
  4. 产品码：gateState 本地 ChildStatusResult 补 `error?: { code?: string }`（契约源
     GovernanceChildStatusResult 早含该字段，OV-1 补修 2026-09-14 起即按 error.code
     分流——纯类型欠账）；traceAggregator deps 改 `Required<TraceAggregatorDeps>`
     （构造器恒垫默认值的既有不变式，类型面未表达）；ipc.ts 改 bare import 副作用
     保留（SessionService.ts:968 模块级单例实例化的加载路径不撤，OB-22 #1 同款）。
- **替代方案**：① 放宽 tsconfig（noUnusedLocals off 等）——否决：放宽闸门违反判据
  落位纪律（OB-22 同款否决理由）；② `@ts-expect-error`/`@ts-nocheck` 压制——否决：
  掩盖真实缺陷；③ @types/agent 保留说明符仅加映射——已实验证伪（TS6137 形态性
  触发，两种映射形态均不消）。
- **风险评估**：唯三触碰产品文件全部纯类型面（gateState 类型字面量 / traceAggregator
  类型标注 / ipc.ts bare import 保副作用）；tsconfig 增补仅 typecheck 解析面，运行时
  构建路径零变更；测试文件修复全部为断言/器械类型面。回归以 vitest main 全量
  （基线 1376p/8s/0f）+ typecheck:web 维持性复验兜底。

## 第三章：实现步骤

- [x] 1. 红基线：runner 脚本落盘（规避 Out-File 吞行形态）三通道
       tsgo-full/tsc-full/pnpm-script 各 **47 errors/exit=2**，与 probe 原文逐条一致
       → `test_reports/f13_t9m_node_red.txt`
- [x] 2. 逐项定性：47 条逐条判定（真实缺陷 32 修 / 环境差异 15 论证登记+授权增补处置）
       → `evidence/T9M/m1_triage_ledger.md`
- [x] 3. 批1：tsconfig.node.json 增补 @watcher-host（-15：14 条 TS2307 消 + 1 条
       @types/agent TS2307 消；模块9 类型件兼容零新显露）
- [x] 4. 批2：六测试文件修复（SessionService 10 / governance 4 / timing 2 /
       delegation 1 / sessionBaseline 4 / idePanelIpc 1）
- [x] 5. 批3：三产品文件类型面（gateState 2 / traceAggregator 6 / ipc 1）
- [x] 6. 尾差清理：timing :1518 F3 用例 mod 死绑定（带锚定修复，:795 F-L 误中回滚
       见 §四教训）+ SessionService 新形参 `fields`→`_fields`
- [x] 7. 绿验证：三通道 tsgo/tsc/pnpm typecheck:node 全量 **exit=0 / 0 errors**
       → `test_reports/f13_t9m_node_green.txt`
- [x] 8. 回归：vitest main 全量 **1376p/8s/0f 逐字=基线**（117 文件全绿）
       → `test_reports/f13_t9m_reg_main.txt`；typecheck:web 维持 exit=0

## 第四章：预期效果

- **验证方式**：`pnpm run typecheck:node` exit=0 且 tsc/tsgo `--incremental false`
  全量双实现互证 0 errors；`pnpm run typecheck:web` 维持 exit=0；vitest main 全量
  对基线 1376p/8s/0f 零劣化。
- **回滚方案**：本档 related_files 10 文件清单即回滚面（cherry 仓 git 工作区可逐文件
  还原；tsconfig.node.json 单条 paths 增补独立可撤）。

## 第五章：最终结果

- **已闭合**。typecheck:node 绝对计数 **47 → 0**（三通道 tsgo-full exit=0 /
  tsc-full exit=0 / pnpm-script exit=0，`test_reports/f13_t9m_node_green.txt`）；
  typecheck:web 维持 0 error；vitest main 全量 **1376 passed | 8 skipped | 0 failed**
  （Test Files 117/117）与基线逐字一致零劣化。
- 逐项定性：**修 32 条**（真实静态缺陷：独立编辑 24 处/10 文件 + 连带消解 3 条 +
  说明符改写消解 1 条 + 随主缺陷消解 4 条口径见台账）/**登记（环境差异→授权增补
  处置）15 条**——全部消解，无「接受现状」残留项；明细与逐条锚点 =
  `evidence/T9M/m1_triage_ledger.md`。
- 产品码运行时行为零变更（三产品文件均为纯类型面/bare import 副作用保留形态）；
  无需停手回报事项。
- 经验教训：① 同文件同文本多匹配点的 SearchReplace 必须带唯一上下文锚并编辑后
  重读核验（timing :795 F-L 误中即回滚实例）；② `@types/` 前缀说明符在 tsc/tsgo
  形态性触发 TS6137，一律改实体路径 import；③ typecheck 证据持续执行 runner 落盘
  纪律（OB-22 Out-File 假基线教训的长效落实）。
- 移交主线程：ledger/20 OB-24 行回填（登记待裁决 → 已清零）；GN-004 交付前审查
  对本批产出（变更档 + m1_triage_ledger + test_reports/f13_t9m_* 五件）执行复核。
