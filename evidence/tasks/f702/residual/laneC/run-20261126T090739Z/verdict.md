# F702 残差收尾叶 C · R-4 / R-9 / R-1-b 判定（待独立复核）

> 判定 owner = 残差收尾叶 C（实现者同行）**≠ 独立复核方**；本文件不构成点闭合。
> 证据根：`test_reports/f702/residual/laneC/run-20261126T090739Z/`（MANIFEST 见同目录 `MANIFEST.md`）。
> 写面：`u0_kernel_adapter.py`（T-adapter）/ `session/execution.py`（T-exec）/ `session/model_runner.py`（T-modelrunner，未改）+ 测试。
> **未写 `public/**`；未写 EAS（见 `meta/eas_observation.md`）。**

---

## 1) R-4 — `/state` 终态 e2e 时延

### 根因（P0 定位）

`fetch_session_state`（compat `/state` + `state=terminal`）→ `_tx_state_from_compat` →
`_tx_find_terminal_event` → `_tx_replay_raw_events`。该 SSE 回放循环**只在**
`asyncio.wait_for(next_line, timeout=_TERMINAL_REPLAY_IDLE_S=0.5)` 超时 / 流结束 / 截断时退出；
终态事件到达后仍空等最多 **0.5s** 才 break ⇒ 每次终态 `/state` 固定多付 ~0.5s。稳态 0.51s 即由此主导。

### 改法（不破 A1/R15）

- `_tx_replay_raw_events(..., stop_on_type=None)`：追加到目标 type 的首帧后立即 break；`saw_data_line=True` ⇒ `drained=True`（不误报不可判定）。
- `_tx_find_terminal_event` 传 `stop_on_type="session.terminal"`。
- `replay_session_events`（R15 run 作用域 / 空洞检测）**不传** ⇒ 全量读语义逐字不变。
- 回退开关 `EUREKA_TX_REPLAY_STOP_ON_TERMINAL`（默认开；`0/false`=旧固定窗口）。

### A/B（隔离核 23453 + 专用桥 8809，offset 53；真模型 deepseek-flash；n=12 会话；每会话 2 次 warm）

| 指标 | before（开关 off） | after（开关 on） | 变化 |
|---|---|---|---|
| steady p50 | **525.092ms** | **29.722ms** | **−94.3%** |
| steady p95 | **542.976ms** | **32.897ms** | **−93.9%** |
| steady min/max | 511.110 / 543.121 | 6.789 / 33.256 | — |
| 冷首调（bridge 起后第一个 /state） | 2507.875ms | 1915.792ms | −23.6% |
| e2e 首调口径 p95（冷+每会话首调, n=13） | 2507.875ms | 1915.792ms | 冷主导（见残差） |

- **结论**：固定 0.5s 回放等待已去除，稳态 p95 543→33ms。之前 L1 报的 `p95=2007.95ms` 实为**冷首调**主导（n=21 的最近秩 p95≈最大样本），非固定窗口稳态；改后稳态实质达标，冷首调残差单列（见 §5）。
- **A1 回归**：两臂 12/12 会话均经核 `/api/session/{id}/state` 收敛 `terminal`（r4_live 逐会话等 terminal）+ 全部 HTTP 200。
- **R15 run 作用域回归**：`replay_session_events` 不传 stop_on_type；新测试 `test_replay_session_events_unaffected` PASS；adapter 契约套件 34/34 GREEN。
- **未触 R15 冻结区**：未改 `u0_http_bridge.py`（mirror/stop-fresh 段）与 EAS 代码逻辑。

---

## 2) R-9 — E2 纯长写放大（字节预算自适应）

### 设计

- 保留首可见窗口 `start_ms=180 / start_chars=48`（不降 p50）。
- flush 改为**字节预算**：`buf_bytes >= EUREKA_DELTA_FLUSH_BYTES(默认 256 UTF-8 字节)` **或** `since >= flush_ms(120)`；
  字符触发 `flush_chars` 默认置 0（停用；显式 env/`delta_cfg` 仍可启用，兼容旧参数）。
- **单 turn 行数预算**：`max_delta_rows`（默认 8）；达到后停止流中 flush，剩余缓冲 finalize 一次（有界）。
- 新增 env：`EUREKA_DELTA_FLUSH_BYTES` / `EUREKA_DELTA_MAX_ROWS`；未设时用新默认。

### 两臂 n=21（long）+ short（同 E2-LIVE 装置；核 23453 + 桥 8809；offset 53）

| 指标 | delta 臂 | legacy 臂 | 判据 |
|---|---|---|---|
| 首可见 p50（锚 C′：TTFT→客户端首文本帧） | **195.8ms** | 509.2ms | **≤424.5 → PASS**（Δ −313.4ms） |
| 首可见 p95（C′） | 466.5ms | 866.4ms | — |
| 短回复额外 delta | **0**（10/10 单条形） | 0 | ≈0 → PASS |
| prereg 写放大（10 短 + 1 长，行/字节） | **+7.58% / +4.72%** | 基线 | **≤+10% → PASS** |
| 纯长单回合（21 长，行/字节） | **+71.43% / +31.02%** | 基线 | **>+10% → 未达**（见帕累托） |
| fencing `EUREKA_FENCING_STALE` | 0 | 0 | =0 → PASS |

- 短段 legacy 用 **kernel-only** 探针补测（桥被跨支线事故阻断，见 §4）：10/10 单条形、6 行/回合、~1804B；delta 短段同形 0 delta。
- 非恒真：delta 臂 C′ p50 ≤424.5 而 legacy 臂 509.2 >424.5（同运行路径对照）。机制级 RED/GREEN 见 `test_a1_model.py::test_delta_sink_*`（41 passed）。

### 帕累托表（写放大 × 首可见）——「纯长 ≤+10% 与 p50 ≤424.5 不可兼得」

| 方案 | prereg 行/字节 | 纯长 行/字节 | 首可见 p50（C′） | 结论 |
|---|---|---|---|---|
| P1 = 原 E2-LIVE（flush 96 字符，已实测） | +7.58% / +4.13% | +94.44% / +39.32% | 288.1ms | p50 PASS；纯长更差 |
| **P2 = 本叶 字节预算 256B（已实测，采纳）** | **+7.58% / +4.72%** | **+71.43% / +31.02%** | **195.8ms** | p50 PASS；纯长仍 >10%，但优于 P1 |
| P3 = 进一步提高 flush（如 1024B/行数预算 2，推算） | ≈+7.6% | ≈+50% 行 / ≈+~25% 字节 | 不变（≈196ms） | 纯长仍有 +50% 下限 |
| P4 = 关 delta（legacy 形态） | 0% | 0% | **509.2ms（>424.5 FAIL）** | p50 不达标 |

**下限论证（为何纯长 ≤+10% 不可达）**：
- legacy 每回合 6 行（created/user/status/part.text/assistant/terminal）。
- 早可见 + 「丢帧后仍可恢复全文」要求 `started + ≥1 早期 delta(首可见前缀) + ≥1 末段 delta(全文，因 A3 `mapTextEnd` 不带 text) + ended(全文快照，A4 丢帧兜底)`；
  即最少 **started + 2 delta + ended** − 去掉单条 `part.text` ⇒ 净增 3 行/回合 ⇒ **行放大下限 ≈ +50%**。
- 字节侧：`ended` 全文快照与 deltas/assistant 的文本重复是「丢帧兜底」的正确性载荷，去掉即破 A4 保证 ⇒ **字节下限亦 >+10%**。
- ⇒ 要求「纯长 ≤+10% **且** p50 ≤424.5」互相矛盾；只能二选一或按工作负载分层。

**推荐口径（不擅自降判据）**：以 **prereg 代表性工作负载（10 短 + 1 长：+7.58%/+4.72%）** 为 E2 写放大判据（v17 R-9 已接受的口径），纯长单列披露。若人类坚持「纯长 ≤+10%」，须放弃早可见（P4，p50 FAIL）或改 A3/A4 的 ended 全文兜底契约（跨面、风险高，需重新走协同）。

---

## 3) R-1-b — `metadata.session_kind` 投影（协同交付）

### 实现

- `execution.create_session`：`metadata = dict(metadata or {})` 后**独立**读 `metadata.get("session_kind")`；
  值 ∈ `{fork,branch,compact,spawn}` 才写。
- 合法值 → `session.created.data.session_kind` + `data.info.session_kind`（add-only）。
- `_PUBLIC_METADATA_KEYS` 与 `_public_metadata` **未改**（kind 不进父子锚白名单 metadata）。
- 缺省/未知：**不写**（不伪造）；消费方兜底 spawn。

### 三条判据（`test_a1_model.py`，4 passed）

1. `test_session_kind_projected_to_info_and_data_when_spawn`：metadata.session_kind=spawn ⇒ `data.session_kind == "spawn"` 且 `data.info.session_kind == "spawn"`，且 `info.metadata` 不含 session_kind。PASS
2. `test_session_kind_absent_when_missing_or_unknown`：不带 metadata ⇒ 字段不存在；未知值 `bogus` ⇒ 字段不存在（不伪造）。PASS
3. `misattributed` 不回归：`u0_task_subagent_synthesizer` 已读 `(metadata, info, data)` 顶层（既有），投影为纯 add-only；`test_a1_model.py` 41 passed、session 套件 58 passed。PASS
- **未触 public**：`session_created_data.additionalProperties: true`（面-B §9.0 已核），add-only，无 s0601。

---

## 4) 跨支线事故（非本叶写面，需上游路由）

- `modules/模块3_控制面闸门/data/submission_events.jsonl` 中 `gn004-f702-faceE-20261126-02` 有**两条 sequence=6**
  ⇒ `SubmissionStoreError` ⇒ **任何 bridge 启动即在 `governance_settle_recovery` 崩溃**。
- 归因 = 并发 **面-E** GN-004 提交流程序列冲突；本叶**未改写他方账本**；R-9 短段改 kernel-only 取证。
- 详见 `meta/cross_branch_incident.md`。建议面-E / 治理面 owner 修复并排查 recovery→execution 并发竞态。

---

## 5) 残余 / 未闭合

1. **R-4 冷首调** `/state` ≈1.9s（after），非固定窗口（已去 0.5s 空等）；疑为首次 SSE 订阅/连接建立 + 桥侧懒初始化。建议后续 `R-4-b`：首读预热订阅或复用常驻回放通道。**未在本叶越改**。
2. **R-9 纯长写放大 > +10%**（+71.43% 行 / +31.02% 字节）：正确性命中「A3 mapTextEnd 不带 text + A4 丢帧兜底 ended 全文」的结构下限；按 prereg 工作负载判 PASS，纯长单列。是否放宽/改契约待人类口径。
3. **EAS 外部漂移**：基线 `900F…` → 复读 `4AFE…`，mtime 17:08:53，由并发面-D 进程写入；本叶未写。canonical「冻结区 hash before==after」**不成立**，须面-D/伞层复核语义。
4. **既有失败（非本叶引入）**：`test_u0_bridge_terminal_routes::test_green_no_bridge_aggregation_or_aep` 期望 `/api/session/{sid}/children` 不触核 `/session`，但 `_handle_session_children` **设计上**枚举 `GET /session?limit=200`（D1 legacy 镜像）；该测试与实现口径不一致。本叶未改桥。
5. **R-9 短段**用 kernel-only（桥被 §4 阻断）；写放大以核 truth DB 为准，不影响判据；首可见短段不参与 p50 判据（p50 用 long）。
6. **dev-? offset 53**：领用/释放各一行已登记；23453/8809 收尾 no-listen；共享核/桥未重启。

## 6) 复算命令

```
python test_reports/_harness/test_entry_adapter.py --script python --script-arg <run>/r4_live.py \
  --script-arg --run --script-arg <run> --script-arg --tag --script-arg after \
  --script-arg --n --script-arg 12 --script-arg --stop-mode --script-arg on --script-arg --offset --script-arg 53 \
  --script-arg --kernel-port --script-arg 23453 --script-arg --bridge-port --script-arg 8809 ...
python <run>/r9/aggregate.py <run>
```
