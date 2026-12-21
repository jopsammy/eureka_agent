# F20 停止语义 · t_conv 分段插桩归因报告（供人类决策）

> **任务**：对「点停止 → 界面收敛」的 t_conv 做分段插桩归因，给出各段贡献占比、最大贡献段排序、优化空间与代价。
> **纪律**：不改产品语义 / 不改桥 / 不重启栈；仅只读观测（探针侧解析 dev stdout 毫秒锚点，零产品改动、零桥改动）。
> **方法**：显式调用 `popper-sword-coding`（定标尺 → 布探针 → 证据勘察 → 观测 → 红先证/器械自检）。
> **时钟口径**：探针 click wall（epoch，探测端）＞ dev stdout（主进程 ms 级，`test_reports/f20_live/env/start_dev_f20.log`）＞ 核 opencode.log（cancel 时刻）。

---

## 0. 分段定义（标尺）

`t_conv = ① + ② + ③ + ④ + ⑤`（单调且和闭合，残差 ≈ 0）：

| 段 | 定义 | 锚点（证据源） | 对应机制 |
|----|------|----------------|----------|
| ① dispatch | click → 主进程收到停链 | 探针 `click.wall` → dev stdout `P2 stopGovernanceChild invoked` | 渲染层→主进程 IPC |
| ② preflight | → 短路预检落盘 | dev stdout `F20 C1-3 stop short-circuit` | `shouldShortCircuitTaskStop` 三腿（本地 DB kind + 桥 `/api/governance/child/:id/status` + 核 busy 对账 `/api/session/status`） |
| ③ interrupt | → 最慢子内核 cancel | 核 opencode.log `cancel` | 会话流 `POST /api/session/:id/interrupt` → 桥 `_handle_interrupt_session` → 核 abort |
| ④ confirm | → C2 终态帧发射 | dev stdout `F20 terminal frame emitted` | 协调器 `stop()` 确认轮询：abort 后轮询核 busy（`getKernelBusySessionIdsCoalesced`，50ms 间隔 ×40）至 idle → 发帧（C2-1 单点发射） |
| ⑤ render | → t_conv（DOM 收敛） | 探针双计数器（`running==0 ∧ stopping==0 ∧ 块全终态`） | 帧发布 → 渲染层翻转 + 探针采样量化 |

> **口径提示**：C2 帧锚取「t_conv 之前最后一帧」（t_conv 之后的帧 = cascade 清理/孙辈冗余发射，非本期 3 子收敛触发源）。分段和闭合（J1）。

---

## 1. 分段数据（n=10 干净样本）

数据源 = 9 个既有干净样本（`b63k2_2026*.json`，与任务书给定集合逐位一致）+ 本次新增 1 轮 live（`b63k2_20261009_193126.json`，t_conv=3.227s）。

### 主口径：**逐子会话临界路径**（严格版，`f20_seg_perchild.py`）

临界子取「终态帧最晚」的受控子 → **10/10 轮临界子均为 task 子**（短路链），非 gov。

| 段 | 均值(s) | 中位(s) | 占比 | 依据 |
|----|--------|--------|------|------|
| ① dispatch | 0.038 | 0.034 | **1.4%** | click→P2 |
| ② preflight | **0.858** | 0.863 | **32.0%** | P2→短路落盘（三腿） |
| ③ interrupt | 0.301 | 0.349 | 11.2% | 短路→核 cancel |
| ④ confirm | **1.200** | 1.019 | **44.8%** | 核 cancel→C2 帧 |
| ⑤ render | 0.280 | 0.307 | 10.5% | C2 帧→t_conv |

### 副口径：**链式标记分解**（`f20_seg_attr.py`，事件标记沿链）

| 段 | 均值(s) | 中位(s) | 占比 |
|----|--------|--------|------|
| ipc/dispatch | 0.035 | 0.032 | 1.3% |
| preflight | 0.590 | 0.482 | 22.1% |
| interrupt | 0.576 | 0.454 | 21.5% |
| **confirm** | **1.196** | 0.988 | **44.7%** |
| render | 0.280 | 0.262 | 10.5% |

`front`（①+②+③）≈ 1.20s（44.7%）｜`tail`（④+⑤）≈ 1.48s（55.3%）。

### gov 腿（并行，非临界，`f20_seg_govpath.py`）

- gov 停链腿（gov P2 → gov 终态帧）均值 **1.864s**；其中 **gov P2 → 桥应答（P3）均值 1.783s**。
- 机制 = 桥 `_handle_child_interrupt`（`u0_http_bridge.py:1576-1587`）对 gov 子做 `interrupt_session` + **10×200ms busy 轮询**（最长 2s）后应答。**gov 腿虽长，但 10/10 轮其终态帧早于临界 task 子** ⇒ 非 t_conv 临界项。

---

## 2. 最大贡献段排序

1. **④ confirm（cancel→C2 帧）≈ 1.20s / 44.8%** —— 主导。
   - 机制：协调器 `stop()` 在 abort 后轮询核 busy 至 idle（`ChildSessionCoordinator.ts:203-212`；间隔 50ms、上限 40 拍 = 2s 预算；经 `getKernelBusySessionIdsCoalesced` 120ms TTL 快照，`EurekaAgentService.ts:3153`）。主体 = **核 abort→会话 idle 的结算延迟** + 轮询 RTT + 50ms 粒度 + ≤120ms 快照陈旧。确证 idle 后才发 C2 帧。
2. **② preflight（P2→短路落盘）≈ 0.86s / 32.0%** —— 次主导。
   - 机制：`shouldShortCircuitTaskStop` 三腿（`EurekaAgentService.ts:3653-3689`）：腿①本地 DB（500ms 上界）、腿②桥 gov-status GET、腿③核 busy 对账 GET（**全新鲜**，`settleTaskChildFromKernelTruth:3235`，不走 coalesce）；腿②③并行、各 1500ms 上界。P1 停止轮 + 级联停止轮各跑一遍（去重 TTL 1500ms，`STOP_PRECHECK_DEDUP_MS`）。
3. ③ interrupt（0.30s/11.2%）+ ⑤ render（0.28s/10.5%）+ ① dispatch（0.04s/1.4%）为小段。

> **根因（承 b6_3c §B.3）**：停链自身请求风暴（3 子 × 预检腿 + confirm 轮询 + 级联轮）逼近桥有界 worker 池（`BRIDGE_MAX_WORKERS=16`；W10-5 已扩 listen backlog 128），抬升桥↔核 RTT —— 同时放大 ②③④。

---

## 3. 优化空间 + 代价总表

| # | 目标段 | 优化动作 | 预计收益 | 代价 / 风险 | 触语义? | 需人类裁决? | 可行性 |
|---|--------|----------|----------|-------------|---------|-------------|--------|
| O1 | ② preflight | **预检去重扩围**：`STOP_PRECHECK_DEDUP_MS` 1500ms 覆盖不足（级联轮间隔可 >1.85s）→ 提升 TTL 或按「停止周期」键复用 | −0.2 ~ −0.4s | 低（仅复用只读判定；fail-safe 不变，缓存 false 只会走慢路径） | 否 | 否 | 高 |
| O2 | ② preflight | **腿③改走 coalesce 快照**（现 `settleTaskChildFromKernelTruth` 用全新鲜 `getKernelBusySessionIds`） | −0.1 ~ −0.3s | 中：腿③全新鲜是 f19e2 反激护栏（防陈旧 busy 误判 idle）；复用真实快照不构造 idle，但护栏语义需评估 | 近不变 | **是**（涉 f19e2 护栏） | 中 |
| O3 | ②+③ | **腿②③合并一次桥往返**（同窗共享 gov-status + busy 快照） | −0.1 ~ −0.2s | 中：改预检编排，三腿判据/护栏/开关保留 | 否 | 否 | 中 |
| O4 | ④（+②③根因） | **桥 accept 容量硬化 F2**：worker 数评估 + backlog（已 W10-5 128）+ accepted/rejected/queue 计数器 | **−0.3 ~ −0.8s（跨段）** | 中-高：核适配层关键路径 + 须饱和红先证（隔离桥压测）；**共享面变更** | 否（只扩容量/可见性） | **是**（共享核适配层 + 跨支线协调） | 中 |
| O5 | ④ | **C1 coalesce TTL 调参**（120ms；降 TTL 收紧检测 / 升 TTL 减请求） | 不确定（±≤0.1s） | 低（只复用真实快照）；净收益需 A/B 实测 | 否 | 否 | 高（需先办识别实验，见下） |
| O6 | ④ | **confirm 间隔 50ms→25ms** | ≤0.05s | 低；请求翻倍加剧自风暴 | 否 | 否 | 低（边际） |
| O7 | ④ | **提前发乐观帧**（abort-accepted 即发） | 大（可至 ~0.1s） | 高：违背 T-13（unknown 不得算确证） | **是** | **是** | 低（不建议） |
| O8 | ⑤ render | **收敛观测 push 化 C4**（lifecycle 变更→IPC，替 0.3s 采样） | ≤0.3s（**观测量化**，非产品） | 低-中：触 F18/F16 呈现链 | 否 | 否 | 中 |
| O9 | 观测 | 分离 **confirm 内「核 abort→idle 结算」vs「轮询 RTT/陈旧」占比**（b6_3c §四-1-4 未决） | 0（定因） | 极低（加插桩） | 否 | 否 | 高（**决策前置**） |

### 「能做到多少 / 要付什么代价」

- **当前**：t_conv（9 样本）p50=2.648s / mean=2.616s；10 样本 p50=2.781s / mean=2.677s；≤2s **1/10**。距 ≤2s 需在临界路径压 **≥0.68s**。
- **乐观路径**（若 ④ 主体 = 自风暴 RTT 膨胀，且 F2 生效）：O1+O2+O3+O4 组合潜在 **−0.6 ~ −1.3s** ⇒ t_conv ~1.5-1.9s，**可达 ≤2s**。
- **保守路径**（若 ④ 主体 = 核 abort→idle 结算延迟，cherry 侧不可压缩）：即便 F2 全效，上限约 **2.2-2.5s**，**难达 ≤2s**。
- **判别前置 = O9**：先做「confirm 内因分离」实验（本次插桩已具备解析能力），再定 O4/O5 是否值得投。**单点小改难达 ≤2s**（与 b6_3c §B.4 一致）。
- **不建议**：O7（提前发帧）——违背 T-13 确证口径，需人类且风险高。

---

## 4. 器械自检 + 红先证（新增判据两跑）

`f20_seg_redfirst.py`（RED=反事实期望 AssertionError；GREEN=正向断言），**5/5 criterion_valid**：

| 判据 | RED（有效=反事实报错） | GREEN | 有效 |
|------|------------------------|-------|------|
| J4 dev-anchors-observed | 锚点计数=0 声明失败（实测 ipc=189/sc=111/frame=94/p3=24/cascade=29） | 全类 >0 | ✅ |
| J1 seg-sum-closure | 残差 0.5s 视为闭合 → 失败 | 全轮 \|seg_sum−t_conv\| ≤0.02（实测 0.0） | ✅ |
| J2 terminal-frame-in-window | 越窗帧视为在窗 → 失败 | 每轮帧锚 ∈[0,t_conv] | ✅ |
| J3 critical-child-identified | 「临界子恒为 gov」→ 失败（实测 10/10 task） | role ∈{task,gov} 且 ≥9 轮 | ✅ |
| J5 cited-sample-recompute | 篡改样本仍判一致 → 失败 | 9 样本逐位吻合任务书集合 | ✅ |

**观测动作发生性**（自检）：dev stdout 五类锚点计数全部 >0（见 J4）；每窗 ≥1 终态帧（J2）；9 样本 t_conv 与任务书复算一致（J5）。**未发生动作**：零产品代码写、零桥写、零栈重启；本次新起 1 轮 live 已随探针 `[lock] released` 正常收尾。

---

## 5. 异常 / 不可判定登记

1. **2/10 轮出现「短路落盘晚于核 cancel」**（`b63k2_20261009_193126` r1、`_190752` r2）：临界 task 子核 cancel（~1.0/0.69s）早于其短路落盘（1.44/0.90s）⇒ ③ interrupt 段为负（−0.39/−0.21s），④ confirm 段被抬到 1.96/2.54s。归因 = 点停止时**核原生传播/级联中止**先掐断 task 子，与逐子停链竞态；本次已按负值如实登记，不静默裁剪（链式口径下该两轮 confirm 吸收该段）。
2. **confirm 内因未分离**：「核 abort→idle 结算延迟」vs「轮询 RTT/快照陈旧」占比当前不可判定（b6_3c §四-1-4 同族）——**决策前置项 O9**。
3. **⑤ render 含探针采样量化**（poll 0.08s + lifecycle 每 3 拍），真实渲染翻转约 ~0.1s；产品 t_conv 与观测 t_conv 存在 ≤~0.2s 量化差。

---

## 6. 产物清单

| 产物 | 路径 |
|------|------|
| 本报告 | `test_reports/f20_live/b6/b63k3_seg_attribution_report.md` |
| 链式分析器 + 输出 | `test_reports/f20_live/wave/f20_seg_attr.py` / `f20_seg_attr_out.json` |
| 逐子临界路径 + 输出 | `test_reports/f20_live/wave/f20_seg_perchild.py` / `f20_seg_perchild_out.json` |
| gov 腿提取 + 输出 | `test_reports/f20_live/wave/f20_seg_govpath.py` / `f20_seg_govpath_out.json` |
| 红先证 + 输出 | `test_reports/f20_live/wave/f20_seg_redfirst.py` / `f20_seg_redfirst_out.json` |
| 帧明细 dump | `test_reports/f20_live/wave/f20_frames_dump.py` |
| 新增 live 样本 | `test_reports/f20_live/wave/b63k2_20261009_193126.json`（+ `_r1_`）|

---

## 三段交接

1. **工程过程**：加载 popper-sword-coding → 定标尺（5 段）→ 证据勘察（`EurekaAgentService.ts` 停链 + `u0_http_bridge.py` gov 处理 + `ChildSessionCoordinator.ts`）→ 布探针（解析 dev stdout ms 锚点）→ 9 既有样本分段 → 新增 1 live 轮 → 逐子临界路径 → 红先证 5 判据 → 报告。
2. **交接状态**：**已完成**（归因交付）。未闭合 = §5 三条（其中 confirm 内因分离为决策前置）。
3. **最终结果**：t_conv 主导段 = **confirm（cancel→C2 帧）≈44.8%**，次 = **preflight ≈32.0%**；临界子 10/10 为 task 子；gov 腿（桥 10×200ms）非临界。优化首要杠杆 = 桥 accept 容量硬化（F2，跨段根因）+ 预检去重/腿③合并；判别前置 = confirm 内因分离实验。
