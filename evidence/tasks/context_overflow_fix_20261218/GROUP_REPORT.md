# 上下文自动压缩与上下文溢出显示修复组 — 整合报告（group lead）

- 日期：2026-12-18
- 组级契约：`D:\eureka_agent\test_reports\context_overflow_fix_20261218\CONTRACT.md`
- 角色：中层语义层（group lead，子代理承载）；独立复核由主线程另行外置。

## 一、委派与 task_id 台账

| 叶 | subagent_type | task_id（task 工具返回） | 状态 | 变更档 |
|---|---|---|---|---|
| K（内核 Python） | general | `ses_d76dd284cffe9tI9GgjtcXrC38` | 已完成 | `.trae/documents/20261218_模块i_自动压缩与上下文溢出信号.md` |
| G（Cherry GUI） | general | `ses_d76dd0c59ffeYt16z724SYZMYW` | 已完成 | `.trae/documents/20261218_模块0_上下文溢出GUI提示.md` |
| T（TUI Rust） | general | `ses_d76dcf853ffeGbMdPoblyI4q4l` | 已完成 | `.trae/documents/20261218_模块16_TUI终止原因显示.md` |

三叶写面互不重叠，冻结 CONTRACT 后并行。

## 二、改动文件（绝对路径）

### K 内核
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\provider_runner_pool.py`
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\model_runner.py`
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py`
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_context_auto_compaction.py`（新增）
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_context_overflow_signal.py`（新增）

### G GUI
- `D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts`
- `D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\__tests__\EurekaAgentService.wp4TerminalReconcile.test.ts`
- 未改 `kernelCredentialErrors.ts`（未在 cherry-write-surface 列名；等价映射落 `EurekaAgentService.ts`）。
- 渲染层无需改动（main Error.message 经既有 baseCallbacks→ErrorBlock 纯透传，证据见 G 变更档）。

### T TUI
- `D:\eureka_agent\modules\模块16_TUI终端面\src\bridge\event_adapter.rs`
- `D:\eureka_agent\modules\模块16_TUI终端面\src\ui\transcript.rs`

## 三、信号口径冻结（最终）

- 自动压缩：仅在当前会话 provider/model 的 `limit.context` 为合法正整数时生效；缺失/null/非法→不压缩、不生效（无默认值）。触发 `last_prompt_tokens * 10 >= limit_context * 9`；每次 `_model_chat` 前检查；自动压缩复用既有 compaction 摘要提示/runner/deadline/事件/`sess.compaction`/`_model_messages` 截断；活动 turn 内由当前 turn worker 同步驱动、不打开/不关闭 carrier run（否则会结束当前 turn），在当前 run 写 `session.compaction.started/prepared/committed`（`auto:true`、`initiator:"agent"`），手动路径保持 carrier + `auto:false`；边界=当前回合 user seq - 1，重建 messages 保留当前 user + 重新前置 system；同 turn 上限 2；失败/超时/空摘要不写 committed、不截断、不挂死。
- 信号：上下文溢出=`reason:"failed"` + `error_code:"model_context_overflow"`（命中 `model_[a-z0-9_]+`，不改 public 契约）+ `error_details`：`category:"context_overflow"`、`message`≤1000、`http_status?`、`prompt_tokens?`、`limit_context?`、`trigger?`（`http_error` / `reasoning_only_at_context_limit`）。非超限 HTTP 400 仍 `model_http_400` 且保留 `error_details.message`。
- reasoning-only 守卫：limit 合法且 prompt≥90%（或 prompt 缺失时 total≥limit）→ failed `model_context_overflow`，不 enqueue_resume；否则保持既有 interrupted(resumable=true)。
- GUI 文案：`上下文已超出模型上限：请压缩上下文或新建会话，并检查设置页中的 context 配置是否正确（code=model_context_overflow）`（可附 tokens/HTTP/message 摘要）；其它 failed/interrupted 保持。
- TUI 文案：同语义中文可行动文案 + 原码，`push_error` + `error_banner`；普通 failed 明确一行；interrupted 保留 `mark_interrupted` 标记（无 assistant 时 fallback 行）；completed 不增噪声。

## 四、整合自检测试

- 内核新增测试（group lead 复跑）：
  - `python -m pytest modules/模块i_EurekaProkaryon/session/test_context_auto_compaction.py modules/模块i_EurekaProkaryon/session/test_context_overflow_signal.py -q -p no:cacheprovider`
  - 结果：`30 passed in 0.79s`
- 内核既有相关性回归（group lead 复跑）：
  - `test_compaction.py` + `test_compaction_lifecycle.py` + `test_compaction_http.py` + `test_compaction_redteam.py` + `test_mod17_reasoning_only_guard.py` + `test_failed_terminal_error_code.py`
  - 结果：`64 passed in 3.56s`
- K 叶自报额外回归：compaction 四件套/reasoning-only/four_axes/failed_terminal_error_code/context_usage_model_contract `80 passed`；provider pool/provider_error/model responses `93 passed`；a1_model/execution/model_retry/attach_file `115 passed`；mod17_edge/resume/orphan/session_fork/model_stream_walls `62 passed`。
- TUI（group lead 复跑）：
  - `cargo test --offline terminal_` → `13 passed; 0 failed`
  - `cargo test --offline` → `674 passed; 0 failed; 1 ignored`
  - T 叶反事实 `TUI_TERM_REASON_RED=1` → 8 新判据可按反事实变红。
- GUI：
  - G 叶 RED：`4 failed | 17 passed (21)`（改前泛化「请重试」/无上下文文案）；GREEN：`21 passed (21)`；G 自报回归 3 文件 `65 passed (65)`；日志：`g_red_run.txt` / `g_green_run.txt` / `g_regression_run.txt`。
  - group lead 复跑 `EurekaAgentService.wp4TerminalReconcile.test.ts`（含新增 CONTRACT B4 7 用例）：`EXIT_CODE = 0`，21/21 通过。
  - **复跑异常（如实登记）**：group lead 复跑 `EurekaAgentService.canonicalAxes.test.ts` / `EurekaAgentService.terminalFrame.test.ts` 出现失败（分别为 5 / 9 例），未改动生产区段；定位到 `vi.mock('../SessionService')` 在本次复跑中未拦截真实 `SessionService`（debug 显示实际导入为真实模块，抛 `Database initialization failed: app.getAppPath is not a function`）；同类相对路径 mock 失效也见于未改动的 `EurekaAgentService.kernelMirror.test.ts`。该三类失败非本组 diff 引入（本组未改 sessionService 解析路径）；与 G 叶自报 3 文件全绿存在环境/时序差异。证据日志：`group_gui_regression_run.txt`。需主线程独立复核在同环境重跑确认。

## 五、闸门包 / 残余 / 未决

1. **Cherry 写面闸门包**：`kernelCredentialErrors.ts`（及 `kernelCredentialErrors.test.ts`）未列入 `cherry-write-surface.md`，本组未修改；建议主线程/人类将其列入写面以把 `model_context_overflow` 文案归并进 canonical 映射表；当前等价映射在 `EurekaAgentService.ts` 终态区段（`describeKernelContextOverflowFailure`），行为已覆盖。
2. **provider_contract 配置偏差**：`deepseek.models["deepseek-flash"].limit.context = 1380000`，实测窗口约 `1,048,576`；按 90% 阈值 `1,242,000` 可能永不触发。本组未改 `provider_contract.json`，需人类后续在设置页把 context 改为实测值。
3. **激活**：内核与 TUI 改动需重启核/重编译 TUI 生效；按约束本组未重启任何进程（主线程后续统一重启/验证）。
4. **自动压缩载体适配**：活动 turn 内不能复用 carrier run（其 opener/closeout 会结束当前 turn）；自动路径复用同一 compaction 协议事件/摘要/应用/截断语义，在当前 run 写事件（无 carrier opener/terminal），手动路径保持 carrier 不变；已在 CONTRACT §A3 与 K 变更档写明。
5. **未跑真实模型端到端活测**：本组仅跑单元/集成测试；真实 provider 400/reasoning-only 文案与 90% 自动压缩端到端由主线程活测/独立复核。
6. **未改/未越界**：未修改 `public/**`、`.eureka/rules/**`、根 `AGENTS.md`/`current-note.md`、`provider_contract.json`；未重启/杀进程；未 git commit。

## 六、独立复核问题修复（2026-12-18 续接批）

| # | 问题 | 状态 | 实现/证据 | 复验 |
|---|---|---|---|---|
| 1 | K reasoning-only `total_tokens>=limit` 判定与 CONTRACT 不一致 | PASS | `modules/模块i_EurekaProkaryon/session/execution.py:4719` 改为 `elif total_valid is not None and total_valid >= int(limit_context):`；新增 `test_context_overflow_signal.py:445` 覆盖 `prompt_tokens=500,total_tokens=1200,limit=1000 → failed/model_context_overflow` | K 红 `3 failed`（含 `assert 'interrupted' == 'failed'`）→ 定向 `4 passed`；group lead 复跑新增+reasoning `36 passed` |
| 2 | K 陈旧 `last_prompt_tokens` 跨回合重复自动压缩 | PASS | `execution.py:6882` 自动压缩成功提交后 `sess.last_prompt_tokens = None`；新增 `test_context_auto_compaction.py:472`（3 prompts，首轮 950，后续 usage 缺失 → STARTS 1 / SUMMARY_CALLS 1 / committed 1）与 `:508`（新合法 usage 重新触发） | K 红 `assert 950 is None` / `3 == 2` → 定向 `4 passed`；同 turn 上限 2 回归通过 |
| 3 | G+桥 `/state` 兜底拿不到 `error_details`、G 测试 mock 真实桥不给的字段 | PASS（裁决不改桥） | 裁决与论证写入 `CONTRACT.md §B4`：`public/schema/terminal/terminal_view.schema.json` 与 `session_state_view.schema.json` 均 `additionalProperties:false` 且未声明 `error_details`；不改 public/** 下桥不得塞入严格视图（否则违反 public schema / `test_u0_terminal_consumer_contract` 的 schema 一致性断言）。真实 `/state` 只给 `terminal.error_code`/`terminal.reason`（strict schema 无顶层 terminal_error_code/terminal_reason）；G 的 code-only 固定文案仍含原码可行动语义。G 已改 `EurekaAgentService.wp4TerminalReconcile.test.ts:724-791` 为真实桥严格整形（仅 `terminal.error_code` / `terminal.reason`，无顶层键、无 `error_details`），保留事件路径带 details 用例 | G 改前反事实必红 → `g_recheck_run.txt` `21 passed`；group lead 精修后复跑 `wp4TerminalReconcile.test.ts` `EXIT_CODE=0`、21/21 |
| 4 | T interrupted 误标上一回合 assistant | PASS | `modules/模块16_TUI终端面/src/ui/transcript.rs:971` `try_mark_interrupted()` 只查最后一条 User 之后的 Assistant；当前 turn 无 assistant 返回 false（不标旧消息）；`event_adapter.rs:777` 沿用 fallback `push_error("回合被中断（interrupted）")`；新增 `event_adapter.rs:4194` / `:4262` 两个用例（含反事实门 `TUI_TERM_TURN_RED`） | T 红 `interrupted 5 passed; 1 failed` → GREEN `6 passed`；反事实 RED 1 failed；group lead 全量 `cargo test --offline` `676 passed; 0 failed; 1 ignored` |
| 5 | `EurekaAgentService.canonicalAxes.test.ts` mtime 审计 | PASS（非 G 改动） | G 明确确认全程未读写/编辑该文件；实为 group lead 自身在 20:42 失败后做临时诊断插桩并还原（还原前 Compare-Object 无内容差异；文件 mtime 20:46:46）。GROUP_REPORT 留痕；不计入 G 改动。 | G 确认「否（未修改/未还原）」；G 仅写 `EurekaAgentService.ts` / `wp4TerminalReconcile.test.ts` / 变更档 / `g_*.txt` |
| 6 | K/T RED 原始输出与变更档更新 | PASS | `test_reports/context_overflow_fix_20261218/k_red_run.txt`（首轮 RED 忠实片段 + 复核项 1/2 RED→GREEN）、`t_red_run.txt`（首轮 RED/反事实 + 复核项 4 RED→GREEN）；三份 `.trae/documents/` 变更档结果段均已更新最终文件/测试/被修项 | 文件存在并已抽查内容；三份变更档 grep 到复核/证据段 |

**续接批 group lead 复验汇总**：内核 `36 passed`（新增+reasoning-only）；GUI `wp4TerminalReconcile.test.ts` 21/21（EXIT 0）；TUI `cargo test --offline` 676 passed / 0 failed / 1 ignored。未改 `public/**`、`provider_contract.json`、`.eureka/rules/**`、根 `AGENTS.md`/`current-note.md`；未重启/杀进程；未 git commit。

**仍未闭合/残余**：同 §五（`kernelCredentialErrors.ts` 写面闸门包、`deepseek-flash.limit.context` 配置偏差、需重启核/重编译 TUI 激活、未跑真实模型端到端活测；G 自报 3 文件 65/65 与 group lead 环境复跑 `canonicalAxes/terminalFrame` 的 SessionService 相对 mock 失效差异仍待主线程独立复核）。

## 七、独立复核第二轮残留修复（2026-12-18 第三批）

| # | 问题 | 状态 | 实现/证据 | 复验 |
|---|---|---|---|---|
| 1 | 手动 compaction 成功后未清零 `last_prompt_tokens` | PASS | `modules/模块i_EurekaProkaryon/session/execution.py:7185-7186`（`_run_compaction_worker` 手动 committed 成功分支）设置 `sess.last_prompt_tokens = None`；新增 `test_context_auto_compaction.py:537`（首轮 950 → `summarize()` 手动压缩成功且 `auto:false`/state=succeeded → 下轮无 `auto:true` started、summary_calls 不增、正常 completed） | K 红 `manual_compaction... assert 950 is None`（本轮 5 项 `3 failed, 2 passed in 0.77s`）→ 定向 6 项 `6 passed in 0.49s`；group lead 指定全量 `102 passed in 3.76s` |
| 2 | adopt/durable 重建把压缩前旧 usage 恢复回来 | PASS | `execution.py:179` `_latest_prompt_tokens_from_events` 先定位最新合法 committed `session.compaction`，仅反向扫描其后的 `message.assistant`（并跳过 `seq <= upto_seq`），无 committed compaction 时保持原取最新 usage 行为；新增 `test_context_auto_compaction.py:576/:591/:597/:631`（边界前 usage 忽略、adopt/_rebuild_readonly 不复活、边界后新 usage 可恢复、旧夹具兼容） | K 红 `assert 950 is None`（upto_seq 边界/adopt 两项）→ 定向 6 项 `6 passed`；group lead 指定全量 `102 passed` |

**第三批 group lead 复验**：命令 `python -m pytest test_context_auto_compaction.py test_context_overflow_signal.py test_compaction.py test_compaction_lifecycle.py test_compaction_http.py test_compaction_redteam.py test_mod17_reasoning_only_guard.py test_failed_terminal_error_code.py -q -p no:cacheprovider` → `102 passed in 3.76s`。证据：`k_red_run.txt` §5/§6 已追加本轮 RED→GREEN；`.trae/documents/20261218_模块i_自动压缩与上下文溢出信号.md` 已更新 §5.1/§5.2.2。未改 `public/**`、`provider_contract.json`、`.eureka/rules/**`、根 `AGENTS.md`/`current-note.md`；未重启/杀进程；未 git commit。残余同 §五。

## 八、构建物就位（2026-12-18，不重启/不终止进程）

| 侧 | 构建命令 | 结果 | 产物（路径 / 字节 / mtime / sha256） | 日志/证据 |
|---|---|---|---|---|
| TUI（T 叶续接） | `cargo build --release --offline`（workdir `modules/模块16_TUI终端面`） | **成功** exit 0（`Finished 'release' profile ... in 54.60s`；2026-12-18 21:10:49→21:11:44 local） | `D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe`；构建前 2,937,344 bytes / UTC 2026-12-17T20:11:40Z / sha256 `009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B`；构建后 **2,949,632 bytes** / UTC `2026-12-18T13:11:44Z`（local 21:11:44）/ sha256 **`571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB`**（+12,288 bytes，hash 已变） | `build/tui_build.log` |
| Cherry out/（G 叶续接） | `node.exe node_modules/electron-vite/bin/electron-vite.js build`（cwd `cherry-studio-v1.9`，已清 `EUREKA_SPECTRUM_OFFSET`；未跑 `generate:openapi`/`typecheck`） | **成功** exit 0（17.0s；2026-12-18 21:11:02 起；无文件占用冲突） | 备份：`test_reports/context_overflow_fix_20261218/build/out_backup_pre_ctxfix/`（3,064 files / 124,380,289 bytes）；备份前 `out/main/index.js` sha256 `b4178a18df68f941fa83bc9ecc8686d14879a7da3b04c9d2e59fb452e23895e4`；构建后 `out/` 3,064 files / 124,382,771 bytes；`out/main/index.js` **27,258,264 bytes** / mtime `2026-12-18 21:11:08` / sha256 **`d4a9c1df727d84831f066263cc0b7a883f4437e786cea0779b81c03573353ed2`**；`preload/index.js` 与 `renderer/index.html` hash 未变 | `build/cherry_build.log` |

- **新逻辑可见性验证**：`D:\eureka_agent\cherry-studio-v1.9\out\main\index.js` 命中 `model_context_overflow` 2 次（行 162263 起）：`KERNEL_CONTEXT_OVERFLOW_CODE = "model_context_overflow"`、`KERNEL_CONTEXT_OVERFLOW_ACTION_MESSAGE = "上下文已超出模型上限：请压缩上下文或新建会话，并检查设置页中的 context 配置是否正确（code=model_context_overflow）"`；group lead 复算 `out/main/index.js` sha256 = `D4A9C1DF727D84831F066263CC0B7A883F4437E786CEA0779B81C03573353ED2`、exe sha256 = `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB` 与叶回报一致。
- **未做进程重启（激活仍需用户/主线程协调）**：共享核 23336 重启以加载 K 内核改动（默认核）；Cherry 当前运行 dev/preview 实例重载/重启以加载新 `out/`（本批未杀/未重启任何进程）；TUI 重新拉起 `target\release\eureka-tui.exe`。构建未改源码逻辑、未改 `public/**`、未改 `provider_contract.json`、未 git commit。
