# W2 R10 #8 归因报告 —— 并行多模型回答渲染异常 + 最后一次测试「收口错误」

> 批：F21 R10 W2（归因侦查 + 隔离实例受控复现；不改产品代码）
> 人类原话：「再次出现并行多模型回答的错误渲染，并且我最后一次测试失败（直接显示收口错误）。确定是本支线造成的还是其他支线带来的问题」
> 载体：人类最后测试 = `ses_ee8d3d33dffetPE1DCfgKmTS2i`（dev-100，"创建md文件并汇报"，00:22:13→01:02:00，含 00:57 三路并行与 01:00:56 四路两跳两批）
> 证据落点：`test_reports/f21/r10/w2_render/`（本报告 + `repro/` + `live/` + `scripts/`）
> 生成：2026-10-08 ~01:40（侦查窗口 01:45 前）

---

## 一、结论摘要（判定 + 置信度）

### 1.1 机制根因（双因叠加，高置信）

**因①（上游·交付链积压）：dev-100 窗口（00:22~01:09）事件投递腿出现持续增长的背压积压，终端帧跨回合边界迟到。**
- 实测交付时延（主进程 probe 「delivered」时刻 − 核侧产生时刻）：
  | 事件 | 核侧时刻 | 主进程投递时刻 | 时延 |
  |---|---|---|---|
  | 首回合 tool.called/success/step.ended（00:22 轮） | 00:22:20-22 | 00:22:29 | **~7s** |
  | 00:57 批 subagent-start / task.called | 00:57:13.4-16.5 | 00:57:28-31 | **~14s** |
  | 00:57 批 call_00 task.success（Subagent A 完） | 00:57:31.36 | 01:00:59 | **3m28s** |
  | 00:57 批 subagent-finish（A） | ~00:57:31.4 | 01:00:58 | **3m27s** |
  | 00:57 批 call_02 / call_01 task.success | 00:57:36 / 00:57:48 | 01:02:08 / 01:03:35 | **~4m32s / ~5m47s** |
  | 01:01 批 L1-B subagent-finish | 01:01:21.5 | 01:09:45 | **8m24s** |
  | 01:01 批 L2 子会话 subagent-finish（黑盒环观测） | 01:01:18 | 01:08:25 | **~7m07s** |
- 形态 = **队列积压型**（非断连）：GES 自 00:28:59 起至 01:19 无断连（`global event stream disconnected` 仅 00:28:58 一次，1s 内重连）；桥日志窗口 00:56-01:01 **零** WARN/断流/重连；核侧执行全部按时（核 DB message/part 时间戳完整）。积压随产出速率增长、回合间空闲期收敛（00:48:09→00:57:10 空闲期使 00:33/00:48 轮的 ~7min 时延收敛回 ~14s）——**吞吐上限 < 峰值产出速率** 的特征（压测期间 16 个子会话并发事件的烈度超出投递链处理能力）。
- 核→桥→GES→主进程 dispatch 四段中，**积压发生段未精确定位**（见 §五 不可判定项 U1；候选 = 共享桥 Python 多客户端 loop 的 GIL/编码吞吐 or 主进程 GES 消费循环饱和）。**本报告只对「积压存在 + 成因于投递链」下硬结论，不对段位下终论。**

**因②（下游·渲染配对表跨回合失配）：终端帧在「下一回合的流处理实例」中被处理，而块配对表按回合隔离 ⇒ 必然失配 + 跨回合污染。**
- `[subagent-finish] No matching SUBAGENT block found`（`subagentCallbacks.ts:541`）：配对表 `childToBlockIdMap`/`refToBlockIdMap` 是 **per-callbacks 实例**（每次 `fetchAndProcessAgentResponseImpl` 新建，`messageThunk.ts:973`）；且 `findBlockIdByKey` 的库存扫描**限定 `block.messageId === assistantMsgId`（当前回合的 assistant 消息）**（`subagentCallbacks.ts:248`，注释明示"只匹配「当前回合」的 block"）。旧回合的 finish 帧进入新回合实例 = 双重不命中。
- `[onToolCallComplete] No existing block found`（`toolCallbacks.ts:116`）：`toolCallIdToBlockIdMap` 同为 per-instance（`toolCallbacks.ts:29`），旧回合的 `tool.success` 进入新回合实例 ⇒ 查无此 ID。
- 附带跨回合污染实证：01:03:35 `[rekeyMessage] newId msg_1174c2c05… already present；live stub overrides` ×2（旧回合的 user/round 消息 `message.updated` 迟到帧进入新回合 BlockManager 的 UPC rekey 通道，`BlockManager.ts:303/321`）；01:14:50~01:16:58 `Unable to resolve topicId for block blk_subagent_session_179139…`（新回合 L1 子块的落库迟到 13-15 分钟）。
- 旁证：主进程完成投递的同一批帧（01:00:58-01:03:35）本应无人可配——旧回合的 stream/callbacks 早在 00:58:08 回合收口时销毁。

### 1.2 「收口错误」判定（中高置信·原文不可判定）

- 人类所见"直接显示收口错误"= **F17 收敛/恢复失败关闭文案**（含"已按中断结算"字样），最可能为：
  1. `TURN_CONVERGED_TEXT.D_div`：「回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。」（`turnConvergenceSentinel.ts:128-133`）——触发条件与实测完全吻合：新回合核侧 01:02:00.7 已收口，而其终态帧 01:05:31 才到（迟到 3m31s）；期间事件以稀疏突发到达（01:02:08→01:03:34 间隔 86s ≫ T_DIV 15s），`hadExecutionEvidence=true`、核 idle、`isMessageActive=true` ⇒ D_div 窗口成立。
  2. `buildRecoveryExhaustedError`：「回合恢复超限（…）仍无终态证据，按中断结算。可重试。」（`messageThunk.ts`，会话内 00:33:18 已实跑过 `F17 R5 recovery exhausted`）。
- **原文未落盘**：dev-100 userData 全盘（除 Cache）含 IndexedDB leveldb 的 raw/UTF-16 双编码扫描 **零命中**「按中断结算/回合中断/恢复超限」等文案（leveldb 块 snappy 压缩，raw 扫描不可达；session_messages 表 0 行）。⇒ 精确原文与最终消息终态 = **当前不可判定**；但"失败呈现来自 F17 收敛链"与投递积压因果链证据充分。

### 1.3 来源支线判定（本支线 vs 其他支线）

| 层 | 归属 | 判定依据 |
|---|---|---|
| 交付链积压（因①） | **F17（核-渲染一致性）域主修**；F21 非引入方 | F17 的立项命题即「核-渲染割裂、渲染追不上核」（F17 note §一.2），fastLane/burstReveal/连接恢复/哨兵皆为该域；本批在其域内新增实测数据。F21 本批（R9/R10）改动面 = 实例管理/窗口/start_dev/UI 布局，**未触碰 kernel→bridge→GES→renderer 事件管线**；F21 唯一触达 = R9-2β 共享桥修复（饿死修复，是缓解项，且其代码在窗口内的运行无异常证据）。 |
| 收敛误判（收口错误） | **F17（R4/R5 收敛链）** | 文案与触发链全在 F17 交付物（turnConvergenceSentinel / connectionRecoveryCoordinator / M6/M7）。 |
| 配对表跨回合失配（因②） | **F19（委派状态与生命周期）域补强**；缺陷暴露 = 环境跨回合迟到，非 F19 引入 | 按回合隔离配对表是 F19 R2/R4b 的**有意设计**（防历史残留误命中）；其隐含前提"终端帧回合内到达"被交付积压打破。 |
| F20 相关性 | **登记自查项** | F20 B6 于 10-07 16:27 动了 `subagentCallbacks.ts`（re-put guards/onError guard 测试族）。本轮证据未见其与失配直接因果，但 F20 B6 批应自查 re-put guard 是否影响迟到帧路径；dev-100 测试窗口（00:20-01:08）内 renderer 源码无文件改动（→ 无 HMR 污染，见 §四-3）。 |

**总判：不是 F21 本支线引入。** 该问题 = F17 域「投递积压 × 渲染一致性」既有命题在超高峰值负载（12-16 并行子会话 × 共享核/桥）下的显性化，加上 F19 域配对表的跨回合失配暴露。修复合流建议归 F17/F19（W2 修复提案见 `fix_proposal.md`），F21 侧无修复项（除跨支线协同登记）。

---

## 二、证据链（可复算）

1. **两条警告原文**（dev-100 `app-error.2026-10-08.log`）：
   - L4034 `01:00:58 [subagent-finish] No matching SUBAGENT block found {"ref":"task_ses_ee8b3c51effeEFvBT6DRmBLiHw","childSessionId":null}`
   - L4035/L4304/L4364 `01:00:59 / 01:02:08 / 01:03:35 [onToolCallComplete] No existing block found … call_00_rk… / call_02_sJ… / call_01_6b…`
2. **callID 反查归位**（核 DB part 表，`repro/db_timeline.txt`）：三个 callID 均属 00:57 批 `msg_1174c2c1f…` 的 task 调用；核侧 `state.time.end` = 00:57:31.36 / 00:57:48.2 / 00:57:36；`subagent-finish` 的 ref `task_ses_ee8b3c51…` = 00:57 批 Subagent A（子会话 00:57:14.2 建、00:57:31.4 完）。
3. **投递时刻**（`repro/probe_af5758.txt`，主进程 `[probe] delivered` 走 turn-listener）：01:00:58 / 01:00:59 / 01:02:08 / 01:03:34-35 与警告逐秒对齐 ⇒ 警告 = 迟到帧进入新回合实例的**直接后果**。
4. **旧回合帧在新回合窗口到达**：新回合 01:00:56.955 起；旧批残帧 01:00:58~01:03:35 落于新回合 turn-listener 活跃期（旧回合 00:58:08 已收口，其 listener 已注销）。
5. **时延数字**（§1.1 表）：probe 时刻 − 核 part/session 时间；核时间源 = `opencode-dev.db` 只读。
6. **无断连**：`repro/ges_lines.txt`（00:28:59 重连后至 01:19 无断连）；`repro/bridge_sse_dbg.txt`（窗口内桥零 SSE WARN）。
7. **环与收尾**：`repro/ring_tail_scan.txt`（10-08 01:15-01:19 环仍记录 01:07-01:08 的迟到 finish/状态迁移）；`repro/file_mtimes.txt`（测试窗口内 renderer 源码零改动；01:19-01:20 的 4 个文件改动晚于测试）。
8. **红先证**：`repro/w2_redfirst.json` —— RED：已知缺陷窗口（dev-100 00:59-01:05）反事实零命中断言 **AssertionError 成立（found=4）**；GREEN：干净窗口（00:20:30-00:28:00）零命中通过 ⇒ 判据有区分力。
9. **受控复现（dev-120，隔离实例）**：3 路并行 task + 每路 1 跳（实际达成 3 子 + 3 孙，核 DB `repro/repro_kernel_check.txt`）；判据扫描 **0 命中**（§四）⇒ 同规模不复现，指向负载/规模依赖。

---

## 三、复现判定（隔离实例 dev-120）

- 实例：offset-120（vite 5293 / cdp 9453 / api 23453；共享核 4096 + 共享桥 8770 attach；`--no-kill` spawn，launcher pid 11368）。
- 驱动：CDP（playwright attach）+ 实例自身 API 建会话 + 原生键盘注入（MDLT 范式）。
- 注入与实况：多行提示词被 UI 首个换行提前提交（**新登记陷阱**：agent 输入框 Enter=发送，`keyboard.type` 键入含 `\n` 文本会分段提交），实际由 01:31:57 第二轮合并载荷完成 3 路并行 + 1 跳委派（子会话 01:32:15-16 建、孙 01:32:18-20 建、01:32:28 回合收口）。
- **判定 = 未复现（GREEN）**：dev-120 `app-error` 与 `app` 日志两条签名全程 **0 命中**；同批投递时延 ≈ **≤1s**（子会话 register 日志与核 time_created 同秒；F19 R4c 热扫 1s 拍路径健康，`live/repro_result.json`）。
- 对照结论：**失配需要「交付积压 + 跨回合迟到」条件**；3+3 规模下投递准时、无跨回合帧 ⇒ 无失配。**小规模等价提示词无法复现；复现配方 = 在投递链积压态（>14s 时延）下制造回合边界跨越**（高负载或注入延时）——见 `fix_proposal.md` §四 的回归配方设计。
- 器械自检：注入内容在核 DB 可检索（3+3 子会话实证）、CDP 会话创建 201、时间窗覆盖委派全段、判据先红后绿（§二-8）。dev-120 进程树已清理（`repro/cleanup_dev120.json`：端口 5293/9453/23453 全释放、零残留、baseline 五口 owner 恒定存活）。

---

## 四、归因论证（为什么不是 F21 本支线）

1. **改动面**：F21 R9/R10 的代码改动（`file_mtimes.txt` + R10 变更档）：start_dev.py（旗标/清场）、窗口守卫、实例徽标、blackbox instanceTag、sidecar 刷新、IDE 面板 UI、看护闸。事件管线（kernel→bridge→GES→renderer streaming）**零 F21 改动**。唯一 F21 触达 = `u0_http_bridge.py`（R9-2β 饿死修复 + Wave3 F1 sidecar 对账线程，均为缓解/观测项；diff 见 `repro/bridge_diff_live_vs_r9fix.txt`，窗口内无异常日志）。
2. **F17 域自认**：F17 note 明确立项命题 = 「核-渲染割裂、渲染追不上核」；R6-B2 P1-P3（快车道 v2 / displayLane / 退役表）于 10-07 22:05-22:27 落盘并含在 dev-100 构建内——**其解决对象正是本类现象**（渲染侧追赶/收敛），且 F17 自记 B2-P4「复验中（live 暂停·待人类指示）」⇒ 该域未闭合。
3. **时序排除**：dev-100 测试窗口（00:20:06 启动 ~ 01:08）内 cherry `src/` 无任何文件改动（最近改动 22:05-22:27/前夜与 01:19+），**排除热更新（HMR）污染**；01:19-01:20 的四文件改动晚于人类测试。
4. **核侧清白**：核执行全链路按时完成（12 子会话全 успех、终报 01:02:00.722）；问题只在"事件从核走到渲染层"的链路——该链路的观测/修复职责属 F17（GES/桥投递/收敛）与 F19（配对）。
5. **F20 登记**：F20 B6 与 subagentCallbacks 有接触（10-07 16:27），建议 F20 自查 re-put guard 对迟到帧的行为；未见与本次失配的直接因果。

---

## 五、不可判定项（如实登记）

- **U1 积压段位**：积压发生在 kernel→bridge、bridge→GES、GES→dispatch 哪一段未精确定位。候选：共享桥（Python，多客户端 loop + 每帧 JSON 编码 + GIL）吞吐；主进程 GES 消费循环饱和（taps: blackbox appendKernelEvent + TraceAggregator）。可用既有 `F17R6_ST1_BRIDGE_TRACE` 插桩在下次复现时定位（本批未启用，live 桥未设该 env）。
- **U2 「收口错误」精确原文与最终消息终态**：未落盘（leveldb 压缩/session_messages 空）；候选文本已收敛（§1.2），最终呈现形式未确证。
- **U3 峰值规模阈值**：致积压的负载阈值未标定（3+3 不复现；12-16 并发 + 多实例/多倍频活动疑似超出）；复现配方待压测标定。
- **U4 00:41-00:43 / 00:55:38 的 relay 迟到批**与 00:22/00:33/00:48 轮的精确映射（probe 仅记 6 类事件，正文不可完全归位；方向为"批次对应正确、时延 7~19min"）。

---

## 六、新发现（登记）

1. **`mapSubagentFinish` 丢弃 `childSessionId`**（`EurekaAgentService.ts:561-572` 只映射 ref/anchorPath/status/decision）——与渲染层注释"按**主键 childSessionId（优先）**更新"自相矛盾；task 类 finish 帧恒缺主键 → 恒走 ref 回退。修复提案 §一。
2. **`mapMessageUpdated` 是 `message.updated` 的**唯一**透传口**（add-only，T9-B.3）——旧回合的 message.updated 迟到时会进入新回合 BlockManager 的 UPC rekey 通道（01:03:35 双警告 + live stub overrides），存在跨回合 rekey 污染面（修复提案 §二）。
3. **MDLT 注入陷阱（新）**：agent 输入框 Enter 即发送——多行提示词用 `keyboard.type` 注入会被首个换行截断/分段提交（本次实测：首行独立提交、余文并入次条）。注入多行提示词须逐行 `insertText` 或改用 programmatic setter（与手册既有"原生 setter + input + Enter"配合时注意）。
4. **共享桥/核拓扑下的投递积压无全局可见性**：现有观测（GES isConnected / 桥健康 / 核 busy）对"已连接但积压 8 分钟"形态**全盲**；建议补"投递时延直方图"探针（probe 已有数据源，加聚合即可）。
5. **dev-120 播种态**：新实例 eureka agent `model=""`（dev-100 为 `deepseek:deepseek-flash`），API 建会话必须显式带 model；疑似 seed 未覆盖 agent.model（登记，供 R 批参考）。

---

## 七、证据文件索引

- `repro/w2_redfirst.json`（红先证两跑）
- `repro/db_timeline.txt` / `kernel_events_task.txt` / `kernel_events_seq.txt` / `kernel_events_mid.txt`（核 DB 时间线）
- `repro/probe_af5758.txt` / `probe_minute_dist.txt` / `dev100_probe_0022.txt`（主进程投递时刻）
- `repro/ges_lines.txt` / `bridge_sse_dbg.txt` / `bridge_window_0056_0101.txt` / `bridge_key_hits.txt`（桥/连接）
- `repro/ring_tail_scan.txt` / `ring_structure.txt`（黑盒环）
- `repro/agents_db_cmp.txt` / `agents_msgs_dev100.txt`（agents.db 对照）
- `repro/settle_text_scan.txt` / `settle_deep_scan.txt` / `sentinel_scan.txt`（收口文案扫描）
- `repro/file_mtimes.txt` / `bridge_diff_live_vs_r9fix.txt`（改动面）
- `repro/app_minute_dist.txt` / `app_window_005740_005820.txt` / `app_error_tail_non_i18n.txt` / `dev100_errwindow.txt`（日志窗口）
- `repro/repro_kernel_check.txt` / `repro_analysis.txt` / `dev120_probe_lag.txt` / `dev120_log_key.txt`（dev-120 复现）
- `repro/cleanup_dev120.json`（清场与基线连坐）
- `live/repro_result.json` / `repro_turn1.json` / `repro_create.json` / `create_variants.json` / `repro_final.png`（驱动记录）
- `scripts/*.py`（全部探针/判据/清理脚本，可复跑）
- `fix_proposal.md`（修复提案：文件+行+补丁草案）
