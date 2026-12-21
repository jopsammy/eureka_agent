# R15.5 · 停手汇报（结论先行）

> 角色：R15.5 **新中层**。本文件不自闭合、不替代 R15 四锚 / 人类裁决。
> 人类裁决：① 继续修；② 全分量端到端；③ 下级委派载波普尔；④ 先刺探定位干净 → 再修 → 再跑 R16 → 出 report；⑤ 复杂/不明确/≥3 轮 → **停手汇报**。
> **本回合按 ⑤ 停手**：1 轮无跑取证完成，T3 需 1 轮消融，其复现条件（~20 会话风暴）风险高。

---

## 1. 最重要的更正（省掉一轮无效工作）

**「E14 未采全分量」不成立。** 全分量**逐样本已采**（`probe_r15_e14.py:115` `R13_METRIC_FIELDS`，`run_e14.py:903-904` 落 `case.json.metrics`），缺的只是 **`run_e14.py:991-1058 aggregate()` 的汇总**与 report 呈现。

→ 已用只读复算补齐，**零新跑**：`components_n21.{json,md}`（脚本 `analyze_e14_components.py`，可复算）。

### n=21 全分量（E14 证据复算）

| 分量 | n | min | p50 | p95 | max |
|---|---:|---:|---:|---:|---:|
| `D_total` | 21 | 390.1 | **646.5** | 1173.0 | 1397.0 |
| `A_main` | 21 | 109.4 | **141.2** | 521.5 | 788.5 |
| `B_render` | 21 | 225.9 | **492.1** | 667.4 | 704.7 |
| `D_commit` | 21 | 96.8 | **129.6** | 189.5 | 199.2 |
| `D_DOM` | 21 | 36.3 | **359.5** | 489.2 | 561.6 |
| `D_abort` | 21 | 25.3 | **37.2** | 368.5 | 428.5 |
| `post_idle` | 21 | 0.0 | **65.0** | 196.0 | 234.0 |

> `D_commit p50 129.6 > 80ms`：该 80ms 是 W3/C-1 的 **B 臂**判据，E14 path 全 `iso`，**不可据此宣称 W3 或反推 W3**。但 R16 report 必须带上它。

---

## 2. 5 类样本（1 fast + 4 tails + 1 control，全部来自真实证据）

| 类 | case | post_idle | wake_d | poll2_d | 归因 | 级别 |
|---|---|---:|---:|---:|---|---|
| F 快路径 | c01 | 63 | 55 | 8 | 设计内 | — |
| T1 首拍陈旧 | c03 | 100 | 65 | 36 | 首拍仅回显 mirror busy，无权取 fresh | **代码级已定位** |
| T2 fresh RTT | c07 | 109 | 64 | 46 | 拍间隔 50 + fresh RTT 46 | **代码级已定位** |
| T3 等待窗饥饿 | c16 / c18 | 196 / 234 | 189 / 204 | 8 / 30 | 50ms 定时器被拉长 139–154ms | **UNDECIDABLE（待 1 轮消融）** |
| C 对照/离群 | c28 | 0 | — | — | 首拍即 false | 对照 |

**结构性铁证**：每案 `frame_emit.atMs` **逐毫秒等于**第二拍 `confirm_poll.t` ⇒ `post_idle ≡ wake tick + poll2`（21/21 成立）。

---

## 3. 四个尾的根因（摘要；全文 → `root_cause.md`）

### T1 · c03（100ms）——首拍对 mirror busy 无第二证据源

- 核真相在 poll1 结束**前 2ms** 已清 busy（`kernel_clear=62.2ms` vs `poll1_end=64.2ms`），poll1 仍返回 `true`。
- **代码**：`EurekaAgentService.ts:4699-4708` + `:234-237`（`AFTER_BUSY_POLLS=2`）——`busyPolls==1` 时直接 `Promise.resolve(true)`，**零 fresh**。
- 触发：停止点击后 ~60ms 内核清 busy ⇒ 必多付一拍。

### T2 · c07（109ms）——拍间隔 + fresh RTT（设计下限）

- `wake 64ms + fresh 46ms`；首拍 busy 判定**正确**，非错判。
- **代码**：`EurekaAgentService.ts:164`（50ms）+ `:4301-4329`（唤醒只认目标 sid 事件）+ **`:4500`（`event.type !== 'session.status'` 直接 return ⇒ `session.idle` 不唤醒）** + `:4649-4669`（fresh 500ms 超时）。
- **结构性事实**：核 `/session/status` 清 busy 后，SSE 的 `session.status(idle)` 晚 **0.04–7.2s** 到达（c16 = 7247ms）。⇒ busy-clear 这条路上「事件唤醒」**结构性失效**，每一停必吃满一拍。

### T3 · c16/c18（196/234ms）——等待拍被拉长，机制未定论

- `wake_d 189/204`；等待窗内 24/27 条镜像状态事件日志；**其余 19 案为 0**；相关系数 0.995（双峰）。
- 等待窗内**无目标 sid 事件** ⇒ 不是提前唤醒，是**两个 50ms 定时器都被推迟**。
- **候选（不得当结论）**：(a) 每事件两条同步日志的 stdout 阻塞；(b) OS 调度剥夺；(c) SSE 分块 + 定时器顺延。
- 已排除：poll 慢、renderer long task、提前唤醒。
- 热点代码：`EurekaAgentService.ts:4419-4443`（`recordKernelBusyMirrorDelta` 每事件两条日志）。
- 区分实验已设计：`probe_design.md §1`（4 臂 + 事件环滞后探针 + `cpuUsage` 差）。

---

## 4. 关键附带发现（影响 R16 数字可信度）

1. **实例状态污染（D-T3）**：c16 时 dev 实例已累计 **29 个会话**，内核持续广播全量 `session.status`（52 事件/s）⇒ 主进程日志风暴。**干净实例与风暴实例的 post_idle 不可混算**。R16 必须分臂报告。
2. **仪器放大**：`EUREKA_F02R9B_INSTRUMENT=1` 全实例开启 ⇒ 每状态事件**两条**日志（`F20-MIRROR-DIAG evt` 产品侧 + `F02R9B mirror_event` 仪器侧）。T3 的尾可能部分是**器械诱导**（D-T2 风险）——消融必须区分。
3. **写面登记漂移**：Q-1 已在 `tasks.md §六` **裁决为「已授」**，但
   - `cherry-write-surface.md`（AGENTS §4.2.1 声明的**唯一授权清单**）**没有 R15 行**；
   - E11 实际写点 `probeKernelBusyForStop`（`EurekaAgentService.ts:4630-4735`）**不在**令牌 ②（3960-4310）/③（5840-5940）/④（4465-4488）字面范围内。
   → 属**留痕缺口**，不是阻塞（决定已下），但须补登记，否则后续支线会按「未列名 = 不可写」判违规。

---

## 5. 为什么现在停手（而非继续跑）

| 理由 | 依据 |
|---|---|
| ① T3 需 **1 轮消融**才能定论；但复现需 ~20 会话风暴 + 2 次实例起停（A0/A1 各一）；若首次不复现 → 进入第 3 轮 | 人类裁决 5「≥3 轮 → 停手」 |
| ② 资源门在取证中曾 **BLOCKED**（avail 5647.6MB < 6144），10 分钟后恢复 13939.8MB —— 说明外部负载波动大，长跑不稳 | `resources_gate.json` |
| ③ 两个修复方向需**人类先确认语义**（��文 §6），否则改了也要回退 | E-7 L3 / §4.11 奠基性权衡 |
| ④ 「全分量」交付物**已零成本完成**，继续跑不会提升结论强度 | 本文 §1 |

> **未做的取证**（不冒充完成）：§2 的 4 臂消融、R16 n≥21、独立第三方盲复算。

---

## 6. 需人类裁决（选择题，不是填空题）

### Q-A 修复语义（阻塞 F2，`session.idle` 作唤醒）

- 现状：`EurekaAgentService.ts:4500` 只让 `session.status` 进 mirror；`session.idle` 被完全忽略 ⇒ 等待器永不提前醒。
- 待决：**是否允许把 `session.idle` 只当「唤醒信号」**（唤醒 ≠ 证据；下一拍 `pollBusy` 仍取 fresh 核快照为唯一证据）？
- 选项：**A** 允许（推荐；不改 spec §2.1「不得成为第二真相」，因为不写 busy 集、不作 idle 证据）／**B** 不允许（A-3 只能靠降拍间隔或降 fresh RTT）／**C** 先只做 F1+F3，F2 搁置。

### Q-B A-3 目标可达性

- 结构性下限 = 拍间隔 50ms + fresh RTT 6–46ms ⇒ 单靠 F1/F3，p95 大致落在 56–96ms + 饥饿余量。
- 待决：**p95≤100ms 是否接受「必须同时修 F2 或降拍间隔」**？
- 选项：**A** 接受（按 `probe_design.md §2` F1+F2+F3 全做）／**B** 只做 F1+F3，p95 可能 100–120，届时按实测判 FAIL 并登记／**C** 重新审视 50ms 拍间隔标定（需重算 E11 的 `AFTER_BUSY_POLLS=2` 与 `MAX=3` 预算）。

### Q-C R16 是否启动

- 选项：**A** 先跑 `probe_design.md §1` 消融（2 实例 × 4 臂），定位 T3 后再修、再 R16（推荐）／**B** 跳过消融，直接修 F1+F3，R16 时用「干净臂 + 风暴臂」两臂分报／**C** 只交当前全分量 + 根因，R16 由主线另排。

### Q-D 写面登记

- 选项：**A** 把 R15 行补进 `cherry-write-surface.md`（含实际落点 4630-4735）／**B** 认定 `tasks.md §零.1` 已足够，登记不改（风险：与 AGENTS §4.2.1「唯一授权清单」冲突）／**C** 由 Geass 走 s0601。

---

## 7. 残余（显式登记，不沉默）

| # | 项 | 性质 |
|---|---|---|
| ① | T3 机制未定论（3 候选） | 取证缺口，待消融 |
| ② | 独立盲复算未做（资源/预算） | 本复算脚本可复算，但**自审不算独立复核** |
| ③ | `cherry-write-surface.md` 无 R15 行；E11 实际落点超出令牌字面 | 留痕缺口 |
| ④ | SSE busy-clear 滞后 0.04–7.2s（泵 churn 残余，E14-U3） | 既有残余，未修 |
| ⑤ | `A_main p95 521.5` / `D_DOM p95 489.2` 另有长尾（c11/c26/c02） | **与 post_idle 无关的独立尾**，R16 必须带上并归因 |
| ⑥ | A-2 口径冲突（E14-U1） | 仍待裁，本文件不重开 |
| ⑦ | R15 未闭合；W3 未启动（`D_commit p50 129.6>80`，无 paired/`layout_hash`） | 维持 |

---

## 8. 下一步（若人类批 Q-C=A）

1. 补 `cherry-write-surface.md` R15 行（Q-D）。
2. 跑 `probe_design.md §1` 四臂消融（adapter 入口、offset 新槽、按批 ≤300s）。
3. T3 定论 → 落 F1/F2/F3（红先证 → 绿 → 回归）。
4. R16：n≥21、干净臂 + 风暴臂分报、全 7 分量、保留 `post_idle p95≤100`。
5. 出 HTML report（含 5 类样本、四尾归因、配对表、manifest）。

---

## 9. 证据索引

| 内容 | 路径 |
|---|---|
| 全分量复算（脚本/数据/表） | `test_reports/r15_5/{analyze_e14_components.py,components_n21.json,components_n21.md}` |
| 四尾代码级根因 | `test_reports/r15_5/root_cause.md` |
| 消融 + R16 设计 | `test_reports/r15_5/probe_design.md` |
| 资源门快照 | `test_reports/r15_5/resources_gate.json` |
| 原始证据根 | `test_reports/r15/w1/e14/**` |
