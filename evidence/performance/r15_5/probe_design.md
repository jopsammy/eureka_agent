# R15.5 · 探针设计与 R16 门（可执行，未跑）

> 本文件 = 待执行的实验设计。**未跑**的原因见 `README.md §5`（人类裁决 5：首轮后停手汇报）。
> 所有命令必须经 F40 唯一入口（`test_reports/_harness/test_entry_adapter.py`），单案 ≤120s / 整轮 ≤300s / step ≤30s / stall ≤30s，`avail ≥ 6144MB`，不 retry。

---

## 1. 待消融的唯一问题（T3）

> **T3 问题**：`waitNextConfirmationTick` 的 50ms 等待拍在 c16/c18 被拉长到 189/204ms，同一等待窗内有 24/27 条镜像状态事件日志。是 (a) 同步 stdout 写阻塞、(b) OS 调度剥夺、(c) SSE 分块交付 + 定时器顺延？

### 1.1 观测面（先定，后打）

| 观测面 | 采什么 | 为什么能分辨 |
|---|---|---|
| 主进程事件环滞后探针（10ms interval） | max lag / p95 lag，逐窗记录 | (a)/(c) 会使 lag 尖峰与事件批对齐；(b) 也会，但 CPU 差可分辨 |
| `process.cpuUsage()` 跨窗差分 | wall Δ 与 cpu Δ | **cpuΔ≈0 且 wallΔ≈190ms ⇒ (b) 调度剥夺**；cpuΔ≈wallΔ ⇒ (a)/(c) 自身占用 |
| `F02R9B wake_start/wake_end` | 现有 | 复现判据（wake_d>150） |
| 每次 `logger.info` 前后的 `hrtime` | 单次写耗时 | 直接量化 (a) |

> 事件环滞后探针必须 **env-gated、默认 OFF、可整体移除**，落在 R15 令牌 ③（stop 确认区段）内，且不进判据、不改业务分支。

### 1.2 四个臂（同实例内 A/B，逐样本 paired）

| 臂 | 条件 | 目的 |
|---|---|---|
| **A0** baseline | `EUREKA_F02R9B_INSTRUMENT=1`，pre-seed 20 idle 会话（造风暴） | 复现 c16/c18 形态（期望 wake_d>150） |
| **A1** 去仪器 | 同 A0，但 `EUREKA_F02R9B_INSTRUMENT` 关（需重启实例，故 A0/A1 为**两次实例**，条件其余全同） | 若 lag 峰腰斩 ⇒ (a) 半量 |
| **A2** 去产品诊断 | 同 A0，临时把 `F20-MIRROR-DIAG evt` 降为 1/64 抽样（可回退补丁） | 若 lag 峰消失 ⇒ (a) 成立 |
| **A3** 无风暴对照 | 干净 userData，单会话 | 若 lag 峰消失且 wake_d 回 51–66 ⇒ 风暴是必要条件 |

**判据**：

- (a) 成立 ⇔ A2 的 `wake_d p95 ≤ 100ms` 且 A3 同样 ≤100，且 A0 复现 >150；
- (b) 成立 ⇔ A1/A2 仍有 >150 且 cpuΔ/wallΔ < 0.1；
- (c) 成立 ⇔ A0–A2 同形态，而 SSE 交付间隔直方图呈 50ms 量化。

**红先证**：先跑 A0 断言 `wake_d > 150`（若 A0 不复现 ⇒ 该案 `UNDECIDABLE`，不是产品绿）。

### 1.3 复现成本风险（为什么不盲跑）

- 风暴需要实例内累计 ~20 会话；E14 里 53 案跑完自然积累，c16/c18 才命中**时间碰撞**（19/21 案等待窗内 0 事件）。
- 若要确定性复现，须**结构性**造：预建 20 个 idle 会话 + 让停止点击落在事件批内。这是「结构性触发 + 多样本」，不是 `sleep` 撞概率；但仍需 2 次实例起停（A0/A1 各一）+ 2 组采样。

---

## 2. 修复清单（按依赖排序；每条须红先证）

| # | 修复 | 写面 | 判据（红 → 绿） | 风险 |
|---|---|---|---|---|
| **F1** | 首拍 mirror-busy 允许**一次**有界 fresh（把 `AFTER_BUSY_POLLS` 从 2 降到 1，或首拍即 fresh，受 `MAX/MIN_INTERVAL` 约束） | `EurekaAgentService.ts` 令牌 ②/③ 邻域（`:234-249`、`:4686-4735`） | RED：`busyPolls==1 ∧ mirrorBusy ∧ 无 fresh ⇒ 返回 true` → GREEN：返回 fresh 结果 | 每停多 1 次核快照（≤3 次/停，受 E11 预算约束）；**需复核 E11 的「第 2 拍起才复检」标定依据**（`:223-233`）是否被推翻 |
| **F2** | `session.idle`（无 terminal 载荷）作为**唤醒信号**（只 `notifyKernelBusyMirrorWaiters`，**不写入 busy 集**、不作 idle 证据） | `EurekaAgentService.ts` 令牌 ②（`:4452-4509`） | RED：`session.idle` 到达后等待器未醒（超时 50ms）→ GREEN：等待器立即醒且 `pollBusy` 仍为唯一证据 | **契约敏感**：spec §2.1 规则 2「`session.idle` 只允许作 legacy edge view，不得成为第二真相」——本修复只作**唤醒**、不作证据，需人类确认该解释成立 |
| **F3** | 等待拍对事件环饥饿的鲁棒化：用 `setTimeout` 的**到期校正**（记录应醒时刻，醒后若已过期则立即进下一拍，不等下一批） | `ChildSessionCoordinator.ts:374-395` | RED：注入 190ms 事件环阻塞 ⇒ `post_idle > 100`；GREEN：阻塞解除后立即进拍 | 只改等待实现，不改判据、不改 poll 语义 |
| **F4** | （T3 消融后若 (a) 成立）把 `F20-MIRROR-DIAG evt` 从**每事件**降为抽样/聚合，或改异步批量写 | `EurekaAgentService.ts:4419-4443` | RED：风暴下 lag p95 > 40ms；GREEN：lag p95 < 10ms | 属诊断日志，不改语义；须人类确认可降噪 |
| **F5** | `fresh` 核快照 RTT（46ms，c07）：核/桥侧确认是否有可省的往返（桥 500ms 微缓存 bypass 路径） | `modules/模块0_核适配层/**`（免检区） | RED：fresh 读 p95 > 30ms；GREEN：≤30ms | 可能牵涉桥共享面（跨支线）→ 需协调 |

> **不做**：不调小 `STOP_BUSY_MIRROR_MAX_AGE_MS`（F-1 禁止）；不伪造 idle（F-2）；不改 p95 口径（人类已拒 C 选项）。

---

## 3. R16 门（全分量）

### 3.1 必须项

1. **n ≥ 21 valid**；不 retry；不混轮；同 provider/model `deepseek-flash`。
2. **实例状态受控**：报告必须同时给「干净臂（会话数 ≤2）」与「风暴臂（≥20）」两组，**不得混算 p50/p95**（否则 D-T3 状态污染 → 数字不可复现）。
3. **全分量 report**：`D_total / A_main / B_render / D_commit / D_DOM / D_abort / post_idle`，各自 n/p50/p95/min/max + 逐样本表（当前 E14 已具备数据，仅缺聚合——见 `components_n21.md`）。
4. **A-3 判据不变**：`post_idle p95 ≤ 100ms`；≥100ms 样本逐例归因。
5. **无效案**：如实标 invalid；`BLOCKED/UNDECIDABLE` 不得写成红/绿。
6. **器械自检 4 项**（reload/DOM/注入/进程）+ **红先证两跑制**。

### 3.2 新判据的红先证

| 判据 | RED（反事实，期望 AssertionError） | GREEN |
|---|---|---|
| 全分量完整性：OK 样本 7 字段非空 | 喂一个缺 `A_main` 的样本 → 断言失败 | 21/21 全非空 |
| F1：首拍不得无证据 busy | 现实现（`busyPolls==1` 直接 true） | 修复后返回 fresh |
| F2：`session.idle` 只唤醒不作证据 | 构造 idle 后 `pollBusy` 被短路 → 断言失败 | 仍走 fresh 证据 |
| A-3 p95 | 全 fallback-1200 分布 / n<21 | 实测分布 |

### 3.3 W3 仍不得启动

`D_commit p50 = 129.6ms > 80ms`（E14 path 全 `iso`），且无 paired A/B / `layout_hash` → C-1 不可判。R16 只做 A-3 分量复测，**不宣称 W3**。

---

## 4. 栈与纪律（复用 E14 已验证口径）

| 项 | 值 |
|---|---|
| offset | 领用新槽（避开 f17 保留段 1–10 与 64）；登记 `test_reports/instances/OFFSET_REGISTRY.md` |
| 专用桥 / 测试核 | 桥 877x（本实例）/ 核 2333x（隔离 data/DB/log） |
| 共享面 | 8770 / 23336 / 23333 / 4096 **只读 attach**，不重启 |
| 模型 | `deepseek:deepseek-flash`（`EUREKA_KERNEL_DEFAULT_MODEL`）+ `EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash`（provider contract 名，见 E14 I-1） |
| 启动 | `python -m 模块0_核适配层.u0_bridge_standalone`（cwd=`modules`，见 E14 I-2） |
| 清理 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；`u0_bridge_standalone --stop`；`kernel_launcher --stop` |
| 证据 | `test_reports/r15_5/<arm>/<case>/` + F40 九件 |
