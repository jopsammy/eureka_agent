# R13.5 + R13.5a 合并报告（整体汇报用）

> 2026-11-13 · R13.5（原始 campaign，报告保留不动：`test_reports/f34/r13_5/report.md`）+ R13.5a（152ms 追加归因）
> 用途：整体汇报。细节以各自 `decision.md` / `summary.json` / `redfirst.json` / `raw/**` 为准。

---

## 0. 执行摘要

| 项 | R13.5（原始） | R13.5a（追加归因） |
|---|---|---|
| 问题 | B_render 303ms 未归属 / F701 接线 / H8 | `A_main_kernel` 23ms vs `A_main` 183ms 的 152ms |
| 判定 | A0-wiring **PASS**（修复后）；B-old **PASS n=21**；B-new F34 A_main 先 UNDECIDABLE（能力缺口）后 P13 **n=21 完成**；N++ **SKIPPED(condition)** | **ATTRIBUTED（时间戳级）**：152ms = 度量定义错配 + 真实停机链；因果残差（preflight 子腿 / post_idle 机制）**UNDECIDABLE** |
| 关键发现 | 慢/快从 200ms 阈值改为预注册 95.73ms；B_render 慢簇在 commit→DOM；A2 quiescent 把慢簇 7/21→1/21 | `A_main_kernel` 是 `A_main` 的**子区间**；152ms 大头 = 治理 preflight 63ms + idle 后主进程 confirm 尾 67ms（p95 1.17s）；帧构建+发射 **1ms** |
| R14 | 不优化 renderer；先接线/能力 | 先改指标口径；打 preflight + post-idle confirm |

**一句话**：R13.5 把「B_render 不可解释的 303ms」拆成可用账本；R13.5a 进一步证明「A_main_kernel 23ms vs A_main 183ms」不是核慢、也不是帧路径，而是**停机链的两段主进程/桥侧工作**（治理预检 63ms、idle 后确认尾 67ms），并给出可执行 R14 方向。

---

## 1. R13.5 关键结论（保留）

- **A0-wiring**：pre `WIRING_FAIL` → post **PASS**（W-A..W-E 全真；cherry dev-51 → bridge 8771 → prokaryon 23336；旧核 4096 不在路径）。残余：端到端 turn（后由 provider 修复 PASS）、sidecar base 仍 4096、A_main_kernel n=1（后补 n=21）。
- **Provider**：根因 = prokaryon 模型面只读 env；最小修复 = `provider_contract.json`（无密钥）+ `ModelRunner.from_provider_contract`；端到端 turn **PASS**（`deepseek-flash`，text `OK`，旧核 404）。
- **R13.5 single-tier**：B-old **PASS n=21**（A_main p50 131.9 / p95 184.2；identity max err 0.0ms）；B-new F34 A_main 因「prokaryon 无 task/bash ⇒ 无 delegated child」先 UNDECIDABLE，P7/P10/P11/P12/P13 逐步补齐 child 登记与可见性后，**P13 完成 B-new n=21**（A_main p50 183.0 / p95 1360.8）。
- **B-new-nplus**：条件 `A_main < 131.9` 不成立 → **SKIPPED(condition)**；N++ 默认 OFF 未动。
- **A1/A2**：各 n=21；A2 quiescent 把 D_DOM 慢簇 7/21→1/21、p95 380.1→51.4ms。
- **慢阈值**：预注册 `A0-static d_dom p99 65.73 + 30 = 95.73ms`（不事后改）。
- **器械缺陷**：P13 抓到并修复 D-T1（status 大写被小写比较丢弃），原始数据未改。
- **R13.5 遗留的未解释量**：`A_main − A_main_kernel` p50 **152.1ms**、tail 1354ms（R13.5 §9.1 记为「主侧 frame 路径」热点）→ **由 R13.5a 归因**。

## 2. R13.5a：152ms 归因（核心）

### 2.1 测量语义（先纠正口径）

```text
A_main        = t_frame_emit − t_decide                     (全停机链：confirm click → main 发终态帧)
A_main_kernel = t_idle_confirmed − t_interrupt_request       (bridge: 中断请求 → busy 确认 idle)
```

- **A_main_kernel 严格嵌在 A_main 的 `stop_start→stop_end` 内**：21/21 同 session 配对成立。
- 因此 `A_main − A_main_kernel` **不是**「核之后的主/桥帧路径」，而是停机链里除「中断→idle 确认」之外的全部时间。
- 存在两个 `A_main_kernel` 人群：**active 中断**（P13 gap 使用的 23ms，逐样本 sidechannel）与 **post-terminal idle 中断**（driver 6.7ms，sample_id 与 probe 行不相交、未被用来相减）；两者都是 bridge 的 abort→idle 确认，不是核总耗时。

### 2.2 逐样本账本（B-new n=21，p50/p95）

| 段 | p50 | p95 | 归属 / 备注 |
|---|---:|---:|---|
| ipc（renderer→main） | 5.0 | 7.1 | — |
| resolve | 1.0 | 1.0 | — |
| **治理 preflight** | **63.0** | **113.0** | **R14-A**（位置；新核 63 vs 旧核 7；机制=待验假设） |
| preflight→stop_start | 1.0 | 1.0 | — |
| pre_dispatch | 3.0 | 62.0 | — |
| **A_main_kernel（bridge 中断→idle）** | **23.0** | **39.0** | 指标本身（子区间） |
| **idle 后主进程 confirm 尾** | **67.0** | **1174.0** | **R14-B**（bridge 已见 idle 后主进程仍等） |
| 帧构建+发射 | 1.0 | 2.0 | 不改（非瓶颈） |
| **A_main** | **183.0** | **1360.8** | — |
| **152 = A_main − A_main_kernel** | **151.6** | **1333.8** | 逐样本差的中位数（p50 分量不可相加） |

- 粗分：`A_main` 的 `t_decide→t_kernel` 83.5；`t_kernel→t_frame_emit` 88.0。152 围绕 amk 窗口：amk 前 **75.2ms**、amk 后 **67.0ms**（逐样本和恒等 = 151.6；**t_kernel 在 amk 内**，故 75.2/67.0 不是“核前/核后”）。
- **152ms 不是单段**：前半 = 治理 preflight，后半 = idle 后 confirm 尾。

### 2.3 新核 vs 旧核（同语义，分列不混算）

| 段 p50 | B-old | B-new | Δ |
|---|---:|---:|---:|
| resolved→preflight | 7.0 | **63.0** | **+56.0** |
| stop_start→stop_end | 111.0 | 103.0 | −8.0（p95 163→1207） |
| stop_end→emitted | 1.0 | 1.0 | 0 |
| A_main | 131.9 | 183.0 | +51.1 |
| A_main_kernel | null（旧桥无） | 23.0 | 不可跨核比 |

⇒ 跨核 A_main 差几乎全在**治理 preflight**；帧路径完全不解释。

### 2.4 H4 / H7 / H8

| H | 判定 | 一句 |
|---|---|---|
| **H4 测量/定义** | **CONFIRMED（对矛盾）；器械健康** | A_main_kernel 是子区间；帧 join 21/21、clock skew 已测（p50 −0.7 / max abs 19.3）；152 是全链残量，不是帧路径 |
| **H7 接线** | PASS，非本矛盾原因 | 新核在路径、指标在读数 |
| **H8 旧核队列/帧突发** | **对 152ms 证伪（限定）** | frame→store 2.3ms、帧构建 1ms；两大块是 preflight 与 idle 后 confirm 尾；不否定 poll 机制总体 |

### 2.5 未归属 / R14

- **时间戳划分完整**（帧 join ≤1ms）；**「0ms 未归属」不可证伪**（8 段和是恒等式）⇒ 因果残差 = preflight 子腿（~59ms 不可观测窗口）+ `post_idle_confirm` 机制（mirror vs SSE）= **UNDECIDABLE**。
- R14：① 先改口径（六阶段账本；`A_main_kernel` 更名 bridge idle-confirm span）；② R14-A 治理 preflight（**先插桩子腿**，目标 63→~10–15ms）；③ R14-B idle 后 confirm 尾（**先开 mirror/SSE 插桩**，目标 p95 1.2s→~100ms）；④ 不为 152ms 优化帧/渲染，不改 N++ 默认。

## 3. 双通道测试与器械

| 项 | 结果 |
|---|---|
| 通道 A（机械化） | R13.5/F40 各臂 PASS/如实 BLOCKED；R13.5a 时间戳划分 ≤1ms；红先证 **6/6** |
| 通道 B（MDLT） | P13 B-old/B-new n=21 实机（真实 Cherry/Electron + prokaryon + bridge）；R13.5a 只读复用，不新起栈 |
| F40 唯一入口 | R13.5a：`f40/r13_5a_entry/summary.json` = PASS 1/1（120s/120s/30s/30s） |
| 安全 | 未碰共享 4096/8770/23333；key 只读注入、未打印/落盘；R13.5a 零产品改动 |

## 4. 结论与下一步

1. **R13.5 的「主/桥帧路径 152ms」叙述不成立**：帧构建+发射 1ms。R13.5a 把它纠正为「治理 preflight + idle 后 confirm 尾」。
2. **R14 的两个真实靶点（位置级）**：治理 preflight（新核 +56ms）与主进程 idle 确认尾（mirror/SSE，p95 1.17s）。**机制均未闭合**：preflight 的 ~59ms 不可观测窗口、post_idle 的 mirror vs SSE，须先插桩再改实现。
3. **不要**：不要据 `A_main − A_main_kernel` 优化 renderer；不要把 `A_main_kernel` 当核总耗时；不要用 p50 相加；不要改 N++ 默认。
4. 残余：R13.5a 顺序非随机、未新起 live 臂（决定性 raw 已存在）、机制未拆。**GN-004 复核 = CAUTION-PASS**（session `ses_e2aeb4cb2ffeIRqsVDcofUAYn4`），MF1–MF10 已修正；`ATTRIBUTED` 仅表示时间戳级。

## 5. 文件索引

- R13.5（原报告保留）：`test_reports/f34/r13_5/{report.md, decision.md, summary.json, redfirst.json, analysis/**, raw/**, f40/**}`
- R13.5a：`test_reports/f34/r13_5a/{contract.md, instrumentation.md, hypotheses.json, arms.json, metrics_schema.json, decision.md, report.md, report/report.html, summary/summary.json, redfirst/redfirst.json, raw/p13_reanalysis/**, f40/r13_5a_entry/**}`
- 本合并报告：`test_reports/f34/r13_5a/report/R13_5_R13_5a_MERGED.md` + `.html`
