# BP-RUNSEQ（F701-a W17 / I-1=1C）桥侧 `run_start_seq` 生产填充 · 证据

- 叶：`BP-RUNSEQ`（桥侧生产填充；不写 public / 不改 adapter / 不改 `/active`）
- 日期：2026-11-17
- 实现文件：`modules/模块0_核适配层/u0_http_bridge.py`
- 测试文件：`modules/模块0_核适配层/test_u0_bridge_run_start_seq.py`
- 契约来源：public `session_state_view` / `terminal_view` 1.1.0（Geass，
  `test_reports/f701a/s0601_w17_run_start_seq/**`）

## 1. bridge sha256（before → after）

| 阶段 | sha256 |
|---|---|
| before（W16 BP-7D-MODEL 基线 `5EDF4381…`） | `5edf4381d67af8eb877d162d0ab26df37da2c5fcbf309e9a5646474abf0beeda` |
| after | `26b22bffd3d01a0213fbfaba5445b80974579c8f558866c989a3ed62d74dda39` |

## 2. 路由数（不变）

- `_ROUTES` = **42**（`test_u0_blackbox.py` 的 42 红线 PASS）
- `_BP2_NATIVE_ROUTES` = **2**（`/state`、`/active` 未新增/未改）

## 3. 红先证（pre-fix，经 F40 唯一入口）

- run：`red_evidence/`（`summary.json`：FAIL；case `20261116T234311Z_1980` 首跑为
  审批门 BLOCKED（whole=300s 无审批，exit 2，未 spawn），随后按 ≤120s 全墙重跑）
- 红形态（stderr 原文）：
  - `KeyError: 'run_start_seq'`（prompt 后 `/state` 无字段，新 prompt 不更新）
  - `AttributeError: ... has no attribute '_bp4_state_seq_value' / '_bp4_run_start_seq_record'`
  - 无 prompt 历史时 `'run_start_seq' not found`（消费侧 unknown 不可用）
- 归因：缺字段 / 缺登记 API 属桥生产面缺口；同时证明测试判据对「字段缺失」有区分力
  （非恒真）。

## 4. 绿证（post-fix）

- run：`green_evidence/`（`summary.json`：PASS 1/1，`20261116T234420Z_19168`，
  wall 2.083s；`green/bp4_runseq_assertions.json`）
- 绿判据：
  - G1 首次 prompt 捕获 `last_event_seq=7` → `/state` 顶层 7 + `terminal.run_start_seq` 7
    （schema 1.1.0 Draft-07 校验通过；fake 核实收 prompt 1 次 / state 2 次）；
  - G2 第二个 prompt（核 seq 12）→ 12（旧值 7 不沿用）；
  - G3 无 prompt 历史 → 顶层与 terminal 均 `null`（非 0）；
  - G4 prompt 前 `/state` 500 → `run_start_seq=null` 且 prompt 仍 200；核随后报告 7
    也不补填（不伪造）；
  - G5 `last_event_seq` 缺失 → `state_seq` 回退；两者皆缺/非法 → `None`（单元级）；
  - G6 map 上限 10000、最旧逐出、`None` 覆盖旧值、reset 清空。
- 器械自检：`red_non_tautological=true`（7 条反转断言均实际抛 AssertionError）；
  `instrument_self_check.state_request_seen / prompt_request_seen` 均 true。

## 5. 回归（经 F40 适配器）

| 批次 | 套件 | 结果 |
|---|---|---|
| `regression_state/` | `test_u0_bridge_terminal_routes.py` / `test_u0_bridge_terminal_projection.py` / `test_u0_bridge_compat_reconcile.py` | PASS 3/3（`20261116T234425Z_30096`，4.757s） |
| `regression_routes/` | `test_u0_http_bridge.py` / `test_u0_blackbox.py` / `test_f28_route_coverage.py` | PASS 3/3（`20261116T234433Z_21328`，36.223s） |

## 6. 残余（未由本叶闭合）

1. **无 prompt 历史 / 桥重启**：内存 map 丢失 → `null`（unknown，契约允许）；桥重启后
   直到下一次 prompt 前不恢复该 run 起点（未做持久化 / 未从消息历史反推）。
2. **直连模块i `/state`**：生产填充只在桥；不经桥的 `/state` 消费面无 `run_start_seq`。
3. **adapter compat 投影 `last_event_seq` 缺 seq 时填 0**：桥按其为有效起点（无法区分
   「真 0」与「未知」）；桥不猜，登记为契约侧口径残余。
4. **capture 与 send 之间的极小窗口**：run 起点取 send 前最近 seq（≤ 实际起点）；旧 fact
   的 seq 更容易 `>= run_start_seq`，因此**更少**判 stale（假 active 窗口变窄）——方向
   与“保守判 stale”相反，非缺陷但不得据此宣称安全。
5. **prompt 失败不覆盖**：`send_prompt` 抛错时不登记（保留上一 run 起点）——语义可辩护
   （无新 run），但属 SOFT，待组长/人类接受或改判。
