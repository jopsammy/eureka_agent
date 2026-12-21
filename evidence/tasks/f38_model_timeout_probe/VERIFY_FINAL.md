# F38 终版复核报告（收口门）

- 复核时间：2026-12-07 18:12–18:22（本机）
- 角色：叶（终版独立复核）。未修改产品代码/产品测试/文档；仅写 `test_reports/f38_model_timeout_probe/**`。
- 状态：**终版四项均与文档/实现一致**（③ 在本轮口径下=已证实：文档已如实声明“可越窗 + busy 重臂非失败关闭”，不再声称 ≤90s）。未发现新的实质缺陷。

---

## 1. 终版对象（钉死）

| 文件 | size | mtime | sha256 |
|---|---|---|---|
| `execution.py` | 216148 | 2026-12-07 18:08:30 | `AFC3FC180409EEC7E8449B9E5486A692ACD23FC95C5F3ACF06A31F7236C011A7` |
| `test_model_retry.py` | 10759 | 2026-12-07 18:08:12 | `1979CCE7706496C034F0EF3558E26A1ACA419ADA62587422081EB4706F09695C` |
| `20261207_模块i_模型连接超时重试.md` | 14644 | 2026-12-07 18:10:11 | `5CC7416E275DC77316CB31A82394630647AAF081642B85693F184D5F12DEDDB8` |

对照上一轮复核对象：`execution.py` 上轮 215734 B / `A38BCDE0…05EB6` → 本轮 216148 B（+414 B）。

### 差异定位（仅限预算/probe 顺序 + 文档/测试）

- 终版 vs 事故前冻结基线：`verify_final_diff_utf8.txt` → **仍为 3 个 hunk**（`@@ -173,6 +173,61 @@` / `@@ -2630,8 +2685,12 @@` / `@@ -2748,22 +2807,103 @@`），`+156/−16`（上轮 `+153/−16`）；**无第 4 hunk** ⇒ 重试区之外零改动。
- 第三 hunk 内逐行读：`_chat_with_retry` 中预算判定已上移（`execution.py:2876-2880`）到 `_probe("model.retry", …)`（`:2881-2886`）之前；新增长注释/文档串说明“发起前门、非硬墙、可越窗”。功能语义除“预算耗尽不再发 probe”外不变。
- `test_model_retry.py`：仅 f 用例新增 `capsys` + `EUREKA_EXEC_PROBE=1` + `assert "model.retry" not in capsys.readouterr().err`（`:192-211`）。
- 文档：F1/F2/F3 与「残余风险（三值登记）」重写（见 §3）。
- 旁证（mtime 扫描）：自 17:55 起，`模块i_EurekaProkaryon/**` 仅 `execution.py` 与 `test_model_retry.py` 变化；`.trae/documents/**` 仅本变更档变化。**未发现其他产品文件改动**。

---

## 2. 探针与测试原始关键输出

### 2.1 我的探针（开启 `EUREKA_EXEC_PROBE=1` 采集 stderr）

命令：`python D:\eureka_agent\test_reports\f38_model_timeout_probe\verify_retry_probe.py` → **exit 0 / all_ok=True**

```
[PASS] a_delta calls=2 completed assistant=1 probes=1
[PASS] a_legacy calls=2 completed assistant=1 probes=1
[PASS] b_landed_reasoning calls=1 failed/model_stream_interrupted probes=0
[PASS] c_budget calls=1 failed/model_timeout (latency=150) probes=0        <- 预算耗尽无 model.retry
[PASS] d_cancel_backoff calls=1 interrupted error_code=None probes=1（见 §4 观测）
[PASS] e_attempts_one calls=1 failed/model_timeout probes=0
[PASS] f2_budget_granularity calls=2 total 2334ms > budget 2000ms probes=1
[PASS] f3_full_timeout_consumes_budget calls=1 wall 1015ms==budget 1000ms probes=0
[PASS] f4_third_attempt_overruns_budget calls=3 total 2256ms > budget 2000ms probes=2
```

- **c（预算截断）**：`calls=1`、`failed/model_timeout`、`details={http_status:null, latency_ms:150}`；`stderr` 中 **`model.retry` 计数 = 0**（`no_retry_probe: true`）。
- **正向对照**：a / f2 / f4 的 `probes≥1`，证明该采集不是恒空、断言非恒真。
- **f3**：跑满预算（1000ms==1000ms）时 `calls=1` 且 **probes=0**，与“预算门在 probe 前”一致。

### 2.2 辅助复跑

`verify_final_pytest_output.txt`（workdir = `modules/模块i_EurekaProkaryon/session`）：

```
test_model_retry.py: 9 passed in 1.08s   EXIT=0
test_a1_model.py   : 45 passed in 8.93s  EXIT=0
```

计数与修复叶报告一致（9 / 45）；耗时噪声（1.08 vs 1.10；8.93 vs 9.11）。

---

## 3. 文档 F1 / F2 / F3 逐条核对

| 项 | 复核结果 | 文档证据 |
|---|---|---|
| **F1** 删除“81s<90s”虚假保证；含路径 X/Y；声明“最坏可越窗” | **已落实** | `:30`“发起下一轮尝试前的门，不是硬墙”；`:72-79`“路径 X ≈81s / 路径 Y ≈103s（含退避）⇒ 最坏静默可越过 90s 空闲窗（此前的‘81s<90s’是错误声明，已删除）”；`:85`“降低越窗概率，但不提供‘不越窗’的保证” |
| **F2** `stalled` 判据 = 核侧 `idle` 且 terminal 未确认 | **已落实** | `:68-71`“只在核侧 `state='idle'` 且 terminal 未确认时返回 stalled；`running/stopping`→busy；重试中不会命中 stalled，不构成失败关闭”；`:96-98` 同步 |
| **F3** 时间单位改为 `1796634505546 / …550` 或 `17:08:25.546/.550` | **已落实** | `:17`“真值库原值 `1796634505546 / 1796634505550 ms`，即本地 `17:08:25.546 / .550`” |
| 新增「残余风险（三值登记）」且与复核一致 | **已落实** | `:87-99`：预算非硬墙、最坏 ~103s **已确认/接受**；首次即 60s 超时**不重试=未闭合**；真实 provider 运行态**未闭合**；越窗 busy 重臂非失败关闭**已闭合**；60s 取值口径**已闭合** |

**仅剩的文档级小瑕（非实质缺陷，只登记）**：
- `:85` 写“3×60s≈121s”——算术标签不当（3×60=180；121s 实际对应“一次接近 60s + 一次 60s + 退避”的两尝试路径）。建议改为“≈121s（两次在飞尝试叠加）”。
- `:81`“一次调用最多再花一个‘正常单次超时’”属按次表述；结合 `:72-79/:85` 已不至于误读为“总追加≤60s”。

---

## 4. 观测（非实质缺陷）：取消发生在退避窗口内时，`model.retry` probe 已先发出

- 现象：d 用例 `probe_emitted=1, calls=1`，终态 `interrupted`。原因：`_probe("model.retry")`（`execution.py:2881-2886`）位于 `_retry_backoff_wait`（`:2889`）之前；若取消在随后 ≤1s 退避窗口内生效，probe 已落、但第 2 次调用未发生。
- 影响面：**纯可观测性**（probe 语义为“即将重试”，未区分“退避中被取消”）；不改变调用次数、终态、落账或重试门控。**不构成实质缺陷**，本轮不修。
- 与清单的关系：清单只要求“**预算耗尽**时无 probe”——c/f3 均满足（probes=0）。

---

## 5. 终版三值（四项）

| # | 命题 | 判定 | 依据 |
|---|---|---|---|
| ① | 事故签名（零输出瞬态失败）可恢复 | **已证实** | a（delta+legacy）：首败 `model_timeout(http_status=null, 21060)` → 重试 → `completed`、assistant 恰 1；限定：单次失败耗时 ≥ 预算时不重试（f3，文档已以“未闭合/设计权衡”登记） |
| ② | 已落账内容不重复渲染 | **已证实** | b：reasoning 落账后 `calls=1`、无 assistant/text、reasoning 恰一次；a：`part.text.started/ended` 各 1；门控 `emitted_fn=lambda: bool(state["started"] or rstate["started"])`（`execution.py:2838`） |
| ③ | 预算“越窗但 busy 重臂、非失败关闭”的机制陈述与实际一致 | **已证实**（文档如实声明可越窗；不再要求 ≤90s） | 文档 `:72-79/89-90/96-98`；实际 `EurekaAgentService.ts:2321-2330`（idle+未确认→stalled；running/stopping→busy）与 `:2163-2182`（busy→重臂，上限 20 窗）逐条对上 |
| ④ | 无新增产品回归 | **已证实（限定所列套件）** | `test_model_retry 9` + `test_a1_model 45` 本轮 PASS；上一轮其余分片（cancel 6 / execution 20 / system_hint 3 / agent_bind 16 / task_bash 28 / safety_valve 13）同版树通过；产品测试未改动、diff 仅重试区 3 hunk |

---

## 6. 是否发现新的实质缺陷

- **未发现新的实质缺陷。**
- 仅登记两项非实质项：§3 的 `:85` 算术标签（文档措辞）、§4 的 probe-before-cancel 可观测性语义（不影响行为）。
- 真实 provider 运行态瞬态重试仍为 **未闭合/当前不可判定**（与文档 `:94-95` 一致）；本轮不扩需求、不以脚本化证据冒充运行态证据。

## 7. 声明

- 已显式加载 **`G0-zero-mask-meta-discipline-ritual`（lelouch / Zero）** 与 **`popper-sword-coding`**；按叶角色执行元纪律自查，结论区分 已证实/推断/当前不可判定，红/绿均留原始输出。
- 脚本内建 120s 代码级 deadline、逐 case `finally` 清理；未 spawn dev/核/桥/浏览器；未读写/落盘 API Key。

## 附：本轮证据文件

```
verify_final_diff_utf8.txt        （终版 vs 事故前冻结基线，3 hunk / +156−16）
verify_probe_output.json          （终版探针 a–e+f2/f3/f4，含 stderr probe 采集，all_ok=True）
verify_final_pytest_output.txt    （test_model_retry 9 passed / test_a1_model 45 passed）
verify_retry_probe.py             （已加入 per-case stderr 采集与 probe 断言）
```
