# F702 面-B（核心执行与事件链面）· 独立二次检查（只读审计）

> **审计角色**：独立二次检查叶（只读）。**未跑测试、未起进程、未连端口、未写除本文件外任何文件。**
> **审计对象**：`.eureka/specs/F702-kernel-potential-release/zhongda/02-core-delivery/`（face-spec / face-tasks / face-topology / face-checklist / INDEX_f）
> **对照证据**：`test_reports/f702/{a,b,c,d,e}/**`、`test_reports/f702/livebackfill/**`、`test_reports/f702/residual/laneA..G/**`、`test_reports/f702/f/_recon/residual_inventory.md`、`current-note.md`、`zhongda/F702-control-surface.md`。
> **任务书版本注**：任务书写“face-tasks §八 v3–v18”；实际文件已追加到 **v25**（人类签收），并在 v25 之后又追加了一段**原误标 v18、改标 v23** 的历史块（见 §7）。
> **判定值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；三值 `已闭合 / 未闭合 / 当前不可判定`（不压扁、不把 BLOCKED 写成 PASS）。

---

## 0. 结论速览（给主线程）

| 问题 | 结论 |
|---|---|
| 面-B 面级三值 | **`已闭合`（人类签收 2026-11-26）**——但性质是 **「人类签收 + GN-004 三轮 CAUTION（抽样盲复算）」的合成闭合**，不是「22 点逐点独立复算全绿」。 |
| 22 点证据 | **22/22 均有实证据**（机制级 + live 或 live 等效）；**未发现把 `BLOCKED/UNDECIDABLE` 硬写成 `PASS` 的伪绿**（A6、C1 的转换均有补齐证据）。 |
| 点级“已闭合”自述 | **仅 B3、C3-FIX 两点-level verdict 明确写“已闭合”**；A6 写“已闭合·机制级（待独立复核）”；**其余 19 点 verdict 原文仍是“未闭合 / 待独立复核 / 不构成闭合”**。 |
| 真闭合 vs 仅机制级 | **面级（human+GN-004 覆盖）= 22/22**；**点级「自述已闭合」= 2 项（+A6 带保留）**；**“机制级/机制+live PASS，待独立复核” ≈ 19 项**。 |
| 假 PASS / 缺口 | **5 条**（§5）：① B9 `aep/pool.sessions` 第二增长路径 **未闭合且从终表消失**；② D5/FC1 “UI 文本可达” 仅事件流等效、非 Electron DOM；③ R-3 `start=` 真核端到端 live 未跑；④ R-4-b“已收口”口径被 v24 真核实测推翻（残余 602ms）；⑤ 锚点自洽/可追溯缺口（末尾矛盾、版本重号、GN-004 无归档件、current-note 未同步）。 |
| 门影响（一句） | 面-B 闭合**解除 F702 五面之一的阻塞**并解锁面-D/面-E 接口消费；但 **F702 人类活测门仍未开**（面-D 复核收尾、面-E `BLOCKED(core_dependency)`、G2/current-note 未同步），且面-B 自带 accepted residual（R-9 纯长、R-4-c、D5 DOM、B9 pool）**不等于技术全绿**。 |

> **审计定性**：不是“面-B 造假”。证据链大体真实、live 回填确实发现并修复了 3 个真实缺陷（A5 自死锁 / D1 legacy limit / adapter busy fail-open）。真正的问题在**“收口口径”**：把“机制级 PASS + 人类接受残差”表述成“残差全收口/原子全闭合”，并**丢失了一条已登记的残差（B9 pool）**。

---

## 1. 证据基线（本次实际读取）

| 类别 | 落点 |
|---|---|
| 面锚点包 | `02-core-delivery/face-spec.md`、`face-tasks.md`（350 行，v3–v25 + 尾部误标块）、`face-topology.md`、`face-checklist.md`、`INDEX_f.md` |
| 上位状态 | `zhongda/F702-control-surface.md`、`current-note.md` |
| 点级 verdict | `a/a1..a6`、`a/a5fix`、`a/a6full`；`b/b1,b3,b8,b9`；`c/c1,c2,c3,c3fix,c4a,c4b,c5`；`d/d1,d1fix,d2,d3,d4,d5`；`e/e1,e2,e2live` |
| live 回填 | `livebackfill/l1`（A1/A2）、`l2`（A5/C1/C2）、`l3`（D1/D2/D3）、`l4`（B9/C4b）、`l5`（B1/B3） |
| 残差车道 | `residual/laneA`（R-2/R-10/R-7）、`laneB`（R-3/R-8/R-1）、`laneC`（R-4/R-9/R-1-b）、`laneD`（R-3-wiring/R-5/R-12）、`laneE`（BLOCK-2/R-4-b桥腿）、`laneF`（R-4-b adapter）、`laneG`（R-4-b 遗留/真核冷路径） |
| 契约正本（读） | `public/schema/prokaryon/event_envelope.schema.json` = **1.1.0**；`public/schema/prokaryon/sse_error_frame.schema.json` = **1.0.0 / 6 字段 / 13 码闭集** |
| 独立登记旁证 | `f/_recon/residual_inventory.md` §四：明确 laneA/laneB 属面-B、机制级 PASS、待独立复核、不宣称产品全绿 |

---

## 2. 22 核心点：「声明 vs 证据 vs 真伪」

> 说明：**“声明”= face 锚点（§三 + v25）所称**；“点级原话”= 该点 verdict/p4 原文；“真伪”为本次只读复核结论。
> 统一真伪口径：`真` = 证据链可复算且实跑过；`部分` = 判据达成但覆盖有缺口；`假` = 无证据或与证据冲突（本次未发现“假”）。

| # | 点 | face 声明 | 点级 verdict 原话 | 真证据（落点） | 真伪 | 缺口 |
|---|---|---|---|---|---|---|
| 1 | E1 | 已闭合 | “S1/S2/S3/S10/S14/S15 已闭合；**E1 整体未闭合**（S4–S9 归 E2）” | `e/e1/.../verdict.md`；public `event_envelope` 1.1.0、`sse_error_frame` 1.0.0 实存 | **真（契约面）+ 合成** | 无 E1 终态 verdict；E1 点级自述未闭合，靠 E2 补齐 S4–S9 |
| 2 | A1 | 已闭合 | 点级 `未闭合`；机制 4/4 PASS；live `BLOCKED(kernel_window)` | `a/a1/.../p4/verdict.md`；`livebackfill/l1` live 四项 PASS | **真** | 10048 为注入吸收（非自然产生） |
| 3 | A2 | 已闭合 | 点级 `未闭合`；五判据机制 PASS；live `BLOCKED` | `a/a2/.../p4/verdict.md`；`l1` live 200/14-14/503=0/exactly-once | **真** | e2e `/state` p95 2007.95ms 单列（非 prereg 口径） |
| 4 | A3 | 已闭合 | “不构成 A3 闭合”；映射 5/5 机制 PASS；live `BLOCKED` | `a/a3/.../p4/verdict.md`；D5 live 真 A3 帧→EAS | **真（live 等效）** | 无独立 A3 live（由 D5 覆盖） |
| 5 | A4 | 已闭合 | `PASS（待独立复核）`；m1–m6 含 live PASS | `a/a4/.../verdict.md`（核 23448+桥 8788） | **真** | — |
| 6 | A5 | 已闭合 | 点级 `未闭合`；live L2 **FAIL（真实缺陷：router 自死锁）**；A5-FIX 后 live S=10/20/50/100 N/N | `a/a5/.../p4/verdict.md`；`a/a5fix/.../SUMMARY.md` | **真（缺陷已修）** | 冷启动分支用确定性装置（poller 首轮延后），非主窗自然触发 |
| 7 | A6 | 已闭合 | `已闭合·机制级（待独立复核）`；全栈 live 曾 `BLOCKED`；R-13 全栈 **PASS** | `a/a6/.../p4/verdict.md`；`a/a6full/.../verdict.json`（真 3 shard+外部 gateway，`raw_error_frame`、schema_valid=true） | **真** | error 帧时延 ~4.6s（默认 10s）；仅断连+分片下线两路 |
| 8 | B1 | 已闭合 | 点级 `未闭合`；机制全 PASS；live `BLOCKED` | `b/b1/.../p4/verdict.md`；`l5` live 四阀 PASS（TX_STOP_TIMEOUT/TX_UNAVAILABLE/interrupted） | **真** | 四阀用 provider 侧 stall 注入（非自然） |
| 9 | B3 | 已闭合 | **`已闭合`（机制级；待独立复核）**；人类裁决 A | `b/b3/VERDICT.md`；`b/b3/...181410Z`；`l5` live 四项 PASS | **真** | 判定 owner=leader，待独立复核（后由人类签收覆盖） |
| 10 | B8 | 已闭合 | 点级 `未闭合（机制级+live 达标；待独立复核）` | `b/b8/.../p4/verdict.md`（m6 live 真模型） | **真** | token 成本上升未量化（V5=A 已接受） |
| 11 | B9 | 已闭合 | 点级 `未闭合`；机制 PASS；live `BLOCKED` | `b/b9/.../p4/verdict.md`；`l4` live m1–m4 PASS | **部分** | **`aep/pool.sessions` 第二增长路径未闭合且终表丢失**（见 §5-1） |
| 12 | C1 | 已闭合 | 点级 `未闭合`；机制 PASS；live `BLOCKED` | `c/c1/.../p4/verdict.md`；`l2` live qc=1/373B/1.49ms；R-12 注入后 drift DECIDABLE | **真（带注入）** | drift 真实核不可自然产生（仅故障注入） |
| 13 | C2 | 已闭合 | 点级 `未闭合`；机制 PASS；live `BLOCKED` | `c/c2/.../p4/verdict.md`；`l2` live catch_up 31.94ms/热读/回压 | **真** | — |
| 14 | C3 | 已闭合 | 总判 `BLOCKED`；C3-FIX `已闭合`（机制+live） | `c/c3/.../verdict.md`；`c/c3fix/.../verdict.md`（m7 live 核 23460 `/state 200 run_start_seq=0`） | **真** | m7 live 仅覆盖只读 `/state`；桥 prefer-kernel 全链未全 live |
| 15 | C4b | 已闭合 | 点级 `未闭合`；机制 6/6 PASS；live `BLOCKED` | `c/c4b/.../p4/verdict.md`；`l4` live `[503,200,200,503]`+`Retry-After:1` | **真** | — |
| 16 | C5 | 已闭合 | `待独立复核`；m1–m6 机制；live 61ms | `c/c5/.../verdict.md` | **真** | — |
| 17 | D1 | 已闭合 | 机制 PASS；live s6 `BLOCKED`；L3 live d **FAIL**→D1-FIX PASS | `d/d1/.../verdict.md`；`d/d1fix/.../REPORT.md`；`l3` | **真** | live 为 main-process harness（非 Electron）；legacy 分页 R-2 已修 |
| 18 | D2 | 已闭合 | `待独立复核`；机制 m1–m5；live `BLOCKED` | `d/d2/.../verdict.md`；`l3` D2 live PASS；laneA R-10 | **真** | “事件静默+5s 兜底”口径变更；活跃无事件 ≤0.5 req/s |
| 19 | D3 | 已闭合 | `待独立复核`；机制 PASS；live `BLOCKED` | `d/d3/.../verdict.md`；`l3` D3 live PASS（`/message`=0） | **真** | main-process harness，非 Electron |
| 20 | D4 | 已闭合 | doc-only `PASS`；常量 diff=0 | `d/d4/.../verdict.md`（`STOP_BUSY_MIRROR_MAX_AGE_MS=1200`） | **真（文档）** | 无运行期证据（本项即文档项） |
| 21 | D5 | 已闭合 | `待独立复核`；帧级 5/5；**LIVE PASS（事件流等效）** | `d/d5/.../verdict.md`（真核+真模型→真 A3→真 EAS→store `MAIN_TEXT`） | **部分** | **非 Electron DOM**；FC1 “UI 文本可达”仅到 store，未到渲染树（R-14 移交面-E F1） |
| 22 | E2 | 已闭合 | 点级 `未闭合`；机制 PASS；live `BLOCKED(provider_key_absent)` | `e/e2/.../verdict.md`；`e/e2live/.../verdict.md` + `stats.json`（C′ p50 288.1/p95 582.3；写放大 +7.58%/+4.13%） | **真** | 纯长写放大 >+10%（R-9，按 prereg 工作负载计判据） |

**小计**：真 = 20；部分 = 2（B9、D5）；假 = 0。
**“点级自述已闭合”** = 2（B3、C3-FIX）+ A6（带“待独立复核”）+ E1 的 6 个模块子项；**其余 19 点的原话仍是“未闭合/待独立复核/不构成闭合”**。

---

## 3. 残差 R-1..R-10（+关联项）：「声明 vs 证据 vs 真伪」

> 表中“终表”指 `face-tasks §八 v20/v22/v25` 的残差终态表；“lane”指 `test_reports/f702/residual/lane*` 的原始 verdict。

| 残差 | 声明（终表/v25） | 证据（lane 原始 verdict） | 真伪 | 缺口 / 备注 |
|---|---|---|---|---|
| **R-1** B9 上限语义 | 已收口（per-shard，不引入全局锁） | `laneB`：机制 3/3 PASS；face-spec `INV-B-6`；`test_b9_per_shard_bound.py` 3 passed | **真（机制）** | 只覆盖 `_sessions`；**不覆盖 `aep/pool.sessions`**（§5-1）；lane 原文 `未闭合/待独立复核` |
| **R-2** D1 legacy 镜像 | 已收口（分页 260/2 请求） | `laneA`：260→2 页 260 行；≤200 单发；页上限/503 fail-closed | **真（机制）** | lane 原文“待独立复核”；热扫单发不变 |
| **R-3** `start=` 增量 | 已收口（readmodel+接线） | `laneB`：读模型 21 passed；`laneD`：230 会话 200→80、无重叠/空洞 | **真（机制）** | **真核端到端 live 未跑**（laneD 自述“真核 live 待集成窗口”）；laneB 原文 `未闭合` |
| **R-4** `/state` 时延 | 已收口（p95 543→32.9） | `laneC`：`stop_on_type`；`r4_compare.json` steady p95 542.976→32.897 | **真** | 派生 **R-4-b / R-4-c**（见下） |
| **R-4-b** 冷首调 | 已收口（`427.9→4.7ms / −98.9%`）；v24 更正 | `laneF`（adapter fake 剖面 4.7ms）；`laneG`（真核 1915.8→641.2ms） | **部分/口径更正** | **v20 单行“−98.9%”是 fake-kernel 剖面**；真核残 **≈602ms**（R-4-c），v24 已更正 |
| **R-4-c** 真核首 replay 冷 | 随签（人类接受“默认不做暖核”） | `laneG/RETURN.md`：桥侧残差 5.8ms，核侧首 replay **602.1ms** | **accepted residual** | 未修；非技术绿；需人类裁决才可做暖 replay |
| **R-5** A5 观测脚本 | 已收口（新 10 vs 旧 7） | `laneD`：`r5_obs_diff.json` PASS | **真** | 仅测试装置 |
| **R-6** | —（未定义） | — | **N/A** | v17 表无 R-6；非“已收口” |
| **R-7** c13ShortCircuit | 已收口（测试侧） | `laneA`：5 连跑 13/13、delta=0ms | **真（测试侧）** | 纯测试侧，产品零改动 |
| **R-8** stub→merge | 已收口（RED+GREEN） | `laneB`：`test_r8_*` RED/GREEN；下游假设清单 | **真（机制）** | lane 原文“待独立复核” |
| **R-9** 纯长写放大 | 已收口（按 prereg 工作负载） | `laneC`：p50 195.8ms；prereg +7.58%/+4.72%；**纯长 +71.43%/+31.02%（>+10%）** | **部分（口径）** | 判据只在 prereg 短主导工作负载成立；纯长单列，未达 +10% |
| **R-10** D2 安全扫 | 已收口（静默≤2s+5s 兜底） | `laneA`：1.5s 0 扫 / 2s 静默 1 扫 / 不叠加 | **真（机制）** | 残余：活跃无事件稳态 ≤0.5 req/s；部分投递由 5s 兜底（≤5s） |
| **R-11** | —（未定义） | — | **N/A** | v17 表无 R-11 |
| **R-12** C1 drift | 已收口（UNDECIDABLE→DECIDABLE） | `laneD`：drift 注入；v19 补 adapter fail-closed 后 6/6 | **真（注入）** | 真实核不可自然产生；口径已标“机制级注入” |
| **R-13** A6 全栈 live | 已收口（BLOCKED→PASS） | `a/a6full/.../verdict.json`：真 shard/gateway/桥；`raw_error_frame` 6 字段 schema valid | **真** | 帧时延受读超时约束（~4.6s，默认 10s）；仅两路故障 |
| **R-14** Electron DOM | 移交面-E F1 | 无（明确移交） | **未闭合（本面外）** | 面-B 的“UI 文本可达”只在 store 层等效 |
| **R-15** TX-7 schema 漂移 | 已收口（`1 passed`） | v21/v22：`test_u0_terminal_consumer_contract` 改 required∪optional | **真** | — |
| **BLOCK-1** 账本重复 seq | 已由 owner 修复 | `a6full/verdict.json`：`SubmissionStore` `load_ok=true, count=900` | **真（owner 修复）** | 非面-B 写面 |
| **BLOCK-2** 测试口径 | 已收口（测试侧） | `laneE/RESULT.md`：31/31、red_non_tautological | **真（测试侧）** | — |

**残差小结**：R-1/R-2/R-3/R-4/R-5/R-7/R-8/R-10/R-12/R-13/R-15/BLOCK-2 有可复算证据（多为机制级）；R-4-c/R-9 为 **accepted residual（非技术全绿）**；R-14 明确移交；**R-6/R-11 不存在**；**B9 `aep/pool.sessions` 为「已登记 → 终表丢失」的未闭合项**。

---

## 4. live 缺口（现状）

> 任务书提到“多数 live 曾 `BLOCKED(kernel_window)`”。按 v25 与本次核对，live 已被 L1–L5 + A6full 大量补齐；**仍存在的 live 缺口**如下：

1. **D5 / FC1「新核 UI 文本可达」**：仅到“真核→A3→EAS→store `MAIN_TEXT`”的**事件流等效**，**未在 Electron 渲染树/DOM 观测**。R-14 移交面-E F1。→ 面-B 的 headline 交付物“UI 文本可达”缺最后一跳 UI 证据。
2. **R-3 `start=`**：readmodel + http_api/execution/router 接线均为机制级；**真核端到端 live 未跑**（laneD 自述“待集成窗口”）。
3. **C3-FIX**：live 仅覆盖**只读 `/state`**（m7）；“桥 prefer-kernel 覆盖 BP-4”的全链未在 live 下全量复验。
4. **C1 drift**：仅**故障注入**可判定（真实核 `/state` 恒为 object，不可自然产生）。
5. **B1 安全阀**：四阀用 provider 侧 stall 注入（真实核+真模型，但故障是注入的）。
6. **D1/D2/D3**：live 为 **main-process harness**（vitest main + 真核/桥），**非 Electron/Cherry 全栈**；对主进程点可接受，但不等于 UI 全栈。
7. **R-4-c**：真核冷首调仍 **≈602ms**（accepted，未修）。

> 结论：**“22 点全部具备 live 或 live 等效”成立**；但其中 **D5(DOM)、R-3(真核)、C3(仅 read-only)、C1/B1(注入)** 的“live 质量”是**等效/注入/局部**，不是“自然全栈 UI live”。

---

## 5. 假 PASS / 缺口清单（≤5）

### ① B9 `aep/pool.sessions` 第二增长路径未闭合，且从终表消失（**技术+账本，最高优先级**）

- **登记史**：`face-tasks §八 v6` 与 `v10 §6-②` 明确登记：“`aep/pool.py` 的 `shard.sessions` 仍保留已绑定终态条目（池侧无删除接口）= 第二条增长路径，登记待 aep 协调”。
- **终表**：`v17/v20/v22/v25` 的残差表**完全没有该项**；v22 甚至写“R-1…R-15/BLOCK-2 全部收口”。
- **静态复核（只读）**：
  - `session/execution.py:1988` 终态仅 `self.pool.mark_state(sess.session_id, _TERMINAL)`（**改为 terminal，不删除**）；
  - `aep/pool.py` 仅有 `bind_session` / `migrate_session` 内部 `sessions.pop`（迁移用），**无按会话删除接口**；`_enforce_session_bound_locked`（execution.py:600-644）只 `del self._sessions[sid]`，**不触 pool**。
- **影响**：B9 的“内存有界”只对 `_sessions` 成立；`pool.sessions` 随终态会话单调增长，`/healthz` 的 `pool.snapshot()` 也会持续增长。面级“残差全收口”的表述因此**不成立**。
- **定性**：不是“伪造绿”，而是**已登记残差被漏掉 + 收口口径夸大**。建议：在面-B 残差表恢复该项并标 `未闭合`，或证明 aep 侧已有删除路径（本次静态未见）。

### ② D5 / FC1「新核 UI 文本可达」仅事件流等效，非 Electron DOM

- 面交付物写“新核 UI 文本可达（G20）”；D5 verdict 的真实证据到 **EAS → store `MAIN_TEXT`** 为止（`d/d5/.../verdict.md` §三）。
- 面自身在 v10/v13/v25 均承认“D5 为事件流等效非 Electron DOM”，R-14 移交面-E F1。
- **影响**：面-B 的 headline 交付物在 UI 层缺最后一跳证据；不能据此说“UI 已全绿”。

### ③ R-3 `start=` 真核端到端 live 未跑

- `laneB` 只把语义钉在 readmodel；`laneD` 交付 `http_api→router→execution` 接线，但明确“真核 live 待集成窗口”。
- **影响**：R-3 的“已收口”是**机制级**，不是 live 级。

### ④ R-4-b「已收口」口径被 v24 真核实测推翻（残余 602ms）

- `v20` 单行写“R-4-b 已收口：冷首调 427.9→4.7ms（−98.9%）”，但该值是 **fake-kernel 剖面**（`laneF` 自述“不是 e2e”）。
- `v24` + `laneG` 真核实测：冷首调 1915.8→**641.2ms**，其中 **602.1ms 为核侧首次 replay 冷**（R-4-c），未修、默认不做暖核。
- **影响**：v20 的单行若被单独引用会误读为“真核冷也 4.7ms”；终态 v24/v25 已诚实更正，但**收口表的单行口径不一致**。

### ⑤ 锚点自洽 / 可追溯缺口（非技术，但影响“真闭合”的可审计性）

- **末尾矛盾**：`face-tasks §八` 物理末尾（v25 之后）追加了一段**原误标 v18、改标 v23** 的历史块，正文写：“R-3 = `未闭合` … R-8 = `未闭合` … R-1 = `未闭合` … **不宣称面闭合**”。这与 v25（已闭合）**直接冲突**，且 v23 与上文 GN-004 第三审的 v23 **重号**。
- **重号/重复**：`face-spec §二` 有**两条 `INV-B-6`**；`face-spec §八` 有**两处 v2**；`face-checklist §七` 顺序为 v1→v3→v2。
- **GN-004 无归档件**：三轮 CAUTION（`ses_de9bbcf20…` / `ses_de940556…` / `ses_de7f2dde…`）在 `test_reports/f702` 下**无审查归档文件**，仅在 face-tasks 文本中被引用（`f702/review/` 只有 R15 / waveA1 的 GN-004 档）。独立观察的可复核性依赖外部会话/治理通道。
- **G2 未同步**：`current-note.md` 仍写“F702 执行门已开… 面-B/面-C 可起”“F702 面”列未闭合/悬空；而 `F702-control-surface.md` 已将面-B 标为 `✅ 已收口（人类签收 2026-11-26）`。按 rules-5 §1.4，**未过 G2 不得宣称全局闭合** → 面-B 目前是“面级闭合、全局未同步”。

> 说明：以上第⑤条不是“产品假 PASS”，但它使“面-B 真闭合”在**文档层不可自洽**：读者读到最后一行会看到“不宣称面闭合”。

---

## 6. 面级三值与对 F702 人类活测门的影响

### 6.1 面级三值（严格口径）

| 维度 | 值 | 依据 |
|---|---|---|
| 22 点原子（face-level） | **`已闭合`（人类签收 2026-11-26）** | v25 原文“签收。面B收口…”；control-surface 状态灯 ✅ |
| 22 点原子（点级独立复算） | **`未闭合`（19 点仍自述待独立复核）** | 各点 verdict 原文 |
| 接口 5/5 | **已具备** | `event_envelope` 1.1.0 / `sse_error_frame` 1.0.0 / canonical terminal 14 字段 / readmodel 0.1.1 / `sv-baseline-v1` |
| 残差“全收口” | **`不成立`** | B9 pool 项丢失；R-4-c/R-9/R-14 为 accepted/移交，非技术全绿 |
| 面级总判定 | **`已闭合`（条件：人类接受随签残差；不等于技术全绿）** | —— |

### 6.2 对 F702 进人类活测的门影响

1. **正面**：面-B 闭合**解除 F702 五面之一**；面-D 可消费 canonical terminal / busy；面-E 可接 F1/F2/F4 测量腿（control-surface：面-C 已收口、面-D 复核收尾、面-E `BLOCKED(core_dependency)`）。
2. **不构成 F702 人类活测门已开**：
   - 面-D 仍“复核收尾（D6/D7/D8 实质 PASS，未签收）”；
   - 面-E 仍 `BLOCKED(core_dependency)`；
   - 面-B 自身仍有 **accepted residual**（R-9 纯长、R-4-c 602ms、D5 DOM、B9 pool）；
   - `current-note` **G2 未同步**。
3. **对人的建议**：接受面-B“面级闭合”时，应**一并显式接受**：R-9 纯长口径、R-4-c、R-14（D5 DOM）、资源门偏离、以及**恢复 B9 pool 未闭合项**；否则“残差全收口”会被后续面当作既成事实。

---

## 7. 附录：本次发现的锚点完整性问题（供主线程修锚点）

| # | 位置 | 问题 | 建议 |
|---|---|---|---|
| A1 | `face-tasks.md` 末尾（v25 之后、原误标 v18→v23 块） | 正文“R-1/R-3/R-8 = 未闭合；不宣称面闭合”与 v25 签收冲突；且 v23 重号 | 追加一条“口径指针：本块为 2026-11-26 09:04 laneB 历史快照，现行状态以 v25 为准”；不删原文（append-only） |
| A2 | `face-spec.md §二` | 两条 `INV-B-6`（B9 per-shard 定义重复） | 合并/编号为 INV-B-6 / INV-B-6a |
| A3 | `face-spec.md §八` | 两处 `v2` | 第二处改 `v2a` 或补序号 |
| A4 | `face-checklist.md §七` | v1→v3→v2 顺序 | 保持 append 但加“按时间读取”指针 |
| A5 | `face-tasks §三/§四` | §三写“见 §八 v24”，§四写“见 §八 v25” | 统一为 v25（人类签收件） |
| A6 | `f702/review/` | 三轮面-B GN-004 无归档件 | 将三轮 GN-004 快照（或治理查询结果）落 `test_reports/f702/review/` |
| A7 | `current-note.md` | 未记录面-B 已闭合 | 主线程 G2 更新七字段（子代理不写） |
| A8 | `face-checklist §一` | 判据→证据主落点写 `a/** d/d5/**` 等，但 live 证据实际在 `livebackfill/**` | 补一行“live 腿证据 = `test_reports/f702/livebackfill/l1..l5` + `a/a6full`” |

---

## 8. 审计结论一句话

**面-B 的证据链总体真实、live 回填真实修复了 3 个缺陷；面级“已闭合（人类签收）”成立，但“22 点原子全闭合 + 残差全收口”是口径夸大：19 点仍为“机制级/live 等效、待独立复核”，B9 的 `aep/pool.sessions` 增长路径未闭合且从终表消失，D5 的 UI 文本可达仅到 store、R-3 真核 live 未跑、R-4-b 真核残 602ms——这些应作为随签残差显式保留，而不是“技术全绿”。F702 人类活测门仍受面-D/面-E/G2 制约。**

---

> 本文件为唯一产出：`test_reports/f702/f/_recon/audit_B_core.md`。未改任何 `residual/**`、未跑测试/端口、未起进程。
