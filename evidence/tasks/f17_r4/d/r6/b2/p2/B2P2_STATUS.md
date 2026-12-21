# B2-P2 STATUS —— 结构重同步与平仓（R6-B2 批 · 产品码实施轮）

> 2026-10-07 · subagent `ses_eee5ae215ffe0yH82C59PoqElA`（R5/R6 同会话续接）
> 变更档 = `.trae/documents/20261007_模块0_F17R6B2P2重同步与平仓.md`（先写后改）；本批产品码已落（flag 门控）
> 状态：**实施完成 + 等价护栏绿（含突变红证）+ II 类接线落地 + 回归绿（node tc 外部红，归因见 §6）+ sanity 完成**

## 1. 做到哪了（七字段精简）

- **首日定案**（结构信号清单/局部替换可行性，§3）；**显示道滞后界+平仓计数**、**结构重同步（段粒度局部替换+预算口径）**、**等价护栏（含突变红）**、**II 类消费者 7 处接线**、**cancel×lane 清扫对齐** 全落。
- 测试：P2 新增 15 例（10+4+1）全绿；全 combo 11 件 87 passed/6 skipped；thunk 60/3；browser 3；lint 0；typecheck web 0（node 外部红，§6）。
- sanity（ZB32，6 轮）：laneJumps=0/界内、合并 79%、投递 0.3ms、守卫 18/轮、syncs 5~12/轮——无回退信号；判据粗数 174~206（同 St2c/St2d 带）。
- **触停止条件：无**。

## 2. 改动清单（文件:行号级）

| # | 文件 | 改动 |
|---|---|---|
| 1 | `services/messageStreaming/fastLane.ts` | +`LAG_BOUND_MS=1200`（含标定注释）/`pendingSince` 表/`laneJumps`+`lastJumpLagMs` 统计（flush 内平仓登记）/`latest()` 访问器/`shouldSkipDelivery` 纯函数导出（自 Markdown 内联抽出）；reset 同步扩展 |
| 2 | `services/messageStreaming/displayLaneRead.ts` | **新件**：`flushFastLaneBlock`（只 MAIN_TEXT+仅当领先 ⇒ dispatch updateOneBlock content；恒等安全面）+ `getMainTextContentFlushed`（消息全块先 flush 再读；fail-soft） |
| 3 | `store/thunk/messageThunk.ts` | cancel（:755 区）+1 行 `fastLane.clear(id)`；LRU dispose（:645 区）+1 行（P1 遗留⑤清扫对齐） |
| 4 | `pages/home/Markdown/Markdown.tsx` | 守卫换 `shouldSkipDelivery(...)`（语义恒等；判据单点化供等价护栏复用） |
| 5 | 复制族 4 处 | `MessageMenubar.tsx`（onCopy 双读点 → flushed；render 路径 memo 保持 raw）/`Messages.tsx`（copy last）/`MessageGroupMenuBar.tsx`（copy group）/`MessageAnchorLine.tsx`（copy anchor） |
| 6 | 导出族 3 处 | `utils/export.ts`（3 读点→flushed）/`utils/formats.ts`（withGenerateImage）/`services/ApiService.ts`（:478 构造前 flush；:389 user 消息保持 raw） |
| 7 | 测试新增 | `fastLane.f17r6b2p2.test.ts`（10）/`displayLaneRead.f17r6b2p2.test.ts`（4）/`messageThunk.f17r4.test.ts` 追加 C1（1） |
| 8 | 探针（test_reports 域） | `d_d_run_arm.py:919` 区 round-sum 增 `laneJumps/lastJumpLagMs` |

## 3. 首日定案（记录）

1. **结构信号清单**（与现有 sync 路径核对）：`fastTail.ts:19` STRUCTURAL_CHAR（`\n \r 反引号 ~ # * _ [ ] ( ) ! > | $ < > & \`）+ U+2028/2029 + 未闭合围栏（`:31-41`）+ 非前缀增长 + 尾节点守卫（`Markdown.tsx:175-184`：P/LI/TD/TH/DIV 且非 strong/em/a/code/pre/svg 语境）⇒ sync；富文本家族（工具卡/委派卡/思考/引用/图片/错误）为独立块（**显示道作用域 = MAIN_TEXT tail，其余块不接入**，各走原回调链）。
2. **局部替换可行性判定 = 可行（既有机制已具备）**：sync 路径 = `setState(显示侧全文)` → segments 重算（`splitMarkdownSafe`，廉价）→ **前缀段 `StableMarkdownSegment` memo 命中零重解析，仅尾段重解析**（St2b 已落）——即"段粒度局部替换"。P2 不引入手工 DOM patch（否决：结构语义需 React 权威；设计档"结构也走直写"同样否决），而是**就地形式化 + 预算口径**。
3. **帧预算口径（补全）**：结构重同步投递成本 = 交付处理时（setState，实测 max 0.3ms 级）在 `FRAME_BUDGET_MS=4` 内；**渲染成本（尾段重解析）由 React 调度承担，不在投递帧内**。≤1 结构同步/帧/块由 lane 合并保证（live syncs 5~12/轮 ≈ 亚帧率）。局部替换、均值成本、P4 深测。

## 4. 关键数字

- **等价护栏**：决定性 T1~T5（lane 领先×陈旧×收敛/换行/围栏/交还/投影换相）+ **property 200 种子序列**（前缀链 store×lane×陈旧交错，~120 步/序列）全绿；**突变红证**：`shouldSkipDelivery` 恒假 ⇒ T1 + property 双红（2 failed | 8 passed）→ 还原 10/10 绿（判据有鉴别力）。
- **平仓（滞后界）**：J1 超界（1500ms）⇒ `laneJumps=1, lastJumpLagMs=1500`；J2/J3 帧内节拍 ⇒ 0/不重复。**live ZB32：laneJumps=0**（6 轮全部界内——正常路径远离护栏；有界语义由单测锁）。
- **II 类接线**：flush 单测 R1~R4（领先写入/消息级读取/未领先不动作/非 MAIN_TEXT 恒等）全绿；消融恒等（lane off ⇒ latest 空 ⇒ 全读取恒等现状）。
- **sanity（ZB32 vs P1 基线）**：publishes 196/deliveries 40/**coalesced 155（79%）**；maxDeliveryMs 0.3；budget 0/0；守卫 staleSkips 18/轮；fasttail hits 28~35、**syncs 5~12/轮**（结构同步活跃）；census root_ms 23.3（低带）；判据粗数 r2 174.34（n=3）/r4 206.43（n=16，fr=1377）——同 St2c/St2d 带，**无回退信号**（完整判据留 P4）。

## 5. 红先证 / 器械自检记录

| 项 | 红 | 绿 | 证据 |
|---|---|---|---|
| P2 三件（lane 平仓/等价/读取面/cancel） | 首跑 RED：`laneJumps` undefined ×3 + `guard is not a function` ×6 + `expected true to be false`（cancel 未清扫）+ `Failed to resolve "../displayLaneRead"` | 33 passed/2 skipped（5 文件） | `log_b2p2_red` → `log_b2p2_green1` |
| 等价护栏突变 | `shouldSkipDelivery → false` ⇒ T1+property 2 failed | 还原 10/10 | `log_b2p2_mutant` / `log_b2p2_restore` |
| 观测发生性 | sanity 全项非空（publishes/deliveries/hits/syncs/uob/fr>0） | — | ZB32 卷宗 |

## 6. 回归数字（含外部红归因）

- combo（11 件）：**87 passed / 6 skipped**（`b2p2_combo`；lint --fix 复跑 `b2p2_combo2` 仍绿）。
- thunk（11 件）：**60 passed / 3 skipped**（`b2p2_thunk`）。
- browser：**3 passed**（`b2p2_browser`）。
- typecheck：web **0**（`b2p2_tc_web2`）；**node = 2（外部红，非本批）**——`src/main/services/agents/services/AgentService.ts(414,44)` `CreateAgentRequest` 缺 `model`；**归因证据**：①该文件 mtime = **2026-10-07 22:05:34**（本批 P2 进行中，本批 14 个改动文件均为 renderer 侧，未触 main）；②`src/renderer/src/types/agent.ts`（`AgentBaseSchema.model` 必填定义）mtime = 2026-10-02（旧）；③P1 轮 node tc = 0（21:15，彼时该文件未含缺口）；④复跑 3 次稳定同错（`b2p2_tc_node/2/3`）。**判定 = 他路并行会话编辑引入；F17 不触该文件，建议主线程核对 F20/F21 台账后协调修复。**
- lint（14 文件）：**0**（`log_b2p2_lint.log`）。

## 7. 未闭合项 / P3 输入（退役评估需接的点）

1. **P3 输入（退役点现状）**：①**F2**（`messageThunk.ts:699/:737-749`）：显示职责已移交显示道（T-R1 首帧 + lane 直投）；现役职责 = "可见性保底"对**非 lane 路径**（fastTail off / 非 MAIN_TEXT）与消融象限——退役评估须量化其残留价值。②**burstRevealScheduler(A)**（`burstRevealScheduler.ts`，接线 path1 `:1229` / path2 `:3006`）：其"排队 delta 跨帧揭示"职责与显示道帧合并**功能重叠**（lane 已在交付前合并）；现役差异 = 它在**适配器上游**截断单任务工作量（长任务防制），lane 在**下游**节拍——退役前需验证长任务面不回退。③**useSmoothStream**（`useSmoothStream.ts`）：仅服务非接管路径（store→显示）与 flag-off 回退；显示道接管时其投递被守卫跳过——退役评估须覆盖"未接管块/回退态"语义。
2. **P4 输入（新增）**：结构同步帧率面深测（syncs 5~12/轮 的渲染成本分布）；r4 型长轮（fr=1377）判据复核；轮首窗辨析维持。
3. 既存测试债 `Markdown.test.tsx`（P1 登记）维持。
4. `flushFastLaneBlock` 为直 dispatch（未走 BlockManager）；仅 content 字段、仅领先 写入——语义与 F2 可见提交同构，登记。

## 8. 接续入口

- 下一步 = **B2-P3（状态道整理与退役评估）**：起点 = §7-1 三机制现状与残留价值量化；`[P]` P4 器械准备可并行（test_reports 域）。
- 回退点 = 本批（P2）完成点（flag off 即回现状）；变更档结果章由主线程补记。
- 证据索引：本目录（`run_ZB32.json` / `analysis_ZB32.json` / `dumps/` / `log_*` 18 件）。
