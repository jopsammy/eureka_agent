# 共享桥 8770 CPU 自旋独立诊断（只读 · 2026-10-28）

> 对象：`u0_http_bridge`（PID 32028，已停）/ 8770；`bridge.log`（699,475,144 B，保留）。
> 纪律：**未启停任何进程、未删/截断日志、未改产品/测试/锚点、未 build**；全部结论附文件:行号 + 时间戳 + 可复算命令。
> 单命令最长 24.7s（699MB 流式统计）；无窗；无 >5min 装置。

---

## 0. 结论（一句话）

**不是死循环，是一个 `b7-reconcile` 单线程在跑全量 B7 三方对账 `reconcile_all()`：每个 `session.next.step.ended` 无条件提交一次；每次对 86 个锚点各做一次「整份 U1 账本全量回放 + 逐行 jsonschema 校验」，当前账本规模下单次回放 9.345s ⇒ 单趟 ≈ 13 分钟、稳定吃满一个核；它还把 12 条永远"不一致"的锚点每趟重复追加 12 条 U1 事件，使账本持续变大、下一趟更慢——正反馈。V1 不是根因，只是让这个**已连续运行一整天（今日 122 趟 / 9-26 起 3,149 趟）**的算力放大器第一次被 CPU 采样看见。**

置信度：机制链 **高**（源码 + 离线实测 + 日志顺序 + CPU 算术四重吻合）；"19:35 的 243 CLOSE_WAIT 也是它直接导致"= **中**（同一算力放大器，但客户端 222 连接风暴是独立诱因，见 §3）。

**先纠正三条现场前提**（均有证据，详见 §1）：

1. **699MB 不是本轮自旋写出来的**：该文件自 2026-09-05 累积，共 6,875,118 行；自旋期间（20:13–20:24）只新增 **94 行 / 11 分钟 ≈ 25 B/s**（停前 34s 增长 870 B）。日志大会让"看起来在刷"，但不是 CPU 成因，也不是增长源。
2. **`accepted/keepalive` 是累计计数器，不是实时 gauge**（`u0_http_bridge.py:2516-2529`）；`424→462` 的增量时间戳未记录，不能据此断言"0 客户端仍在接连接"。日志显示 20:13:10 之后**仅 4 个完成的入站请求**。
3. **"V1 后才开始自旋"只在 32028 这个进程生命周期内成立**：32028 于 20:01:26 启动、20:02:48–20:04:40 实测 **0% CPU / 10–12 线程**（空闲基线），20:12 V1 产生 step.ended 后 20:13:05 起对账；但同一机制在 27100（00:59:45 起）与更早进程里已连续跑了数周。

---

## 1. 日志形态（流式统计，非全量载入）

**文件**：`modules/模块0_核适配层/data/logs/bridge.log`

| 指标 | 值 |
|---|---|
| 大小 / 行数 | 699,475,144 B / **6,875,118** 行 |
| 行长 | 均值 101.7 B；0–199B = 6,643,101 行；200–399B = 231,610；400+ = 407；**最大 551 B**（无异常大行） |
| 级别 | INFO 6,287,122 / WARNING 9,629 / ERROR 573,690 / DEBUG 4,349 |
| 时间跨度 | 2026-09-05 20:43:12 → **2026-10-28 20:23:55** |
| 无堆栈 | 无多行 Traceback（36 行含 `File "` 文本，均为单行错误信息） |
| 轮转 | **无**（`u0_http_bridge.py:3363-3404` `_AsyncLogWriter` 只 append，无 maxBytes/backupCount；`:3418` 直接 `bridge.log`） |

**按天行数**（峰值 10-06 = 717,187）说明这是长期累积：09-05…09-30（612,535）…10-06（717,187）…10-11（559,672）…10-28（26,978）。

**本轮窗口（20:13–20:24）逐分钟**：17 / 8 / 8 / 10 / 12 / 10 / 3 / 6 / 5 / 6 / 9 = **94 行**。
其中**完成的入站请求只有 4 个**（3×`GET /api/session/status` + 1×`GET /api/session/ses_x/message`，均 ≤20:13:10）。
⇒ **20:13:10 之后确实 0 客户端，而 CPU 仍 ~99%**：CPU 与请求负载无关。

**对账行形态**（尾部原样，`bridge_spin_tail.txt`）：

```
20:13:05 checkpoint 'b8_d1_step6' 在 U1 日志中无记录，源 C 视为无治理决策记录
20:13:15 checkpoint 'd10_final' ...
...
20:17:37 checkpoint 信号事件已落账 U1 日志：id=1967a186-...
20:17:37 锚点三方对账：checkpoint 'F24:CG:C1:B03-D08-3835538' 标记为人类直接介入/外部变更
         （锚点状态 未闭合 != 投影状态 当前不可判定 且无治理决策支撑），已落 U1 留痕
...
20:23:55 checkpoint 'sandbox:subagent-connectivity:anchor-01' 在 U1 日志中无记录...
```

- 频率：**每个 checkpoint 引用 1 行，间隔 6–13s**（不是 11s 一组，而是"一个锚点 ≈ 一次全量回放"），20:13:05→20:23:55 共 **75 个引用**，顺序 = `.anchors/*.json` 的**大小写不敏感字典序遍历**（b8→d9→E28→f13→F13→F19→F24→h5→health→Probe→r4→restart→S2→S3a→S3b→S4.5→S5→Sandbox→sandbox），即**一趟完整 `reconcile_all`**。
- 无 JSON 正文重复、无错误堆栈；ERROR 主题是历史连接中断（`ConnectionAbortedError` 等），非本轮。

---

## 2. 源码机制（可定位到行）

### 2.1 触发：每个 step.ended 提交一次全量对账，**无合并/无去重/无节流**

`modules/模块0_核适配层/u0_governance_consumer.py`

- `:273-280` 注释自述：*"reconcile_all 实测 5-9s（N 锚点 × 每次全量 JSONL 账本扫描，O(N×账本行数)）… 单 worker 串行"*
  → 该 5–9s 是**单锚点**量级；锚点涨到 86 后单趟就是分钟级，设计假设已失效。
- `:2572-2574`
  ```python
  if event.get("type") == "session.next.step.ended":
      _settle_pending_anchors()
      _RECONCILE_EXECUTOR.submit(reconcile_all)     # ← 每个 step 一次，无 coalescing
  ```
  单 worker (`max_workers=1`, `:278`) ⇒ **提交速率 > 消费速率时队列无界堆积**。
- `:2778-2785` `reconcile_all()` → `reconcile_anchors(read_anchor_states())`
- `:2755-2775` `read_anchor_states()` 遍历 `.anchors/*.json`（86 个文件 / 86 个唯一 id）

另有 HTTP 入口 `u0_http_bridge.py:1807-1811`（`POST /api/governance/reconcile`）调用同一函数；本轮无该端点完成日志，主力触发是 `step.ended`。

### 2.2 放大器：**每个锚点 × 整份账本 × 逐行 jsonschema**

`modules/模块2_状态投影引擎/u2_upgrade_reconcile.py`

- `:392-479` 对 `refs` 逐个循环；每个 ref 走 `_replay_events()`（源 C）**两次语义扫描**（源 B 复用同一 events）。
- `:254-286` `_replay_events` → `ledger.replay(ref)`

`modules/模块1_治理事件日志/u1_governance_ledger.py`

- `:160-190` `_replay`：**打开整份 events.jsonl，逐行 `json.loads`，并对每一行执行 `jsonschema.validate`**（`:183`），最后才在内存里按 `checkpoint_ref` 过滤（`:196`）。
  ⇒ 时间复杂度 **O(锚点数 × 账本行数)**，且每行都付 jsonschema 的纯 Python 开销。

### 2.3 正反馈：12 条锚点永远"不一致"，每趟**重复追加** 12 条 U1 事件

- `:300-306` `_extract_gn004_conclusion` **恒返回 `None`**（S3b 预留未接线）
- `:309-321` `_projected_status` → `evaluate_closure(..., None)` ⇒ **恒为"当前不可判定"**
- `:444-469` 源 A（锚点状态）≠ 源 B（恒"当前不可判定"）且源 C 无支撑 ⇒ `human_intervention=True` → `_log_human_intervention()`
- `:353-389` `_log_human_intervention` **每次都用新 UUID append 一条 `状态_标注`**，**无"同一锚点/同一状态已标注"去重**

`.anchors` 实测：**86 个 json / 86 个唯一 id；74 个"当前不可判定"（一致）、8 个"未闭合" + 4 个"已闭合"（永久不一致）** = **每趟固定追加 12 条**。

证据闭合：**今日 U1 新增 1,483 行，其中 B7 人类介入标注 1,456 行 / 12 = 121.3 趟**，与日志中 `b8_d1_step6` 出现的 **122 个趟起点**几乎完全一致（差 1 为跨零点/截断）。单条 `S2:probe` 已累积 **542 条**同 rationale 事件，今日 **122 条**。

### 2.4 为什么是"一个核 100%"且拖垮健康度

`jsonschema` 是纯 Python → **GIL 绑定**。单线程对账跑满时：

- 桥的 asyncio 全局 loop、`ThreadingHTTPServer` handler 线程、SSE 写泵全部被 GIL 抢占；
- 表现就是：healthz 变慢（67–104ms）、SSE 帧延迟、客户端超时后 `FIN` 而 handler 卡在等 GIL → **CLOSE_WAIT 堆积**（19:35 形态）。

### 2.5 与 `bridgeCounters` / 日志的关系

- 对账**不产生** `accepted/keepalive`（那是入站连接计数，`:2516-2529`）。
- 桥进程内 `touch_unit` 有 PID 守卫，**短路为内存写、不回环 HTTP**（`u0_http_bridge.py:1058-1073`）⇒ 对账 append 不会自造连接。
- 对账只产生 §1 的 checkpoint 行 + 少量 `sseWriteFrames`（治理事件注入）。
- **699MB 与轮转无关**：`_AsyncLogWriter` 无上限、无轮转；但单趟对账只有 ~75 行，日志增长不是 CPU 成因。

---

## 3. 时序关联（V1）与 19:35 对比

### 3.1 32028 生命周期

| 时刻 | 事件 | 证据 |
|---|---|---|
| 20:01:26 | 32028 启动（guard respawn） | `bridge8770_spin_pre_r9.json` create_time |
| 20:02:48–20:04:40 | **0% CPU / 10–12 线程 / CLOSE_WAIT 0**（空闲基线） | `bridge8770_observation_r9.json` 13 样本 |
| 20:12:31–20:12:53 | V1：建会话 → GN-004 probe → `子会话 … 已 idle 且无 step-finish（静默终止）` | `bridge.log` |
| **20:13:05** | **首个对账行 `b8_d1_step6`**（= 新一趟开始；正好在 step 结算后 ~12s） | `bridge.log` |
| 20:13:05–20:23:55 | 75 个锚点、6–13s/个；**20:13:10 后 0 入站请求** | §1 |
| 20:24:01 | 单 PID 停桥（本次诊断前） | `bridge8770_spin_stop_r9.md §二` |

**CPU 算术**：累计 CPU **623.53s**，窗口 20:13:05→20:24:01 ≈ **656s**，比例 **95%**：623.53s 几乎全部落在这一趟对账里 —— 与"进程只在 20:13 后忙"完全吻合，也排除了"全天都在自旋"的另一种解释（该进程并非全天自旋）。

### 3.2 但机制是长期的（不是本轮新 bug）

- 日志中 `b8_d1_step6`（= 每趟第一个锚点）出现次数：**2026-09-26 起 3,149 次；今日 122 次**；今日起点从 `01:23:51` 到 `20:13:05`，**平均间隔 9.3 分钟，后半夜无人操作时仍每 8–13 分钟一趟**。
- 间隔随时间变长（04:00 ≈ 8min → 19:36/19:50 ≈ 14min）——正是账本变大导致回放变慢的正反馈。
- 后半夜的触发源已取证：核库 `part` 表 02:50–04:10 有 **59 个 `step-start` / 59 个 `step-finish`，全在会话 `ses_e82e24b96ffeKCrCeSWIvOecIL`**（同一 V1 会话）⇒ **step 速率 ≈ 1/80s，远大于对账消费速率（1/9min）**，队列必然无界堆积。

### 3.3 19:35（27100）vs 20:13（32028）

| 维度 | 19:35 / 27100 | 20:13 / 32028 |
|---|---|---|
| 对账是否在跑 | **是**（19:30 起处于某趟中段；**19:36:45 又起新一趟**⇒已有排队） | **是**（单趟 20:13→20:24） |
| CPU | 99.9% | 96.8–100% |
| 客户端 | dev-14 electron **222** 条连接（232 FIN_WAIT2） | 0（20:13:10 后） |
| 服务端 | **243 CLOSE_WAIT / 136 线程 / healthz 拒连** | CLOSE_WAIT ≤2 / 7 线程 / healthz 200 |
| 连因链 | 222 连接 + **GIL 饥饿** ⇒ handler 卡在等 GIL、peer FIN 后不回收 ⇒ CLOSE_WAIT 洪水 ⇒ guard 因 `skipped_occupied` 不自愈 | 无连接风暴，只剩纯算力占用 |
| 判定 | **同一算力放大器（B7 对账）**，不同外部诱因/不同表象 | 同左 |

> 诚实边界：19:35 的 222 条连接是 renderer 侧突发（`20261008_模块0_桥SSE池缺陷修复.md:23` 记载过同类 SSE 池/连接滞留），**不能证明由对账直接产生**；能证明的是"客户端 FIN 之后 handler 长期不回收"与 GIL 饥饿一致，且对账当时确在运行。故 19:35 与 20:13 **同根因**（算力放大器）**不同触发**；CLOSE_WAIT 一段置信度中。

---

## 4. 可复现性（离线，未启任何进程）

**已用离线只读复现"为什么单趟要 13 分钟"**（读同一份真实账本与 schema，不写任何文件）：

```
$ python  # 只读
validated 10107 lines in 9.345 s   # 逐行 jsonschema.validate
json-only                    0.079 s   # 仅 json.loads
=> jsonschema 占 99.2%，放大 118×
=> 86 锚点 × 9.345s = 803.7s ≈ 13.4 min/趟（当前账本 5,042,539 B / 10,107 行）
```

与观测吻合：15–19 点后的趟间隔 11–14 分钟；20:13 那趟 75 个锚点用 650s（8.7s/锚点，账本当时略小）。

**是否需要启桥复现？不需要。** 单趟耗时 = 锚点数 × 单次 `_replay` 耗时，两项均已在离线侧实测/枚举；CPU 归属由 95% 算术闭合。
（若后续要复验"单 worker 队列堆积"，那是唯一需要真实进程的实验，**必先请示**，且须在修好 `_replay` 之后做，否则一启就复现风暴。）

---

## 5. 配置 / 环境

| 项 | 值 | 说明 |
|---|---|---|
| 容量参数单点 | `modules/模块0_核适配层/u0_capacity_params.py`：worker 24 / SSE 48 / HTTP 32 / backlog 128 / connections 128 | 与本次无关（负载侧空闲） |
| guard | `u0_bridge_standalone.py:264-291` 只做"guard 状态 + healthz + sidecar pid"，**不监控 CPU/线程** | 解释了"guard 不 respawn、也不记录自旋" |
| sidecar | `bridge_instance.json` 在事故期缺失（`bridge8770_recovery_r9.md §一`）；`_sidecar_kernel_reconciler` 每 60s（`:3233-3241`） | 消费者失明属并行问题，非本因 |
| 账本路径 | `EUREKA_LEDGER_PATH` 未设置 ⇒ 默认 `模块1…/data/events.jsonl` | 单实例一致 |
| 锚点目录 | `EUREKA_BRIDGE_ANCHORS_DIR` 未设置 ⇒ 默认 `.anchors`（86 个） | 见 §7 选项 |
| 日志轮转 | **无** | §1 |

**近期漂移**：未发现能解释本次的配置漂移；本因是长期代码结构（`_replay` 全量校验 + 无合并 + 无去重），与 10-19 的"自掩蔽修复"（`u2_upgrade_reconcile.py:334-336` 排除 `系统自动` 源）叠加后，使"重复追加"成为唯一后果（该修复本身正确）。

---

## 6. 最小恢复 / 修复选项

> 所有选项都不改 `public/`、不删日志；涉及治理语义的改动需 GN-004 + 人类裁决。

### A. 重启 + 日志轮转（止血，不治本）

- 动作：`u0_bridge_standalone`（或 guard）拉起新桥；`bridge.log` **改名归档**（不删）。
- 代价：~1 分钟；风险：**第一个 step.ended 后 ~1 个对账趟内（≤13min）必然复现 100% CPU**；轮转只解决 699MB，不解决 CPU。
- 前置：人类授权；观察窗内不接 agent 回合。
- 结论：**只在"别的支线立刻需要 8770 做只读检查"时用**，不能当恢复。

### B. 修循环 + 测试（唯一治本）

按收益排序（建议一个 WP 全做）：

1. **`_replay` 不再逐行 jsonschema**：append 时已校验（`:141`），回放只 `json.loads`（必要时仅对"命中该 ref 的行"校验）⇒ 实测 **118×**。
2. **单趟只读一次账本**：`reconcile_anchors` 先一次性 `iter` 全账本并按 `checkpoint_ref` 分桶，再逐 ref 判定 ⇒ O(M) 而非 O(N×M)。
3. **提交合并**：`_RECONCILE_EXECUTOR` 改成「脏标记 + 尾随一次」或最小间隔（如 ≥60s），队列深度硬上限 1–2，丢弃中间趟（对账是幂等诊断，丢中间趟无损）。
4. **标注去重**：`_log_human_intervention` 仅当锚点 mtime 晚于该 ref 最后一条标注时才 append（否则每趟 +12 条永不收敛）。
5. **GN-004 结论接线或显式开关**：`_extract_gn004_conclusion` 恒 `None` 使 12 条锚点"永远不一致"；在接线前应对这 12 条做"已知形态"抑制，而不是每趟落账。
6. **日志轮转**：`RotatingFileHandler` 语义或 writer 内置 maxBytes/backupCount（保留归档，不删）。
- 测试（通道 A + 红先证）：合成 1 万行账本的 L1 单测——`_replay` p95 < 200ms；86 锚点单趟 < 2s；**第二趟 append 数 = 0**；100 次 submit → 执行 ≤2 趟。通道 B 用既有探针注入一次真实回合，判据 = 一次 step.ended 后 CPU 峰值 < 30% 且 5 分钟内回落。
- 代价：1–2 WP；风险：改动落在治理账本语义面（去重/跳过），**须 GN-004 + 人类批准**；`append` 侧校验必须保留。

### C. SI 私面桥/核替代（不修代码即可继续 live）

- 动作：`start_dev.py --self-iteration`（自管核 24096 / 桥 28770），共享 8770 维持关闭；符合 `AGENTS §4.13 R-04#3`（SI 替代覆盖，注明"非共享面执行"）。
- 代价：~3.6GB / boot ~80s；风险：共享面覆盖仍为红/未覆盖；资源门需复核。
- 结论：**短期解 live 阻塞的首选**（与 B 并行推进）。

### D. 停 live 立案（最保守）

- 冻结现状、登记审计、等 B；不占资源、不再触发对账。
- 代价：live 进度暂停；风险：其他支线如需 8770 仍会撞同一问题。

**建议**：C（立刻解 live）+ B（根治，优先做 1/2/3/4）；A 仅在"必须马上给 8770 只读服务"时用并明示会复发；D 作为无 live 需求时的默认。

---

## 7. 共享桥能否安全重启 / 重启后如何验证

**物理上可以安全重启**：8770 已 CLOSED、guard 已停、核 4096 健康、无残留占口；`reconcile` 只 append 账本，不存在写坏风险；空闲基线已实证（20:02–20:04：0% CPU / 10–12 线程 / CLOSE_WAIT 0）。

**但它不是"恢复"**：只要发生一次 eureka 回合的 `session.next.step.ended`，就会在数秒内再次进入 100% CPU（单核 ~13 分钟/趟），多回合则排队。⇒ **在 B 落地前，重启只应用于"只读检查窗口"，不能支撑多客户端 live。**

有界观察项（总计 ≤5 分钟，禁 agent 回合）：

| 阶段 | 采样 | 通过判据 |
|---|---|---|
| 冷启 0–60s | 每 5s：CPU / 线程 / CLOSE_WAIT / healthz | CPU < 10%、线程 10–12、CLOSE_WAIT 0、healthz 200 |
| 单次受控回合后 0–5min | 每 10s + tail `bridge.log` | **预期复现**：CPU 90–100%（单核）、checkpoint 行 ~1/7s、账本每趟 +12 行；出现即判定"未修复"，停止继续注入 |

（本项目已有"器械自检 + 红先证"纪律：上述判据须先证能红——用"故意断言的错误期望"跑一次 RED，再跑 GREEN，二者同时成立才算判据有效。）

---

## 8. 重复性统计

**可独立复核的**：

| 日期 | 现象 | 机制 | 证据 |
|---|---|---|---|
| 2026-10-08（前史） | 8770 CLOSE_WAIT 8–11、桥→核 35 条 ESTABLISHED 25 分钟不释放、SSE 池 32 被撑满 | SSE 池/僵尸连接（**不同机制**） | `20261008_模块0_桥SSE池缺陷修复.md:23` |
| 2026-10-11（前史） | 739 TIME_WAIT、~12.5 conn/s churn、10053 三小时 4.65 万次 | 连接 churn（**不同机制**） | `20261011_模块0_桥槽位解耦方案候选.md:31` |
| 2026-10-28 19:35 | 27100：99.9% CPU / 136 线程 / 243 CLOSE_WAIT / healthz 拒连；guard `skipped_occupied` 不自愈 | **B7 对账 GIL 饥饿 + 客户端 222 连接** | `bridge8770_incident_r9.json` + `bridge8770_recovery_r9.md` |
| 2026-10-28 20:13–20:24 | 32028：100% CPU / 0 客户端 / CLOSE_WAIT≤2 / healthz 200 | **同一 B7 对账，纯算力形态** | 本审计 |

**任务书载入的审计登记**（10-07×3、10-27×2，共 ≥5 次）：本轮只读检索**未逐条定位到对应档**（当前不可判定其具体机制）；从上表可见，至少 10-08/10-11 两次是**不同机制**，不能算作同一根因的重复。

**更重要的量级**：同一根因的执行次数并非"偶发 5 次"，而是**近连续**——`reconcile_all` 自 2026-09-26 起至少跑了 **3,149 趟**（今日 122 趟），后半夜无人操作时仍每 8–13 分钟一趟。也就是说：**"自旋"是常态化的算力占用，只有在 CPU/连接被采样时才暴露**；本轮不是新缺陷，是旧缺陷被测量到。

---

## 9. 复算命令（只读）

```powershell
# 1) 日志形状（流式，~25s）
python -c "import os,collections; p=r'modules\模块0_核适配层\data\logs\bridge.log'; n=0; L=collections.Counter(); t=0
for line in open(p,'rb'):
    n+=1; t+=len(line); L[len(line)//200*200]+=1
print(n,t,L)"

# 2) 单次回放耗时（jsonschema 放大）
python -c "import json,jsonschema,time; s=json.load(open(r'public\schema\governance_event_log.schema.json',encoding='utf-8')); p=r'modules\模块1_治理事件日志\data\events.jsonl'; t=time.perf_counter(); n=0
for line in open(p,encoding='utf-8'):
    if line.strip(): jsonschema.validate(json.loads(line),schema=s); n+=1
print(n, round(time.perf_counter()-t,3))"

# 3) 趟起点（= 每趟首个锚点 b8_d1_step6）
python -c "p=r'modules\模块0_核适配层\data\logs\bridge.log'; pat=('checkpoint '+chr(39)+'b8_d1_step6'+chr(39)).encode()
print(sum(1 for l in open(p,'rb') if pat in l))"

# 4) 锚点状态分布
python -c "import os,json,collections; d=r'.anchors'; st=collections.Counter()
for n in os.listdir(d):
    if n.endswith('.json'):
        o=json.load(open(os.path.join(d,n),encoding='utf-8')); st[str(o.get('status'))]+=1
print(len([x for x in os.listdir(d) if x.endswith('.json')]), st)"
```

---

## 10. 当前不可判定项（诚实边界）

1. `bridgeCounters 424→462` 的**时间戳**未记录：无法判定是否发生在"完全 0 客户端"之后（日志显示 20:13:10 后仅 4 个完成请求）。不影响 CPU 归因。
2. `workerBusy=1` 在 0 客户端时的持有者：可能是未回收的 SSE/handler（与 19:35 同源），也可能是一个仍在跑的对账 HTTP 请求；无进程栈可查（已停）⇒ 当前不可判定。
3. 19:35 的 222 条客户端连接是独立诱因还是对账延迟的次生现象：**当前不可判定**（无 renderer 侧连接创建时刻证据）。
4. 任务书提到的 10-07×3 / 10-27×2 审计登记条目：本轮未定位到原档，未计入同根因统计。
