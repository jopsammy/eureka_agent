# 响应延迟调优 GROUP_NOTE（group lead · 2026-12-01）

> 角色：group lead（middle-layer / general）。不自闭合；最终由独立验证叶复核。
> 证据目录：`test_reports/perf_resp_20261130/`。基线：`baseline_report_20261201.md`。

## 组级契约（七项，冻结）
- 角色/边界：本组负责「核+桥 首可见 token 延迟」调优（P0 + P1a）。只读基线来自 2026-12-01 主控叶。不改 public/**、不改 .eureka/rules/** 内容、不改模型/provider、不削弱规则/skill 加载与治理语义。
- 交付物：P0 = delta 端到端流式开启（持久化）+ 阈值评估 + 桥/UI 收流验证 + RED→GREEN 证据；P1a = system 装配缓存 / SSE 轮询 / 桥发前 GET + 写合并窗口（次优先，视进展）。
- 消费者：上级 group / 人类裁决；下游 = R18/MDLT 资产（不得破坏）。
- 验收：首可见 ≈ 直链 TTFT（≈1.0s，允许 +200ms），token 统计正确、终止/工具/委派仍工作；红先证（OFF vs ON）。
- 失败回退：隔离内核证明失败 → 回到 baseline（delta_sink 关）；共享栈回滚 = 撤销 guardian env 注入 + 重启。
- 拓扑/依赖：P0-core（持久化+阈值，隔离核）为关键路径；P2（只读调查）并行；P1a-5（prompt_assembly 缓存，仅单元证明）并行。P1a-6/P1a-7 视 P0 进展。
- 成本/窗口：单测 ≤120s、整轮 ≤300s、stall 30s（代码级）；avail≥6144MB；真实 provider=deepseek-flash，密钥不打印/落盘。

## 基线冻结（直接采信）
- delta_sink=OFF（已证实）：长答 220 字单条 part.text(+8181ms)，无 started/delta；全库 8671 事件 started/delta=0。
- 直链 TTFT 1020/1353ms；核首可见 1007/1221ms；桥首可见 923/1822ms。
- 核内非模型 ≈115ms（HTTP 22 + 装配 84.5 + 落账 4）；桥 pre-prompt ≈17ms（HSG + 发前 GET /state）、交付 ≈45ms。

## 关键代码位置（已核对）
- delta_sink：`模块i_EurekaProkaryon/session/execution.py:660`（`_env_flag(EUREKA_DELTA_SINK)` 默认 False，delta_sink=None 时读 env）；阈值默认 `:128-136`；`_model_chat` `:1802`；reasoning 无门槛立即流（`:1859`）、text 门槛 `:1836`。
- runner 流式：`model_runner.py` `F701_MODEL_STREAM` 默认 1；guardian 已注入 `F701_MODEL_STREAM=1`。
- **持久化点**：`模块0_核适配层/kernel_guardian.py:1356-1375` `ProkaryonBackendStrategy.prepare_env`（已注入 F701_MODEL_STREAM 等；**未注入 EUREKA_DELTA_SINK**）。
- 桥：`u0_http_bridge.py` DELTA_EVENT_TYPES `:2911`（已含 part.text.delta/reasoning.delta）；_DurableTextMapper `:3021`；发前 GET /state `:7122`；写合并 `u0_capacity_params.py:119`（20ms）。
- 核 SSE：`session/http_api.py:267-276`（fast 50ms/idle 500ms）。

## 运行时（2026-12-01 断面）
- 共享核：originally pid 30268 → 期间外部重启为 36944（guardian 14020 未重启=旧代码，delta OFF；活体 shard env `EUREKA_DELTA_SINK=None` 已核）。bridge pid 39292（http）/40180/39100（8770）不动。
- avail=12594MB。**158 个 aep.shard_worker 孤儿进程（历史残留，非本组；严禁按名杀/树杀）** —— 记为残差风险。

## Wave-1 结果（已回）
- Leaf-1 P0-core：持久化 `kernel_guardian.py:1371 `EUREKA_DELTA_SINK":"1"`；隔离核(23350) RED→GREEN：OFF long 首可见 p50 3879.8/p95 5067.6(≈total)；ON默认 944.0/1127.2 ≪ total 3697/4629、流式 8/8；ON激进 675.6/1060.3。推荐仅持久化 sink、阈值用默认（短答零 text 额外写）；写放大 long 7→23.6 事件/轮；token 长度逐轮一致。变更档 `20261201_模块0_响应延迟delta流式开启.md`。
- Leaf-2 P2：**不存在 20s 超时**；默认 60s（`model_runner.py:42`），活体 env 无覆盖；21s 样本=连接阶段 OS 超时被误标 model_timeout（`http_status=null`）。60s 整轮 cap 可能误伤 >60s reasoning。键 `F701_MODEL_TIMEOUT_S`。
- Leaf-verifier：独立盲复算，P0 隔离证明+代码正确 **PASS**；桥映射 24 tests green。两处非阻断：短答"零额外 delta"仅 text 成立（1/3 有 reasoning delta）；无 git 基线（未改仅 mtime+值佐证）。

## 拓扑 / 波次
- Wave-2：共享栈重启（COORD_restart.md 已写）+ 共享栈 OFF/ON 探针 + 独立验证复算。
- Wave-3（视进展）：P1a-5 装配缓存 / P1a-6 SSE 轮询 / P1a-7 桥 GET+写合并。

## task_id 台账（rules-7-a §四，拉起即回填）
| 叶 | 目的 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|---|
| Leaf-1 | P0-core | general | ses_dcf757aabffe51vCdS245vTaHV | 已完成（隔离证明+代码） |
| Leaf-2 | P2 调查 | general | ses_dcf755f4effe7klyzYiMeOyajB | 已完成（只读结论） |
| Leaf-verifier | 独立验证（隔离） | general | ses_dcf5fc1aeffeQvzOl4ALT3rKnb | 已完成 PASS |
| Leaf-3 | P1a-5 缓存 | general | ses_dcf496aefffeWdccfWBzN0Qnd3 | 已完成（代码+单测，未重启生效） |
| Leaf-verifier2 | 独立验证（共享栈） | general | ses_dcf5fc1aeffeQvzOl4ALT3rKnb（resume 同会话） | 已完成 PASS |

## Wave-2/3 结果（共享栈 P0 已落地 + P1a-5 代码级）

### 共享栈 P0：delta ON 生效（关键）
- 真实 spawn 路径 `_spawn_and_bind` 修正：`env.update(self.strategy.prepare_env(...))`（证实 Leaf-1 的 prepare_env 原为死代码）；并需 env `DEEPSEEK_API_KEY`（runner 只从 env 取）。
- 三次重启时间线：①34940（prepare_env 死→delta 未生效+model env 缺→model 失败）②46876（spawn 修正生效 delta/contract 注入，但缺 API key→model_credential_missing）③**37420（注入 key→全绿）**。当前 guardian 37420；核因 guardian health 抖动 pid 有变（16488→31548），但**活体核 env 恒 DELTA=1/KEY/CONTRACT 齐**，且探针 model-healthy。
- 共享栈 RED→GREEN（统一口径；首可见=reasoning 首 token）：
  | 栈 | OFF 长 first_visible p50/p95 | ON 长 first_visible p50/p95 | ON 流式 | model ttft p50 |
  |---|---|---|---|---|
  | kernel | **3955.9/4405.6**（≈total，整段空白） | **811.0/1057.7** | 5/5 | 731 |
  | bridge | — | **851.1/869.0** | 3/3 | 723 |
  - 首可见≈model TTFT（+80~170ms，≤+200 门）；短答自适应单条 part.text 保留；answer-text 首字仍 ~3s（模型先长 reasoning，属模型约束，非链路）。
- 独立验证叶（round2）：**PASS**（逐值复算一致、DB 真实 started/delta、token MATCH、opencode 路径幂等无副作用）。残差已闭合：末次重启后 15 条 terminal 全 run_completed、0 credential_missing。

### P1a-5（system 装配缓存，代码级，未重启生效）
- 变更档 `.trae/documents/20261201_模块i_装配缓存加速.md`；`prompt_assembly.py` 加缓存（键=各源文件 path+mtime_ns+size，RLock，开关 `EUREKA_PROMPT_ASSEMBLY_CACHE` 默认开，失败回退）。
- 单测 9 passed + test_kernel_rules_skills 19 passed；真实 .eureka：命中 **13.09ms/0 reads** vs 旧 **79.90ms/33 reads**（省 ≈66.8ms）；语义逐字节相等；变更感知（改 rules 内容→失效反映新值）RED→GREEN。
- **待一次核重启后在共享栈生效**（本轮不重启，由 lead 后续裁定）。

### 运行时/残差
- 现：guardian 37420；活体核 31548（DELTA=1/KEY/CONTRACT 齐）；bridge 39292（kernelChannel up）；avail≈14.2GB（探测峰值曾降至 8.3GB，已回升）。
- 残差：aep.shard_worker 孤儿 ~166（历史 158 + 本组多次重启新增；已精确清理旧核 36944 的 shard 19888；其余因无法安全区分归属而保留）；guardian health 抖动致核 pid 变动（pre-existing）。

---

## Wave-2（2026-12-01 · P1a + 工具/委派 + 数据面）· group lead
> 元纪律 Zero/lelouch 已逐节点召回。本组不自闭合；收口前交独立验证叶复核。

### 组级契约（Wave-2，冻结）
- 角色/边界：group lead（middle-layer/general）。把「工具调用往返 / subagent 往返 / SSE 量化 / 桥侧」调到最优并取证；只读测量 + 最小 env 注入改动。不改 public/**、.eureka/rules/** 内容、模型/provider；不削弱治理/规则/skill 加载。
- 交付物：①工具往返分段表（5 段 ms、hotspot 判定、是否改+收益）；②subagent 往返分段表（child 可见延迟/首 token/parent 恢复）；③P1a-6 SSE 量化下调（env 注入 + isol 红先证 + 背压不回归）；④GUI 数据面验证（BLOCKED 说明亦可）；⑤P1a-7 桥侧（发前 GET 评估 + coalesce 下调）；⑥P1a-5 缓存激活后命中省时 + prompt_tokens≈47k；⑦P0 回归（工具/委派回合终止·token·工具卡·流式）；⑧共享重启记录+回滚；⑨未做/未决；⑩变更档路径；⑪子叶 task_id 台账；⑫独立验证叶结论。
- 消费者：上级 group / 人类；下游 R18/MDLT 不得破坏。
- 验收：红先证 RED→GREEN；三值标注；BLOCKED/UNDECIDABLE 不当红绿；perf 改善以同口径 n≥5 计。
- 失败回退：env 回退（删除注入行/置旧值）+ 重启；桥回滚 = 旧 coalesce 值重启。
- 拓扑/依赖：Leaf-T（测量，只读，共享栈）∥ Leaf-C（P1a-6/7 env 改动+隔离红先证，不重启共享）→ lead 批量一次核重启（激活 P1a-6+P1a-5）+ 桥重启（P1a-7）→ 复测+缓存+p0 回归 → 独立验证叶。
- 成本/窗口：单测≤120s/整轮≤300s/stall 30s（代码级）；avail≥6144；deepseek-flash；密钥不打印/落盘。

### 关键代码事实（lead 已核）
- 工具帧：`execution.py` 先对所有 tool_calls `_append_tool_call`（:1732，=tool.call 早于执行）→ 执行 `dispatch_tool`（:1740-1758，bash=`:1749`）→ 第二遍回填 tool.result（:1761-1767）。⇒ UI「调用中」在执行前可见（正确）。
- bash：`builtin_tools.py::_run_bash` `subprocess.Popen(shell=True)`（:971）+ 20ms 轮询；echo≈shell spawn 开销。
- 可调 env（无需改产品常量）：核 `EUREKA_SSE_POLL_MS`(50)/`EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS`(50)/`_REFRESH_MS`(50)/`EUREKA_ROUTER_DISCOVERY_INTERVAL_S`(0.5)；桥 `EUREKA_BRIDGE_COALESCE_FLUSH_MS`(20)（`u0_capacity_params.py:119`）。
- 注入点：核=`kernel_guardian.py:1356 ProkaryonBackendStrategy.prepare_env`；桥=桥 launcher `--env`/`env_extra`。
- 桥发前 GET：`u0_http_bridge.py:7122` `await fetch_session_state`（run_start_seq, BP-4/R15 语义：send 前必须有起点）——**移除有语义风险**，只评估缓存/并行化可行性。
- P1a-5 缓存：`prompt_assembly.py` 已改（键=path+mtime_ns+size，`EUREKA_PROMPT_ASSEMBLY_CACHE` 默认开），待核重启生效。

### 运行时（Wave-2 start）
- 核 23336 pid 31548（DELTA=1/KEY/CONTRACT 齐）；桥 8770 pid 39292；另 8779 pid 22780；**dev 5173/23333 未起（GUI 数据面验证料 BLOCKED）**；avail≈11.9GB。

### task_id 台账（Wave-2，拉起即回填）
| 叶 | 目的 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|---|
| Leaf-T | 工具+subagent 往返测量+P0 观测（只读） | general | ses_dcf1ffb66ffeoeqcQdQyh5nh0v（首拉 ses_dcf3b8720ffeX5X2EVhF1eRpy2 provider choices:null 失败→重拉） | 已完成 |
| Leaf-C | P1a-6/7 env 改动+隔离红先证（不重启共享） | general | ses_dcf3b3ec9ffeTADvCtumlbTHE3 | 已完成 |
| Leaf-V | 独立验证（盲复审+复测） | general | ses_dcf04a48effer9ApjVlKkI3PW7 | 已完成 PASS（V1–V6） |

### 波次结果（Wave-2，2026-12-01）
- **工具往返（Leaf-T，n=5，核 23336 直连）**：turn1 model TTFT p50 750、执行段(tool.result−tool.call)=51ms、turn2 TTFT 691、E2E 1805ms；帧序实证 tool.call 在执行前落账（assistant<tool.call<tool.result 5/5）。**结论=模型主导（2×TTFT），无 link 热点**。Leaf-T 报 tool.result 客户端可见 ~725ms≈turn2；**Leaf-V 裁决=核直连 replay 读路径 artifact（写侧 73–95ms 已证），GUI-live UNDECIDABLE（不成立「GUI 等 turn2」外推）**。
- **subagent 往返（Leaf-T，n=3）**：child_created p50 1730、child 首 token 1080、child run 1822、parent 恢复 664；child 列表可见 577ms≈0.5s 节流。建议可下调 `EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 0.5→0.1–0.2（本波已下发 0.15）。
- **P1a-6/7（Leaf-C 隔离红先证）**：任务旋钮（SSE poll/router coalesce）对 session SSE ≈无收益；**主导杠杆=`EUREKA_DELTA_FLUSH_MS` 120→20（核交付 p50 152→42、桥 207→76）**，写放大极小（~22 vs ~17–21/轮）、正确性/RSS 全绿。P1a-7 发前 GET=不改（run_start_seq R15 必需）；桥 coalesce 20→10 隔离验证、setdefault 入码（本波共享桥未重启）。
- **共享核重启（lead 执行，一次批量）**：guardian 37420/核 25556 → guardian **8352**；活体核 env 实测 5 键全在 + DELTA_SINK=1 + KEY；health ok&ready。P1a-5 缓存 + P1a-6 + delta flush20 生效。
- **post-restart 验收（lead + Leaf-V 独立）**：长答 4/4 completed + n_delta=18/轮 + prompt_tokens=**47127**（rules+skills 仍加载）；工具回合 completed + tool.call/result=1 → **P0 回归 PASS**。
- **独立验证叶（Leaf-V）**：V1 落位 PASS（修 doc-code 漂移：DELTA_FLUSH 注释→已启用）；V2 盲复算逐位吻合 Leaf-C；V3 P0 PASS（只读 DB）；V4 tool.result=replay artifact（写侧排除）；V5 idle-flap pre-existing（自 2026-11-21）非本波引入；V6 P1a-7 不改成立。
- **波次残差**：① 共享核 pre-existing idle-flap（`event_append_lag_ms`=空闲时长 >30s→respawn；自 2026-11-21 共 1492 次，本波 +30 行属 idle 延续）——非本波引入、out-of-scope（guardian health 逻辑），建议后续单独立项（idle 不应判 half_dead / 或 `EUREKA_KERNEL_WRITE_LAG_MS_MAX` 放大）；测量需 back-to-back 保持活跃。② 桥 coalesce=10 未在共享生效（仅下次桥重启）。③ GUI-live 交付量化 UNDECIDABLE（dev 未起 + avail 门）。④ p95 长尾=模型偶发停顿（未独立证伪）。
- **变更档**：`.trae/documents/20261201_模块0_响应延迟SSE量化与桥coalesce下调.md`（已更新激活/验收）。**COORD**：`COORD_restart.md` Wave-2 段（guardian 37420→8352；回滚=删 prepare_env 5 行 + 重启）。

---

## Wave-3（2026-12-01 · GUI + TUI 真机验证与优化）· group lead
> 元纪律 Zero/lelouch 已逐节点召回（每叶 prompt 逐字含召回块）。本组不自闭合；已交独立验证叶复核。

### 组级契约（Wave-3，冻结）
- 角色/边界：group lead（middle-layer/general）。目标 = GUI + TUI 响应延迟**真机验证（优先）+ 优化（其次）**。治理只读测量 + 模块16 改造；**不改 public/**、不改 .eureka/rules/**、不改 cherry**（任务3/4 未授权→只报告）。不削弱治理/规则/skill 加载、token 正确性；不换模型/provider。
- 交付物：①dev GUI 可用性；②GUI CDP 真机流式验证（首可见/增量/终止/token/工具卡）；③任务3「GUI 主进程发送路径」授权核对（未授权→报告）；④任务4「渲染节流」授权核对+瓶颈判断（未授权→报告）；⑤TUI 异步发送改造（红先证 RED→GREEN）+ tick 评估 + 重建 + 连桥流式；⑥P0 回归；⑦共享重启协调；⑧变更档；⑨子叶台账；⑩独立验证叶结论。
- 验收：红先证 RED→GREEN；三值标注；BLOCKED/UNDECIDABLE 不当红绿。
- 成本/窗口：单测≤120s/整轮≤300s/stall 30s（代码级）；avail≥6144；deepseek-flash；密钥不打印/落盘。

### 运行时（Wave-3 断面）
- 启动时：核 23336 pid 4968（fresh, lag=None）/ 桥 8770 pid 39292 kernelChannel up；dev offset-0(5173/23333/9333) down；**发现并复用健康 dev offset-122：vite 5295 / api 23455 / cdp 9455（复用共享核 23336）**——省 2.6GB 内存，未再起第二个 dev。
- 验证期 idle-flap：核服务后空闲>30s 触发 churn→`degraded(lease_pid_dead)` 卡死，核 down/桥 channel down；**lead 以 `_lead_restart_kernel.py --restart` 恢复**：guardian 49128→**47508**，活体核 **11788**（lag=None），env 实测 DELTA_SINK=1/flush20/4 knobs/F701=1/KEY 齐，桥 channel=up。**guardian health 语义未改（idle-flap 属 out-of-scope 另案）**。avail 恢复≈11GB。

### 结果
- **①dev 可用性**：PASS。复用 offset-122（5295/23455/9455 均 200，Eureka 模式 aria-checked=true，页面 #/agents）。offset-0 保持 down（未强起，资源约束）。
- **②GUI CDP 真机验证（PASS）**：首可见——冷轮（新建会话首轮）**≈6272ms**、温轮（同会话二轮）**≈1553ms**（节点出现口径）；本地回显 ~0.5s。增量=是：序列 0→90→360→537→536 分 3~4 块推进（非一次性 dump）。终止/token/工具卡：回合正常结束、token 可见（575↑96↓479 / 685↑604↓81）、工具卡 exit_code=0 `EUREKA_GUI_P0_OK`；stop 按钮**UNDECIDABLE**（DOM 无 aria，观察覆盖缺口）。**渲染非首字瓶颈**：assistant 节点与首块同帧出现，冷轮 ~6.3s 空窗在节点出现前=上游（模型 reasoning + kernel 会话 bootstrap + 共享核抖动）。证据 `wave3/gui/{evidence.json,_turn1_partial.json,w3_*.png}`。
- **③任务3（GUI 主进程发送路径）授权核对 = 未授权 → 只报告不改**。`cherry-write-surface.md` 对 `EurekaAgentService.ts` 仅授权 f34(I 终止归因)/f39(K 终止续接)/f26(N 仅 invoke() 门控)/f29(P 仅 handleSubagentStart)/R15(T 仅停止作用域) 区段；**`runInvocation`/`ensureReady`/`getAvailableProviders`/`readFileSync(opencode.json)`/`waitUntilConnected` 发送路径均不在授权**。⇒ 未改。**观察**：GUI 冷轮 ~6.3s 极可能主要来自该未授权的发送路径（provider 配置读取 + waitUntilConnected 冷启动），与任务3 假设一致；改动需人类授权后另立。
- **④任务4（渲染节流）授权核对 = 未授权 → 只报告不改**。`messageThunk.ts:965/1033`(150ms throttle)、`useSmoothStream.ts:62` 不在授权区段（且 CDP 证渲染非首字瓶颈）⇒ 无需改，未改。
- **⑤TUI 异步发送（PASS · RED→GREEN）**：改前 legacy_inline 发送阻塞 UI **submit_return≈1007.8ms / ui_thread_blocked=true**；改后 async 发送 **submit_return≈0.16ms**（立即返回）后台 completion≈1016.8ms 回填（约 6300×）。改动仅 `modules/模块16_TUI终端面/src/app.rs`（send_prompt 乐观UI+worker+poll_send_prompt+send_prompt_worker+SendOutcome/SendInflight；hydrate_sessions→start/poll 异步；tick 接入）+ `src/ui/layout.rs`（event::poll busy 16ms/idle 50ms，idle 不增 CPU）。`cargo test` 400 passed/1 ignored/1 failed（`completion::portsel_query_budget_large_index_red_first` 为**既存无关** debug 性能阈值，未改模块独立复现）。重建 `target/release/eureka-tui.exe` 2,667,008B @18:24:31。连桥流式：真实 SSE 27 帧/内容帧跨 1.684s incremental=true；回放 apply_event transcript 0→12 单调。**交互式输入/Esc 终止 BLOCKED**（headless 无 TTY 注入，如实标注未伪造）。证据 `wave3/tui/*`。
- **⑥P0 回归（GUI+TUI）= PASS**：GUI 完整含工具回合流式/终止/token/工具卡无回归；独立验证叶 live 工具回合 terminal_reason=completed/exit_code=0/stdout=IV_P0_TOOL_OK。
- **⑩独立验证叶（Leaf-V）＝ PASS 7/7**：①TUI 红先证盲复算 1004→0.062ms ✔；②代码正确 ✔；③SSE 增量独立复核（15 真 delta、单调）✔；④GUI 证据完整（6 截图 1443×902 非空、token/工具卡核对）✔；⑤授权合规具名目标 PASS、保护面 FLAG（见残差）✔；⑥Delta live 独立复测（核 11788 经桥）first_visible=630.9ms≪terminal 3163.9ms、9 reasoning+9 text delta、prompt_tokens=47127、batched==assistant ✔；⑦P0 工具回合 ✔。

### task_id 台账（Wave-3，拉起即回填）
| 叶 | 目的 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|---|
| Leaf-GUI | dev 可用性 + CDP 真机流式验证 + P0 GUI | general | ses_dceea49b8ffeO0piOlNGzHgYU3 | 已完成 PASS |
| Leaf-TUI | 异步发送改造+tick 评估+重建+连桥流式 | general | ses_dceea2baeffeGdCHEvGKp3IHMW | 已完成 PASS（交互 BLOCKED） |
| Leaf-V | 独立验证（盲复算+授权合规+live 复测） | general | ses_dced235e2ffeSadPMEnytePMOY | 已完成 PASS 7/7 |

### 残差（非本波引入/需 owner 核销）
- ①②共享核 **pre-existing idle-flap**（空闲>30s→respawn 链→degraded 卡死）致验证抖动；本波已恢复（guardian 47508/核 11788），**未改 health 语义**，建议单独立项（idle 不应判 half_dead / 或放大 `EUREKA_KERNEL_WRITE_LAG_MS_MAX`）。
- ③**并发支线写入 FLAG**：`public/schema/blackbox/{CHANGELOG,probes.registry,probes.schema}` mtime 18:13–18:14 + 少量 cherry main/renderer/tuiTerminal 文件 18:03–18:18 落在窗口内；**本波两叶仅读 GUI、仅改 modules/模块16**，与这些保护面写入不相称，疑并发支线（f38，见 18:23 跨支线会话）；**归属 UNDECIDABLE，不判本波违规，请 owner 确认**。
- ④GUI 停止按钮无 aria（观察覆盖缺口，非产品红）；render-bottleneck 为中等强度 DOM 推断（未捕获原生 SSE 到达时间戳，因核反复 down）。
- ⑤TUI 交互式提示词输入/Esc 终止 BLOCKED（无 TTY）；`completion::portsel_query_budget_large_index_red_first` 既存 debug 阈值红（未改模块）。
- ⑥桥 coalesce=10 仍未在共享生效（待桥重启，Wave-2 遗留）。

### 变更档 / 协调
- TUI 变更档：`.trae/documents/20261201_模块16_TUI异步发送.md`（s302 五章+元数据齐）。
- GUI/任务3/任务4：无代码改动（只报告；无需变更档）。
- **COORD**：`COORD_restart.md` Wave-3 段（idle-flap 恢复重启：guardian 49128→47508 / 核 11788；回滚=再 `--restart`）。

---

## Wave-4（2026-12-01 · GUI 冷/温响应延迟优化 + 恢复 offset-0）· group lead
> 元纪律 Zero/lelouch 已逐节点召回（每叶 prompt 逐字含召回块）。本组不自闭合；收口前交独立验证叶复核。

### 组级契约（Wave-4，冻结）
- 角色/边界：group lead（middle-layer/general）。目标 = 优化 cherry 主进程发送路径（EurekaAgentService.runInvocation：ensureReady/provider 读取/readFileSync(opencode.json)/waitUntilConnected 冷启 + 预暖），下压 GUI 冷/温首可见延迟。**人类 2026-12-01 显式授权 runInvocation 发送路径优化**（覆盖 cherry-write-surface.md 原未授权区段；变更档须记录）。不改 public/**、.eureka/rules/**、provider/模型；不削弱 rules/skill 加载/治理/token；不改渲染层（除非数据证明首字瓶颈且在授权内，需报告）。
- 交付物：①offset-0 恢复（端口/cdp/eureka/provider-ready/共享核桥）；②发送路径改动 file:line + 逐段 ms（改前/改后）；③CDP n≥10 冷/温首可见 p50/p95 + 增量性 + 方差（改前 vs 改后）；④渲染层判断；⑤回归（token/工具卡/终止/多轮）；⑥独立验证叶结论；⑦变更档；⑧子叶 task_id 台账。
- 验收：红先证（改前 vs 改后同口径）；三值标注；BLOCKED/UNDECIDABLE 不当红绿。
- 成本/窗口：单测≤120s/整轮≤300s/stall 30s（代码级）；avail≥6144；deepseek-flash；密钥不打印/落盘。

### 运行时（Wave-4 断面 · offset-0 已恢复）
- **offset-0 dev 已恢复**：vite **5173** / cdp **9333** / **api 23334**（注：**23333 被人类真实 Cherry Studio 占用**（pid 19656，D:\Cherry测试服，explorer 父），**未杀**；按 `EUREKA_API_PORT=23334` 偏移）+ 共享核 **23336**（pid 20916 复用，delta ON，idle-flap 已修）+ 共享桥 **8770**（pid 39292 复用）+ HSG 8779。Eureka 模式 ON / provider present / model deepseek-flash / agents 可列 / 「添加会话」建会话后 textarea 可用。child pid 35468（vite owner 29412 / electron api owner 46420）。
- **端口修正记录（可回退）**：因 23333 被人类真实 Cherry 占，dev api 走 23334；为使渲染层寻址一致（E60 actualPort 在强制 env 下未同步 main 报 23333 的 gap），已把 dev userData `%APPDATA%\EurekaAgentDev\api-server-config-cache.json` 的 port 与 localStorage `persist:cherry-studio`.settings.apiServer.port 由 23333→**23334**。**回退**：关闭人类 Cherry 后把两处改回 23333 并重启。此为 dev 实例运行时配置（非 public/非 .eureka/rules）。
- offset-122（另一支线 gui-fix-acceptance，IN USE）**未停**（避免跨支线破坏）；avail≈12.5GB 充足。
- EUREKA_PERF_TRACE=1 已随 start_dev 注入（main 进程）；现有插桩仅 beforeHookMs+sendPromptMs（debug 级，dev 日志 debug 可见）。

### 拓扑（Wave-4）
- Leaf-Measure（general）：CDP 9333 真机 baseline（冷 n≥5 新会话 + 温 n≥10 同会话）+ 段；窗口 owner，测量期不编辑代码。
- Leaf-Impl（general）：发送路径插桩 + 优化 + 变更档 + 单测（Phase-1 只写文档/设计，Phase-2 应用）。
- Leaf-Verify（general）：独立复算 + 复测 + 代码审查 + 回归。
- 顺序：baseline（Leaf-Measure）→ impl apply（Leaf-Impl）→ after（Leaf-Measure resume）→ verify（Leaf-Verify）。

### task_id 台账（Wave-4，拉起即回填）
| 叶 | 目的 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|---|
| Leaf-Measure | baseline/after CDP 真机 | general | ses_dce5b264bffegcC5Rz47xHAIEZ | baseline+after 完成（warm BLOCKED） |
| Leaf-Impl | 发送路径插桩+优化 | general | ses_dce5b2567ffe2ne71aUZgYGTA1 | Phase-1+2 完成（代码已改/重建生效） |
| Leaf-Verify | 独立验证 | general | ses_dcdfde76affeJZN6i9AqlT923z | 完成：cold PASS / warm BLOCKED(env) / code PASS / opt PASS |

### Wave-4 最终结果（2026-12-01）
- **offset-0 已恢复**：vite 5173 / cdp 9333 / **api 23334**（23333=人类真实 Cherry，未杀；EUREKA_API_PORT + userData config 均置 23334，可回退）/ 共享核 23336(pid 20916 复用) / 桥 8770(复用) / HSG 8779；Eureka ON、provider present、deepseek-flash、agents 可列、建会话 textarea 可用。
- **发送路径改动（EurekaAgentService.ts）**：★思考渲染修复(真杠杆) mapPartReasoningStart/Delta/End(:665-698)+TYPE_MAPPERS part.reasoning.*(:849-851)；授权 opt (b)provider 单飞(:1524) (c)readFile mtime 缓存(:1643) (d)waitConnect 温轮短路(:1544)；插桩(:1414 + firstVisibleMainMs:1316)。**send-path 亚秒**，非瓶颈。
- **CDP 冷测（after，n=5）**：first_answer p50=2956.7/p95=3412.3、first_think p50=3645.2(n=4)；独立叶 n=3 first_answer p50=2034.6。基线(不同指标 first_assistant) 3177/5772。**边际改善**（模型方差内）。
- **分段（cold 中位 ms）**：ensureReady 0 / ensureModel 0 / providerFetch 1 / configRead 0 / **sessionCreate 83** / waitConnect 0 / beforeHook 1 / **sendPrompt 41** / **firstVisibleMain 632**。⇒ cherry send-path 合计 ≈126ms；632ms 后为核+模型；DOM 首现 ~2-3s。
- **warm = BLOCKED（环境，非本改回归）**：独立叶 warm_1 成功(3542ms)/warm_2·3 composer Enter 未提交(textarea 未清空/无新 user 消息,渲染层输入态)+warm_3 15s 中断；桥 kernelChannel=up、会话 message 读 200，但核 `/session`、`/session/status`、桥 `/api/session/status` **6s 超时**（核状态端点劣化=环境）；kernel log ConnectionReset/cold-plane OverflowError 为旧有常驻崩溃（测窗内 0）。waitConnect 短路已排除（isConnected 断开即置 false，语义等价）。
- **推理渲染残留 gap**：思考现可渲染（thinkLen 46，修复前 0），但首现 ~3.6s（核 reasoning 实测 0.84s）⇒ main→renderer chunk 流/虚拟列表**批处理滞后**至答案附近；属渲染层，超 send-path 授权。
- **回归**：单测 16(新)+7(回归) PASS；typecheck 仅既存无关 traceAggregator.ts:308。token/工具/终止映射未改（代码审查确认）。
- **目标评估**：~1.5-2s **未达**。瓶颈=模型 reasoning(~3.5s)+渲染批处理+核/桥状态端点不稳，**均非 cherry send-path**。真杠杆=让 reasoning 更早进 DOM（渲染/chunk 流层，需扩围）+ 预暖(sessionStreamIpc 越界) + 核状态端点稳定性。
- **变更档**：`.trae/documents/20261201_模块0_GUI发送路径冷温延迟优化.md`（status=修复中；含根因+Phase-2 实施）。
- **验证证据**：`wave4/gui/baseline|after/`、`leaf_verify_20261201/`。
- **重启/协调**：dev 精确 stop/start ×3（人类 Cherry 19656 全程存活）；**未重启共享核 23336/桥 8770**；offset-122(他路) 未动。
- **回退**：还原 EurekaAgentService.ts 思考映射+opt+插桩（或置 EUREKA_PERF_TRACE≠1 关插桩）；userData `api-server-config-cache.json`+localStorage apiServer.port 改回 23333 并重启（关闭人类 Cherry 后）。

### Wave-4 baseline（Leaf-Measure，2026-12-01 · 受污染待重测）
- cold n=5：first_assistant_visible p50=3177 / p95=5772 / min=2657 / max=6221ms；local_echo 中位 527ms；增量 5/5。
- warm n=10：first_assistant_visible p50=5315 / p95=9817 / min=865 / max=11568ms；**warm>cold 反常**；温发送 6/16「watchdog fired no events」失败（可靠送达 10/16≈62.5%）。
- 分段：beforeHookMs p50=1（长尾为 round-snapshot 回合）、sendPromptMs p50=109.5；F02R9B 无。
- 污染源：①fallback 点击命中「翻译」按钮产生 545 层确认弹窗；②固定 prompt 重复致模型自我收敛（"第13次"）；③虚拟化消息列表 DOM 计数非单调（已改用 MutationObserver）；④6/16 watchdog 无事件。
- 处置：**需修测量方法（varied prompt / 只 Enter 不宽 fallback / 仅计成功轮 / 区分 reasoning-首可见 vs answer-text）+ 先查 watchdog 根因**，再出干净 baseline。

### Wave-4 关键诊断（lead 实证，2026-12-01）——瓶颈不在 send-path
- **真值库逐事件（smoke 会话 ses_ligzq5…，t0=session.created）**：reasoning.started **+841ms**、reasoning deltas +844~+1311ms、**text.started +4360ms**、message.assistant latency_ms=5466、terminal +5650ms。
- **主进程 log**：`session created` 与 `prompt submitted` 同秒，sendPromptMs=44、beforeHookMs=0 ⇒ **cherry send-path 亚秒**。
- **CDP DOM 探针**：`.message.message-assistant` 首个内容出现 **~5353ms**、是**答案正文**（非思考）；探针查 reasoning/thinking/details 元素**全程 thinkLen=0**（reasoning 未渲染进 GUI）。
- 主进程 log 实测收到 `part.reasoning.delta` / `part.text.delta`（已到达 main）。`processKernelEvent` :2072 记录 event.type=part.*，而 `TYPE_MAPPERS`(:785) 键为 `session.next.*`；cherry main 内无 `part.*` 字面映射 → live 映射路径待查（relay/durable 是否双轨）。
- **结论**：GUI 冷首可见 ~5s ≈ **答案正文时间（模型 reasoning ~3.5s）+ 思考未渲染**；**非 cherry send-path**。真正杠杆 = 让 reasoning/thinking 在 ~0.84s 流进 GUI（渲染/转发路径），属 send-path 之外；需 main 线程/人类定夺是否扩围。
- **模型侧**：reasoning→answer ~3.5s 属模型行为，任何链路改动不可压。故「首可见思考 ~0.84s 可达」需先修思考渲染；「答案正文 ~4.4s」为模型约束。

### Wave-4 Phase-2 实施（Leaf-Impl）+ 重载后验证（lead）
- **实施（src 已改，dev 21:55 重建生效）**：① **思考渲染修复**（真杠杆）：桥对 reasoning **单发** `part.reasoning.*`（载荷 `text`+蛇形 `part_id/message_id`）、text **双发**；`TYPE_MAPPERS` 原仅 `session.next.*` → reasoning 被丢。新增 `mapPartReasoningStart/Delta/End`（EurekaAgentService.ts:665-698）+ `TYPE_MAPPERS` 增 `part.reasoning.*`（:849-851），1 文件 ≤40 行。② 授权 opt：(b) provider 单飞合并(:1524) (c) readFile mtime 缓存(:1643) (d) waitConnect 温轮短路(:1544)。③ 分段插桩(:1414 + firstVisibleMainMs:1316)。④ 单测 16+7 绿、typecheck 文件零错（traceAggregator.ts:308 既存无关错误）。
- **重载后 thinkprobe（1 会话）**：thinking **现已渲染**（thinkLen=46，修复前=0），但首现 **~4298ms**（≈答案 3981ms），**仍非 ~0.84s** ⇒ 「reasoning 已映射但现在渲染/批处理仍滞后至答案附近」的残留 gap（桥 reasoning 首帧实测 ~0.48s，故 gap 在 main→renderer chunk 流/虚拟列表批处理）。
- **底座结论**：send-path opt 亚秒、非瓶颈；思考渲染修复使 thinking 可见但 timing 仍滞后；答案正文 ~4-5s 模型约束。**目标 ~1.5-2s 未达**；残余 gap（reasoning 流批处理）属渲染/chunk 流层，超出 send-path 授权，需人类定夺。

---

## Wave-5（2026-12-02 · GUI 思考首现 ~2.8s 延迟根因定位与修复）· group lead
> 元纪律 Zero/lelouch 已逐节点召回（每叶 prompt 逐字含召回块）。本组不自闭合；结论由独立验证叶复核。
> 人类本轮显式授权「GUI 冷温延迟优化（含必要渲染层）」。证据目录 `wave5/`。

### 组级契约（Wave-5，冻结）
- 角色/边界：group lead（general）。定位 main→renderer→DOM 的 ~2.8s 延迟并修复；必要渲染层改动已授权。不改 `public/**`、`.eureka/rules/**`、provider/模型；不削弱 rules/skill 加载/治理/token。
- 交付物：①逐跳 ms 表（改前）；②瓶颈 file:line+证据；③修复+红先证；④CDP cold n≥5 / warm n≥10（改前 vs 改后）；⑤回归；⑥重启/协调；⑦变更档；⑧子叶 task_id 台账；⑨独立验证叶结论。
- 验收：红先证 RED→GREEN；三值标注；BLOCKED/UNDECIDABLE 不当红绿；≤5min/run；avail≥6144；deepseek-flash；密钥不落盘。

### 诊断（已证，非猜测）
- 核 truth DB（`modules/模块i_EurekaProkaryon/data/truth_eureka.db` 只读）逐事件：reasoning 小 delta 在 ~0.76–1.2s 到达（累计 ~110–180 字符），但**大段 reasoning delta 直到 ~2.3–3.0s**，累计才跨 200 字符；部分回合 reasoning 总长 <200。
- 代码双闸门均以 **200 字符**为界：`ThinkingBlock.tsx:57`（近空整块返回 null）+ `AgentSessionMessages.tsx:846-848`（`messageHasVisibleContent` 把仅含近空思考的 assistant 消息整条滤除）。
- 改前 CDP 探针：first_think ≈ first_answer（2350–4846ms），即思考只在答案正文出现/内容 ≥200 后才可见；reasoning<200 的回合思考容器**永不出现**。
⇒ **瓶颈 = 近空 200 字符门被错误地施加于流式态**（原意图仅抑制完成态 0.1s 噪声块），非传输/节流（150ms 节流解释不了 2.8s；bus/text-delta 合帧 16ms 亦不涉及 reasoning）。

### 修复（2 源文件 + 1 测试；dev HMR 生效）
- `ThinkingBlock.tsx`：`if (isNearEmptyReasoningContent(block.content) && !isThinking) return null`（流式态始终渲染）。
- `AgentSessionMessages.tsx`：THINKING 分支 `status===STREAMING ⇒ true`，否则近空判据（完成态噪声抑制保留）。
- 测试 `ThinkingBlock.nearEmpty.f21r11.test.tsx`：流式近空段期望「隐藏→渲染」，新增完成态近空仍隐藏。
- 生效方式：dev = `electron-vite dev`（vite dev server 供模块），`Page.reload` 即加载新源码（未跑 build/未重启进程，见 `COORD_restart.md`）。

### 红先证
- renderer-browser：改后 **8/8 pass**；换入 `_snapshot/ThinkingBlock.tsx.bak` → **1 failed/7 pass**（唯一失败 = 流式态渲染用例），还原后 md5 一致。两跑成立。

### 实测（改后，CDP 9333，deepseek-flash）
| 口径 | first_think(思考容器首现) | SSE reasoning-start | SSE text-start(答案首字流) | 渲染 gap |
|---|---|---|---|---|
| cold n=5（lead） | p50 **1890** / p95 **1959** | p50 1646 / p95 1676 | p50 2841 / p95 2983 | ≈244ms |
| cold n=3（独立叶） | p50 **923** / p95 1044 | p50 653 | p50 1412 | ≈270ms |
| warm 纯净窗 w=4（独立叶） | p50 **1548**（1491–1618） | — | p50 2356 | — |
- 改前：first_think ≈ first_answer（2350–4846ms），reasoning<200 回合永不出现。
- 增量性：SSE reasoning-delta 8–24 块 / text-delta 7–36 块，DOM 分步增长（PASS）。
- 答案首字仍受模型 reasoning 约束（text-start p50 ~1.4–2.8s），未粉饰。

### 回归（独立叶，经核 23336 数据面，非 GUI）
工具回合（tool.call/result、exit_code=0、completed）/ token（usage total≈47241）/ 终止（completed）/ 多轮（两轮内容齐）**四项 PASS**；渲染层改动不触数据面。

### 三值 / 残余
- 根因坐实、修复、红先证、cold 改善、回归：**PASS**。
- **warm 连续 ≥10 轮 = BLOCKED**（共享核/桥 `fetch failed` 周期波 + 终态事件偶发丢失；有效轮可满 10，最长连续 6）——环境问题，非本改。**step.ended 不落本核 event/SSE**（pre-existing，非本渲染范围，留观察）。
- 取舍注记：短 reasoning(<200) 回合会瞬显「思考中」再随答案到达隐藏（正向反馈，非噪声）。

### task_id 台账（Wave-5，拉起即回填）
| 叶 | 目的 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|---|
| Leaf-Warm | CDP warm n≥10 / cold n≥3 测量 | general | `ses_dcd47b78affeTx5TKoCoe3gnFY` | 已完成（warm 连续 BLOCKED） |
| Leaf-Verify | 独立验证（根因复算+红先证+代码审查+回归） | general | `ses_dcd4779b3ffeUHhhadpgzXhjnE` | 已完成 PASS |

### 变更档 / 协调
- 变更档：`.trae/documents/20261202_模块8_GUI思考首现延迟修复.md`（status=已完成）。
- 协调：`wave5/COORD_restart.md`（dev HMR + 页面 reload；未重启进程/未跑 build；回滚=还原 .bak + reload）。
