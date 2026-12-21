# G2-U · 宿主 usage 检测修复 + 单测（R9 W1-β / G2-FIX 子叶）

- 日期：2026-10-27
- 范围：cherry 渲染层宿主 hook（读取真实 usage 证据）+ 模块12 view 纯函数（origin 显式 unassigned）+ 单测扩展
- 结论：**双跑制通过**（RED 7 失败 → GREEN 15/15；模块12 回归 8/8）。**不宣称 R9 / W1-β 闭合**。

---

## 一、改动文件（绝对路径 + SHA256）

| # | 文件 | SHA256 |
|---|------|--------|
| 1 | `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\useClusterUsageInstances.ts` | `C45A275683A69F9E4FDB4A07FBE43FE2C84270D1751EAAEFE200F8D35407855B` |
| 2 | `D:\eureka_agent\modules\模块12_集群树可视化\src\view\usageInstances.ts` | `3D5E255A0C51BB2F219861DAA7E295F8EA9A33CA07B74C258DD215B29462CAD1` |
| 3 | `D:\eureka_agent\modules\模块12_集群树可视化\src\view\index.ts` | `310A7190658EC28812671127629B6898E398F432E212276E6ACA203B95F2563F` |
| 4 | `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\__tests__\ClusterUsageInstances.r9.test.ts` | `3272EA5EA9C98DE742EF0D269BA94D0952A191B6C3E8380DE01F8A96D6166355` |

改前基线（见证用）：hook = `3763689B3544C14427C1249093890132E80416DA0EE2D8BA63A1BD8A4D513C53`、module12 view = `24B5D14AE8A582D0C46FCDD370D63D75087BE98AE60C918146F257D3CB84250C`、测试 = `3B719F3935D4F1C14F6700644AF58EF7433221F44044636EFFFAAB3779D33493`。

未触碰：`ClusterTreeTrigger.tsx`、module12 view 渲染组件、`modules/模块12_集群树可视化/src/domain/**`、`public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。未 build module12（cherry vitest 经 alias 直指 module12 `src/index.ts`）。

---

## 二、根因（沿用已确证结论，未重复调查）

真实 renderer 的 `ToolMessageBlock` **从不写顶层 `arguments`**：`services/messageStreaming/callbacks/toolCallbacks.ts` 只把工具参数写进 `metadata.rawMcpToolResponse.arguments`（L42 / L51 / L74 / L96 / L140-147，`createToolBlock` 调用不传 `arguments`）。旧 `argumentOf()` 只读 `block.arguments ?? block.input` ⇒ 恒 `null` ⇒ `collectTaskUsages` 永空 ⇒ `[data-r9-usage-total]=0`、无 usage row（L-LIVE 两次真实 `task_id` resume 成功但不产行）。

---

## 三、契约增量（仅 add-only，未改其他导出面）

1. `HostUsagePlan.unassignedUsageChildIds: string[]`（hook 侧契约冻结文本见源码注释）。
2. `UsagePlanInput.originFallback?: UsageOriginFallback | null`，`UsageOriginFallback = 'earliest-observed' | 'unassigned'`，默认 `'earliest-observed'`（旧行为/旧测试不变）；module12 `view/index.ts` 仅追加该 type 到既有 `export type { … }` 列表。
3. `planHostUsage` 其余字段语义不变；`TaskUsageRow` / `parseTaskIdArgument` 签名不变。

---

## 四、实现要点与位置

| 点 | 位置 |
|---|---|
| 参数读取顺序（顶层 `arguments` → 顶层 `input` → `metadata.rawMcpToolResponse.arguments`，字符串先 `JSON.parse`，失败 null） | `useClusterUsageInstances.ts:81`（`rawArgumentOf`）/ `:91`（`argumentOf`） |
| task 块识别（`toolName.toLowerCase()==='task'` 或 `metadata.rawMcpToolResponse.tool.name.toLowerCase()==='task'`） | `useClusterUsageInstances.ts:105`（`metadataToolName`）/ `:111`（`isTaskToolBlock`） |
| `atMs` 仍取 `block.createdAt`（缺失 null，不伪造） | `useClusterUsageInstances.ts:166`（未改） |
| host 以 `originFallback:'unassigned'` 调用纯函数 | `useClusterUsageInstances.ts:229` |
| `unassignedUsageChildIds` 计算 | `useClusterUsageInstances.ts:234-244`（返回 `:263`）；`EMPTY_USAGE_PLAN` 补 `:198`；契约字段 `:181` |
| `originFallback` 类型/字段 | `usageInstances.ts:63` / `:72` |
| 归一化 + `originTurnIdOf` 的 `'unassigned'` 分支 | `usageInstances.ts:197-198` / `:261-278` |
| 反应式 | 保持 `useSyncExternalStore` 订阅 messages + messageBlocks（`:267-306`，无新状态源）；块更新产生新 slice ⇒ `useMemo` 重算 |

### `unassignedUsageChildIds` 精确语义

> `input.children` 中**有 usage 行**（`collectTaskUsages` 命中该 `childSessionId`）**且** `plan.instances` 中**不存在** `instanceId === childSessionId` 的 origin 实例的 `childSessionId` 集合；**去重 + 升序稳定排序**。空 ⇔ 所有有 usage 证据的 child 都拿到了可解析创建 origin。

即：创建 origin 不可解析时，host **显式登记**该 child 为 unassigned，**绝不**用「最早观测 usage 回合」或当前回合冒充 origin（origin 实例因此不产出，`reuse:` 实例也不产出）。

---

## 五、逐用例覆盖（`ClusterUsageInstances.r9.test.ts`）

既有 8 个用例全部保留、未弱化（`parseTaskIdArgument` 2 / `collectTaskUsages` 2 / `planHostUsage` 4）。

新增 `R9 G2-U` describe 7 例：

| 用例 | 覆盖 | 反事实断言 |
|---|---|---|
| a | 块无顶层 `arguments`、仅 `metadata.rawMcpToolResponse.arguments={task_id}` ⇒ 被识别（`toolName` 缺失、仅 `metadata.tool.name='task'` 也命中） | `mustThrow(rows.length===0)` |
| b | late fill 两跑：metadata 参数 `{}` ⇒ usage 0（0 行 / `usageCount` 合计 0）；同序列改已填充 ⇒ usage 1；强调「块更新后重算」 | 双侧 `mustThrow`（before≠1、after≠0）+ `not.toBe` |
| c | metadata 内 object / JSON 字符串双形态都收（`{task_id}` 与 `{"taskId"}` JSON 串） | `mustThrow(rows.length===1)` |
| d | 同回合 2 个 task 块 ⇒ **1 个复用实例**、`usageCount=2`、`currentReuseSessionIds` 仍 1（总实例 = origin + 1） | `mustThrow(len===2)`、`mustThrow(usageCount===1)` |
| e | 旧 `created_at` 复用：origin 实例 `usageOriginInputId='u1'`、`annotation.instanceId='reuse:u2:<child>'`；工时只允许 null 或 usage 区间，**不得**等于 `u2.start - child.createdAt`（290000） | `mustThrow(workTimeMs===290000)` |
| f | `children.createdAtMs` 早于最早边界 ⇒ `unassignedUsageChildIds=[child]`、`usageInstanceCount=0`、`instances` 空、无 `reuse:`、`annotations={}` | `mustThrow(instances===1)`、`mustThrow(unassigned===[])` |
| g | `unassignedUsageChildIds` 为空数组时既有语义（复用注记/origin 回合/currentReuseSessionIds）不变 | `mustThrow(unassigned===[child])` |

「判据非恒真」：每个用例均内置 `mustThrow`（捕获 `AssertionError`），b 另设 `not.toBe` 两跑差异化断言。

---

## 六、RED / GREEN 与命令

命令（本机 Node 经 Python 包装）：
```
python D:\eureka_agent\run_pnpm.py exec vitest run --project renderer-browser \
  src/renderer/src/pages/agents/components/__tests__/ClusterUsageInstances.r9.test.ts --reporter=default
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run \
  src/__tests__/usageInstances.r9.test.ts --reporter=default
```

| 阶段 | rc | 文件级 | 日志 |
|---|---|---|---|
| RED（只加测试、实现未改） | 1 | 7 failed / 8 passed（15） | `C:\Users\jopsa\AppData\Local\Temp\opencode\g2u_red.log` |
| RED 复证（最终测试集；两处修复临时关闭后还原，见下） | 1 | 7 failed / 8 passed（15） | `C:\Users\jopsa\AppData\Local\Temp\opencode\g2u_red_final.log` |
| GREEN | 0 | 1 file passed / 15 passed（15），6.9s | `C:\Users\jopsa\AppData\Local\Temp\opencode\g2u_green.log` |
| module12 回归 | 0 | 1 file passed / 8 passed（8），1.3s | `C:\Users\jopsa\AppData\Local\Temp\opencode\g2u_module12.log` |
| module12 `tsc --noEmit` | 0 | — | `…\g2u_module12_tsc.log` |

RED 失败原文（摘）：

- `f. 创建 origin 不可解析 ⇒ 显式 unassigned，不产实例（绝不冒充当前回合）`
  `AssertionError: expected undefined to deeply equal [ 'ses_child_r9_1' ]`（`…:312`，首轮 RED）
- `g. unassignedUsageChildIds 空数组 ⇒ 既有语义不受影响`
  `AssertionError: expected undefined to deeply equal []`（`…:324`，首轮 RED）
- 最终测试集 RED 复证：`AssertionError: expected [] to deeply equal [ 'ses_child_r9_1' ]`（`…:322`，origin 回退关掉后 f）

RED 计数口径说明：`run_pnpm.py` 输出被截断，仅保留尾部（52 行）；失败计数以 vitest 的 `[7/7]` 分隔符为准（7 条失败 = 新增 7 例）。两次 RED 均为「新增 7 例全红、既有 8 例全绿」。

红先证补充（最终测试集的判据变更后重证）：用例 b 初版以「实例数 0/1」判别，实测失败原因是 `children` 显式声明创建证据时 origin 实例本就存在（`usageCount=0`）——这是既有设计（module12 `planUsageInstances` 对 `children` 声明的 child 也产 origin 实例）。故 b 收紧为 **usage 计数判别**（0 → 1，合计 `usageCount`），语义上正是任务要求的「usage 0 / usage 1」，不降低严格性。为保证最终判据仍能红，临时将 hook 的 metadata 读取分支与 `originFallback:'unassigned'` 同时关闭（备份 → 跑 → 还原，还原后 SHA256 与改前一致：`C45A27…` / `3D5E25…`），得 `g2u_red_final.log`（7 failed / 8 passed）。

其它校验：`typecheck:web` 仍有 **2 个既有无关红**（`R2C1DetailSafe.r2c1.test.tsx` 引用 `@renderer/services/subagent/clusterIso` 未导出的 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR`；上游 `modules/模块12…/src/domain/clusterIso.ts` 无此导出）——**非本叶写面**、改前即存在，未修；本叶 4 个文件在 `typecheck:web` 输出中**零报错**。

---

## 七、残余风险

1. **origin 证据来源有限**：`originTurnId` 依赖宿主传的 `children[].originTurnId`；当前 host 只传 `createdAtMs`，故创建回合靠「边界 `startedAt` ≤ `createdAtMs` 的最后一个回合」解析。若创建时刻晚于其所在回合的最后边界（或多实例时钟漂移），会落入 unassigned（诚实降级，不伪造）。
2. **`unassignedUsageChildIds` 只覆盖 `input.children` 内的 child**（契约原文口径）；usage 行存在但不在 `children` 的 child 不在此列表（其 origin 同样不解析、不产实例——静默，非伪造）。若需全量诊断，须由 group lead 决定是否放宽契约。
3. **用例 d 口径**：任务描述「instances 1」按「同回合 **1 个复用实例**」实现与断言；总实例数 = origin(u1) + 复用(u2) = 2。若上游意图是「总实例 1」，需澄清（那将与 `currentReuseSessionIds=1` 冲突）。
4. **真实 renderer 端到端未复测**：本叶仅通道 A（纯函数 + 宿主装配）。`[data-r9-usage-total]` 在真实 dev 上的翻绿需 L-LIVE 复测（属 G2 上层/其它叶的通道 B 职责）。
5. 浏览器模式 RED 运行产生了失败截图（`__tests__/__screenshots__/ClusterUsageInstances.r9.test.ts/`，工程既有约定目录），保留为红先证证据。
6. `usageInstanceCount` 语义未变（= 当前回合复用 child 数），因此「usage 行存在但无重用」时该值为 0——消费方若要「usage 实例总数」请读 `instances.length`（本叶不改变该字段语义）。

---

## 八、三值状态

- 本叶交付：**已闭合**（双通道中通道 A 全绿 + 双跑制留痕）。
- R9 / W1-β：**未闭合**（不由本叶宣称）。
