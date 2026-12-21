# f38-undo-turn-projection · spec（定形面）

> 立项：2026-11-18，人类裁决「立项，补投影，让 UI undo 真正可用」。
> 角色：lead = 主线程（集群根）；实现/验证下沉叶。
> 编号说明：`f38-cui-panguan-system` 已占用 f38 前缀（CUI 本体）；本任务按人类指令沿用 `f38-undo-turn-projection` 目录名，二者为**不同任务**，不得互相覆盖锚点。

---

## 0. 一句话

`scope.kind="turn"` 的 undo 当前因桥侧投影恒空而**永远** `blocked/no_previous_turn`；本任务只补**真实投影与读取面**（CUI reverse-delta → ChangeRecord、checkpoint 区间 → TurnRecord），使 UI 点「撤销本回合」能拿到**真实 receipt**（applied 非空 + verdict complete）或**诚实 blocked**，不伪造、不改语义算法、不改 cherry。

---

## 1. 现状（证据化）

| # | 事实 | 证据 |
|---|---|---|
| 1 | wave3 判定 R-2：B2 multiturn 未复验，undo turn 路径只验到空工作区 `blocked/no_previous_turn` | `test_reports/f24gb/gb2_20261116/wave2/WAVE2_SUMMARY.md:123`；`wave3/verify/VERIFY_REPORT.md:17,95` |
| 2 | 桥侧视图把 `turns`/`changes` 恒置空（"无真实来源 → 留空，不编造"） | `modules/模块0_核适配层/u0_gb2_endpoints.py:383-442`（`"changes": [], "turns": []`） |
| 3 | 编译器 turn 分支：`view.turn(ref)` / `last_turn()` 为 None → `BlockedReason.NO_PREVIOUS_TURN` | `modules/模块3_控制面闸门/undo_semantics/compiler.py:331-339` |
| 4 | CUI 有**真实逐对象 reverse delta**（`path → {kind, content_oid, before_hash, result_hash, post_hash}`），按 checkpoint 持久化、可按 (root,seq) 精确读取 | `cui/core/runtime.py:1271-1333`（构建）、`1335-1407`（持久化）、`1860-1866`（`reverse_deltas_for`）、`1884-1926`（`reverse_deltas_after` / `reverse_deltas_at_target`） |
| 5 | CUI 内**无 turn 语义**（checkpoint 记录无 turn/round；timeline 读模型的 round 无生产注入） | `cui/core/checkpoint.py:384-401`；`cui/timeline/service.py` 仅测试调用 |
| 6 | `covered` 未给 → `_dominates` 直接 False（一旦投影出非空 changes，turn scope 会从 `no_previous_turn` 变 `no_safe_checkpoint`） | `compiler.py:423-428,494-520`；`u0_gb2_endpoints.py:413-419` 只给 seq/root/branch/parents/coverage |
| 7 | turn 存在但窗口 changes 为空 → **空计划 applied**（`status=applied, applied=[]`），第二重不诚实 | `compiler.py:340-357,540-566`；`cui/api.py:1293-1327` |
| 8 | 渲染层**已完整支持** turn scope（默认 scope 即 turn），入口按钮已发 turn intent | `src/renderer/src/hooks/useMessageOperations.ts:821,683,1081-1140`；`src/renderer/src/pages/home/Messages/MessageMenubar.tsx:546-616` |
| 9 | 渲染层直连桥 `/api/session/{sid}/undo`，无 IPC；收据/blocked 有 DOM 机判锚点 | `useMessageOperations.ts:890-893,1003-1054,900-937`；`MessageMenubar.tsx:166-169,276` |
| 10 | 桥面 `POST .../undo` 已通（真实 CUI、真收据、真写锁） | `wave3/verify/VERIFY_REPORT.md:17,85-96` |

**结论**：缺口唯一且清楚——**桥投影层没有把真实 reverse-delta / checkpoint 区间翻成 `ChangeRecord` / `TurnRecord`**，因而 turn scope 永远无源。UI、桥路由、CUI 执行器均已就位。

---

## 2. 目标 / 非目标

### 2.1 目标

1. 桥视图 `build_checkpoint_view` 产出**真实** `turns` / `changes`（源自 `runtime.reverse_deltas_for`），并为节点补 `covered`。
2. `POST /api/session/{sid}/undo`（`scope.kind="turn"`）在没有新写面的前提下返回：
   - 成功：`v="eureka.undo.receipt/1"`，`status=applied`，`applied` **非空**，`verdict=complete`（coverage complete 时）；
   - 失败：诚实 `blocked`（reason 复用既有枚举），**不得**空计划 applied。
3. 红先证三案：无投影→blocked；有投影→applied/complete；跨 turn / 跨会话 / 未闭合→拒绝。
4. 证据落 `test_reports/f24gb/gb2_20261116/wave4/undo_turn/**`（10+3 件）。

### 2.2 非目标（明确不做）

- 不改 `modules/模块3_控制面闸门/undo_semantics/**`（编译器/执行器语义 owner）。
- 不改 `cui/core/**`（CUI 本体；只读消费其公开 API）。
- 不改 cherry renderer / main / preload（UI 已就位；如需改，走闸门包，不在本片）。
- 不改 `public/**`、`.eureka/**`、rules、AGENTS、current-note。
- 不新增 `BlockedReason` / 不改 `public/schema/undo/blocked_outcome.schema.json`（reason 枚举冻结，`additionalProperties:false`）。
- 不为 turn 语义新增生产端埋点（`trigger="turn:*"` 仅作**前向兼容读取**，本片不要求写入方配合）。

---

## 3. 语义与接口

### 3.1 turn 边界（降级语义，必须显式标注）

**定义（本片）**：一个 `TurnRecord` = **一个已发布 checkpoint 的变更窗口** `(prev_seq, seq]`，撤销目标 = `prev_seq` 对应的 checkpoint。即"撤销最近一次已发布的变更窗口"。

- 该定义**不是**内核会话回合（prompt→assistant）语义；CUI 内无该语义（见 §1-5）。
- 命名必须自证降级：`turn_id = "cp:<seq>:<root 前 12 位>"`；若 checkpoint 记录携带 `trigger` 且以 `turn:` 开头，则 `turn_id = trigger 去前缀后归一`（前向兼容，本片不生产）。
- 文档串（docstring / note / 证据）必须出现"checkpoint 粒度（降级语义）"字样；**禁止**在收据或日志中声称"用户回合"。

**字段映射**

| TurnRecord | 值 |
|---|---|
| `turn_id` | `cp:<seq>:<root[:12]>` 或 `trig:<trigger>` |
| `start_seq` | **前一个同分支 checkpoint 的 seq + 1**（编译器按闭区间 `start_seq <= c.seq <= end_seq` 取窗口，窗口 `(prev, seq]` 的闭区间下界 = `prev+1`；写成 `prev` 会把上一窗 change 吞进本窗 → 多撤一窗） |
| `end_seq` | 该 checkpoint 的 seq |
| `checkpoint_seq` | 前一个同分支 checkpoint 的 seq（**撤销目标 τ**；无前驱 → 不产 turn） |

`last_completed_turn` = 满足 `end_seq <= head.seq` 且窗口非空的 turn 中 `end_seq` 最大者的 `turn_id`。

### 3.2 ChangeRecord（只读投影，不编造）

来源：`runtime.reverse_deltas_for(node.root, node.seq)`（逐 checkpoint）。

| ChangeRecord | 值 | 依据 |
|---|---|---|
| `seq` / `root` | 所属 checkpoint | 真实 |
| `branch_id` | checkpoint 的 branch | 真实 |
| `object_ref` | reverse key，`\`→`/` 归一 | 真实 |
| `before_image` | `content_oid`（`unlink` 类为 None） | 真实 CAS oid |
| `post_image` | `post_hash` | 真实摘要 |
| `leg` | **`"artifact"`** | 强制：CUI reverse 是工作区文件；`session` leg 未接线（`cui/session_leg.py`），用默认值会产出假 partial |
| `capability` | `"revert"` | 保守默认（CUI 无 capability 概念） |
| `effect` | `kind in ("write","unlink")` → `"reversible"`；其余 → `"unknown"` | 未知即 undecidable，不盲撤 |
| `residual_kind` | `"EXT"` | DTO 默认 |
| `description` | `""` | 不编造 |
| `compensable` | `False` | — |
| `action_id` | `None` | 不编造 action 身份 |
| `turn_id` | 所属 turn_id | — |
| `lower_bound_seq` | 所属 checkpoint seq | — |
| `tombstone` | `False` | — |
| `decision_refs`/`anchor_refs`/`contract_refs` | `()` | — |

### 3.3 `covered`（目标节点覆盖集）

`CheckpointNode.covered` = **该节点可恢复（可撤销回）的对象集** = 同分支上 `seq > node.seq` 且 `<= head.seq` 的 checkpoint 的 reverse key 并集。

- 该定义与执行器实际取数一致：`reverse_deltas_at_target(node)`（老目标走 `reverse_deltas_after`）返回的正是该并集（`cui/core/runtime.py:1884-1926`）。
- 由此 `_dominates(node, selected_paths)` 恒成立（selected ⊆ covered），不会因缺 `covered` 被误判 `no_scope_dominance`。
- **禁止**用 `explicit_node` 分支绕过 `_safe`（`compiler.py:479-492`）。

### 3.4 undo 请求 / 响应（现状契约，本片不扩）

请求（渲染层已发，`useMessageOperations.ts:842-861`）：

```json
{"v":"eureka.undo.intent/1","request_id":"...","actor":"human","session_id":"ses_...",
 "kind":"action","scope":{"kind":"turn","ref":null,"paths":null},
 "policy":{"version":"...","mode":"in_place","allow_partial":false,"confirmation":"none","priority":"normal","max_latency_ms":0}}
```

响应（桥顶层，不包 `data`）：`eureka.undo.receipt/1` 或 `eureka.undo.blocked/1`。

### 3.5 错误码 / reason（**全部复用既有枚举**）

| 场景 | reason | 依据 |
|---|---|---|
| 无 checkpoint / 无可用 turn | `no_previous_turn` | 现状保留 |
| turn 窗口内无变更（不产 turn 或显式 ref 落空） | `no_previous_turn`（不暴露空窗口 turn） | 本片纪律：不产生空计划 |
| 目标 checkpoint 缺 `covered` / 不覆盖选区 | `no_scope_dominance` | compiler 既有 |
| 目标 coverage 非 complete 且非（human + allow_partial） | `no_safe_checkpoint` | compiler `_safe` |
| 跨分支且 mode≠branch | `cross_branch_requires_branch` | compiler 既有 |
| 他者持写锁 | `write_locked` | 桥既有 |
| 跨会话（checkpoint.session_id ≠ 请求 session） | 该项目不入投影 → 无 turn → `no_previous_turn` | 本片不变量 |

---

## 4. 不变量（硬）

1. **不伪造**：`turn_id` / `change` 的每个字段必须可回链到真实持久化数据；缺源字段留空/保守默认，不得编造 action/turn 身份。
2. **不跨 turn 越界**：撤销窗口只含 `(τ, head]` 且**同分支**、**同 session** 的变更；跨分支必须 `mode=branch`；跨会话 checkpoint 一律排除。
3. **失败诚实 blocked**：任何缺源/不一致/未闭合情形返回既有 reason 的 blocked，**禁止**返回空 `applied` 收据。
4. **未闭合回合不入列**：`end_seq > head.seq` 的 turn 不进 `turns`、不当 `last_completed_turn`。
5. **fail-closed**：reverse delta 读取异常 / 分段损坏 / 投影与 registry 不一致 → 该 checkpoint 不进投影（带 note），不得当"无变更"。
6. **零语义改动**：`modules/模块3/**` 与 `cui/core/**` 源码改动数必须为 0。
7. **写面纪律**：只写 §8 列名路径；`public/**`、`.eureka/**`、cherry、rules、AGENTS、current-note 零改动。

---

## 5. 验收

### 5.1 通道 A（机械化，经唯一入口）

- 全部测试/复跑经 `test_reports/_harness/test_entry_adapter.py`（F40 强制）；禁用直跑 pytest 产生闭合证据。
- 红先证（两跑制，每条判据先证能红）：
  - **R1**：无 reverse delta（空 DAG）→ turn undo = `blocked/no_previous_turn`；RED = 断言 `applied`（必须失败）。
  - **R2**：有投影（真实 runtime 发布 **≥3 个 checkpoint 且相邻窗口改不同 path** + 2 个 checkpoint 同 path 两种夹具）→ 最后一个 turn 的 `target.seq` == **前一** checkpoint、`applied` 非空且 ⊆ 本窗 path、`verdict=complete`；RED = 断言 `applied == []`（必须失败）；**另设反事实**：断言 `target.seq == 首 checkpoint`（必须失败）——防"多撤一窗"。
  - **R3**：跨 turn（显式 ref 指向不存在/未闭合 turn）+ 跨会话 → 拒绝；RED = 断言成功（必须失败）。
- 契约测试：`build_checkpoint_view` 输出必须能被 `from_dict` 接受（`CheckpointView`/`ChangeRecord`/`TurnRecord` 校验）；`leg=="artifact"` 且 `applied` ⊆ 请求窗口。
- 回归：`test_u0_gb2_endpoints.py`（含既有 `no_previous_turn` 两案）全绿或按 §7 明确登记为语义变更。

### 5.2 通道 B（机械活测 / 端到端）

- 第一层（必做）：**私有桥进程**（新代码）+ 真实 CUI（tmp workspace/data dir）+ 真实 HTTP，复刻 UI `buildUrslUndoIntent` 的 turn 载荷 → 断言真实 receipt 的 `v/status/applied/verdict/target.seq`。
  - 前置门：实例归属、端口三源、agent API、madoka、路由、模型、输入口、资源（avail≥6144MB、RSS<1GB）。
  - 器械自检 + 红先证；四值判定。
- 第二层（条件）：dev 实例 UI 点击 → DOM 收据锚点（`data-eureka-undo-receipt` / `data-eureka-undo-blocked-reason`）。
  - **前置阻塞**：共享桥 8770 跑旧代码（wave3 U-1），dev 实例 attach 旧桥 → 新路由 404；重启共享桥需跨支线协同 → 本层默认 `BLOCKED(shared_bridge_old_code)`，登记未闭合，不得写成产品红。

### 5.3 证据（10+3）

`test_reports/f24gb/gb2_20261116/wave4/undo_turn/` 至少：

- 10 件：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` / `report_projection.json`
- +3 件：`red_first.json`（R1/R2/R3 两跑记录与复算命令）/ `e2e_receipt.json`（真实 HTTP 收据原文 + 请求回显）/ `manifest.json`（文件 sha256 + 生成时刻）

---

## 6. 回退

| 触发 | 动作 |
|---|---|
| 投影导致 `no_safe_checkpoint` 激增（coverage partial 普遍） | 保留投影；UI 侧 allow_partial 属后续授权项，不在此片放宽 |
| 投影与执行器不一致（applied ⊄ 窗口 / 空 applied） | 回退 `u0_gb2_endpoints.py` 到改前快照（改前留 `.bak` 或 git 不可用时的 sha256 + 原文副本于 evidence）；恢复 `turns/changes=[]` |
| 性能超墙（视图构造 >2s / 内存超限） | 加 checkpoint 窗口上限（默认近 200 个），并登记截断语义 |
| 任一回退 | 在 note 记：触发条件 / 回退到哪 / 保留什么 / 何时可重试 |

---

## 7. 已知风险 / 需裁决项

| # | 项 | 性质 | 处置 |
|---|---|---|---|
| D-1 | turn = checkpoint 粒度（降级语义） | 语义取舍 | 本片按 §3.1 显式标注执行；若人类要求内核回合语义 → 需生产端 `trigger="turn:*"` 埋点另批 |
| D-2 | `covered` 语义（快照覆盖 vs 可恢复覆盖） | 语义取舍 | 本片采用**可恢复覆盖**（与执行器取数一致，§3.3）；不改 DTO |
| D-3 | `_safe` 要求 coverage=complete；bash 回合多为 partial | 产品行为 | 诚实 blocked；UI allow_partial 属 cherry 写面后续项 |
| D-4 | 既有 `test_u0_gb2_endpoints` 用例可能固化"当前缺口" | 测试语义 | 注入式用例保留（测 compiler），真实 runtime 用例补正向；注释同步 |

---

## 8. 写面（本任务）

**可写**：`.trae/specs/f38-undo-turn-projection/**`、`modules/模块14_崔判官系统/**`（仅限投影辅助函数，若需）、`modules/模块0_核适配层/**`（投影/读取面）、`test_reports/**`、`.trae/documents/**`。

**禁写**：`public/**`、`.eureka/**`、`current-note.md`、`.opencode/rules/**`、`AGENTS.md`、cherry renderer/main/preload（未列名或区段不符时 → 闸门包）。

**cherry 写面结论**：第一片**不需要**（UI 已支持 turn）；若后续要 `allow_partial` 或文案变更，`MessageMenubar.tsx` / `useMessageOperations.ts` 虽在 H 行（f28 区段）列名，但区段不含 undo 逻辑改动 → 必须单独授权。
