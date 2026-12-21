# B2-P3 STATUS —— 状态道整理与退役评估（R6-B2 批 · 产品码实施轮）

> 2026-10-07 · subagent `ses_eee5ae215ffe0yH82C59PoqElA`（R5/R6 同会话续接）
> 变更档 = `.trae/documents/20261007_模块0_F17R6B2P3状态道整理与退役.md`（先写后改）；本批产品码已落（flag 门控）
> 状态：**退役决策表完成 + F2/A 退役落地（flag 回退）+ smooth 保留（覆盖测试）+ 长任务面验证 + 回归绿 + sanity 三跑完成**

## 1. 做到哪了（七字段精简）

- **退役决策表（§3）**：F2 = **退役**（默认 OFF，`on` 回退）；A = **退役**（默认 OFF，`on` 回退）；smooth = **保留**（未接管块 + 回退世界职责，覆盖测试 M6/M7）。
- 落地：`featureFlags.ts` 两旗标默认语义翻转（复用既有名字；`='on'` 显式回退、`='off'` 显式关闭、setter 覆盖优先）；依赖测试脱默认补丁（2 文件 6 处，断言不动——Guardrail ⑥ 备案）。
- 长任务面：unit 边界量化（A on ≤12/task vs A off 无界 60/task，注入突变红对照）+ live 三跑消融对照（§4）。
- 回归：combo 13 件 97/6 · thunk 61/3 · browser 3 · **tc web 0 / node 0（外部红已由他路会话修复，本轮复跑转 0）** · lint 0 · post-lint 复跑 26/3。
- **触停止条件：无**。

## 2. 实施要点（文件:行号级）

| # | 文件 | 改动 |
|---|---|---|
| 1 | `utils/featureFlags.ts`（isDeltaForceCommitEnabled / isBurstRevealEnabled） | **默认翻转**：默认 = 退役 OFF；`localStorage featureFlag.X='on'` = 显式回退启用；`'off'` = 显式关闭；setter 覆盖不变。注释同步（P3 退役语义） |
| 2 | 测试依赖脱默认（断言不动） | `store/thunk/__tests__/messageThunk.f17r4.test.ts` :246/:315 `null→true`（ON 意图显式化）；`burstReveal.f17r6.test.ts` :94 `null→true` + 4 处 withBurstReveal deps 增 `enabled: () => true`（:148/:185/:238/:294） |
| 3 | 测试新增 | `utils/__tests__/featureFlags.retire.f17r6b2p3.test.ts`（5 例：默认 off / on 回退 / off 显式 / setter 覆盖）；`services/messageStreaming/__tests__/burstReveal.taskbound.f17r6b2p3.test.ts`（3 例：B1 有界 ≤12 / B2 同步 raf 突变 ≥30 / B3 退役态 ≥30）；`Markdown.fastlane...test.tsx` 增 M6（THINKING 未接管块经 store/smooth 更新）+ M7（fastLane off 回退世界；lane 投递恒等旁路） |
| 4 | 探针（test_reports 域） | `d_d_run_arm.py` FLAG_SET_JS 增 `='on'` 支持；`d_d_seq.py` ZB 分支后缀路由：`ZB*F2ON`=F2 回退、`ZB*AON`=A 回退、`ZB*OFF`=fastLane 消融 |

> smooth（`useSmoothStream.ts`）零改动（保留决策）；messageThunk 零改动（本批不触）。

## 3. 退役决策表（三机制 × 数字依据）

| 机制 | 决策 | 残留价值量化 | 数字依据 |
|---|---|---|---|
| **F2**（`messageThunk:699/:737-749`） | **退役**（默认 OFF；`on` 回退） | 显示职责已移交（T-R1 首帧 mount + lane 直投递）；残留 = 非 lane 路径可见性保底 + 消融象限 | ①lane 机制在 F2-off 下无回退（§4 三跑对照）；②F2 关闭后 lane 合并率/守卫/judge band 不变；③可见性由 lane 承担（deliveries 15~55/轮、maxDeliveryMs 0.2~0.5） |
| **burstRevealScheduler(A)**（:1229/:3006） | **退役**（默认 OFF；`on` 回退） | 与 lane 帧合并重叠；残留 = **上游单宏任务工作量边界** | ①unit：A on 每宏任务 ≤12 delta（批界 5+启爆 6+余量）；A off = 60/单任务（无界）；注入同步 raf 突变 ⇒ 无界（判据有鉴别力）；②live 长任务面：A-off 无实质回退（§4） |
| **useSmoothStream** | **保留（不退役）** | 未接管块（THINKING/TRANSLATION/COMPACT——lane tap 仅 MAIN_TEXT）与回退世界（fastLane off）的流式平滑职责 | M6/M7 覆盖绿（§5）；退役将改变未接管块可见语义（违"产品可见语义零变化"）——收窄登记为"职责仅余未接管/回退路径" |

## 4. 关键数字（三跑消融对照）

**自检读回（live 生效实证）**：ZB33AON `deltaForceCommitEnabled=False / burstRevealEnabled=True`；ZB34 `False/False`（默认退役 + 'on' 回退均实测生效）。

| 指标 | ZB32（F2 on, A on） | ZB33AON（F2 off, A on） | ZB34（F2 off, A off=双退役） |
|---|---|---|---|
| lane publishes/deliveries/coalesced（cumul） | 196/40/155（79%） | 216/51/166（77%） | 362/55/305（84%） |
| maxDeliveryMs / laneJumps | 0.3 / 0 | 0.2 / 0 | 0.5 / 0 |
| 守卫 staleSkips/轮 | 18 | 11~20 | 12~27 |
| longtask /轮（count·Σms·max） | r4 型重轮 307·23871·240；余轮 ≤29·≤3218 | r4~r6: 11~14·2016~2663·412~490 | r1~r6: 12~19·2331~4193·369~568 |
| judge kept-p95（有效轮） | r2 174/r4 206 | r4~r6: 1719~2040（n 2~6；轮首窗主导） | r1~r6: 259~947（n 2~8） |

**判读（内容差异已登记——每 run 为模型真实应答，轮内容不同）**：① A-off 长任务面 = 同带内（Σ2.3~4.2s/轮、max ≤568 vs A-on Σ2.0~2.7s、max ≤490），无实质回退；② F2-off 后 lane 机制与守卫活跃度不变；③ judge 均为轮首窗主导的短轮样本（P1/P2 已定名），非本批判据；完整判据留 P4。

## 5. 红先证 / 器械自检记录

| 项 | 红 | 绿 | 证据 |
|---|---|---|---|
| 退役旗标语义 | 首跑 RED：R1/R4/R5 断言失败（默认仍 ON）| 5/5（翻转后） | `log_b2p3_red_flags` → `log_b2p3_flip2` |
| 依赖测试脱默认 | 自然 RED 5 例（f17r4 G-F2 + burstReveal G1/G2/G5/G6——证旧默认依赖真实） | 修复后 21/3 绿 | `log_b2p3_flip1` → `log_b2p3_flip2` |
| A 边界判据 | B2 注入同步 raf（等价突变）⇒ 无界（30+）——判据能红 | B1 ≤12 / B3 无界 | `log_b2p3_new` |
| 未接管/回退覆盖 | —（保留验证，先绿） | M6/M7 绿 | `log_b2p3_new` |
| 器械 flake（登记） | 首 ZB33（tag ZBAON）CDP `Tracing.end` ws 断连（ConnectionClosedError，rc=1，无轮数据）——器械层，非产品；同 config 重试 ZB33AON 全绿 | — | `run_ZBAON_stdout.log`（留档） |

## 6. 回归数字

- combo（13 件）：**97 passed / 6 skipped**（`b2p3_combo`；lint 后复跑 `b2p3_postlint` 5 件 26/3 绿）。
- thunk（11 件）：**61 passed / 3 skipped**；browser：**3 passed**。
- typecheck：web **0** / node **0**（本轮复跑——P2 登记的 node 外部红（他路 AgentService.ts 22:05 编辑）已由他路会话修复）。
- lint（6 文件）：**0**。

## 7. 未闭合项 / P4 输入

1. **P4 输入（完整判据/双实例/自然舒适需关注）**：①三跑对照为短轮 + 轮首窗主导（kept-p95 1719~2040/259~947 均为该窗）——完整判据须长轮 + 该窗构成复核（P1 起登记延续）；②A 退役后的重长轮复核可用 `ZB*AON` 一键回退对照；③双实例竞争降级（F2/A 退役后主线程负载结构变化，值得复测）；④自然舒适探针（输入响应/滚动/longtask 预算）。
2. **残留登记**：①F2 退役后非 lane 路径（fastTail off / 非 MAIN_TEXT）可见性节奏 = 150ms 节流单级——如需恢复可 `deltaForceCommit='on'`；②A 的单宏任务边界在退役后无防护（unit 已量化 60/task 形态）——P4 长轮复核项；③ZB33 首跑 CDP flake 留档。
3. 既存测试债 `Markdown.test.tsx`（P1 登记）维持。

## 8. 接续入口

- 下一步 = **B2-P4（双通道 + 多实例复验）**：判据表（含 2 实例并行洪峰）+ 消融 + 红先证 + 全量回归 + 自然舒适探针；`[P]` P4 器械准备已在另一子代理（共享脚本改动权归本会话——如冲突按此仲裁）。
- 回退点 = 本批（P3）完成点（flag 复原即回退）；变更档结果章由主线程补记。
- 证据索引：本目录（`run_ZB33AON.json` / `run_ZB34.json` / `run_ZBAON.json`（flake 档）/ `analysis_*` / `dumps/` 12 件 / `log_*` 11 件）。
