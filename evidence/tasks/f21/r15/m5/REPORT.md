# F21 R15 Lane m5 调查报告：子会话「实时性不等价」+「渲染顺序/逻辑」两条链

> 调查者 = lane m5（只读调查，未改产品代码；未重启 dev；未杀任何进程）。
> 样本 = 主 `ses_ed617ed47ffeHvgj2hkqOjYW7w`（cherry `session_1791704410072_9cgynmdvl`）+ 子 C1 `ses_ed6170a07ffeDNwmUamVfwHncT`（出戏点）/ C2 `ses_ed61289c5ffe73KBDEx2i10Ckh`（微调6）/ C3 `ses_ed611860effehgRbFtxi2eIzOv`（GN-004）+ 受控探针子 `ses_ed5ebae6fffef0jM9QO6s6YX5d`（新增，2026-10-11 16:28:57 spawn）。
> 纪律：单次受控注入（LLM 成本人类已豁免）；全部探针带 deadline、无窗、无进程操作；收尾回主视图（`cleanup_log.txt`）。
> 结论置信：链①=因果级（代码定位 + C1 时间线 + 受控对照 live + 三方日志）；链②=因果级（store/kernel/DOM 三方对账 + 受控复现样本 + 遗留物实锤）。

---

## 一、链① 根因：子会话视图「重入冻结」——`exchangeGuard` 的子会话收口语义缺陷

### 1.1 结论（一句话）

**渲染层模块级幂等闸 `exchangeGuard` 在「离开子会话视图」时把仍在运行的子会话标记为「已收口」；再次点入时，除 `text-start / reasoning-start / raw.subagent-start` 之外的**一切帧**（工具三态、text-delta 续流、subagent-finish、message.updated…）被静默丢弃——直到下一个「新起段」帧才恢复。主会话因 `isViewSwitchAway` 豁免 + `user-message` 复位而不受影响 ⇒ 子会话渲染与主会话**结构性不等价**。**

### 1.2 代码链（file:line）

1. **离开子视图 ⇒ markComplete**：`AgentSessionMessages.tsx:461-483` 卸载 cleanup：若 `streamCtrlRef.current` 在场（有开流）⇒ `complete()` + `if (!isViewSwitchAway(sessionId)) exchangeGuard.markComplete(sessionId)`。从子视图返回主视图时 navDigest.mode='main' ⇒ `isViewSwitchAway(child)=false`（`sessionFlowIdempotency.ts:124-126`：仅「主视图因下钻而卸载」豁免）⇒ **每次「看完子会话退出」都把该子会话标记收口**。
2. **重入 ⇒ 白名单外全丢**：`AgentSessionMessages.tsx:419-426` chunk 分支 `exchangeGuard.mayConsumeChunk(sessionId, chunkType, rawType)`；`sessionFlowIdempotency.ts:69-76` —— completed 集合内仅放行 `isNewActivityStart` = `text-start / reasoning-start / raw.subagent-start`（`:44-45`）。
3. **核帧类型 ≠ 白名单**：子会话实际帧来自 `TYPE_MAPPERS`（`EurekaAgentService.ts:631-646`）：`tool-call / tool-result / tool-error / text-delta / reasoning-delta / step-* / raw(message.updated, subagent-finish)` —— 全部**不在白名单**；工具阶段、长文本续流阶段可长时间零「新起段」⇒ 视图长时间冻结。
4. **主会话为何没事**：主视图因下钻卸载时 `isViewSwitchAway(main)=true` ⇒ 不 markComplete；且主会话每次发送都有 `user-message` 复位（`AgentSessionMessages.tsx:368-374`）。子会话总线从不发 `user-message`（`startChildStreamBridge` 仅 publish chunk/complete，`EurekaAgentService.ts:2955-3000`）⇒ 子会话无此复位。

### 1.3 实证

**A. 人类样本 C1（出戏点）时间线（磁盘实证）**：
- 15:41:40 子会话出生（`Governance child session registered`）；GES 侧 1~600 帧无 listener（bridge 建立瞬时）；**bus 侧 15:41:41~15:42:10 `stream chunk dropped` 1→4800**（无人观看，闭视图期间全丢——by design）。
- **首次点入 15:42:01**（`[DBG-U6] ipc subscribe`）→ live 帧立即物化碎片：**孤儿 thinking 块 createdAt=15:42:01.519（=点入后 6ms，铁证：live 帧确实在渲染）**；其内容 = 核 r3 reasoning（16,562 字符）的**中段局部**（偏移 14341 处命中，见 `c1_reasoning_check.txt`）——即点入后捕获的 live 中段续流；GetHistory 快照 15:42:01→15:42:08（**7s**，m4 并行实测同量级 7.3s）。
- 15:42:03 退出（⇒ markComplete(C1)）→ 15:42:05 / 15:42:13 / 15:42:23 多次重入：**此间子会话仍在流式（bus drops 持续到 15:42:10），但视图不再物化任何新块**（C1 孤儿仅 1 块、round 块序=核序——重入窗口内无新增碎块、无新增内容）⇒ 重入后到子会话结束（15:42:10）**全程静默**（该尾部无新起段帧）。

**B. 受控对照探针（2026-10-11 16:2x，单次注入）**：
| 阶段 | 观测 | 证据 |
|---|---|---|
| V1 首次点入（运行中，16:28:57-16:29:07） | **live 正常**：DOM 文本 +86 字符/8s，尾部 `read调用中→read工具已完成×2`（工具实时更新） | `live_dynamic.json` V1；`v2_subscribe_precise.txt`（期间 0 bus drop）|
| 退出（16:29:07） | bus drop 1→800（5s 积压全丢，by design）| 同上 |
| V2 重入（16:29:12-26） | 快照 1s 内落位（len 1271）；DOM 文本-7（近静止）；**核侧该窗口新增 4 条 assistant record（r9-r12，含 reasoning/tool——子会话仍在跑）**；bus 16:29:12-36 无边界跨越 drop ⇒ **帧已投递到渲染层** | `live_dynamic.json`、`child_timeline.txt`、`v2_delivery.txt` |
| V2 内「恢复」现场 | 重入后首个新起段（r9 `reasoning.started`，≈+5s）才解冻，且解冻后的 live 帧物化为**新的孤儿消息** `a8e358ab`（块 createdAt 16:29:18.76/24.94/25.82——**恰好落在 V2 观看窗口内 = 渲染层确曾收到并处理帧**）| `m5_probe_orphan.json` |

**C. 判定**：重入后非「永远死」，而是**「等下一个新起段才恢复」**——符合人类原话「**无法及时**变得实时继续演出」。冻结时长=到下一个 `text-start/reasoning-start` 的距离；工具阶段/长文本续流阶段可为数十秒~全程（C1 即到结束）。

### 1.4 假说证伪（链①）

| 假说 | 判定 | 依据 |
|---|---|---|
| ①事件未订阅 | **否证** | V1/V2 重入均 `ipc subscribe` 成功；V1 实时更新；观看期 bus 无 drop（已投递）|
| ②订阅但被过滤（非活跃会话丢弃） | **部分成立（但主体在渲染层）**：主进程侧无「仅主会话」过滤——子会话帧经 bus 精确投递；**过滤发生在渲染层 `exchangeGuard`** | 1.2 + 1.3B |
| ③读别处 store | **否证** | 视图与管线同 topic（`agent-session:<childId>`）；V1 增长、快照与 store 三方一致 |
| ④渲染顺序键错误 | **链①无关**（见链②）| — |
| ⑤R13D 合并仅主路径生效 | **否证** | `coalesceTurnFragments` 在 `AgentSessionMessages`（主/子共用）执行；探针子视图 round+孤儿确被合并为单一气泡 |

### 1.5 修复建议（链①）

1. **主修（卸载语义）**：`AgentSessionMessages` 卸载时仅在「交换确已收口」才 `markComplete`——现成判据：`streamActiveRef.current === false`（R14C 已维护）或 topic 末条 assistant 状态为终态；仍在运行 ⇒ 不 markComplete（`complete()` 保流 flush 可留）。真收口由 bus `complete` 事件路径（`:427-434`）承担，语义不丢。
2. **辅修（白名单扩面）**：`isNewActivityStart` 增补 `tool-call`（新工具段起）等「新块创建类」帧；`raw.subagent-finish` 可特判为「终态吸收」（当前会被丢，防假静默）。
3. **重入自愈**：子视图挂载时若 guard 已收口但核侧该会话仍 busy（可经既有 `probeKernelBusyFromBridge`/`getGovernanceChildStatus` 探针）⇒ `exchangeGuard.reset(child)`，实现「点开即恢复演出」。
4. **次因（并入）**：重入首拉快照 6-8s 冷窗（m4 域）；R12 补产流自收口 `armReplaySettle`（`messageThunk.ts:3227-3244`）同样 markComplete——嵌套子会话（有孙辈、restored 帧路径）存在「未卸载即自冻结」变体，一并纳入修复面。

---

## 二、链② 根因：「live 碎片」永久残留 + 渲染层拼接语义错位

### 2.1 结论（一句话）

**子会话运行中观看产生的 live 碎片消息（Cherry uuid）在退出后不收敛、不映射（无 kernel_message_map 行）、经 `keptLocal` fail-open 长期留存；`turnCoalesce` 虽是「顺序保留」的拼接合并，但把「时间上属于回合中段/前段的碎片块」**追加到回合末尾**——结论正文之后挂着碎片的「僵尸工具/思考」块，即人类所见「渲染顺序、逻辑明显有点问题」。**

### 2.2 代码链（file:line）

1. **碎片为何留着**：`AgentMessageDataSource.ts:480-528`（UPC 双轨对账）——本地消息不在历史且 `kernel_message_map` 无行 ⇒ `keptLocal` **保留本地**（fail-open）。live 碎片退场时流被 `complete()` 收口、`executePendingRekey` 未及执行/无绑定 ⇒ 无 map 行 ⇒ 永久保留（R13D §1.2-3 同根：`map 键 = stub uuid，查询用 round_/现态 id ✗ 命中`）。
2. **拼接为何错位**：`turnCoalesce.ts:27-57` mergeRun——`blocks` 按**片段数组顺序**拼接（round 在前、碎片在后），随后 `:59-81` 原样输出；**不做跨片段时间序归并**。碎片块携带自身 createdAt（live 时刻），但拼接不看它们。
3. **为何状态僵死**：碎片的工具块状态停在收口时刻（退出后 drop/guard 丢帧）——如探针子的 `read` 块 `status:'pending'`（“调用中”），且快照重拉不覆盖块内状态（history 的对应块在 round 里、碎片块是另一 id）⇒ 僵尸态驻留。
4. **块排序键现状**：`AgentMessageDataSource.ts:447-466` 仅在「历史消息补挂 SUBAGENT 合成块」时按 createdAt 重排——**不覆盖 round+碎片的跨消息块序**；round 内块序 = 核 `orderedParts` 序（正确，三方对账已证）。

### 2.3 实证（三方对账 + 受控样本）

**A. 核真值 vs store vs DOM 块序（C1/C2/C3，已完成会话）**：
- C1 核 3 条 assistant record（thinking/text/read 交错）→ store round 7 块 `thinking|main_text|tool|thinking|tool|thinking|main_text` → **与核序一致**；DOM 气泡文本序 `text#1→tool→tool→已深度思考→正文`（短思考被近空阈值隐藏，可见部分与核序一致）。
- C2（18 块）/ C3（28 块）同法对账一致 —— **round 内块序无错**（`m5_compare.py`、`parts_order.txt`、`m5_store_probe.json`）。
- 结论：错不在「排序键」，在**碎片未归位**。

**B. 受控探针子（live 路径实锤）**：
- store：`[user, round(27 块，尾=最终总结 main_text), 孤儿 a8e358ab(3 块)]`；孤儿块时间 16:29:18/24/25 **早于** round 尾部块（16:29:35/37）——即**碎片本属回合中段，却被拼到末尾**。
- DOM（重开视图后）：assistant 气泡文本尾部 = `…结论正文…（Read 工具复核中文正常）。` 之后**再挂一条「read 调用中」僵尸工具**（pending 态、不消失）——`m5_probe_tail.json`、`m5_probe_child_tail.json`、`probe_child_view_log.txt`、`probe_orphan_log.txt`。
- 人类可见性：该僵尸标签在结论之后 = 典型的「顺序/逻辑」观感缺陷；C1 样本同源（孤儿为近空思考被隐藏，探针样本因含工具块而**显形**）。

**C. 主会话同类残留**：MAIN topic 现存 17 消息（应为 ~9-10）：**2 条 round 拆裂**（`round_msg_129ed0015`+`round_msg_129f030ff`，同回合）+ **8 条 `unknown` 孤儿 carrier**（`b6347b64/4c757758/78de5ec5/6e3a9b1b/849b68cc/a52238c7/9ebf2954/f540b227`）。当前经 coalesce 掩盖（相邻 assistant 合并）；一旦碎片与宿主被非 assistant 消息隔开即复现「两次会话」多气泡（R13D 已登记的形态家族）。

### 2.4 假说证伪（链②）

| 假说 | 判定 | 依据 |
|---|---|---|
| ④渲染顺序键错误 | **否证（round 内）**；缺陷在「碎片拼接顺序 + 碎片状态陈旧」 | 2.3A/B |
| ⑤R13D 合并仅主路径生效 | **否证**（主/子共用，探针子视图确合并）；但合并的**拼接语义**放大了碎片错位 | `turnCoalesce.ts` 共用 + 探针 |
| 与 R13C 交叉 | R13C=呈现层同 id 去重（`Blocks/index.tsx:201-230`），与碎片宿主问题正交；未发现新回归 | 代码审读 + 样本 |

### 2.5 修复建议（链②）

1. **拼接层（渲染层最小改）**：`mergeRun` 合并时按**块 createdAt 全局稳定排序**（同 createdAt 保片段内原序）——碎片块自动归位到回合时间线正确位置（探针样本的 16:29:18-25 块将回到中段），同时消除「结论后挂僵尸」。
   - 附：对碎片块中「pending 且宿主为历史已覆盖工具」的僵尸态，可视历史权威降级（或注册快照覆盖勾稽）。
2. **数据层（承重，归 Lane C 面）**：`AgentMessageDataSource` keptLocal 判定增补「同 topic 同回合 assistant 碎片在历史已有对应内容（round 覆盖）⇒ 剥离」，或补「退出重入时对已有 round 的 stub→round 归属映射」（UPC rekey 扩展：无内核 record 绑定的 live 碎片在快照对齐时归并/剔除）。R13D §5.3 已登记同域：`keptLocal 键空间错位` / `BlockManager 逐实例 rekey` / `挂载期快照 REPLACE 与 live 流并行`——本批证据把「渲染层拼接错位」单列为可独立修复项。
3. **主线影响登记**：MAIN 的 8 条 unknown 孤儿应随同一修复收敛（其来源=R12B 补产展示流物化残留，R13C 残余 R1 同域）。

---

## 三、器械自检 / 红先证

- **观测动作发生性（C-2-1）**：DOM 类——委派条目 `data-delegation-key` 命中 4/4、`[data-nav-mode]` main↔subagent 翻转逐次验证；注入类——注入后 8s 内视图增长（inject verified=true）；进程类——未做进程操作（零变更）。探针子 14 条 record 核侧检索到（注入内容可溯源）。
- **判据能红（C-2-2 精神）**：文本长度判据在 V1 显示正增长（+86）/退出窗口 bus drop 正计数——即判据对「无更新/未投递」有区分力；链②错位判据以「块 createdAt 与渲染位置矛盾」直接证据给出（探针样本块时间戳早于 round 尾块却渲染在其后），无需恒真型布尔判据。**残余不确定性**：V2 窗口内「首个解冻时刻」为推断（代码白名单 + 孤儿块时间线 + drop 统计交叉），未做逐帧录屏。

## 四、未闭合项

1. 未直接读取运行期 `exchangeGuard` 内部状态（推断链=代码 + 行为 + 日志；单测层可直接复算 `mayConsumeChunk` 语义）。
2. V2 冻结以「未跨 200 边界 drop + 孤儿块窗口内生成」论证「已投递而未渲染」；边界粒度下无法给 0-drop 的绝对断语（强推但非逐帧）。
3. 主进程侧首拉快照 6-8s 冷窗（m4 lane 域）与 R12 补产流自收口 markComplete（嵌套场景）未在本批做独立活测。
4. 修复未实施（守令：只读调查）；修复需同步调整既有护栏测试（`G-D_self` 族/`SubagentNestedRetention` 等把现行为当预期之处）。
5. 共享 dev 实例期间他路 UI 状态波动（16:19-16:34 间 nav 曾被外部切走两次）；本 lane 未造成破坏，但该面登录为环境噪声。

## 五、证据索引（本目录）

| 用途 | 文件 |
|---|---|
| 链①日志三扫（sessions/订阅/drop 边界）| `m5_log_scan.py`..`m5_log_scan5_result.txt`、`v2_subscribe_precise.txt` |
| 核真值 dump（消息/part 序）| `m5_kernel_dump.py`、`kernel_truth.json`、`kernel_parts_full.json`、`parts_order.txt` |
| 渲染 store dump 与对账 | `m5_store_probe.json`、`m5_compare.py`、`compare_result.txt`、`createdat_probe.txt`、`orphan_probe.txt` |
| C1 子视图 DOM 结构 | `m5_c1_child_dom.json`、`m5_c1_tree.json`、`c1_dom_text.txt`、`drill_c1_log.txt` |
| 受控对照（V1/V2）| `m5_live_dynamic.py`、`live_dynamic.json`、`live_dynamic_log.txt`、`live_dynamic_kernel.txt`、`child_timeline.txt`、`v2_delivery.txt` |
| 探针子孤儿/僵尸实锤 | `m5_probe_child_view.json`、`m5_probe_tail.json`、`m5_probe_orphan.json`、`probe_orphan_log.txt`、`probe_child_notes.md` |
| C1 孤儿内容与核 reasoning 溯源 | `c1_reasoning_check.txt` |
| 收尾 | `cleanup_log.txt` |
