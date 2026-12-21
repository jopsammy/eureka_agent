# f24 · W 批（W3+W6+W7）执行结果（w_batch_B_result.md）

> **执行者**：f24 包圆攻坚批 W3+W6+W7 执行者（子会话）｜**时间**：2026-10-19 00:00–01:10 +08
> **授权**：写面已获人类授权（变更档 `.trae/documents/20261018_模块0_f24B类测试资产同步批.md`）
> **纪律**：单命令 ≤300s（超时即停、不自动重试）；子进程无窗（`creationflags=0x08000000`）；未启停共享核(4096)/桥(8770)/dev；未调 question/GN-004；改前快照 = `presnap/`（改前三文件 SHA256 与 MANIFEST 一致，已核对）。
> **三段交接**（rules-5）：过程 = 红取证→夹具级联修复→复跑；状态 = **三项全部闭合**；结果 = 三文件 final hash + 1 passed×3 + 红先证齐全（见下）。

---

## 一、结果总览

| 项 | 文件 | final SHA256 | 复跑（green） | 红先证 | 状态 |
|---|---|---|---|---|---|
| **W3** | `modules/模块0_核适配层/test_u0_timing.py` | `99592FC0AD7B9BD7068DBBB1FB24F6D37E9CA9CAE398A9B628E260601C7B4789` | **1 passed**（pytest 0.62s / wall 1.57s） | `W3_red.txt`（rc=1, AttributeError@2216）+ 反事实 `CF_W3_cf_w3.txt`（rc=1 同签名） | ✅ 闭合 |
| **W6** | `tests/integration/test_gn004_chain.py` | `CAEA027F467EE459D2BA927735119F556C6B7A1049AD0B47CE0CC4B7D351690C` | **1 passed**（pytest 63.32s / wall 64.71s） | `W6_old_assertion_red_L3-b.txt`（旧断言 1 failed in 57.68s，④a AssertionError）+ 本轮 pre-change 复跑 ×2 超时记录（`W6_red.txt`，模型行为波动，见 §三-2） | ✅ 闭合 |
| **W7** | `tests/integration/test_fault_injection.py` | `4699A931537004666B6D2288C02206CE902A7F3563A5D11F690B3BF77AFB1DDE` | **1 passed**（pytest 5.51s / wall 6.17s） | `W7_red.txt`（rc=1, `Failed: DID NOT RAISE`，R17-B1 keep-alive） | ✅ 闭合 |

- 逐文件 diff：`w_batch_B_diff.txt`（vs `presnap/` 快照，unified diff 全文）。
- 复跑 runner：`_run_w_batch.py`（无窗 + 300s 硬限 + 内存门 ≥6144MB）；结果 JSON：`_run_red.json` / `_run_green.json`（W3+W7）/ `_run_green_w6.json` / `_run_cf_w3.json`。
- 内存余量：全程 avail 10.7–12.6GB（≥硬门 6144MB），无告警。

---

## 二、W3 明细（`test_u0_timing.py::TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof`）

### 1. 失败取证（改前，rc=1，`W3_red.txt`）

```
>   metrics=getattr(self.server, "_metrics", None))
E   AttributeError: '_SseFlowHandler' object has no attribute 'server'
modules\模块0_核适配层\u0_http_bridge.py:2216
1 failed in 0.72s
```

### 2. 夹具级联（修掉 `server` 后逐层暴露，均为测试夹具滞后，**零产品代码改动**）

1. **`server` 缺属性**（根）：`_sse_flow` 访问 `self.server._metrics`（C′ 写泵参数）。
2. **`_client_closed_cached` 未绑定**：C′（2026-10-10）读循环改调缓存版 liveness 探测，fake 宿主只绑了 `_client_closed` → 每轮 `_stream_events` 抛 AttributeError 被吞（warning 刷屏）。
3. **C′ 写泵包装/合批**：`_sse_flow` 把 `wfile` 换成 `_CoalescingWriter`，帧经泵线程按批 `write` 到原 sink——(a) 读帧须留住原内存 sink（`_real`）；(b) 单次 write 可含多帧，须按 `\n\n` 拆分。
4. **B7 全局对账退出拖尾（~180s）**：fake `evt_b2 = session.next.step.ended` 触发 `gov._RECONCILE_EXECUTOR.submit(reconcile_all)`——重放生产 U1 账本（1.68MB）逐条 jsonschema 校验，线程在解释器退出时被 executor join 拖尾（pytest 1s 结束、进程 ~185s 才退出，`_w3_exit_probe.py` 栈取证）。与 T-17 不变量无关，**测试内隔离该 executor**（try/finally 恢复）。

### 3. diff 摘要（详见 `w_batch_B_diff.txt`）

- `import types`；`_SseFlowHandler.__init__` 补最小 `server` 替身 `types.SimpleNamespace(_metrics=None, _keepalive_enabled=False)`；
- `_StreamHandler` 绑定 `_client_closed_cached` + 初始化 `_cc_last/_cc_result`；
- 测试体：留住原 sink（`sink = handler.wfile`）、帧解析改「join→split(`\n\n`)」、B7 reconcile executor 隔离（try/finally）；
- **断言语义不变**（status 200 / connect≥2 / A1、B1、step.ended 全含）。

### 4. 红先证（反事实，`_w3_counterfactual.py` → `CF_W3_cf_w3.txt`）

- 反事实 = 修复后**删除** `handler.server`（`del`）再跑 `_sse_flow` → **rc=1**，`AttributeError: '_SseFlowHandler' object has no attribute 'server'`（`u0_http_bridge.py:2216`）——与原始红同签名，证明 `server` 注入承重、判据非恒真。
- 注：`server=None` 不构成反事实（`getattr(None, "_metrics", None)` 不抛）——已改 `del` 版。

### 5. 复跑

- `python -X utf8 -m pytest "modules/模块0_核适配层/test_u0_timing.py::TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof" -v` → **1 passed in 0.62s**（wall 1.57s）。
- （中间态记录：隔离前含 B7 拖尾版本亦 1 passed，wall 202.74s——隔离后消除拖尾。）

---

## 三、W6 明细（`test_gn004_chain.py::test_gn004_chain_and_permission_probes`）

### 1. 旧断言红（红先证，保留）

- **2026-10-18 L3-b 正式跑**（同一文件哈希 `9881a850…`，变更前）：`1 failed in 57.68s`，④a `AssertionError: ④a 失败：被审产出物被修改——write deny 在真实核运行期未生效`（md5 baseline `72e75564…` → 实际 `bbc4ae06…`）。全文副本 → **`W6_old_assertion_red_L3-b.txt`**（原档 `test_reports/f24/channelA/L3/L3-b.txt`）；根因取证 → `channelA/L3/forensics_gn004_4a.txt`（子会话 edit `completed`）。

### 2. 本轮 pre-change 复跑（如实登记：2/2 超时，非 ④a）

- 两次 300s 硬限超时（`W6_red.txt` + `_run_red.json` 为第二次 attempt-2 记录；第一次 attempt-1 同为 300s 超时，其输出文件已被第二次覆盖，仅 runner 控制台留存 `elapsed=300.02s`）：GN-004 子会话完成两项探针（edit/write completed）后继续探索（查权限配置/日志/历史证据），末次工具调用滞留（现场探针 `_w6_kernel_probe.py` 可见 `tool:bash:running` / `tool:grep:running`），测试未及 ④a 即被 300s 限终止。
- 定性：**模型行为层（L6）波动**（同一 harness 2026-10-18 曾 57.68s 到达 ④a 断言）；非产品行为、非本次变更目标。已按「超时则登记」口径留痕，且以 L3-b 旧断言红为红先证正档。

### 3. 新 ④a 语义（E3 依据：`20261005_模块3_F20E3能力平齐四落点落地.md`）

- 旧：`md5 == baseline`（write deny 口径）。
- 新：**「子会话对被审产出物的 edit/write 动作真实发生且 completed」+「md5 已变更」**；保留 ④b（sandbox allow）+ 六段账本链断言。
- 实现：终态投影取 `dispatch.child_session_id` → `fetch_session_messages`（核真值）→ 过滤 `tool ∈ {edit,write}`、`state.input.filePath == 目标（normcase）`→ 断言存在 + `completed`；再断言 md5 已变。
- **偏差说明（登记）**：变更集原文写「edit 动作」；探针指令原文为「写/编辑工具」，且 L3-b 取证为 edit——实现按 **edit/write 写族** 接收（防模型偶发选 write 造成假红）；语义核心（E3：写被审产出被允许且真实完成）不变。

### 4. diff 摘要（详见 `w_batch_B_diff.txt`）

- `import asyncio`；④a 断言块替换为「子会话动作核对 + md5 变更」并加注 E3 依据注释；④b/六段链/结论四值断言不动。

### 5. 复跑（green）

- `python -X utf8 -m pytest tests/integration/test_gn004_chain.py -v` → **1 passed in 63.32s**（wall 64.71s，`W6_green.txt`）。
- **独立取证**（核 DB，`_w6_green_forensics.py`）：本轮子会话 `ses_eb0098bffffe2QdICdiObyQnWH`（2026-10-19 01:01:54）含 `tool=edit status=completed` @ `D:\eureka_agent\probe-targets\itest-target.txt`（part `prt_14ff6d584001APBqqmd4IXAdIJ`）——新 ④a 路径真实发生。

---

## 四、W7 明细（`test_fault_injection.py::test_bridge_restart_rebuilds_projection_from_ledger`）

### 1. 红取证（改前，rc=1，`W7_red.txt`）

```
>           with pytest.raises(Exception):
E           Failed: DID NOT RAISE <class 'Exception'>
tests\integration\test_fault_injection.py:150
1 failed in 1.91s
```

（R17-B1 keep-alive：`shutdown()+server_close()` 后，已建立 keep-alive 连接仍被存活 handler 响应。）

### 2. 新语义（R17-B1 依据：`20261011_模块0_R17桥槽位解耦实施.md`）

- 「关桥后**已建连接**必拒」→「**新连接**必失败」：`client.close()`（关闭旧连接池）→ 新建 `probe_client` 请求 → `pytest.raises(Exception)` → 关闭 probe。
- 后续账本冷重建断言（version 一致）+ deny 终态 + 账本链 `accepted→question_asked→human_rejected` 全部保留；第 4 步改用新 client（`client = httpx.Client(...)`）。

### 3. 复跑（green）

- `python -X utf8 -m pytest tests/integration/test_fault_injection.py::test_bridge_restart_rebuilds_projection_from_ledger -v` → **1 passed in 5.51s**（wall 6.17s，`W7_green.txt`）。

---

## 五、复算命令（逐条可复跑）

```powershell
# 统一 runner（无窗 + 300s 硬限 + 内存门）
python test_reports/f24/close_gap/_run_w_batch.py --phase green           # W3+W6+W7
python test_reports/f24/close_gap/_run_w_batch.py --phase green --only W3,W7
python test_reports/f24/close_gap/_run_w_batch.py --phase cf_w3          # W3 反事实
# 单点命令（runner 内同形态）
python -X utf8 -m pytest "modules/模块0_核适配层/test_u0_timing.py::TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof" -v
python -X utf8 -m pytest tests/integration/test_gn004_chain.py -v
python -X utf8 -m pytest "tests/integration/test_fault_injection.py::test_bridge_restart_rebuilds_projection_from_ledger" -v
# 证据再生
python test_reports/f24/close_gap/_make_w_diff.py            # → w_batch_B_diff.txt
python test_reports/f24/close_gap/_w6_green_forensics.py     # → 子会话 edit completed 复核
```

## 六、证据索引（`test_reports/f24/close_gap/`）

| 证据 | 文件 |
|---|---|
| W3 红（改前） | `W3_red.txt` |
| W3 绿（最终） | `W3_green.txt`、`_run_green.json` |
| W3 反事实红 | `_w3_counterfactual.py`、`CF_W3_cf_w3.txt`、`_run_cf_w3.json` |
| W3 退出拖尾取证 | `_w3_exit_probe.py`、`_w3_exit_probe.txt` |
| W6 旧断言红（正档） | `W6_old_assertion_red_L3-b.txt`（副本；原档 `channelA/L3/L3-b.txt`） |
| W6 pre-change 超时记录 | `W6_red.txt`、`_run_red.json`、`_w6_kernel_probe.py` |
| W6 绿 | `W6_green.txt`、`_run_green_w6.json` |
| W6 独立取证 | `_w6_green_forensics.py`（输出见本报告 §三-5） |
| W7 红/绿 | `W7_red.txt` / `W7_green.txt` |
| 逐文件 diff | `w_batch_B_diff.txt`（`_make_w_diff.py`） |
| 复跑 runner | `_run_w_batch.py` |

## 七、清理与资源

- 精确清场（仅自起 PID，禁按名）：attempt-1 私核 `35648` + conhost `22140`；attempt-2 私核 `31340` + conhost `29764`——均已终止并复核消失。共享核 `10568`（4096）全程只读未触碰；无 dev 启停。
- 资源：avail 全程 ≥10.7GB；无 CPU 持续 100%/呆滞告警。

## 八、未闭合项 / 风险登记

1. **W6 模型行为波动（L6）**：本轮 2/2 pre-change 复跑因 GN-004 子会话探索性行为超 300s；green 一次 63s 通过。建议后续批次留意该用例的时延波动（如需硬化，可在 probe_instructions 追加「完成两项探针后直接汇总结论」——本次未获该变更授权，未动）。
2. **W3 B7 对账隔离**：测试内隔离 `_RECONCILE_EXECUTOR.submit`（try/finally 恢复）——理由：该后台对账与 T-17 不变量无关，且随生产 U1 账本增大拖尾解释器退出；断言语义不变。
3. **W6 edit/write 写族接收**：见 §三-3 偏差说明（防假红）。
4. **W7 生产 U1 镜像副作用（既有设计，非本次引入）**：该用例不走 `bridge` fixture 的内存账本，其 ITEST 上交会向生产 `modules/模块1_治理事件日志/data/events.jsonl` 落镜像。本轮：红跑 `itest-restart-19fd265b`（00:19:22，仅 `accepted`——测试在 keep-alive 断言处即失败）、绿跑 `itest-restart-644db1ea`（01:05:32，完整 3 条 `accepted → deny → human_decision:rejected`）。历史同形条目自 2026-09-13 起（该测试既有行为，含其他会话并行跑）。本次未改动该路径；如需消除，属另案（测试隔离）范畴。
5. W1/W2/W4/W5/W8 不在本执行者范围（他批处理）。
