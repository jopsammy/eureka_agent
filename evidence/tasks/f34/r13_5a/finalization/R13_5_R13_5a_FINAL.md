# R13.5 + R13.5a 最终汇报包（FINAL）

> 2026-11-13 · 由**全新独立中层（R13.5a finalize）**产出；只做收口核验，不做新 live、不做优化。
> 覆盖：R13.5（原始 campaign，报告不改）+ R13.5a（152ms 追加归因）。
> **状态：R13.5a = `CAUTION-PASS` 级；不宣称闭合。** 机制残差 = `UNDECIDABLE`。
> 核验：`FINALIZE_CHECK=PASS_WITH_RESIDUALS`；独立第二证据源 `INDEPENDENT_CHECK=PASS`（`ses_e2acd344effefjVdQpNo6G7Fpi`）；**R-1（F40 单案证据追溯缺口）已闭合**（复跑 `20261113T141311Z_26524`）。

---

## 0. 一页结论

| 问 | 答 |
|---|---|
| `A_main_kernel` 23ms 与 `A_main` 183ms 的 152ms 差是什么？ | **不是核慢，也不是帧路径**。`A_main_kernel` 是 `A_main` 的**严格子区间**（bridge 中断请求 → busy 确认 idle，21/21 配对）；`A_main − A_main_kernel` 是停机链里除该子区间外的全部时间。 |
| 那 152ms 落在哪？ | 前半 = **治理 preflight p50 63ms**（新核 63 vs 旧核 7）；后半 = **idle 后主进程 confirm 尾 p50 67ms（p95 1174ms）**；帧构建+发射 **1ms**。 |
| 测量坏了吗？ | **没有**。帧 join `emitted == F20 atMs` 21/21（≤1ms）；clock skew 已直测（b_new p50 −0.7ms / max abs 19.3ms）。要修的是**指标定义/报告口径**，不是器械。 |
| 152ms 完全解释了吗？ | **时间戳级完成，因果级未完成**。preflight 的 ~59ms 不可观测窗口与 `post_idle_confirm` 的 mirror/SSE 机制 = `UNDECIDABLE`。 |
| 可以进 R14 吗？ | 可以进，但 **R14 必须先插桩机制，再改实现**（见 §3）。 |
| 可以宣称闭合吗？ | **不可以**。CAUTION-PASS 级；最终验收归人类。 |

---

## 1. 因果账本（B-new n=21；p50 / p95）

`A_main = t_frame_emit − t_decide`；`A_main_kernel = t_idle_confirmed − t_interrupt_request`。

| 段 | p50 | p95 | 归属 | 证据 | 置信 |
|---|---:|---:|---|---|---|
| ipc（renderer confirm → main enter） | 5.0 | 7.1 | — | F02R9 `enter.t − t_decide` | 高（≤~19ms clock skew） |
| resolve（relay → kernel id） | 1.0 | 1.0 | — | `resolved − enter` | 高 |
| **治理 preflight** | **63.0** | **113.0** | **R14-A（位置）** | `preflight − resolved` | 段=高；机制=假设 |
| preflight → stop_start | 1.0 | 1.0 | — | F02R9 | 高 |
| pre_dispatch（stop_start → 中断请求） | 3.0 | 62.0 | — | `t_interrupt_request − stop_start` | 高 |
| **A_main_kernel（bridge 中断 → idle）** | **23.0** | **39.0** | 指标本身（子区间） | `/healthz.kernel_timing.last` | 高（同 session 21/21） |
| **idle 后主进程 confirm 尾** | **67.0** | **1174.0** | **R14-B（位置）** | `stop_end − t_idle_confirmed` | 位置=高；机制=`UNDECIDABLE` |
| 帧构建+发射 | 1.0 | 2.0 | 不改 | `emitted − stop_end`；F20 `atMs` 校验 | 高（非瓶颈） |
| **A_main** | **183.0** | **1360.8** | — | `t_frame_emit − t_decide` | 高 |
| **152 = A_main − A_main_kernel** | **151.6** | **1333.8** | — | 逐样本差的中位数 | 高 |

**三条口径纪律（违反即误读）：**

1. **p50 分量不可相加**：上表 p50 相加 = **164.0 ≠ 151.6**。闭合只能逐样本：8 段相消后 = `emitted − t_decide`，与 `A_main` 差 ≤1ms（该等式实质校验 `F02R9 emitted == F20 atMs`）。
2. **75.2 / 67.0 是「amk 窗口前 / 后」**，不是「核前 / 核后」——`t_kernel` 落在 amk 窗口内。真正的核锚拆分是 `A_main` 的 `t_decide → t_kernel` 83.5 / `t_kernel → t_frame_emit` 88.0。
3. **缺失记 null，不记 0**；`A_main_kernel` 在旧臂为 null（旧桥无该指标），不参与跨核相减。

### 1.1 新核 vs 旧核（同语义，分列不混算）

| 段 p50 | B-old（旧核 4096/8770） | B-new（prokaryon 23336/8771） | Δ |
|---|---:|---:|---:|
| ipc | 5.2 | 5.0 | −0.2 |
| resolve | 1.0 | 1.0 | 0 |
| **resolved → preflight** | **7.0** | **63.0** | **+56.0** |
| preflight → stop_start | 1.0 | 1.0 | 0 |
| stop_start → stop_end | 111.0（p95 163） | 103.0（p95 1207） | −8.0（尾部 +1044） |
| stop_end → emitted | 1.0 | 1.0 | 0 |
| **A_main** | **131.9** | **183.0** | **+51.1** |
| `A_main_kernel` | null（旧桥无） | 23.0 | 不可跨核比 |

⇒ 跨核 A_main 差（+51ms）**几乎全在治理 preflight（+56ms）**；帧路径完全不解释。新核尾部问题在 `post_idle_confirm`（p95 1174）。

---

## 2. 判定（H4 / H7 / H8）

| ID | 判定 | 依据 |
|---|---|---|
| **H4 测量/配对/时钟/度量定义** | **CONFIRMED（对「矛盾」）；器械健康** | A_main_kernel 是 A_main 严格子区间（21/21）；帧 join 21/21（≤1ms）；clock skew 已直测（max abs 19.3ms）。152ms 是「扣掉子区间后的全链残量」，不是帧路径、不是时钟伪影。**H4 ≠ 器械坏了**，是**指标定义/报告口径**需修。 |
| **H7 新核接线** | **PASS；非本矛盾原因** | 指标在路径、session == child kernel（21/21）。「旧核 404」来自 P13 A0-wiring 声明，本卡未重放（未独立复核）。 |
| **H8 旧核队列/轮询/帧突发** | **对 152ms 证伪（限定）** | frame→store 2.3ms、帧构建 1ms、1 frame/child。**限定**：只否定「旧核队列/帧突发直接进入帧路径」，不否定 poll 机制总体。 |

**H4 优先于 H7/H8**：先纠正度量语义，再判产品。纠正后的产品靶点 = preflight + post-idle confirm（位置已定，机制未定）。

---

## 3. R14 决策

**主决策：先改指标口径，再打停机链两段；仅就这 152ms 不优化 renderer 帧路径。**

1. **口径（先做）**：报告统一六阶段停机链账本；`A_main_kernel` 更名 **bridge idle-confirm span**；禁止 `A_main − A_main_kernel = 帧路径`；禁止 p50 相加；`ATTRIBUTED` 只表示**时间戳级**。
2. **R14-A｜治理 preflight（63ms，新核 vs 旧核 +56）**：**先插桩主进程内子腿**（readChildOriginKind / governance status / kernel busy `GET /session/status` / 事件循环等待），再决定 coalescing/批处理。目标：resolved→preflight 回到 ~10–15ms。
3. **R14-B｜idle 后主进程 confirm 尾（67ms p50 / 1174ms p95）**：**先开 mirror/SSE 插桩**，判定是 in-process mirror 更新慢还是 SSE 传播慢；再对齐两条确认通道或事件化 confirm。目标 p95 1.2s → ~100ms 量级。
4. **不做**：不为这 152ms 优化帧构建/渲染；不改 N++ 默认；不把 `A_main_kernel` 当核总耗时；机制未拆前不宣称停机链已解释/已优化。

> 注意：`B_render p50 188.9 / D_total p50 392.2` 仍大于 152ms；「不优化帧/渲染」只在「解释这 152ms」语境成立，不代表渲染层整体不慢。

---

## 4. 残余（随结论读）

| ID | 残余 | 性质 | 处置 |
|---|---|---|---|
| R-1 | ~~**F40 单案证据追溯缺口**：旧 PASS 证据（21:23:29）早于 MF9 脚本改动（21:42:41），产物在 F40 目录外~~ | **已闭合** | 复跑 `f40/r13_5a_entry_rerun_r1/`（run `20261113T141311Z_26524`）：PASS 1/1、7/7 步、产物在案、0 key 命中；旧证据保留 |
| R-2 | `redfirst/redfirst.json.generated_at = null` | 生成物字段缺失 | 复跑未回填（生成器不写）；保持 null，不伪造 |
| R-3 | `final_ledger_b_new.json` 存在仅大小写不同的重复键（`a_main_kernel_bridge` / `A_main_kernel_bridge`） | raw 工件卫生 | 消费方按大小写敏感解析；下次重生成去重 |
| R-4 | preflight 子腿 ~59ms 不可观测窗口；`post_idle_confirm` mirror vs SSE | **`UNDECIDABLE`** | R14-A / R14-B 先插桩 |
| R-5 | 顺序非随机（P13 顺序块）；未新起 live 臂；两臂不平衡（7×3 vs 21×1）；旧臂无同 schema bridge log | 设计限制 | 已在 `arms.json` deviations 登记 |
| R-6 | R13.5 / R13.5a 此前未进入 F34 四锚 | 锚点缺口 | **本轮已 append** note/tasks/checklist |

**另有背景风险**：preflight 63ms 可能含 P13 背景噪声（`e35-errsem-invalid` 风暴 / EBUSY），旧臂无同轮日志 ⇒ 不能排除噪声混淆。

---

## 5. GN-004 状态

| 项 | 值 |
|---|---|
| 复核类型 | GN-004 独立审查（channel = task 工具 `subagent_type=GN-004`；当次 `governance_submit` 不可达） |
| task_id | `ses_e2aeb4cb2ffeIRqsVDcofUAYn4` |
| 判定 | **`CAUTION-PASS`** |
| 核心主张 | 三条独立复现：(a) 子区间 21/21；(b) 8 段 p50（183.0 / 151.6 / 63 / 23 / 67 / 1）可复算；(c) 帧构建+发射 1ms |
| 必改项 | **MF1–MF10**，本轮逐条核对：文档/数据均已落地；**唯一数据级残留 = `hypotheses.json` 的 `unattributed_ms.value=0.0`，本轮已修（F1）** |
| 未独立复核 | H7「旧核 404」（P13 声明）、t_kernel 的 truth-DB 读取路径、bridge log 与主进程时钟同源精度、preflight 59ms 窗口与 post_idle 机制 |
| 闭合含义 | CAUTION-PASS **不是**「已闭合」；执行者不自批闭合 |

---

## 6. finalize 核验结论

| 核验 | 结果 |
|---|---|
| K1 关键结论一致性 | **PASS**（raw 复算 + 独立叶一致，无数字差） |
| K2 GN-004 / MF1–MF10 落地与旧口径 | **PASS**（1 处实质残留 F1 已修；30ms 旧判据已加注 F2） |
| K3 三处数值一致 / 缺失语义 | **PASS**（151.6 / 63 / 67 / 1 / 183 三处对齐；缺失为 null；F4 计数已修） |
| K4 证据 / 红先证 / F40 | **PASS（R-1 已闭合）**（红先证 6/6、器械自检齐；F40 复跑 PASS 1/1、7/7 步、产物在案） |
| K5 key 脱敏 | **PASS**（复跑扫描 82 文件 / 0 命中；`deepseekapi.md` 仅路径注释，值未复制；F15 假阳性已消除） |

**10 处不一致已最小修正**（F1–F7 + F13 + F14 + F15，见 `finalization/corrections_log.md`）；**R-1 已闭合**；R-2..R-5 如实登记。**未改结论、未改 raw 内容、未改 R13.5 原报告、未写 public。**

### 6.1 R-1 闭合证据（F40 唯一入口复跑）

| 判据 | 实测 |
|---|---|
| 证据 | `f40/r13_5a_entry_rerun_r1/`（run_id `20261113T141311Z_26524`） |
| 状态 / 墙 | **PASS 1/1**；case 120 / whole 120 / step 30 / stall 30；`wall_actual 0.532s` |
| 资源门 | avail 14884.8MB ≥ 6144 |
| 单案步骤 | `progress.txt` **7/7**（含 build_summary / key_scan） |
| 产物位置 | `summary.json` / `key_scan.txt` / `entry_result.json` 全在 case 证据目录 |
| 时间戳 | entry `14:13:11Z` > script mtime `14:12:40Z` |
| key 扫描 | 82 文件 / **0 命中** |
| raw 内容 | 备份对比 24/24 SHA256 一致（未改 raw 内容） |
| 旧证据 | `f40/r13_5a_entry/**`（21:23:29）保留；另保留 blocked / draft 两次尝试痕迹 |

---

## 7. 文件索引

### R13.5a（本 campaign）
| 文件 | 内容 |
|---|---|
| `r13_5a/contract.md` | 预注册契约 / 度量定义 / 阈值 / 禁止项 |
| `r13_5a/instrumentation.md` | 观测面与最小侵入解析器 |
| `r13_5a/hypotheses.json` | H1–H10 判定（`unattributed_ms` 已按 MF6 修正） |
| `r13_5a/arms.json` | 两臂定义与偏差 D1–D3 |
| `r13_5a/metrics_schema.json` | 字段/缺失语义/阈值 |
| `r13_5a/decision.md` | 因果账本 / H4-H7-H8 / R14 / GN 修正 |
| `r13_5a/report.md` | 面向人的报告（根级） |
| `r13_5a/report/report.html` | 报告渲染版 |
| `r13_5a/report/R13_5_R13_5a_MERGED.md|html` | R13.5 + R13.5a 合并报告 |
| `r13_5a/summary/summary.json` | 机器可读汇总（含逐段 p50/p95） |
| `r13_5a/summary/gn004.json` | GN-004 CAUTION-PASS + MF1–MF10 |
| `r13_5a/summary/key_scan.txt` | 敏感扫描（历史 45 文件 / 0 命中；R-1 复跑为 82 文件 / 0 命中） |
| `r13_5a/redfirst/redfirst.json` | 红先证 6/6 |
| `r13_5a/raw/p13_reanalysis/**` | 逐样本账本 / CSV / 子腿 / 配对审计 |
| `r13_5a/f40/r13_5a_entry/**` | F40 旧证据（21:23:29，保留） |
| `r13_5a/f40/r13_5a_entry_rerun_r1/**` | **R-1 复跑证据**（PASS 1/1，7/7 步，产物在案，0 key） |
| `r13_5a/finalization/**` | **本包**：核验记录 / 修正日志 / 独立复核 / verification.json / FINAL |

### R13.5（原始，未改）
`test_reports/f34/r13_5/{report.md, decision.md, summary.json, redfirst.json, analysis/**, raw/**, f40/**}`

### 锚点
- F34 四锚：`.trae/specs/f34-subagent-hang-guard/{spec,topology,tasks,checklist}.md`（本轮已 append R13.5a-finalize）
- F34 note：`.trae/specs/f34-subagent-hang-guard/note.md`（本轮已 append）

---

## 8. 一句话交接

> R13.5a 的价值不是「又找到一个慢点」，而是**纠正了一个会被 R14 误用的口径**：`A_main_kernel` 是子区间，152ms 不是帧路径，帧构建+发射只有 1ms；真正要打的是治理 preflight（63ms）与 idle 后主进程 confirm 尾（67ms / p95 1.17s），且**两者都必须先插桩再动手**。R13.5a 本身仍是 `CAUTION-PASS`，机制残差 `UNDECIDABLE`，**不闭合**。证据链 R-1 已闭合（F40 单案 7/7 步）。
