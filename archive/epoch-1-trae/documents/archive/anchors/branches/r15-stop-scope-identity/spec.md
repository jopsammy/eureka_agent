---
timestamp: "2026-11-18 10:05:00"
issue_id: "模块0-20261118-02"
status: "分析中"
related_files:
  - "d:/eureka_agent/.trae/documents/20261118_模块0_R15修复与R14增量化验证指导.md"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_capacity_params.py"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/domain/clusterTree.ts"
affected_modules: ["模块0", "模块8", "模块12", "模块i"]
---

# R15 停止作用域与集群树身份修复 · spec（定形面）

> **性质**：R15 任务四锚之定形面。**语义权威 = 指导书** `d:/eureka_agent/.trae/documents/20261118_模块0_R15修复与R14增量化验证指导.md`（下称「指导书」）。
> 与指导书 §0 共识冲突时，**以指导书 §0 为准**并回人类裁决；本 spec 只做落地细化，不重开讨论。
> 本任务由上级派发为「R15 新中层」；**本中层不自闭合**：最终验收归上级 / 人类。

---

## 0. 引用与冻结共识（不重开）

- 指导书 **§0 C-1..C-12** 为冻结共识，逐条引用不复制解释；`C-4/C-6/C-7` 的 `准备中` / `状态不明` 两个非主状态**保留**（人类已确认启动 R15，按指导书 §0 注：不同意则 R15 不得开始）。
- 指导书 **§3.6 F-1..F-8** 为禁止修复清单，出现即 R15 失败。
- 指导书 **§5** 为验收矩阵基准；本 spec §5 逐行引用。

| 引用 | 落点 |
|---|---|
| 冻结共识 | 指导书 §0 |
| 问题图（停止链） | 指导书 §1.1；`test_reports/f34/r14_5/forensics/ANSWER.md` §6.1 |
| H5 消费端缺口 | 指导书 §1.2；`EurekaAgentService.ts:4057-4078`（`applyKernelBusyMirrorEvent` 只认 `session.status`） |
| H3 生产端作用域 | 指导书 §1.3；`u0_http_bridge.py:3875-4053`（`_Bp3TerminalTracker._terminated`）、`:3998-4031`、`:6440` |
| f27 现状（R9-3 / usageInstances / terminalFacts） | `.trae/specs/f27-agent-cluster-tree/checklist.md:1236`（E-09 ERRATA）、`tasks.md:479`（R9-3 未闭合） |

## 1. 目标（G1-G4）

| ID | 目标 | 判据（三值） |
|---|---|---|
| G1 | 停止链终态作用域统一 | terminal 按 run 生效；旧 run 不封新 run；mirror 可消费 terminal / terminal-bearing idle；正常停止不依赖缓存过期 |
| G2 | 一个 child 一个节点 | 节点 id = `childSessionId`；跨回合可见；停了可复活；无重复节点；点击永远真实 child |
| G3 | R14 增量化真实效果可判定 | paired A/B 同输入 / 同布局；`D_commit` / `layout_hash` / `label_count` 可判；H5 已修 |
| G4 | 证据可复核 | F40 唯一入口；逐帧 trace；红先证；人读报告 + 机器 manifest |

**非目标**（指导书 §2.2 原文范围）：不重定义 f34 全局闭合；不做 F701-a IS 对象级增量；不为兼容旧 opencode 让核心多发事件；不把 `completed/terminated` 拆成两个前端主状态；不把 `unknown` 合并成 `stopped`；不先调小 mirror 过期时间；不删除桥 500ms / 主进程 120ms 缓存（只允许停止路径 bypass）。

## 2. 冻结语义

### 2.1 canonical `SessionStatus`（单一真相）

```ts
type TerminalReason = 'completed' | 'interrupted' | 'failed' | 'cancelled'
type SessionRunState = 'running' | 'idle' | 'terminal'

interface SessionStatus {
  sessionId: string            // 权威身份（= childSessionId）
  runId: string                // run incarnation 标识；见 §2.2 取值规则
  state: SessionRunState
  terminal?: {
    reason: TerminalReason
    confirmedAt: string        // RFC3339；不得用 accepted_at 顶替
    eventId?: string
    terminalSeq?: number
  }
}
```

规则（冻结）：

1. 新 mirror / 新 UI **只消费 canonical `session.status`**；`session.terminal` 与 terminal-bearing（含 `data.terminal` / `terminal_reason` / `source_type="session.terminal"`）的 `session.idle` 是**同一 run 终态事实的合规输入**，mirror 必须据此清 busy。
2. `session.idle`（无 terminal 载荷）**只允许作为 legacy edge view**，不得成为第二真相。
3. **不得在核心层合成假 idle**（F-2）；兼容视图按 legacy profile 订阅者生成，新路径零额外帧。
4. 未知状态 **不产生证据**（不构造任何态）；`unknown ≠ stopped`。

### 2.2 终态作用域：按 run，不按 session

- 桥 `_terminated` 与适配层 `_terminal_compat_terminated` 的 key 必须是 **`(sessionId, runId)`**。
- **`runId` 取值规则（W0 冻结）**：
  - 当前核事件 envelope **无 `run_id` 字段**（已核对 `u0_http_bridge.py:3509-3578` 的 TerminalView、`u0_kernel_adapter.py:3400-3438` 的 `_tx_terminal_view_from_event`，字段集不含 run_id）。
  - 因此 `runId := "rs<run_start_seq>"`，来源 = 桥侧 BP-4 `_bp4_run_start_seq`（`u0_http_bridge.py:4056-4098`；`run_start_seq` = 当前 run 开始时该 session 的事件 seq，与 `terminal_view.seq` 同域全序）。
  - `run_start_seq is None`（无 prompt 历史 / 起点不可判定）⇒ **该 run 身份不可判定**：此时**不得**用旧的已终止 run 身份封口（C-10 / F-3）；post-terminal suppression 对该 session **关闭**（fail-open 到"只去重、不抑制"），exactly-once 仍由 `terminal_event_id` 去重保证。
- 旧 run 的 terminal **exactly-once、不可逆**（该 run 不再回到 running）；新 run 允许 `running`（新 incarnation）。
- 同一 `(sessionId, runId)` 并发复用 = 不合规（C-3）；需要并发 → fork 新 session。
- 该取值规则为**新增语义落位**，不触碰 `public/` 契约（仍以现有 `terminal_view` / `session_state_view` 为准）；列为本轮**人类确认项**（闸门包 Q-1）。

### 2.3 legacy edge view 规则（C-11）

| 订阅者 | 得到什么 | 约束 |
|---|---|---|
| 新路径（mirror / 新 UI） | canonical `session.status`（含 terminal run 作用域） | 零额外帧 |
| legacy profile | compat `session.idle`（可带 additive `terminal`） | 只在**边缘视图层**生成；不回流核心；不得作为 mirror 的唯一证据 |

- 旧 `session.idle` **不得**成为第二真相；核心保留一条真相（canonical status + run 级 terminal 事实）。
- 桥的 compat 投影（`session.terminal` → `session.idle`）保留，但**必须携带 terminal 载荷**并受 run 作用域约束（W1-E1）。

### 2.4 UI 四态（C-4 / C-5 / C-6 / C-7）

```text
准备中（不可点/不可停）
  → 在动（可停）
  ↔ 停了（可复活）
  ↘ 状态不明（刷新/重试；不得显示为已停）
```

| 主状态 | 含义 | 允许动作 | 禁止 |
|---|---|---|---|
| `preparing` 准备中 | 已委派、真实 `childSessionId` 未到达 | 无（占位） | 点击 / 停止 / 当真实 session 展示 |
| `running` 在动 | 存在活跃 run | 停止 | — |
| `stopped` 停了 | 最近证据为某个 run 已终止 | 复活（新 run） | 视为终态 / 永久 tombstone |
| `unknown` 状态不明 | 证据不足 | 刷新 / 重试 | 显示为「停了」/ 执行已停语义 |

- `completed / terminated / failed / human_terminated / mechanical_stop` **只是「停了」的原因**（C-4 / C-8），不得成为前端主状态。
- 后端保留原因差异用于审计 / 归因 / 详情（C-8）。

### 2.5 集群树身份（C-1 / C-2 / C-3 / C-9）

- 节点 id = `childSessionId`（永久锁定）。
- `usageInstances` / `originInputId` / `visibleInTurns` **只作历史与可见回合元数据**，不生成新节点（F-4）。
- 跨回合 `visibleInTurns` 取**并集**；旧 turn 快照不删。
- 节点状态：有活跃 run → 在动；否则最近 run 的 `停了`；无权威证据 → `状态不明`。
- 同 child 顺序复活：`停了 → 在动` 合法；`在动 → 停了` 合法。
- ghost / 预委派节点不可点击；真实 id 到达后**原子替换**；点任何真实节点 → 真实 child session（不得进 ghost / usage 副本）。
- 同一 session 并发复用：**拒绝**；并发需求 fork 新 session。

### 2.6 停止路径缓存（指导书 §3.5）

- mirror max-age（`STOP_BUSY_MIRROR_MAX_AGE_MS=1200`，`EurekaAgentService.ts:3978-3981`）保留为**安全网**，不作主修复（F-1）。
- 桥 500ms 读合并（`u0_capacity_params.py:149`）与主进程 120ms 停止缓存（`EurekaAgentService.ts:8850` 附近）**必须**在**停止确认路径** bypass / 使用新鲜读取。
- 非停止路径保留缓存，避免轮询风暴；不得全局删除缓存而不做容量回归。

## 3. 修复清单（W1 / W2 范围，不涉 W3/W4）

> W1/W2 的**行为契约**在此冻结；具体实现由任务表（`tasks.md`）下发，写面见 `topology.md` §3。

### W1（G1 / A-1..A-4）

| # | 修复 | 约束 |
|---|---|---|
| R1 | mirror 消费 `session.terminal` 与 terminal-bearing `session.idle` | 只按 §2.2 run 作用域清 busy；`unknown` 不产生证据 |
| R2 | 桥 `_terminated` key → `(sessionId, runId)` | `runId` 按 §2.2；有界 FIFO 保留 |
| R3 | 适配层 `_terminal_compat_terminated` key → `(sessionId, runId)` | 单一 compat 输出不双发（既有契约不变） |
| R4 | post-terminal suppression 只封当前 run | run 身份不可判定 ⇒ 不抑制（仅去重） |
| R5 | 停止确认路径 bypass 500ms / 120ms 缓存 | 不删缓存、不改 TTL 缺省；只加新鲜读取路径 |
| R6 | 旧 `session.idle` 仅 legacy edge | 不构造 idle；不新增全局事件 |

### W2（G2 / B-1..B-5）

| # | 修复 | 约束 |
|---|---|---|
| S1 | 节点 id = `childSessionId` | 去重键统一；usage 不建节点 |
| S2 | `usageInstances` 降为历史 / 可见回合元数据 | 不改其数据结构语义以外的宿主行为 |
| S3 | 跨回合 `visibleInTurns` 取并集 | 旧 turn 快照保留 |
| S4 | 节点状态 = 活跃 run / 最近 run / unknown | `unknown ≠ stopped` |
| S5 | 停了可复活；在动可停 | 无 terminal→running 边（run 内），新 run = 新 incarnation |
| S6 | ghost 不可点；真实 id 原子替换 | 点击导航恒为真实 child |
| S7 | 并发复用拒绝；并发需求 fork | 负向用例可判 |

## 4. 禁止项（指导书 §3.6 原文）

F-1 调小 mirror 过期当主修复；F-2 核心伪造 `session.status(idle)`；F-3 session 级 terminal tombstone；F-4 `usageInstances` 当节点身份；F-5 `unknown` 显示为「停了」；F-6 无 paired A/B / 无布局同构就宣布增量化有效；F-7 用 R14 W21 / R14.5 旧数据证明 R14 增量化；F-8 允许同一 session 并发复用。

## 5. 验收矩阵（指导书 §5 逐行引用）

| ID | 判据 | 证据 |
|---|---|---|
| A-1 | terminal 按 run 生效；旧 run 不封新 run | 逐帧 trace + 两回合复用实验 |
| A-2 | mirror 不依赖过期即可清 busy | stop chain timeline；`post_idle` |
| A-3 | 正常停止 `post_idle p95 ≤100ms`（尾条件行使） | R14-B 口径 |
| A-4 | 停止链无 `unknown→stopped` 假停止 | 三值状态 + 负向用例 |
| B-1 | 一个 child 一个节点 | `distinct childSessionId` 计数 |
| B-2 | 跨回合可见；停了可复活；在动可停 | 两回合 live + browser |
| B-3 | 点击永远真实 child | DOM/IPC 证据；ghost 不可点击 |
| B-4 | 无重复节点 | 节点计数 + usage 历史不建节点 |
| B-5 | 并发复用被拒绝；fork 新 session | 负向用例 |
| C-1 | R14-C `D_commit` p50 ≤80ms | paired A/B |
| C-2 | layout_equiv 逐样本 true | `layout_hash` |
| C-3 | `label_count` 可比 | 分布表 |
| C-4 | `B_render` / `D_DOM` 不显著劣化 | 配对表 |
| C-5 | 无 paired / 无等价 → UNDECIDABLE | 判定登记 |
| D-1 | 人读报告可复述 | 一页结论 + 图 |
| D-2 | 机器证据可复算 | manifest + F40 |

## 6. R14 A/B 指标冻结（W3 判据，不在本轮先行）

| 项 | 冻结值 |
|---|---|
| A 臂 | 旧全树 / 旧 label layout |
| B 臂 | R14-C 增量化 |
| 对照条件 | 同实例、同输入、同 viewport、同 label 集合、同 provider/model（`deepseek-flash`） |
| 样本 | 每臂 **n≥21 valid** 或 R14 预注册样本数；不 retry、不换 owner、不混轮 |
| 统计 | **逐样本 paired**；**禁止 p50 相加** |
| 主判据 | `D_commit` p50 ≤80ms |
| 等价性 | `layout_hash` 逐样本一致（layout_equiv） |
| 工作量 | `label_count` 分布可比（禁止样本变小冒充收益） |
| 不劣化 | `B_render` / `D_DOM` 不显著劣化 |
| 端到端 | `D_total`；`longtask` 次尾归因 |
| 判定 | 指导书 §4 W3 判定表（PASS / FAIL / FAIL(equivalence) / UNDECIDABLE） |
| 禁用 | R14 W21（spec 违规）/ R14.5（H5 未修）旧数据代替（F-7） |

## 7. 闭合标准

- 本 spec 的闭合 = 指导书 §5 全矩阵（A/B/C/D）有可判定的三值结论（`PASS` / `FAIL` / `UNDECIDABLE` 均合法，**不得**把 `BLOCKED`/`UNDECIDABLE` 写成 PASS）。
- 证据必须经 **F40 唯一入口**（`test_reports/_harness/test_entry_adapter.py`），含 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。
- 新增判据必须有**红先证**（RED=反事实断言得 `AssertionError`；GREEN=正向通过）。
- 独立审查（GN-004）为输入，不作闭合前提；闭合由上级 / 人类裁决。

## 8. G2（全局锚点同步）

- **G2 = 主线程 closeout**（`current-note.md` 七字段同步 + R15 `tasks.md` G2 行），由**主线程**执行；本中层子代理**只读 current-note、不写**。
- 判据：`tasks.md` 存在 G2 行且 `checklist.md` 有 G2 判据；全局状态变化未被 note 替代。

## 9. 未闭合声明（当前时点）

- W0 只完成语义冻结与四锚落位；**W1/W2/W3/W4 均未执行**。
- 已知需人类确认项（闸门包 Q-1..Q-3，见 `note.md` §闸门包）：
  1. cherry `EurekaAgentService.ts` 的 **mirror 消费区段**（F20 W2 busy push）是否在 `cherry-write-surface.md` 现有授权内；若无，请授 R15 单次区段令牌。
  2. 模块12 `src/**`（f27 owner 令牌）在 R15 的写权归属。
  3. `runId` 取值规则（§2.2 `rs<run_start_seq>`）确认。
- 若上诉三项未确认，W1/W2 只能先做 `modules/模块0_核适配层/**` 侧（免检区）与只读设计，不得写 cherry / 模块12。
