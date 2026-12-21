---
timestamp: "2026-10-27 05:30:00"
issue_id: "模块0-20261027-R9-P2"
status: "已完成（纯函数 + 测试；UI 接线未做）"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/usageInstances.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/usageInstances.r9.test.ts"
affected_modules: ["模块12"]
---

# R9 T1 · P-2 交付报告：跨回合 usage 实例纯函数

> **范围**：renderer C1 纯函数 + 单测。**不宣称** R9-3 / 跨回合 UI 闭合；**不做**宿主接线（P-4）。
> **写面**：仅本报告 + 上述 2 个文件。未写 `src/domain/**`、cherry、`public/`、`.trae/`、AGENTS.md；未 build；未启停 dev/核/桥。
> **依据**：规划 §2.2 / §3.1 / §3.3 / §3.4（P-2）· CP-V `SUP-R9-06` / S6 cross-turn · `survey_cross_turn.md` §5（选项 A）/ §6。

---

## 一、交付物

| # | 文件 | 性质 |
|---|---|---|
| 1 | `modules/模块12_集群树可视化/src/view/usageInstances.ts` | 新建纯函数（本叶唯一实现文件） |
| 2 | `modules/模块12_集群树可视化/src/__tests__/usageInstances.r9.test.ts` | 新建单测（8 例） |
| 3 | `test_reports/f27/r9/recovery/P2_REPORT.md` | 本报告 |

未改 `src/view/index.ts`（按规划 §3.3 由 PROD lead 单写）⇒ 新模块当前**未进** `@eureka/cluster-tree` barrel；P-4 可先直接按相对路径/别名消费，barrel 导出由 PROD lead 追加。

---

## 二、接口（冻结为本次实现口径）

```ts
export type UsageInstanceId = `reuse:${string}:${string}`          // usageOriginInputId + childSessionId

export interface UsageTurnInput {
  id: string; originInputId: string
  startedAtMs?: number | null; endedAtMs?: number | null
}
export interface UsageTaskUsageInput {
  childSessionId: string
  parentOriginInputId?: string | null
  turnId: string
  atMs?: number | null          // 本次使用起点
  endedAtMs?: number | null     // 本次使用终点（缺省 → 回合终点兜底）
}
export interface UsageChildInput {           // 创建 origin 证据（可选）
  childSessionId: string
  originTurnId?: string | null               // 优先
  createdAtMs?: number | null                // 次选（落回合，不用于工时）
}
export interface UsagePlanInput {
  turns?: readonly UsageTurnInput[] | null
  childSessionId?: string | null             // 只规划单个 child
  usages?: readonly UsageTaskUsageInput[] | null
  children?: readonly UsageChildInput[] | null
}

export interface UsageInstance {
  instanceId: string               // origin = 真实 childSessionId；复用 = reuse:<usageOrigin>:<child>
  childSessionId: string           // 真实 id（导航/状态/详情/终止唯一解析键）
  usageOriginInputId: string       // 本实例所属回合 origin
  turnIds: string[]                // 证据回合（去重、按回合时间）
  firstSeenAt: number | null
  lastSeenAt: number | null
  workTimeMs?: number | null       // usage 区间；不可判定 = null
  visibleInTurns: string[]         // 当前版本 = turnIds（可见性细化归 P-4）
  usageCount: number               // 同回合合并次数（对齐 CP-V S6 data-r9-usage-count）
}
export interface UsageEdge { fromTurnId: string; toTurnId: string; childSessionId: string; instanceId: string }
export interface UsageInstancePlan { instances: UsageInstance[]; edges: UsageEdge[] }

export function makeReuseInstanceId(usageOriginInputId: string, childSessionId: string): UsageInstanceId
export function planUsageInstances(input: UsagePlanInput): UsageInstancePlan
```

**扩展说明**：任务字段表外新增 `usageCount`。依据 CP-V S6 `expected.vm.nodes[0].usageCount = 2` 与 DOM 锚点 `data-r9-usage-count`（同回合多次使用必须可观测）；字段为 add-only，不改变其余契约。

---

## 三、语义（实现口径 · 可复算）

| # | 语义 | 实现 |
|---|---|---|
| S1 | **创建 origin 恒不变** | origin 实例 `instanceId = childSessionId`、`usageOriginInputId = 创建回合 origin`；复用实例各自带本次使用 origin，**不回写** origin |
| S2 | **一 origin + 每后续回合一 usage 实例** | `instanceId = reuse:<usageOriginInputId>:<childSessionId>`；每个 `(usageOriginInputId, childSessionId, turnId)` 一组 |
| S3 | **id 空间分离** | 真实 id 只进 `childSessionId`；复用 `instanceId ≠ childSessionId`；跨回合实例 id 交集 = 0 |
| S4 | **归档分组** | 按 `instanceId` 分组；不产生 `turnKey` / `turn_key` / `round_*` |
| S5 | **去重 / 合并** | 同 `(usageOrigin, child, turn)` 只产一条；同回合多次 → `usageCount` 累加、区间取 min 起点 / max 终点；边按 `(from,to,child,instance)` 去重 |
| S6 | **工时** | `start = min(atMs)`；`end = max(endedAtMs ?? 回合 endedAtMs)`；起点/终点任一未知、`end < start` ⇒ **null**；无有效子工时不得伪 0 |
| S7 | **稳定排序** | 回合起始时间（null 最后）→ `childSessionId` → `instanceId` → 输入序；正序/逆序输入同输出 |
| S8 | **不伪造** | 回合 origin 不可判定 ⇒ 跳过（不产实例/边）；无有效 start ⇒ `firstSeenAt`/`lastSeenAt` 全 null（不以回合起点冒充观测） |
| S9 | **纯函数** | 零 I/O、同输入同输出、不改输入（测试 `structuredClone` 对照） |

**origin 解析优先级**（`children` 可选）：

1. `children[].originTurnId`；
2. `children[].createdAtMs` → 取「起始 ≤ createdAt 的最后一个回合」；
3. 回退「该 child 最早观测 usage 回合」。

> **宿主契约提醒（残余）**：仅对窗口内 usage 调用而**不传 `children`** 时，最早观测可能不是创建回合（S6 turn 1 无 `task_id`）。P-4 必须用 DB `created_at` / 已知创建回合注入 `children`，否则 origin 可能被误标。

---

## 四、测试与结果（红先证两跑制）

**运行命令（偏离说明）**：任务给的 `--project renderer` 不覆盖 `modules/`。已按原命令实测：`python D:\eureka_agent\run_pnpm.py vitest run --project renderer src/__tests__/usageInstances.r9.test.ts` → rc=1，`No test files found`（cherry `renderer` include = `src/renderer/**`；`renderer-browser` 同为 allowlist，亦不覆盖 `modules/`）。故改用模块12 自带 project：

```powershell
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run src/__tests__/usageInstances.r9.test.ts --reporter=default
```

`run_pnpm.py` 固定 cwd = cherry，故用 `pnpm --dir` 切换；project = `module12-cluster-tree`（jsdom）。单次墙钟 < 3s（≪5min）。

| 阶段 | rc | 计数 | 结论 |
|---|---|---|---|
| **RED（实现缺失）** | 1 | 1 failed suite / **no tests** | `Failed to resolve import "../view/usageInstances"` ⇒ 判据先红 |
| 中间轮（测试期望修正） | 1 | 2 failed / 6 passed | ① 无工时误用闭合回合（应为 2600 非 null）；② 缺 child 过滤导致 2 实例。**修正测试期望**（非放宽） |
| 中间轮（语义收口） | 1 | 1 failed / 7 passed | 无观测时 `firstSeenAt` 误用回合起点 ⇒ 实现改为 **null**（不以回合信息冒充观测） |
| **GREEN** | **0** | **8 passed / 8（1 file）** | 1.66s |
| 收口复跑（清理无用字段后） | **0** | **43 passed（8 + 35）** | 2.54s；`clusterTree.test.ts` 无回归 |

**8 个用例**

1. 单回合单 child：只产 origin，`instanceId = 真实 sessionId`；
2. 跨两回合复用：origin 不变 + 1 reuse + 1 边；工时 = 3400→6000，`not.toBe(5000)`（旧 created_at 反例）；
3. 跨三回合复用：origin + t2/t3 两实例；各自 `usageOriginInputId` / `turnIds`；
4. 同回合重复：合并 1 实例、`usageCount = 2`、区间 min/max；
5. 无有效工时：开回合缺终点 / 缺起点 ⇒ `null`，显式 `not.toBe(0)`；
6. 稳定排序 + 去重：逆序输入同输出；重复三元组只产一条且 `usageCount = 2`；
7. node id / instanceId 分离：`turn1Ids ∩ turn2Ids = []`；复用 `instanceId ≠ childSessionId`；
8. 反事实判据非恒真：`expect(...).toHaveLength(999)` / `toBe(0)` 必须抛 `AssertionError`；`structuredClone` 证明不改输入。

**反事实（恒真排除）**：`mustThrowAssertion()` 捕获 `error.name === 'AssertionError'`，与正向断言同测例并存 ⇒ 判据非恒真（AGENTS §4.13 / CP-V §8.4）。

**L0 静态（HD10 临时口径，未 build）**：`tsc --noEmit` rc=2，共 50 条，**全部**位于 `src/domain/index.ts`（17）、`src/index.ts`（31）、`src/view/GovernanceDock.tsx`（2）——**零条引用本叶 2 文件**。与调研“RC2/23”存在基线漂移（REC 并行恢复/既有状态所致），本叶不据此宣称 typecheck 绿；按 HD10 仅主张「不新增于 `src/view`」。

---

## 五、残余 / 未做（不得视为闭合）

| # | 项 | 归属 |
|---|---|---|
| R1 | **UI 接线**：`ClusterTreeTrigger.tsx` 注入 usage（task block object + JSON 字符串两形态归一化）、当前树/历史快照装配、HUD 工时、跳转按 `sessionId` | **P-4** |
| R2 | **barrel 导出**：`src/view/index.ts` 追加 `planUsageInstances` / `makeReuseInstanceId` / 类型 | **PROD lead**（单写） |
| R3 | **可见性细化**：`visibleInTurns` 现 = `turnIds`；current/history 过滤由 P-4 填 | P-4 |
| R4 | **嵌套复用 / 孙辈**：第一版仅直接子（task block `task_id`）；孙辈需 U0 事件或 child user message | R9 后续（Q3-B/C） |
| R5 | **archive 端到端**：`buildTurnArchive` 不抛与真实 id 交集 0 的端到端断言（本叶只证 id 面） | P-4 + V3 |
| R6 | **live（V3）**：真实 `task_id` resume 驱动、新旧回合同时可见、HUD 区间/null | V-L（offset 14，G-T2 后） |
| R7 | **`children` 注入契约**：P-4 必须传 `createdAtMs`/`originTurnId`，否则 origin 可能误标（见 §三提醒） | P-4 |

**明确不宣称**：跨回合 UI 已闭合；R9-3 闭合；CP-V S6 通过；typecheck 绿；任何 live 证据。

---

## 六、三段交接

- **(1) 工程过程**：读规划 §2.2/§3.1/§3.3/§3.4、CP-V usage 与 S6、调研 §5/§6、`view/types.ts`/`view/index.ts`/`clusterTree.test.ts` 风格 → 先写 8 例测试 → RED（rc=1，resolve 失败）→ 实现纯函数 → 3 轮修正（测试期望 2 处 + 语义收口 1 处，均记录于 §四）→ GREEN 8/8、回归 43/43 → L0 静态基线核对（本叶 0 条新增）。
- **(2) 交接状态**：**纯函数 + 单测已完成**；**UI 接线未做**；R9-3 **未闭合**。
- **(3) 最终结果**：`planUsageInstances` / `makeReuseInstanceId` + 类型落 `src/view/usageInstances.ts`；8 例全绿（rc=0）；证据为本报告 §四（命令可复跑）；残余 R1–R7 如上。

---

## 七、CP-V S6 对照（本叶覆盖 / 未覆盖）

| S6 `expected` | 本叶覆盖 | 说明 |
|---|---|---|
| `instanceIds = ["reuse:msg_root_t2:session_child_1"]` | ✅ | 与 `makeReuseInstanceId` 逐字一致 |
| `sessionIds = ["session_child_1"]` | ✅ | `childSessionId` 独立字段 |
| `usageCount = 2` | ✅ | 同回合合并计数 |
| `workTimeMs = null`（开回合） | ✅ | 用例 5 |
| `nodeIdEqualsSessionId = 0`（复用） | ✅ | 用例 7 |
| `archive.turn1Ids/turn2Ids` 交集 0 | ✅（id 面） | 用例 7；archive 调用端到端未做（R5） |
| `originInputId = msg_root_t1` 保留 | ✅ | 用例 2/3 |
| `data-r9-*` DOM / rootPhase / stats | ❌ | P-1 / P-4 / V3 |
