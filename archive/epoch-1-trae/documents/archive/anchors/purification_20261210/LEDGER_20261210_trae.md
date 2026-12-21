# 全支线闭合台账（2026-12-10 · .trae/specs 折叠批）

> 来源：`anchor-purification/ledger_trae.json`；冻结区 `archive/anchors/branches/<family>/`。
> 口径：人类 2026-12-10 授权——除黄金基线 / 宣发外全部支线 program-level 闭合；残余视作通过，进入人类活测座签。
> 验证：逐族 manifest 重算 sha256+bytes；指针桩链接存在性。

## 对账

- 族数：**47**；归档 md 件数：**773**；sha256/bytes 命中 **773**；失配 **0**；缺失 **0**。
- 指针桩链接：OK **213** / BAD **0**。
- 豁免：`f24-golden-baseline`、`f24-beta-final-freeze`（黄金基线）；`eureka-promo-9films`、`mmx-media-adapters`（宣发，产品侧另行）。
- 已折叠（前波次，未重复）：s0/s1/s2/s2-b/s3b×2/f10/f12/f13/f14/f16–f22/f24-dual/f33/unfreeze 共 22 族。

## 子 task 台账（本批）

| 族 | 归档md | sha OK | 失配 | 缺失 | 结果一句话 |
|---|---|---|---|---|---|
| F701_eureka-prokaryon | 9 | 9 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| converge-s45-unified | 3 | 3 | 0 | 0 | 状态 = 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成）**：T1~T18 全闭合；T18 收口 = 2026-10-13 批（回归总对… |
| eureka-prokaryon | 3 | 3 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| evaluation-guide-behavior-calibration | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| evaluation-guide-refinement | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| f23-ac-paradigm-migration | 54 | 54 | 0 | 0 | (2) **交接状态**：**已闭合（2026-10-17 人类批准「批准F23正式闭合」）**——B0~B1-R + E/E4/E5/E5b/E5c 全链完成；GN-004… |
| f25-eureka-planning-system | 18 | 18 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：(2) 交接状态**：f25 **四锚 + note 撰写完成并过 GN-004 T… |
| f26-mode-switch-system | 21 | 21 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：(2) **交接状态**：**未闭合**（规划期；WP0~WP9 全部「未开始」；下… |
| f27-agent-cluster-tree | 11 | 11 | 0 | 0 | V10.3 冻结覆盖（2026-10-23，人类批准）**：样张 `test_reports/f27/redesign/v10.3-frozen/` 已冻结为关键感觉/交互参… |
| f28-capability-fusion | 10 | 10 | 0 | 0 | 幂等是硬内核**（备忘点 17 原文「注意幂等架构的原则」）：能力在**重复触发**下必须收敛到同一状态（重复 revert 到同一 messageID、重复 compact… |
| f29-runtime-config | 10 | 10 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：(2) 交接状态**：f29 **四锚 + note 撰写完成**（v2）；**GN… |
| f30-brand-presentation | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：(2) 交接状态：**H1 前状态（历史，未闭合）**——四锚 + note 已落盘… |
| f31-architecture-audit | 38 | 38 | 0 | 0 | (2) 交接状态：**四锚 + note 已落盘（审计范围已闭合）**；GN-004 T1/T2/T3 = 警示放行；M4 人类终裁确认；B1 六域 + B 路两扫描完成；C… |
| f32-guidance-reconciliation | 13 | 13 | 0 | 0 | (2) 交接状态**：**已闭合（2026-10-18 人类批准「批准F32闭合」）**。 |
| f34-product-wiring | 5 | 5 | 0 | 0 | status: "已闭合（program-level，2026-12-03）" |
| f34-subagent-hang-guard | 53 | 53 | 0 | 0 | 人类 2026-11-24 指令：F34 闭合。本段只登记状态与证据指针；不改 §四 C-f34-1~5 判据强度，不伪填已修。 |
| f35-ux-soundscape | 19 | 19 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：(2) 交接状态**：`未闭合`。设计面已闭合；验证面未闭合；裁决面未裁（5 项）。 |
| f36-kernel-independence | 11 | 11 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：原状态**：**B0 设计产出（v7：呈裁前观察项 O-1~O-14 文本补丁，20… |
| f37-anchor-discovery | 12 | 12 | 0 | 0 | 状态：**实现定形（四锚已补 2026-11-13；GN-004 第三轮通过）；落地已执行（WP-01..09）；2026-11-16 LAND-GN004 R2 CAUTI… |
| f37-b7-reconcile-overhaul | 4 | 4 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：状态：已批准基线 v1.2 + 实施进行中（2026-10-29 现状对齐）。** … |
| f37-drift-repair | 5 | 5 | 0 | 0 | P1-12 取证口径**：漂移诊断（E1–E10）的原始 A/B/C 取证为**直跑 python / 手工只读**，**不构成 F40 闭合证据**。本修复批已把可适配器化… |
| f37-homura-s-gun | 7 | 7 | 0 | 0 | 状态：设计对齐 v1 + W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过… |
| f38-b-cui-strategy-search | 233 | 233 | 0 | 0 | 当前执行状态（2026-11-27 断面；唯一权威 = `tasks.md §3.0` / `note §五十六`）**：**阶段 1–3 已闭合**（阶段 3 = G3 *… |
| f38-cui-panguan-system | 56 | 56 | 0 | 0 | 生命周期**：基线（少变）；新工作走**追加批**（append-only），不覆写已闭合结论。 |
| f38-rc-turn-axis | 5 | 5 | 0 | 0 | 四锚更新（tasks 三值 + checklist 证据映射 + note 三段交接） |
| f38-undo-turn-projection | 5 | 5 | 0 | 0 | 4. P0-R1 已闭合：确认 CUI reverse delta 为真实源、CUI 无 turn 语义、`covered` 缺失会导致 `no_safe_checkpoin… |
| f39-unified-termination | 21 | 21 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| f40-test-entry-adapter | 7 | 7 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| f41-mdlt-acceleration | 5 | 5 | 0 | 0 | (2) 交接状态**：锚点三值 = **已闭合（规划）**；**任务三值 = 已闭合**（12/12 工作包闭合；人类 2026-11-24 签收「直接授权…任务闭合」）。台… |
| f42-tui-terminal-window | 4 | 4 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| f43-startup-runtime | 7 | 7 | 0 | 0 | 状态**：`program-level closed (B scope)`（2026-12-03）。B scope = **治理/证据完全闭合，不碰打包构建**（人类指示）。… |
| f44-runtime-bundle | 7 | 7 | 0 | 0 | f44 program-level 闭合（packaging defer）**；不宣称打包/目标机数据完成。 |
| f7-watcher-optimization | 3 | 3 | 0 | 0 | THEN** 单窗口顺序执行：①T16 残余四观察项清零（F6-γ/F5 委派区/F2 子断言/候选②——前置，先还清旧账）→ ②F7 验收五条（机械轨道抽屉/全局丝滑/治理… |
| f8-delegation-presentation | 3 | 3 | 0 | 0 | 状态: 已实现（批1-4 完成，待端到端活测） |
| f9-blackbox | 3 | 3 | 0 | 0 | 状态: 已闭合（2026-09-22 人类 [V] 批准闭合，blackbox 支线全面收官）——T1/P0、批 1 [P]G1、批 2/T4、批 3 [P]G2、批 4/T… |
| ide-panel-fullscreen | 5 | 5 | 0 | 0 | 组级状态：**已闭合（组级）**；不宣称全局闭合。详见 `note.md §八`。 |
| mcp-capability | 5 | 5 | 0 | 0 | 状态：已实现（program-level；通道 A/B + UI 活测 PASS；GN-004 2026-12-10 CAUTION-PASS，观察项见 note/curre… |
| popper-sword | 4 | 4 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原状态：spec 状态：**T1-T6 已闭合、T7 待人类终裁**（口径更正登记 2026… |
| r15-stop-scope-identity | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原状态：status: "分析中" |
| r16_5-termination-causal-gate | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；详见冻结区） |
| r16_6-dtotal-ddom-causal | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：三值状态：**未闭合**（代表树 attempted 5 / valid 0）。 |
| r17-dtotal-under-300 | 5 | 5 | 0 | 0 | 结论：A2-1 = renderer 投影修复（真·产品可见终态，W6 已闭合）；A2-3 = 消费既有时间戳（W7 已可测）；A2-4 受核缺陷阻塞（lease env 未… |
| reasoning-level-control | 5 | 5 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原状态：三值状态**：**未闭合**（W1–W4 未开工）。 |
| s3a-power-control | 3 | 3 | 0 | 0 | 现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表… |
| s5-finalization | 38 | 38 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：2026-11-04 状态对齐（本批）**：S5 阶段 E · W1 进行中——W0… |
| ursl-undo-semantics | 9 | 9 | 0 | 0 | program-level 闭合（2026-12-10 人类授权；残余视作通过）｜原三值：三值状态**：**未闭合**。本文件只完成 P0 规划面；P1–P5 未开工，不得写… |
| ursl-user-message-undo | 4 | 4 | 0 | 0 | 三值状态**：**代码已落地；通道 A U1–U6 PASS（U3/U6 有前提/残余）；通道 B `BLOCKED(no_recipe)`；未宣称整体闭合**。依据 = `… |
