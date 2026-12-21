# F37 架构修复程度 + W1-β R9 可推进性 · 只读取证审计（architecture_r9）

> 审计日期：2026-10-31。性质：只读取证；未改产品代码 / `public/` / `.anchors/` / 共享核 / 桥；未启动 dev；未跑 live。
> 本文只回答“现在有什么证据、能不能推进”，不替代 GN-004 / 人类裁决。
> 结论规则：无证据一律写“无证据 / 未执行”，不推断为通过；`SI` = 私有面（28770/24096），不替代共享 8770 单窗口验收。

---

## 〇、结论摘要（≤15 行）

1. **F37-HSG 架构（设计对齐） = 已闭合**：讨论收敛 + GN-004 r4 = CAUTION-PASS（P0=0）+ H1 四项人类已裁/已批准；但**四锚终态 = 未闭合**，F37 = **未最终闭合**。
2. **机器闭环 = W1~W5 机器闭环成立**（W1/W2/W3/W4 均 CAUTION-PASS P0=0/P1=0；W5 机器闭环 + T3 接受，警示放行）；**W6 仅 P0 产品 dev 验证通过，W6 未闭合**。
3. **W 状态**：W1 已闭合 / W2 已闭合 / W3 已闭合 / W4 已闭合 / W5 机器闭环（未最终闭合）/ W6 P0 通过（未闭合，待人类观感与签收）。
4. **F37 未闭合面**：W6 终态、C-HSG-6/10/12/16、CH-HSG-1/2、H2 最终签收、legacy 86 封存、`.anchors` 归档、F37 最终闭合。
5. **B7 稳定门五判据：共享面 0/5 可判“同时通过”**。①单趟<2s、②第二趟 append=0 有 SI 绿（175ms / 44ms·append=0），共享 8770 仅文字叙述、**无证据文件**；③真实回合 CPU 峰值<30% + 5min 回落 = **未通过/未执行**（唯一真实回合为旧构建，峰值 43.7%>30% 且 110s 超时）；④0 客户端 CPU<1% = SI 绿、共享未验证（历史 99.9% 反例）；⑤healthz 200 = 通过，但 RC-2 假就绪未修。
6. **R9 L2-LIVE 直接阻断 = 共享桥 CPU 自旋（PID 32028，0 客户端仍 96.9→103→99.9%）+ B7 门第③项未满足**；L2_LIVE 已据此中止，V2a/V2b/V3/V4 未执行。
7. **归因边界**：该风暴证据为 2026-10-28、W7 修复前；**修复后共享面未复测**，故“风暴仍在”与“风暴已消除”都无证据，当前只能判“未验证”。
8. **R9-1~R9-5**：R9-1 非 live 部分、R9-2 纯视图、R9-4 代码/通道 A 可先推进；R9-3、R9-5、以及 R9-1/2/4 的 live 闭合必须等 L2-LIVE。
9. **W1-β R9 现在能否推进：`partial`**。可推进 = R9 非 live 子项；不可推进 = L2-LIVE 及任何 R9 闭合声明。
10. **绝不能宣称**：F37/B7/R9 已闭合、C-f37-9 通过、真实回合 CPU<30% 通过、5min 回落通过、共享 0 客户端 CPU<1% 通过、共享桥已修复、W7-03 共享单窗口通过、W6 已签收、legacy 已封存、CH-HSG-1/2 已落 public、RC-1/2/3/4 已修复、typecheck:web 全绿。
11. **最小解阻顺序**：先桥归属方按单 PID 收敛 CPU 自旋 → f37 W7 在当前构建跑共享 8770 单窗口（五判据全带证据）→ GN-004 + 人类签 B7 → R9 才恢复 L2-LIVE（offset14，分批 ≤5min）→ R9-5 双通道 + GN-004 + 人类。
12. 当前最缺的不是“再设计”，而是**当前构建的真实回合证据**与**共享面 CPU 收敛证据**；其余均为这两项的下游。

---

## 一、F37（Homura-s-gun）架构已闭合 / 机器闭环 / 未闭合；W1~W6 逐项

### 1.1 三值定义与结论

| 结论 | 证据文件:行 | 数值 / 原文 | 判定 | 阻断 / 边界 |
|---|---|---|---|---|
| 架构（设计对齐） | `.trae/specs/f37-homura-s-gun/spec.md:21`；`checklist.md:174` | “设计对齐 = 已闭合（讨论收敛；GN-004 r4 警示放行，P0=0）”；“设计对齐 已闭合（讨论收敛）” | **已闭合（设计对齐级）** | 不等于四锚终态 / F37 闭合 |
| 四锚终态 | `f37-homura-s-gun/checklist.md:173` | “四锚 未闭合（待 GN-004 + 人类）” | **未闭合** | H2 最终签收未做 |
| 机器闭环 | `f37-homura-s-gun/tasks.md:303,382,452,498,525-526`；`hsg/gl0/G-HSG-W5_r2.md:8-11` | W1~W4 均 CAUTION-PASS P0=0/P1=0；W5 机器闭环 + T3 r3 接受（警示放行） | **机器闭环成立（W1~W5）** | W5 未最终闭合；W6 不在内 |
| W6 产品面 | `f37-homura-s-gun/tasks.md:550`；`hsg/gl0/W6_SUMMARY.md:3-4,30-37` | “W6 P0 产品 dev 验证通过（archive 86 可见）…W6 未闭合；待人类观感/签收” | **P0 通过，W6 未闭合** | 人类观感/签收；未跑产品 live |
| F37 终态 | `f37-homura-s-gun/spec.md:3`；`tasks.md:550`；`checklist.md:41-43` | “F37 未最终闭合” | **未闭合** | 下列未闭合面 |

### 1.2 W1~W6 逐项

| 波次 | 证据文件:行 | 证据 / 数值 | 判定 |
|---|---|---|---|
| W1 | `f37-homura-s-gun/tasks.md:303`；`checklist.md:32-33` | H-00/H-01/H-04/H-05；G-HSG-W1 同会话复审 P0=0、P1=0；legacy 62/12/12=86 | **已闭合（CAUTION-PASS）** |
| W2 | `tasks.md:382-386`；`checklist.md:34-35` | P2-1~P2-3 清零 + H-02（L-01~L-08/批量/必终止）+ H-06（L2/L3 永不 SUPPORTED）；P0=0、P1=0 | **已闭合（CAUTION-PASS）** |
| W3 | `tasks.md:452-453`；`checklist.md:36,38` | H-03a 11/11；H-03b 三族 9/9/9 + 82/0；H-07 fold==replay 60/60；P0=0、P1=0 | **已闭合（CAUTION-PASS）** |
| W4 | `tasks.md:495-499`；`checklist.md:39-40` | H-08 131/131；H-09 119/119；2520 组合 0 例外；r4 P0=0、P1=0 | **已闭合（CAUTION-PASS）** |
| W5 | `tasks.md:525-526`；`gl0/G-HSG-W5_r2.md:8-11` | H-10 56/56；H-11 A 67/67 + 2 declared-only / B 22/22；T3 r3 接受（警示放行，P2=7） | **机器闭环；未最终闭合** |
| W6 | `tasks.md:544-550`；`gl0/W6_SUMMARY.md:3-4,30-37` | archive 86（86 gems / 1 cluster / 87 nodes）；五视图 87/88/173/87/88；P0 成立 | **P0 通过；W6 未闭合** |

### 1.3 F37 未闭合面（逐项证据）

| 未闭合项 | 证据文件:行 | 状态 |
|---|---|---|
| C-HSG-6 legacy 分类人类复核 | `f37-homura-s-gun/checklist.md:37` | 未闭合（分类守恒已完成，人类复核未做） |
| C-HSG-10 产品面观感 | `checklist.md:41` | 未闭合（W6/H-13 机器面完成，待人类观感） |
| C-HSG-12 真实迁移 / 封存 / 签收 | `checklist.md:43`；`gl0/W5_SUMMARY.md:55-57` | 未闭合（dry-run 可恢复；seal 未 apply） |
| C-HSG-16 live 四边界 | `checklist.md:47` | 未闭合（live 未执行，本地 harness 不算） |
| CH-HSG-1/2（`checkpoint_ref` / `anchor/v1` 落 public） | `checklist.md:49`；`tasks.md:525` | 未启动 / 未批准；940/995 未治愈 |
| H2 最终签收 | `gl0/GN004_REVIEW_RECORDS.md:15-16,22`；`f37-homura-s-gun/spec.md:21` | 未做 |
| legacy 86 封存 / `.anchors` 归档 | `tasks.md:306-307`；`H-05` 产物 | 未执行（需人类窗口） |
| W6 人类签收 / 产品 live | `tasks.md:550`；`gl0/W6_SUMMARY.md:34` | 未做 |

---

## 二、B7 稳定门五判据逐项（证据 + 数值 + 时间 + 判定）

> 判据原文：`f37-b7-reconcile-overhaul/spec.md:139`（W7 live）/ `:169`（R9 恢复门）；**五项同时满足才允许 R9 恢复 L2-LIVE**。`SI` 证据不能替代共享 8770 单窗口（`spec.md:168`；`w7/si/README.md:4`）。

| # | 判据 | 证据文件:行 | 数值 / 时间 | 判定 | 阻断 / 缺口 |
|---|---|---|---|---|---|
| ① | 单趟 <2s | `w7/si/evidence/si_summary.json:24`（trip1 **175ms**，2026-10-29 10:57）；`w7/si/README.md:24`；`w6/perf/evidence/perf_real.json` worker 单趟 **0.2743s**（2026-10-29 09:17） | SI 175ms / 274.3ms，均 <2s | **SI 通过** | 共享 8770 单窗口：`f37-b7-reconcile-overhaul/checklist.md:374` / `tasks.md:247` 仅文字“tick1 347ms”，**无证据 JSON** → 共享判定 = **无证据** |
| ② | 第二趟 append=0 | `w7/si/evidence/si_summary.json:27-29`（trip2 **44ms / emitted 0 / ledger delta 0**，2026-10-29 10:57）；`w7/si/README.md:27`；`w6/live_once/evidence/stability.json`（mtime-only keys 12→12，2026-10-29 09:06） | SI trip2 append=0；mtime-only append=0 | **SI 通过** | 共享 tick2 126ms/0 仅文字（`tasks.md:247`），**无证据文件**；旧真实回合 trips 3→3 是“无 trip”，不能当 append=0（`w7/shared/bounded_real_turn.json:54-55`） |
| ③ | 一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落 | `w7/shared/bounded_real_turn.json:2-15,54-58`（startedAt 2026-10-29T11:39:18Z；**stepEnded=false / timedOut=true / events=4**；bridge **max 43.7% / avg 0.57%**，n=436；trips 3→3；**elapsed 110.0s**） | 峰值 **43.7% > 30%**；110s 超时；**无 5min 回落采样** | **未通过 / 当前构建未执行** | 该回合跑在旧构建（`f37-b7-reconcile-overhaul/tasks.md:277`：pid 4572 / 修复源码 22:27–22:46）；修复后真实回合未跑（`w7/fix/integration_green.json:8` `real_turn_run=false`；`w7/si/README.md:69`） |
| ④ | 0 客户端 CPU <1% | `w7/si/evidence/si_summary.json:46-50`（worker **0.586%** / bridge **0.391%**，8s 长窗，0 SSE，2026-10-29 10:57）；`si_perf.json:25-33` | SI 均 <1% | **SI 通过** | 共享 8770：**修复后无证据**；历史反例 `f27/r9/live/L2_LIVE.md:72-78` 0 客户端 **96.9→103→99.9%**（2026-10-28，修复前） |
| ⑤ | healthz 200 | `w7/si/evidence/si_summary.json:40-45`（**40/40 = 200**，p50 25.204ms / p99 **27.328ms**，2026-10-29 10:57）；`L2_LIVE.md:69-79` 共享 healthz 风暴期间仍 200 | SI 40/40；共享历史 200 | **通过（200 字面）** | 200 不等于健康：RC-2 假就绪未修（`f37-b7-reconcile-overhaul/tasks.md:280`；`w7/diag/LC_b7.md:200-202`），healthz 无 tick/trip/watermark 进度判据 |

**五判据合计判定：共享面 0/5 可判“五项同时通过”。** ①/②/④/⑤仅有 SI 或历史共享证据，③明确未通过/当前构建未执行；按 `spec.md:169` 的 AND 语义，**B7 稳定门未通过，R9 L2-LIVE 不得恢复**。

---

## 三、R9 L2-LIVE 的直接阻断是什么

| 结论 | 证据文件:行 | 数值 / 原文 | 判定 | 阻断 |
|---|---|---|---|---|
| 直接观测阻断 = 共享桥 CPU 自旋 | `f27/r9/live/L2_LIVE.md:22` | “随后共享桥 PID 32028 CPU 持续 ~100%（healthz 仍 200…），停 dev-14 后 CPU 仍 ~99%、连接归 0 ⇒ 立即停 dev-14” | **直接原因 = 基础设施 CPU 自旋** | 非产品代码缺陷；桥归属方处置 |
| 采样序列 | `L2_LIVE.md:69-79` | baseline 0.0% → V1 后 **96.9%** → 复核 **100.0%** → pre_stop **103.0%** → post_stop **99.9%** → +30s **99.9%** → 5min final **99.9%** | **0 客户端仍 ~100%** | 非 dev-14 流量驱动 |
| 桥内部线索 | `L2_LIVE.md:82-88` | PID 32028；0 客户端 counters 仍推进（accepted 424→462、keepalive 1699→1809、sseWriteFrames 702→706）；`bridge.log` **699,468,052 B（≈699MB）**，尾部 checkpoint/U1 对账约 1 行/7s | **风暴在桥内部（疑对账循环，未定性）** | 仅记录，不定性 |
| 直接后果 | `L2_LIVE.md:110-114,124-128` | V2a/V2b/V3/V4 **未执行**；产品判定 **not_evaluated**；任何产品判定不成立 | **live 中止** | 需桥恢复后重取 |
| 规则级阻断 = B7 门 | `f37-b7-reconcile-overhaul/spec.md:169` | “五项同时满足才允许 R9 恢复 L2-LIVE；R9 不并行跑 SI 替代” | **B7 门未满足** | 第③项缺当前构建证据 |
| 不是“其他” | `L2_LIVE.md:135`；`tasks.md:279-286` | 基础设施缺陷（非产品代码）阻断 live；RC-1/2/3/4 是 F37 内生 red，但**不是本次 L2-LIVE 的直接停机原因** | **直接阻断 = 桥 CPU 风暴；规则阻断 = B7 门** | 两者叠加 |

**归因限制（必须写清）**：`L2_LIVE.md` 是 2026-10-28 的记录，早于 f37 W7 修复（源码 mtime 22:27–22:46，`tasks.md:277`）。因此：**“风暴已消除”无证据；“风暴仍在”也无当前证据**；当前只能判 **“修复后共享面未验证”**。

---

## 四、R9-1~R9-5：非 live 可先推进 vs 必须等 L2-LIVE

> 依据：`f37-b7-reconcile-overhaul/spec.md:160` 把 B7 定义为 **R9 L2-LIVE 的前置门**（不是“R9 全线停工”）；`:169` 只约束 L2-LIVE 的恢复；`r9_survey.md:79` “live 冻结前端写面”。

| 子项 | 非 live 可先推进 | 依据 | 必须等 L2-LIVE | 依据 |
|---|---|---|---|---|
| R9-1 预委派事件/状态机 | **可推进（通道 A/状态机/插入点）** | P-3 intent 帧 11/11（`r9_survey.md:97`，`p3/REPORT.md`）；P-4 宿主接线 10/10（`r9_survey.md:116`，`p4/REPORT.md`） | T1/T4/失败消失/插入点的 live 断言 | `f27/tasks.md:477`；`checklist.md:205-211` |
| R9-2 预委派视觉/动画 | **可推进（纯视图；V10.3 基线已冻结）** | `r9_survey.md:49` “R9-2/R9-4 纯 view 可并行”；`r9_survey.md:79` | `[V]` 视觉闸门 + V2b 6 例 live | `f27/tasks.md:478`；`checklist.md:206` |
| R9-3 同 session 跨回合显示 | **不可（live-only）** | 只有 v3_cross_turn live 证据入口（`r9_survey.md:29-33`） | 全部 | `f27/tasks.md:479`；`checklist.md:207` |
| R9-4 治理族终止崩溃 | **可推进（代码/通道 A；实际已推进）** | P0 取消词汇表 109/109（`r9_survey.md:96`）；V1 G1–G8 live 绿（`L2_LIVE.md:48-59`） | V4 gov terminate 的 r9 live 重取 | `L2_LIVE.md:113`；`checklist.md:208`；`f27/tasks.md:480` |
| R9-5 双通道 + GN-004 | **仅可做通道 A 预演 / 材料准备** | 依赖 R9-1~4 + live 证据链 | 双通道 live + GN-004 结论 | `f27/tasks.md:481`；`checklist.md:197,210` |

**注意**：R9-2/R9-4 的“可先推进”仅指**非 live 代码与通道 A**；其**闭合判定仍需 live**，不得以通道 A 代替 live 签收。

---

## 五、明确结论：W1-β 的 R9 现在能否推进？

**结论：`partial`（不是 yes，也不是 no）。**

| 类别 | 子项 | 条件 |
|---|---|---|
| **可推进（非 live）** | R9-1 非 live 残余（ghost 揭示延迟 / slot 不跳位 / usage UI 接线）；R9-2 纯视图与 V10.3 对齐；R9-4 通道 A 回归；R9-5 通道 A 材料准备 | 不写共享 4096/8770；单次 ≤5min；红先证 + 器械自检；不宣称闭合 |
| **不可推进（必须等 L2-LIVE）** | L2-LIVE 本身（V2a/V2b/V3/V4）；R9-3；R9-1/R9-2/R9-4 的 live 闭合；R9-5 双通道 + GN-004；任何 R9 闭合声明 | B7 五判据全过 + GN-004 + 人类签收；共享桥恢复且复测通过；不得用 SI 替代共享面（`spec.md:169`） |
| **硬禁止** | 在 B7 门未过时启动 L2-LIVE；以 SI 证据代共享单窗口；以 V1 单项代 V2/V3/V4；以 W6 P0 代 W6 闭合 | — |

---

## 六、现在绝不能宣称（防假闭合清单）

| 禁止说法 | 反证 / 证据 |
|---|---|
| “F37 / Homura-s-gun 已闭合” | `f37-homura-s-gun/spec.md:3`、`tasks.md:550`：F37 未最终闭合 |
| “四锚已闭合” | `f37-homura-s-gun/checklist.md:173`：四锚未闭合 |
| “B7 已闭合 / C-f37-9 通过” | `f37-b7-reconcile-overhaul/checklist.md:51,315`：C-f37-9 未闭合；真实回合 CPU<30% 未验证 |
| “第二趟 append=0 已在共享 8770 通过” | 共享只有文字（`tasks.md:247`），无证据文件；SI 才是 `si_summary.json:27-29` |
| “真实回合 CPU 峰值<30% 已通过” | `bounded_real_turn.json:11-15`：峰值 **43.7%>30%**；且 `timedOut=true` |
| “5 分钟内回落已通过” | `bounded_real_turn.json` 无回落采样；L2_LIVE 5min 后仍 99.9% |
| “0 客户端 CPU<1% 已在共享面通过” | 仅 SI `0.586/0.391`；共享历史 `99.9%`（`L2_LIVE.md:72-78`） |
| “共享桥风暴已修复 / 桥已健康” | 修复后共享面未测；`L2_LIVE.md` 记录为“未处置”；须桥归属方定性 |
| “W7-03 共享 8770 单窗口验收通过” | `f37-b7-reconcile-overhaul/tasks.md:247`：**未闭合（部分）**；`w7/si/README.md:66`：共享单窗口未执行 |
| “W6 已闭合 / UI 已签收” | `tasks.md:550`；`gl0/W6_SUMMARY.md:3-4,30-37`：W6 未闭合，待人类观感/签收 |
| “legacy 86 已封存 / 迁移完成 / `.anchors` 已归档” | `gl0/W5_SUMMARY.md:55-57`：seal 未 apply；`.anchors` 未写 |
| “CH-HSG-1/2 已落 public / 940/995 已治愈” | `checklist.md:49`；`tasks.md:525`：未启动/未批准；仅只读归因 |
| “C-HSG-16 live 已通过” | `checklist.md:47`：live 未执行；本地 harness 不算 |
| “R9 已闭合 / L2-LIVE 可恢复” | `L2_LIVE.md:173`：“不宣称 R9 / W1-β 闭合” |
| “typecheck:web 全绿” | `f37-homura-s-gun/tasks.md:539`：被他支线 untracked 测试阻断；仅入口组件面通过 |
| “RC-1/RC-2/RC-3/RC-4 已修复” | `f37-b7-reconcile-overhaul/tasks.md:279-282`：四项均“未闭合”；W7 fix 只覆盖 D1–D4/X1/X2/B1/B1.2 |
| “current-note 七字段已全部对齐最新” | 字段 1 头条仍为 2026-10-21 W1 主线；字段 6 仍为 2026-10-23 V10.3；f37 增量只在子条目（`current-note.md:98-100,106,134`） |

---

## 七、最小解阻路径（按依赖排序，含 owner 与通过判据）

| 顺序 | 动作 | 谁做 | 通过判据（可机判） | 证据落点 / 依据 |
|---|---|---|---|---|
| 0（可并行，不阻塞） | R9 非 live 叶：R9-1 ghost/slot 残余、R9-2 视图、R9-4 通道 A 回归 | W1-β lead（f27） | 通道 A 全绿 + 红先证两跑 + 器械自检；单次 ≤5min；不写共享 4096/8770 | `r9_survey.md:97,116`；`f27/tasks.md:477-481` |
| 1 | 共享桥 CPU 自旋收敛：**只按单 PID / standalone 受控处置**，不得杀 baseline、不得按进程名清场；跨线先通告 | 桥归属方 / C-CLOSE（**不是 R9，不是 f37**） | healthz 200；0 客户端 8s 长窗 CPU <1%；CLOSE_WAIT 不堆积；`bridgeCounters` 不自旋；保留 `bridge_*.json` | `L2_LIVE.md:22,69-88,160`；AGENTS §4.15 |
| 2 | B7 当前构建共享 8770 单窗口：manual tick ×2 + 一次受控 eureka 回合（≤120s） | f37 W7 owner（B7） | ①tick1 <2s；②tick2 append=0；③真实回合 CPU 峰值<30% 且 5min 内回落；④0 客户端 CPU<1%；⑤healthz 200；每项留 JSON + 红先证/自检；**须附 RC-1/2/3/4 处置结论（修复或人类显式接受）** | `f37-b7-reconcile-overhaul/spec.md:139,169`；`tasks.md:279-286`；`w7/si/README.md:69` |
| 3 | B7 收口：GN-004 T3 + 人类签收 C-f37-9 | GN-004（独立）+ 人类 | P0=0；checklist `C-f37-9` 由“未闭合”更新为签收态；五判据证据可复算 | `f37-b7-reconcile-overhaul/checklist.md:51,315` |
| 4 | R9 恢复 L2-LIVE：offset14（vite 5187 / CDP 9347 / API 23347） | W1-β lead | prelive identity 稳定 + hmr=false；V1 G1–G8；V2a `generating` 成立；V2b 6 例；V3 cross-turn；V4 e2/e4/f34_t2/gov_terminate/f34_t3；逐案红先证 + 自检；分批 ≤5min | `L2_LIVE.md:30-59,106-114`；`f27/tasks.md:477-481` |
| 5 | R9-5 双通道 + GN-004 + 人类 | W1-β lead + GN-004 + 人类 | R9-1~4 全绿；双通道全绿；GN-004 P0=0；人类签收 | `f27/tasks.md:481` |
| 旁路（不阻塞 R9，但阻塞 F37 终态） | W6 人类观感/签收；CH-HSG-1/2 走 s0601 + Geass + 人类；legacy 86 封存（人类窗口） | 人类 / Geass / Homura | W6 签收；public 契约双通过/双拒绝；封存可恢复且账本不变 | `checklist.md:41-49`；`gl0/W5_SUMMARY.md:55-57` |

**关键路径只有 1→2→3→4**；第 0 步可并行但不改变门。没有第 2 步的当前构建证据，第 3 步不能启动；没有第 3 步，第 4 步不能启动。

---

## 八、剩余风险（按阻断力排序）

1. **当前构建无共享真实回合证据**：唯一真实回合（`bounded_real_turn.json`）在旧构建上超时且峰值 43.7%；因此 B7 门第③项既不能判绿也不能据旧证判产品红，只能判“未验证”。（`tasks.md:277`；`w7/fix/integration_green.json:8`）
2. **桥 CPU 风暴根因未定性**：699MB `bridge.log` + 0 客户端 counters 推进 + checkpoint/U1 对账行；`L2_LIVE.md:85-88` 明确“仅记录，不定性”。若第 1 步只重启不定性，风暴可能复发。
3. **F37 内生 RC-1/2/3/4 仍未修**：`tasks.md:279-282`。RC-2 假就绪会让 healthz 200 产生“假绿”；RC-3 的 tick 丢失 + watermark 回退会让“第二趟 append=0”与“5min 回落”在语义上不可信；RC-1 的 stall 只重连不 kick 会让真实回合仍无 trip；RC-4 的锁/exit 4 仍是装置触发风险。
4. **证据/锚点漂移**：`current-note.md:16,100` 记“W7-03 共享手动 tick 绿”，但 `f37-b7-reconcile-overhaul/tasks.md:247` 记“未闭合（部分）”；`gl0/GN004_REVIEW_RECORDS.md:15-16` 仍写 T3 r2 待复审，而 `tasks.md` / `W5_SUMMARY` 写 r3 已接受；`W6_SUMMARY` 写 H-13a 30 tests，任务台账曾写 36 tests。若按 current-note 推进，会把“部分”误当“通过”。
5. **W6 已知红项未清**：`w6/LEDGER.md:86-88`：A-L5-02（位翻转后 `integrity=ok`，证据静默丢失）、A-L0-04（pyi 缺 `replay_fold/watermark`，CH-1 未提交）；A-L4-03/A-L8-03 未执行。
6. **共享面协同与资源风险**：共享 8770 单窗口需要跨线通告 + 单 PID 处置；若误按进程名清场会连带他路（AGENTS §4.15）；5min 上限与真实回合 110–120s + 5min 回落观察会贴线，需拆分/预算。
7. **装置风险**：`bounded_real_turn.py` / `b7_gate_turn.py` 的 110–114s deadline 贴 120s 外壳（`tasks.md:278` / `LC_b7.md:240`），且判据仍偏 `step.ended`；应改为 B7 trip/watermark 判据（`current-note.md:20`）。
8. **SI 不可替代共享面**：`si_summary.json:6-9,94` 明确 `si_only=true`、`shared_8770_closed=false`、`not_a_substitute_for_human_signoff=true`；内核是 24096 stub，不是 4096，也不是真实模型回合（`w7/si/README.md:69`）。
9. **current-note 七字段未整体刷新**：字段 1 头条仍是 2026-10-21 W1；字段 6 仍是 2026-10-23 V10.3；若接续者只读头条会漏掉 f37/2026-10-30 现状（`current-note.md:98,134`）。

---

## 九、审计边界声明

- 本审计只读：未改产品代码、`public/`、`.anchors/`、共享核/桥；未启动 dev；未跑 live；未提交 git。
- 本审计不替代 GN-004 独立审查与人类裁决；不宣称 F37 / B7 / R9 任何闭合。
- 所有“通过”均为**证据范围内**的判定：`SI` 通过 ≠ 共享面通过；通道 A 通过 ≠ live 通过；W6 P0 通过 ≠ W6 闭合。
