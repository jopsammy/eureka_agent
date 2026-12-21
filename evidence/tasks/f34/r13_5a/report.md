# R13.5a 报告：`A_main_kernel` 23ms vs F34 `A_main` 183ms 的 152ms 归因

> 2026-11-13 · 只读归因（不做 R14 优化 / 不改 N++ 默认 / 不写 public / 不改 `r12_equiv3/**`）
> 判定：**`ATTRIBUTED`（时间戳级）**；因果机制（preflight 子腿 / post_idle mirror）仍 `UNDECIDABLE`
> GN-004 独立复核：**CAUTION-PASS**（MF1–MF10 已修正，见 `decision.md §9`）
> 底稿：`decision.md` · `summary/summary.json` · `summary/gn004.json` · `redfirst/redfirst.json` · `raw/p13_reanalysis/**` · `f40/r13_5a_entry/**`

## 0. 读法（一句话）

`A_main_kernel` **不是**「核总耗时」，而是 bridge 的 `t_interrupt_request → t_idle_confirmed` 子区间（23ms），严格嵌在 `A_main` 的 `stop_start→stop_end` 内（21/21 配对）。所以 **`152ms = A_main − A_main_kernel` 不是「核之后的主/桥帧路径」**，而是停机链里除「中断→idle 确认」之外的全部时间——**大头是治理 preflight 63ms + idle 后主进程 confirm 尾 67ms；帧构建+发射只有 1ms**。

## 1. 152ms 逐样本归因（B-new n=21，p50/p95）

| 段 | p50 | p95 | 归属 | 证据 | 置信 |
|---|---:|---:|---|---|---|
| ipc（renderer→main） | 5.0 | 7.1 | — | F02R9 `enter.t − t_decide` | 高（clock skew 已测） |
| resolve | 1.0 | 1.0 | — | `resolved − enter` | 高 |
| **治理 preflight** | **63.0** | **113.0** | R14-A（位置） | `preflight − resolved` | 高（段）/ 机制待验 |
| preflight→stop_start | 1.0 | 1.0 | — | F02R9 | 高 |
| pre_dispatch | 3.0 | 62.0 | — | `t_interrupt_request − stop_start` | 高 |
| **A_main_kernel** | **23.0** | **39.0** | 指标本身 | bridge `kernel_timing` | 高（子区间，21/21） |
| **idle 后 confirm 尾** | **67.0** | **1174.0** | R14-B（位置） | `stop_end − t_idle_confirmed` | 位置高 / 机制 UNDECIDABLE |
| 帧构建+发射 | 1.0 | 2.0 | 不改 | `emitted − stop_end` | 高 |
| **A_main** | **183.0** | **1360.8** | — | `t_frame_emit − t_decide` | 高 |
| **152 = A_main − A_main_kernel** | **151.6** | **1333.8** | — | 逐样本差的中位数 | 高 |

**⚠ p50 分量不可相加**：上表 p50 相加 = 164.0，不是 151.6（这正是本卡要纠正的 p50 谬误）。正确闭合是逐样本：8 段相消后与 `A_main` 差 ≤1ms（本质校验 `F02R9 emitted == F20 atMs`）。逐样本 CSV：`raw/p13_reanalysis/final_ledger_b_new.csv`。

- **A_main 的核前后**：`t_decide→t_kernel` p50 83.5；`t_kernel→t_frame_emit` p50 88.0。
- **152 围绕 amk 窗口**：amk 前 **75.2ms**、amk 后 **67.0ms**（逐样本和恒等 = 151.6）。`t_kernel` 落在 amk 窗口内，故 75.2/67.0 **不应**标成「核前/核后」。

## 2. 测量还是产品？

- **矛盾（23 vs 183）本身 = 度量定义错配（H4）**：`A_main_kernel` 是 `A_main` 的子区间；不能把 `A_main − A_main_kernel` 当「帧路径」或「核后时间」。
- **152ms 本身 = 真实产品时间（位置级）**：治理 preflight 63ms（新核 vs 旧核 +56）+ idle 后主进程 confirm 尾 67ms p50（p95 1.17s）。
- **器械健康**：帧 join 21/21（`emitted == F20 atMs`，≤1ms）；`clock_skew_ms` 已测（b_new p50 −0.7ms / max abs 19.3ms）。无需“修器械后重跑”；需修的是**指标定义/报告口径**。

## 3. 新核 vs 旧核（同语义，分列不混算）

| 段 p50 | B-old | B-new | Δ |
|---|---:|---:|---:|
| resolved→preflight | **7.0** | **63.0** | **+56.0** |
| stop_start→stop_end | 111.0 | 103.0 | −8.0（p95 163→1207） |
| stop_end→emitted | 1.0 | 1.0 | 0 |
| A_main | **131.9** | **183.0** | **+51.1** |
| A_main_kernel | null（旧桥无） | 23.0 | 不可跨核比 |

- 两臂均 `short=true` 21/21；跨核 A_main 差几乎全在治理 preflight。
- preflight 子腿：治理 status 很快；核 busy `GET /session/status` 约 7–33ms；**窗口内仍有约 59ms（p50，max 145ms）无可观测腿空档** ⇒ 「关键腿 = /session/status」是**待验假设**，不是结论。
- 臂不平衡：旧 7 case×3 turn vs 新 21 case×1；旧臂无同 schema bridge access log。

## 4. H4 / H7 / H8

| H | 判定 | 一句 |
|---|---|---|
| H4 | **CONFIRMED（对矛盾）；器械健康** | A_main_kernel 是 A_main 严格子区间；帧 join 21/21；clock skew 已测 |
| H7 | PASS，非本矛盾原因 | 新核在路径、指标在读数（旧核 404 来自 P13 声明，本卡未重放） |
| H8 | **对 152ms 证伪（限定）** | frame→store 2.3ms、帧构建 1ms、1 frame/child；不否定「poll 机制总体」 |

**先 H4 再判产品**：纠正度量语义后，产品目标 = preflight（位置 63）+ post-idle confirm（位置 67/1.17s）；**机制均未闭合**。

## 5. 未归属（更正口径）

- **时间戳划分完整**（帧 join ≤1ms）。
- **30ms 门在本构造下结构性不可触发**（8 段和是恒等式）——「0ms 未归属」会误导；正确表述：**因果残差 = preflight 子腿（~59ms 不可观测窗口）+ post_idle_confirm 机制 = `UNDECIDABLE`**。
- `post_idle_confirm` 内部（mirror 更新 vs SSE 传播）未开内部插桩 → `UNDECIDABLE`。

## 6. R14 建议

1. **先改口径**：六阶段账本；`A_main_kernel` 更名「bridge idle-confirm span」；禁 p50 相加与「子区间相减 = 帧路径」。
2. **R14-A**：先插桩 preflight 子腿，再决定改 `/session/status`/coalescing（63→~10–15ms 为目标）。
3. **R14-B**：先开 mirror/SSE 插桩，再定 confirm 对齐/事件化（p95 1.2s→~100ms 量为目标）。
4. **不做**：不为 152ms 优化帧/渲染（但 `B_render 188.9 / D_total 392.2` 仍大，属另一主题）；不改 N++ 默认。

## 7. 证据 / 红先证 / F40 / 安全

- **F40 唯一入口**：`f40/r13_5a_entry/summary.json` = **PASS 1/1**；`build_summary` 与 `key_scan` 已纳入该 case（可追溯）。
- **红先证** `redfirst/redfirst.json` = **6/6**：A（amk 当配对基线不成立 0/21）、B（帧 +200ms join 断裂）、C（缺帧 → null + reason）、D（错 child 不可 join）、E（掉阶段 → 链不完整）、**F（pairing 移出窗口 / 错 session 必须被拒）**。
- **器械自检**：阶段链 6/6 = 42/42（两臂）、帧 join 21/21、bridge 子区间 21/21。
- **安全**：未起栈、未碰 4096/8770/23333、无 key 落盘/打印（`summary/key_scan.txt`：45 文件 0 命中；finalize 独立复扫亦 0 命中）。

## 8. 残余

- 顺序非随机（P13 顺序块；B-new 跨两次独立栈）；未新起 live 臂（决定性 n=21 raw 已存在；fresh B-old 需重启共享 8770/4096，被边界禁止）。
- preflight 63ms 可能含 P13 背景噪声（`e35-errsem-invalid` 风暴 / EBUSY），且旧臂无同轮日志 ⇒ 不能排除噪声混淆。
- 机制未拆；结论为 `ATTRIBUTED`（时间戳级），不是「停机链已解释完」。
- 结论经 GN-004 复核（CAUTION-PASS），MF1–MF10 已修正；不复核项见 `summary/gn004.json`。
