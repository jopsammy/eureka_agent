---
timestamp: "2026-11-16 20:20:00"
issue_id: "模块0-20261116-08"
status: "已完成（未自闭合；待 M2 归档正式变更档）"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py"
affected_modules: ["模块0"]
---

# F701-a BP-7 / BP-8 · 兼容回归 + 无双真相对账（叶交付报告）

> 叶：BP-78（F701-a W10 第 4 项；BP 写面）。日期：2026-11-16。
> 角色：叶；**未自闭合**（BP 子支线仍 `未闭合`；F701-a 未闭合；R14 未跑）。
> 组级契约：`.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md §九`。
> 上游（只读）：BP-2（`_BP2_NATIVE_ROUTES` / `_bp2_*`）、BP-3（`_bp3_*` / `_Bp3TerminalTracker`）、`test_u0_bridge_terminal_routes.py`、`test_u0_bridge_terminal_projection.py`。
> 说明：`rules-6` 正式变更档不在本叶写面；本文件为同构替代，待 M2/PL 归档 `.trae/documents/`。

## 〇、写面合规（开工前登记）

| 项 | 值 |
|---|---|
| 改前桥指纹 | `u0_http_bridge.py` 350946 bytes / sha256 `b132b17553c1f2d746a4a4111a5e4ce45e72092666791cf90769685a354e6fb4`（2026-11-16 19:51:33） |
| 只读上游指纹 | `u0_kernel_adapter.py` 188615 bytes / sha256 `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708`（19:41:09） |
| 计划修改 | `u0_http_bridge.py`（仅 BP-7/8 兼容/对账/幂等段：`_Bp3TerminalTracker` + 只读 reconciliation helper；`_ROUTES` / `_BP2_NATIVE_ROUTES` / `_dispatch` 冻结表不动） |
| 计划新增 | `modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py` |
| 证据 | `test_reports/f701a/bp/bp78_20261116/**` |
| **禁止写** | `u0_kernel_adapter.py`、`public/**`、`u0_bridge_standalone.py`、`modules/模块i_*`、dev/live/共享核/桥 |
| 是否触碰禁止写面 | **否**（开工前；收尾复核见后） |

## 一、问题分析（改代码前）

### 1.1 BP-7 旧消费者兼容（需证明门，不是新增语义）

旧消费者依赖：
- `session.next.text.started/delta/ended`、`session.next.tool.called/success/failed`、`session.next.step.ended`、`session.status`、`session.idle`（回合终态）；
- `GET /api/session/{id}/message` 旧数组 `[{id,type,content,time,model}]`（最新在前）；
- `GET /api/session/status` busy 集合（门控）。

现状（只读勘察）：
- 事件映射在 adapter `_map_v1_event`（`u0_kernel_adapter.py:2570`）；桥兼容流 `_stream_events` 经 `_Bp3TerminalTracker.observe`（`u0_http_bridge.py:6112`）投影 terminal。
- 旧 message 数组经 `_handle_fetch_session_messages`（`:4862`），新核单页 additive 补 `seq/role`（`:3238`）。
- 旧 status 经 `_handle_session_status`（`:4205`），与 `/api/session/active` 同源同键（`:4956`）。

**未证明**：以上只在 BP-2/BP-3 切片覆盖；没有一条**旧消费者整链**（文本/工具/step/status/terminal→idle + 消息形状 + 门控）的回归证据，也没有 compat/native 同源对账。

### 1.2 BP-8 无双真相对账

现状：
- 无第二表：桥无 session/terminal/active 持久表（静态既有审计见 `bp2_harness/audit_second_truth.py`）。
- 缓存：`_message_cache`（`:3009`，5s TTL）+ `_ReadCoalescer`（`:6418`，micro-TTL），**可失效**，但不证明「过期后重新读核」。
- 错误码：`_bp2_map_upstream_error`（`:3108`）覆盖 404/409/503/502/504/400，但无一致性地基测试。
- **冲突升级缺口**：spec §八-7 要求同 `event_id/seq` 的 compat/native 字段不一致 → 显式升级、双方原文保留、`current_undecidable`。当前 `_Bp3TerminalTracker` 只按 session 记 `event_id` 字符串，后续 terminal-bearing 事件一律报 `bridge.post_terminal_event`，**不区分同事件冲突与不同事件重复**。→ 本次最小补齐。

### 1.3 影响范围

- 仅桥进程内 per-stream tracker（无持久化、无第二真相）；
- 不改变 `_ROUTES` / `_BP2_NATIVE_ROUTES` / 既有 handler 的返回形状；
- 不同事件重复（现有 BP-3 用例）仍走 `bridge.post_terminal_event`，行为不变。

## 二、修复方案（最小）

1. **BP-8 冲突升级（桥侧，最小）**：
   - `_Bp3TerminalTracker._terminated[session]` 由 `str(event_id)` 升级为**描述符 dict**（`event_id/seq/reason/confirmed_at/terminal_event_id`）；
   - 新增 `_bp8_terminal_descriptor(event)`（raw `session.terminal` 与 compat terminal-bearing `session.idle` 两路径统一提取）；
   - 新增 `_bp8_terminal_conflict_problem(first, current)`：仅当**同一 event_id 或同一 seq** 且事实字段（reason/confirmed_at/terminal_event_id）不一致时判冲突；
   - 冲突帧 `bridge.compat_native_conflict`（`code=BRIDGE_COMPAT_NATIVE_CONFLICT`、`action=not_projected`、`session_state=current_undecidable`、`first/current` 原文保留）；不转发冲突事件；
   - 不同 id/seq 的重复 terminal 保持 `bridge.post_terminal_event`（不误报冲突）。
2. **BP-7 不改产品语义**：只补测试/证据（旧链回归 + compat/native 对账）。
3. **BP-8 对账不改产品语义**：测试覆盖 K2C=0、缓存可失效、错误码一致、静态无第二表。

### 2.1 替代方案与否决

- 在 adapter `_map_v1_event` 前置冲突检测：**否决**（adapter 非本叶写面）。
- 新增 `/api/.../reconcile` 路由：**否决**（冻结表不动；无消费者需求）。
- 只在测试里断言、不落产品机制：**否决**（8d 要求显式升级，不能只写纸面判据）。

### 2.2 风险评估

- 现有 BP-3 用例：仅行为变化点 = 同 id/seq 冲突时由 `post_terminal_event` 改 `compat_native_conflict`；现有用例均为不同 id/seq 或不带 terminal 的 post-terminal，预期不受影响（回归验证）。
- tracker 内存：描述符 dict 仍受 `_BP3_MAX_TRACKED_SESSIONS` 有界约束。

## 三、实现步骤（待执行）

- [ ] 改前证据：保存桥 sha256 + 红先证（红跑）
- [ ] `u0_http_bridge.py`：新增 `_BP8_CONFLICT_*` 常量 + `_bp8_terminal_descriptor` + `_bp8_terminal_conflict_problem`；升级 `_Bp3TerminalTracker`
- [ ] 新增 `test_u0_bridge_compat_reconcile.py`（BP-7/8 GREEN + RED + 器械自检 + 静态扫描）
- [ ] F40 唯一入口：新增套件 + BP-2 套件 + BP-3 套件 + `test_u0_http_bridge.py` 回归
- [ ] 红先证两跑制 + 器械自检 + 证据九件套
- [ ] 回填本报告 §结果

## 四、预期效果 / 验证方式 / 回滚

- BP-7：旧链事件序列/文本/tool/消息/门控逐项机判；compat/native 同源对账一致。
- BP-8：K2C=0；无第二表（静态扫描）；缓存可失效（TTL=0 后重新读核）；错误码一致；同事件冲突显式升级。
- 回滚：删除 `_bp8_*` 与 `_Bp3TerminalTracker` 描述符改动即回到 BP-3 行为（`post_terminal_event` 不变）；旧消费者行为不变。

## 五、结果（已完成；未自闭合）

### 5.1 写面合规（收尾复核）

| 项 | 值 |
|---|---|
| 改前桥指纹 | 350946 bytes / sha256 `b132b17553c1f2d746a4a4111a5e4ce45e72092666791cf90769685a354e6fb4`（19:51:33） |
| 改后桥指纹 | 355911 bytes / sha256 `5a30ce852e29e78c390bb7ee0950dd426a93167db45aea8647877b621924bd2b`（20:09:05） |
| 未改（只读）adapter | 188615 bytes / sha256 `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708`（19:41:09，与开工前一致） |
| 新增测试 | `modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py` |
| **未写** | `u0_kernel_adapter.py`、`public/**`、`u0_bridge_standalone.py`、`modules/模块i_*`、dev/live、共享核/桥 |
| 是否触碰禁止写面 | **否** |
| 冻结表 | `_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 2 / `_dispatch` **未改**（本叶只改 `_Bp3TerminalTracker` 与新增只读 helper） |

### 5.2 实现（file:line）

文件：`modules/模块0_核适配层/u0_http_bridge.py`

| 符号 | 行 | 作用 |
|---|---|---|
| `_BP8_CONFLICT_TYPE` / `_BP8_CONFLICT_CODE` / `_BP8_CONFLICT_FIELDS` | `:3716` | 冲突帧类型 / code / 比较字段 |
| `_bp8_terminal_descriptor` | `:3721` | raw `session.terminal` 与 compat terminal-bearing `session.idle` 统一提取身份+事实（只读） |
| `_bp8_terminal_conflict_problem` | `:3757` | 同 event_id 或同 seq 且事实字段不一致 → 冲突描述 |
| `_Bp3TerminalTracker._mark_terminated` | `:3790` | 由 `str(event_id)` 升级为描述符 dict |
| `_Bp3TerminalTracker._first_terminal_event_id` / `_conflict_frame` | `:3799` / `:3821` | 兼容旧字段 / 冲突帧（双方原文 + `current_undecidable`） |
| `observe` / `observe_native` 终止分支 | `:3855` / `:3888` | 冲突优先于 post-terminal；不同 id/seq 仍 `bridge.post_terminal_event` |

### 5.3 F40 正式执行（唯一入口；120/300/30/30）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py --script-arg --out --script-arg test_reports/f701a/bp/bp78_20261116/run_bp78_02/BP78-COMPAT-RECONCILE --case-id BP78-COMPAT-RECONCILE `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py --script-arg --out --script-arg test_reports/f701a/bp/bp78_20261116/run_bp78_02/BP78-BP2-ROUTES-REG --case-id BP78-BP2-ROUTES-REG `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_projection.py --script-arg --out --script-arg test_reports/f701a/bp/bp78_20261116/run_bp78_02/BP78-BP3-PROJECTION-REG --case-id BP78-BP3-PROJECTION-REG `
  --script modules/模块0_核适配层/test_u0_http_bridge.py --case-id BP78-BRIDGE-REGRESSION `
  --evidence-dir test_reports/f701a/bp/bp78_20261116/run_bp78_02 `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref BP78-W10-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T121525Z_24176`**（现行有效） |
| counts | `PASS=4 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| exit_code | `0`；total wall 50.567s |
| `BP78-COMPAT-RECONCILE` | PASS；3.671s；**24 tests（14 GREEN + 10 RED）** |
| `BP78-BP2-ROUTES-REG` | PASS；4.201s；31 tests |
| `BP78-BP3-PROJECTION-REG` | PASS；3.663s；24 tests |
| `BP78-BRIDGE-REGRESSION` | PASS；38.986s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | adapter RSS ≤27.4MB；child ≤86.1MB；avail ≥12584.5MB；`orphans=[]` |
| 审批 | `approved_overrun=true` / `approval_ref=BP78-W10-20261116-whole300` |
| 九件套 | 四 case 齐（11 文件/case 含断言 JSON） |

> 运行沿革：`run_bp78_01`（`20261116T121318Z_1632`，同样 4/4 PASS，但器械自检因末条用例不触核而记录为空）→ **`run_bp78_02`（现行有效，器械自检全 true）**。`run_01` 保留为过程证据；`dev_smoke/` 为开发期直跑（非取证）。

### 5.4 红先证 / 器械自检

- `BP78-COMPAT-RECONCILE/bp78_assertions.json`：
  - **GREEN 14**、**RED 10**；`red_results[]` 逐条 `raised_assertion_error=true`；`red_non_tautological=true`。
  - RED 清单：`active_must_not_invent_sessions` / `cache_never_refreshes` / `conflict_must_escalate` / `error_maps_to_unknown` / `k2c_must_be_zero` / `legacy_message_oldest_first` / `legacy_terminal_pressed_to_idle_boolean` / `legacy_text_delta_duplicated` / `legacy_tool_frame_missing_call_id` / `static_scan_detects_synthetic_truth`。
  - **消融（手法 7，证明修复承重）**：`ablation_conflict_helper_is_load_bearing` —— 摘掉 `_bp8_terminal_conflict_problem` 后退回 `bridge.post_terminal_event`；还原后为 `bridge.compat_native_conflict`。
- 器械自检（`instrument_self_check` 全 true）：`status_request_seen` / `state_request_seen` / `message_request_seen` / `live_event_request_seen` / `scan_target_has_message_cache`。
- fake 核只按契约供数据（method/path/query），不镜像桥实现。

### 5.5 判据三值

| 判据 | 三值 | 依据 |
|---|---|---|
| **FC-BP-7（7a–7e）** | **PASS（契约级+回归，限离线）** | 旧事件整链/文本/tool/消息/门控 + compat/native 对账；BP-2/BP-3/桥回归全绿 |
| **FC-BP-8（8a–8e）** | **PASS（8d 机制 + 8b 静态扫描限桥文件；8a/8c/错误码契约级）** | K2C=0 / 无第二表 / 缓存可失效 / 冲突升级 / AEP 未越界（沿用 BP-2 断言） |
| 真实核运行期（terminal→idle、status.type、active stale、replay seq 起点、SSE 断流） | **UNDECIDABLE** | 无 live、不重启共享核/桥；交 INT / 通道 B |
| 跨源冲突路径的运行期可达性 | **UNDECIDABLE** | 当前 TX-MAP 单一 compat 输出使 adapter 侧先抑制 post-terminal；桥侧冲突升级为防御性（legacy/异常生产者可达） |

### 5.6 残余 / 未证明（如实）

| # | 残余 | 类型 | 去向 |
|---|---|---|---|
| 1 | `fetch_busy_session_ids` 谓词为 `type != "idle"`（`u0_kernel_adapter.py:1803`）；若真实核把 terminal 报 `type=terminal`，active set 会包含 terminal。本叶**禁写 adapter**，桥只能忠实投影核谓词 | 依赖/写面 | adapter owner（M2/TX）；真实核 status.type = **S4 UNDECIDABLE**，交 INT/通道 B |
| 2 | 桥 `_message_cache` / read-coalescer 仅 TTL 内存缓存；无 `cached_at_ms` 字段（BP-2 已登记 `source=kernel`），本叶证明可失效，不证明缓存年龄语义 | 设计/未观测 | S3 UNDECIDABLE；INT |
| 3 | 冲突升级落入 `bridge.compat_native_conflict` 流帧（非 HTTP 409，因冻结表不动、无新路由）；`code=BRIDGE_COMPAT_NATIVE_CONFLICT` | 设计取舍 | 若需 HTTP 面，需 M2 新增路由/契约（本叶无授权） |
| 4 | 真实核 terminal→idle / 是否短暂 busy / SSE 断流 / seq 起点 | 未观测 | **无 live**（叶边界）；INT / 通道 B |
| 5 | 无通道 B（MDLT） | 范围外 | 交 INT / 通道 B |
| 6 | `rules-6` 正式变更档不在本叶写面；本报告 §一~§五 为同构替代 | 流程 | **M2/PL 归档** |
| 7 | 预存在 `test_u0_blackbox` 38/42 漂移（与 BP 无关） | 预存在 | `_ROUTES` 表 owner / M2 |
| 8 | 静态审计若扩面到 adapter：TX-4A 新增 `view["terminal_confirmed"] = True`（`u0_kernel_adapter.py:3832`，TX 单一投影）会被旧 `audit_second_truth.py` H7 命中；属 adapter 写面（TX owner），本叶未改 | 范围/误报 | 审计规则 owner / TX；本叶静态扫描限桥文件 |
| 9 | `tasks.md` BP-8 行写「只写对账/审计/证据；不改核/桥实现」，本次**主线程委派显式授权**桥 `BP-7/8 兼容/对账/幂等段`（冲突升级机制）；实际仅改 `_Bp3TerminalTracker` 冲突分支（无新路由/无持久化） | 授权口径 | 已按委派执行；如 PL 认为越界，回滚 `_bp8_*` + tracker 描述符改动即可（不影响旧消费者） |

### 5.8 台账（task_id 逐字；未见即不可判定）

| 节点 | actual agent id | 说明 |
|---|---|---|
| BP-78（本叶） | **当前不可判定** | 本会话未见自身 `task_id`；由拉起方从 task 工具结果捕获并回填 |
| F40 adapter | 不适用 | `test_reports/_harness/test_entry_adapter.py`（唯一入口） |
| 上游 BP-2 / BP-3 | 见组级契约 §七/§九 | 只读消费其路由/投影与测试 |

### 5.9 边界句

**BP-7 / BP-8 完成（未自闭合）；BP 子支线未闭合；F701-a 未闭合；R14 未跑。** 本报告只证明「契约级 + 现有桥回归 + 红先证 + 消融 + 静态扫描（桥文件）」；不证明真实核运行期不丢字段/不断流/active 实时性。

