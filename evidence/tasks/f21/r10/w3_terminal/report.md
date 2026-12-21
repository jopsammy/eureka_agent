# F21 R10 W3 —— 终端聚合会话隔离与收纳（#2）证据报告

> 日期：2026-10-08 01:15 ~ 02:10（+08）· 执行：W3 修复 subagent · 载体：隔离实例 **dev-140**（offset=140；vite 5313 / cdp 9473 / api 23473；共享核 4096 + 共享桥 8770 attach；`--no-kill`）。
> 变更档：`.trae/documents/20261008_模块8_终端聚合会话隔离与收纳.md`（s0401 判定：工程交接锚点/免检通行区 → ALLOWED）。
> 案卷位置：`test_reports/f21/r10/w3_terminal/`（本报告 + presnap/ + red/ + green/ + live/ + scripts/）。

## 1. 方案要点（已实现）

1. **归属投影（module8 纯函数）**：`buildTerminalScope(session, childSessions)`（根核 id=sessions.agent_session_id + 子链 BFS 序）+ `organizeTerminalBuckets(buckets, scope)`（self=根组前置+子链序；others=活跃度降序 latestSeq desc；unknown=无 scope 平铺降级）；`sessionColor` 稳定哈希 8 色板；组视图含 `defaultCollapsed`（self/child=false；other=true）。
2. **UI（IdeTerminalTabs）**：有 scope → 「本会话（含子会话）」分区（默认展开）+「其他会话」分区（组默认折叠、组头=色标+kind 标签+会话名+短 id+计数、点击折叠/展开、折叠态入 store 记忆）；无 scope → 原平铺逐字节兼容。锚点：`ide-panel-terminal-section[data-kind]`、组 `data-kind|data-collapsed|data-color|data-count`、`ide-panel-terminal-group-header`。
3. **激活回退**：`resolveActiveTerminalKey(activeKey, buckets, sessionChain?)`——无有效选定时优先本会话链最新桶（旧 2 参行为不变）。
4. **宿主注入（cherry 薄挂点，additive）**：`deps.useChildSessions`（透传 `useChildSessions` 全子树 hook）+ `AgentSessionEntitySchema` 增 `agent_session_id`（服务端全行本已在网、此前 zod 剥离；nullable optional 不毒化旧行）。
5. **契约零变更**（ide_panel 1.1.0 帧结构/序列化不动）；store 新增 `terminalGroupCollapsed` 纯 UI 态。

## 2. 通道 A（机械化测试）

| 项 | 数字 | 证据 |
|---|---|---|
| 新测试 RED（改前两跑制第一跑） | **10 failed / 2 passed**（2 pass=器械自检+旧 helper 兼容锚） | `red/red_unit_pre.txt` |
| 新测试 GREEN | **12/12**（`w3TerminalScope.logic.test.ts` 6 + `w3TerminalScope.ui.test.tsx` 6） | `green/green_unit_2.txt` |
| module8 全量回归（含并发流新增 30 文件） | **30 文件 / 239 tests 全绿** | `green/green_regression_final.txt` |
| module8 typecheck | **rc=0** | `green/typecheck_module8_final.txt` |
| cherry renderer-browser（IdePanel / IdePanelBatch3 / E7Adversarial / useChildSessions） | **4 文件 / 32 tests 全绿** | `green/cherry_idepanel_final.txt` |
| cherry renderer `agent.test.ts`（schema 变更面） | **15/15 全绿** | `green/cherry_agent_api.txt` |
| dist 重建 | rc=0；新锚点 `ide-panel-terminal-section`/`group-header` 在位 | `green/build_dist_final2.txt` + `post_snapshot_sha256.json` |

**附带修复（测试侧，非产品面）**：`IdePanelBatch3.test.tsx` 终端用例陈旧引用假红——B1 起 `MemoTerminal key=resolvedTerminalKey` 首帧重挂载，挂载前捕获节点成脱离节点（空态恒读）；改为 waitFor 内重取节点（注释留痕）。该红与 W3 产品面因果无关（归因链：B1 引入 key 重挂载 > 用例 2026-09-24 未同步）。

## 3. 通道 B（dev-140 CDP 机械活测）

### 3.1 触发与器械自检（I7）

- 触发通道：**API 直发回合**（页面上下文 `POST /v1/agents/:id/sessions/:sid/messages` 全 SSE 读到收口——与 UI 同端点同载荷；**UI textarea 输入路径在本实例当前源码态 400**，见 §4 发现①，故注册为回退触发通道）。回合真实驱动：核会话出生 + bash/task 工具 completed + GES 事件 → 渲染层终端分桶（核侧 needle 闭环全命中）。
- I7：端口 owner 对照（dev-140 三口 + baseline 五口 + dev-100 三口）**全程零漂移**（`baseline_survived=true`，`baseline_owner_drift` 空）；观测窗内 `timeOrigin` 恒定（reload 换 bundle 一步为受控操作，记录在案）；DOM 锚点命中（panel/tabs≥1）；核侧 needle（A2/C2/B2 三 marker）命中。
- **schema 能力自检**：served `types/agent.ts`/`idePanelHost.ts` 含新字段/注入（cache-disabled goto 后），`client.getSession` 运行期解析保留 `agent_session_id`（活体直测）。

### 3.2 结果（最终清洁构建，02:04~02:09）

| # | 判据 | 结果 | 证据要点 |
|---|---|---|---|
| G1 | self + others 分区锚在场（含计数） | **绿** | self count=2 / others count=2 |
| G2 | 本会话根组 `kind=self`、默认展开、色标 | **绿** | `ses_ee875e285...` / collapsed=false / #eb2f96 / 头「本会话 W3POST-S3-…」 |
| G3 | 子会话组 `kind=child`（本会话链囊括） | **绿** | 子核 `ses_ee875c81f...`（DB 行 parent=S3，核侧 needle 命中）/ 头「子会话 执行一条 bash 命令」 |
| G4 | 其他会话组 `kind=other`、默认折叠、色标、tab 不渲染 | **绿** | `ses_ee87264f6...` / collapsed=true / #2f54eb / tabCount=0 / 头「其他会话 New session …」 |
| G5 | 激活回退优先本会话链（其他会话不抢占） | **绿** | active=子会话链桶；S4（更晚开桶）未被抢占 |
| G6 | other 组头点击展开（tab 出现）→ 再点折叠（往返幂等） | **绿** | expand tabs=1 → re-collapse tabs=0 |
| RED① | other 组「未折叠」反事实 → AssertionError | **红先证成立** | 3/3 raised |
| RED② | active「属于其他会话」反事实 → AssertionError | 同上 | |
| RED③ | 「无分区锚」反事实 → AssertionError | 同上 | |

帧：`live/frames/w3_post_final.png`（分区+折叠态全貌）、`w3_post_other_expanded.png`（other 展开态）、`w3_pre_final.png`（降级平铺对照）。
JSON：`live/w3_ab_postfix.json`（终态全量）、`live/w3_ab_summary.json`、`live/w3_ab_prefix.json`（降级路径）、`live/w3_debug_scope_at_end.json` 等。

### 3.3 降级路径对照（live prefix 段）

页面 HMR 已热换新模块、cherry schema 未热换时实况：**scope=null → 平铺 unknown 组（无分区、无回归）**——活体验证向后兼容降级路径（`w3_ab_prefix.json`）。

## 4. 新发现（登记，不属 W3 改动面）

1. **UI 输入路径 400（阻断级观感）**：dev-140 上 textarea+Enter 发送 → 回合失败卡「Validation failed: content」——`createAgentMessageStream` POST body content 为空（`getMainTextContent(userMessageEntity)` 空值链）。两次复现（01:32/01:37）；涉 W4/#3-#4 或并行流在写代码面；W3 以 API 直发绕行完成活测。**建议 W4/W1 复核**（与人类 #1「点了半天不给反应」可能同源）。
2. **全新浅隔离实例 eureka agent `model=''`** → 建会话 400「Model is required」；须 PATCH（或走 seed 迁移）。本活测已以 `deepseek:deepseek-flash` PATCH 自愈（`live/w3_patch_model.json`）。
3. **渲染层 `runtime.apiServerActualPort` 为 null**（dev-140 首启实例）——消费方（useAgentClient 等）回退配置口 23473 可用；机械探针须显式注入口径（谱值）方可建会话。
4. **`agent_session_id` 映射晚落库**：新会话回合收口后才写 sessions 表；面板 SWR 首读缓存空值 → scope=null 降级平铺；**愈合 = SWR revalidateOnFocus（人类切窗/重开面板常态）**，机械等价语法 `window.dispatchEvent(new Event('focus'))`（本活测采用，`pre_focus_scope_dbg{scope:null}`→`post_focus_scope_dbg{scope:{root,children:3}}` 留痕）。残余：首读窗口内无归属分区（自动愈合，无数据丢失）。
5. **HMR/缓存陷阱（器械教训）**：vite dev 对 dist 变更可热换模块（timeOrigin 不变）→ 预置「改前基线」可能被静默换掉；模块加载有 304 陈旧风险，须 `Network.setCacheDisabled + goto(?cb=)`；vite root=cherry `src/renderer`（模块 URL `/src/types/agent.ts`）。
6. **实例机关**：全新实例展示 onboarding（须人类同款「跳过引导」）；GES 依赖共享桥 `/api/event`（本次观测到桥 SSE 池饱和窗口，01:17-01:25 GES 连不上；01:25:30 自愈——与 R10 #1 域相邻，W1 归因范围）。

## 5. 残余 / 当前不可判定

- **子会话腿**：活体已验证（G3 绿，task 子会话终端归入 self 分区；多级下探时 active 可落在孙辈——属链内）。更极端「跨多级 + 混合治理子会话」未穷举（判定：已闭合最小面）。
- **改前 DOM 基线**：模块被 HMR 热换后无法回采旧组件实况（登记；改前证据 = 单元 RED + 代码链勘察 + 人类复现报告 + 降级平铺实况）。
- **大数收纳极端态**（>50 桶淘汰 × 多会话）未做专项压测（机制：分区折叠+计数+每桶 ring；判定：设计面已覆盖，极端态未测）。
- 外因两件（§4-1/§4-2）不属 W3 面，未修。

## 6. 变更清单（改后 SHA256 见 post_snapshot_sha256.json）

- module8：`src/idePanelStore.ts`、`src/IdeTerminalTabs.tsx`、`src/IdePanel.tsx`、`src/deps.ts`、`src/__tests__/w3TerminalScope.logic.test.ts`、`src/__tests__/w3TerminalScope.ui.test.tsx`、`dist/**`（重建 02:04，含并发流 W4 当时在盘的 IdePanel 变更——W7 统一重建为准）。
- cherry：`src/renderer/src/types/agent.ts`（+agent_session_id）、`src/renderer/src/pages/agents/idePanelHost.ts`（注入 useChildSessions）、`.../idepanel/__tests__/IdePanelBatch3.test.tsx`（测试侧修复）。
- 共享文件纪律：改动前逐文件比对初始 SHA256（无并发冲突检测点均 SAME）；IdePanel.tsx 与 W4 并发改动**并存**（我的 hunk 位于 111-120/394-404/717-723 区，W4 的 diff 预览 hunk 未触碰）；调试插桩已撤除（SHA 复原 05F7994F… 逐字节核对）。

## 7. craft 候选（待 W7 §11.3 通道，不在本批入册）

1. 页面上下文 API 直发回合触发法（UI 发送链故障时的等效触发通道）[实现内通用]。
2. vite dev `Network.setCacheDisabled + goto(?cb=)` 防 304 陈旧模块法 [实现内通用]。
3. HMR 热换 dist 会静默摧毁「改前 A/B 基线」——A/B 活测须先冻基线后换 build [实现内通用]。
4. SWR revalidateOnFocus 机械愈合语法（映射晚落库场景）[实现内通用]。
5. React fiber hook 链勘察法（无插桩读面板实际输入）[本实例]。
