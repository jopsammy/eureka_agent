# 桥/内核线实现叶 第二轮修复报告（2026-12-17 事故后续）

- 角色：事故后续桥/内核线实现叶；全程按强制召回块显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch），未向下委派子节点。
- 约束遵守：未重启/终止任何进程；未写 `current-note.md`；未调 Homura；未改 `public/**`；未改 `.eureka/**`；未 git commit。
- 基线文档：`.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md`
- 复核报告输入：`test_reports/incident_20261217_restart_delegation/verify/independent_verify_report.md` §2.2 问题2/3/4
- 改动文件（仅如下）：
  - `modules/模块0_核适配层/u0_http_bridge.py`
  - `modules/模块i_EurekaProkaryon/session/router.py`
  - `modules/模块0_核适配层/test_bridge_tail_replay_filter_20261217.py`
  - `modules/模块0_核适配层/test_bridge_global_sse_tail.py`
  - `modules/模块i_EurekaProkaryon/session/test_redteam_20261217_tail_snapshot.py`

---

## 一、改动

### 问题2：移除桥生产 24h 年龄豁免

- `u0_http_bridge.py:6327-6357`
  - 删除 `_TAIL_REPLAY_MAX_AGE_MS = 24 * 3600 * 1000` 及 `_is_old_replayed_raw` 中 `age > _TAIL_REPLAY_MAX_AGE_MS -> False` 放行分支。
  - `_is_old_replayed_raw` 现仅保留：`tail_fresh` 为真且 raw dict 且 `appended_at_ms` 为合法 int 时，`age > 5000ms` 一律丢弃（无年龄上限豁免）。
- `u0_http_bridge.py:6334-6347`
  - `_NativeMappedEventStream.__init__` 新增 `connected_at_ms: Optional[int] = None` 显式注入建连时钟；生产调用不传时仍取 `int(time.time() * 1000)`，无放宽生产防线的后门参数。
- 测试夹具时钟对齐（`test_bridge_global_sse_tail.py`）：
  - `_HistoryPort._clock_ms` 由固定 `1_700_000_000_000` 改为当前墙钟 `int(time.time() * 1000)`。
  - 脚本核 `_raw_row`、400 回退处理器 `_row`、单会话夹具固定 `1_700_000_000_000` 改为请求/构帧时 `int(time.time() * 1000)`，不再依赖生产豁免。
- 新增用例（`test_bridge_tail_replay_filter_20261217.py`）：
  - `test_tail_fresh_stream_drops_over_24h_old_replayed_history`（48h 旧帧应丢弃）
  - `test_tail_fresh_connected_at_ms_injection`（显式注入建连时钟：旧帧丢弃、新帧放行）
  - 红证：实现前 48h 旧帧被透传（见 §二）。

### 问题3：内核 `event_tail_cursors_snapshot` fail-closed 覆盖 catch_up 失败 / 空投影但 durable 有会话

- `router.py:710-713`：新增 `_readmodel_catchup_failed`、`_readmodel_last_catchup_error` 健康状态。
- `router.py:2861-2871`：`_readmodel_catch_up` 捕获异常时置 `_readmodel_catchup_failed=True`；成功时清零。
- `router.py:2923-2945`：新增 `_durable_has_session_evidence()`——只读打开账本库查询 `SELECT 1 FROM event WHERE type='session.created' LIMIT 1`，返回 `True/False/None`（无法判定返回 `None`）。
- `router.py:4075-4093`：在 `rm_rows == []` 且内存 `_meta` 为空时：
  1. `_readmodel_catchup_failed` 为真 → `EUREKA_NOT_READY`（覆盖 catch_up 异常，含此前 `rounds>0` 场景）；
  2. `_readmodel_catchup_rounds == 0` → `EUREKA_NOT_READY`（保留既有）；
  3. `_durable_has_session_evidence() is not False` → `EUREKA_NOT_READY`（`True` = 空投影但 durable 有会话；`None` = 无法确认账本真为零会话，按 fail-closed 方向拒绝）。
  - 仅当 durable 账本确证无 `session.created`（`False`）才允许返回 `{}`，不误伤合法零会话系统。
  - 无法干净判定时按 fail-closed：探测失败/账本结构不可读均归入 `None` 并拒绝；说明见本节。
- 新增用例（`test_redteam_20261217_tail_snapshot.py`）：
  - `test_tail_snapshot_fail_closed_when_readmodel_empty_but_durable_has_sessions`
  - `test_tail_snapshot_fail_closed_when_catch_up_fails`
  - `test_tail_snapshot_allows_true_zero_sessions`

### 问题4：`tail_fresh=True` + prelude 组合

- `u0_http_bridge.py:12083-12091`：remembered 锚点 HTTP 400 回落 tail 分支显式清空 `auto_resume_cursors = []` 与 `resume_anchor_meta = None`，失效锚点的 prelude 补偿随锚点作废。
- `u0_http_bridge.py:6390-6400`：`aiter()` 的 prelude 消费路径新增 `_is_old_replayed_raw` 过滤（仅 `tail_fresh` 生效），作为 400 回落路径之外的第二层兜底，避免历史帧经 prelude 注入。
- 新增用例：
  - `test_bridge_tail_replay_filter_20261217.py::test_tail_fresh_prelude_does_not_inject_history`
  - `test_bridge_global_sse_tail.py::test_bridge_remembered_anchor_400_fallback_tail_clears_prelude`（直接覆盖 remembered 锚点 400 → 回落 tail → prelude 不调用/不注入；红证见 §二说明）。

---

## 二、红先证（实现前）

实现前运行新增测试（同一命令）：

```
D:\miniconda3\python.exe -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_redteam_20261217_tail_snapshot.py" "D:\eureka_agent\modules\模块0_核适配层\test_bridge_tail_replay_filter_20261217.py" -q
```

结果：**5 failed, 7 passed**（`test_bridge_global_sse_tail.py` 的 400 回落新用例为后补，红证由 `tail_fresh` prelude 单元红证与代码路径审计共同覆盖）。

红因逐条：
1. `test_tail_snapshot_fail_closed_when_readmodel_empty_but_durable_has_sessions`：`DID NOT RAISE ExecutionError`（旧逻辑 `rounds>=1` 且 `rm_rows=[]` 返回 `{}`）。
2. `test_tail_snapshot_fail_closed_when_catch_up_fails`：`DID NOT RAISE ExecutionError`（旧逻辑未跟踪 catch_up 失败，仅看 `rounds==0`）。
3. `test_tail_fresh_stream_drops_over_24h_old_replayed_history`：48h 旧帧被透传（旧 24h 豁免命中）。
4. `test_tail_fresh_connected_at_ms_injection`：`TypeError: unexpected keyword argument 'connected_at_ms'`（缺显式注入时钟）。
5. `test_tail_fresh_prelude_does_not_inject_history`：旧帧经 prelude 被透传（prelude 路径未过滤）。

注：`test_bridge_remembered_anchor_400_fallback_tail_clears_prelude` 在实现后补充并一次性通过；其断言 `prelude_calls == []` 直接验证 `_sse_flow` 400 回落分支清空 `auto_resume_cursors`。

---

## 三、实现后测试（原始数字）

1) 新增两文件定向复测（实现后）：

```
D:\miniconda3\python.exe -m pytest ".../test_redteam_20261217_tail_snapshot.py" ".../test_bridge_tail_replay_filter_20261217.py" -q
```

- 结果：**12 passed in 0.85s**（中间态）；补 400 集成用例后 bridge filter 单文件 **6 passed in 0.69s**，400 新用例单跑 **1 passed in 2.61s**。

2) 任务指定回归命令：

```
D:\miniconda3\python.exe -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_redteam_20261217_tail_snapshot.py" "D:\eureka_agent\modules\模块0_核适配层\test_bridge_tail_replay_filter_20261217.py" "D:\eureka_agent\modules\模块0_核适配层\test_bridge_global_sse_tail.py" -q
```

- 结果：**29 passed in 28.16s**（修前同命令为 22 passed；新增 7 用例：router +3、bridge filter +3、bridge global +1）。

3) 相关既有回归：

```
D:\miniconda3\python.exe -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_kernel_read_death_p0.py" "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_r15_e9_sse_longconn.py" -q
```

- 结果：**13 passed in 3.82s**（read_death 12 + r15_e9 1）。

4) 额外相邻回归（`_readmodel_catch_up` 账本签名门）：

```
D:\miniconda3\python.exe -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\readmodel\test_lfixp_d3_sig_gate.py" -q
```

- 结果：**3 passed in 0.49s**。

---

## 四、残余

1. **运行时生效未验证**：本轮未重启内核/桥，改动只在源码与测试层验证；实际运行进程仍为旧代码（按约束不重启）。端到端冷启动不再重放 20 会话 / 18 假 `subagent-start` 仍需重启后 MDLT/活测确认。
2. **fail-closed 精度权衡**：`_durable_has_session_evidence()` 仅探测 `event` 表 `session.created`；若账本库存在但表结构异常/只读探测失败返回 `None`，在「无 meta + 空 readmodel」下按 fail-closed 拒绝（可能误伤极端损坏库的只读降级），符合任务「无法干净判定时按 fail-closed 方向」要求。
3. **prelude 过滤的 fail-open 边界（既有）**：`appended_at_ms` 缺失/非 int 时 `_is_old_replayed_raw` 仍返回 False（放行），未在本轮改变；如需进一步收紧（fail-closed）需另行评估旧核/形状漂移兼容。
4. **时钟偏差**：建连时钟与 durable `appended_at_ms` 仍假设同机同钟；跨机/系统时钟回拨 >5s 可能误丢 live 帧或漏丢历史帧；本轮通过 `connected_at_ms` 显式注入解决夹具兼容，未引入生产时钟同步机制。
5. **复核问题1（丢弃帧不推进 anchor）与问题5（restored running）**：属上一轮已修/设计分叉残余，不在本轮任务范围，未改动。
6. **400 回落集成测试的覆盖面**：新增用例以 monkeypatch `_global_resume_prelude` 验证「清空 auto_resume_cursors」分支；未构造真实 `_tx_replay_raw_events` 缺口数据，真实 prelude 数据路径仍由既有 `test_bridge_prelude_no_duplicate_mapped_seq_gap_live` / `test_bridge_noheader_reconnect_race_gap_not_lost` 覆盖（均已通过）。
