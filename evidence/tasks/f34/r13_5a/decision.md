# R13.5a 因果账本（decision.md）

> **判定：`ATTRIBUTED`（时间戳级）**：152ms 矛盾 = 度量定义错配（`A_main_kernel` 是 `A_main` 的子区间）+ 真实停机链耗时。
> **限定**：`ATTRIBUTED` 只表示「时间戳划分完整（帧 join ≤1ms）」；**不等于「停机链因果已解释完」**——preflight 的 59ms 不可观测窗口与 post_idle_confirm 的 mirror/SSE 机制仍是 `UNDECIDABLE`。
> 证据：P13 同日实机 raw（只读复用）。R13.5a 未起栈、未改产品、未碰共享面。
> **GN-004 复核：`CAUTION-PASS`**（独立 session `ses_e2aeb4cb2ffeIRqsVDcofUAYn4`）；MF1–MF10 已按复核意见修正，见 §9。

## 1. 一句话结论

**`A_main_kernel` 不是「核总耗时」，而是 bridge 的 `t_interrupt_request → t_idle_confirmed` 子区间（p50 23ms），严格嵌在 `A_main` 的 `stop_start→stop_end` 内（21/21 配对成立）。因此 `152ms = A_main − A_main_kernel` 不是「核之后的主/桥帧路径」，而是停机链里除「中断→idle 确认」之外的全部时间。**

逐样本（n=21）的关键事实：
- `A_main`（p50 183.0）= **核终态前后**：`t_decide→t_kernel` p50 **83.5** + `t_kernel→t_frame_emit` p50 **88.0**。
- `152`（逐样本差的中位数 **151.6**；注意 p50 分量不可相加）拆成：**中断请求前 75.2（p50）** + **idle 确认后 67.0（p50）**；逐样本 `before_amk + after_amk ≡ A_main − A_main_kernel`（0 违例）。
- 帧构建+发射（`stop_end→emitted`）**p50 1ms**——不是 152ms 的来源（H1/H8 对 152ms 证伪）。
- 真实产品大头：**治理 preflight 63ms**（新核 63 vs 旧核 7）与 **idle 后主进程 confirm 尾 67ms p50 / 1174ms p95**。

## 2. 152ms 归因账本（B-new n=21）

`A_main = t_frame_emit − t_decide`；`A_main_kernel = t_idle_confirmed − t_interrupt_request`。

| 段 | p50 | p95 | min | max | 证据 | 置信 | R14 |
|---|---:|---:|---:|---:|---|---|---|
| ipc（renderer confirm → main enter） | 5.0 | 7.1 | 1.3 | 15.6 | F02R9 `enter.t − t_decide` | 高（含 clock skew，见 §5） | 不改 |
| resolve（relay→kernel id） | 1.0 | 1.0 | 0 | 2 | `resolved − enter` | 高 | 不改 |
| **治理 preflight** | **63.0** | **113.0** | 6 | 152 | `preflight − resolved` | 高（段）/ 机制待验 | **R14-A 目标** |
| preflight→stop_start | 1.0 | 1.0 | 0 | 1 | F02R9 | 高 | 不改 |
| pre_dispatch（stop_start→中断请求） | 3.0 | 62.0 | 2 | 76 | `t_interrupt_request − stop_start` | 高 | 不改 |
| **A_main_kernel（bridge 中断→idle）** | **23.0** | **39.0** | 13 | 47 | bridge `/healthz.kernel_timing.last` | 高（同 session，21/21） | 不再当“核总耗时” |
| **idle 后主进程 confirm 尾** | **67.0** | **1174.0** | 10 | 1234 | `stop_end − t_idle_confirmed` | 位置高；机制 UNDECIDABLE | **R14-B 目标** |
| frame build+emit | 1.0 | 2.0 | 0 | 2 | `emitted − stop_end`；`F20 atMs` 校验 | 高 | 不改 |
| **A_main** | **183.0** | **1360.8** | 52.7 | 1368.4 | `t_frame_emit − t_decide` | 高 | — |
| **152 = A_main − A_main_kernel** | **151.6** | **1333.8** | 35.7 | 1354.4 | 逐样本差的中位数 | 高 | — |

**可加性纪律**：上表 p50 分量**不可相加**（相加 = 164.0，不是 151.6）——这正是本卡要纠正的 p50 谬误。正确的闭合是**逐样本**：`ipc+resolve+preflight+p2s+pre_dispatch+A_main_kernel+post_idle+frame` 逐样本相消后等于 `emitted − t_decide`，与 `A_main` 的差 ≤1ms（该等式实质校验 `F02R9 emitted == F20 atMs`，见 §6）。逐样本 CSV：`raw/p13_reanalysis/final_ledger_b_new.csv`。

### 2.1 152ms 落在 `t_decide→t_kernel` 还是 `t_kernel→t_frame_emit`？

| 粗分（逐样本，p50） | p50 | p95 | max | 组成 |
|---|---:|---:|---:|---|
| `t_decide → t_kernel` | 83.5 | 127.4 | 166.8 | ipc + resolve + preflight + p2s + pre_dispatch +（中断→核终态） |
| `t_kernel → t_frame_emit` | 88.0 | 1197.0 | 1241.0 | （核终态→idle）+ post_idle_confirm + frame |

`152` 扣掉 `A_main_kernel` 后（**围绕 amk 窗口**，不是围绕 t_kernel）：**amk 前 75.2ms**、**amk 后 67.0ms**（逐样本和恒等于 151.6，0 违例）。**152ms 不是单段**：前半 = 治理 preflight，后半 = idle 确认后的主进程 confirm 尾。注意 `t_kernel` 落在 amk 窗口内（req→t_kernel p50 7ms、t_kernel→idle p50 15ms），所以「核前/核后」的标签只适用于 `A_main` 的 83.5/88.0，不适用于 152 的 75.2/67.0。

## 3. 新核 vs 旧核（同语义，A_main / A_main_kernel 分列，不混算）

同一 F02R9 六阶段口径，B-old（旧核 4096/8770）与 B-new（prokaryon 23336/8771）各 n=21：

| 段（p50） | B-old | B-new | Δ |
|---|---:|---:|---:|
| ipc | 5.2 | 5.0 | −0.2 |
| resolve | 1.0 | 1.0 | 0 |
| **resolved→preflight** | **7.0** | **63.0** | **+56.0** |
| preflight→stop_start | 1.0 | 1.0 | 0 |
| **stop_start→stop_end** | **111.0** | **103.0** | −8.0（p95 163→1207） |
| └ pre_abort（stop_start→t_kernel） | 38.0 | 9.0 | −29.0 |
| └ post_abort（t_kernel→stop_end） | 80.0 | 88.0 | +8.0（p95 98→1196） |
| stop_end→emitted | 1.0 | 1.0 | 0 |
| **A_main** | **131.9** | **183.0** | **+51.1** |
| `A_main_kernel` | null（旧桥无此指标） | 23.0 | 不可跨核比 |

- 两臂均 `short=true` 21/21（同一条停链短路路径），阶段语义可比。
- **跨核 A_main 差（+51ms）几乎全在 `resolved→preflight`（+56ms）**；`stop_start→stop_end` 中位数反而略降，但新核 p95 出现 1.2s 尾。
- 口径差异（须随结论读）：B-old 7 case×3 turn vs B-new 21 case×1；B-old 帧锚 `t_record`（有 terminal record）vs B-new `t_decide`（prokaryon 无 terminal record table）；**B-old 无同 schema bridge access log**，故 preflight 子腿只在 new 臂可查。

### 3.1 preflight 子腿（**假设，未证**）

bridge access log（B-new）：治理 child status 请求完成后距 preflight **59ms（p50，max 145ms）**；核 busy `GET /session/status` 自身约 7–33ms；**但窗口内还有约 59ms 的无可观测腿空档**（readChildOriginKind / DB / 事件循环 / 并发流量）。因此「关键腿 = `/session/status`」只是**待验假设**，不是结论。R14-A 必须先做主进程内 preflight 子腿插桩（并尽量补旧臂同口径日志），再改实现。

## 4. H4 / H7 / H8 判定

| ID | 判定 | 依据 |
|---|---|---|
| **H4（测量/配对/时钟/度量定义）** | **CONFIRMED（对“矛盾”）；器械健康** | `A_main_kernel` 是 `A_main` 严格子区间（req/idle ∈ [stop_start,stop_end]，同 child，21/21）；帧 join 精确（`emitted==F20 atMs` 21/21，≤1ms）；`clock_skew_ms` 已直测（b_new p50 −0.7ms / max abs 19.3ms）。⇒ 152ms 是「扣掉子区间后的全链残量」，不是帧路径，也不是时钟/配对伪影。 |
| **H7（新核接线）** | **PASS，非本矛盾原因** | A_main_kernel 在 path 上；session==child kernel（21/21）；旧核 404 来自 P13 A0-wiring（本卡未重放）。 |
| **H8（旧核队列/轮询/帧突发）** | **对 152ms 证伪（限定）** | frame→store 2.3ms、帧构建 1ms、1 frame/child；152 的两大块是治理 preflight 与 idle 后主进程 confirm 尾。**限定**：这不否定「poll 机制总体」，而是否定「旧核队列/帧突发直接进入帧路径」。 |

**H4 优先于 H7/H8？** 是（就“矛盾”的解释而言）：先纠正度量语义（`A_main_kernel` 不是核总耗时；`A_main − A_main_kernel` 不是帧路径），再判产品。纠正后产品面 = preflight + post-idle confirm（**位置**已定，**机制**未定）。H4 不是「器械坏了」：帧配对、时钟都健康；需要修的是**指标定义/报告口径**。

## 5. 时钟与配对（器械自检）

- `clock_skew_ms`（renderer epoch − python epoch）**raw 21/21 有值**：b_new p50 −0.7ms / p95 0.9 / max 19.3（max abs）；b_old p50 0.6 / max abs 9.0。它会给 `ipc_decide_to_enter` 带来最多 ~19ms 的偏差（最坏样本），不影响 p50 结论。**更正此前「raw 为 null」的误述（GN-004 MF1）。**
- 帧配对：每 child 恰好 1 条 `F20 terminal frame emitted`；`emitted − atMs ∈ {0,1}` 21/21。**限定**：该 21/21 只覆盖 `F02R9 emitted == F20 atMs`；`frame_id` 为 null（prokaryon 无 terminal record table），样本 21 存在负 `stream_to_store`（渲染层更早 turn 的记号，不影响 A_main）。
- bridge 子区间配对：21/21（session 一致、req/idle ∈ [stop_start, stop_end]）；红先证 F 覆盖「移出窗口 / 错 session 必须被拒」。

## 6. 未归属（更正口径）

- **时间戳划分完整**：逐样本 8 段相消后 = `emitted − t_decide`，与 `A_main` 差 ≤1ms（本质是 `emitted == F20 atMs`）。
- **30ms 门在本构造下结构性不可触发**（因为 8 段和是恒等式）——此前「段级未归属 0ms」的表述会误导，**已改为**：时间戳级归因完成；**因果残差 = preflight 子腿（~59ms 不可观测窗口）+ post_idle_confirm 机制 = `UNDECIDABLE`**。
- **机制级未闭合**：`post_idle_confirm`（67ms p50 / 1174ms p95）内部是「in-process mirror 更新慢」还是「SSE 传播慢」，未开 mirror 内部插桩 → `UNDECIDABLE`。

## 7. R14 决策

**主决策：先改指标口径，再打停机链两段；不优化 renderer 帧路径（仅就这 152ms）。**

1. **口径修正（先做）**：报告改用六阶段账本；`A_main_kernel` 更名「bridge idle-confirm span」；禁止 `A_main − A_main_kernel = 帧路径` 与 p50 相加；`ATTRIBUTED` 只表示时间戳级。
2. **R14-A｜治理 preflight（63ms，新核 vs 旧核 +56）**：**先插桩**主进程内子腿（readChildOriginKind、governance status、kernel busy `/session/status`、事件循环等待），再决定是否改 coalescing/批处理。目标：把 resolved→preflight 拉回 ~10–15ms。
3. **R14-B｜idle 后主进程 confirm 尾（67ms p50 / 1174ms p95）**：**先开 mirror/SSE 插桩**，判定是 mirror 更新慢还是 SSE 传播慢；再对齐两条确认通道或事件化 confirm。目标 p95 从 1.2s 降到 ~100ms 量级。
4. **不做**：不为 152ms 优化帧构建/渲染；不改 N++ 默认；不把 `A_main_kernel` 当核总耗时；不在机制未拆前宣称停机链已优化。

> 注意：`B_render p50 188.9 / D_total p50 392.2` 仍大于 152ms；「不优化帧/渲染」只在「解释这 152ms」的语境成立，不代表渲染层整体不慢。

## 8. 残余 / 限制

1. 顺序非随机（P13 顺序块）；B-new 跨两次独立栈（case 1–7 / 8–21），B-old 独立旧核栈；严格随机序未跑。
2. R13.5a 未新起 live 臂：决定性 n=21 raw 已存在；fresh B-old 需重启共享 4096/8770，被边界禁止。
3. preflight 机制（59ms 空档）与 post_idle_confirm 机制未插桩 → `UNDECIDABLE`；P13 背景噪声（`e35-errsem-invalid` 风暴 / EBUSY）可能抬高 63ms，且旧臂无同轮日志，**不能排除噪声混淆**。
4. 两臂不平衡（旧 7×3 vs 新 21×1）；B-old 无 bridge access log。
5. 「152」与 R13.5 报告的 152.1 一致（0.5ms 口径差）；p50 分量不可相加。

## 9. GN-004 复核（CAUTION-PASS）与修正

- 复核方：GN-004 独立 session `ses_e2aeb4cb2ffeIRqsVDcofUAYn4`；结论 **CAUTION-PASS**（三条核心主张可独立复现，但交付物需修正）。
- 已修正：**MF1** clock skew 误述（已改为实测）；**MF2** p50 相加谬误（已删除等式，改逐样本）；**MF3** t_kernel 前后错标（改为 amk 前/后，并另给 A_main 的 t_kernel 拆分）；**MF4** preflight 关键腿过度声明（降级为假设）；**MF5** `pairing_audit.json` 未加注 PAIRING_FLAW（已重写并区分 used/unused 人群）；**MF6** 「0ms 未归属」不可证伪（改为「时间戳划分完整 + 因果残差 UNDECIDABLE」）；**MF7** 帧配对表述过宽（限定范围 + 样本 21 存疑）；**MF8** 红先证缺口（新增 F；C 改为走 metric 路径）；**MF9** build_summary/key_scan 未入 F40（已纳入 entry）；**MF10** 硬编码 6.7（改为读取）。
- 未独立复核项（随结论读）：H7 的「旧核 404」（P13 声明）、t_kernel 的 DB 读取路径、bridge log 与主进程时钟同源精度、preflight 59ms 窗口与 post_idle 机制。

## 10. 交付物

- `summary/summary.json`、`summary/gn004.json`、`redfirst/redfirst.json`（6/6）、`raw/p13_reanalysis/*`（含逐样本 CSV）、`f40/r13_5a_entry/**`（F40 唯一入口，包含 build_summary/key_scan，PASS 1/1）。
- `report.md`（根级）、`report/report.html`、`report/R13_5_R13_5a_MERGED.md|html`、`finalization/R13_5_R13_5a_FINAL.md|html`；R13.5 原报告保留。
