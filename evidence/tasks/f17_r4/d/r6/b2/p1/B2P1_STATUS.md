# B2-P1 STATUS —— 快车道实施（R6-B2 批 · 产品码实施轮）

> 2026-10-07 · subagent `ses_eee5ae215ffe0yH82C59PoqElA`（R5/R6 同会话续接）
> 变更档 = `.trae/documents/20261007_模块0_F17R6B2P1快车道实施.md`（先写后改）；本批产品码已落（flag 门控）
> 状态：**实施完成 + 通道 A 绿 + 回归绿 + sanity 完成（完整判据留 P4）**

## 1. 做到哪了（七字段精简）

- **首日定案（三项，见 §3）**；**T-R1~T-R4 全落**；帧合并器 + 预算护栏 + flag 门控落地。
- 单测/通道 A：fastLane 模块 RED（能力缺席）→ GREEN 10/10；Markdown×lane 集成 GREEN 3/3 + **突变 RED**（守卫恒假 ⇒ staleSkips=0 鉴别）→ 还原 GREEN。
- 回归：combo 9 件 72 passed/6 skipped · thunk 60/3 · browser 3 · typecheck web 0 / node 0 · lint 0。
- sanity live（ZB30 ON / ZB31OFF 消融 双跑）：机制数字全绿（见 §4）；判据级节奏数字本批不可用（轮首窗主导 + 样本小，P4 复验）。
- **触停止条件：无**。

## 2. 改动清单（文件:行号级）

| # | 文件 | 改动 | 位置 |
|---|---|---|---|
| 1 | `src/renderer/src/services/messageStreaming/fastLane.ts` | **新件**：显示道总线（帧合并 latest-wins / 降级窗 / 注册表+追平 / clear / stats / isStaleBehind 纯函数 / 测试钩子） | 全文件（~200 行） |
| 2 | `src/renderer/src/utils/featureFlags.ts` | 新增 `fastLane` 开关（默认 ON；`featureFlag.fastLane='off'` 回退） | 文件尾追加块 |
| 3 | `src/renderer/src/services/messageStreaming/callbacks/textCallbacks.ts` | **投递点（tap）**：`onTextChunk` 内 smartBlockUpdate 后 `fastLane.publish(resolvedId, 投影后 content)`；`onTextComplete` 同源终态投递 | :156 区（+7 行）、:185 区（+4 行）；导入 +2 |
| 4 | `src/renderer/src/store/thunk/messageThunk.ts` | **T-R1**：`throttledBlockUpdate` 首内容帧 mount 提交（MAIN_TEXT 一次 commit，不叠 DB 写）；`blockUpdateMountedBlocks` 表 + dispose/cancel 复位；featureFlags 导入 +1 | `:737-765` 区（+14 行净）、`:645-653`（+1）、`:755-770`（+1）、`:701`（+3） |
| 5 | `src/renderer/src/pages/home/Markdown/Markdown.tsx` | **T-R2 守卫**（`applyDisplayedText(finalText, src)`：lane 领先期落后前缀不回写）；**订阅/追平**（register effect）；**T-R3 交还**（status≠streaming ⇒ release+clear）；**T-R4 清扫**（重置/块切换 clear；卸载 unregister）；`__f17_fastlane_view` 探针 | :16（导入）、:166-170（refs）、:193-220（守卫+签名）、:226-250（订阅+交还）、:283-290（重置清扫）、:262（探针） |
| 6 | 测试新增 | `services/messageStreaming/__tests__/fastLane.f17r6b2p1.test.ts`（10 例）；`pages/home/Markdown/__tests__/Markdown.fastlane.f17r6b2p1.test.tsx`（3 例） | — |
| 7 | 探针（test_reports 域） | `d_d_run_arm.py:919` 区（round-sum 增 `fastlane`/`fastlane_view` 读取）；`d_d_seq.py:479` 区（ZB* flags 增 `fastLane=clear`；`ZB*OFF` 尾缀 = `fastLane=off` 消融臂） | — |

> 产品可见语义零变化：flag off ⇒ tap 旁路 + T-R1 不生效 + Markdown 不订阅（恒等现状）；显示道内容与 store **逐字节同源**（tap 在投影后）。

## 3. 首日定案（记录）

1. **显示道 vs useSmoothStream 关系**：显示道**接管期绕过 smooth**——投递直接进入既有 fastTail 直写/同步机制（帧合并节拍由 fastLane 自带）；smooth 保持原状，仅服务非接管路径与 flag-off 回退。**退役留 P3**（flag 级，不本批）。
2. **帧预算取值标定**：`FRAME_BUDGET_MS=4`（初值，P0 定案）——标定依据 = 直写实测 0.1~1ms（St2c）+ 帧余量；**sanity 实测投递 max 0.3ms、0 超限/0 降级**（§4）⇒ 预算经受 live 检验不触发降级（说明正常路径远离护栏）。完整标定（含 P2 结构重同步的大块投递成本）留 P2/P4。
3. **D4 双路径差异化策略**：tap 位于 `textCallbacks`（**path1/path2 共用**）⇒ 分轨与代际无关；代际语义仍由各路径上游保证（path1 `withSupersedeGate`；path2 coordinator + E4 复用门）。显示道生命周期 = 按 blockId 键 + T-R3 终态交还 + T-R4 重置/卸载清扫——**不依赖代际机制**；path2 理论上可能的旧尝试帧与 store 同源同损（不新增分叉面，与 P0 结论一致）。

## 4. sanity 数字（live；完整判据留 P4）

**机制层（ZB30 ON，6 轮；`sanity_summary.json`）**：

| 指标 | 数字 |
|---|---|
| publishes / deliveries / coalesced | 1119 / 202 / **916（帧合并率 82%）** |
| maxDeliveryMs / budgetExceeded / degradedFrames | **0.3ms / 0 / 0**（远低于 4ms 预算） |
| T-R2 守卫实弹（staleSkips/轮） | **8~11**（store 落后交付被正确抑制） |
| fasttail hits / syncs | 21~38 / 2~4 每轮（直写路径活跃） |

**节奏对照（muts 稳态段*；*自 first_uob 起截取）**：

| 样本 | p50 | p95 | max |
|---|---|---|---|
| ZB28 r2（St2d 基线，无 lane） | 8.3ms | 305.3 | 450 |
| **ZB30 ON** r2/r4/r5/r6 | 8.4~8.6ms | **116~294** | ≤475 |
| ZB31OFF r4（消融；唯一有效轮） | **116.3ms** | 1404 | **6674** |

- **判据级（v3 kept p95）本批不可用**：短轮（fr 71~105）+ 轮首窗主导（first_read→first_uob ≈2.2~2.4s——ZB30 r2 2448ms vs ZB28 r2 2154ms **同量级 = 既存**，非本批引入）；OFF 臂 r2/r3 观测未发生（死轮）。**P4 输入**：长轮 + ≥3 有效 OFF 轮 + 轮首窗构成辨析。
- 改善方向与设计一致（p50 帧级、尾部收窄），未见 lane 引入的回退信号。

## 5. 红先证 / 器械自检记录

| 项 | 红 | 绿 | 证据 |
|---|---|---|---|
| fastLane 模块 | `Failed to resolve import "../fastLane"`（能力缺席） | 10/10（`b2p1_green2`） | `log_b2p1_red` / `log_b2p1_green2` |
| Markdown×lane 集成 | **突变 RED**：守卫恒假 ⇒ `expected 0 to be greater than or equal to 1`（staleSkips 鉴别力证明） | 3/3（首绿 `b2p1_md2`；还原复绿 `b2p1_md_restore`） | `log_b2p1_md_mutant` |
| 既存债归因对照 | —（变因对照：segmented 强制关 ⇒ 旧文件 20/20 全过） | — | `log_b2p1_mdold_attr` |
| 器械教训 | M2 首跑假红 = smooth 逐字节拍排干窗不足（观测动作未完成）⇒ 修正排干窗 ≥400ms（标定 = 队列≈8 字符 × 帧 ≥16.7ms × 3 余量） | 转绿 | `log_b2p1_md1` → `log_b2p1_md2` |
| sanity 观测发生性 | fastlane p>0 / hits>0 / uob>0 / fr>0（ZB30）；ZB31OFF r2/r3 obs=False 如实登记（不报红绿） | — | `log_run_ZB30` / `log_run_ZB31OFF` |

## 6. 回归数字

- combo（9 件：fastLane / Markdown.fastlane / connectionRecovery / burstReveal / fastTail / segmentSplit / messageThunk.f17r4 / MainTextBlock + 关联）：**72 passed / 6 skipped**（`b2p1_combo_final`）。
- thunk（11 件）：**60 passed / 3 skipped**（`b2p1_thunk`）。
- browser：**3 passed**（`b2p1_browser`）。
- typecheck：web **0** / node **0**（`b2p1_tc_web2` / `b2p1_tc_node`）。
- lint（7 文件）：**0**（`b2p1_lint_final.log`）。

## 7. 未闭合项 / P2 输入

1. **P2 接线点清单**：①显示道自有滞后界 + 平仓（对齐最新、不丢内容；复用 JUMP 常量模式）；②结构重同步的**局部替换**（现经既有 sync setState 全量尾段渲染——显示道节拍下仍是 React 全量重渲染，成本待 P2 优化）；③"帧预算"标定扩面（纳入结构重同步投递）；④复制/导出族消费者接线（P0 审计 II 类，推荐"读取前 flush"）。
2. **P4 输入**：长轮 + ≥3 有效 OFF 轮 + 轮首窗（2.2~2.4s）构成辨析；双实例竞争降级；滚动跟随升级条件项；消融回红（lane off ⇒ 回等待态）。
3. **既存测试债（非本批引入，已归因对照）**：`Markdown.test.tsx` 9 红 = St2b 段化后快照陈旧 + `getByTestId` 多重匹配（segmented off ⇒ 20/20 全过）。建议测试卫生批：更新快照 + 查询改 `getAllByTestId`/作用域化。
4. 显示道 `clear` 与 `cancelThrottledBlockUpdate` 未直联（按 blockId + 卸载/终态清扫已覆盖；消息删除路径残留 latest 由下一轮 publish/clear 覆盖，无泄漏证据）——P4 可加单项检查。
5. path2 无代际门（D4）登记维持（P0 已有）。

## 8. 接续入口

- 下一步 = **B2-P2（结构重同步与平仓）**：起点 = §7-1 清单；串行文件纪律照旧；先红后绿。
- 回退点 = 本批（P1）完成点（flag off 即回现状）；变更档结果章由主线程补记。
- 证据索引：本目录（`run_ZB30.json` / `run_ZB31OFF.json` / `analysis_ZB30.json` / `dumps/` / `sanity_summary.json` / `log_*` 全量 23 件）。
