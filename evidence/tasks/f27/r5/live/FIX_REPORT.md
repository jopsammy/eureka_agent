# R5 F1 修复报告（真机 P0：树不显示子代理 + 根 bucket=unknown）

> 日期：2026-10-24｜owner：G4（视觉系统组 lead）｜性质：**真实 dev + 真实模型 + 真实 general 子代理**机测发现的 P0 修复 + 同环境复验
> 发现档：`test_reports/f27/r5/live/FINDING.md`（修复前证据 `cluster_tree_no_child.{png,json}`）
> 结论：**F1a / F1b 均已修复并真机复验**；**不宣称 W1-β / R4 闭合**，R5 其余场景仍归 R5。

---

## 一、根因（逐层）

### F1a：根节点 bucket = unknown

- **现象**：根 `session_1792593253893_fwntshddj` 的 `data-cluster-bucket=unknown`（主会话明明活跃）。
- **根因**：`ClusterTreeTrigger.tsx` 的 `stateOf` 对**所有**节点（含根）走
  `subagentStateRegistry.has(id) ? project(id).state : 'unknown'`；主会话不是子代理、不在 registry ⇒ 恒 `unknown`。
- **修复口径**：根**不查**子代理 registry；根活跃 = `runtime.generating || childActive`
  （`childActive` = registry 中仍有 running 的子代理）。两者均为真实观察值。
  - 实测缺口：父回合**等待 task 子代理**时 `runtime.generating` 可能为 `false`（修复前 live 采样：子代理 running 而根 completed），故必须并入 `childActive`。

### F1b：树不显示活动子代理（真因在主进程投影 + 渲染层分类）

- **现象**：委派区显示 `general 正在被委派`，树只有根（`[data-cluster-node]=1`）、`治理 17`、`总节点 0`。
- **诊断结论**（按 FINDING 的三条依次）：
  1. `activeSessionIdMap[agentId]` 与 topic **同一 id**（根 `session_1792593253893_fwntshddj`；blocks topic = `agent-session:<id>`）——**不是** bug。
  2. `mergeDelegatedSessions` **正常**：live IndexedDB 的 11 条 `SubagentMessageBlock` 均带 cherry `childSessionId`（如 `session_1792593260396_i8u4ytwnr`），与 DB 行同 id 空间、正确去重；无 id 的 block-only 仍被显式排除（不可导航，见残余）。
  3. **真因**：`SessionService.listChildSessions` 的 `governance_type` 回落 `row.name`——
     task 子行 name = 任务描述（实测：「执行 sleep 300」「A 运行 sleep 120」…），
     渲染层 `governanceFamilyOf` 见到任意非空 `governance_type` 即判治理（unknown 族）⇒
     **全部 11 个直接子 + 6 个孙代（共 17）= `governance.main` 只余根**。
     证据：`agents.db` 11 子行 `source='delegation'`、`configuration.governanceType` 缺失；
     live dock 展开 17 个成员全在 `unknown` 族，id 与子/孙会话一一对应。
- **双重修复**：
  - 主进程（真因）：legacy 回落**仅**在 name 本身是治理族标签（Geass/Homura/GN-004）时生效；
  - 渲染层（防御）：`sanitizeGovernanceIdentity` 只保留真实治理信号（`source='governance'` 或
    `governance_type ∈ {geass,homura,gn004}`），删除 task 行 name 型假 type；不猜 displayName/role。

---

## 二、改动（file:line）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | `:20-52` 补 `DelegatedSessionItem`/`ClusterStateRead`/`SubagentState`/`normalizeAgentKey` 导入；`:184-196` `rootStateOf()`；`:198-229` `sanitizeGovernanceIdentity()`；`:231-272` `HostClusterTreeInput` + `buildHostClusterTree()`（根 `generating || childActive`；子 `stateOfChild` fail-closed；`identity` = child ?? block.subagent）；`:274-305` `hostGovernanceIdentityOf()` / `hostDetailOf()`；`:330-380` Host 改接（`const { chat, generating }`、`childActive` memo、builder、净化 identity） |
| `cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts` | `:66-77` `legacyGovernanceTypeFromName()`（仅三族标签回落）；`:571-580` `listChildSessions` 的 `governance_type` 不再回落任意 name |
| `.../components/__tests__/R4Integration.r4.test.tsx` | 追加 `R5 F1 真机回归` 3 案（真实 `ChildSessionEntity` + `SubagentMessageBlock` + `mergeDelegatedSessions` + `buildHostClusterTree` + 真实 Panel 渲染） |
| `.../services/agents/services/__tests__/SessionService.test.ts` | 追加 1 案：task 子行（name=任务描述）`governance_type` 必须为 `null`；legacy 治理名回落案保持绿 |

> 未改：`public/**`、内核 `opencode/**`、终止链、`vitest.config.ts`、V10.3 冻结目录；未重启共享核/桥。

---

## 三、RED → GREEN

| 层 | RED | GREEN |
|---|---|---|
| 组件（生产路径） | `test_reports/f27/r5/live/red_f1_component.log`：**3 failed / 5**；`主会话生成中 ⇒ running: expected 'succeeded'`、`业务主树保留 general/root: expected ['…fwntshddj']`、`主画布节点: expected 1 to be 4` | `green_f1_component.log`（3 files / 32）· `green_f1_component2.log`（5/5） |
| 主进程投影 | `test_reports/f27/r5/live/red_main_session_service.log`：**1 failed / 39**；`expected '执行 sleep 300' to be null` | `green_main_session_service.log`：**39/39** |
| 合并批（renderer-browser） | — | `green_merged_final.log`：**20 files / 231 tests passed**（rc 0） |
| 类型 | — | `typecheck_web_final.log` rc 0 · `typecheck_node_final.log` rc 0 |

红先证（两跑制）：组件侧含反事实断言（`expected unknown` / `expected 1 node` / `governanceIds contains general` 均须抛）；
主进程侧以「回滚修复 → 同测试必红 → 恢复 → 绿」实证。

---

## 四、真机复验（同 dev 5173 / CDP 9333 / 真模型 / 真 general 子代理）

**探针通道**：CDP 9333 原始 websocket（`websockets` + `Runtime.evaluate` / `Page.captureScreenshot`）——
playwright `connect_over_cdp` 在本机 15s 超时，按 AGENTS §4.16 规则 6 放弃该路径。
工具：`live/tools/{cdp_eval.py,live_verify_f1.py}`。

**器械自检**：注入用 textarea 原生 setter + `input` + CDP Enter（`typed.valueLen=73`）；注入后
`delegatedText=true`（委派区出现「正在被委派/正在执行子任务」）；`[data-cluster-node]` 命中 > 0；
截图 5 张 + JSON 6 份（`after_fix/`）。

| 观测量 | 修复前（`cluster_tree_no_child.json`） | 修复后（`after_fix/*.json`） |
|---|---|---|
| `[data-cluster-node]` | **1**（仅根） | **19**（根 + 18 子/孙，含新 running general） |
| 根 bucket | **unknown** | **running**（子代理运行中）/ **completed**（空闲采样） |
| 新 general 子代理 | 不存在 | `session_1792818097527_4wluder07` → **bucket running / state running** |
| 治理计数 | **治理 17**（全部子节点被误分） | **治理 0** |
| `[data-gov-node]` | 0 | **0** |
| stats | total **0** | total **18** · running **1** |
| 子节点点击 | — | `focused=session_1792593260396_i8u4ytwnr`、`[data-cluster-card]` 存在、`[data-panel="input"/"output"]` 均存在、`[data-jump-session]` 存在、终止入口存在 |
| 卡片真实源 | — | 「原始任务」显示真实 `block.task`；「给父级的汇报」显示真实 `block.decision`；`耗时/工具量/最后命令` = `—`（无源，未编造） |

证据文件：
- `after_fix/01_prompt_sent.png`（注入）
- `after_fix/02_tree_during_run.png`、`04_tree_running_child2.png`（树：18 子 + running 高亮，HUD `1 运行中 / 治理 0 / 总计 18`）
- `after_fix/03_child_card.png`、`05_child_card.png`（节点卡 + 两收纳 + 跳转）
- `after_fix/live_verify_f1.json`、`probe_tree_running_child2.json`、`click_child.json`、`probe_tree_after_renderer.json`（修复后空闲）
- 修复前：`../cluster_tree_no_child.{png,json}`、`probe_tree_before.json`、`probe_gov_before.json`

---

## 五、残余 / 边界（如实）

1. **主进程改动未热载入当前运行中的 Electron main**（进程启动 12:44，早于改动 13:00；electron-vite 未重启 main）。
   本次真机修复由**渲染层净化**生效（已复验）；主进程投影由 `SessionService.test.ts` 39/39 证明，**下次 dev 启动生效**。
   建议 R5 后续做一次重启后复验（同断言：dock 成员 = 仅显式治理；UI 行为不应变化）。
2. **无 id 的 block-only 条目**（`childSessionId` 为空/未归属）仍**不进主树**——无真实 id 无法成为可导航节点；
   当前被显式过滤（非静默伪造 id）。HUD 尚未单列「未归属 +N」，可作为 R5 信息层增强。
3. **根活跃语义**：`childActive` 使「后台子代理仍在跑」时根显示 running（父回合可能已在后台等待）。
   这是「会话仍有在途工作」的真实投影，不伪造；若未来区分「前台等待 / 后台运行」，需新增主进程活动信号。
4. **布局密度（视觉）**：380 面板下 18 个兄弟节点呈窄列（深度仅 2），属 V10.3 布局观感问题，归 R5 人类审查/后续调优；
   本次未改布局算法。
5. 本轮为**定向真机复验**；R5 全场景 MDLT 脚本套件未跑，R5 其余判据（终止、归档、治理交互、全屏等）仍待 R5。

---

## 六、回退

按下列 hunk 反向恢复即可（无其他文件依赖）：
1. `ClusterTreeTrigger.tsx`：删除 `rootStateOf` / `sanitizeGovernanceIdentity` / `HostClusterTreeInput` /
   `buildHostClusterTree` / `hostGovernanceIdentityOf` / `hostDetailOf`，Host 恢复内联 `buildClusterTree`
   （`stateOf` 全走 registry；identity 未净化）。
2. `SessionService.ts`：`governance_type` 恢复 `deserialized.configuration?.governanceType ?? row.name ?? null`，
   删除 `legacyGovernanceTypeFromName`。
3. 测试：删除 `R4Integration` 的 `R5 F1 真机回归` describe 与 `SessionService.test` 的 R5 F1b 用例。
