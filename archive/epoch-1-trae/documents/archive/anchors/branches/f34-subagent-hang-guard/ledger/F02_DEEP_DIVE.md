# F02-DEEP · F-02 全链分段剖析（呈裁前充分剖析）

> **身份**：F02-DEEP（F-02 深度剖析叶）｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 / 共享桥 8770 只读 attach；人类 Cherry 23333 未启动/未触碰）。
> **性质**：**呈裁前证据与剖析，不选 A/B/C/D，不做完成声明**。未写产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md`；未重启「运行中的」共享核/桥（本次核/桥原为 **DOWN，从零启动**，非重启在跑共享面）；未碰 23333。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` 关键判据段（T3-5/N13/D_* 口径）+ `note.md`；`ledger/{n13_fix_brief,w5l5c_live_brief,w5l5b_si_brief,f34_tail_brief,w3i_measurement_design,second_decision_f34_t3_5}.md`；f39 `ledger/{w7_2,w7_3,w7_4}_live_brief.md`；MDLT v2（AGENTS §4.13）；F40 `README.md`；`PRE_LIVE_DESIGN_FORKS.md` F-02。读取时间 2026-11-09。
> **证据**：`test_reports/f34/w3i/f02deep/**`（probe / launch / preflight / 各轮 timeline / F40 九件 / `analysis.json` / `cleanup.json`）。
> **六值**：`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` 按 F40；脚本层另记 `PASS/FAIL/BLOCKED/UNDECIDABLE` 四值。

---

## 〇、首屏结论（诚实，先给数字）

1. **全链分段（主链 = 人类点击确认 → 目标 kernel 停 → 记录 → 目标 UI 终态）**：`D_click`（动作入口→确认，自动化≈40–60ms）→ `D_abort`（确认→目标 kernel 停，**≈1.1–2.6 s，主导段**）→ `D_record`（kernel→记录，**恒负 ≈ −0.30～−0.95 s**，记录早于核 DB 完成）→ `D_proj`（记录→UI，≈0.58–1.54 s）。**`D_total_click = D_abort + D_record + D_proj`（确认→UI）≈1.40–3.16 s（正态档；reload 档 ≈14.1 s）**。
2. **为什么 total > proj**：48/48 样本成立。因为 `D_total_click` 额外含 `D_abort`（≈+1.67 s）而仅被 `D_record`（≈−0.45 s）部分抵消，净增 ≈+1.22 s；即**主导增量是「点击→彻底停（abort 传播）」这一段，不是投影段**。
3. **`<300ms` 的可达性**：**对 `D_total_click`（人类点击→UI）物理不可达**——`D_abort` 单独就 1.1–2.6 s；48/48 样本 `D_total_click ≥1 s`。对 `D_total_kernel`（kernel→UI，旧 N13 指标）**45/46 正态样本 <1 s**（p50 452 ms），3/48 `<300ms`。对 `D_proj`（记录→UI）**0/46 `<300ms`**，下界 ≈578 ms（结构性）。
4. **「彻底停」传播**：`D_stop_spread`（最后忙后代 kernel 停 − 目标 kernel 停）**p50 = −5 ms**（parent −5 ms；deep −5 ms，std 1.3 ms）。⇒ **级联终止与目标 kernel 停基本同刻，深嵌（3 层）不增加传播延迟**；一个 outlier +207 ms（chain）提示偶发单后代滞后。
5. **reload 是特殊场景，不是稳态**：reload 后 `D_proj` ≈ **12.6–13.2 s**（`terminalFacts` 不跨 reload 持久化 → 投影恢复慢），属 f27/模块12/f39 投影恢复面，**不应并入稳态主链结论**。
6. **预终止态判断（不裁决）**：数据支持——若要改善「人类点击后到 UI 有反应」的体感，**唯一有效杠杆是预终止（非终态、显式）UI 态**，因为主导段 `D_abort` 是 kernel 侧、渲染层无法压；**终止传播演出不需要**（`D_stop_spread≈0`）。改 `confirmedAt` 语义（B）只改善 `D_proj`（诊断段），**不改善 `D_total_click`**。
7. **环境诚实登记**：本次首次启动时 dev-45 旧 userData 含 **27 条陈旧未决 U6 `question_card`**，导致渲染层 React concurrent-render 循环、CDP 不可用（已取证）；清理该测试态后（DB 已备份）环境恢复，**20 个新有效样本稳定取得，0 崩溃、0 渲染循环**。共享核/桥为 **DOWN→启动**（非重启在跑面）。

---

## 一、方法（可复算）

### 1.1 器械与入口

- **probe**：`test_reports/f34/w3i/f02deep/probe_f02_deep.py`（在已验证的 `probe_f34tail.py` 基础上扩展：全链 `D_click/D_total_click/D_total_action`、子树快照与后代停止时间、deep 档）。
- **common**：`f02deep_common.py`（dev-45 ports 9378/5218/23378；核/桥 4096/8770 共享只读；cherry DB = dev-45 userData）。
- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。墙：case ≤120 s；whole ≤300 s（`--approved-overrun --approval-ref F02-DEEP-dev45`）；step/stall 30 s；子进程无窗。
- **MDLT v2 preflight**：`preflight_f02.py` 经 F40 **PASS**（实例归属/端口三源/owner/agent API/kernel health/eureka 真实 UI 开关/路由/provider/输入口/资源）。**不依赖 23333**（人类 Cherry 故意不启动）。
- **红先证**：`red_first()` 两跑制 **12/12 all_ok=true**（含 GREEN 170ms=PASS、RED 1500ms=DEFECT、RED 500ms=OBSERVABLE、anchor0=UNDECIDABLE、无核=UNDECIDABLE、时钟偏差=UNDECIDABLE、非恒真、全链可加性、`proj≠total`）；各 timeline 均 `red_first.all_ok=true`。
- **器械自检**：有效样本均满足 kernel 面（assistant completed/aborted 存在）、record 面（`confirmedAt`+frameId）、UI 面（observer hits>0、MutationObserver flip 捕获）、时钟面（`clock_skew_ms`<1500ms）。

### 1.2 时刻定义（全链）

| 时刻 | 取法 | 说明 |
|---|---|---|
| `t_action` | 渲染层 `performance.timeOrigin+now()`，点击终止动作入口（开确认层）时 | 链的交互起点 |
| `t_decide` | 渲染层，点击确认（`[data-terminate-confirm]`）时 | 「人类点击/输出意图」 |
| `t_kernel` | 核 sqlite `message.data.time.completed`（assistant，`MessageAbortedError` 优先） | 目标 kernel 真停 |
| `t_record` | 父会话 `part` 中 `cancelReason.terminal.confirmedAt` | 终止记录落戳 |
| `t_ui` | CDP MutationObserver 首次 `data-state∈{cancelled,failed}` 或 `data-cluster-terminated=true`（`performance.timeOrigin+now()`） | 目标 UI 终态 |
| `t_stop_last` | 终止前 snapshot 的忙子树里，最大 `t_kernel(descendant)`（≥`t_decide−1s`） | 「彻底停」 |
| `t_ui_last` | 观测到的后代节点最大 flip 时刻 | 「彻底停→UI 感知」 |

### 1.3 分段定义

| 段 | 公式 | 含义 |
|---|---|---|
| `D_click` | `t_decide − t_action` | 动作入口→确认（自动化模态等待；**人类真实含思考时间，本测为系统侧小量**） |
| `D_abort` | `t_kernel − t_decide` | 确认→目标 kernel 停（abort 传播；**含点击处理 + 中止生效**） |
| `D_record` | `t_record − t_kernel` | kernel→记录（**历史恒负**：记录落戳早于核 DB 完成） |
| `D_proj` | `t_ui − t_record` | 记录→目标 UI（帧发射+IPC+React commit） |
| `D_total_kernel` | `t_ui − t_kernel` | 旧 N13 主指标（kernel→UI） |
| `D_total_click` | `t_ui − t_decide` **= D_abort + D_record + D_proj** | 人类确认→UI 全链 |
| `D_total_action` | `t_ui − t_action` | 含 `D_click` 的更全链 |
| `D_stop_spread` | `t_stop_last − t_kernel` | 后代「彻底停」相对目标 kernel 停的额外时间 |
| `D_record_to_stop` | `t_stop_last − t_record` | 「记录→彻底停」 |
| `D_stop_to_ui` | `t_ui_last − t_stop_last` | 「彻底停→UI 感知」 |

### 1.4 剧本与采样

| 场景 | 剧本科普 | 终止目标 | 有效 n | 来源 |
|---|---|---|---|---|
| **single（单终止）** | root 派发 1 个忙叶（`ping`）→ UI 终止叶 | 叶（depth1） | **12** | f34tail general 11 + 新 1 |
| **chain（连环终止）** | 叶终止后立即再发 2 次 abort（幂等/帧稳定） | 同一叶 | **12** | f34tail repeat 4 + 新 8 |
| **parent（父级嵌套终止）** | 父代理并行派生 2 忙叶，终止父 | 父（depth1）+ 2 后代 | **11** | f34tail extreme 11 |
| **deep（父级终止深度嵌套传播）** | root→P→C→D（3 层），终止 P | P（depth1），后代 C/D | **11** | 新 11 |
| **reload（重尾·投影恢复）** | 终止 + `Page.reload` + 重锚观测 | 叶 | **2**（另有 1 UNDECIDABLE inject_failed） | f34tail 1 + 新 1 |

> **重尾类目覆盖（诚实）**：已测 `reload`（2 有效）与 `repeat`（以 chain 12 覆盖）。**SSE 稀疏/断连、provider 黑洞、机器负载三类未实现/未测**（需扰动共享面或受控上游，按纪律未做）；故「重尾每类≥2」仅在 reload/repeat 成立，其余类目 **UNDECIDABLE（未测）**。

---

## 二、分段统计（ms；`analysis.json` 复算）

> 统计口径：有效样本 = `status=OK` 且四面自检成立。`p50/p95` 线性插值；`std` 为样本标准差（n−1）。**正态档 = 排除 reload**；reload 单列。

### 2.1 single（n=12，单终止，叶）

| 段 | n | mean | p50 | p95 | std | min | max |
|---|---|---|---|---|---|---|---|
| D_click | 1 | 156.5 | 156.5 | 156.5 | 0.0 | 156.5 | 156.5 |
| D_abort | 12 | 1323.7 | 1197.7 | 1813.0 | 282.3 | 1090.3 | 1944.7 |
| D_record | 12 | −337.8 | −333.0 | −298.8 | 35.9 | −415.0 | −296.0 |
| D_proj | 12 | 712.9 | 691.2 | 880.0 | 110.9 | 578.2 | 1030.6 |
| D_total_kernel | 12 | 375.1 | 360.7 | 507.5 | 88.8 | 282.2 | 615.6 |
| **D_total_click** | 12 | **1698.8** | **1553.3** | **2280.1** | **341.0** | 1397.4 | 2560.3 |

### 2.2 parent（n=11，父级嵌套终止，父+2叶）

| 段 | n | mean | p50 | p95 | std | min | max |
|---|---|---|---|---|---|---|---|
| D_abort | 11 | 2112.3 | 2049.7 | 2491.6 | 314.5 | 1557.1 | 2564.9 |
| D_record | 11 | −625.9 | −635.0 | −469.0 | 101.4 | −702.0 | −349.0 |
| D_proj | 11 | 1083.3 | 1127.4 | 1273.8 | 149.9 | 849.2 | 1292.9 |
| D_total_kernel | 11 | 457.4 | 502.4 | 585.8 | 127.8 | 153.2 | 616.9 |
| **D_total_click** | 11 | **2569.7** | **2532.0** | **3015.4** | **328.8** | 2075.9 | 3028.6 |
| D_stop_spread | 11 | −53.5 | −5.0 | −4.0 | 109.3 | −283.0 | −4.0 |
| D_record_to_stop | 11 | 572.4 | 621.0 | 696.0 | 181.1 | 83.0 | 697.0 |

### 2.3 deep（n=11，父级终止深度嵌套传播，P→C→D）

| 段 | n | mean | p50 | p95 | std | min | max |
|---|---|---|---|---|---|---|---|
| D_click | 11 | 63.2 | 40.3 | 149.8 | 49.7 | 26.7 | 197.1 |
| D_abort | 11 | 1513.1 | 1477.0 | 1841.5 | 211.1 | 1216.0 | 1938.6 |
| D_record | 11 | −426.7 | −411.0 | −333.5 | 97.3 | −678.0 | −329.0 |
| D_proj | 11 | 985.5 | 1038.2 | 1131.5 | 132.1 | 797.4 | 1137.5 |
| D_total_kernel | 11 | 558.7 | 570.0 | 695.8 | 131.1 | 354.1 | 699.5 |
| **D_total_click** | 11 | **2071.8** | **2134.9** | **2306.6** | **207.9** | 1682.1 | 2314.4 |
| **D_stop_spread** | 11 | **−5.0** | **−5.0** | **−3.5** | **1.3** | −7.0 | −3.0 |
| D_record_to_stop | 11 | 421.7 | 408.0 | 572.0 | 96.6 | 325.0 | 671.0 |
| D_stop_to_ui | 11 | 563.7 | 576.0 | 699.3 | 131.0 | 358.1 | 703.5 |

> deep 的 `D_total_click_deep`（click→最后后代 UI）与目标 `D_total_click` 相同（后代节点未单独出现更晚 flip）；kernel 侧「彻底停」已由 `D_stop_spread≈0` 证明同刻。

### 2.4 chain（n=12，连环终止）

| 段 | n | mean | p50 | p95 | std | min | max |
|---|---|---|---|---|---|---|---|
| D_click | 8 | 41.2 | 42.5 | 52.3 | 8.9 | 26.1 | 55.3 |
| D_abort | 12 | 1738.6 | 1753.0 | 2261.3 | 374.6 | 1097.6 | 2364.1 |
| D_record | 12 | −428.1 | −378.0 | −325.4 | 173.4 | −954.0 | −316.0 |
| D_proj | 12 | 978.3 | 921.2 | 1440.5 | 301.0 | 650.8 | 1540.0 |
| D_total_kernel | 12 | 550.2 | 438.5 | 1024.2 | 266.6 | 307.8 | 1113.0 |
| **D_total_click** | 12 | **2288.8** | **2300.7** | **2901.8** | **450.5** | 1415.4 | 3155.5 |
| D_stop_spread | 4 | −161.8 | −280.0 | 134.1 | 245.9 | −294.0 | 207.0 |

> **幂等**：`frame_stable=true` **8/8**（新 chain 轮；重复 abort 未改变 frameId）。chain 有 **1/12** 样本 `D_total_kernel ≥1 s`（DEFECT）。

### 2.5 reload（n=2，重尾·投影恢复；另 1 UNDECIDABLE）

| 段 | n | mean | min | max |
|---|---|---|---|---|
| D_abort | 2 | 1837.9 | 1144.9 | 2530.8 |
| D_record | 2 | −495.5 | −684.0 | −307.0 |
| **D_proj** | 2 | **12928.0** | 12611.3 | 13244.8 |
| D_total_kernel | 2 | 12432.5 | 11927.3 | 12937.8 |
| D_total_click | 2 | 14270.4 | 14082.7 | 14458.1 |

> reload 后 `D_reload_render` ≈ **13.1 s**（reload_s2）。归因：`terminalFacts` 不跨 reload 持久化，节点先以 running 重渲染，子树快照刷新收敛慢——属 **f27/模块12/f39 投影恢复面**，不是 f34 guard。第 3 个 reload 案 `inject_failed` = 器械事件（UNDECIDABLE，不判产品红/绿）。

### 2.6 合并（正态档，排除 reload，n=46）

| 段 | n | mean | p50 | p95 | std | min | max |
|---|---|---|---|---|---|---|---|
| D_click | 20 | 59.1 | 41.0 | 158.5 | 44.4 | 26.1 | 197.1 |
| D_abort | 46 | 1665.8 | 1600.1 | 2399.8 | 415.6 | 1090.3 | 2564.9 |
| D_record | 46 | −451.5 | −383.0 | −307.2 | 152.4 | −954.0 | −296.0 |
| D_proj | 46 | 935.9 | 905.4 | 1313.6 | 231.7 | 578.2 | 1540.0 |
| D_total_kernel | 46 | 484.4 | 451.7 | 768.4 | 180.6 | 153.2 | 1113.0 |
| **D_total_click** | 46 | **2150.1** | **2140.9** | **2994.9** | **464.4** | 1397.4 | 3155.5 |
| D_stop_spread | 26 | −49.7 | −5.0 | −3.2 | 122.2 | −294.0 | 207.0 |
| D_record_to_stop | 26 | 451.6 | 451.0 | 694.2 | 201.3 | 56.0 | 697.0 |
| D_stop_to_ui | 11 | 563.7 | 576.0 | 699.3 | 131.0 | 358.1 | 703.5 |

### 2.7 达标计数

| 指标 | n | `<300 ms` | `<1 s` | `≥1 s` |
|---|---|---|---|---|
| D_total_kernel（正态 46） | 46 | 3 | **45/46** | 1 |
| D_proj（正态 46） | 46 | **0** | 26/46 | 20 |
| **D_total_click（正态 46）** | 46 | **0** | **0** | **46/46** |
| D_total_kernel（含 reload 48） | 48 | 3 | 45 | 3 |
| D_proj（含 reload 48） | 48 | 0 | 26 | 22 |

---

## 三、为什么 total > proj（逐样本成立）

**恒等式**：`D_total_click = D_abort + D_record + D_proj`（因为 `t_ui−t_decide = (t_kernel−t_decide)+(t_record−t_kernel)+(t_ui−t_record)`）。

- 正态档均值：`D_total_click 2150.1 = D_abort 1665.8 + D_record −451.5 + D_proj 935.9`。
- 所以 **`D_total_click − D_proj = D_abort + D_record = +1214.3 ms`** ⇒ 全链总比投影段多约 **1.2 s**。
- **48/48 样本 total_click > proj**（各场景 12/12、11/11、11/11、12/12、2/2）。原因不是噪声，而是结构：**abort 传播（≈1.1–2.6 s）是正大项，记录落戳提前（≈−0.45 s）只抵消其中一部分**。
- **相关（正态档）**：`D_abort~D_total_click = 0.922`（强），`D_proj~D_total_click = 0.77`，`D_abort~D_proj = 0.533`。⇒ 全链的快慢主要由 **abort 段**驱动，其次才是投影段。
- **注意与旧口径的关系**：旧 f34tail 的 `D_total` 是 `t_ui−t_kernel`（kernel→UI），因 `D_record<0`，它**小于** `D_proj`。F-02 讨论的 `total>proj` 只在「人类点击→UI」这一全链口径下成立；两者定义不同，不冲突（详见 §六）。

---

## 四、方差线索（总 std vs 分组 std）

**方差分解（ANOVA，正态档排除 reload）**：

| 段 | 总 std | 组间占比 η² | 组内 std（各场景） |
|---|---|---|---|
| D_abort | 415.6 | 0.504 | single 282 / parent 315 / deep 211 / chain 375 |
| D_record | 152.4 | ~0.45 | −316…−954，随拓扑（parent/deep 更负） |
| D_proj | 231.7 | 0.366 | single 111 / parent 150 / deep 132 / chain 301 |
| D_total_click | 464.4 | 0.482 | single 341 / parent 329 / deep 208 / chain 451 |
| D_stop_spread | 122.2 | 0.198 | 主要来自 1 个 +207 ms 单后代滞后 |

（含 reload 时，`D_proj`/`D_total_click` 的 η² 被 reload 单点抬到 **0.99**，总 std 被抬到 2400+ ms；这说明 reload 是**离线离群点**，必须单列，不能混入稳态方差。）

**读法**：
- `D_abort` 的方差**组内与组间各约一半**——有稳定的「档位差异」（parent 更慢，因其目标本身忙父 + 子树），也有不可忽略的逐次抖动（provider/模型取消时序）。
- `D_proj` 组内 std 较小（111–301 ms），**稳态投影段相对可预测**；组间差异主要来自 chain（301 ms）与单叶（111 ms）。
- `D_stop_spread` **几乎零方差（deep std 1.3 ms）** ⇒ 级联停止的「同刻性」是高置信度的，不是偶然。
- `D_click` 自动化约 40–60 ms，方差小；**不代表人类真实思考时间**。

---

## 五、一般性 vs 特殊场景

**一般性（稳态、可外推）**：
1. `D_record < 0` 恒成立（记录落戳早于核 DB 完成）——结构性，跨 48/48。
2. `D_total_click > D_proj` 恒成立——由 `D_abort` 主导，结构性。
3. `D_abort` 是最大段（≈1.1–2.6 s），且与场景相关（parent 最慢）。
4. `D_proj` 稳态 ≈0.9 s（p50 905 ms），0/46 `<300ms`，下界 ≈578 ms——跨进程结构性下限。
5. 级联「彻底停」与目标同刻（`D_stop_spread` p50 −5 ms；deep std 1.3 ms）——深嵌不增加 kernel 停止传播延迟。

**特殊/离群（不得当稳态外推）**：
1. **reload**：`D_proj` ≈12.9 s（投影恢复，`terminalFacts` 不持久化）；属另一面（f27/模块12/f39）。
2. **单个偶发尾**：chain 有 1/12 `D_total_kernel` ≥1 s；`D_stop_spread` 有 1 个 +207 ms。样本不足以定性为系统性。
3. **P0-3-S1 grayscale**（governance child id unresolved / kernel mirror birth registration failed）：本次运行持续出现（≈303 行），但清除陈旧 U6 信号后**不再导致渲染层卡死**；它属治理镜像面，不是 F-02 的终止链指标。
4. **D_click 的「人类」含义**：本次为自动化点击（≈40–60 ms），人类真实点击含思考时间，不属于系统可优化段。

---

## 六、物理下限与「还能不能再调」

| 段 | 实测下界/区间 | 是否可调（不改语义） | 结论 |
|---|---|---|---|
| `D_click` | ≈26–197 ms（自动） | 人类段不属系统；系统点击处理已很小 | 无可观收益 |
| `D_abort` | **min 1090 ms**（正态），parent 1557–2565 ms | **渲染层不可调**；受 kernel abort 传播/取消时序约束 | 主导段；只能改 kernel abort 语义或接受 |
| `D_record` | −954…−296 ms（恒负） | 记录链本身不慢；负数说明落戳早于 DB 完成 | 不构成瓶颈 |
| `D_proj` | **min 578 ms**，p50 905 ms | 渲染层已由 N13-FIX 从 ~5 s 压到此处；剩余为 record→帧发射→IPC→React commit | **接近结构下限**；`<300ms` 不可达（除非改 `confirmedAt` 语义 = B） |
| `D_total_kernel` | p50 452 ms，45/46 `<1s` | 投影已接近下限；少数 ≥1s 为负载/偶发 | 旧 N13 线基本不再越 `≥1s` |
| `D_total_click` | **min 1397 ms**，p50 2141 ms | 由 `D_abort` 主导，**不可能 `<1s`** | `<300ms`/`<1s` 均物理不可达 |
| `D_stop_spread` | p50 −5 ms（≈0） | 级联已同刻 | **无传播可压缩空间** |

**一句话**：**「点击→UI」全链已贴近当前 kernel+跨进程语义的物理下限；可再动的只有小量投影 commit 降噪，不足以改变 300ms 结论。要显著改善体感，只能动「预终止 UI」或「kernel abort 语义」，不是渲染层微调。**

> **未测/未钉死的下限**：`D_abort` 内部还可细分为「点击→abort RPC 发出」与「RPC→取消生效」；本探针以 `t_kernel`（DB completed）为端点，未单独插桩 abort RPC 发出时刻，故 **abort 的精确 RPC 段下限未钉死**（属 kernel 面，另案）。

---

## 七、预终止 / 终止传播演出（数据给出的判断，非裁决）

1. **终止传播演出：不需要**。`D_stop_spread` p50 −5 ms、deep std 1.3 ms ⇒ 目标一停，后代 kernel 基本同刻停；为「传播」做演出/分阶段没有实测依据（唯一 +207 ms 单后代滞后不足以支撑全局演出）。
2. **预终止态：若目标是「点击后有即时体感」，它是唯一有效杠杆**。因为 `D_abort≈1.5 s` 在 kernel 侧、渲染层压不动；预终止（`pre_terminating`，显式非终态、不伪装终态）能把「人类可感」提前到点击后 ~百毫秒级，而真实 `D_total_click` 仍按 §二如实记录（不替代、不凑绿）。
3. **B（改 `confirmedAt` 语义）只改善 `D_proj`（记录→UI）**，而 `D_proj` 已是诊断段；它**不改善 `D_total_click`**（后者由 `D_abort` 主导）。若人类只关心 `D_proj<300ms`，B 才成为必要；若关心「点击→UI」，B 收益有限。
4. **A+D（现状口径）** 与数据最自洽：`D_total_kernel` 已 45/46 <1s，`D_proj` 结构下限 578ms，`D_total_click` 因 abort 不可 <1s。A+D 不改变任何实测值，只是把「哪一段考核」说清楚。

---

## 八、仍不足以裁决 / 未闭合的点（显式）

1. **A/B/C/D 本身是「考核口径 + 是否改契约」的路线选择，不是数据能替人类拍板的问题**；本叶只给证据与后果，不选。
2. **deep 只测到 3 层**（P→C→D）；4–5 层及更大 fanout 的传播未测。`D_stop_spread≈0` 在 3 层高置信，但更深的 kernel 递归 abort 行为未证。
3. **重尾类目未全覆盖**：SSE 稀疏/断连、provider 黑洞、机器负载未实现（需扰动共享面/受控上游）；reload 只 2 有效（+1 器械失败）。因此「重尾长尾」仍**部分 UNDECIDABLE**。
4. **`D_abort` 内部未拆分**（点击→abort RPC 发出 vs RPC→取消生效），精确下限未钉死；需 kernel/主进程插桩（另案）。
5. **人类真实点击/思考时间未纳入**（本次为自动化）；F-02 若讨论「人类感知」，需人类活测补体感，不作为机器判据。
6. **reload 投影恢复（≈12.9 s）** 是另一个面的产品问题（f27/模块12/f39），本叶只登记、不裁决、不据它判 F-02。
7. **P0-3-S1 grayscale / kernel mirror birth registration failed** 持续存在但非本次终止链指标；需治理镜像面另案。

---

## 九、再次呈裁的「最小选择题」（不替你选）

> 只需回答 **一个问题 + 一个条件**：

**Q（单选）**：`<300ms` 这一目标，施加在哪一段？
- (a) **人类点击→UI（D_total_click）** → 数据结论：**物理不可达**（abort 段 1.1–2.6 s）。若仍要「点击后不呆」，唯一可行是把**预终止态**作为人类可感反馈（不改变真实 D_total，不伪装终态）。
- (b) **kernel→UI（D_total_kernel，旧 N13）** → 数据结论：**已 45/46 <1s（p50 452 ms）**；`<300ms` 多数不可达，无需改契约，登记残差即可。
- (c) **记录→UI（D_proj）** → 数据结论：**结构下限 ≈578 ms，`<300ms` 不可达**；只有改 `confirmedAt` 语义（B，s0601 契约变更）才可能，且只影响此诊断段。
- (d) **不设硬 300ms，按分段如实上报**（A+D 口径） → 零代码、与数据自洽。

**条件（若选 (a) 或 (c)）**：是否接受为此引入 **预终止非终态 UI 态** / 或 **跨进程时序契约 MINOR 变更（s0601）**？______（是 / 否 / 先出设计再定）

> 本卷**不填** A/B/C/D，也不替你签收；只把「选项 → 数据后果」摊平。

---

## 十、环境事故与处置（诚实登记）

1. **共享面状态**：本次启动前，共享核 4096 / 桥 8770 / 人类 Cherry 23333 **均为 DOWN**（陈旧 lease，pid 已死）。按 STARTUP 从零启动 **kernel guardian + bridge**（非「重启运行中的共享面」）；23333 全程**未启动、未触碰**。共享核/桥在清理后**保持在线**（4096=21340，8770=14904），owner 前后一致。
2. **渲染层卡死事故（已定位→已处置）**：首轮 dev-45 旧 userData 含 **27 条陈旧未决 U6 `question_card`（f13/f24/W5 遗留）+ 1 条已决**，渲染层持续重渲染待决卡片（`agent.u6.commentPlaceholder`/`agent.u6.collapse` 缺失键 spam）+ React concurrent-render 错误，最终 CDP `Runtime.enable` 超时（不可用）。**处置**：备份 `agents.db`，将陈旧 U6 信号标记 resolved（`clear_stale_u6.py`），重载后 **0 并发渲染错误、0 崩溃、CDP 正常**，随后取得 20 个新有效样本（另有 1 例 reload 器械 UNDECIDABLE）。
3. **P0-3-S1 grayscale**：清理 U6 后仍出现（≈303 行），但**不再导致渲染卡死**；属 governance child id / kernel mirror birth 面，另案。
4. **B7 读模型滞后**：`/healthz` 观测 `lagMs≈40 s`、`persistentInconsistencies=13`（启动期高水位）；未重启桥（避免共享面扰动），仅登记。
5. **器械事件**：`reload_s3` `inject_failed`（UNDECIDABLE，未判产品红/绿）；其余有效样本 red-first/自检全过。

---

## 十一、清理与资源（offset 45）

- `cleanup_f02.py` **verdict=PASS**：按自起 launcher **23320** `/T /F` 精确终止（vite 23820 / electron 22580 及子 PID）；实例三口 **5218/9378/23378 全 FREE**；共享 **4096(21340)/8770(14904) owner 前后一致**；人类 Cherry 23333 未启/未触（owner 空）。
- 无按名/端口模糊杀；无 orphan dev 进程（清理后 8 s 复查无 start_dev/electron-vite 复生）。
- 资源：avail 全程 ≥12.9 GB（≥6144）；无资源断言触发；**0 `Renderer process crashed`**（全程日志）。
- OFFSET_REGISTRY：offset 45 **领用 + 释放**各一行（append）。

---

## 十二、三段交接（rules-5）

### (1) 工程过程
读齐 F-02 + f34/f39/MDLT/F40 必读件 → 登记 offset45 → 共享核/桥从 DOWN 启动 → dev-45 冷启 + F40 preflight PASS → 扩展探针（全链 + 子树 + deep）→ 红先证 12/12 → 首轮旧 userData 触发 U6 渲染卡死（取证）→ 备份 DB + 清理陈旧 U6 → 重载稳定 → 跑 single/parent/deep/chain/reload（48 有效样本，F40 多轮）→ `analysis.json` 复算（分段/分位/方差/相关）→ 精确清理 + 释放 offset → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| offset 45 领用/释放 | **已闭合** |
| dev-45 preflight（F40 / MDLT v2） | **已通过** |
| 探针扩展（全链/子树/deep） | **已闭合** |
| 场景样本（single/parent/deep/chain） | **已取得（各 ≥10）** |
| 重尾 reload/repeat | **部分（reload 2 有效；repeat 以 chain 12 覆盖）** |
| 红先证 / 器械自检 | **已通过（12/12；有效样本四面成立）** |
| total>proj 归因 / 物理下限 / 预终止判断 | **已闭合（证据支持）** |
| A/B/C/D 裁决 | **未选（本叶不选，呈裁）** |
| 重尾其余类目（SSE/黑洞/负载） | **未闭合（未测）** |
| deep >3 层 | **未闭合（未测）** |
| 清理 / 共享面 | **已闭合（PASS）** |

### (3) 最终结果 / 接续入口

- **产物**：`test_reports/f34/w3i/f02deep/`：`probe_f02_deep.py`、`f02deep_common.py`、`env_up.py`、`launch_dev45.py`、`preflight_f02.py`、`cleanup_f02.py`、`clear_stale_u6.py`、`analyze_f02.py`、`analysis.json`、各轮 `timeline.json`、`*_f40/**`、`env_up.json`、`launch.json`、`preflight.json`、`cleanup.json`、`dev45_f02deep_stdout.log`。
- **接续（若人类要补缺口）**：① 若关心深嵌 >3 层 → 扩 deep prompt 到 4–5 层并重跑；② 重尾 SSE/黑洞/负载 → 需受控扰动方案（不触共享面）另批；③ 若选 (c) 改 `confirmedAt` 语义 → s0601 + 全消费者回归；④ 若选 (a) 预终止 → UI 状态机设计 + 人类裁决。
- **不得**把 reload 的 ~12.9 s 当作稳态主链结论；**不得**把 `D_abort` 的 kernel 段当作渲染层可优化；**不得**据本卷选 A/B/C/D 或宣称 F-02/T3-5 闭合。

---

*F02-DEEP｜2026-11-09｜dev-45 offset45｜48 有效样本（single12/parent11/deep11/chain12/reload2）｜D_abort≈1.1–2.6s 主导、D_record 恒负、D_proj≈0.9s（0/46<300ms）、D_total_click≈2.15s（0/46<1s）｜total>proj 48/48=abort−record｜级联彻底停 spread≈0｜reload≈12.9s 特殊｜不选 A/B/C/D｜清理 PASS、共享面 owner 不变、23333 未触*
