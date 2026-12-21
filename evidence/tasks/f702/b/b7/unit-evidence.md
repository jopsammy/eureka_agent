---
timestamp: "2026-11-26"
task: "F702 面-C · B7 子会话结构化身份（parentID 结构化主判据 + title 正则兜底 + fork/branch/compact/spawn 四类入账）"
leaf: "面-C Leaf② (u0_task_subagent_synthesizer.py + u0_capability_ledger.py 唯一写者)"
oracle: "test_reports/f702/red/cases.md · RED-B7-11"
write_surface_check: "未越写面（仅改 4 个授权文件）"
---

# B7 单元层证据（通道 A）

## 一、写面（严格）

仅修改：
- `modules/模块0_核适配层/u0_task_subagent_synthesizer.py`（B7 合成判据）
- `modules/模块0_核适配层/u0_capability_ledger.py`（四类入账 + 归属审计）
- `modules/模块0_核适配层/test_u0_task_subagent_synthesizer.py`（测试）
- `modules/模块0_核适配层/test_f28_capability_ledger.py`（测试）

未改：`builtin_tools.py` / `u0_subagent_batch.py` / `session/execution.py` / `public/**` / 其他模块（越写面=否）。

## 二、关键改动（旧 → 新）

### 2.1 synthesizer 合成判据
- 旧：`if not _TASK_TITLE_SIGNATURE.search(title): return []`（title 正则**门控**；治理 spawn 无签名 → 零合成）。
- 新（INV-C-3 / RED-B7-11）：
  - **parentID 结构化为主**：`parentID` 非空即候选子会话，不再被 title 门控；
  - `_classify_session_kind(info, metadata, data)` 按其结构化 `origin/session_kind/kind/capability` 归 `fork/branch/compact/spawn` 四类（缺结构化声明兜底 spawn）；
  - `_TASK_TITLE_SIGNATURE` **仅当 parentID 缺失时兜底**；
  - G-3 保留：root（parentID null 且无签名）→ 零合成；
  - 合成帧新增 additive 字段 `session_kind`（四类归属），**不改** `subagent.kind` 既有消费契约（task 路径仍 = `task`；治理族 spawn 按 `_spec` 派生 governance/independent/authority）；
  - 首合成同时 `_ledger.admit_session(kind, child, parent)` 四类入账（纯内存零 IO）。
- G-1 反转：治理 spawn（title="Child session..."、parentID 存在）→ 旧「零合成」改为「入账/合成为 spawn 类」（测试显式断言新语义）。
- G-2 保留：治理族经 task 路径（title 有签名）→ 照常合成（kind=task）。

### 2.2 ledger 四类入账
- 新增 `ADMITTED_SESSION_KINDS = {fork,branch,compact,spawn}`；**「入账」≠「可重放」**：`REPLAYABLE_CAPABILITIES = {fork,branch,compact}`（spawn 入账但不回放，回放=重复拉起）。
- `is_admitted_session_kind` / `normalize_session_kind` / `admit_session_entry`（归属校验）/ `audit_session_admissions`（`misattributed_entry_count` + `cluster_tree_parent_correct`）/ 进程内有界内存表 `admit_session` / `admitted_entries` / `audit_admissions` / `reset_admissions_for_tests`。

## 三、命令与原文输出

工作目录：`D:\eureka_agent\modules\模块0_核适配层`

### 3.1 基线（改动前）
```
> python -m pytest test_u0_task_subagent_synthesizer.py -q
.......................                                                  [100%]
23 passed in 1.80s

> python -m pytest test_f28_capability_ledger.py -q
............s...s........s                                               [100%]
18 passed, 2 skipped in 1.89s
```

### 3.2 红先证（RED）——新测试先对新代码前的源码跑（能红）

阶段 A（源码未改）：新测试引用的四类入账函数尚不存在 → AttributeError（红）：
```
> python -m pytest test_u0_task_subagent_synthesizer.py -q
... AttributeError: module 'u0_capability_ledger' has no attribute 'reset_admissions_for_tests'
29 failed in 2.56s

> python -m pytest test_f28_capability_ledger.py -q
... AttributeError: module 'u0_capability_ledger' has no attribute 'reset_admissions_for_tests'
6 failed, 18 passed, 2 skipped in 2.38s
```

阶段 B（ledger 已实现、synthesizer 未改）：干净的语义 RED（断言失败，非导入错误）——共 5 条新语义用例红（parentID 主判据）：
```
> python -m pytest test_u0_task_subagent_synthesizer.py -q
FAILED test_g1_gov_spawn_admitted_as_spawn          AssertionError: 0 != 1 : 治理 spawn（parentID 存在，agent=Homura）应入账为 spawn
FAILED test_g10_governance_spawn_updated_admitted_once  AssertionError: 0 != 1 : 首见治理 spawn updated 应合成
FAILED test_b7_parentid_primary_arbitrary_title_admitted AssertionError: 0 != 1
FAILED test_b7_structured_origin_four_kinds          AssertionError: 0 != 1
FAILED test_b7_title_fallback_when_parent_missing    AssertionError: 0 != 1
5 failed, 23 passed, 1 skipped in 1.98s

> python -m pytest test_f28_capability_ledger.py -q
............s...s........s                                               [100%]
23 passed, 3 skipped in 1.93s
```

说明：`0 != 1` 证明旧 title 门控使治理 spawn/parentID-主判据无法入账（能红）。

### 3.3 红先证（RED-first 内置反事实用例，env 触发）

```
> $env:B7_RED_FIRST="1"; python -m pytest test_u0_task_subagent_synthesizer.py -q -k red_first
E  AssertionError: Lists differ: [{'type': 'subagent-start', ... 'session_kind': 'spawn'}] != []
1 failed, 28 deselected in 1.96s

> $env:B7_RED_FIRST="1"; python -m pytest test_f28_capability_ledger.py -q -k red_first
E  AssertionError: 2 != 0
1 failed, 2 skipped, 23 deselected in 2.08s
```

含义：反事实断言（「旧 title 门控下治理 spawn 应为空」「错配应被吞为 0」）在已修代码下 AssertionError ⇒ 判据非恒真、确实能分辨新/旧（能红）。正常跑（无 env）跳过。

### 3.4 绿（GREEN，改动后）
```
> python -m pytest test_u0_task_subagent_synthesizer.py -q
...........s.................                                            [100%]
28 passed, 1 skipped in 1.80s

> python -m pytest test_f28_capability_ledger.py -q
............s...s........s                                               [100%]
23 passed, 3 skipped in 1.89s
```
（各 1 条 skipped = red-first 内置反事实用例，env 未设时跳过。）

### 3.5 导入核验
```
> python -c "import 模块0_核适配层.u0_task_subagent_synthesizer; import 模块0_核适配层.u0_capability_ledger; ..."
import OK
admitted kinds: ['branch', 'compact', 'fork', 'spawn']
replayable: ['branch', 'compact', 'fork']
```

## 四、逐点三值

| 点 | 判据（RED-B7-11 ring） | 单元证据 | 三值 |
|---|---|---|---|
| P2 parent_id_structured | parentID 非空即候选，title 降兜底 | `test_g1_gov_spawn_admitted_as_spawn` / `test_b7_parentid_primary_arbitrary_title_admitted` / `test_b7_title_fallback_when_parent_missing` | **已闭合（unit）** |
| P3/P4 四类入账 + misattributed=0 | fork/branch/compact/spawn 归属正确 | `test_b7_structured_origin_four_kinds` / `test_b7_ledger_audit_zero_misattribution` / `test_audit_zero_when_well_attributed` / `test_audit_detects_misattribution` | **已闭合（unit）** |
| P5 cluster_tree_parent_correct | 集群树父正确 | `test_b7_ledger_audit_zero_misattribution`（`audit_admissions()` → tree=True） | **已闭合（unit）** |
| live MDLT（gate=live） | 真实链路 parentID 结构化 + 四类入账 | 无运行栈；不自起重型栈 | **BLOCKED(pending kernel window)** |

live 后续步骤（交 leader，未执行）：起本实例栈 → 父委派 child（task / fork / branch / compact / 治理 spawn）→ 读核 `session.created` 的 parentID 结构化字段 → 读四类入账（`audit_admissions()` / 集群树）→ 断言 P2=true、P4=0、P5=true。

## 五、残差（交 leader 集成）

1. **所需 builtin/kernel delta（结构化类别，字段名/位置/取值）**：当前 `session.created.info`（`session/execution.py:779-789`）仅暴露 metadata 白名单（`parentCherryId/parent_session_id/title`，`_PUBLIC_METADATA_KEYS`），**不含类别字段**。四类分类在缺结构化 `origin/session_kind` 时统一兜底 `spawn`。要在真实链路精确区分 fork/branch/compact，需 builtin/kernel 侧在 `session.created.info`（及 `creation_frame`/`list_row` 的 metadata 公开白名单）新增结构化字段 `session_kind`（或 `origin`），取值 `{fork,branch,compact,spawn}`，由各创建路径设置：task→`spawn`、governance spawn→`spawn`、`POST /session/:sid/fork`→`fork`、branch→`branch`、compact→`compact`。**本叶按越写面禁令不改 builtin**，作为集成残差返回。
2. **治理 spawn 双发残差**：新语义下 synthesizer 对 parentID 存在的治理 spawn 合成 `subagent-start`（ref=`task_<childId>`），而 `u0_governance_consumer._spawn_homura`/`_backfill_ownership_publish` 对同一 child 以 `ref=submission_id/checkpoint_ref` 另发 start/finish（详见 `u0_governance_consumer.py:961-1003`、`834-911`）→ 同 child 双 ref 可能致渲染层双块。当前 **prokaryon 后端** gov spawn 省略 parentID（改 `parentCherryId`，见 `u0_kernel_adapter.py:2135-2156`）故 live 不触发；**opencode 后端** parentID 存在时会触发。需 leader 在集成侧确认去重策略（synthesizer 认领 vs 治理消费侧让路）——涉及 `u0_governance_consumer`/`u0_http_bridge`，非本叶写面。
3. 四类入账为**进程内内存表**（纯内存零 IO，保持合成热路径不落盘）；如需持久化审计账，由 leader 决定（避免与能力幂等 JSONL 混写）。
