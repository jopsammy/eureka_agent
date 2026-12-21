# F21 R17 收口批 lane V2 证据报告——UI live 验证（D5 两项 / J1 / D6 轻 / R15E 回归）

> 执行 = 2026-10-12 01:27–01:37（本地）· 环境 = dev 31120（01:23:08 就绪）/ vite 5173（pid 36620）/ CDP 9333（pid 23296）/ 核 4096（pid 36412）
> 变更档 = `.trae/documents/20261011_模块8_R17列表刷新与冷挂载历史修复.md`（D5）+ `20261011_模块8_R17活动解除挂核回合完成.md`（J1）+ `20261011_模块8_R15E_子会话首击加载优化.md`（R15E）
> 纪律：§4.16（无窗 / 单跑 deadline ≤290s / 收尾清理）；**未重启 dev/核/桥**；注入限自建 probe 会话（实注 1 次 ≤2）；CDP 手法 = `test_reports/f16_live/e1_cdp_lib.py` connect_page(url_hint='5173')。
> **结论一句话：D5 双项 live 全绿（列表自动刷新 1.08s / 冷挂载拉历史 2.32s、reload 对照 1.17s）；J1 时差 12.6s→0.18s；R15E 子会话演出 +202ms 现形无二重；D6 read UI 无时长显示（如实登记）；红先证两跑 + 器械自检齐备；治理尾链场景未低成本触发（显式登记）。**

---

## 一、修复面落盘核验（执行前）

| 修复 | 文件:行（磁盘实证） | 状态 |
|---|---|---|
| D5-1a 键对齐 | `useCreateDefaultSession.ts:22` `useSessions(agentId, undefined, workspaceKey)` | ✓ |
| D5-1b 列表广播订阅 | `useSessions.ts:78` `onSessionsListChanged?.` | ✓ |
| D5-② 冷挂载单飞 | `sessionFlowIdempotency.ts:171` `runInitialSnapshotSyncOnce` | ✓ |
| J1 改挂 canAbort | `AgentSessionInputbar.tsx:635` `isLoading={canAbort}`（mtime 10/11 23:46:45） | ✓ |

## 二、任务 1：D5-列表自动刷新（PASS）

- **序列**：会话子 tab（15 行基线）→ 点「添加会话」→ 不手动重载轮询。
- **结果**：**1.08s**（≤5s 判据）侧边栏自动出现新条目 `session_1791739781410_5eqbbrudu`（点击 01:29:41.7 / t_appear 01:29:42.83）。
- **核侧对账**：`agents.db` 该行 created `2026-10-11T17:29:41.410Z` 与点击时刻吻合；`agent_session_id=''`（空会话核懒登记——正常）。
- **行为细节（如实登记）**：点击「添加会话」后**视图未切换**到新会话（topic 保持 probe）——列表条目出现为唯一判据，已达成。
- **红先证（两跑）**：RED 反事实 `assert not appeared` ⇒ AssertionError ✓；GREEN `appeared ∧ latency≤5s` ⇒ pass ✓。
- **器械自检**：列表锚命中 15 行（>0）✓；add 按钮 hitOk ✓。
- 证据：`v2_t1_result.json` / `v2_t1_after_add.png`（首行新条目）。

## 三、任务 2：D5-冷挂载拉历史（PASS）

- **冷检查**：`messageIdsByTopic['agent-session:session_1791704410072_9cgynmdvl'] = undefined`（真冷）。
- **主线**（首页 → 智能体 tab → 会话子 tab → 点目标会话）：
  - 核真值对照：目标人类会话 **24 msgs**（5 user + 19 assistant）/ 86 parts / 15 tools。
  - **2.32s 内消息历史出现**（wrapN=5 = 核 5 个 user turn 对应；textLen=1114；截图为完整历史 + 侧栏委派区）。
- **对照 reload 直入**：`Page.reload` → store 全空（topic=null）→ 手动点目标会话 → **1.17s 历史出现**（wrapN=5 / 1114，与主线一致）。
  - 附带观测（如实登记）：reload 后应用**不自动恢复会话**（停于空状态 #/agents），非本批修复面。
- **红先证**：两路均 RED raised + GREEN pass。
- 证据：`v2_t2_result.json` / `v2_t2b_reload.json` / `v2_t2_coldmount.png` / `v2_t2b_reload_view.png`。

## 四、任务 3：J1 活动解除（PASS——主回合路径）

- **注入**：probe 会话（z5mc9sst8）原生 setter + Enter 注入「回复：ok」；安全门双查通过（topic ✓ / `activeSessionIdMap` 指向 probe ✓）。
- **时间线**（epoch ms，同钟域）：
  - send `1791740001058` → pause 0→1 `1791740001260`（+0.2s）→ pause 1→0 `1791740004675`（回合 3.4s）
  - 核 turn completed（DB `message.time.completed`）= `1791740004495`
  - **Δ = pause_off − kernel_completed = +0.18s**（修前 n4 口径 **+12.6s** ⇒ 缩短 ~70×）
- **器械自检**：注入发生性 = 核 msgs 5→7（+user/+assistant，「回复：ok」在库）✓；pause_on 观测 ✓（DOM `svg.lucide-circle-pause`）。
- **红先证**：RED 反事实 `assert delta≥5s` ⇒ raised ✓；GREEN `|delta|≤2.5s` ⇒ pass ✓。
- **未触发项（显式登记）**：本注入为轻消息，全程 spin=0（无 Homura 委派链到场）——**治理尾链全场景（含委派）下 J1 时差留待人类下次实际使用观察**（可对照 `.anchors/` 或下轮 live）。
- 证据：`v2_t3_result.json` / `v2_t3_after.png`（用户「回复：ok」→ eureka「ok」）。

## 五、任务 4：D6 read 显示口径（轻）

- **核真值**：probe 会话 read part `prt_12af9f39e001jelQfx8bbQ9Jdr` start `1791722386472` / end `1791722386560` ⇒ **真实耗时 88ms**。
- **UI 显示**：read 工具块 header = 「read 工具 + 已完成 ✓」（**无任何执行时长**）；展开内容仅输入参数（filePath）；全消息区唯一「用时」字样 = 思考块「已深度思考（用时 0.1 秒）」（非工具耗时）。
- **结论**：**UI 不显示 read 工具执行时长**——如实登记「UI 不显示时长，观感为体感差异」。
- 证据：`v2_t4_result.json` / `v2_t4_read_block.png`。

## 六、任务 5：R15E 子会话加载指示器回归抽查（PASS）

- **序列**：点侧栏 Delegated 区条目「New session - 2026-10-11T12:39:48.803Z」→ 子会话只读视图打开（topic → `fn82t22ub`；「Homura · S2:步1 / 只读视图 / 已完成」）。
- **演出**：**+202ms `data-subagent-loading="true"` 现形**（phrase=`正在加载委派代理…`，≤300ms 判据），随后内容出现（wrapN=2）。
- **无二重指示器**：`subagent-loading × agent-working` 共存采样 = **0**；`subagent-loading × Spin(≥2)` 共存 = **0**（agent-working 全程未出现）。
- 退出回归：返回箭头 → 回 probe 会话（topic 复原）✓。
- 证据：`v2_t5b_result.json` / `v2_t5b_subagent_view.png` / `v2_final2.png`。

## 七、器械自检 + 红先证汇总（§4.13 纪律）

| # | 项 | 结果 |
|---|---|---|
| 1 | DOM 锚命中 >0 | T1 列表 15 行 / T2 消息 wrapN=5 / T3 pause 锚命中 / T5 subagent-loading=1 ✓ |
| 2 | 注入发生性 | T3 核 DB msgs 5→7（含注入文本）✓ |
| 3 | 判据能红（两跑制） | T1/T2/T2b/T3 反事实断言均 raise（`red_counterfactual_raised`）+ 正断言 pass ✓ |
| 4 | 选择器器械红 | 不存在锚 `phantom=0`（负测 0，正测命中，#5）✓ |

## 八、约束遵守与收尾

- §4.16：全部脚本前台运行、无 spawn 子进程（无窗问题为零）；每跑内置 deadline（≤290s）；实际用时 T1 ~3s / T2 ~50s（含 reload 等待 40s）/ T2b ~4s / T3 ~7s / T4 ~3s / T5b ~6s。
- 未重启/未清场 dev/核/桥；注入限自建 probe ≤2 次（实 1 次）；收尾视图回 probe 会话（`v2_final2.png`）。
- 残留登记：T1 新建空会话 `session_1791739781410_5eqbbrudu`（任务要求产物，作为证据保留）；probe 会话 +2 消息（注入产物）。

## 九、文件清单

- 库/工具：`v2_lib.py`（CDP + DOM 探测）/ `v2_kernel.py`（核 DB 计数 + turn 完成轮询）/ `v2_agents_db.py`（cherry 映射）
- 任务脚本：`v2_t1b_list.py` / `v2_t2_coldmount.py` / `v2_t2b_reload.py` / `v2_t3_j1.py` / `v2_t4b_read.py` / `v2_t5b_subagent.py` / `v2_cleanup.py` / `v2_cleanup2.py`
- 结果 JSON：`v2_t1_result.json` / `v2_t2_result.json` / `v2_t2b_reload.json` / `v2_t3_result.json` / `v2_t4_result.json` / `v2_t5b_result.json`
- 截图：`v2_t1_after_add.png` / `v2_t2_coldmount.png` / `v2_t2b_reload_view.png` / `v2_t3_after.png` / `v2_t4_read_block.png` / `v2_t5b_subagent_view.png` / `v2_final2.png`
- 调试留档：`v2_recon.py` / `v2_debug1~8.py`（DOM 结构 recon 过程）

## 十、未闭合项（如实登记）

1. **J1 治理尾链场景**（含 Homura 委派）时差未复现——轻消息无委派链；**待人类下次实际使用观察**。
2. reload 后应用不自动恢复会话（空状态）——既有行为，非本批修复面（登记）。
3. T1 行为细节：点「添加会话」后视图不切换（仅列表条目出现）——如实登记，任务判据已达成。
4. D6 read 显示：UI 不显示执行时长（口径性结论，非缺陷判定——修正与否留人类裁决）。
