# E15 · ROLLBACK_SEMANTICS_W90 — undo `no_safe_checkpoint` 的定位 / 判定 / 可执行证明

> **角色**：中层 W90（`modules/模块0_核适配层` + `modules/模块14_崔判官系统` 写面；共享核/桥只读、不重启）。
> **逐节点召回**：`G0-zero-mask-meta-discipline-ritual`（lelouch）＋ `M4-ringofamphoreus`（翁法罗斯之环）＋ `cross-branch-coordination`（TSL/石心十人）。
> **判定口径**：四值 `PASS / FAIL / BLOCKED / UNDECIDABLE`；**不宣称闭合**。
> **证据根**：`test_reports/f38/f38b_w90_rollback/20261202T053602Z/`
> **输入证据（W89）**：`test_reports/f38/f38b_w89_ui/20261202T045240Z/`（`turn2_undo.json`）+ 实例真源 `test_reports/instances/dev-230/cui/{checkpoints.jsonl,journal.log}`。
> **未触碰**：共享核 23336 / 桥 8770（DOWN，只读）；dev-230 实例磁盘数据仅**复制**（未改）；真实 `sandbox/undo_turn_e2e/f38_w89_b/*` 仅读取复制（前后 SHA256 不变）。

---

## §1 定位与判定

### 1.1 判定结论（先给）

**W89 的假设「coverage 越界（seq1 覆盖了 probe2）违反 I1/I2」= 语义误读（`covered` 的含义被误解）。**
- **不是** coverage 越界 bug；`seq1.covered={probe2.txt}` 是**设计正确**的「可恢复覆盖」= 回滚到该点会撤销的、发生在其**之后**的写。
- **真实阻塞** = 检查点 `coverage="partial"`（seq1/seq2 都是），undo 安全闸门 `_safe()` 要求 `complete`（或 human 显式 `allow_partial`），故 `_select_target` 无候选 → `no_safe_checkpoint`。

用真实持久化数据复算，W89 的 blocked 载荷**逐字段复现**（`recompute_result.json.strict`）：

```json
{"reason":"no_safe_checkpoint",
 "evidence":{"lower_bound":1,
   "required":["sandbox/undo_turn_e2e/f38_w89_b/probe2.txt"],
   "candidates":[{"seq":1,"coverage":"partial",
     "covered":["sandbox/undo_turn_e2e/f38_w89_b/probe2.txt"]}]}}
```

### 1.2 `covered` / `coverage` 是两个正交轴（关键纠正）

| 轴 | 含义 | 实现在哪 |
|---|---|---|
| `covered` | **可恢复覆盖**：同支 `seq > node.seq && <= head.seq` 的 reverse key 并集 = 「回滚到该节点要撤销哪些路径」 | 语义 doc `u0_gb2_endpoints.py:496-497`；构建 `:588-601`；消费 `compiler.py:423-428`（`_dominates`）；与执行侧 `runtime.reverse_deltas_after`（`runtime.py:1888-1908`）同义 |
| `coverage` | **采集完整度**：该检查点**自身窗口**的 `complete/partial/undecidable` | `core/coverage.py:34-57`；producer 分类 `producer.py:1869-1876`（`_coverage(degraded, bash_seen)`），finalize 处 `:1793-1794` |

- `seq1` 是**回合 2 的起点边界**（turn 投影：`turn.start_seq=2,end_seq=2,checkpoint_seq=1`，见 `recompute_result.json.view_turns`）。
- 「undo 回合 2」= 回滚到 seq1 的**之前状态** → 需要撤销窗口 `(seq1, head]`，即 probe2.txt 的写。所以 `seq1.covered={probe2.txt}` **正是**要撤销的写，**不是**「seq1 的快照里含 probe2」。W89 把 `covered` 当成快照内容 → 结论是误读。
- 反证：若按 W89 设想的「快照语义」把 `covered` 改成 `{probe.txt}`，则 `_dominates(seq1,{probe2})` **必然为假** → 更直接 `no_safe_checkpoint`；undo 永远无法撤掉「在目标点之后才被创建」的文件。故快照语义不可行，reverse-window 语义是唯一自洽解。

### 1.3 真实阻塞点（file:line）

| 事实 | 位置 |
|---|---|
| TURN 作用域：`lower_bound = turn.checkpoint_seq(=1)`；`selected = 本回合窗口内 changes = {probe2}` | `compiler.py:331-357` |
| 候选筛选 = `seq<=lower_bound ∧ _safe(n) ∧ _dominates(n,selected)` | `compiler.py:494-500` |
| `_safe`：仅 `coverage=="complete"`（或 `partial ∧ allow_partial ∧ actor=="human"`）放行 | `compiler.py:411-420` |
| `_dominates`：`required ⊆ covered` → `{probe2}⊆{probe2}` = **真**（所以被拒的是 `_safe` 不是 `_dominates`） | `compiler.py:423-428` |
| 实例两检查点真实 `coverage="partial"` | `test_reports/instances/dev-230/cui/checkpoints.jsonl:1-2` |
| 被撤销窗口的 reverse 帧完全可读（probe2 unlink, post_hash 齐备） | 实例 `journal.log` kind=`reverse_delta` checkpoint_seq=2；`recompute_result.json.reverse_frames` |

即：**dominance 通过、因为是 partial 被 `_safe` 拦**。`no_safe_checkpoint` 的 evidence 同时列出候选，却不标明候选因何被剔除（coverage vs dominance 混在同一 reason 里），这正是 W89 误判的直接来源。

### 1.4 partial 的根因（诚实边界）

`coverage=partial` 来自 producer 发布时的分类（`degraded` 非空或 `bash_seen`），**不是** undo 逻辑造成。两份检查点均为 partial（真实数据），但：
- dev-230 的 `cui_producer_report.json` **缺失**、`cui_producer.log` **0 字节**（producer 被 `--quiet` 且 stop 时未 flush report）→ **具体 degrade token 未持久化 = 证据缺口**，本轮**不臆测**。
- 可排除：实例真源 `event` 表本会话 `seq 0..17` **连续无 gap**（`inspect_db2.py` 输出 `GAPS []`），故非 `seq_gap`；本会话工具为 `write`（非 bash），故非 `bash_seen`。
- 该根因属 producer/coverage 分类面，独立于 undo `covered` 语义。

---

## §2 修复

### 2.1 结论：不改 `covered` / 不改 undo 选取语义

- `covered` 与 `_select_target` 的语义**正确**；按 W89 设想「修正覆盖越界」会**破坏** undo（见 §1.2 反证）。故**不实施**该方向的代码改动。
- `_safe` 要求 `complete` 是**安全闸门**：partial 意味着该窗口可能有未采集的写，盲目放行会产出不一致回滚。降级放行属安全契约变更，按 `AGENTS §4.11` 须人类裁决，**不单方弱化**。

### 2.2 达 APPLIED 的合法路径（本代即可，已实证）

编译器**本就提供** human 显式接受 partial 通路的语义：`allow_partial=true ∧ actor="human"` → `_safe` 放行（`compiler.py:203-204` 强制 `actor==human`；`:414-419` 放行 partial）。
在真实数据副本 + 真实 `ControlServer.undo` 上执行该意图（`execute_result.json`）：

| 项 | 值 |
|---|---|
| 编译 target | `seq=1, coverage=partial, reason=partial_accepted` |
| reversible / legs.artifact | 仅 `sandbox/undo_turn_e2e/f38_w89_b/probe2.txt` |
| 执行 status | **applied** |
| applied | `["sandbox/undo_turn_e2e/f38_w89_b/probe2.txt"]`；conflict=[] skipped=[]；artifact leg status=ok |
| 结果 | probe2.txt **已删除**；probe.txt **哈希不变**（`95ad00…`，回滚前后一致）；undo marker `new_ref seq=3` |

### 2.3 产品缺口与建议（越出本支线写面，仅建议不执行）

1. **UI 未提供 partial 接受入口**：「撤销本回合」调用 `run({scope:{kind:'turn',ref:null,paths:null}})`（`cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx:560`），`buildUrslUndoIntent` 的 `allow_partial` 恒为 `Boolean(options.allowPartial)`（`useMessageOperations.ts:856`），而 UI 不传该 option → 恒 `false` → 真实用户**无法**走到 2.2 的可用路径。
   - 建议（模块8/Cherry 写面，owner 决策）：为 human 回合/检查点撤销暴露「接受部分覆盖」开关，或对 human turn undo 默认可接受 partial 并显示 receipt `target.coverage=partial`。
2. **producer 侧 partial 根因**（模块14，producer owner）：需先把 `degraded` 落盘（report/log）以便归因；**不得**在未归因时强行把 partial 写成 complete（= 假 complete）。
3. **诊断可读性**（模块3，低风险但涉 schema，未改）：`no_safe_checkpoint` evidence 建议对每个候选标注 `safe`/`dominates` 布尔，直接消除「coverage vs dominance 混判」。

> 本轮**未改任何代码**：两个方向的改动要么是错误修正（`covered`），要么是安全契约变更（`_safe`）或他人写面（UI/producer），按 §4.11/§4.2.1 不在本支线单方权限内。**这是判定结果，不是遗漏。**

---

## §3 重跑四值

驱动：真实持久化数据（dev-230/cui **副本**）+ 真实代码（`build_checkpoint_view` / `compile_intent` / `ControlServer.undo`）；**离线**（不连共享核/桥，不起 dev 栈）。脚本 `w90_recompute.py` / `w90_execute.py`，均无环、无网络、有界（<10s）。

| # | 项 | 值 | 证据 |
|---|---|---|---|
| ① | strict 意图（UI 默认 `allow_partial=false`）复现 | **BLOCKED（产品语义 blocked/no_safe_checkpoint）** | `recompute_result.json.strict`（逐字段等于 W89 `turn2_undo.json`） |
| ② | checkpoint coverage | **两者 partial** | `checkpoints.jsonl:1-2`；`recompute_result.json.view_checkpoints` |
| ③ | `covered(seq1)` / reverse-at-target | **`{probe2.txt}`（正确 reverse-window，非快照）** | `recompute_result.json.view_checkpoints[0].covered`；`execute_result.json.reverse_at_target_seq1` |
| ④ | allow_partial(human) 选择 | **PASS（plan: target seq1, reversible=[probe2]）** | `recompute_result.json.allow_partial` |
| ⑤ | 执行回滚 | **PASS / applied**：probe2 删除、probe.txt 不动、undo marker seq3 | `execute_result.json.execution` + `after_*` |
| ⑥ | 前端 receipt 一致（真实 UI 点击） | **UNDECIDABLE**：未驱动真实 Cherry UI | 见 ⑦ |
| ⑦ | 真实栈 live（两回合 + 写工具 + UI） | **BLOCKED**：共享核/桥 DOWN 且只读禁重启；Electron 主进程走死系统代理无法连桥（W89 §2.2 `ERR_PROXY_CONNECTION_FAILED`），本支线不重启共享面/不改系统代理 ⇒ 未进入被测路径 | W89 §2.2 / §4 + 本轮边界 |

**APPLIED 结论**：回滚**可达且已达成**（④⑤ PASS，真实 `ControlServer`）。可达条件是 `allow_partial=true ∧ actor=human`（编译器既有设计）；**UI 默认路径（`allow_partial=false`）对 partial 检查点必然 BLOCKED**——这是 partial 分类 + 安全闸门共同结果，不是 undo 选取越界。

---

## §4 边界（三值，不宣称闭合）

- **已确认（离线、真实数据 + 真实执行代码）**：`covered`=reverse-window 语义正确；seq1 覆盖 probe2 非越界；strict→`no_safe_checkpoint` 可逐字段复现；`_safe` 是对 partial 的拦截点；allow_partial(human)→ target seq1、reversible=[probe2]、**执行 applied**、probe2 删、probe.txt 不变。
- **BLOCKED**：真实 Cherry UI 两回合 + 写工具 live 全链路（共享核/桥只读禁重启；Electron 死代理）。因此「前端 receipt 一致」「UI 点击触发 undo」未验。
- **UNDECIDABLE**：`coverage=partial` 的**具体 degrade token**（report 缺失/log 0 字节，证据缺口；已排除 seq_gap 与 bash）。
- **未闭合/归属**：producer partial 根因（模块14 producer owner）；UI 无 partial 接受入口（模块8/Cherry owner）；两者按 §4.11 / §4.2.1 不在本支线单方写面。
- **清理**：本回合仅进程内 Python + 文件复制；`create_runtime` 副本上 `write_lock` 关闭并在 `finally` `close()`；无残留进程/端口；共享面未触碰；dev-230 磁盘与真实 sandbox 前后哈希一致。
- **不宣称**：技术全绿 / 阶段闭合 / 产品可用 / W89 阻塞已修复（仅纠正归因并提供可用路径证明）。

---

## §5 复算入口

```
python test_reports/f38/f38b_w90_rollback/20261202T053602Z/w90_recompute.py   # §1.1/§1.2/§3 ①–④
python test_reports/f38/f38b_w90_rollback/20261202T053602Z/w90_execute.py     # §2.2/§3 ⑤（真实执行器，作用于副本）
python test_reports/f38/f38b_w90_rollback/20261202T053602Z/inspect_db2.py     # §1.4 本会话 seq 无 gap
```

## §6 台账

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W90 中层） | —（直接执行，未起 subagent） | `当前不可判定`（本会话未见自身 `task` 工具返回的 `ses_…`；按 `rules-7-a §四` 记不可判定，由拉起方捕获回填） | 本文件 + 证据目录 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（单中层内联收口；离线复算非委派） | — | N/A |
