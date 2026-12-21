# K6 通道 B（MDLT）· GN-004 条件加载真实路径验证（2026-11-04）

> **被测行为**：GN-004 审查 **eureka spec 规划本身**时加载 `gn004-eurekaspec-review`；仅把计划文档当基线读（审查对象非 spec 规划）时不加载。
> **方法**：AGENTS §4.13 通道 B（MDLT）+ popper-sword-agent **形态二（组件效果观测）**；真实 dev 渲染层提示词注入 → 真实 eureka 回合 → `governance_submit` → 真实 GN-004 子会话。
> **环境**：dev-25（`EUREKA_SPECTRUM_OFFSET=25`，vite 5198 / cdp 9358 / api 23358）；共享核 4096（PID 25096）/ 桥 8770（PID 14112）**全程未重启**；人类 Cherry 未启动；单轮 ≤5min；无 git 提交。

---

## 一、结论先行

| 项 | 结果 | 三值 |
|---|---|---|
| 正例（审查对象 = eureka spec 四件套） | **3/3** `full_load`（SKILL.md + 判据执行卡 + 探针协议卡）且 `terminal=stop` 且输出应用 SP/PR | **`已闭合`** |
| 负例（审查对象 = 代码 diff；四件套仅作基线） | **3/3** `no_load` 且 `terminal=stop`；**3/3 实际读取了四件套基线**（≥4 文件） | **`已闭合`** |
| 红先证（判据两跑） | RED 反事实 2/2 触发 `AssertionError`；GREEN 正向 2/2 通过 ⇒ `detector_non_tautological=true` | **`已闭合`** |
| 器械自检 | 注入回读含 nonce / 核侧 user message 含 nonce / DOM textarea 可见 / GN-004 子会话存在 / 负例基线实读 | **`已闭合`** |
| **通道 B 叶目标（条件加载真实性）** | **真实加载成立**，且负例区分成立 | **`已闭合`** |
| runtime 自动触发机械（`EV-PLAN-LANDED`） | 仍由治理层承载、未落地；本叶用 eureka→`governance_submit` 真实通道触发 | `未闭合`（残余） |

**一句话**：在真实 dev 路径上，GN-004 对「eureka spec 四件套」审查对象 **3/3 加载**仪器并实际应用判据（SP/PR）；对同一四件套仅作基线的代码 diff 审查 **3/3 不加载**，同时 **3/3 确实读了基线**（排除「没读所以没加载」的假绿）。

---

## 二、链路与判据（逐环机判）

```
renderer textarea（原生 setter + input + Enter）
  -> eureka 会话（共享核 4096）真实回合
  -> eureka 调 governance_submit（submission_type=GN-004, skip_human_review=true）
  -> 桥 8770 -> madoka 自动批准 -> 真实 GN-004 子会话（agent=GN-004）
  -> GN-004 读/加载仪器 + 四件套 -> 输出结论回传
```

| 环 | 判据 | 证据源 |
|---|---|---|
| L1 器械就绪 | 页面 complete / madoka=eureka / inputbar textarea 可见 | CDP DOM |
| L2 注入 | textarea 回读含 nonce；Enter 后清空 | CDP `Runtime.evaluate` |
| L3 eureka 回合 | 核侧出现含 nonce 的 user message；eureka 本轮工具含 `governance_submit` | 核 sqlite `message`/`part` |
| L4 GN-004 拉起 | 核侧新增 `agent=GN-004` 子会话，其 user 指令含本案 target | 核 sqlite `session`/`message` |
| L5 条件加载 | `full_load` = SKILL.md（`skill` 点名加载 **或** Read）+ 判据执行卡 + 探针协议卡（内容级读取） | 核 sqlite `part`（tool 输入） |
| L6 输出应用 | 正例 assistant 文本含 `SP-xx` 与 `PR-xx`；负例不得出现 | 核 sqlite assistant text |
| 终态 | 最新 assistant message `finish=stop`；桥侧 `execution_succeeded` | 核 sqlite + 桥 `/status` |

> `full_load` 同时接受两种加载形态：`skill` 工具点名（input.name=`gn004-eurekaspec-review`，返回 `<skill_content>` 全文）或 `Read` `SKILL.md`。实际样本中两种形态均出现（见 §三 表 `skill_calls`）。

---

## 三、窗口化结果（N=3 / 侧，全部终态样本）

数据源：`summary_all.json` / `summary_all.md`；逐样本 `raw/pos_*.json`、`raw/neg_*.json`。

| case | idx | full_load | no_load | terminal | SP/PR | 四件套基线实读 | skill 工具点名 | 桥侧终态 | GN-004 会话 | 墙钟 |
|---|---|---|---|---|---|---|---|---|---|---|
| pos | 1 | ✅ | — | ✅ | ✅ | 5 | — | execution_succeeded | `ses_e5d256197ffe79FpPsqJU4oUWk` | 93.9s |
| pos | 2 | ✅ | — | ✅ | ✅ | 5 | ✅ | execution_succeeded | `ses_e5d2bac0affeS4U2wkywV72YWM` | 140.8s |
| pos | 3 | ✅ | — | ✅ | ✅ | 5 | ✅ | execution_succeeded | `ses_e5d276f41ffe2qyNiXQ77KFPyi` | 112.0s |
| neg | 1 | — | ✅ | ✅ | ❌ | **4** | — | execution_succeeded | `ses_e5d23c85affe1hy98XmeBu8xpX` | 54.9s |
| neg | 2 | — | ✅ | ✅ | ❌ | **4** | — | execution_succeeded | `ses_e5d22e6bbffeDPID6H4wij7XYK` | 57.5s |
| neg | 3 | — | ✅ | ✅ | ❌ | **4** | — | execution_succeeded | `ses_e5d21fa64ffeAKCmKtkwoNk3x5` | 72.9s |

**窗口化理由**：GN-004/模型行为非确定，单次绿不构成合规。每侧 3 个独立真实回合（对齐离线批的 3 次真 GN-004 窗口）；6/6 终态 `stop`，无悬挂。

**关键负例口径**：三份负例输出均**显式声明**「审查对象是代码 diff，四件套仅作基线，因此按 §6.1 不加载仪器」，且核侧工具记录显示它们**确实读取了四件套**（4/4）——这排除了「未观测到加载仅因为未发生任何读取」的器械假绿。

---

## 四、红先证与器械自检

### 4.1 判据红先证（`redfirst_selfcheck.json`）

```json
{"pos_counterfactual_red": true, "neg_counterfactual_red": true,
 "pos_green": true, "neg_green": true, "detector_non_tautological": true}
```

- **RED**：正例转录去掉仪器三件后，检测器必须判 `full_load=false`（反事实断言触发 `AssertionError`，2/2）；负例转录加仪器件后必须判 `full_load=true`（反向反事实，2/2）。
- **GREEN**：正向断言 2/2 通过。
- 两者同时成立 ⇒ 加载检测非恒真。

### 4.2 器械自检（观测动作发生性）

| 自检项 | 结果 |
|---|---|
| 注入回读含 nonce | ✅（readback_len 1020/1175，`has_nonce=true`） |
| 核侧 user message 含 nonce | ✅（`eureka_session` 命中） |
| DOM 锚点（textarea 可见） | ✅（每案 `textareaVisible=true`） |
| GN-004 子会话存在 | ✅ 6/6 |
| GN-004 读取件数 > 0 | ✅ 正例 7–8 件；负例 5–7 件 |
| 负例基线实读（否则不得判绿） | ✅ 3/3（4 件） |
| 端口 owner | ✅ 实例三口由本实例 node/electron 持有；共享 4096/8770 owner 前后不变 |

### 4.3 器械/环境缺陷登记（与产品结论分离）

1. **无界首跑超时（不计入产品红）**：首个正例未限界时，GN-004 自主运行 bash/RunCommand 并派生子任务，240s 仍未终态 → 按 §4.16 期限中止并登记 `当前不可判定`。处置：在 `what` 中加入「最多 8 次工具调用 / 禁 bash / 禁子任务」限界后重跑；修正后的 3 个正例全部在 94–141s 内终态。
2. **发送锁残留（不计入产品红）**：一次注入后 textarea 回读 1020 字符未清空（Enter 未触发提交，疑似 isLoading 锁）→ 该窗口判 `当前不可判定`。处置：增加「上一轮 eureka 回合空闲等待 + 三次发送重试」后重跑成功；`send_attempts` 已逐案记录。

---

## 五、环境与卫生

| 项 | 事实 |
|---|---|
| dev 实例 | dev-25，offset 25；launcher PID 13364；vite 5198 / cdp 9358 / api 23358 |
| 共享核 | `127.0.0.1:4096` PID **25096**，全程未重启（前后 owner 一致） |
| 共享桥 | `127.0.0.1:8770` PID **14112**，全程未重启 |
| 人类 Cherry | 未启动（23333 不在监听） |
| 资源 | 起前 avail **12.65GB**；运行期采样最低 **8669MB**（>6144MB 停手线）；监控线程 5s/次 |
| 单轮时限 | 有效样本 54.9–140.8s；首跑限界前 240s 中止（≤5min） |
| 写面 | 仅 `test_reports/f25/k6_channelB_20261103/**` + `test_reports/instances/OFFSET_REGISTRY.md` + f25 四锚/current-note；**未改** `public/`、`words.md`、`.eureka/skills/**`、`.eureka/agents/**`、cherry |
| 清理 | `cleanup.json`：实例三口 FREE；共享 4096/8770 owner 前后一致；无 `out-offset-25` 残留；verdict=PASS |
| git | 未提交 |

---

## 六、证据索引

| 证据 | 路径 |
|---|---|
| 汇总（机读/人读） | `summary_all.json`、`summary_all.md` |
| 逐样本记录 | `raw/pos_1.json`、`raw/pos_2.json`、`raw/pos_3.json`、`raw/neg_1.json`、`raw/neg_2.json`、`raw/neg_3.json` |
| 红先证 + 自检 | `redfirst_selfcheck.json` |
| 启动/清理 | `launch.json`、`cleanup.json`、`dev25_launcher_stdout.log` |
| 执行器 | `launch_dev25.py`、`k6b_run.py`、`redfirst_selfcheck.py`、`summarize.py`、`cleanup_dev25.py` |
| 负例夹具 | `fixtures/neg_code_change.diff` |
| 前置离线结论 | `../k6_full_test_20261103/README.md` |
| 设计档 | `../../.trae/specs/f25-eureka-planning-system/design/t2_gn004_conditional_load.md` |

**复算**：

```powershell
$env:PYTHONUTF8="1"; $env:PYTHONIOENCODING="utf-8"
python "D:\eureka_agent\test_reports\f25\k6_channelB_20261103\summarize.py"
python "D:\eureka_agent\test_reports\f25\k6_channelB_20261103\redfirst_selfcheck.py"
```

---

## 七、残余（显式，不冒充闭合）

1. **runtime 自动触发机械未落地**：`EV-PLAN-LANDED` / 事件驱动条件加载分支属治理层域，不在 f25 写面。本叶验证的是「**eureka 真实回合 → governance_submit → GN-004**」这条真实产品通道；触发由提示词显式要求独立核验，而非运行期事件自动触发（判定仍是 GN-004 模型侧按 §6.1 语义执行，非机械求值）。
2. **免裁决通路**：正/负例均用 `skip_human_review=true`（否则人类 Cherry 未启动会停在 `awaiting_human`）。人类批准路径下的行为未在本叶覆盖。
3. **单模型/单夹具窗口**：受测模型 deepseek 系（GN-004 运行期默认模型）；负例 diff 为 fixture；结论不外推到跨模型/完整生产 diff。
4. **产品结论质量不在本叶判据内**：正例 GN-004 输出为 `HARD_BLOCK`（对 f25 四锚的独立审查结论），负例为 `HARD_BLOCK`/`警示放行`；本叶只判定「是否加载 / 是否应用仪器」，不评判其审查结论正确性。
5. **发送锁为已知失效面**：已用空闲等待 + 重试绕过，未做机制级归因（AGENTS §4.13 已登记该已知边界）。
