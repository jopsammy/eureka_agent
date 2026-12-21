# R15 W1-E1 — 桥/适配 run 级终态作用域（证据包）

> 结论先行：**已闭合（本叶契约范围内）**。`_terminated` / `_terminal_compat_terminated` 均已改为 `(sessionId, runId)` 键；旧 run 不再吞新 run；`run_start_seq` 不可判定时不按 session 封口；同 run exactly-once 与单一 compat 输出保持；三套指定回归全绿。
> 未闭合项见 §7（其中 1 项为**既有** TX-7 schema 漂移，不属本叶写面）。

## 1. 假设 → 证据（file:line）→ 判定

| # | 假设（可证伪） | 证据 | 判定 |
|---|---|---|---|
| H1 | 适配层终止登记以 session 为键，投影过 terminal 后**任意**事件被丢 | `u0_kernel_adapter.py:2684-2692`（旧：`session_id in _terminal_compat_terminated -> return []`；登记点旧 `:2598` / `_terminal_compat_mark` 旧 `:2413-2419`） | 成立（主病灶） |
| H2 | 桥 tracker 以 session 为键，同 session 后续事件一律抑制且诊断帧无 run 维度 | 旧 `u0_http_bridge.py:3884/3890/4005/4014/4040/4048` | 成立 |
| H3 | BP-4 run 起点在 `send_prompt` 返回后才登记，await 期间新 run 事件会归到上一 run | 旧 `u0_http_bridge.py:4568-4570`；捕获在 `:4559-4567` | 成立（时序窗口） |
| H4 | 事件无 seq 时 run 身份不可判定；按 session 封口 = fail-open 反向（静默吞） | 契约 D；`_bp2_event_seq`（`:3365-3370`）；`_terminal_compat_seq`（`u0_kernel_adapter.py:2539-2545`） | 成立（必须放行） |
| H5 | 回放会把旧 run terminal 重放；用「当前 run 起点」封口会封掉新 run 实时事件 | `u0_http_bridge.py:6045-6063`（native replay） | 成立（需 `seq <= run_start` 归上一 run） |

作者意图：旧逻辑意图是「防同一终止二次投影」（注释 `u0_http_bridge.py:3878-3880`、`u0_kernel_adapter.py:2623-2624`），键退化为 session 是缺陷，不是设计。

## 2. 改动清单（文件 + 行范围）

### `modules/模块0_核适配层/u0_http_bridge.py`

- `:3875-3896` 新增 `_bp3_run_scope(session_id, event)`：run 身份 = 事件 `seq > _bp4_run_start_seq_get(sid)`；否则 None（不可判定）。
- `:3898-4107` `_Bp3TerminalTracker`：
  - `_terminated` 键 = `(session_id, run_id)`；新增 `_terminal_ids`（bounded，按 `terminal_event_id` 去重）。
  - `_post_terminal_gate`（`:3975-4009`）：run 可判定 -> 同 run 后续事件抑制；run 不可判定 -> 只按 terminal id 去重（契约 D），不同终止事件放行（契约 C）。
  - `_post_terminal_frame` / `_conflict_frame` 增加 `runId`（可为 null）；诊断帧保留 `first_terminal_event_id`。
- `:4175-4183` `_bp4_install_run_scope_provider()`：桥在加载后把 `_bp4_run_start_seq_get` 注入适配层（单向依赖，无循环 import）。
- `:4644-4662` `_handle_send_prompt`：`_bp4_run_start_seq_record` 移到 `send_prompt` **之前**（关闭 await 窗口）。

### `modules/模块0_核适配层/u0_kernel_adapter.py`

- `:2389-2393` `_terminal_compat_terminated` 键改 `(session_id, run_id)`；新增 `_terminal_compat_terminal_ids`（bounded）与 `_run_scope_provider`。
- `:2416-2441` 新增 `_set_run_scope_provider` / `_terminal_compat_run_id`（provider 缺失或 seq 不可判定 -> None）。
- `:2443-2478` `_terminal_compat_reset` / `_terminal_compat_mark` 适配 run 键与 bounded id 去重。
- `:2607-2620` `_map_terminal_compat`：同一 `terminal_event_id` 不重复投影（run 不可判定时的 exactly-once）。
- `:2684-2692` `_map_v1_event` 门：仅当 `(session, runId)` 命中才抑制；不可判定不封口。

### 测试

- 新增 `test_r15_run_scope_terminal.py`（13 用例 + `--red-before` 消融红先证）。
- 最小适配 3 个既有套件中钉「session 一律封口」旧缺陷契约的用例（必然连带论证见变更档 §五）：
  - `test_u0_terminal_mapping.py::test_post_terminal_events_not_projected`（无 seq/busy 必须放行）。
  - `test_u0_bridge_terminal_projection.py`：`setUp` 增加 BP-4 复位；5 个同-run 用例显式登记 run 起点 0。
  - `test_u0_bridge_compat_reconcile.py`：`setUp` 增加 BP-4 复位；`test_green_duplicate_different_event_is_not_conflict` 显式登记 run 起点 0。
  - 无任何断言被放宽：同 run 的 exactly-once / 诊断帧字段断言保持并加强（断言 `runId`）。

## 3. 红先证（两跑制 / 手法 7 消融）

消融方式：把 run 维度消融回常量键（`_bp3_run_scope -> ""`、`_terminal_compat_run_id -> ""`），即**修复前 session 级语义**；对同一批新断言期望 `AssertionError`。

- RED：`red/red_before.json` — 3/3 断言抛 `AssertionError`，`red_non_tautological=true`
  - `red_new_run_busy_swallowed`（A-1 形态）
  - `red_unknown_run_sealed`（C-10 形态）
  - `red_adapter_new_run_swallowed`
  - 器械自检：`run_scope_hit_count=2`、`run_start_read_count=2`、`observation_occurred=true`
- GREEN：`green/green_summary.json` — 13/13 通过，同断言在同一文件 `RunScopeTerminalGreen`
  - `tests_run=13`、`failures=[]`、`errors=[]`

> 说明：消融复现的是「run 维度不存在」这一修复前**语义**，不是重新执行旧二进制；按 popper-sword-coding 手法 7（变因对照/消融）登记为 RED 基线。

## 4. 回归（F40 唯一入口）

| 套件 | 命令（F40 case） | 结果 |
|---|---|---|
| `test_u0_terminal_mapping.py` | `regress_mapping` | Ran 13 / OK（green_count=13） |
| `test_u0_bridge_terminal_projection.py` | `regress_projection` | Ran 24 / OK |
| `test_u0_bridge_compat_reconcile.py` | `regress_reconcile` | Ran 39 / OK |
| `test_u0_bridge_run_start_seq.py`（时序改动守护） | `regress_runseq` | Ran 6 / OK（red 反事实 7/7） |
| `test_u0_terminal_consumer_contract.py`（附加） | `regress_consumer` | **4/5 FAIL — 既有漂移**，见 §7-3 |

本地直跑补充：`test_u0.py` 77/77 OK、`test_u0_bridge_terminal_routes.py` 31/31 OK。

## 5. 器械自检数字（GREEN）

```json
{"post_terminal_frame_count": 3,
 "post_terminal_frame_run_ids": ["rs0", null, "rs0"],
 "run_scope_hit_count": 3,
 "run_start_read_count": 1,
 "provider_present": true,
 "observation_occurred": true}
```

RED：`run_scope_hit_count=2`、`run_start_read_count=2`、`observation_occurred=true`（动作确实发生才报红）。

## 6. time_wall / 资源

- F40 run1：`total_wall=22.352s`，7 case 全在 120s case 墙内；run2：`total_wall=4.177s`（red+green）。
- 单案最长 5s 级（projection/reconcile）；无 TIMEOUT / STALL / wall_violation。
- 资源：child RSS 峰值 53.84MB（<1GB）；系统 avail 最低 10168.5MB（>6144MB）。
- 清理：`cleanup.json`；全部 case 自然退出、`orphans=[]`；未启动 dev、未触碰共享核/桥端口。

## 7. 未闭合项 / 需中层裁决

1. **非桥驱动 run 的起点过期**（残余风险）：若某 session 的新 run 不经桥 `send_prompt`（直连核），provider 仍是上一次桥登记值，事件可能被旧 run 作用域抑制。产品面 prompt 均经桥，当前接受；需裁剪则属新契约，不在本叶。
   - 选项：A 接受现状（记录）；B 由核事件侧推断 run 起点（新契约，另叶）；C 对 `session.status busy` 永不抑制（放宽）。
2. **seq 缺失事件的跨 run 归属**：按契约 D 放行（可能多投影一条旧 run 迟到事件）；不静默吞。
   - 选项：A 接受（契约 D 原文）；B 为无 seq 事件加第二判定源（需核契约）。
3. **既有 TX-7 schema 漂移（非本叶引入）**：`regress_consumer` 的 `G-schema_projection_consistent` 失败——public `terminal_view` 1.1.0 的 `view_props` 含 `run_start_seq`，而 adapter TX 投影字段集不含（该字段由桥 `/state` 出口 additive 写入，`u0_http_bridge.py:5366-5371`；BP-4 于 2026-11-17 落地，早于本叶）。本叶按约束未改 adapter TX 字段集。
   - 选项：A 归 BP-4/契约支线修复；B 由中层授权本叶追加 adapter 投影字段（超出本叶约束，需改契约边界）。
4. **`/state.run_start_seq` 可见性提前**：预登记后，prompt 受理前 `/state` 即可见新起点（事件侧需求）。语义差异需确认可接受。
   - 选项：A 接受（新 run 以「已发出」为准）；B 拆分「事件侧起点」与「/state 展示起点」两登记（增加复杂度）。

## 8. 证据索引

- `red/red_before.json`、`red/*.log`
- `green/green_summary.json`、`green/r15_run_scope_assertions.json`、`green/*.log`
- `regress/*.log`（含 mapping 的 `mapping/txmap_result.json`、runseq 的 `runseq/bp4_runseq_assertions.json`、consumer 的 `consumer/*.json`）
- `f40/run1/<case>/`、`f40/run2/<case>/`（九件证据：result / time_wall / preflight / cmd / stdout / stderr / progress / resources / orphans）
- `cleanup.json`
