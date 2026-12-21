# F17 R6 STATUS（clump 治理 A+B 实施 + 双通道验证 + XR2 补测；检查点 / 续接点）

> 更新：2026-10-07 06:50（调优轮追加；首轮定稿 05:35 见下）
> 变更档：`.trae/documents/20261007_模块0_F17R6分帧揭示与提交调度.md`（含调优轮章）
> 设计正本：`.trae/documents/20261006_模块0_F17极端clump复现刺探.md` §4.3/§4.4/§1.1（口径唯一权威）
> 证据：`test_reports/f17_r4/d/r6/**`（含 `r6/tuning/`）+ `test_reports/f17_r5/xr/b65/xr2_retest/**`

## 状态（调优轮后终态）：**未达判据，停止迭代（唯一调优轮已用尽），带数据回执呈人类选向**

---

## 调优轮（R6-T，2026-10-07 05:35~06:50）

### (1) 工程过程

1. **自适应批**（mandate 方向 1）：`burstRevealScheduler` 增消费负载 EMA（pull 间隔 α=0.3）+ 批额 5→2 自适应（SHRINK>16.6ms 即缩 / GROW<8.3ms 连续 2 批回 5；地板 2 / 顶 5）；`deps.adaptive` 反事实注入口。
2. **重构红证两枚**（通道 A 红先证附产）：① 批计数仅在 yieldDue 时自增 ⇒ 永不 yield（r6t_red **5 failed** 红证 → 修为 armed 期无条件累积 → 复绿）；② 首版密度门测**消费节拍**（T1 live 证伪：揭示自身拉慢消费 ⇒ arm/disarm 循环 ⇒ cfpdS 反降 **0.096**）→ 重构为**到达背压门**（源侧 read() 解出耗时 <4ms = 排队；200ms 窗 ≥6 快读起爆）。
3. **通道 A**：8 例套件——GREEN **7 passed/1 skipped**；RED（env `F17_R6_REDFIRST=1`）**1 failed 恰反事实**（adaptive=false 慢消费断言缩批必败）；首轮 G1~G4 全不回退（含 G3 滴流 50ms 零揭示零拉伸）。
4. **通道 B**：修复臂 **5 试 2 有效**（T1/T5；T2/T3/T4 三连「r2 提交被锁」环境 flake——锁定快照定位 = 种子会话未切新会话态）；消融臂 T1 有效跑但**本轮无洪峰**（无判据力，如实标注）；首轮消融承重证据（127 段 cfpd 0.016）仍有效。
5. 静态终验（readGap 重写后重跑）：combo **81/13** · thunk **57/3** · browser **6** · typecheck **双 0 ×2 轮** · lint **0 ×2 轮**。

### (2) 三线对照表（live 修复臂 vs 首轮 vs 基线；洪峰轮）

| 线 | 门控/批 | 洪峰轮段数(w600) | uob→uobS | cfpd→cfpdS | 尾拍 | 达标(≥0.2)? |
|---|---|---|---|---|---|---|
| 基线 4 例（R6 前） | 无 | 65~104 | uob=2 | 0.016~0.031 | — | 否（clump） |
| 首轮 YR6A（runR6G） | 逐段间隔门/批 5 | 53 | 2→8 | 0.038→**0.151** | 841ms | 否 |
| 调优 T1（消费节拍门+自适应） | 密度门(消费侧)/自适应 | 125 | 5→12 | 0.04→**0.096** | 961ms | 否（**门控退化**） |
| **调优 T5（到达背压门+自适应，现行码）** | 背压门/自适应 | 42 | 2→5 | 0.048→**0.119** | 372ms | 否 |

- 改善带（vs 基线 0.016~0.031）：现行码 **3~7×**；未达 0.2。
- 结构性上限分析（三线数据归纳）：洪峰以 **~3 个大网络 chunk** 到达；chunk 间源排空 ⇒ 背压门 disarm/重起爆，每次起爆窗消耗 6 快读（不揭示）⇒ 交付节拍式揭示的理论 cfpd 上限 ≈ Σ(每 chunk 段数−6)/批额 ÷ 总段数 ≈ 0.12~0.18——**与实测 0.096~0.151 吻合**。现行架构（交付节拍揭示）在该到达结构下**难以稳定 ≥0.2**。

### (3) 延迟账本（实测）

- T5 现行码洪峰轮尾拍 **372ms**（42 段）；T1 961ms（125 段）；非洪峰轮 773~1049ms（揭示对中速轮亦有介入，uobS 10~13，未损 cfpd）。
- 批内成本主项 = 消费侧处理（适配器→BlockManager→dispatch→React）≈ 100ms/批（raf 120Hz 健康，非 rAF 等待）。

### (4) 终判与三选项数据包（呈人类）

**终判：未达标，停止迭代**（mandate「唯一调优轮」已用尽；无降判据、无口径改动、live 未达标如实呈报）：

| 选项 | 数据/预期 | 风险 |
|---|---|---|
| **A 固定缩批**（SEGMENTS_PER_REVEAL=3，去自适应） | 理论 cfpd 上限 ≈ 1/3−起爆损耗 ≈ **0.25~0.28**（>0.2 但余量薄）；尾拍同比例 ↑（125 段 ≈ 1.6s） | 洪峰更小（<30 段）时起爆损耗占比升 ⇒ 仍可能 <0.2；live 未实证 |
| **B 降判据至 0.15** | 现行码实测带 0.096~0.151；首轮门 0.151 贴线过 | 违背「不降判据」裁决初衷，需人类显式认可「0.15 = 可见性足够」 |
| **C 阶段性收口**（现行码保持默认 ON） | 改善带 3~7× vs 基线；通道 A 全绿；滴流零回归；尾拍 372~1049ms 实测登记 | R6 判据未达登记在案；结构性突破（如 **源 chunk 解析层拆段**——在 SSE parse 层把大 chunk 拆成 ≤K 段再交付，绕过 3-chunk 结构上限）留 R7 |

### (5) 遗留

1. **三选项呈人类选向**（主线程转呈）。
2. 环境：r2 提交被锁 flake 今晚高发（6/11 run；锁定快照 = 种子会话态未切新会话）；建议独立环境轮排查（非 R6 域）。
3. T1 消融臂无洪峰（无判据力）；消融承重以首轮 YR6OFF 为准。
4. flag 泄漏类缺陷（第二例）已由 seq 全清修复；工艺锚点候选待主线程。

---
---

（以下为首轮 STATUS 原文，保真保留）

## 状态：**实施完成；通道 A 全绿；通道 B 部分达成（如实报红：修复臂 cfpdS 0.151 < 0.2、揭示尾拍 841ms > 200ms 预算）**——按「不硬收口」纪律呈报主线程裁决

### (1) 工程过程（按序）

1. Skill `popper-sword-coding` / `s0401` 显式调用；读设计正本 + B65 产物 + 提交链现状 + d/ 器械。
2. **A 实施**：新件 `burstRevealScheduler.ts`（`withBurstReveal` 流包装：密度门起爆 → 每 5 段一批 → 批间 rAF 帧边界 yield〔50ms 兜底赛跑〕→ 批计数/单流揭示上限；非 delta 帧保序透传）；`featureFlag.burstReveal`（默认 ON，localStorage off 消融）；messageThunk 双路径接线（path1 最内层 + path2 channel fullStream）。
3. **B 实施**：`commitBlockUpdateToStore` 由 cancel+reschedule 改**帧对齐合并**（`pendingBlockUpdates` latest-wins；已排程 rAF 不取消不重排）——单任务内 N/5 次强制提交不再相互抵消；`cancelThrottledBlockUpdate`/LRU dispose 清理载荷表。
4. **F2 处置**：保留并因 A 实际生效（A 的批预算 5 = F2_FORCE_COMMIT_DELTAS 5 对齐——每批恰触发一次强制提交；消融四象限可用：`burstReveal`×`deltaForceCommit`）。
5. **通道 A（CF2 单测）**：先写先跑——首跑 1 failed（G4 载荷形状断言错，修为形状无关）→ 全绿；**门控两轮迭代**（逐段 4ms 间隔门 → live 二轮实证被适配器处理耗时清零 ⇒ **滑窗密度门** 200ms/ARM=6〔30/s 阈，介于慢轮 22/s 与洪峰 110~280/s 之间〕；G3 滴流口径校准 50ms=20/s 对齐基线慢轮）。
6. **通道 B（live）**：YR6OFF 消融臂 1 run（r2 塌缩复现：127 段/uob=2/cfpd=0.016 ✓承重）+ YR6A 修复臂 **5 次尝试**（① flag 泄漏〔YR6OFF 置 off 残留 localStorage——seq 补 burstReveal=clear 修复〕② r2 锁 ③ 冷核 502 ④ r2 锁 ⑤ 有效跑：r3 洪峰轮 53 段 uob 2→8 / cfpdS 0.151 / 尾拍 841ms）。
7. **XR2 补测**：1 枪——短断窗形态命中（kill+1.2s/down 4.7s）但终态跨重生丢失（D_div）+ 核记录空文本 ⇒ 仍非 P1 目标形态（P1 触发面 = 终态帧**到达**；终态丢失归 tick/哨兵域）。维持「当前不可判定（环境）」。
8. 回归：R5 组合+R4 F2 套件 79/12 · thunk 目录 55/2 · 浏览器 12 · typecheck 双 0 · lint 0。

### (2) 交接状态

- **A+B = 已实施，通道 A 全绿**；**通道 B = 部分达成，如实报红**（判据 0.2 未达、延迟账本超预算）——是否收口/调参（批预算 5→3、或按负载自适应）留主线程裁决。
- 器械：d/ 序列补 `burstReveal` 消融 tag + **跨 run localStorage 清除**（flag 泄漏类缺陷第二例——B6 XR1OFF→XR2 connectionReveal 同型）；`d_d_run_arm` MODULE_SELFCHECK 增 burstReveal 在场/旗标实证（正是它抓到了 flag 泄漏）；分析器增 `commit_fpd600`（H4 新指标，±50ms 窗）+ `commit_fpd600_stretched`（+1050ms 揭示态口径）+ `reveal_tail_ms`（延迟账本）；`r6_compare_baseline.py` 对照表。
- d/ 桥补 `EUREKA_SUBMISSION_LEDGER_PATH` 账本隔离（同 r5 批——共享账本污染仍在线）。

### (3) 最终结果（判据表）

| 项 | 结果 | 证据（r6/） |
|---|---|---|
| CF2 单测（5 例） | **5/5 绿**（G1-RED 塌缩捉到〔消融臂 <10〕/ G1-GREEN ≥ceil(N/5)=10 / G2 批界≤5+密度门起爆 / G3 滴流〔50ms=20/s〕零揭示零拉伸 / G4 合并 latest-wins） | r6_cf2_final / r6_cf2_density2 |
| R5+R4 回归组合（7 文件） | **79 passed / 12 skipped** | r6_reg_r5r4 |
| thunk 目录（10 文件） | **55 passed / 2 skipped** | r6_reg_thunk |
| 浏览器受面 | **12 passed** | r6_reg_browser |
| typecheck node/web + lint | **双 0 / 0** | r6_typecheck_* / r6_lint.log |
| **通道 B 消融臂**（YR6OFF） | **塌缩复现**：r2 洪峰 127 段 / uob=2 / **cfpd=0.016**（H2 在场；flag=off 实证） | r6/run_YR6OFF.json |
| **通道 B 修复臂**（YR6A 有效跑） | **部分改善未达标**：r3 洪峰 53 段 / uob 2→**8** / cfpd 0.038→**cfpdS 0.151**（<0.2 ✗）/ **尾拍 841ms**（>200ms 预算 ✗）；raf 健康 120Hz（非节流归因）——真实原因 = 适配器负载下每批成本 ~100ms 超帧预算（8 批×~100ms） | r6/run_YR6A.json |
| 基线对照 | 基线 4 例 clump（cfpd 0.016~0.031）vs 修复臂 0.151 = **3~9 倍改善但未达标** | r6/_r6_compare.json |
| XR2 补测 | 短断窗命中但终态跨重生丢失（D_div + 核空文本）⇒ **非 P1 形态，维持当前不可判定（环境）**；store 级探针正常工作（thinking 771/main_text 0 落档） | xr/b65/xr2_retest/ |

### 延迟账本（实测）

- 单测口径（可控负载）：50 段 → 10 批 × rAF 8.3ms ≈ 83ms（预算内）。
- live 口径（真实适配器负载，runR6G r3）：53 段 → 8 批 × ~100ms ≈ **841ms 尾拍**（超 200ms 预算 4×；raf 健康 120Hz 排除节流）——每批成本主项 = 适配器→BlockManager→dispatch→React 渲染（长内容消息），非 rAF 等待。

### 遗留与后续输入（待主线程裁决）

1. **通道 B 判据未达**：三选项——① 调参（SEGMENTS_PER_REVEAL 5→3 ⇒ 理论 cfpd 上限 0.33；尾拍同比例↑）；② 负载自适应（批内处理耗时 >帧预算时缩批）；③ 接受 0.15 量级改善并降判据（需人类认可）。附：消融臂 0.016 与修复臂 0.151 的 9 倍差 = 机制承重实证。
2. **洪峰轮形态 tonight 漂移**：基线 4 例 clump 全在 r1（非委派）；有效修复臂跑的洪峰落在 r3（委派轮）——r1 非委派洪峰今晚被 flake 吃掉（2 次 r2 锁 + 1 次 flag 泄漏 + 1 次 502）。若择窗重跑命中 r1 形态，数据更可比。
3. **flag 泄漏类缺陷已两例**（connectionRecovery / burstReveal）——建议工艺锚点候选：「seq 级 flag 全清清单化」。
4. XR2 P1 live 形态：仍「当前不可判定（环境）」；单测+变因证据完整（B65）。

### 器械登记（本批新增/修改，全在 test_reports/f17_r4/d/** + f17_r5/**）

- 改：`d_d_seq.py`（YR6/YR6OFF tag + flag 清除 + 账本隔离）、`d_d_run_arm.py`（selfcheck 增 burstReveal、baseline 探针 KeyError 健壮性、账本隔离）、`d_d_analyze_burst.py`（cfpd/cfpdS/tail 指标）。
- 新：`r6_compare_baseline.py`、`r6/`（全部 run/日志/基线归档）。
- 产品：`burstRevealScheduler.ts`（新）+ `messageThunk.ts`（A 接线 + B 合并语义）+ `featureFlags.ts`（burstReveal）+ 测试 `burstReveal.f17r6.test.ts`（新）。
- I7：`i7_checks.log`（r6-pre 03:35 / 自有口回收在案）；作废 run 留档（flag 泄漏 run_YR6A_flagleak.json 等）。
