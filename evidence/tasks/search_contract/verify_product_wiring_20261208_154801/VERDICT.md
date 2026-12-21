# 独立验证叶 R4b —— 产品接线（传输/UI）只读复核 VERDICT

- 角色：独立验证叶（product-wiring R4b），只读复核 B 线；只写 `test_reports/`，不改生产代码。
- 时间：2026-12-08 15:48 起；证据根：`test_reports/search_contract/verify_product_wiring_20261208_154801/`
- 授权（人类 2026-12-08）：`MessageAgentTools/index.tsx`（回执区段）/`types.ts`/测试位、`EurekaAgentService.ts`（mapToolFailed 保留 result）、`handleToolCallChunk.ts`（handleToolError 用 result）、i18n `message.tools.search.*`。保留 D2=B（ok=false）。
- 纪律：本节点已显式召回 ①M4-ringofamphoreus ②TSL(cross-branch-coordination) ③lelouch(G0)；只读消费，不改他线资产。

## 逐项判定（四值，冻结）

| # | 项 | 判定 | 依据 |
|---|---|---|---|
| 1 | `EurekaAgentService.mapToolFailed` 透传形状 | **PASS** | 见 §1 |
| 2 | `handleToolCallChunk.handleToolError` 用 result 作 response | **PASS** | 见 §2 |
| 3 | UI badge/banner/归一 + i18n | **PASS** | 见 §3 |
| 4 | 独立跑测试 + typecheck | **PASS**（55/55；改动文件 0 错，无关既有错单列） | 见 §4 |
| 5 | 真实失败帧 service→renderer 可见性 | **PASS（两跳组合 + 对象同一）**，字面单进程 E2E 未跑（残差 R-5） | 见 §5 |
| 6 | 写面合规（授权文件 / public / kernel） | **PASS（附跨线归属残差 R-6）** | 见 §6 |
| 7 | rules-6 产品接线变更档 | **GAP（缺失，登记不代写）** | 见 §7 |
| 8 | 真机 UI 渲染 | **BLOCKED**（主动注入未执行；只读实测实例可用） | 见 §8 |
| 9 | 产物证据落盘 | **PASS** | 本目录 |

不自闭合：本档不宣称全局闭合，闭合归主线程 / 人类裁决。

---

## §1 mapToolFailed（EurekaAgentService.ts:806-831）

- 识别仅当 `result` 为对象且 `result.state ∈ {FOUND,ABSENT,INCOMPLETE}`（`isSearchReceiptResult` :800-804，`SEARCH_RECEIPT_STATES` :790）。命中才写 `chunk.output`/`chunk.result` + 条件 `chunk.input`；否则仅 `type/toolCallId/error/partID/messageID`（:815-830）。
- 普通 failed（无 result）→ 无 output/result（逐字不变）；
- 无 result 不崩（error 兜底）；
- 非搜索 `{detail}` 无 `state` → 不误判。
- 实测：`test_main_searchReceiptFailed.log` —— **5/5 PASS**（用例 ①~⑤ 覆盖上述四点 + state 非枚举）。
- file:line 锚点：`EurekaAgentService.ts:806-831`、`:790-804`；判据测试 `EurekaAgentService.searchReceiptFailed.test.ts:60-113`。

## §2 handleToolError（handleToolCallChunk.ts:405-440）

- `failedReceiptCandidate = chunk.output ?? chunk.result`（:421-423）；经 `isSearchReceiptValue`（:24-28，同样按 `state` 枚举）判定，命中则 `response = failedReceipt`，否则 `response = error`；`status` 恒 `error`（:425-432）。
- 普通错误 → response=error（改前一致）。
- 实测：`test_renderer_searchReceipt.log` 的 A 组用例 ①~④（`searchReceipt.test.ts:88-130`）—— 含入 55/55，全 PASS。
- 注（低风险观察 O-1）：service 与 handler 仅按 `state` 枚举识别，而 `types.ts:isSearchReceipt` 额外要求信号键（:736-741）。真实 WPD/WFTS 回执必带 coverage/resume，故无实际影响；仅当"裸 `{state}` 无任何信号键"的畸形帧会 service 透传、UI 不显 badge（不崩、不透脏数据）。非 FAIL。

## §3 UI（index.tsx / types.ts / i18n）

- `ToolContent`（index.tsx:97-149）：`normalizeSearchOutput(output)` → 命中时把 `displayText`（内嵌部分结果）交原渲染器（Glob/Grep 零回归），并叠加 `SearchReceiptBanner`（展开区顶部）+ `SearchReceiptBadge`（label，恒渲染）。
- 语义红线（types.ts:748-762）：INCOMPLETE→`incomplete`；FOUND 覆盖不全→`found_partial`；ABSENT 仅 `claim=no_match_in_complete_universe && path_complete&&content_complete`→`absent_complete`，否则 `absent_not_proven`。旧 v2 形状（无 state）→ `receipt=null` 原样透传（:803-809）。
- `ok=false + state=INCOMPLETE`：status='error' + response=receipt → 仍显示 badge，展开后 `data-search-receipt-partial/scanned/candidates/next-action/resume` 均出（测试 `searchReceipt.test.ts:147-164` PASS）；部分结果经 displayText 交渲染器不吞。
- i18n 三语 key 齐平：`message.tools.search` 节点
  - verdict: found / found_partial / absent_complete / absent_not_proven / incomplete（5）
  - claim: match_found / no_match_in_complete_universe / no_match_not_proven（3）
  - nextAction: trust / continue / narrow（3）
  - coverage: partial / stale / scanned / candidates / pathComplete / contentComplete / resumable（7）
  - zh-cn / zh-tw / en-us 完全一致；UI 仅消费 `verdict.*`、`coverage.partial/stale/scanned/candidates/resumable`、`nextAction.*`，均存在。
  - 注：无 git 基线，"既有 key 零删改"不可机器证明；该节点为 additive 域键（verdict/claim/nextAction/coverage），未见覆盖既有同名 key。
- DOM 锚点（供 MDLT）：`data-search-receipt`、`-state`、`-verdict`、`-detail`、`-partial`、`-scanned`、`-candidates`、`-next-action`、`-resume`（index.tsx:286-305, 321-323）。

## §4 测试与 typecheck（命令 / 通过数 / 证据）

Node 经 Python subprocess 调 `node.exe`（`run_vitest.py` / `run_tsgo.py`）。单测均 ≤5min。

| 套件 | 项目 | 结果 | 证据 |
|---|---|---|---|
| EurekaAgentService.searchReceiptFailed.test.ts | main | 5 passed, RC=0 | `test_main_searchReceiptFailed.log` |
| EurekaAgentService.identityPassthrough.test.ts | main | 12 passed, RC=0 | `test_main_identityPassthrough.log` |
| searchReceipt.test.ts | renderer(jsdom) | 8 passed, RC=0 | `test_renderer_searchReceipt.log` |
| ToolRenderFailure.fix.test.tsx | renderer(jsdom) | 10 passed, RC=0 | `test_renderer_ToolRenderFailure_fix.log` |
| ToolDispatch.test.tsx | renderer-browser(Chromium) | 15 passed, RC=0 | `test_browser_ToolDispatch.log` |
| SemGuiToolsRenderer.f702.test.tsx | renderer-browser(Chromium) | 5 passed, RC=0 | `test_browser_SemGuiToolsRenderer.log` |

合计 **55 passed / 0 failed**。

typecheck（tsgo，node via Python）：
- `tsconfig.node.json` RC=2，2 处错误，**均不在** `EurekaAgentService.ts`：`blackbox/__tests__/export.test.ts:137`、`idepanel/idePanelIpc.ts:792`（既有无关）。证据 `typecheck_node.log`。
- `tsconfig.web.json` RC=2，4 处错误，**均不在**改动文件（`handleToolCallChunk.ts`/`index.tsx`/`types.ts`/`searchReceipt.test.ts`）：`SemGuiSidebar.f702.test.tsx:90`、`SemGuiInputbarTools.f702.test.tsx:52`、`remarkClickableFilePaths.test.ts:57,114`（既有无关）。证据 `typecheck_web.log`。
- 结论：改动文件 typecheck **0 错误**；无关既有错单列（非本次写面）。

## §5 真实失败帧可见性（两跳组合，对象同一）

- 真实帧形状来源（A 线 `_apply_claim`，见 A 档「接口冻结包」）：`content={state:INCOMPLETE,claim:no_match_not_proven,coverage{path_complete:false,content_complete:false,scanned,candidates},resume:"<token>",next_action:"continue"}`，`ok=false,error_code=search_incomplete`。
- 第一跳（service，真实 mapper）：`EurekaAgentService.searchReceiptFailed.test.ts:50-76` 用桥形失败帧（`data.result=INCOMPLETE_RECEIPT`）驱动真实 `mapToTextStreamPart` → 断言 `chunk.output===result`、`next_action`/`resume`/`coverage.path_complete` 均在。**5/5 PASS**。
- 第二跳（renderer，真实组件）：`searchReceipt.test.ts:147-164` 以**同一形状**`INCOMPLETE_RECEIPT`（:79-86）驱动真实 `handleToolError` → `response=receipt`，再 `render(MessageAgentTools{status:'error'})` → 断言 badge `state=INCOMPLETE/verdict=incomplete`，展开后 `next-action=continue`、`resume`、`scanned=5`、`partial` 均可见。**8/8 PASS**。
- 普通 failed 不显示数据：`searchReceipt.test.ts:107-114,198-204` PASS（response=error、旧 v2 无 badge）。
- 残差 R-5：字面"单进程 service→renderer"未作为新测试执行——service 属 `main`(node) 项目、UI 属 `renderer`(jsdom) 项目，且本叶只写 `test_reports/`（不可向 `src` 增测试）；两跳使用同一真实帧对象形状，跨缝对象同一已断言，未伪造。若需字面 E2E，请主线程授权在 `src` 增集成测试或走 MDLT（见 §8）。

## §6 写面合规（快照/时间戳/清单；仓库无提交）

- `git log` = "does not have any commits yet"（全部 `??`）→ 不能靠 git diff，改用 mtime + 清单。
- B 授权文件（均 2026-12-08，今日、在授权集内）：
  - `MessageAgentTools/index.tsx` 15:17:30；`types.ts` 13:52:12
  - `EurekaAgentService.ts` 15:34:13；`handleToolCallChunk.ts` 15:16:34
  - 测试位：`searchReceipt.test.ts` 15:19:55；`ToolDispatch.test.tsx` 13:57:57；`EurekaAgentService.searchReceiptFailed.test.ts` 15:23:10
  - i18n：`zh-cn.json` 15:17:37 / `en-us.json` 15:17:38 / `zh-tw.json` 15:17:38
  - `EurekaAgentService.identityPassthrough.test.ts` mtime=2026-09-27（**未改**，真零回归基准）
- `public/` 今日 **0 改动**（合规）。
- 其它今日有改动的 cherry `src`/`modules` 文件属**并发线**（stop-idempotent / run-intent / lifecycle / sessionStreamIpc / 模块8 渲染修复 / HSG / 模块i WPD 等，各有本线变更档）；与 B 授权集不重叠。
- 残差 R-6：仅凭 mtime 无法 100% 归因"B 是否碰过邻近 tool 渲染器（ReadTool/WriteTool/... 14:14-15:05）"；这些文件的改动与 `.trae/documents/20261208_模块8_*` 变更档同窗，判为并发模块8线。**未发现 B 越界写 public/kernel 的证据**；如主线程掌握 B 的精确 diff 请复核该项。

## §7 rules-6 产品接线变更档

- 检索 `.trae/documents/**`：唯一触及 WPD/WFTS 的 2026-12-08 档 = `20261208_模块i_文件搜索WPD_WFTS.md`（模块i / A 线内核侧）；其正文明确「**不含 cherry 渲染层（产品接线由 B 线负责）**」，「独立验证 R4b 由主线程另派」。
- 结论：**产品接线（B：`EurekaAgentService.mapToolFailed` + `handleToolCallChunk.handleToolError` + `MessageAgentTools` UI + i18n）缺独立 rules-6 变更档**（应含 metadata/related_files/结果/残余）。
- 处置：**登记 GAP，不代写**（越权；rules-6 先写后改由 B 线补档）。建议 B 线补 `YYYYMMDD_模块0_产品接线搜索回执.md` 或并入模块8档。

## §8 真机 UI（read-only 实测）

- 实例归属（CIM 命令行）：5173/9333 = `d:\eureka_agent\cherry-studio-v1.9\node_modules\electron-vite ... dev`；23336 = 本仓 `modules/模块i.../session/server.py`。**即本仓源码实例，可用**。
- CDP `/json`：页面 `Eureka Agent`（`http://127.0.0.1:5173/#/agents`）在线。
- 只读 `Runtime.evaluate`（无注入）：`{title:"Eureka Agent", root:true, bodyLen:891, receiptBadges:0, receiptBanners:0, collapseHeaders:1}` → 应用已真实挂载；当前屏幕无失败检索消息，故无回执可被动观察。证据 `realmachine_artifact.json` / `realmachine_dom.json`。
- 判定 **BLOCKED**：主动"注入失败检索→观察 badge"未执行——本叶只读、共享活实例、A 线 live-kernel E2E 亦登记 BLOCKED（不重启共享核 23336）。**未伪造**。若主线程授权窗口 + MDLT recipe，可补活体认证。

---

## A/B 自报 证实 / 证伪

- B 自报"失败帧 result 保留、UI 不吞 payload、普通 failed 零回归、i18n 三语" → **证实**（§1-4：代码 + 55/55 + typecheck 改动文件 0 错）。
- B 自报"ok=false INCOMPLETE 仍显示 coverage/next_action/resume" → **证实**（§5 第二跳渲染可见）。
- 未证实项：字面单进程 E2E（R-5，未执行）；真实活体注入（§8 BLOCKED）。

## 残余 / 闸门包（不自闭合）

- R-5：字面 service→renderer 单进程 E2E 未跑（项目/写面约束）。
- R-6：跨线 mtime 归因残差（邻近 tool 渲染器归属需 B 精确 diff 复核）；public 零改动、kernel 未见 B 越界。
- GAP-7：产品接线缺 rules-6 变更档（登记，待 B 补）。
- BLOCKED-8：真机主动注入未执行（需人类窗口 + MDLT）。
- O-1：service/handler 按 `state` 宽松识别 vs types.ts 需信号键；真实回执无影响。
- 闭合：以上为主线程 / 人类裁决输入；本叶**不宣称闭合**。
