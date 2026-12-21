# F21 R15 m2调查报告：主会话「输出回复尾部未渲染」根因定位

> 调查对象 = 人类试用会话（15:40:37–15:50:41）：核 `ses_ed617ed47ffeHvgj2hkqOjYW7w` ↔ cherry `session_1791704410072_9cgynmdvl`（标题「搜索名为资本论但内容为魔兽世界的文件」）。
> 方法 = 三方差分（核真值 / store 镜像 / DOM）+ 主进程日志时间线复盘 + 代码链定位。全程只读，零产品码改动。

---

## 一、结论（一句话）

**尾部（含 1194 字终稿正文在内、共约 7 秒的 idx15/16 全部内容块）丢失于「主进程 SessionStreamBus → 渲染层」传输层：主会话视图在 15:49:43 前后被卸载（进入子会话视图）→ bus 订阅者归零 → `publish()` 对「无订阅者」帧直接丢弃（无缓冲无回放）——15:49:43~49 实测对主会话累计丢弃 >1000 帧（`stream chunk dropped: no subscriber`）；此后虽然视图已切回，但未触发核快照回补（15:50:02/05、16:11:44 三次重挂载均走本地读、无 GetHistory），尾部自此永久缺席 store，DOM 只是忠实映射。**

## 二、缺口定位（三方对照）

### 2.1 核真值（全量在位）

- 终稿消息：`msg_129f07330001XQ8RTQAP31W2VH`（idx16，15:49:46.755→15:49:50.255）
  - text part 长度 **1194**，时间 15:49:47.261→15:49:50.254
  - 首：「两步均已完成，GN-004 审查结论 = **警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`，无硬阻断）**。现汇报。…」
  - 尾：「…治理侧：`S2:步1`、`S2:步2` 两个 checkpoint 锚点均已写入（步2 首次遇传输错误，改用百分号编码重试成功）。」
- 同被丢失的还有 idx15（`msg_129f0681b`：reasoning 1207 字 + todowrite「0 todos」+ step-finish，15:49:44.089→46.410）。
- 佐证：idx18（15:50:41）逐字引用 idx16 尾句回答「你刚才最后一句的回复是什么」——**尾部存在于核真值**。

### 2.2 store 镜像（尾部不在）

- 该回合主消息（channel 路径建立的 `round_msg_129f030ff001n7VD0QMHTD0qih`）块序列止于 `blk_tool_call_00_iIjt7…`（idx14 webfetch 成功，块 createdAt 15:49:36.173）：**之后无任何块**；无 idx15/16 的 thinking/tool/text 块。
- 现有 store 复核（16:30）：全部 25 条消息中 `两步均已完成` 命中 **0**；`kernel_message_map` 无 idx15/16 行（映射止于 `round_msg_129f030f` 15:49:33、下一条直达 idx17 用户消息 15:50:40）。
- 「两个空壳消息」（15:50:02.5/15:50:06.2 创建，assistant + 未知占位块 + usage 0）经核对 = 重订阅时 `restoreDelegationBlocksForView` 补产帧在新建展示流上物化又即收口的副产物，**不是** idx15/16 的内容载体。

### 2.3 DOM（同步缺席；非滚动/裁剪）

- 15:45 回合（coalesced）渲染文本止于「…该步治理锚点已写入后汇总。先上报第 2 步 checkpoint：」+ 工具卡（todowrite 调用中 / webfetch 发生错误 / webfetch 调用中 / Tokens:10214↑43↓10171）——**无 idx16 正文、无 idx15 块**。
- 判据：`两步均已完成`/`O-1`/`就此收手`/`治理侧`（回合内）全 false；容器非虚拟化、底部消息全渲染、`scrollHeight==clientHeight`（无裁剪因子）。「治理侧」仅在 idx18 引用文本中命中（证明抽取器有命中力）。

## 三、根因链（主因 + 两环使能/放大）

```
[使能环1] 主进程 T-01 看门狗误判（EurekaAgentService.reconcileTurnState:1456）
  15:49:07 看门狗以「90s 零事件」合法触发（回合真实等待 GN-004 task 工具 15:47:37→15:49:29）
  → reconcileTurnState 只要看到「任一 assistant 消息含 step-finish」即 return 'completed'
    （未区分中途步的 finish='tool-calls' 与回合级 finish='stop'；实测把 idx8/9/10 的
     step-finish 当成回合结束）
  → 15:49:13 settleResolve → 逐轮发送流提前关闭（"Eureka stream finished"）
  ⇒ 此后 idx12~16 事件改走 relay 路（视图内 channel 订阅），**turn 流兜底不再覆盖**
  （若未误判：全程走发送流，绕开 UI 导航；即尾部交付不再依赖视图在场）。

[主因] 视图卸载 → bus「无订阅者丢帧」（SessionStreamBus.ts:53-62）
  15:49:38~39 人类下钻子会话视图（GN-004/Homura/task 子会话的 [DBG-U6] ipc subscribe 15:49:39/47/59）
  → 主会话 AgentSessionMessages 卸载（AgentChat 分支互斥）：
     cleanup → controller.complete() + **unsubscribe(主会话)**（AgentSessionMessages.tsx:472-479）
  → 主会话 bus 订阅者归零（实测 unsubscribe 于 15:49:43 前后生效）
  → 15:49:43 起 relay 对主会话发布的全部 delta/tool/step 帧被 **直接丢弃**：
     日志实证 `stream chunk dropped: no subscriber {sessionId: session_1791704410072…}`
     dropped=1 @15:49:43 → 200 @15:49:45 → 400/600/800/1000 @15:49:49（≈1000+ 帧 ≈ 全部 idx15/16 增量）
  ⇒ idx15/16 内容块自源头未达 store/渲染层（非组装截断、非重键误删、非渲染错误）。

[放大环2] 重挂载未触发核快照回补（dirty→GetHistory 路径未生效）
  15:50:02 / 15:50:05 / 16:11:44 三次主会话重挂载（视图切回），均**无 GetHistory 调用**
  （全日志审计：本会话 GetHistory 仅 6 次：15:40:10/40:48/42:22/49:13/50:41/16:29:48）
  → 走本地读路径 ⇒ 核真值在侧却无回补动作 ⇒ 尾部永久缺席。
  （dirty 读侧判定/竞态的确切原因未达可判定——见 §七 未闭合项；但「未回补」为磁盘实证。）

[放大环3·旁证] 快照合并路径存在冻结写异常（即使回补也可能被降级）
  AgentMessageDataSource.ts:523 `local.blocks = filtered` 对 RTK/immer 冻结对象赋值
  → TypeError「Cannot assign to read only property 'blocks'」→ catch:530「reconcile degraded,
    fallback to history-only」：15:50:42 与 16:29:52 两次 GetHistory 均命中此异常
  ⇒ 历史快照 merge 不可依赖（尾部修复的兜底路径带伤）。
```

**环境背景（非根因，加重观感）**：15:49:31–43 期间桥被外源 checkpoint 洪峰打满（两次 `Transport error` + 15:49:13 `fetch failed`/`kernel-unreachable`），与本会话时间窗重合。

## 四、时间线（磁盘实证，本地时间）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 15:47:37 | 主回合派发 GN-004 task（等待开始，主会话零事件） | 核 DB idx11 |
| 15:49:07 | **看门狗触发**（idleMs=90000, busyWindows=0） | app..36.log |
| 15:49:13 | **看门狗误判 reconcile='completed'** → stream finished；rename 取史失败（fetch failed） | app..36.log |
| 15:49:29-36 | relay 开始交付 idx12~14（视图在场），round_msg_129f030f 建块至 iIjt7 | store createdAt |
| 15:49:38-39 | 人类下钻子会话视图；主视图卸载（unsubscribe 在途） | [DBG-U6] subscribe 15:49:39 |
| **15:49:43** | **主会话 bus 订阅者归零，首帧丢弃；15:49:43→49 累计丢帧 >1000** | `stream chunk dropped` ×6 |
| 15:49:44-50 | 核继续产出 idx15（reasoning/todowrite）+ idx16（reasoning/**终稿 1194 字**/step-finish stop） | 核 DB 时间戳 |
| 15:49:50 | 核回合真实结束（session idle 15:49:53.9 观测） | 核 DB / F20-MIRROR-DIAG |
| 15:50:02 / 05 | 主视图切回×2（插曲：15:50:04 另看 q40d5utdk）；均无快照回补 | subscribe 日志 + 无 GetHistory |
| 15:50:40 | 人类发问「你刚才最后一句的回复是什么」 | 核 DB idx17 |
| 15:50:41 | agent 引用尾句作答（80 字，正常渲染） | 核 DB idx18 / DOM |
| 16:11:44 / 16:29+ | 调查期重挂载与另路活动；store 复核仍 `hasFinalText=false` | store_recheck.json |

## 五、假说证伪（任务 ①~⑥ 逐条）

| # | 假说 | 判定 | 依据 |
|---|---|---|---|
| ① | 流式 delta 丢失/合并丢尾 | **支持（精确化）** | 丢在 bus 的「无订阅者 drop」（非合并）：15:49:43-49 >1000 帧丢弃实证 |
| ② | store 组装截断（messageThunk/turnCoalesce） | 部分否证 | 块从未到达；回合消息分割（129ed0015/129f030f）是 channel 路径换消息的正常行为，非截断 |
| ③ | 渲染层块重键/去重误删尾块（R13C/R13D） | 否证 | 无删除痕迹；尾块从未创建；reconcile 冻结异常属**回补路径**另案（§三-放大环3） |
| ④ | 滚动/虚拟化裁剪 | 否证 | DOM 全域检索无尾文；非虚拟化容器、无裁剪（§2.3） |
| ⑤ | markdown 尾渲染错误 | 否证 | 数据层即无该块，渲染无对象可渲 |
| ⑥ | R14A 迟到终态清理误删内容 | 否证 | 无 TurnConvergenceError 块发生（哨兵未 fire）；R14A 四件（14:14 热载）全程未触发相关路径 |
| ⑦（新发现） | T-01 看门狗提前收敛为尾部走「视图依赖路」的使能条件 | **支持** | §三-使能环1（reconcileTurnState:1456 步误判） |
| ⑧（新发现） | 快照回补路径冻结写异常 | **支持（旁证）** | 15:50:42 / 16:29:52 两次 reconcile degraded（TypeError） |

## 六、器械自检 + 红先证

- **核真值抽取自检**：命中 idx16 消息与 text part（len=1194；首尾片段已打印比对，见 core_truth.json / §2.1）。
- **DOM 抽取自检（两跑制）**：
  - RED/反事实：现网 `两步均已完成` = **false**（缺失事实）；
  - 注入探针（瞬时、即刻移除的 offscreen span，测试后 `absentAfterRemove=true`）：注入后 = **true** ⇒ 抽取器对同一标记有区分力（非恒假器械）；
  - GREEN：`治理侧`（存在样本）= true、锚点 `AgentSessionMessages` 命中 1 节点（末段文本 1312 字已抓取）。
  - 证据：`instrument_selfcheck.json`。
- **store 抽取自检**：25 条消息逐块检索（hasFinalText=false）；抽查块含完整字段指纹（block_raw.json）。

## 七、修复建议（按优先级）

1. **（主因·P0）bus 丢帧不可作为静默终态**——`SessionStreamBus.publish` 无订阅者时除计数外，应对「会话级序列缺口」置 dirty **并**把首个丢帧时刻登记（现 dirty 由 relay publish 后置逻辑承担，实证未促成回补——需复核 dirty 置位/清除与重挂载读侧时序，必要时改为 publish 内同步置位）；渲染层重挂载若「离开期间发生丢帧」必须强制核快照回补（当前 mount sync 未兜住此形）。
2. **（使能环·P0）修 T-01 `reconcileTurnState`**（EurekaAgentService.ts:1455-1456）：`step-finish` 分支仅在**最后一条** assistant 消息上采信，且应读 `finish` 值（`tool-calls` 不算回合结束；对齐 `isKernelTurnComplete:2563` 既有正确口径）。
3. **（放大环·P1）修 `AgentMessageDataSource.ts:523` 冻结写**：改为不可变构造（`{…local, blocks: filtered}` 或以新对象入结果集），消除「快照 merge 降级」。
4. **（防护·P1）主会话视图卸载语义**：若 turn 仍在飞（核 busy / 未收口），卸载不应使 tail 只依赖 channel 订阅；可考虑「离开即 dirty」或对已 settle 但核仍 busy 的会话保留轻量 bus 订阅。
5. **（登记）**环境侧桥洪峰（15:49 段 checkpoint 风暴）另案，与 R14 l2 §六-③ 同源。

## 八、未闭合项

1. **dirty 置位未促成回补的确切原因未达可判定**：relay 代码路径（publish 后置 `dirty.add`）理论上应置位，但三次重挂载零 GetHistory；本调查未能在不重放现场的前提下分离「置位失败 / 读侧竞态 / 清除过早」三态（登记为当前不可判定；修复建议 1 已给双保险方向）。
2. unsubscribe 生效精确次序（主/渲染繁忙所致的 15:49:39→43 数秒延迟）未逐毫秒可判定——窗口结论以首丢帧 15:49:43 为准。
3. 桥洪峰与本缺口的因果权重（加重 vs 无关）仅登记为背景，未做控制实验。
4. 15:47:37「kernel mirror birth registration failed」（子会话登记 insert 失败）出现于本会话窗口，与本缺口有无关联未查（旁项登记）。

## 九、证据路径（均在 `test_reports/f21/r15/m2/`）

- 核真值：`core_truth.json`（19 消息 + idx16 全文）、`m2_part_times.py`（part 级时间）
- store：`store_trial_chain.json`（17 消息链+块）、`store_recheck.json`（16:30 复核）、`block_raw.json`
- DOM：`dom_full_list.json`（主视图抓取/滚动复核）、`dom_after_click.json`、`instrument_selfcheck.json`
- 日志切件：`sessionlog_35_36.txt`（主会话相关 9392 行）、`evidence_log_extract.txt`（关键 73 行：看门狗/丢帧/订阅/GetHistory/degraded）
- 探针脚本：`m2_*.py`（全部只读；无残留进程）

## 十、三方首尾片段比对（摘要）

| 侧 | 尾部应有（核） | 实际 |
|---|---|---|
| 核真值 | …现汇报。…（全文 1194 字）…百分号编码重试成功）。 | 在位（15:49:50.254 落库） |
| store | `blk_text_prt_129f0733…`（1194） | **缺席**（末块 iIjt7，15:49:36） |
| DOM | 同上文本块渲染 | **缺席**；回合文本止于「先上报第 2 步 checkpoint：」+ 工具卡 |
