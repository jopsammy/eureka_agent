# Wave-5 独立验证叶 · SUMMARY（GUI 思考首现延迟修复）

> 角色：独立验证叶（≠实现者），只读 + 复算。写面仅 `wave5/leaf_verify/`。不写 current-note。
> 时间：2026-12-02 01:59（UTC+8）。元纪律 G0（Zero/lelouch）逐节点召回。
> 环境：avail≈9462MB；共享核 23336 ready；桥 8770；dev vite 5173 / CDP 9333（他叶 leaf_warm 在用时避让）。

## 三值总表

| # | 项 | 结论 | 关键依据 |
|---|----|------|---------|
| 1 | 根因独立复算（200 字符近空门推迟思考首现） | **PASS（坐实）** | 57 会话/93 reasoning part：87/93 在 t=1200ms 累计 <200；median 跨 200 = 3310ms；75/83 在答案 text-start 之后/同时才跨 200；10 个 part 永不跨 200（旧门永不出块） |
| 2 | 红先证复算（新测试对改前红、改后绿） | **PASS** | 改前 RED exit=1（唯一失败=`流式态始终渲染（修 Wave-5…）`）；改后 GREEN exit=0，8/8 passed；两次 GREEN + 还原校验 |
| 3 | 代码审查（最小性 / 回归风险） | **PASS（含注记）** | 2 源行改动+import+测试；状态语义核实（流 STREAMING→完成 SUCCESS→abort PAUSED/ERROR）；无阻断性漏洞；2 条低危注记 |
| 4 | 回归（经核 23336，非 GUI） | **PASS** | 同一核会话两轮：tool 回合 tool.call+tool.result(ok,stdout=hi)、terminal=completed；token total≈47241/47358；多轮均含内容；两轮 completed |
| 5 | 独立冷测（CDP 9333） | **BLOCKED（争用避让）** | 同批他叶 `leaf_warm` 持续驱动 CDP9333（1:58:08 仍写 `_shot.png`/`_probe_warm.py`），按纪律不争用 |

## 1. 根因独立复算（PASS）

只读 `...\模块i_EurekaProkaryon\data\truth_eureka.db`（mode=ro），按 `event`(aggregate_id/seq/type/data/appended_at_ms) 重建 reasoning 累计字符随时间轴。机制：旧 `if (isNearEmptyReasoningContent(block.content)) return null` 在流式期即隐藏，块首现 = 累计 reasoning ≥200 字符。

逐事件关键点（以 session.created=t0）：
- `ses_u5cvzf7x2klu47ldm43nnx4z`：reasoning 首 delta=562ms，累计到 842ms=159 字符后停滞（<200），下一 delta 在 **2321ms 跳到 477**（此时才跨 200→块首现）；而答案 `part.text.started`=**1760ms**。⇒ 旧门使思考块首现（2321ms）晚于答案开始（1760ms）。
- `ses_qz7z7felocqtkdkybpodhzff`：1169ms 累计 194（<200）→ **2354ms 跳 530** 才跨 200；text.started=**1945ms**。同结论。

分布（93 part）：跨 200 时间带 `<1200:6 / 1200-2500:14 / 2500-3000:16 / 3000-4000:13 / >4000:34`；median=3310ms；**87/93 在 1200ms 累计<200**；75/83 跨 200 发生在 text-start 之后/同时；10 个 part 永不跨 200。

结论：**坐实**——旧 200 字符近空门把「思考首现」绑定到 reasoning 累计 ≥200，实测多在 ~2.3–4.7s（中位 3.31s），常在答案已开始之后；reasoning <200 的回合旧门则整块永不出现。这直接解释改前「思考首现被推迟到答案时段」。改后流式态（STREAMING）恒渲染，首现回落到 reasoning-start（~0.6–0.9s 量级）。

## 2. 红先证复算（PASS）

驱动（python→pnpm，同 `run_v7d_browser.py` 机制，日志落本目录；临时替换源文件，try/finally 强制还原）：
- 改后（fixed, md5 3B57…）`--project renderer-browser ThinkingBlock.nearEmpty`：**exit=0，Test Files 1 passed，Tests 8 passed**（t2_vitest_green_fixed.log / t2_vitest_green_restored.log）。
- 临时换入 `_snapshot/ThinkingBlock.tsx.bak`（md5 a8d3…，featur 去 `&& !isThinking`）：**exit=1，1 failed / 7 passed**；唯一失败用例 = `F21 R11 #2… > 流式态始终渲染（修 Wave-5：STREAMING 近空段也渲染，显示「思考中」）`（t2_vitest_red_old.log）。与预期精确一致。
- **还原**：md5 回到 3B57…，`&& !isThinking` 复现；还原后 GREEN 复跑 exit=0（8/8）。改前版本窗口内未残留（t5_integrity：cherry src 下 *.bak/*.oldsnap=0）。

## 3. 代码审查（PASS，含 2 条低危注记）

- 改动最小：ThinkingBlock 仅守卫加 `&& !isThinking`（isThinking 早已是 `status===STREAMING`）；AgentSessionMessages 仅 import `MessageBlockStatus` + THINKING 分支加「STREAMING 直接 true」；测试 2 处（流式渲染 / 完成态隐藏）。无越界。
- 状态语义核实：`thinkingCallbacks.ts` onStart/onChunk→STREAMING，onComplete→SUCCESS；`baseCallbacks.onError` 把 STREAMING 思考块置 PAUSED/ERROR（abort 不会留在 STREAMING）。历史投影 `EurekaAgentService.ts:3058` reasoning part→`status:'success'`。⇒ 历史重放近空仍隐藏、abort 近空仍隐藏，F21 噪声抑制在非流式态保留，无历史/终态回归。
- 空内容完成态：`isNearEmpty('')=true && !isThinking` → return null，保留既有空守卫（测试「空串/undefined 完成态 → 不渲染」绿）。
- 一致性：ThinkingBlock 与 messageHasVisibleContent 同为 `status===STREAMING` 口径，无分叉。
- **注记 A（低危/设计取舍）**：短 reasoning(<200) 回合，流式期显示「思考中」块，答案一到（text-start 触发 THINKING_COMPLETE→SUCCESS）该块随即隐藏——瞬显瞬隐；属「先显示思考、完成态抑制噪声」的既定取舍，非缺陷。
- **注记 B（低危）**：依赖「流式期恒为 STREAMING」。若某未来路径以 STREAMING 持久化空/近空思考块而未转终态，将常显；当前代码无此路径（onComplete/onError 均置终态），仅作回归关注点。
- import 正确：`MessageBlockStatus` 为 newMessage.ts:40 的值导出的 enum，按值使用（`MessageBlockStatus.STREAMING`）；vite 5173 对两文件 transform 均 200 且含新判据（语法有效）。

## 4. 回归（PASS；经核 23336，不经 GUI/CDP）

探针 `t4_kernel_regression.py`：新建 1 个核会话，同会话连续两轮（按 seq baseline 隔离回合）：
- ① 工具回合（bash `echo hi`）：`tool.call`(name=bash,arguments={command:echo hi}) + `tool.result`(ok=true,content={exit_code:0,stdout:"hi"}) 均在；terminal=`completed`。
- ② token：`message.assistant.usage` turn1 total=47241(completion 107/prompt 47134/reasoning 69)、turn2 total=47358；数值合理。**注**：`step.ended` 在本核 event 表与 SSE 均未见（step_ended_seen_in_sse=[]），token 以 `message.assistant.usage` 取证。
- ③ 终止：两轮 terminal 均 `completed`（reason=cause=completed，无 error_code）。
- ④ 多轮：同一会话第二轮（seq>baseline）有 `part.reasoning.delta`/`part.text.started|delta|ended`，content_ok=true，terminal=completed。
判定：渲染层改动不触及核/桥数据面，预期 PASS，实测四项 PASS（要点：数据面健康，本渲染改动无数据面回归）。

## 5. 独立冷测（BLOCKED — 争用避让）

CDP 9333 由同批他叶 `leaf_warm` 在执行 warm/cold 测量（1:58:08 仍在写 `_shot.png`/`_probe_warm.py`/`_smoke_cold.json`）。按「不与测量叶争用 CDP」约束，本叶**不执行**独立 CDP 冷测，故本项 **BLOCKED（contention）**，不写红绿。根因机制 + 红先证 + 数据面已独立覆盖；端到端 DOM 首现时序留由 leaf_warm 的独立测量佐证（不复用实现者结论）。

## 未做 / 未决
- 未做：独立 CDP 冷测（避让 leaf_warm，BLOCKED）。
- 未决：`step.ended` 事件在本核版本不落 event 表/SSE（仅 message.assistant.usage 可取证 token）——是否为桥侧映射差异，非本次渲染改动范围。
- 未改任何产品/核/桥/契约/治理代码；仅在 leaf_verify 留证 + 红先证窗口内临时替换并已还原。

## 证据路径（均在 `test_reports/perf_resp_20261130/wave5/leaf_verify/`）
- `t1_truth_recon.py` / `t1_recon_out.txt`；`t1_analysis.py` / `t1_analysis_out.txt`；`t1_analysis_v2.py` / `t1_analysis_v2_out.txt` / `t1_analysis_v2.json`（逐事件+分布）
- `t2_redfirst.py` / `t2_redfirst_console.txt`；`t2_vitest_green_fixed.log` / `t2_vitest_red_old.log` / `t2_vitest_green_restored.log`；`_fixed_ThinkingBlock.leaf_verify.bak`
- `t4_kernel_regression.py` / `t4_kernel_regression.json` / `t4_console.txt`
- `t5_integrity.txt`（源文件完整性/无残留快照）
- 参照他叶（只读，未采信其结论）：`wave5/leaf_warm/*`
