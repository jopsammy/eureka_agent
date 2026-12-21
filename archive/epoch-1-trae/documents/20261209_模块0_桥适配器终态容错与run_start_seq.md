---
timestamp: "2026-12-09 00:00:00"
issue_id: "模块0-20261209-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_terminal_failed_tolerance.py"
affected_modules: ["模块0"]
---

# 模块0 · 桥/适配器终态容错与 run_start_seq

> 事故修复 WP1 叶：桥/适配器终态容错 + run_start_seq 读面容错。只改
> `modules/模块0_核适配层/**`，不改 `public/**`、不改 `modules/模块i`、不改 cherry。

## 第一章 问题分析

### 问题现象

- 核真实发出 `reason=failed, error_code=null, cause=run_failed` 的 `session.terminal`
  事件（GN-004 与 root 两个会话均复现）。
- 适配器把这一**可读的 failed 终态**判成不可读：
  - durable terminal 事件路径 `_tx_terminal_event_from_raw`（`u0_kernel_adapter.py:4398-4403`）
    在 `reason=="failed"` 且 `error_code` 非字符串/不匹配 `_TERMINAL_ERROR_CODE_RE`
    （`^TX_[A-Z_]+$`）时 `raise _fail(...)` → `TerminationError("TX_UNAVAILABLE")`。
  - `/state` 原生视图校验路径 `_tx_validate_terminal_view`（`u0_kernel_adapter.py:4752-4754`，
    由 `_tx_validate_state_view:4865` 委派、`fetch_session_state:5237-5239` 调用）在
    `status=="failed"` 且无非空 `error_code` 时追加 error → `fetch_session_state` 抛
    `TX_UNAVAILABLE`。
- 后果：durable terminal 帧无法下发主进程 → 回合悬挂；`/state` 对账 503；
  prompt 前置 `fetch_session_state` 捕获 `run_start_seq` 失败（`u0_http_bridge.py:7494-7502`
  记 `[WARN] run_start_seq 解析失败 ... TerminationError: TX_UNAVAILABLE`）。

### 影响范围

- 模块0（核适配层）durable 终端投影与 `/state` 读面、桥 prompt 前置 run 起点捕获。
- 仅影响「failed 终态缺合法公开错误码」这一非法入参形态；合法形态不受影响。

### 根因分析

核侧 failed 终态未附 `TX_*` 错误码（`error_code=null`）。适配器契约校验按
**严格 fail-closed** 处理：缺失/非法码一律判不可读。但 failed 终态本身是**可读且合法**
的（reason 已明确为 failed），把「无法判定具体失败原因」错判成「终态不可读」——语义错配：
缺的是**具体错误码**，不是**终态可读性**。正确语义 = 合成公开码 `TX_UNAVAILABLE`
（其本义即「无法判定 / retryable」，且已在合法错误码集合 `_TERMINAL_RETRYABLE_CODES`
与 `_TERMINAL_ERROR_CODE_RE` 接受域内，无需改 public 契约）。

## 第二章 修复方案

### 方案描述

新增共享规范化 helper `_normalize_failed_error_code(container, *, session_id, source, failed_key)`：

- 仅当 `container[failed_key] == "failed"` 且 `error_code` 为 null/空/非法（不匹配 `TX_*`）时，
  填 `TX_UNAVAILABLE`；**保真** `reason`/`status`=failed、`cause` 原样保留（不伪造失败原因）。
- `error_code` 已是合法 `TX_*`（如 `TX_FENCED`）→ 不覆盖；`reason`/`status != failed`（如 completed）
  → 不动（保持 `None`）。
- 合成时记录一条明确日志（`logger.warning`），含 `session_id / 原始 error_code / cause / source`。
- 返回是否发生合成（便于测试与遥测）。

在两条路径的**校验前**调用同一 helper（避免两处漂移）：

1. durable 事件路径：`_tx_terminal_event_from_raw`（`error_code` 校验前，`failed_key="reason"`）。
2. 视图校验路径：`_tx_validate_terminal_view` 入口（`failed_key="status"`），
   `_tx_validate_state_view` 经其委派自然生效（原生 `/state` 与 compat 投影均覆盖）。

### 替代方案

- 改 public 契约放宽 failed 允许空码：否决——契约应保持「failed 必须带码」的强约束，
  容错应在适配器侧合成合法码，不改冻结契约。
- 在 `fetch_session_state` 单点 try/except 吞异常：否决——会掩盖真实不可读，且不透传到
  durable 帧路径，且不修复 `_tx_validate_terminal_view` 直接调用方。

### 风险评估

- 合成仅作用于「failed 且缺合法码」，对 `completed/interrupted`、`failed 已有合法码` 零影响。
- `run_start_seq` 语义不变：不改 `_resolve_run_start_seq`（其本身为纯函数、unknown→None，
  不调用终端解析）；修复后上游 `fetch_session_state` 不再 503，前置捕获恢复。
- 不改 public、不新增公开错误码。

## 第三章 实现步骤

- [x] 1. `u0_kernel_adapter.py`：新增 `_normalize_failed_error_code` helper（含日志）。
- [x] 2. `_tx_terminal_event_from_raw`：`reason=="failed"` 分支在校验前调用 helper（`failed_key="reason"`）。
- [x] 3. `_tx_validate_terminal_view`：入口在 `status=="failed"` 时调用 helper（`failed_key="status"`）。
- [x] 4. `test_u0_terminal_failed_tolerance.py`：新增 RED/GREEN 测试（事件 + 视图各一路 + 回归）。
- [x] 5. 核对 `u0_http_bridge.py` run_start_seq 链（`_resolve_run_start_seq` 纯函数、unknown→None），
      确认无需代码改动，仅由适配器修复解除上游 503。

## 第四章 预期效果

### 验证方式

- RED（修前）：`test_u0_terminal_failed_tolerance.py` 中对 failed 缺码事件调用
  `_tx_terminal_event_from_raw` 抛 `TerminationError(code=TX_UNAVAILABLE)`；
  failed 缺码 state 视图 `_tx_validate_state_view` 返回 `status=failed 必须带 error_code`。
- GREEN（修后）：同一事件映射为 `reason=failed, error_code=TX_UNAVAILABLE` 合法 V2 事件；
  同一 state 视图校验返回空 errors、`terminal.error_code==TX_UNAVAILABLE`。
- 回归：`reason=completed` → `error_code is None`；`reason=failed, error_code=TX_FENCED`
  原值保留。

### 回滚方案

回滚 `u0_kernel_adapter.py` 中 helper 与两处调用即可恢复原 fail-closed 行为；
测试文件独立、无副作用。

## 结果

### 代码改动（file:line + 语义）

- `u0_kernel_adapter.py:4289-4322` 新增 `_normalize_failed_error_code(container, *, session_id, source, failed_key)`：
  failed 且 error_code 缺失/非法 → 填 `TX_UNAVAILABLE` 并 `logger.warning` 遥测；否则原值不动，返回是否合成。
- `u0_kernel_adapter.py:4434-4443` `_tx_terminal_event_from_raw`：`reason=="failed"` 分支在 `error_code`
  校验前调用 helper（`failed_key="reason"`，`source="terminal_event"`），保真 `reason=failed` 与 `cause`，
  后续严格校验防回归（HELPER 后仍保留原 `TX_*` 检查）。
- `u0_kernel_adapter.py:4617-4626` `_tx_validate_terminal_view` 入口：`status=="failed"` 时调用同一 helper
  （`failed_key="status"`，`source="state_view"`）；`_tx_validate_state_view` 经其委派自动覆盖原生 `/state`
  与 compat 投影两条子路径。
- `u0_http_bridge.py`：**无代码改动**。核对结论：`_resolve_run_start_seq`（`u0_http_bridge.py:6628-6643`）
  为纯函数，任一侧 unknown→取另一侧、皆 None→None，不调用终端事件解析；`_run_id_for_session:5649-5652`
  对解析异常/None 一律返回 None（不可判定，不封口）；`_handle_native_session_state:8446-8458` 对
  `run_start_seq` 缺失/None 回退 BP-4，不 fail-closed。pre-fix 的 `[WARN] run_start_seq 解析失败` 根因
  是上游 `fetch_session_state` 因 failed 缺码 503，本次适配器修复即解除，故桥侧无需改。

### 测试命令与关键输出

RED（修前，GREEN 断言未过 = 缺陷可红；`python -m pytest modules/模块0_核适配层/test_u0_terminal_failed_tolerance.py -q`，1.18s）：

```
FF.....
FAILED ...::test_event_failed_null_code_synthesized_to_unavailable
  TerminationError: TX_UNAVAILABLE: reason=failed 时 error_code 必填且形如 TX_*
FAILED ...::test_state_view_failed_null_code_normalized_and_valid
  AssertionError: 校验仍有错误: ['status=failed 必须带 error_code']
2 failed, 5 passed
```

GREEN（修后，同一命令，0.80s）：`7 passed in 0.80s`。

覆盖：事件路径合成（failed/null→TX_UNAVAILABLE）、视图路径合成且校验通过；回归=completed 保持 None、
failed 带 TX_FENCED 原值保留（事件+视图各一）；run_start_seq unknown→None 不抛异常、monotonic max。

### 相邻回归（命令 + 结果）

- `python -m pytest modules/模块0_核适配层/test_u0_bridge_run_start_seq.py -q` → **6 passed**（5.65s）。
- `python modules/模块0_核适配层/test_u0_terminal_adapter.py --out <temp>` → **`{"verdict": "PASS", "red": "31/31", "green": "34/34"}`** RC=0。
- `test_u0_bridge_terminal_projection.py` 单跑：修后 `2 failed, 22 passed`；**修前基线逐字节相同**
  （临时移除两处调用后同跑复现 `2 failed, 22 passed`）→ 与本次改动无关，属既有用例顺序/全局态耦合
  （`test_green_post_terminal_not_projected` / `test_red_duplicate_terminal_double_idle`；单跑该两例即 2 passed）。
- `test_u0_bridge_terminal_routes.py` 单跑：修后 `2 failed, 31 passed`；**修前基线相同**
  （`test_green_no_bridge_aggregation_or_aep`：`/api/session` 期望 404 实际 200 内核透传；
  `test_green_sse_confirmed_empty_backlog_ok`：`httpx.ReadTimeout`）→ 与本次改动无关（路由行为/SSE 时序）。
- `test_u0_http_bridge.py`：`5 failed, 74 passed`，失败全部落在 `TestHealthzB7Contract`
  （healthz B7 状态文件解析 `JSONDecodeError`）→ 与终端/error_code 正交，属既有/环境面。

### RED/GREEN 对照结论

事件路径与 `/state` 视图路径均在修前可红、修后转绿；回归与相邻 adapter 契约全绿；残余失败均经
「修前 remove 调用」逐字节复现证明为改动前既有、与本 WP1 无关。

### 残余风险 / 未闭合项（三值）

- **已闭合**：failed 缺码合成（事件路径 + `/state` 视图路径）、completed/带码回归、run_start_seq unknown 不 fail-closed。
- **未闭合（非本 WP1 责任，登记）**：`_tx_validate_terminal_view` 归一为**就地写回**（validator 具副作用），
  当前所有调用方均为本地可写 dict，安全；若未来有人以「只读视图」直接调用该 validator 需注意。
- **当前不可判定**：`test_u0_bridge_terminal_projection` / `_routes` / `_http_bridge` 的既有失败其真实根因
  （顺序耦合、SSE 时序、B7 状态文件）未在本 WP1 范围内归因，仅证明「非本改动引入」。

### 子节点

本 WP1 叶未再拉起任何子节点，无 task_id 需登记。

---

## s0601 下游同步（2026-12-10，契约 1.2.0）

### 上游契约（Geass 已直接落盘，本叶只读）

- `public/schema/terminal/terminal_event.schema.json` → `$id` **1.1.0**，
  `error_code.pattern = "^(TX_[A-Z_]+|model_[a-z0-9_]+)$"`。
- `public/schema/terminal/terminal_view.schema.json` → `$id` **1.2.0**，同一 pattern。
- `public/schema/terminal/session_state_view.schema.json` → `$id` **1.2.0**，内嵌 terminal-view `$ref` 升至 1.2.0。
- `public/schema/terminal/CHANGELOG.md`：1.2.0 MINOR（2026-12-10）。
- `terminal_error.schema.json` 20 码 enum 与 `terminal_error_codes.json` codes 未变（`model_*` 不是桥错误码）。

### 下游适配改动（仅 `modules/模块0_核适配层/**`）

- `u0_kernel_adapter.py:3897` `_TERMINAL_ERROR_CODE_RE`：`^TX_[A-Z_]+$` →
  `^(TX_[A-Z_]+|model_[a-z0-9_]+)$`（与 public 1.2.0 同源，注释指向 s0601 1.2.0）。
- `_normalize_failed_error_code:4310` / 事件严格校验 `:4440` / 视图校验 `:4725` 共用同一正则：
  `model_credential_missing` 等合法 `model_*` **保留原码**（不再合成）；`model-` / `foo_bar` / 空串
  / `null` 仍**合成 `TX_UNAVAILABLE`**（非法码不透传）。
- helper 逻辑与两路调用点（事件 + `/state` 视图）**未回退**，继续共用。
- 同步更新两处错误提示文案为「TX_*/model_*」（`:4441`/`:4725` 表述，非判据变更）。

### 新增/扩展测试（红先证）

- `reason=failed, error_code="model_credential_missing"` → 事件/视图均保留（修前 RED：被合成为 `TX_UNAVAILABLE`）。
- `reason=failed, error_code=null` → 仍合成 `TX_UNAVAILABLE`。
- `reason=failed, error_code="model-"` / `"foo_bar"` → 合成 `TX_UNAVAILABLE`（非法码不透传）。
- 旧 `TX_UNAVAILABLE` / `TX_FENCED` / `completed→None` 行为不变。

### 残余风险

- 主进程 `mapKernelTerminalFailure` 目前仅识别 `model_credential_missing`；其他 `model_*` 会落到
  generic failed 分支——属主进程侧下游，未在本 WP1（模块0 适配层）范围内。

### 测试结果（s0601 1.2.0 同步）

- RED（临时回退正则 `^TX_[A-Z_]+$`）：`test_event_failed_model_code_preserved` /
  `test_state_view_failed_model_code_preserved_and_valid` **2 failed**——
  遥测 `original_error_code='model_credential_missing'` 被合成 `TX_UNAVAILABLE`（缺陷可红）。
- GREEN（恢复 1.2.0 正则）：`python -m pytest modules/模块0_核适配层/test_u0_terminal_failed_tolerance.py -q`
  → **13 passed**（含 model_* 保留 / null 合成 / `model-`+`foo_bar` 合成 / 旧 TX 不变 / 原有回归）。
- 相邻回归：`test_u0_terminal_adapter.py --out <tmp>` → **`{"verdict":"PASS","red":"31/31","green":"34/34"}`**；
  `test_u0_bridge_run_start_seq.py` → **6 passed**。
