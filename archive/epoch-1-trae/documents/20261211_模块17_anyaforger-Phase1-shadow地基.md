---
timestamp: "2026-12-11 15:30:00"
issue_id: "模块17-20261211-02"
status: "修复中"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/state_axes_shadow.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_state_axes_shadow.py"
  - "d:/eureka_agent/modules/模块17_anyaforger-system/state_envelope.py"
  - "d:/eureka_agent/modules/模块17_anyaforger-system/test_state_envelope_stub.py"
affected_modules: ["模块17", "模块i", "模块0", "模块8", "模块12"]
---

# 模块17 anyaforger Phase1 shadow 地基（现状映射 + 三轴 additive shadow）

> 地基设计叶交付。**只做设计 + additive shadow 实现（只算不判）+ 测试 + 文档**；不改判定行为；不重启 / 不跑 live；不直接改 `public/**`（只提案）。

## 第一章：问题分析

### 1.1 任务命题
Phase1 第一步：厘清 canonical 投影落点（U2 vs 核 `sess.frame()`），设计三轴（liveness/lifecycle/isolation）+ observer/coverage/progress/last_action/reason_code 的 **additive shadow**，给出父接口 `StateEnvelope`/`Delta` 桩与 public 契约 diff 提案，并以红先证固化「unknown 不压扁 / heartbeat≠progress / closed≠dead」。

### 1.2 现状映射（证据 file:line）

| 面 | 落点 | 事实 |
|---|---|---|
| **核原始帧（canonical 运行时态）** | `modules/模块i_EurekaProkaryon/session/execution.py:1041` `SessionState.frame()`（list 面 `:1135` `list_row()`） | 直接投影会话运行时事实：`state`(idle/busy/terminal)、`last_status_reason`、`terminal_reason`、`terminal_error_code`、`activity_epoch`、`liveness_state`、`fencing_token` 等。Phase0 已在此暴露 `last_status_reason`（`:1054`/`:1153`），cherry reconcile 已消费。 |
| **`/session/:id/state` 路由** | `session/http_api.py:1192-1194` | `GET /session/([^/]+)/state` → `app.service.state(sid)` → `execution.py:6140` `state()` → `sess.frame()`。**原始帧即路由返回体**。 |
| **`/session` 列表** | `execution.py:6164 list_sessions()` → `sess.list_row()` | 列表读面，Phase0 同步 `last_status_reason`。 |
| **对外公共读模型** | `public/schema/terminal/session_state_view.schema.json`（v1.2.0） | `/state` 派生只读契约（`additionalProperties:false`，全字段 required）。**不是核直接返回体**，由桥投影。 |
| **桥投影（frame→view）** | `modules/模块0_核适配层/u0_kernel_adapter.py:5350 fetch_session_state()` → `:5368` native 标记分流 → `:5079 _tx_state_from_compat()` | compat 帧按**显式键**重建严格 view，**忽略未知键**；native 分支在 `:5368` 由 `terminal/state_seq/...` 标记触发并 `_tx_validate_state_view`（`:4939`）校验。原始帧无这些标记 → 走 compat，`axes_shadow` 被忽略（**无 503 风险**）。 |
| **消费方** | Cherry `EurekaAgentService.ts`、`modules/模块8_IDE协同面`、`modules/模块12_集群树可视化`（runGate） | 消费 `session_state_view` / 帧字段。 |
| **U2 投影** | `modules/模块2_状态投影引擎/u2_state_projection.py:192 StateProjectionProjector`（查询 `:326`） | 投影**治理 checkpoint 闭合状态**（`checkpoint_ref -> CheckpointStatus{status,evidence_ref,handover_sections}`，输入 `GovernanceEvent`）。**无** liveness/lifecycle/isolation/coverage/observer/progress 概念。 |

### 1.3 结论：canonical = 核 `sess.frame()`（非 U2）
- **canonical（会话运行时态）= 核 `SessionState.frame()`**：它是 `/session/:id/state` 的直接返回体（`http_api.py:1192-1194`），是唯一持有 liveness/lifecycle/fencing/last_status_reason 等运行时事实的地方。
- **`public/schema/terminal/session_state_view` = 它的对外派生投影**（桥 `_tx_state_from_compat` 按显式键重建），是 UI/父 agent 消费面。
- **U2 是「另一处投影」，但域不同**：U2 投影治理 checkpoint 闭合，不投影会话运行时三轴；其输入 `GovernanceEvent` 不含运行时 liveness 事实。**故三轴不落 U2**，落点 = 核原始帧（additive、shadow、flag 默认关）。

> 对设计立项「U2(canonical 投影)」的**证据化校正**：在「会话运行时三轴」语义下，canonical 是核帧；U2 若需承载三轴，只能在 Phase2 以**消费者**身份从帧/契约读取，而非内部重算（避免第二套判死）。

## 第二章：修复方案

### 2.1 三轴 shadow：字段 → 来源表（纯计算，只算不判）

| shadow 字段 | 来源（`SessionState` 事实） | 派生规则（真实不变量） |
|---|---|---|
| `liveness` | `state` / `last_status_reason` / `terminal_reason` / `terminal_error_code` | 终态死亡原因∈`DEATH_CAUSES`→`dead`；`completed/cancelled`→`alive`；其它终态→`unknown`；`lease_expired`→`unknown`；`idle/busy`→`alive`；其余→`unknown`。**unknown≠dead；lease_expired 不判死** |
| `lifecycle` | `state` | `terminal`→`closed`；否则 `active`（回收不关 run，仍 active） |
| `isolation` | （Phase1 无事实） | 恒 `attached`（Phase2 补 generation/requeue → isolated/superseded） |
| `observer.health` | `liveness_state` | active→healthy；suspended→degraded；stalled→stalled；否则 unknown |
| `observer.fault_domain` | 常量 | `kernel_execution` |
| `observer.source` | 常量 | `kernel.session.frame` |
| `coverage.status` | `progress.age_ms` | 已知→`complete`；未知→`partial`（**未覆盖≠健康/完整**） |
| `coverage.observed` | 常量 | `["liveness","lifecycle","isolation","last_action"]` |
| `coverage.expected/reason` | — | `None` / partial 时 `progress_age_unknown` |
| `progress.epoch` | `activity_epoch` | 直接取（**真实产出推进**，非心跳） |
| `progress.age_ms` | `last_progress_mono` + `now_mono` | 有进展时刻=`(now-last_progress)*1000`；否则 `None`（**绝不用 `updated_at_ms` 冒充**） |
| `progress.observed_at_ms` | `updated_at_ms` | `>0` 取，否则 `None`（仅观测时刻，不作进展龄） |
| `last_action.action` | `state`/`last_status_reason` | `lease_expired`→reclaim；terminal→terminal；busy→run；idle→idle；else None |
| `last_action.actor` | 常量 | `kernel` |
| `last_action.reason` | `last_status_reason`→`terminal_error_code`→`terminal_reason` | 首个非空 |
| `last_action.generation` | `fencing_token` | 直接取（换代/回收递增） |
| `reason_code` | `terminal_error_code`→`terminal_reason`→`last_status_reason` | 首个非空；无→None（不伪造） |

### 2.2 shadow 纪律（开关 / 隔离）
- **开关**：`EUREKA_STATE_AXES_SHADOW`（默认关，truthy∈{1,true,yes,on}）。
- **关闭时**：`frame()` / `list_row()` **不写** `axes_shadow` 键 → 与改前**逐字段等值**（既有消费者零变化）。
- **开启时**：仅**追加**一个 `axes_shadow` 子键；既有键与顺序不变；桥 compat 投影按显式键重建、忽略未知键（`u0_kernel_adapter.py:5079/5368` 已证），无 503 风险。
- **不消费**：本阶段 `axes_shadow` **不被 reconcile / 回收 / 终止 / 任何判定**读取；仅观测。

### 2.3 additive 落点（模块边界）
- 纯计算内核：`modules/模块i_EurekaProkaryon/session/state_axes_shadow.py`（stdlib only）。
- 集成：`execution.py` 顶部同目录 import，`frame()`/`list_row()` flag 门控追加。
- 模块17（策略/契约层）：`modules/模块17_anyaforger-system/state_envelope.py` 只定义类型 + 桩 + 从帧映射，**不反向 import 核**（模块间仅经契约协作）。

## 第三章：实现步骤

- [x] 现状映射：读 U2 / 核 frame、list_row、`/state` 路由、`session_state_view`、桥投影，结论 file:line。
- [x] `state_axes_shadow.py`：`compute_axes(facts)` 纯函数 + `axes_shadow_enabled()` 开关 + 冻结枚举/`DEATH_CAUSES`。
- [x] `execution.py`：`SessionState._axes_shadow_frame()`；`frame()`/`list_row()` flag 门控追加 `axes_shadow`（additive）。
- [x] `execution.py` 集成测试 `test_state_axes_shadow.py`（19 用例，含红先证两跑制）。
- [x] 模块17 `state_envelope.py`：`StateEnvelope`/`StateDelta`/`ChildOutcome` + `from_frame` 映射 + `is_stale_delta` + `get_child_state`/`subscribe_child_state`/`await_child_outcome` 桩。
- [x] 模块17 `test_state_envelope_stub.py`（9 用例）。
- [x] 红先证（变因对照）：摘除 frame wiring → 集成测试红；还原 → 绿。
- [x] 回归：受影响既有套件跑通（见第四章）。

## 第四章：预期效果 / 证据

### 4.1 红先证 RED→GREEN（popper-sword-coding 两跑制 + 变因对照）

**(a) 变因对照（摘除实现 → 红重现 → 还原 → 绿恢复）**：
- 临时把 `execution.py` frame 的 `if axes_shadow_enabled():` 改为 `if False:` → 运行
  `test_flag_on_old_keys_equal` = **AssertionError**、`test_liveness_lease_expired_is_unknown_not_dead` = **KeyError: 'axes_shadow'**（RED 重现）。
- 还原 wiring → **19 passed**（GREEN 恢复）。证明集成测试非恒真、且确实咬住 wiring。

**(b) 不变量反事实（RED=错误输入判据必红；GREEN=真实实现必绿）**：
- `test_red_old_key_mutation_detected`：篡改旧字段 `seq+1` → `_old_keys` 比较抛 AssertionError（比较器非恒真）。
- `test_red_naive_reclaim_as_dead_detected`：伪造 reclaim→dead → 不变量断言必红。
- `test_red_closed_as_dead_detected`：伪造 closed→dead → 必红。
- `test_red_progress_from_walltime_detected`：反事实「updated_at 当 age=999999」→ 必红；真实 `compute_axes` → None（绿）。
- `test_red_dead_without_death_cause_detected`（模块17）：dead 但 `closed_cause=completed` → 必红。
- GREEN 对偶：`test_liveness_lease_expired_is_unknown_not_dead`、`test_closed_completed_not_dead`、`test_dead_only_death_cause`、`test_heartbeat_not_progress_*`、`test_unknown_not_squashed` 全绿。

### 4.2 回归计数（受影响套件）
| 套件 | 结果 |
|---|---|
| `test_state_axes_shadow.py`（新增） | **19 passed** |
| `test_phase0_reclaim_lock_decoupling.py` + `test_r15_e12_lease_reclaim.py` | **14 passed** |
| `test_w3_session_status.py` + `test_compat_opencode.py` + `test_f702_rootfix_durable_read.py` | **32 passed** |
| `test_execution.py` + `test_activity_epoch_linkage.py` | **29 passed** |
| `test_state_envelope_stub.py`（模块17 新增） | **9 passed** |

**合计：103 passed，0 failed。**
> 环境说明：`test_session_status_scale.py` 在本 workdir 直跑于 **import 期**报 `ModuleNotFoundError: No module named 'event'`（该测试 import `router` 需 module 根目录在 path），属**既有路径问题、与本次改动无关**（本次未触 router/event），未纳入计数。

### 4.3 public 契约 diff 提案（**Phase2 才需；本批不改 public/**）

Phase1 shadow **无需动 public/**：三轴只进**核原始帧**（未被 `session_state_view` 投影），桥 compat 忽略未知键。Phase2 激活消费时，建议对 `public/schema/terminal/session_state_view.schema.json` 走 s0601 **MINOR**（新增可选 `axes`，向后兼容）。精确 diff 草案：

```jsonc
// public/schema/terminal/session_state_view.schema.json —— 仅提案，勿直接落盘
"properties": {
  // ... 既有字段不变 ...
  "axes": {
    "type": ["object", "null"],
    "additionalProperties": false,
    "description": "Phase2 additive：canonical 三轴 shadow。null/缺失=未启用 shadow（旧载荷合法）；出现时须完整。",
    "required": ["liveness","lifecycle","isolation","observer","coverage","progress","last_action","reason_code"],
    "properties": {
      "liveness":  { "enum": ["alive","unknown","dead"] },
      "lifecycle": { "enum": ["active","closed"] },
      "isolation": { "enum": ["attached","isolated","superseded"] },
      "observer":  {
        "type": "object", "additionalProperties": false,
        "required": ["health","fault_domain","source"],
        "properties": {
          "health": { "enum": ["healthy","degraded","stalled","unknown"] },
          "fault_domain": { "type": "string" },
          "source": { "type": "string" }
        }
      },
      "coverage": {
        "type": "object", "additionalProperties": false,
        "required": ["status","observed","expected","reason"],
        "properties": {
          "status": { "enum": ["complete","partial","unavailable"] },
          "observed": { "type": "array", "items": { "type": "string" } },
          "expected": { "type": ["array","null"], "items": { "type": "string" } },
          "reason": { "type": ["string","null"] }
        }
      },
      "progress": {
        "type": "object", "additionalProperties": false,
        "required": ["epoch","age_ms","observed_at_ms"],
        "properties": {
          "epoch": { "type": "integer", "minimum": 0 },
          "age_ms": { "type": ["integer","null"], "minimum": 0 },
          "observed_at_ms": { "type": ["integer","null"], "minimum": 0 }
        }
      },
      "last_action": {
        "type": "object", "additionalProperties": false,
        "required": ["action","actor","reason","generation"],
        "properties": {
          "action": { "type": ["string","null"] },
          "actor": { "type": ["string","null"] },
          "reason": { "type": ["string","null"] },
          "generation": { "type": "integer", "minimum": 1 }
        }
      },
      "reason_code": { "type": ["string","null"] }
    }
  }
  // 顶层 required 不加入 "axes"（保持可选 → MINOR 向后兼容）
}
```
**Phase2 同批联动（非 public，须一起改）**：U0 `u0_kernel_adapter._TERMINAL_STATE_VIEW_OPTIONAL_KEYS += ("axes",)`（否则 `_tx_validate_state_view` 判未知键 503）；桥 `_tx_state_from_compat`/native 分支映射 `axes_shadow → axes`；Cherry/模块8/12 渲染消费。**契约为唯一真相源，禁双源漂移。**

### 4.4 父接口 StateEnvelope / Delta 桩（模块17）
- `StateEnvelope`：`state_rev/session_id/generation/liveness/lifecycle/isolation/observer/coverage/progress/last_action/reason_code/closed_cause/terminal/detail_ref`。映射草案见 `state_envelope.py` 顶部表；`terminal` **不合成**（核帧无独立 terminal，drill-down 经 `detail_ref`）。
- `StateDelta`：`session_id/state_rev/since_rev/changed/envelope`；`is_stale_delta(delta, current_generation)` 判旧代拒收。
- 桩：`get_child_state` / `subscribe_child_state(since_rev)` / `await_child_outcome(timeout_ms)`——Phase1 **只给类型/字段/不变量**（`NotImplementedError`），不实现传输；`await` 超时返回**最后完整信封 + outcome=unknown**，不压成失败。

### 4.5 UI 状态矩阵映射草案（供模块8/12 Phase2）
| 三轴/观测 | 主文案 | 色/图标 | reason 叠加 |
|---|---|---|---|
| alive + active + healthy + complete | 运行中 | 绿/● | — |
| alive + active + ? + partial | 运行中(观测不全) | 黄/◐ | 未覆盖原因 |
| unknown（lease/observer 不佳） | 状态未知(不判死) | 灰/? | lease_expired / observer degraded |
| closed（completed/cancelled） | 已完成/已取消 | 蓝/✓ | closed_cause |
| dead（仅死亡原因终态） | 已死亡 | 红/✕ | close_cause（人话） |
| superseded（Phase2） | 已被新代替代 | 紫/⇄ | old→new generation |
> 硬规则：多数健康不得抵消关键路径 unknown/dead；未覆盖≠健康；unknown 不渲染 failed。

## 三值交接

- **已完成（本叶范围内）**：现状映射结论（canonical=核帧，file:line）；三轴 shadow 纯计算 + additive flag 门控集成；模块17 StateEnvelope/Delta 桩；红先证（变因对照红→绿 + 不变量反事实）；回归 103 passed；public diff 提案（Phase2，未落盘）。
- **未闭合（Phase2 起）**：三轴消费激活（kill switch）；`session_state_view` + U0 白名单 + 桥映射 + UI 同批；gen/requeue 数据源补 isolation；router `SessionMeta.frame()` 读面三轴对齐（本批仅核 execution 面）；阈值单源 threshold_version。
- **当前不可判定**：`isolation` 的 isolated/superseded 真实取值（无 generation/requeue 事实，Phase1 只能 attached）；real provider 三轴活测未做（不跑 live）。

---

## 2026-12-15 更新指针（anyaforger-full-wiring）

- 三轴 shadow（`alive/unknown/dead`、`active/closed`）已退役为兼容投影（`state_axes_shadow.compute_axes` 显式 `canonical=False/deprecated=True`）；**canonical = 四轴 + 模块17 envelope 1.0.0**（`public/schema/module17/state_envelope.schema.json`）。
- 旧 `EUREKA_STATE_AXES_SHADOW` 旁路与 `axes_shadow` 消费不再是判死/展示真相；见 `20261215_模块17_anyaforger核心实现.md`、`20261215_模块i_K1a内核状态读面四轴.md`、`test_reports/anyaforger_full_wiring/verify.md` §3/§4。
