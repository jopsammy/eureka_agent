---
timestamp: "2026-12-09 19:40:00"
issue_id: "模块i-20261209-04"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/prompt_assembly.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tool_parallel.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_prompt_assembly_system_hint.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 批⑤：只读工具真并行 + 副作用/人机交互串行屏障

> 性质：实现 + 红先证 + 回归；不宣称全局闭合 / 技术全绿。
> 人类指令（2026-12-09）：「p0 的肯定要修，真并行；其他的读的也应该并行。写的、人机交互的，串行阻塞没问题。」
> 前置：批④（task 同消息 fan-out）已落地并 live 验证；本批推广到所有只读工具。

---

## 第一章 问题分析

### 1.1 现象（生产真相库只读，7 天）

- `websearch`/`webfetch`：模型已在同一条 assistant 消息里批量发 2–6 个（**23 条消息**）；
  但 `PARALLEL_SAFE_TOOLS` 仅 `{glob,grep,list,read}`，这些调用被逐条串行执行：
  - 2 调用：0.3s / 1.5s / 6.9s / 10.5s / 17.0s / 17.3s / 17.8s；
  - 4 调用：12.9s / 17.0s / **20.3s**；
  - 6 调用：19.6s / 56.0s / 75.9s / **101.1s**。
  - 70 ok / 8 err（fetch_timeout×4、403×2、404×2）。
- `skill`：5 条多调用消息，wall 0.01–0.2s（纯读、很快，但同样被串行）。
- `mixed safe+unsafe`：**195 条**消息同批含只读工具 + 副作用工具；因 all-or-nothing，
  只读工具整批退化为串行。
- `question` / `governance_submit` 多调用混批：0 条；`attach_file` 多调用：0 条。

### 1.2 根因

1. `PARALLEL_SAFE_TOOLS` 只含四个文件发现工具；`websearch`/`webfetch`/`skill` 是纯读、无全局锁，
   却被排除在并行集外。
2. 批执行是 **all-or-nothing**：`use_parallel = all(name in SAFE)`；一个 bash/write 就让整批顺序执行。
3. `DISCOVERY_BATCHING_HINT` 说「glob/grep/list 放同一条消息内核会并发执行」，但对 mixed 批不成立
   —— 提示词与执行语义不一致。
4. 顺序第一遍逐调用执行；只读工具之间即使连续也串行。

### 1.3 影响范围

- 仅 `模块i_EurekaProkaryon` 执行面/提示装配；不改 durable 事件信封、`public/`、`.eureka/**`、
  渲染层、共享核桥。
- 消费者：所有 eureka/general agent 的工具批；浏览器 UI 的 tool.result 时序不变（仍原序回填）。

---

## 第二章 修复方案

### 2.1 读/写分类（单一真相源）

```python
READ_ONLY_TOOLS = frozenset({
    "glob", "grep", "list", "read",      # 文件只读
    "websearch", "webfetch", "skill",     # 外部只读 / skill 只读
})
EXTERNAL_READ_TOOLS = frozenset({"websearch", "webfetch"})
# 兼容名：PARALLEL_SAFE_TOOLS = READ_ONLY_TOOLS（保留既有导入/测试名）
PARALLEL_SAFE_TOOLS = READ_ONLY_TOOLS
```

- **只读段**：连续的 `READ_ONLY_TOOLS` 调用（长度 ≥2）作为一个并行段执行。
- **屏障**：任何非只读调用（`task`/`bash`/`write`/`edit`/`patch`/`question`/`governance_submit`/
  `attach_file`）单独执行；屏障前后的只读段不交叉，保持原序语义。
- `task` 保持批④的异步臂 + C2 hoist（非 task 全只读时 task 提前 spawn）；
  `question` 是阻塞屏障；`attach_file`/`governance_submit`/`bash`/写工具串行。

### 2.2 分段执行器

1. `_plan_tool_segments(calls_to_run, order)`：
   - 按 `order`（C2 `_dispatch_order_for_batch` 的结果）遍历；
   - 连续只读索引 → `{"kind":"parallel","indices":[...]}`（len>1）；
   - 单个只读 / 非只读 → `{"kind":"single","indices":[i]}`；
   - 非只读前 flush 当前只读段。
2. `_execute_tool_segmented(...)`：
   - 按段顺序执行；parallel 段复用 `_execute_tool_batch_parallel`（结果按段内原序）；
   - single 段用 `_dispatch_tool_guarded`；
   - 所有结果按 **原 calls_to_run 索引** 装配，第二遍仍原序回填；
   - parallel 段包 SU-04；single 由 `_dispatch_tool_guarded` 既有 SU-04（排除 question/task）。
3. **外部 IO 并发上限**：段内含 `websearch`/`webfetch` 时
   `workers = min(_tool_parallel_max(), _external_io_parallel_max())`，默认 2（cap 4）；
   纯文件只读段用 `_tool_parallel_max()`（默认 4）。
   env：`EUREKA_EXTERNAL_IO_PARALLEL_MAX`。
4. `_run_turn_model_inner`：
   - 若并行开关开启且存在 parallel 段 → `_execute_tool_segmented`；
   - 否则走既有顺序路径（`EUREKA_TOOL_PARALLEL=0` / max=1 行为逐字保留）。

### 2.3 提示词

`DISCOVERY_BATCHING_HINT` 改为（保留「先窄后宽」）：

> 并发只读：把多个独立的只读工具调用（glob / grep / list / read / websearch / webfetch / skill）
> 放在同一条 assistant 消息里；内核会把**连续的只读段**并发执行。
> bash / write / edit / patch / attach_file / governance_submit 与 question 是顺序屏障：
> 屏障前后的只读段不交叉，但各自段内仍会并发。不要为了并发把副作用工具混进同一批。

（可选）`skill`/`websearch`/`webfetch` 描述各加一句「独立只读调用可同批」；本批只改 hint，避免
扩大写面。

### 2.4 替代方案与否决

- **只把 websearch/webfetch 加入 all-or-nothing 集**：不够——mixed 批仍整批串行；人类要求「其他读的也并行」。
- **把 bash/write 也并行**：否决——副作用工具会改变只读工具看到的文件状态；顺序屏障是安全边界。
- **把 question 并行**：否决——人类交互本质串行；保持阻塞屏障。
- **把 attach_file 并行**：否决——bridge 上传 + `pending_attachments` 顺序敏感；生产 0 条多调用。

### 2.5 风险与缓解

- 外部 provider 并发限流：默认 `EXTERNAL_IO_PARALLEL_MAX=2`；每调用已有 25s 超时与 typed error；
  失败可重试；文件只读仍用 4。
- 顺序语义：只读段内顺序无语义（纯读）；屏障前后不交叉；side-effecting 工具与原序一致。
- `task` 在 mixed 批（如 `[bash, read, task, read]`）仍是屏障，读段被 task 分开；属可接受残余
  （生产 `task_mixed_unsafe` 仅 4 条，且 C2 已覆盖常见 `[task, read...]`）。

---

## 第三章 实现步骤

### 3.1 `execution.py`

- [ ] `READ_ONLY_TOOLS` / `EXTERNAL_READ_TOOLS` / `PARALLEL_SAFE_TOOLS`（兼容名）；注释更新。
- [ ] `DEFAULT_EXTERNAL_IO_PARALLEL_MAX=2` / `EXTERNAL_IO_PARALLEL_MAX_CAP=4` /
  `_external_io_parallel_max()`（env `EUREKA_EXTERNAL_IO_PARALLEL_MAX`）。
- [ ] `_segment_workers(names)`：外部读段 cap，纯文件段用 `_tool_parallel_max()`。
- [ ] `_plan_tool_segments(calls_to_run, order)`（纯函数，单测）。
- [ ] `_execute_tool_segmented(...)`（复用 `_execute_tool_batch_parallel`/`_dispatch_tool_guarded`）。
- [ ] `_run_turn_model_inner`：`use_segmented` 替换 `use_parallel`；保留并行关闭时的原顺序路径。
- [ ] `_dispatch_order_for_batch` 注释更新（读集扩展）。

### 3.2 `prompt_assembly.py`

- [ ] `DISCOVERY_BATCHING_HINT` 文案更新（只读集 + 连续只读段 + 屏障 + 外部上限）。

### 3.3 测试

- [ ] `test_tool_parallel.py`：
  - `test_parallel_safe_tool_set_frozen` 更新期望集（含 websearch/webfetch/skill）；
  - `test_external_read_tools_overlap`（websearch+webfetch，max_active≥2）；
  - `test_external_segment_respects_cap`（4 websearch，`EUREKA_EXTERNAL_IO_PARALLEL_MAX=2`，
    max_active≤2）；
  - `test_skill_read_overlap`（skill+read）；
  - `test_mixed_segments_parallel_and_barrier`（read+grep ∥ bash ∥ skill+websearch，断言屏障前后不交叉）；
  - `test_side_effecting_stays_serial`（write+bash，max_active=1）；
  - 保留 `test_sequential_arm_reproduces_old_wall` / `test_max_one_serializes` / `test_batch_with_bash_stays_sequential`。
- [ ] `test_prompt_assembly_system_hint.py`：hint 含 websearch/webfetch/skill + 「连续只读段」+「屏障」。

### 3.4 不碰

`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、渲染层、共享核桥；不跑真实 provider。

---

## 第四章 验证与回滚

### 4.1 红先证

- `test_external_read_tools_overlap`：改前 `max_active==1`（websearch/webfetch 串行）→ 必红；改后 ≥2。
- `test_skill_read_overlap`：改前 `max_active==1` → 必红；改后 ≥2。
- `test_mixed_segments_parallel_and_barrier`：改前整批串行（max_active==1，且屏障顺序可测）→ 必红；改后
  只读段并发、屏障前后不交叉。
- `test_external_segment_respects_cap`：改前无 cap/串行 → 必红；改后 max_active==2、两波完成。
- `test_side_effecting_stays_serial`：守卫（write+bash 不得并发），改前后均绿（防回归）。

### 4.2 回归

`test_tool_parallel.py`、`test_task_bash.py`、`test_execution.py`、`test_execution_agent_bind.py`、
`test_execution_system_hint.py`、`test_prompt_assembly_system_hint.py`、`test_prompt_assembly_cache.py`、
`test_prompt_assembly_suffix.py`、`test_prompt_assembly_project_doc.py`、`test_stall_suspend_state_machine.py`、
`test_f702_kernel_safety_valve.py`、`test_model_stream_walls.py`、`test_model_retry.py`、`test_cancel.py`。

正式执行/取证走 `test_reports/_harness/test_entry_adapter.py`；开发期 pytest 只作过程记录。

### 4.3 回滚

- 按文件回退：`execution.py`（分段器/集合）、`prompt_assembly.py`（hint）、测试文件独立。
- 回退到批④行为：`PARALLEL_SAFE_TOOLS` 回四项、删除分段执行器调用、hint 回旧文案。

---

## 五、任务拓扑与 subagent 台账

> 拆叶决策（组级 lead）：L1 与 L2 虽文件不重叠，但共享同一 `session/` 测试装置与红先证环境，
> 派并行叶的净收益为负（~2 文件、且 L2 的 hint ≤200 守卫需跨文件判断），故 **由组级 lead 顺序内联实现**，
> 逐项红先证 + 闭合（符合任务书「若拆叶不划算可自己顺序实现」）。

| 阶段 | [P]组 | subagent_type | 任务 | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| G | — | general | 组级 lead：契约冻结、写面隔离、集成、全回归 | 变更档最终版 + 回归数字 | ses_da4ed8bcfffev5fD1O9fmlE240 | 本文件 | 组级契约 = 本文件 §2/§3 | 回退本文件 | 已完成（dev+adapter，不宣称技术全绿） |
| L1 | — | （内联） | `execution.py` 分段执行器 + 测试 | 代码 + 测试 | 组级 lead 内联（非 subagent，拆叶不划算） | 本文件 | 组级契约 §3.1 | 回退 execution | 已完成（18 passed；adapter PASS） |
| L2 | — | （内联） | `prompt_assembly.py` hint + 测试 | 代码 + 测试 | 组级 lead 内联（非 subagent，拆叶不划算） | 本文件 | 组级契约 §3.2 | 回退 prompt_assembly | 已完成（hint ≤200；adapter PASS） |

> 本批全程未拉起叶 subagent：无叶级 `task_id` 需捕获/回填；组级 lead 自身 `task_id` 由主线程捕获。

---

## 七、实现结果（dev + 适配器，不宣称技术全绿）

### 7.1 红先证（改前 RED → 改后 GREEN）

| 文件 | 改前 | 改后 |
|---|---|---|
| `test_tool_parallel.py` | 5 failed / 13 passed | 18 passed |
| 　红项 | `test_parallel_safe_tool_set_frozen` / `test_external_read_tools_overlap` / `test_skill_read_overlap` / `test_external_segment_respects_cap` / `test_mixed_segments_parallel_and_barrier` | 全绿 |
| 　守卫 | `test_side_effecting_stays_serial`（改前改后均绿） | 绿 |
| `test_prompt_assembly_system_hint.py` | 1 failed / 19 passed（`test_discovery_batching_hint_read_only_and_barriers`） | 20 passed |

### 7.2 回归（dev pytest 过程记录，逐文件）

`test_tool_parallel` 18 / `test_task_bash` 28 / `test_execution` 21 / `test_execution_agent_bind` 16 /
`test_execution_system_hint` 3 / `test_prompt_assembly_system_hint` 20 / `test_prompt_assembly_cache` 9 /
`test_prompt_assembly_suffix` 10 / `test_prompt_assembly_project_doc` 11 / `test_stall_suspend_state_machine` 8 /
`test_f702_kernel_safety_valve` 13 / `test_model_stream_walls` 10 / `test_model_retry` 9 / `test_cancel` 6；
附加守卫 `test_search_unsupported_pattern`（含 hint ≤200）13 全绿、`test_activity_epoch_linkage` 8 绿。全部 0 failed。

### 7.3 正式适配器（`test_reports/_harness/test_entry_adapter.py`，通道 A，mdlt-gate=off）

- `test_tool_parallel.py`：rc=0，PASS（counts PASS:1），wall 6.798s。
- `test_prompt_assembly_system_hint.py`：rc=0，PASS（counts PASS:1），wall 1.622s。
- 其余回归文件的正式适配器整批扫尾由主线程 G2 收口（本批 dev pytest 为过程记录）。

### 7.4 hint ≤200 约束说明

变更档 §2.3 原有替换文案 >200 字，会撞 `test_search_unsupported_pattern.py::test_batching_hint_constant_short`
（≤200 硬守卫，且该文件不在本批写面）。故在**保留全部语义**（glob/grep/list/read/websearch/webfetch/skill +
连续只读段 + 顺序屏障 + 先窄后宽）前提下压缩为 189 字，既满足新语义又不动越权文件。

### 7.5 主线程独立验收 + 真实 live（2026-12-09 22:00–22:05）

- **独立复跑（主线程）**：`test_tool_parallel.py` + `test_prompt_assembly_system_hint.py` +
  `test_search_unsupported_pattern.py::test_batching_hint_constant_short` → **39 passed**；
  `test_task_bash` / `test_execution` / `test_execution_agent_bind` / `test_execution_system_hint` /
  `test_prompt_assembly_cache` / `test_prompt_assembly_suffix` / `test_prompt_assembly_project_doc` /
  `test_stall_suspend_state_machine` / `test_f702_kernel_safety_valve` / `test_model_stream_walls` /
  `test_model_retry` / `test_cancel` / `test_activity_epoch_linkage` → **152 passed / 0 failed**。
- **独立分段探针 6/6 PASS**：`read,grep,bash,skill,websearch` → 两段并行 + 中间单发屏障；
  `read,bash,read` → 全单发（屏障不交叉）；`websearch+task` C2 hoist；`bash+task+websearch` 保序；
  `_segment_workers` 外部=2 / 文件=4。
- **受控重启**：旧核 PID 29252（19:31 启动，早于批⑤代码 mtime 21:56）→ 新核 **PID 28564**
  （22:03:46 启动，guardian 33276 `spawn_ok`，healthz ready）。重启前 `/session/status` 1275 条
  全部 idle/terminal、0 在飞。
- **真实 live（新核，deepseek-flash）**：会话 `ses_nsxoabkgqmfuy38xrtmyfkzw`；模型在同一条
  assistant 消息内发出 **3 个 webfetch**（7ms 内）；3 个结果在 **2.18s** 回填（2 ok + 1 外部 404），
  随后对 404 URL 单独重试一次；父回合 `completed`。串行形态应为 3×≈2s≈6s，实测 ≈2.18s。
- **桥 8770**：重启前已 down（`bridge_stderr.log` 停在 14:26），非本批重启造成；live 走核 API，
  未动桥。

---

## 六、残余（不宣称闭合）

1. **`task` 在 mixed 批中仍是屏障**：`[bash, read, task, read]` 的读段被 task 分开；C2 已覆盖
   `[task, read...]` 的常见形态；生产 `task_mixed_unsafe` 仅 4 条，可接受。
2. **`attach_file`/`governance_submit`/`question` 保持串行/阻塞**：副作用/人类交互的安全边界。
3. **外部 provider 并发限流**：默认 cap 2；真实 provider 压测/限流行为待 live 标定。
4. **正式适配器仅覆盖两个改动测试文件；核已受控重启并 live PASS**：`test_tool_parallel.py` 与
   `test_prompt_assembly_system_hint.py` 已过 `test_entry_adapter.py`（PASS）；其余回归文件为 dev pytest
   过程记录；新核 PID 28564 上 3 个 webfetch 同消息 2.18s 回填（2 ok + 1 外部 404），生产 UI 全链路
   （Cherry/桥）活测仍待人类复核。
