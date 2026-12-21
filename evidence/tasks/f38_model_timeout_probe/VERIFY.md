# F38 修复独立复核报告（绿证据 / 独立探针）

- 复核时间：2026-12-07 17:55–18:05（本机）
- 角色：叶（独立复核）。**未修改任何产品代码/产品测试/`.trae/documents/**`/`public/**`/`.eureka/**`/cherry/**
- 复核对象版本（钉死）：
  - `modules/模块i_EurekaProkaryon/session/execution.py`：215734 bytes，mtime `2026-12-07 17:52:10`，sha256 `A38BCDE06E2DE68AFEF0BA2F8D53DE101623F567971D57FD1A1F699DE6705EB6`
  - `modules/模块i_EurekaProkaryon/session/test_model_retry.py`：10543 bytes，sha256 `55AE46B91CE24C8F00F422D5A66912655FD63754099F063B7A40E8FE2CD21CFE`
  - 变更档：`.trae/documents/20261207_模块i_模型连接超时重试.md`
- 结论状态：**未闭合（复核者视角）**——① ② ④ 已证实；③ **未证实**（预算不是 90s 硬墙；最坏静默可 >90s），详见 §6/§7。

---

## 0. 方法（独立性与基线）

1. **自己的执行层探针** `verify_retry_probe.py`：scripted runner + `FakeEventPort` + 真实 `ExecutionService`，不复制产品测试；覆盖 a–e + 我自补充的 f2/f3/f4（预算粒度）。
2. **辅助复跑**：`python -m pytest` 跑修复叶 7 个套件（仅作辅助证据，不作唯一依据），数字见 §3。
3. **静态复核**：以 2026-12-05 只读冻结副本（事故时点等价版本，见 `REPORT.md §2`）为基线，对当前 `execution.py` 做 UTF-8 unified diff（`verify_diff.py` → `verify_execution_diff_utf8.txt`）：**3 个 hunk，+153/−16**，全部落在重试实现区；`_run_turn` / `_start_safety_watchdog` / `_start_lease_heartbeat` / `_on_model_cancelled` / `_fail_model` **零改动**。

窗口/延迟常量依据（非产品阈值）：
- 退避 5ms：仅为可观测且几乎不占时；
- c 的 150ms / 预算 100ms：**确定性越过预算**的受控延迟；
- f2/f3/f4 的 0.7–1.5s / 预算 1000–2000ms：缩比复现「预算门」的语义，不逼近生产 60s；
- 所有等待用轮询 + 服务终态，不用固定 sleep 撞概率；脚本 120s 代码级 deadline，逐 case `finally` shutdown。

---

## 1. 我的独立探针 a–e（+f2/f3/f4）

命令：

```
python D:\eureka_agent\test_reports\f38_model_timeout_probe\verify_retry_probe.py
```

原始输出（逐 case `[PASS]`，**exit code = 0**）：

```
[PASS] a_delta calls=2 terminal={'reason': 'completed', 'error_code': None} checks={"calls==2": true, "completed": true, "assistant_count==1": true, "assistant_text=='ok'": true, "no_part_text_dup": true, "no_reasoning_started": true}
[PASS] a_legacy calls=2 terminal={'reason': 'completed', 'error_code': None} checks={"calls==2": true, "completed": true, "assistant_count==1": true, "assistant_text=='ok'": true, "no_part_text_dup": true}
[PASS] b_landed_reasoning calls=1 terminal={'reason': 'failed', 'error_code': 'model_stream_interrupted', 'error_details': {'http_status': None, 'latency_ms': 120, 'ttft_ms': 1}} checks={"calls==1": true, "reasoning_started==1": true, "reasoning_ended==1": true, "reasoning_text=='think'": true, "no_assistant": true, "no_text_part": true}
[PASS] c_budget calls=1 terminal={'reason': 'failed', 'error_code': 'model_timeout', 'error_details': {'http_status': None, 'latency_ms': 150}} checks={"calls==1": true, "latency=150": true, "http_status=None": true, "wall>=150": true}
[PASS] d_cancel_backoff calls=1 terminal={'reason': 'interrupted', 'error_code': None} checks={"calls==1": true, "interrupted": true, "error_code=None": true, "not_failed_timeout": true}
[PASS] e_attempts_one calls=1 terminal={'reason': 'failed', 'error_code': 'model_timeout'} checks={"calls==1": true, "failed": true, "code=model_timeout": true}
[PASS] f2_budget_granularity calls=2 terminal={'reason': 'failed', 'error_code': 'model_timeout', 'error_details': {'latency_ms': 800}} checks={"calls==2": true, "last_error_used": true, "total_wall_exceeds_budget": true}   (wall=2334ms, budget=2000ms)
[PASS] f3_full_timeout_consumes_budget calls=1 terminal={'reason': 'failed', 'error_code': 'model_timeout', 'error_details': {'latency_ms': 1000}} checks={"calls==1": true, "wall>=1000": true}   (wall=1015ms, budget=1000ms)
[PASS] f4_third_attempt_overruns_budget calls=3 terminal={'reason': 'failed', 'error_code': 'model_timeout', 'error_details': {'latency_ms': 800}} checks={"calls==3": true, "total_wall_exceeds_budget": true}   (wall=2256ms, budget=2000ms)
[summary] all_ok=True
```

逐项要点：

| case | 断言要点（实测） | 事件形态 |
|---|---|---|
| a（delta） | 第1次 `model_timeout(http_status=None,21060)` → 第2次成功；`calls=2`、`completed`、`assistant=1/text='ok'` | `part.text.started/delta/ended` 各 1、`message.assistant` 1、`part.text` 0（无重复） |
| a（legacy） | 同上 | 单条 `part.text`=1、`message.assistant`=1 |
| b | 先落账 reasoning 再 `model_stream_interrupted` → `calls=1`、`failed`、reasoning `started=ended=1`、`"think"` 一次、**无 assistant/text part** | 门控：`emitted_fn` 命中，不重试 |
| c | `BUDGET=100ms`，首尝试 150ms → `calls=1`、`failed/model_timeout`、details 取首/末次（仅一次） | 预算门在**发起新尝试前**生效 |
| d | 退避 1000ms 期间（50ms 后）取消 → `calls=1`、`interrupted`、`error_code=None` | 非 failed/model_timeout |
| e | `ATTEMPTS=1` → `calls=1`、`failed/model_timeout` | 旧行为回退 |
| f2 | 预算 2000ms；A1 1500ms(<预算) → A2 800ms；总 2334ms **> 预算**、`calls=2` | 预算是“发起前门”，非硬墙 |
| f3 | 预算 1000ms；A1 跑满 1000ms → `calls=1`（无重试） | 单次尝试跑满预算即不再重试 |
| f4 | 预算 2000ms；A1 700→A2 700（elapsed<2000，允许 A3）→A3 800；总 2256ms>预算、`calls=3` | 第 3 次尝试同样可越过预算 |

> f3 的现实含义：生产默认 `EUREKA_MODEL_RETRY_BUDGET_MS=60000` 与 `F701_MODEL_TIMEOUT_S` 默认 `60000` 相等（`model_runner.py:43`）；若某次模型调用**跑满 60s** 才失败，则 elapsed≥预算，**不重试**。事故那次是 OS 层 21.06s 失败，故仍会重试。

---

## 2. 辅助复跑（修复叶套件）

命令（workdir = `modules/模块i_EurekaProkaryon/session`；逐文件执行，原始输出汇总于 `verify_pytest_output.txt`）：

```powershell
foreach ($s in @("test_model_retry.py","test_a1_model.py","test_cancel.py","test_execution.py","test_execution_system_hint.py","test_execution_agent_bind.py","test_task_bash.py","test_f702_kernel_safety_valve.py")) { python -m pytest $s -q }
```

| 套件 | 实测 | 修复叶报告 | 差异 |
|---|---|---|---|
| `test_model_retry.py` | 9 passed (1.12s) | 9 passed (1.02s) | 计数一致；耗时噪声 |
| `test_a1_model.py` | 45 passed (8.98s) | 45 passed (9.09s) | 一致 |
| `test_cancel.py` | 6 passed (2.15s) | 6 passed (2.27s) | 一致 |
| `test_execution.py` | 20 passed (2.87s) | 20 passed (3.30s) | 一致 |
| `test_execution_system_hint.py` | 3 passed (0.36s) | 3 passed (0.47s) | 一致 |
| `test_execution_agent_bind.py` | 16 passed (0.27s) | 16 passed (0.35s) | 一致 |
| `test_task_bash.py`（附带） | 28 passed (1.93s) | 28 passed (1.76s) | 一致 |
| `test_f702_kernel_safety_valve.py`（附带） | 13 passed (0.82s) | 13 passed (0.80s) | 一致 |

**差异归因**：仅耗时抖动（并行负载/启动开销），**通过计数与修复叶报告逐一相同**；无断言放宽证据（见 §3-④）。

---

## 3. 静态复核（diff 与关键路径）

### 3.1 改动面（`verify_execution_diff_utf8.txt`）

```
@@ -173,6 +173,61 @@      # 重试常量 + _model_retry_policy
@@ -2630,8 +2685,12 @@     # legacy 路径包 _chat_with_retry
@@ -2748,22 +2807,100 @@   # delta 尝试闭包 + _retry_backoff_wait + _chat_with_retry
```

→ 除上述 3 处外无其他改动；`_run_turn`（2094-2136）/ `_on_model_cancelled`（2420-2434）/ `_fail_model` / 安全阀 / 心跳均未变。

### 3.2 清单逐项

| 清单项 | 结论 | 证据（file:line） |
|---|---|---|
| 只在“本次尝试零输出”时重试；`emitted_fn` 覆盖 reasoning+text | **是** | `execution.py:2836-2839`：`emitted_fn=lambda: bool(state["started"] or rstate["started"])`；reasoning 首片即 `_r_delta_start`（2749-2752），text 受 start 阈值门控（2724-2729）；b 用例实测（落账 reasoning → calls=1） |
| 预算是“每次模型调用”粒度、发起新尝试前判断 | **是** | `started_mono` 在 `_chat_with_retry`（2868）内=每次 `_model_chat`；判定在 `attempt_index>0` 的试前（2871-2883） |
| 耗尽后原样抛最后一次 `ModelCallError` | **是** | 预算耗尽 `raise last_exc`（2881-2883）；末次尝试 `raise`（2894-2896）；循环兜底 2902-2903；d/c 与叶测试 d 验证 details 取末次 |
| 未改 F34/安全阀/租约心跳 | **是** | diff 仅 3 hunk；`test_f702_kernel_safety_valve.py` 13 passed；`_run_turn` 未变 |
| 无产品代码长 `sleep` | **是** | 重试退避为 `cancel_event.wait(min(remain, 0.05))`（2853）；execution.py 其余 `sleep_fn/time.sleep` 均为既有租约路径，未被本 diff 触碰 |
| 是否存在“重试重复落账 part”路径 | **未发现** | 仅 `started=False` 才重试；`_finalize`/`_finalize_reasoning` 在未 started 时**不创建** part（2762-2804）；`_reset_attempt_buffers` 仅清未落账缓冲（2811-2816）；`assistant_mid/part_id` 跨尝试复用但重试臂从未落账任何引用它们的事件。a 实测生命周期各 1 次 |

### 3.3 发现的缺口 / 文档不符（只登记，不修）

**F1（实现语义 vs 文档保证不一致；中低风险）**
- 事实：预算检查是“发起新尝试前的门”（`execution.py:2871-2886`）；它**不限制在飞尝试时长**。因此总静默上界 = 首个（或前几个）尝试耗时 + 退避 + 新尝试时长，**可 > 预算**。
- 复现（缩比）：f2（2000ms 预算、总 2334ms、calls=2）、f4（2000ms 预算、总 2256ms、calls=3）。
- 现实推算：默认 `attempts=3`、`budget=60s`、单次超时 `60s`。典型事故 21s 首败时，路径可为 21s → 21s →（第三次）最长 60s ≈ **103s**（文档 `20261207_模块i_模型连接超时重试.md:70-72` 的 “21s+60s≈81s” 漏计了第 3 次尝试，也漏计了“在飞尝试不受预算约束”）；一般最坏 ≈ **121s**（首尝接近 60s 但 <60 → 再跑满 60s）。
- 附加事实：预算==单次默认超时（60s==60s）时，**跑满 60s 的失败不会重试**（f3，缩比 1000ms==1000ms）——即“zero header/zero chunk”若表现为 60s 挂死而非 OS 21s 断连，本修复不覆盖。
- 后果限定：app 看门狗对 `state='running'` 返回 `busy` → **重臂**（上限 20 窗），并非 90s 即失败（`EurekaAgentService.ts:2163-2182`；`reconcileTurnState` 2321-2330）；`stalled`（失败关闭）只在 `state='idle'` 且无 terminal 时成立（2328）。故 >90s 的代价是额外对账/静默，而非立即失败；但**“压进 90s”这一保证不成立**。
- 建议（登记，不实施）：预算判定改为“elapsed + 预留当前在飞上限”或把预算作为 attempt 内 deadline；或把 budget 设为 > timeout_s（如 70s）以确保一次完整重试。文档需改写最坏上界。

**F2（变更档与 app 看门狗描述不精确）**
- `20261207_模块i_模型连接超时重试.md:66-67/72` 称“核侧仍 busy 会重臂……若对账判 stalled（本回合无 assistant 记录）会失败关闭”。实际 `stalled` 要求 `state='idle'`；重试期间核为 `running` → `busy` → 重臂（最多 20 窗）。该句把“无 assistant 记录”当成独立判据，不准确（`EurekaAgentService.ts:2321-2330`）。

**F3（文档数值笔误，仅登记）**
- 变更档 `:17` “两个 tool.result 均 ok（505546 / 505550 ms）”——单位/数值错位；真值库实为 `appended_at_ms=1796634505546 / 1796634505550`（即 17:08:25.546 / .550）。

**F4（命名：先例一致 vs rules-6 正则不严格匹配，仅登记）**
- 文件名 `20261207_模块i_模型连接超时重试.md` 与 rules-6 §二 `^\d{8}_模块\d+_.+\.md$` 的字面（`模块\d+`）不符；但仓库既有大量 `模块i_` 先例，实际一致：
  - `20261113_模块i_P11child暴露.md`
  - `20261116_模块i_TX4_actual_termination.md`
  - `20261126_模块i_error_backoff重试修复.md`
  - `20261205_模块i_会话消息热窗口.md`
- `issue_id: "模块i-20261207-01"` 同理（先例一致，正则字面不符）。

---

## 4. 变更档核验（rules-6）

| 项 | 结果 |
|---|---|
| YAML frontmatter（timestamp / issue_id / status / related_files / affected_modules） | 齐备 |
| 四章（问题分析 / 修复方案 / 实现步骤 / 预期效果） | 齐备 |
| 「最终结果」已填 | 是（红先证、转绿、回归数字、改动清单、残余风险） |
| status=已完成 且结果非空 | 是 |
| 回归数字与实际一致性 | **一致**（§2，计数逐一相同；耗时噪声） |
| 改动清单与实际 diff | 一致（常量/策略、legacy 包装、delta 尝试闭包、`_retry_backoff_wait`、`_chat_with_retry`） |
| 文档声称“既有用例未改动” | **可核验且成立**：5 个套件文件与 12/05 冻结副本 **sha256 逐字节相同**（`test_a1_model.py` / `test_cancel.py` / `test_execution.py` / `test_execution_system_hint.py` / `test_execution_agent_bind.py`） |
| 与生产一致性声明（`EUREKA_DELTA_SINK=1`） | **成立**：`modules/模块0_核适配层/kernel_guardian.py:1371` 注入，`:2270` `_spawn_and_bind` 合并 `strategy.prepare_env` |
| 红先证历史数字（4 failed/2 passed 等） | **不可独立核验**（历史过程声明；当前无法重放“改前”代码） |
| 文档不符 | 见 F1/F2/F3 |

---

## 5. 残余风险三值

| 风险 | 判定 | 依据 |
|---|---|---|
| 真实 provider 运行态瞬态重试 | **当前不可判定（未闭合）** | 本次全部为 scripted provider；未在真实 provider 上注入连接级故障（也未读写 API Key）。需通道 B / 人类活测面再验 |
| 60s 预算 vs app 90s 看门狗的最坏静默上界 | **“≤90s”未证实（被机制性反例证伪）**；典型 21s 路径 ≈81s 属推算；一般最坏 ≈103–121s（算术） | f2/f4 缩比实证“预算非硬墙” + `execution.py:2871-2886` + `model_runner.py:43`；>90s 时 app 对 busy 是重臂而非立即失败（`EurekaAgentService.ts:2163-2182`） |
| 已落账后禁止重试 | **已证实** | b 用例：reasoning 落账后 `calls=1`、无 assistant/text、reasoning 恰一次；`emitted_fn` 覆盖双生命周期 |

---

## 6. 三值总结论（对应委派清单）

| # | 命题 | 判定 | 说明 |
|---|---|---|---|
| ① | 修复对事故签名（零输出瞬态失败）可恢复 | **已证实** | a（delta+legacy）：首败 `model_timeout(http_status=None,21060)` → 重试 → `completed`、assistant 恰 1 条。限定：失败耗时 ≥ 预算时不再重试（f3） |
| ② | 修复不会重复渲染已落账内容 | **已证实** | b（落账 reasoning → 不重试）+ a（生命周期各 1 次）+ 静态门控 `2836-2839` / finalize 不启动未 started part |
| ③ | 预算护栏把最坏静默压在 app 90s 看门狗窗口内 | **未证实** | f2/f4 + 算术：最坏 ≈103–121s；文档 81s 漏计第 3 次尝试与在飞时长；且 watchdog 对 busy 是重臂（非 90s 硬失败）。典型 21s 路径 ≈81s 仅为推算 |
| ④ | 无新增产品回归 | **已证实（限定所列 8 套件）** | 9/45/6/20/3/16/28/13 全 PASS；5 个既有套件与 12/05 冻结逐字节一致；diff 仅重试区 3 hunk |

---

## 7. 合规与声明

- 只写 `test_reports/f38_model_timeout_probe/**`；未改任何产品代码/测试/文档。
- 所有探针脚本内建 ≤120s deadline 与 `finally` 清理；未 spawn dev/核/桥/浏览器；未读写/落盘 API Key；未触碰共享核/桥。
- **已加载 skill**：`G0-zero-mask-meta-discipline-ritual`（lelouch / Zero）与 `popper-sword-coding`（六步：定标尺→布探针→证据勘察→结构性注入→先红/绿+归因→收口；红/绿原始输出均已落盘）。

## 附：本轮新增证据文件

```
verify_retry_probe.py / verify_probe_output.json        （独立探针 a–e + f2/f3/f4）
verify_pytest_output.txt                                 （辅助复跑原始输出）
verify_execution_diff_utf8.txt                           （UTF-8 unified diff，3 hunk）
verify_diff.py                                           （diff 生成脚本）
```
