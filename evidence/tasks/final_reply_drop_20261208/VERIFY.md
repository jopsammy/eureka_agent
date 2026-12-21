# VERIFY —— 最终回复漏吐（偶发）修复 · 独立验证叶

> 角色：verify leaf（独立验证叶）。不采信实现者自述；以源码、真实 store、测试复跑、独立脚本为准。
> 权限边界：只写本目录证据；未改产品/测试/变更文档/current-note；未重启、未杀共享核桥；未 git；未发送 prompt。
> 观测时点：2026-12-08 约 19:36–19:46（本地）；被测栈 = dev-default，CDP 9333，vite 5173。

## 分项结论总表

| 项 | 结论 | 一句话 |
|---|---|---|
| A 独立红先证 | **PASS** | 独立脚本复刻旧逻辑 + 对 git HEAD / 改前快照交叉核验，三条 RED 全部成立；新逻辑 GREEN |
| B 测试复跑 | **PASS** | main 62 passed / 7 skipped / 0 failed；renderer 22 passed / 0 failed；新测逐条执行通过 |
| C 代码审查 | **PASS（带 3 条残余风险）** | 四处修复语义正确、add-only 保持旧形；grace 仅覆盖 step.ended(finish=stop)，其它终态路径可绕过 |
| D 真实 store 证据 | **PASS** | store 存在目标会话；seq103/104 对应 round 已以历史快照形态落 store（main_text 1381）；可解释 live vs 历史 |
| E 部署态 | **PASS（当前栈）** | main 产物 19:30:58 已含修复、进程 19:31 启动晚于源 mtime；renderer dev server 现服修复后模块 |
| F 三值残余 | 见下 | 120ms 足够性=UNDECIDABLE；>120ms 迟到=残余风险；真 UI 复现=未做 |

---

## A. 独立红先证（不跑实现者测试）

脚本：`red_proof.js`（纯 Node，无产品依赖）→ 输出 `red_proof_output.txt`。做法：脚本内**复刻旧逻辑**并断言红，同时**读取真实源码**（当前文件 + 改前 git HEAD / 改前快照）交叉核验，不只复跑实现者用例。

关键输出（全部 PASS，RC=0）：

```
== A. mapTextEnd ==
old chunk: {"type":"text-end","id":"p1","messageID":"m1"}
new chunk: {"type":"text-end","id":"p1","messageID":"m1","text":"最终回复"}
PASS A-RED(old): ended.data.text dropped -> no text key
PASS A-GREEN(new): text carried
PASS A add-only: empty/missing text keeps old shape (no text key)
PASS A-source current mapTextEnd consumes fieldOf(text)
PASS A-source pre-fix snapshot mapTextEnd has NO text consumption

== B. Adapter text-end (no delta: final.text === "") ==
old TEXT_COMPLETE: {"type":"TEXT_COMPLETE","text":""}
new TEXT_COMPLETE: {"type":"TEXT_COMPLETE","text":"","providerMetadata":{"text":{"value":"最终回复"}}}
PASS B-RED(old): providerMetadata.text.value absent
PASS B-GREEN(new): providerMetadata.text.value === full
PASS B add-only: no chunk.text -> no providerMetadata.text

== C. finalizeMainText part text ==
PASS C-RED(old): empty finalText + authoritative pm -> empty content
PASS C-GREEN(new): authoritative pm wins -> full
PASS C fallback: no pm -> finalText

== D. turn listener: late text after step.ended (50ms) ==
old emitted: ["finish","complete","DROPPED(settled):session.next.text.ended"]
new emitted: ["text-end:最终回复","finish","complete"]
PASS D-RED(old): late text DROPPED(settled)
PASS D-GREEN(new): late text-end delivered
PASS D-GREEN(new): finish before complete
==== SUMMARY: ALL RED/GREEN CHECKS AS EXPECTED ====
```

改前逻辑来源（非实现者自述）：
- `mapTextEnd` 旧形取自改前快照 `test_reports/search_capability/product_wiring/snapshots/node3_20261208T151507Z/.../EurekaAgentService.ts`（该快照无 `TURN_SETTLE_GRACE_MS`，时间 13:36 早于修复档 19:27），其 `mapTextEnd` 仅产出 `type/id/messageID`，无 `text`。
- Adapter / textCallbacks 旧形取自 **git HEAD**：
  - HEAD adapter：`text: (chunk.providerMetadata?.text?.value as string) ?? final.text ?? ''`（无 `chunk.text` 消费）。
  - HEAD textCallbacks `onTextComplete`：`changes = { content: finalText, ... }`（空 finalText 即写空，忽略 providerMetadata 权威文本）。

结论：A **PASS**——红先证独立成立，不依赖实现者测试。

---

## B. 测试复跑（结果 + 命令 + 计数）

执行器：`run_vitest.py`（Python subprocess → `node.exe node_modules/vitest/vitest.mjs`，无窗旗标；每轮 <5min）。

### B.1 main（9 文件）
命令（cwd = `cherry-studio-v1.9`）：
`... run --project main <textEndCarry timing d5FrameMapping d5LiveMapping identityPassthrough d10SettledReconcile SessionMessageService.{terminalSynthesis,persist,e1e2abort}>`

结果（`main_summary.txt`）：
```
Test Files  7 passed | 2 skipped (9)
     Tests  62 passed | 7 skipped (69)
  Duration  13.96s
```
- 2 个整文件 skip = `d5FrameMapping`(5) + `d5LiveMapping`(2)，**既有环境门控**（`D5_FRAMES_JSON`/`D5_LIVE_FRAMES` 未设 → `it.skipIf`/env 判据），非本次引入。
- 新用例逐条执行（`main_new_verbose_summary.txt`）：textEndCarry 3/3 ✓；timing「最终回复漏吐 D」1/1 ✓（三者旧计数下 timing 全套通过）。

### B.2 renderer（4 文件）
命令：`... run --project renderer <AiSdkToChunkAdapter.textEnd AiSdkToChunkAdapter.test textCallbacks.authoritativeEnd textCallbacks.complete>`

结果（`renderer_summary.txt`）：
```
Test Files  4 passed (4)
     Tests  22 passed (22)
  Duration  2.68s
```
- 新用例逐条（`renderer_new_verbose_summary.txt`）：adapter.textEnd 3/3 ✓；authoritativeEnd 4/4 ✓。
- `AiSdkToChunkAdapter.test` / `textCallbacks.complete` 既有回归全绿，未放宽断言。

结论：B **PASS**；本次无 failed（无新增、也无暴露预存在 failed）。

---

## C. 独立代码审查

### C.1 mapTextEnd（主进程）
`EurekaAgentService.ts:672-687`：`const text = asString(fieldOf(event,'text'))`，仅 `...(text ? {text} : {})`。
- **旧形保持**：缺失/空字符串不产出 `text` 键（add-only，无伪造）。✓
- `fieldOf` 读 `event.data.<name>`（`dataOf` 优先），与 A3 ended `data.text` 对齐。✓
- 备注（非缺陷）：`asString` 对纯空白字符串视为有值，会透传 1 个空白 `text`；不构成"伪造"，可忽略。

### C.2 Adapter text-end（渲染层）
`AiSdkToChunkAdapter.ts:282-310`：仅当 `typeof chunk.text==='string' && length>0` 才写 `providerMetadata.text.value`；`TEXT_COMPLETE.text` 改为 `final.text ?? ''`（旧路径）。✓
- **影响面核验**：`ChunkType.TEXT_COMPLETE` 消费方仅 2 处——`StreamProcessingService`（透传 `data.text`+`data.providerMetadata` 给 `onTextComplete`）与 `TranslateService`（只用累积 delta、忽略 `TEXT_COMPLETE.text`）。无其它消费者依赖旧 `TEXT_COMPLETE.text=providerMetadata.text.value` 的兜底；且 `providerMetadata` 仍原样透传，textCallbacks 走权威分支可恢复。✓
- 其它 chunk 不受影响（修改仅在 `case 'text-end'` 内）。✓

### C.3 finalizeMainText 权威分支（渲染层）
`textCallbacks.ts:159-205`：`authoritativeText = 非空 providerMetadata.text.value`，`partText = authoritativeText || slicePartText(finalText)`。
- 只在非空时取权威全文，跳过 `slicePartText`（避免多段基线误切）；缺失回退现状逐字不变。✓
- 现有守卫保留：`if (partText) content=partText else if(!existingContent) content=''`（空权威+已有正文不清空）。✓
- 状态/基线不受影响：仍 `status=SUCCESS`、`partContentBaseLength=0`、`mainTextBlockId` identity guard 保留。✓
- 只影响该 part 内容，不改空内容守卫/多段/状态语义。✓

### C.4 settle grace（主进程）
`EurekaAgentService.ts:147`（默认 120，env 可覆盖）；`2139-2363`（定时器 + settle 分支）。
- 仅 `event.type==='session.next.step.ended' && asString(finish,'stop')==='stop'` 进入宽限；error/step.failed/abort 不加宽限（`onAbort`/`settleReject` 立即清定时器并收口）。✓
- 无永久悬挂：定时器总会 fire；`settleResolve`/`settleReject`/`onAbort`/`unsubscribe` 均 `clearSettleGrace`；定时器回调内 `if(settled) return`。✓
- 无重复 settle/finish：`settleGraceTimer` 存在时重复终态 `return`；`settled` 单写。✓
- 与 `subagent-start` 登记逻辑一致：宽限内 `settled=false` → 走正常 `handleSubagentStart`；settle 后走 `DROPPED(settled)+reconcileSubagentStart`。✓
- env 覆盖：`Number(env ?? 120)`；**风险**：非法值/负数可致 `setTimeout(NaN|负)=立即`，未做 clamp（低危，env 属受信运行配置）。

**残余风险（不阻断，须登记）**：
1. **grace 仅覆盖 `step.ended(finish=stop)`**。`isTurnComplete` 另在 `mirrorTerminalEventOf(event)!==null`（如 `session.terminal` 等非合成终态）与 `step.failed`/legacy idle 时判定完成；这些路径**不经过宽限**，若其先于迟到 text 到达，仍可 `settled` 后 DROP。→ 见 F。
2. 宽限窗口内若到达**第二个非 step.ended 的终态**（非合成镜像事件），会走 2332-2338 立即 `settleResolve`，提前结束宽限；极端时序仍有丢帧可能。
3. `finish` 缺失时以默认 `'stop'` 处理而进入宽限（对正常完成无害，但语义上"缺字段=stop"属宽松默认）。

### C.5 写面审计
- 修复相关 hunk **仅**出现在声称的 3 个产品文件与 4 个测试文件；其中：
  - `mapTextEnd` 仅加 `text` 透传；`subscribeTurn` 仅加 `TURN_SETTLE_GRACE_MS` + 定时器分支。
  - adapter 的 `case 'text-end'`；textCallbacks 的 `authoritativeText` 分支。
- **禁止面未见本次写入**：`public/schema/CHANGELOG.md` 最新 mtime 18:52（早于修复 19:20–19:27 写窗）；`.eureka/rules` 12/7；`.trae/rules` 10/15；根 `AGENTS.md` 12/4；`current-note.md` 19:35（主线 closeout，非本叶）；`modules/模块0/u0_http_bridge.py` 18:28；`modules/模块i` 仅运行期 `data/*.db-wal`、`bridge.log` 活动（非源）。
- **归属警示**：工作树高度脏（大量他任务未提交改动）。`AiSdkToChunkAdapter.ts` / `textCallbacks.ts` 的 git diff 除本修复外还含**与本次无关的既有未提交 hunk**（`AgentRawValue` 改名、opencode token 统计、reasoning 分段复位、T9-B.5 块状态机等）。这些**不是本修复声称范围**，但**无法仅凭 git 排除**是否被本叶顺手改动；建议主线以"文件级 mtime + 变更档区段声明"为准复核。→ 记为写面归因 caveat（不影响功能正确性判定）。

结论：C **PASS（带残余风险 1/2/3 + 归因 caveat）**。

---

## D. 真实 store 证据复核（只读，未发 prompt）

### D.1 truth DB（`modules/模块i_EurekaProkaryon/data/truth_eureka.db`，只读）
会话 `ses_vxjfgjknmmdtg3d3x2zfi7wk`：
- `rm_session`：terminal / completed / seq 105。
- seq103 `message.assistant` textlen **1380**；seq104 `part.text` textlen **1380**；seq105 `session.terminal` completed；`rm_message msg_adi2...` content 1380。
→ 最终文本**始终存在于 durable 历史**（`truth_query.txt` / `truth_query3.txt`）。

### D.2 渲染层 Redux store（CDP `window.store`，只读）
topic `agent-session:session_1796726866177_3rytv60qv` **仍在 store**（`existsInStore=true`）。目标轮对应：
- assistant `round_msg_syx4ssvw4sob3fazwgwce7a3`（status=success），末段 `blk_text_prt_z5coug6gf7hpshfgxeiefk73`：
  - type=main_text，status=success，**content 长度 1381**，createdAt 11:04:58Z；head 与 truth seq104 文本同源（"报告已保存到工程仓：`test_reports/..."）。
- 与 truth 对拍：**1381 vs 1380，差 1 字符（首尾内容一致，疑尾随换行/分段差）**，判定一致。
（见 `store_probe2_out.txt` / `store_probe3_out.txt` / `block_out.txt`）

### D.3 live vs 历史快照形态判定
- 目标轮（seq103/104，truth seq105 terminal）在 store 中呈现为 **`round_msg_*` 聚合 + 完整 main_text 块 = 历史快照/回填形态**，**不是**当前 in-flight live turn。
- 但该 topic **同时**在接收一个**新的活回合**：truth 事件已到 seq122（seq106 user「主执行线程已经进行过调优…再试一次性能」、seq108/115/122 assistant textlen 44/174/235），store 中 `b80b9236-...` status=**processing**，含 main_text 44/174/235——即**历史轮 + 新 live 轮并存**。此为被动观测（非本叶注入），且**不是**目标丢字场景。
- 残余现象：store 存在 UUID assistant 占位 `b90f763b`(0 块)、`f75d0485`/`fa47bf1a`(type=unknown, len 非字符串)。这与报告中的「unknown 占位」形态一致，但其来源/是否已由历史合并消化**当前不可判定**（既有流式占位与缺陷 artifact 形态重叠）。

结论：D **PASS**（store 与 truth 对拍一致；形态=历史快照；活回合并存已说明）。

---

## E. 部署态（当前运行栈是否已加载修复）

### E.1 主进程（已加载 ✓）
- 源文件 mtime：`EurekaAgentService.ts` 19:21:17；`AiSdkToChunkAdapter.ts` 19:25:58；`textCallbacks.ts` 19:20:42。
- 构建产物：`cherry-studio-v1.9/out/main/index.js` mtime **19:30:58**，内容含 `TURN_SETTLE_GRACE_MS` 与 `EUREKA_TURN_SETTLE_GRACE_MS`（各 1 处）→ 修复已进 main bundle。
- 运行进程：electron 主进程启动 **19:31:02 / 19:31:28**（runtime pid 29944），**晚于**源/产物 mtime → 主进程已加载修复。

### E.2 渲染层（vite dev 现服修复 ✓）
- vite dev node 启动 19:30:51；CDP page = `http://127.0.0.1:5173/#/agents`。
- 页面内 `fetch` 校验 dev server 变换后模块（真实服务面，非源码文件）：
  - `/src/services/messageStreaming/callbacks/textCallbacks.ts`：`hasAuthoritativeText=true`、`hasSlicePartText=true`。
  - `/src/aiCore/chunk/AiSdkToChunkAdapter.ts`：`hasEndText=true`。
  （见 `renderer_served2.txt`；首次用 `/src/renderer/...` 命中 SPA fallback=index.html，改用 dev root 路径 `/src/...` 后命中真实模块。）

结论：E **PASS（当前栈）**——main 与 renderer 均已加载修复；**无需重启**（但见 F：真 UI 目标场景未复验）。

---

## F. 三值残余

| 残余 | 三值 | 说明 |
|---|---|---|
| 120ms 宽限是否足够 | **UNDECIDABLE** | 应用日志（`%APPDATA%\EurekaAgentDev\logs\app.2026-12-08.1.log`）时间戳仅到**秒级**；目标轮（19:04）可见多次 `step.ended` 先于末段 `text.*`（如 step.ended 19:04:51/53 → text 19:04:59 → step.ended 19:04:59），方向与缺陷一致，但**无法量化亚秒间隔是否恒 <120ms**。 |
| 迟到 text 仍晚于宽限 | **残余风险（未闭合）** | 宽限为有界 120ms；若桥/SSE 迟到 >120ms，仍会 `settled` 后 DROP。无上界自适应。 |
| grace 覆盖面 | **残余风险（未闭合）** | 仅 `step.ended(finish=stop)`；`mirrorTerminalEventOf`（如 session.terminal）/第二个非 step.ended 终态可**绕过宽限**提前 settle（见 C.4-残余1/2）。 |
| 主进程未重载 | **已闭合（否）** | 当前栈已加载修复（E）。 |
| 真实 UI 目标场景复验 | **未做 / UNDECIDABLE** | 遵从约束未发 prompt；目标轮 truth 已 terminal（seq105），无法被动重放该偶发竞态；观测到的活回合非同一场景。 |
| 宽限对长回合/性能影响 | **已接受的权衡（未测量）** | 每正常 stop 回合 +120ms 收口；未做延迟分布测量；env 可覆盖。 |
| DB 镜像 seq 滞后 | 观察到（非本修复） | `rm_session.seq=105` 但 `event` 已至 seq122（活回合追加），属镜像/投影滞后，与本修复无关，仅登记。 |

---

## 总体判定（分层，供主线裁决）

- **修复成立（测试层）**：可宣称。A 独立红先证成立；B main/renderer 全绿（无新增/预存在 failed）；C 语义正确、add-only 保持旧形。
- **修复成立（部署层）**：可宣称（**限当前 dev-default 栈**）。main bundle 与 renderer dev 模块均含修复，进程/服务启动晚于源 mtime。
- **UI 实机验证**：未完成。缺一次"真实 UI 触发偶发竞态并观察最终回复即时显示"的活测（本次禁止发 prompt，目标轮已 terminal）。
- **不阻断但须登记的残余**：grace 仅 finish=stop；>120ms 迟到；非 step.ended 终态绕过；写面归因 caveat；unknown 占位残留 UNDECIDABLE。

## 证据文件清单（本目录）
`red_proof.js` / `red_proof_output.txt`；`run_vitest.py` / `main_tests.log` / `main_summary.txt` / `main_new_verbose*.log|txt` / `renderer_tests.log` / `renderer_summary.txt` / `renderer_new_verbose*.log|txt`；`inspect_truth.py` / `gen_schema.py` / `truth_schema.txt` / `truth_query{,2,3}.txt`；`cdp_eval.py` / `expr_*.js` / `store_probe{,2,now}_out.txt` / `store_probe3_out.txt` / `renderer_served{,2}.txt` / `block_out.txt`。
