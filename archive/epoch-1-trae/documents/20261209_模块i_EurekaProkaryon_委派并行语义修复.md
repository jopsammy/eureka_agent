---
timestamp: "2026-12-09 19:10:00"
issue_id: "模块i-20261209-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/prompt_assembly.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tool_specs_discoverability.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_prompt_assembly_system_hint.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tool_parallel.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_task_bash.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_task_child_error_passthrough.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_activity_epoch_linkage.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 批④：委派并行语义修复（LLM 意图并行 → 真并行）

> 性质：本批为**实现 + 红先证 + 回归**，不宣称全局闭合、不宣称技术全绿。
> 上位依据：人类 2026-12-09 指令「全面修复；使得 LLM 意图是并行的时候就是真并行」；
> 设计冻结 `20261209_模块i_呆反呆不呆语义与上下级联动_二次构想.md` §4/§5/§6/§7.3-7；
> 批①②③已落地（错误透传 / 模型墙 / suspend+activity_epoch）。
> **语义覆盖声明**：本批把批③ §7.3-7 的「task 600s 无条件切断」改为「600s 无进展窗口 + 3600s 硬顶」，
> 以满足本次人类指令；若需保留无条件 600s，回退本批 C4 即可（其余 C1/C2/C3/C5 独立）。

---

## 第一章 问题分析

### 1.1 现象（生产真相库只读取证，48h）

- `truth_eureka.db` 中带 `task` 的 assistant 消息 47 条：**32 条只有 1 个 task**，15 条 ≥2 个
  （10×2、3×3、1×4、1×5）。
- 可配对的 11 条多 task 消息：**子会话启动时间差 ≤0.15s、时间区间两两重叠** →
  同一条 assistant 消息里的 task **已经是真并发**（例：`msg_lcj55...` 4 个 child 分别 83.7/72.6/121.8/151.5s 并行跑完）。
- 68 条 task 结果：53 completed、**4 `task_timeout`**、**11 `task_failed`**；
  child 终态含 **10 次 `model_timeout`**。
- 600s 样本：`ses_ek7l2...` 600.1s、`ses_ir6qs...` 600.0s、`ses_cuojhun...` 600.1s，
  终态均为 `interrupted`——**健康长 child 被父侧 600s await 墙切断**。
- 混合批样本：`[bash, task×5]`（顺序第一遍）、`[task, grep]`、`[task, read×6]`。

### 1.2 根因（按影响排序）

1. **工具面没有并行委派 affordance**：`task` 的生产动态描述只说 delegate/child 用自己的配置
   （`builtin_tools.py:833-836`）；系统提示唯一教合批的是 `DISCOVERY_BATCHING_HINT`，且只点名
   glob/grep/list（`prompt_assembly.py:494-497`）。模型没有依据在同一条消息里发多个 task →
   32/47 条消息退化为「发一个、等一个」。
2. **批并行 all-or-nothing**：`PARALLEL_SAFE_TOOLS={glob,grep,list,read}`；含 task/bash 的批整批走
   顺序第一遍（`execution.py:2820-2852`）。task 异步臂虽能在第一遍快速返回，但**前置慢工具**
   （bash/question）会推迟 task 启动。
3. **第二遍顺序 await**：`execution.py:2855-2870` 按调用顺序逐个 `_await_async_task`。child 本身
   并发，但（a）后续 child 的 600s 计时从「被 await 到」才开始，超时基线被前一个 child 拉长；
   （b）一个慢 child 会推迟其余已完成 child 的结果回填（父模型必须等全部结果）。
4. **600s 是总时长而非无进展**：`await_child_terminal` 用 `now > deadline`（`builtin_tools.py:3741/3775`），
   健康但 >600s 的中层 lead 被 interrupt，父收到 `task_timeout` 后重派 → 串行感。
5. **失败/超时结果丢身份**：`_child_terminal_failure`（`builtin_tools.py:3609-3615`）与
   `_error(name,"task_timeout",...)` 的 content **不含 `child_session_id`**；多 task 批次里
   父无法把失败映射回具体 child，重派只能靠顺序猜。
6. **流式 tool_call 缺失 id/index 的回退风险**：`_merge_stream_tool_calls` 用 `len(acc)+position`
   分配槽位（`model_runner.py:326-331`），分片可能落新槽并被 `_finalize` 丢弃（`344-356`）；
   缺失 id 时 `call_{position}` 跨批可能撞 `tool_cache`（`execution.py:2781/2846-2851`）。
   生产 DeepSeek 目前带 `call_00_...`，未触发；属机制级「委派丢失」路径。

### 1.3 影响范围

- 仅 `模块i_EurekaProkaryon` 执行面 / 工具面 / 提示装配；**不碰 public/**、`.eureka/**`、渲染层、
  共享核桥；不改变 durable 事件信封（tool.result 的 data.additionalProperties=true，add-only 安全）。
- 消费者：父代理模型（tool spec / tool result）；子会话创建与等待；既有单测与回归。

---

## 第二章 修复方案

### 2.1 方案

| # | 改动 | 方案 | 风险 |
|---|---|---|---|
| **C1** | 工具面 fan-out 提示 | `_BASE_TOOL_SPECS.task.description` 与 `_task_tool_spec` 动态描述加：多个独立子任务请放**同一条 assistant 消息**一次发出，内核并发启动；只有后一个依赖前一个结果时才串行。`prompt_assembly` 新增 `DELEGATION_BATCHING_HINT`（仅 eureka），与 discovery hint 并列注入。 | 纯文案/add-only；不改 schema |
| **C2** | 混合批 spawn 提前 | `execution._run_turn_model_inner` 顺序路径：若批内非 task 调用**全部是只读发现工具**，则把 task 调用提到最前（保持 task 间原序），再跑只读；含 bash/write/question 等副作用工具的批**保持原序**（不改变依赖语义）。 | 只重排只读/task；副作用批不变 |
| **C3** | 并发 await | 第二遍先对所有 async-running 结果**并发** `_await_async_task`（线程池，上限=待等待数），再按原序回填 tool.result / messages。 | 每个 await 仍幂等；parent suspend/epoch 走既有锁 |
| **C4** | 600s → 无进展窗口 | `await_child_terminal`：`timeout_s` 语义改为「child 无进展窗口」（默认 600s）；以 `frame["seq"]` / `activity_epoch` 严格前进作为进展，进展即重置窗口；新增 `EUREKA_TASK_TIMEOUT_MAX_S`（默认 3600s）作硬顶；无进展仍 `task_timeout` + interrupt。 | 覆盖批③「无条件 600s」；已登记 |
| **C5** | 失败身份 | timeout/cancel/read-failure/child-failure 的 content add-only 增 `child_session_id` + `subagent_type`；保留既有 `terminal_reason/error_code/error_details/detail`。 | add-only；测试补断言 |
| **C6** | tool_call 解析硬化（P2） | 流式 `index` 缺失时：有 id 用 id 作稳定键；无 id 且无 name 的纯 arguments 分片**追加到最后一个槽**；`_finalize`/`_normalize` 缺失 id 时生成唯一 id（uuid 前缀），避免跨批 `tool_cache` 碰撞。 | 生产未触发；纯健壮性 |

### 2.2 替代方案与否决

- **只改提示词**：不够——混合批前置慢工具、600s 误杀、失败丢身份仍在；但 C1 是最高杠杆，必做。
- **把 task 加入 PARALLEL_SAFE_TOOLS**：否决——task 有副作用（创建会话），与只读工具同池并行会改变
  `tool.call`/`tool.result` 的时序语义；C2 的「只读前提前」更窄更安全。
- **删除 600s**：否决——违反批③「保留兜底」的初衷；C4 改为无进展窗口 + 3600s 硬顶，保留兜底且不误杀健康长任务。
- **改 `tool_cache` 键**：否决——会破坏既有「同 tool_call_id 跨批幂等」测试/语义；C6 从 id 生成侧根治。

### 2.3 风险与缓解

- C4 使长任务可超过 600s：由 3600s 硬顶 + child 自身模型/工具墙 + 父 halt 兜底；新增 env 可调。
- C2 重排仅限「全部非 task 为只读」的批：读写依赖批不受影响；补测试钉死边界。
- C3 并发 await 会增加短暂线程数（≤ 批内 task 数）；task 数上限受模型单消息 tool_calls 约束，可接受。
- C6 改 synthesized id 可能影响既有断言；先 `grep` 测试中 `call_0` 依赖，逐项更新。

---

## 第三章 实现步骤（按写面）

### 3.1 `builtin_tools.py`（单写者：L1）

- [ ] `_BASE_TOOL_SPECS` task description + `_task_tool_spec` 动态 description：加 fan-out 文案（C1）。
- [ ] `DEFAULT_TASK_TIMEOUT_S` 注释改为「无进展窗口」；新增 `ENV_TASK_TIMEOUT_MAX_S` /
  `DEFAULT_TASK_TIMEOUT_MAX_S=3600.0`（C4）。
- [ ] `await_child_terminal`：记录 `started`/`last_progress`；每轮用 `frame.seq` / `activity_epoch`
  判进展并重置 idle deadline；`now-started > max` 或 `now-last_progress > timeout_s` → `task_timeout`；
  超时/取消/读失败/child-failure 的 content 补 `child_session_id` + `subagent_type`（C4/C5）。
- [ ] `_child_terminal_failure`：content 补 `child_session_id`（C5）。

### 3.2 `prompt_assembly.py`（单写者：L2）

- [ ] 新增 `DELEGATION_BATCHING_HINT`，`_build_system_text_uncached` 在 `agent=="eureka"` 时与
  `FILE_DISCOVERY_HINT`/`DISCOVERY_BATCHING_HINT` 并列注入（C1）。
- [ ] 测试：system text 含 hint；非 eureka 不含；与 discovery hint 不重复。

### 3.3 `execution.py`（单写者：L3）

- [ ] 顺序路径（`use_parallel=False`）：实现 `_dispatch_order_for_batch`（C2）：
  若批内非 task 全 ∈ PARALLEL_SAFE_TOOLS，则 task 先、只读后；否则原序。
- [ ] 第二遍：先并发 await 所有 async-running（C3），再按原序 append；异常兜底为 `task_failed`。
- [ ] 测试：`test_tool_parallel.py` 加「只读+task 提前」「bash+task 保序」；新增并发 await 计时用例；
  回归 `test_task_bash.py` 的 fan-out/合成用例。

### 3.4 `model_runner.py`（单写者：L4，P2）

- [ ] `_merge_stream_tool_calls`：index 缺失回退（id 稳定键 / 纯 arguments 追加末槽）；C6。
- [ ] `_finalize_stream_tool_calls` / `_normalize_tool_calls`：缺失 id 生成唯一 id；C6。
- [ ] 测试：`test_model_runner` 现有文件加「无 index 多调用」「无 id 跨批不撞 cache」用例。

### 3.5 不碰

- `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、渲染层、共享核桥；
- 批①②③ 已完成的 model wall / error passthrough / suspend 字段语义（仅 C4 覆盖 task 600s 一项）。

---

## 第四章 验证与回滚

### 4.1 红先证（先红后绿）

- C1：`test_tool_specs_discoverability` 新增「task 动态描述含 same/concurrent」——改前必红。
- C2：`test_tool_parallel` 新增「`[read(sleep), task(sleep)]` 中 task 的 start < read 的 end」——改前必红。
- C3：新增「两个 async task 各 0.2s 才终态；并发 await 总时长 <0.35s」——改前顺序 await ≥0.4s 必红。
- C4：`test_activity_epoch_linkage` 新增「child 持续 seq/epoch 前进 0.3s，timeout_s=0.15 → 不应超时；
  停止前进后再 0.15s → task_timeout」——改前 0.15s 即红。
- C5：`test_task_child_error_passthrough` 补 `child_session_id` 断言——改前 KeyError 必红。
- C6：`test_model_runner` 新增「无 index 的两个 tool_calls 均保留」——改前丢失必红。

### 4.2 回归清单

`test_task_bash.py`、`test_tool_parallel.py`、`test_task_child_error_passthrough.py`、
`test_activity_epoch_linkage.py`、`test_stall_suspend_state_machine.py`、
`test_f702_kernel_safety_valve.py`、`test_model_stream_walls.py`、`test_model_retry.py`、
`test_a1_model.py`、`test_cancel.py`、`test_execution*.py`、`test_prompt_assembly_*.py`、
`test_tool_specs_discoverability.py`。

正式执行/取证走 `test_reports/_harness/test_entry_adapter.py`；开发期可用 `python -m pytest <file> -q`
（不构成正式证据）。

### 4.3 回滚

- 按文件回退 C1/C2/C3/C4/C5/C6；C4 可单独回退到无条件 600s；测试文件独立，无半改残留。

---

## 五、任务拓扑与 subagent 台账（待回填真实 task_id）

| 阶段 | [P]组 | subagent_type | 任务 | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| G | — | general | 组级 lead：契约冻结、写面隔离、集成、全回归 | 变更档最终版 + 回归数字 | ses_da591f520ffe2TvB3EOIb2wO6O | 本文件 | 组级契约 = 本文件 §2/§3 | 回退本文件 | 已完成 |
| L1 | P1 | general | `builtin_tools.py` C1/C4/C5 | 代码 + 测试 | ses_da58d3557ffebJ8l7OmecvQbeK | 本文件 | 组级契约 §3.1 | 回退 builtin_tools | 已完成 |
| L2 | P1 | general | `prompt_assembly.py` C1 | 代码 + 测试 | ses_da58d0a6fffeeP9sR8XqrqYV8c | 本文件 | 组级契约 §3.2 | 回退 prompt_assembly | 已完成 |
| L3 | P1 | general | `execution.py` C2/C3 | 代码 + 测试 | ses_da5890f0affeGAqyd7HRvaqw0v | 本文件 | 组级契约 §3.3 | 回退 execution | 已完成 |
| L4 | P2 | general | `model_runner.py` C6 | 代码 + 测试 | ses_da588cc9effeJMWtgXhWzauxrH | 本文件 | 组级契约 §3.4 | 回退 model_runner | 已完成 |

### 5.1 实现结果与独立回归（组级 lead 收口，代码+单测层；不宣称技术全绿）

- **C1**：`builtin_tools.py` task 静态/动态 description 增同消息 fan-out 语义；`prompt_assembly.py` 新增 `DELEGATION_BATCHING_HINT` 仅 eureka 注入。红先证：`test_tool_specs_discoverability` 2 failed→10 passed；`test_prompt_assembly_system_hint` 3 failed→19 passed。
- **C2/C3**：`execution.py` 新增纯函数 `_dispatch_order_for_batch`（顺序路径只读+task 提前、副作用批保序）；第二遍 `ThreadPoolExecutor` 并发 await + 原序回填 + `_await_async_task_guarded` 异常兜底。红先证：`test_tool_parallel` 3 failed→13 passed。
- **C4/C5**：`builtin_tools.py` `await_child_terminal` timeout_s 改为无进展窗口 + `EUREKA_TASK_TIMEOUT_MAX_S`（默认 3600s）硬顶；timeout/cancel/read-fail/child-fail content add-only 增 `child_session_id`+`subagent_type`。红先证：`test_activity_epoch_linkage` 1 failed→8 passed；`test_task_child_error_passthrough` 4 failed→4 passed。
- **C6**：`model_runner.py` 流式 index 缺失回退（id 稳定键 / 纯 arguments 追加末槽）+ 缺 id 生成 uuid 唯一 id。红先证：`test_model_stream_tool_calls` 3 failed→4 passed。未降级。
- **组级独立全回归（lead 亲自跑，2026-12-09）**：Batch A 58 passed；Batch B（task_bash/execution×3）68 passed；Batch C（stall/f702/model×/retry/cancel/delta/prompt_assembly×3）123 passed。**合计 249 passed / 0 failed。**

### 5.2 主线程独立验收（不采信 lead 自述）

- **独立复跑（主线程，2026-12-09）**：`test_tool_specs_discoverability` + `test_prompt_assembly_system_hint` + `test_task_child_error_passthrough` + `test_activity_epoch_linkage` + `test_tool_parallel` + `test_model_stream_tool_calls` → **58 passed**；`test_task_bash` + `test_stall_suspend_state_machine` + `test_f702_kernel_safety_valve` + `test_model_stream_walls` + `test_execution` → **80 passed**；`test_execution_agent_bind` + `test_execution_system_hint` + `test_model_retry` + `test_a1_model` + `test_cancel` + `test_delta_stream_continuity` + `test_prompt_assembly_cache` + `test_prompt_assembly_suffix` + `test_prompt_assembly_project_doc` → **111 passed**。**合计 249 passed / 0 failed**，与 lead 数字一致。
- **独立行为探针（主线程，不依赖 lead 测试）6/6 PASS**：①动态 task 描述含同消息 fan-out；②timeout/failure content 含 child identity；③`read+task` 提前 / `bash+task` 保序；④seq 前进时 idle 窗口重置、停止后按时超时（0.454s vs 0.151s）；⑤缺 id 生成互异 id；⑥无 index 双调用流式合并保留。
- **运行态（2026-12-09 19:19 受控重启，人类批准 A）**：旧核 PID 28320 → 新核 **PID 36576**（guardian `respawn_ok`，lease generation 2；启动晚于全部改动 mtime）。`/healthz` 200 / ready。共享核重启前 `/session/status` 1258 条全部 idle/terminal、0 在飞。
- **真实并行注入（新核，2026-12-09 19:20–19:21）**：会话 `ses_b21y631f8y8mk0k3b3w0k4qv`，prompt 后模型在**同一条 assistant 消息**发出 3 个 task（7ms 内）；3 个 child 创建差 93ms、span 29.8/12.1/8.0s、**3/3 区间重叠**；3 个 task result 全部 `ok/async/completed`；父回合 46s 完成（≈最慢 child，不是三者之和）。父最终文本明确报告 A=1043 `.py`、B=88 `.md`、C=20 一级目录，并指出 B/C 在 A 运行期间已结束。**C1/C3 端到端 PASS**。
- **桥 8770 观察**：重启前 8770 已不在监听（`bridge_stderr.log` 停在 14:26），非本次重启造成；若生产 UI 依赖 8770，需另行受控启动（本批未动桥）。

---

## 六、残余（不宣称闭合）

1. **输入 steer**：busy 时 prompt 仅进 `pending`，`_finish_turn` 才 drain（`execution.py:2204/3906-3910`），
   terminal 时 `pending.clear()`（`3957`）；本批不改（属独立输入语义，需另批裁决）。
2. **跨 shard / LRU 重建 child**：`activity_epoch` 不重建；C4 的 `seq` 进展在重建态仍可读 durable frame，
   但父子联动仍按批③ `is_resident` 降级；不扩本批。
3. **C4 语义覆盖**：把批③「无条件 600s」改为「600s 无进展 + 3600s 硬顶」；若人类要求保留无条件 600s，
   回退 C4。
4. **真实 provider 已跑 1 次（新核 live probe PASS）；核已受控重启 PID 36576；生产 UI 全链路活测仍待人类复核；8770 桥重启前已 down，未动。**
