# 2026-12-18 上下文自动压缩/溢出显示微调 — 打包前只读审计报告

- 角色：只读审计叶（general）
- 时间：2026-12-18 21:22–21:30（本地）
- 范围：`modules/模块i_EurekaProkaryon/session/{execution.py,model_runner.py,provider_runner_pool.py}`、新增测试、`cherry-studio-v1.9/.../EurekaAgentService.ts` + 测试、`modules/模块16_TUI终端面/src/{bridge/event_adapter.rs,ui/transcript.rs}`、三份变更档、`GROUP_REPORT.md`、`CONTRACT.md`、`provider_contract.json`、打包种子/设置链路、`cherry-studio-v1.9/resources/runtime` 与 `out/` 现状。
- 只读声明：未修改任何生产代码/配置/测试；未停止或重启任何进程；未运行打包/构建（仅按任务要求运行限时测试）；仅写入本报告目录。

## 一、结论（三值）

**需修（仅配置种子 1 项；代码/构建物/测试无阻断）**

- 代码与信号链路未发现影响本次打包的陈旧/冲突代码；三侧测试全部通过。
- 唯一需在打包前决策的是打包种子 `provider_contract.json` 中 `deepseek-flash.limit.context = 1380000`（实际窗口约 1,048,576）：若不改，90% 阈值为 1,242,000，打包后对 `deepseek-flash` 自动压缩不会触发，reasoning-only 上下文满守卫也不会命中（可能仍走 `interrupted(resumable=true)+enqueue_resume`）；HTTP 400/413 溢出显示路径仍可用。
- 该配置项按约束不由本审计修改；建议打包前调整为实测值（需人类确认），否则必须作为显式的人类设置页提醒保留（不是可忽略项）。

## 二、逐项发现（file:line + 证据）

### A. 内核：自动压缩 / 信号 / 守卫

1. **`limit.context` 生效门（PASS）**
   - `provider_runner_pool.py:287-297` `_parse_context_limit` 仅接受 `isinstance(int)` 且非 `bool` 且 `>0`；缺失 / null / 字符串 / float / bool / <=0 → `None`。
   - `provider_runner_pool.py:564-593` `context_limit()` 与 `resolve()` 同口径归一裸 ref / `provider/model` / `provider:model`，provider 不匹配 / 契约不可读 / 非法 → `None`，无默认兜底。
   - `execution.py:2791-2808` `_context_limit_for_session` 唯一来源为池只读 `context_limit`，legacy/异常 → `None`。
   - `execution.py:6640-6663` 自动压缩仅在 `limit` 合法正整数且 `prompt_tokens*10 >= limit*9` 时触发；测试 `test_context_auto_compaction.py:329` 覆盖无 limit 不触发。
   - 结论：严格满足「仅 `limit.context` 为合法正整数时生效，缺失/null/非法不压缩」。

2. **`last_prompt_tokens` 更新 / 清理 / durable 重建（PASS）**
   - 字段：`execution.py:1338`；`_append_assistant` 仅用合法正整数 `usage.prompt_tokens` 更新（`execution.py:5969-5971`）。
   - 自动压缩成功提交后清零：`execution.py:6911`；手动 `_run_compaction_worker` committed 成功分支同样清零：`execution.py:7186`。
   - durable 重建：`execution.py:179-222` `_latest_prompt_tokens_from_events` 定位最新合法 committed `session.compaction`（summary 非空 str、upto_seq int 非 bool），只反向采信该边界之后的 `message.assistant` usage，并跳过 `seq <= upto_seq`。
   - adopt / 只读重建 / rewind 共用该函数：`execution.py:2490`、`execution.py:7453`、`execution.py:8850`。
   - 测试覆盖陈旧 usage 清零、手动清零、边界前 usage 不复活、边界后新 usage 恢复（`test_context_auto_compaction.py:473,509,537,576-668`）。

3. **manual vs auto compaction（PASS，附 1 处轻微文档/字段一致性注记）**
   - 自动路径由当前 turn worker 同步驱动，不打开/关闭 carrier run、不调用 `_terminate_locked`；写 `session.compaction.started/prepared/committed`（失败写 `failed`）：`execution.py:6698-6912`。
   - 自动 started/prepared/committed 带 `"auto": True, "initiator": "agent"`（`execution.py:6728-6735,6874-6878,6890-6894`）；失败事件带 `"auto": True`（`execution.py:6689-6692`）。
   - 手动路径保持 carrier run 与 `"auto": False`（`execution.py:7150-7153,7168-7171`），手动事件不改变既有语义。
   - 轻微注记：变更档 §二/§5.1 写自动 `failed` 也带 `initiator="agent"`，实际失败事件（`:6689-6692`）未写 `initiator`；CONTRACT §A3 仅强制 `prepared/committed` 带 `auto:true`，`initiator` 表述为"可用"，故非契约违背、无功能影响。

4. **reasoning-only 守卫（PASS）**
   - `execution.py:4723-4769`：`limit_context` 合法正整数时，满足 `effective_prompt*10 >= limit*9` 或 `total_tokens >= limit`（独立于 prompt，即使 prompt 存在且低于 90%）→ `_fail_model("model_context_overflow", error_details={category:"context_overflow",...,trigger:"reasoning_only_at_context_limit"})`，`prompt_tokens` 只在可得时写、`limit_context` 必带。
   - 未命中时保持原逻辑（`execution.py:4862-4875`：`interrupted(resumable=true)` + `enqueue_resume`）。
   - 测试 `test_context_overflow_signal.py:431-464` 覆盖 prompt 缺失 total 命中、prompt=500/total=1200/limit=1000 反事实命中。

5. **HTTP 400/413 映射与正文保留（PASS）**
   - `model_runner.py:507-581` 安全读取正文 ≤8KB 字节并截断 ≤1000 字符；仅 400/413 且命中上下文超限正则 → `model_context_overflow` + `{"category":"context_overflow","message":...,"trigger":"http_error"}`；其它 HTTP 错误保持 `model_http_<status>` 且保留 `error_details.message`。
   - plain/stream 两处共用同一 helper：`model_runner.py:1325-1329`、`model_runner.py:1643-1648`，无重复旧映射。
   - `_fail_model` 规范化上下文溢出并补齐 `prompt_tokens`/`limit_context`（`:6169-6193`），非超限保留 message ≤1000（`:6194-6198`）；`model_context_overflow` 不在 `MODEL_RETRYABLE_CODES`（`:612-640`），不会被误判瞬态而 enqueue_resume。
   - 测试 `test_context_overflow_signal.py:105-196,296-386` 覆盖 plain/stream/413/中文/非超限/截断/富化。

6. **三侧信号一致性（PASS）**
   - 内核产出 `reason=failed` + `error_code=model_context_overflow` + `error_details.category=context_overflow`（`execution.py:6153-6220`）；`public/schema/terminal/terminal_event.schema.json:5,86-` 的 `model_[a-z0-9_]+` pattern 与 `event/store.py::TERMINAL_ERROR_CODE_RE` 允许该码（测试 `test_context_overflow_signal.py:485-494` 验证）。
   - 桥事件路径透传 `error_details`：`modules/模块0_核适配层/u0_kernel_adapter.py:3978`（terminal compat 投影）、`:4056-4065`（legacy idle add-only 透传 reason/error_code/error_details）。`/state` 严格视图不塞 `error_details`（与 CONTRACT §B4 一致）。
   - GUI/TUI 均以 `error_code==model_context_overflow` 或 `error_details.category==context_overflow` 为命中条件，文案同语义并含原码：`EurekaAgentService.ts:6549-6571`、`event_adapter.rs:733-755`。三侧一致。

### B. GUI（Cherry 主进程）

1. **上下文溢出三处终态路径（PASS）**
   - 事件 settle reject：`EurekaAgentService.ts:2983-2997`（优先于 `mapKernelTerminalFailure`；`.code` 保留原码）、failedTerminal 分支 `:3016-3025`。
   - reconcile failed：`:3209-3212` 使用 `terminalErrorCodeOfState(view)` + `errorDetailsOfState(view)`，code-only 也命中固定文案。
   - 超时兜底 `lookupKernelTerminalFailure`：`:1974-1997`，`:1983-1987` 用 `terminalErrorCodeOfState(view)`（回落 `terminal.error_code`）+ `errorDetailsOfState(view)`；严格桥整形（仅 `terminal.error_code`）可命中。
   - `describeKernelContextOverflowFailure`（`:6549-6571`）：`code` 或 `category` 命中即返回固定中文可行动文案（含 `model_context_overflow`），可选富化 `prompt_tokens/limit_context/HTTP/message` 截断 160；否则返回 null 交回既有映射。
   - 渲染透传链已有变更档证据（`EurekaAgentService.ts:1638-1641` → `SessionMessageService/streaming/baseCallbacks/ErrorBlock`），无需改渲染层。

2. **`kernelCredentialErrors.ts`（可接受，非陈旧故障；留闸门包）**
   - 该文件仍只有通用 `model_*` 兜底（`kernelCredentialErrors.ts:76-85`），未新增 `model_context_overflow` 条目；mtime 2026-12-10 12:19:30，确认未在本次改动中被修改。
   - `cherry-write-surface.md` 未列名该文件（搜索无 `kernelCredentialErrors` 命中）。
   - 全仓仅 `EurekaAgentService.ts` 导入该模块（`src` 搜索仅此一处生产导入），且三处上下文溢出路径均在调用通用映射前拦截，故当前行为正确、不属陈旧代码；但存在「映射分叉/文案双源」的维护风险，维持既有闸门包建议（待人类决定是否列入写面并归并）。

3. **发现 1 处相邻陈旧/不完整逻辑（非本次引入，低-中危，不阻断本次打包）**
   - `lookupKernelTerminalFailure` 在上下文溢出判定之后（`EurekaAgentService.ts:1988-1992`）仍使用顶层 `view.terminal_error_code` 与 `view.terminal_reason`；但 CONTRACT §B4 已确认真实桥 strict schema 只给 `terminal.error_code` / `terminal.reason`（无顶层 `terminal_error_code`/`terminal_reason`）。
   - 影响：超时兜底遇到**非上下文溢出**的 failed（如 `model_http_500` / `TX_*`）且桥仅给 `terminal.error_code` 时，`mapKernelTerminalFailure(undefined)` 为 null、`view.terminal_reason==='failed'` 为 false → 返回 null，调用方保留原始超时错误；行为等同旧逻辑回退，不影响本次新增溢出路径（溢出用 `terminalErrorCodeOfState` 已命中并被测试钉住）。
   - 建议后续将 `:1988-1992` 同步改用 `terminalErrorCodeOfState(view)` / `terminalReasonOfState(view)`；本次只读审计不修改。
   - 另：`:1971` 注释仍写"从 `terminal_error_code` / `terminal_reason` 映射"，与新增的 `terminal.error_code` 回落口径不完全同步（陈旧注释，无功能影响）。

### C. TUI（模块16）

1. **终态显示（PASS）**
   - `event_adapter.rs:400-403` terminal 分支在 `close_turn` 后调用 `display_turn_terminal`；解析 native `data.reason/error_code/error_details` 与 compat `data.terminal_reason` / `data.terminal.*` / 帧级 `terminal`（`:645-703`）。
   - overflow 文案单行 + 原码 + 可选 message/prompt/limit 富化，写入 `push_error` 并同步 `error_banner`（`:733-755`）；其它 failed 明确行（`:757-775`）；completed/无 reason 静默（`:785`）。
2. **current-turn interrupted 不误标上一回合（PASS）**
   - `transcript.rs:971-993` `try_mark_interrupted` 仅取最后一条 `User` 之后的最后一条 `Assistant`；无 `User` 时保守回退最新 `Assistant`；当前 turn 无 assistant 返回 false。
   - `event_adapter.rs:777-782` 返回 false 时不标旧消息，追加 `push_error("回合被中断（interrupted）")` 兜底；`push_error` 的 `ensure_message(None, Assistant, true)`（`transcript.rs:391-419`）在最后一条为当前 turn 的 User 时不会折叠进上一回合 assistant。
   - 测试 `event_adapter.rs:4026-`、`:4350-`、`:4194/:4262` 及 cargo 全量通过。

### D. 陈旧/冲突代码扫描

- 在 `modules/`（排除测试与 `resources` 历史产物）中 `model_context_overflow` / `context_overflow` 仅出现在内核三文件、TUI 两源文件与新测试；未发现旧错误映射残留或平行第二套 context overflow 映射。
- `model_runner.py` 两处 HTTPError 均走同一 `_http_error_to_call_error`，无重复旧映射分支。
- `execution.py` 自动压缩函数/常量仅一处定义（`:169,:6633-6912`），manual path 独立且语义未混；未发现旧版自动压缩/dedup 残留代码。
- TUI `try_mark_interrupted` 仅 `event_adapter.rs:778` 使用；`mark_interrupted` 保留给 app.rs:1088 显式 stop 路径，分工清晰。
- **构建物/暂存目录新鲜度（PASS）**：
  - `cherry-studio-v1.9/resources/runtime/modules/模块i_EurekaProkaryon/session/{execution.py,model_runner.py,provider_runner_pool.py}` 与源仓库 SHA256 完全一致（分别 `C89D1ED9…`, `1C96D508…`, `5F0A5331…`）。
  - `resources/runtime/modules/模块16_TUI终端面/target/release/eureka-tui.exe` 与 `modules/.../target/release/eureka-tui.exe` 字节一致（2,949,632 bytes；sha256 `571B2100…FE3F83BB`；mtime 2026-12-18 21:11:44）。
  - `cherry-studio-v1.9/out/main/index.js` 27,258,264 bytes / mtime 21:11:08 / sha256 `D4A9C1DF…53ED2`，命中 `KERNEL_CONTEXT_OVERFLOW_CODE/ACTION_MESSAGE` 与 `model_context_overflow`；与 GROUP_REPORT 一致。
  - `resources/runtime/modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 与生产契约逐字一致（sha256 `BD43C731…97A94`，mtime 16:31:02）。
- 结论：**未发现影响本次打包或运行的陈旧代码**；仅有上文 B3 的超时兜底非溢出路径陈旧用法（低-中危，非本次引入）与 2 处注释/文档轻微漂移。

## 三、配置 / 打包影响（重点）

### 事实

1. **当前值**：`modules/模块i_EurekaProkaryon/contracts/provider_contract.json:9-14`
   - `providers.deepseek.models["deepseek-flash"] = { "model":"deepseek-flash", "limit": { "context": 1380000 } }`。
   - `resources/runtime` 暂存副本同内容（sha256 `BD43C731…97A94`）。
   - 历史记录对照：`current-note.md:971` 记「deepseek 三 ref `deepseek-v4-flash/pro`、`deepseek-flash` 按人类裁决=1000000」；当前文件实际为 1380000，属需澄清/更正的偏差值。
2. **打包种子如何消费 context**：
   - `cherry-studio-v1.9/src/main/services/runtime/packagedBootstrap.ts:216-243`：首启把随包 `runtime/modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 复制到 `<userData>/eureka/provider/provider_contract.json`（dest 不存在才复制，不覆盖），并注入 `EUREKA_PROVIDER_CONTRACT`；核的 `ProviderRunnerPool` 读该契约的 `limit.context`。
   - `prokaryonProviderContract.ts:342-362` `mergeProviderIntoContract`：同步 Cherry provider 时保留既有 `limit.context`（除显式 ref 覆盖），因此种子值 1380000 不会被普通 `syncKernelProvider` 自动改掉。
   - 设置页改 context 的通道存在：`EditModelPopup.tsx:42-60` → `window.api.eurekaProviderLimits.sync` → `ipc.ts:1156-1161` → `prokaryonProviderContract.ts:522-540` `syncModelContextLimit`（explicitLimitRefs 覆盖该模型 `limit.context`）。
   - `scripts/packaging-preflight.js:869-875` 仅检查契约种子存在性（源仓库 + staged runtime），不校验 `limit.context` 数值；`before-pack.js:1374-1381` 同样只做存在性必检。
   - 其它模型：`deepseek-v4-flash` / `deepseek-v4-pro` 以及 `opencode-go` 多数模型为字符串形（无 `limit.context`）→ 按设计不自动压缩、不生效，需用户设置页补齐；`MiniMax-M4` / `minimax.DeepSeek-Flash` / `opencode-go deepseek-v4.1-flash` 为 1000000，`eureka-local` 32768。
3. **影响推演（deepseek-flash）**：
   - 实际窗口约 **1,048,576**（`current-note.md` 根因现场：`total_tokens=1,048,576=2^20` 时出现 `model_http_400`；GROUP_REPORT/CONTRACT 均记实测约 1,048,576）。
   - 当前 90% 阈值 = `1,380,000 * 0.9 = 1,242,000`，高于实际窗口 → provider 上报的 `prompt_tokens` 在触发前就到顶被 400 拒绝；**自动压缩永不触发**。
   - reasoning-only 守卫条件为 `prompt*10 >= 1,380,000*9` 或 `total_tokens >= 1,380,000`；实测 `total_tokens≈1,048,576` 也不满足 → 若 provider 以 HTTP 200 返回 reasoning-only 满上下文，仍会落 `interrupted(resumable=true)+enqueue_resume`（即原问题的「回合中断」路径，可能循环续跑）。
   - HTTP 400/413 且正文含 `context length` 等特征时，`model_runner` → `model_context_overflow` → GUI/TUI 可行动文案仍正常生效（这是当前唯一能兜住的溢出显示路径）。
   - 打包影响：全新安装首启复制同一 1380000 种子（除非用户已有 dest），因此新装用户默认即处于上述状态。

### 严重度与建议

- **严重度：高（功能有效性）/ 中（有 HTTP 400 显示兜底）**。核心是「打包种子值错误使新功能默认不生效」，不是崩溃类阻断。
- **是否需要打包前调整**：建议**打包前调整** `deepseek-flash.limit.context` 为实测值（约 1048576，需人类确认最终值；同时注意源 `modules/.../provider_contract.json` 与 staged `resources/runtime/...` 副本同步，当前两者一致）。这属于配置/契约种子变更，本审计按约束**未自行修改**。
- **若人类决定打包前不动**：必须把它作为**显式人类设置提醒**（非可选）：安装后进入设置 → 模型服务 → `deepseek` → `deepseek-flash` → 填写/更正 context（约 1048576）并保存，使写回核契约；同时告知：未填 `limit.context` 的模型不会自动压缩（按设计），`MiniMax` 等已填 1000000 的模型按其值生效。

## 四、测试复核（限时，原始输出已落盘）

| 范围 | 命令（要点） | 结果 | 原始输出 |
|---|---|---|---|
| 内核 8 文件 | cwd 仓库根：`python -m pytest modules/模块i_EurekaProkaryon/session/{test_context_auto_compaction,test_context_overflow_signal,test_compaction,test_compaction_lifecycle,test_compaction_http,test_compaction_redteam,test_mod17_reasoning_only_guard,test_failed_terminal_error_code}.py -q -p no:cacheprovider` | **102 passed in 3.98s**（总耗时 5.28s，RC=0） | `test_reports/packaging_prep_20261218/context_microchange_audit/kernel_pytest.txt` |
| TUI | cwd `modules/模块16_TUI终端面`：`cargo test --offline` | **676 passed; 0 failed; 1 ignored**（4.59s，总耗时 5.24s，RC=0） | `.../tui_cargo_test.txt` |
| GUI（主目标） | cwd `cherry-studio-v1.9`：Python `subprocess` 调 node.exe `node_modules/vitest/vitest.mjs run src/main/services/agents/services/__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts --project main`（无窗旗标） | **1 passed (1) / 21 tests passed**（3.16s，RC=0） | `.../gui_vitest_EurekaAgentService.wp4TerminalReconcile.txt` |
| GUI 复跑（GROUP_REPORT 差异项） | 同法复跑 `EurekaAgentService.canonicalAxes.test.ts` 与 `EurekaAgentService.terminalFrame.test.ts` | **canonicalAxes: 24 passed (24)；terminalFrame: 20 passed (20)**，均 RC=0 | `.../gui_vitest_EurekaAgentService.canonicalAxes.txt`、`.../gui_vitest_EurekaAgentService.terminalFrame.txt` |

- GROUP_REPORT 记录的 `canonicalAxes` 5 例 / `terminalFrame` 9 例失败（`vi.mock('../SessionService')` 相对路径未拦截真实模块，`Database initialization failed: app.getAppPath is not a function`）**本次同环境复跑未复现**，两文件全绿；测试 stderr 仅见 `[portSpectrum] bridge sidecar 缺席/未就绪` 显式 WARN，非失败。结论：该差异更像环境/时序/调试插桩残留导致的偶发，不似本组 diff 引入；本次复跑结果支持「非本改动回归」。
- 测试脚本辅助：`.../run_gui_tests.py`（仅调用 node vitest，无构建）。

## 五、残余 / 建议（不越界执行）

1. **打包前（需人类/主线程决策）**：修正或确认 `provider_contract.json`（源 + staged）`deepseek-flash.limit.context`；否则把「设置页改 context ≈1048576」列为显式交付提醒。这是本次唯一高风险项。
2. **GUI 写面闸门包（既有）**：`kernelCredentialErrors.ts` 仍未列入 cherry 写面、仍只有通用 `model_*` 映射；当前 `EurekaAgentService.ts::describeKernelContextOverflowFailure` 覆盖三处终态路径、行为已覆盖，但建议后续归并避免双源文案。
3. **GUI 相邻缺陷（建议后续，不阻断本次）**：`lookupKernelTerminalFailure` 非溢出分支 `:1988-1992` 应同步使用 `terminalErrorCodeOfState` / `terminalReasonOfState`，避免真实桥严格整形下非溢出 failed 超时兜底丢失错误码/原因；同时更新 `:1971` 陈旧注释。
4. **文档同步小项**：变更档 §二/§5.1 称自动 failed 事件带 `initiator="agent"`（实际只有 `auto:true`）；GROUP_REPORT/变更档个别行号引用轻微漂移（如 4719→4748、6882→6911），仅文档级。
5. **激活前提（沿用 GROUP_REPORT）**：内核 Python 改动需重启共享核（23336）才在运行态生效；Cherry 需重载/重启加载新 `out/`；TUI 需重新拉起新 `target/release/eureka-tui.exe`；真实 provider 端到端活测仍未在本审计内执行（只读/不重启约束）。
6. **未发现**：`public/**`、`.eureka/**`、根 `AGENTS.md`、`provider_contract.json` 在本审计中均未修改；未执行任何打包/构建/进程操作。
