---
timestamp: "2026-11-29 12:00:00"
issue_id: "模块i-20261129-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/config.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/skills.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/prompt_assembly.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/prompts/eureka_system.md"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_kernel_rules_skills.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_task_bash.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tool_intent.py"
affected_modules: ["模块i"]
---

# 新核 rules / skill 能力补齐（K-1/K-2/K-3/K-5/K-6）

## 第一章：问题分析

### 问题现象

新核（`模块i_EurekaProkaryon` 执行面）对旧核（opencode）能力复刻存在缺口：

- K-1：`_model_messages`（`execution.py:1843`）只产出 `{"role":"user"}`，从无 system 消息；
  `model_runner.py:417-426` 原样透传，模型收不到任何 instructions / 人设 / skill 索引。
- K-1b：同一函数过滤掉 assistant / tool 节点 → 跨轮多轮上下文（assistant 回复、工具调用与结果）丢失。
- K-2：新核无 `.eureka/rules` 加载（模块内零命中）；`config.py:76-121` ExecConfig 无 instructions/skills 键。
- K-3：`builtin_tools.py:60` 白名单、`:62-246` TOOL_SPECS（6 工具）、`dispatch_tool` 均无 `skill`；无 skill 发现。
- K-5：`active.md` 档位段由桥写（`EUREKA_PROMPT_SEGMENT_PATH`），新核不读。
- K-6：agent 人设 prompt 未加载；治理三族正本分散于各模块。

### 影响范围

- 执行面模型请求（仅本地请求对象；不改 durable 事件 / 对外投影）。
- 工具面登记（新增 `skill` 工具，必然影响工具名派生与精确元组断言）。
- 子会话（task child）经同一 ExecutionService / 同 env，自动继承修复。

### 根因分析

- `_model_messages` 仅投影 user，且没有装配 system 文本的入口；
- 没有 skill 发现器与 `skill` 工具；
- ExecConfig 没有 instructions / skills / 人设 / 档位段配置位。

## 第二章：修复方案

### 方案描述

1. `ExecConfig` 增可选配置（env 覆盖优先，repo 根缺省派生，向后兼容）：
   `repo_root` / `instructions_globs` / `skills_dirs` / `agent_prompts_dir` / `prompt_segment_path`。
   repo 根由 `config.py` 上溯 4 层派生，不硬编码盘符；env `EUREKA_REPO_ROOT` 可覆盖。
2. 新增 `session/skills.py`：`discover_skills`（扫描 `**/SKILL.md`，解析 frontmatter name/description，
   非法跳过不崩）、`format_available_skills`（对齐 opencode `<available_skills>` 格式）。
3. 新增 `session/prompt_assembly.py::build_system_text`：按序拼 agent 人设 → `.eureka/rules/*.md`
   （`Instructions from: <path>\n<content>`）→ `active.md` → skill 索引；空则 None。**只用于模型请求。**
4. 新增 `session/prompts/eureka_system.md`：紧凑 eureka 人设（身份暗号 EUREKA-4096、治理上交纪律）。
5. `execution.py`：
   - `_run_turn_model` 在 `_model_messages` 后前置 system（仅本地请求对象，不落盘）；
   - `_model_messages` 按 seq 回放 user + assistant（含 tool_calls 形）+ tool 结果节点；
     tool_call↔tool_result 配对缺失时容错跳过孤儿（防 provider 400）；
   - `MessageNode` 增 `tool_calls` / `tool_results` 内部字段（不进 `to_dict`，对外投影不变）；
   - `_append_assistant` / `_append_tool_result` 记录回放元数据；`_project_history_nodes` 同步重建。
6. `builtin_tools.py`：白名单 + TOOL_SPECS + dispatch 增 `skill`；`_run_skill` 读
   `.eureka/skills/<name>/SKILL.md`（回退 `.opencode/skills`），返回 `<skill_content>` 块；
   未找到 → `skill_not_found` typed；全 agent 只读。
7. agent→prompt 映射：`eureka`→模板；`Geass`/`Homura`/`GN-004`→对应正本（存在才读）；未知 → 空段 + 一次性诊断日志。

### 替代方案与否决理由

- 把 system 文本写入 durable 事件：违反「外部 message 投影首条为 user」契约，且会污染账本；否决。
- 把 assistant/tool 回放塞进 `parts`：会改变 `/message` 对外投影；否决（改用独立 dataclass 字段）。
- 直接在 `model_runner` 注入 system：执行面无法感知 agent / config；否决。

### 风险评估

- system 文本体积（rules + skill 索引）带来 token 成本上升（残余项已登记）。
- 多轮回放若配对错误可能触发 provider 400；已用「仅回放有结果的 tool_calls」防孤儿。
- 未改 `public/` / `.eureka/` / `.opencode/` / cherry / opencode。

## 第三章：实现步骤

- [x] `config.py`：新增字段 + `from_env` 解析 + repo 根派生。
- [x] `skills.py`：发现 + 格式化。
- [x] `prompts/eureka_system.md`：人设模板。
- [x] `prompt_assembly.py`：`build_system_text`。
- [x] `execution.py`：MessageNode 字段、回放、system 前置、历史重建。
- [x] `builtin_tools.py`：`skill` 工具登记 + 实现。
- [x] 既有断言更新：`test_task_bash.py`（精确元组）、`test_tool_intent.py`。
- [x] 新增 `test_kernel_rules_skills.py`：红先证（RED→GREEN）。
- [x] 运行 pytest 自测绿。

## 第四章：预期效果

### 验证方式

- 红先证两跑：先写会红断言（system 含 rules 标志、skill 发现命中真实 skill、skill 工具含
  `<skill_content>`、`skill_not_found` typed、多轮历史含 assistant/tool），再实现转绿。
- 运行：`python -m pytest modules/模块i_EurekaProkaryon/session/test_kernel_rules_skills.py
  modules/模块i_EurekaProkaryon/session/test_task_bash.py
  modules/模块i_EurekaProkaryon/session/test_tool_intent.py -q`。

### 回滚方案

- 新增能力均为 add-only / 可选配置；禁用可将 `instructions_globs` / `skills_dirs` 置空或移除 system 前置，
  不影响既有 durable / 对外投影路径。

## 第五章：最终结果

### 实际修改

- `config.py`：新增 `repo_root` / `instructions_globs` / `skills_dirs` / `agent_prompts_dir` /
  `prompt_segment_path` 五字段 + `from_env` 解析 + `default_repo_root()`（上溯 4 层，不硬编码盘符）。
- `skills.py`（新增）：`discover_skills` / `format_available_skills`（pyyaml 可选，非法跳过）。
- `prompt_assembly.py`（新增）：`build_system_text`（agent 人设 → rules → active.md → skill 索引）。
- `prompts/eureka_system.md`（新增）：紧凑 eureka 人设（EUREKA-4096 + 治理纪律）。
- `execution.py`：`MessageNode` 增内部回放字段；`_append_assistant` / `_append_tool_result`
  记录回放元数据；`_project_history_nodes` 重建 tool.call/result；`_model_messages` 多轮回放（跳过孤儿）；
  `_run_turn_model` 仅对本地请求前置 system。
- `builtin_tools.py`：`ALLOWED_TOOL_NAMES` + `TOOL_SPECS` + dispatch 增 `skill`；`_run_skill`
  读 `.eureka/skills/<name>/SKILL.md`（回退 `.opencode/skills`），返回 `<skill_content>`。
- 条件性 guardian env：**零改动**。repo 根由 `config.py` / `builtin_tools.py` 的 `__file__`
  绝对派生（cwd 无关），`prompt_segment_path` 亦相对 repo 根解析；实测默认 cwd 下可解析，
  无需向 `kernel_guardian.prepare_env` 注入 `EUREKA_*`。

### 测试结果

- `python -m pytest modules/模块i_EurekaProkaryon/session/test_kernel_rules_skills.py -q`
  → **10 passed**（新文件：system/rules/skill 发现/skill 工具/多轮回放/孤立调用/集成投影）。
- 回归子集：
  `test_task_bash.py` + `test_tool_intent.py` + `test_execution.py` + `test_run_revival.py`
  → **88 passed**；`test_a1_model.py` → **41 passed**；
  `test_cancel.py` + `test_provider_contract.py` → **25 passed**；
  `test_governance_entry.py` + `test_governance_file_tools.py` → **36 passed**；
  `test_f702_yellow_kernel_semantics.py` + `test_f702_rootfix_durable_read.py` → **15 passed**；
  `test_f702_kernel_f2_sse_entry.py` + `test_f702_kernel_safety_valve.py` → **34 passed**；
  `test_compat_opencode.py` + `test_r3_list_start_wiring.py` → **38 passed**；
  `test_r15_run_contract.py` + `test_r15_authority_layers.py` → **10 passed**。
- 红先证（反事实 RED，脚本一次跑）：旧「只回放 user」→ `['user']` 断言红；旧工具表无 `skill`
  → 断言红；旧请求无 system → 断言红；**3/3 按预期 RED**，修复后同组断言转 GREEN。

### 残余 / 未闭合项

- system 文本体积（10 个 `.eureka/rules` + 22 个 skill 描述）带来 token 成本上升；未加缓存，
  每 turn 装配一次（仅请求，不落盘）。
- `active.md` 若被桥替换内容，按 turn 读取，实时生效；无长度上限。
- 治理人设正本缺失时静默跳过（一次性 stderr 诊断，不伪造）。
- `skill` 工具不执行 skill 内容、不做权限矩阵（全 agent 只读），仅返回文本 + 文件清单。

## 第六章：双通道验证结果（2026-11-29，独立验证叶）

> 实现者自测不算验证。以下由**独立验证叶**（≠实现者）经唯一入口执行；主线程另独立复跑 10+82+41 全绿。

### 通道 A（受控机械化，经 `test_reports/_harness/test_entry_adapter.py`）

- 判定 **PASS**；证据根 `test_reports/channelA_krs_20261129/`（4 run：`run1c_core` / `run2b_regression` / `run3b_exec_unit` / `run4b_exec_e2e`）。
- 114 用例全绿（独立断言 13 + 回归 101），红先证 RED→GREEN 成立（system 缺失 / 无 skill / tool 结果缺失三处反事实判红）。
- 覆盖 a–e：rules 注入、skill 索引、skill 工具返回 `<skill_content>`、`skill_not_found` typed、多轮回放含 assistant/tool。
- 资源：avail_min ≥9608MB、child RSS ≤159MB、wall ≤14.2s、orphans=[]。

### 通道 B（MDLT 机器活测，recipe `eureka_kernel_rules_skill_live@1.0.0`，hard 闸门）

- 判定 **PASS**；证据目录 `test_reports/mdlt_kernel_rules_skill_20261129/run-20261128T171823Z__kernel_rules_skill_live/kernel_rules_skill_live`。
- 真实运行新核（WriteGateway + managed shard 子进程 + RouterService + 真实 HTTP，隔离临时端口）驱动一回合，捕获核实际发往 provider 的 2 条请求：
  - **J1** system 注入 PASS：`roles=[system,user]`，system 90,658 chars，`Instructions from:` 10 条全指向 `.eureka/rules/rules-*.md`，`<available_skills>` 23 项（22 真实 + 探针）。
  - **J2** skill 工具可见 PASS：`tools` 含 `skill`（共 7 工具）。
  - **J3** skill 真实执行 PASS：第二次请求 `roles=[system,user,assistant,tool]`，`role=tool` 内容含 `<skill_content name="eureka-skill-probe-7391">` + marker。
- 器械自检：`provider_request_count=2`、`http_port=10280`、`shard_pids=[42440]`、`healthz=200`；对外投影 `projection_has_system=false`（system 只进模型请求）。
- 资源：avail_min 9929MB、RSS ≤88.7MB、wall 1.069s、orphans=[]。连续 3 次正式 run 均 PASS（确定性）。manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_kernel_rules_skill_live.md`；registry `recipes.yaml` append-only 登记一条。

### 验证残余

- MDLT 的模型侧为**确定性 fake 上游（平台）**：验证的是「核把 rules/skill 装进请求 + 把 skill 工具交给模型 + 模型调 skill 时核真实执行并回传」的**核真实路径**；**不**验证真实模型的规则服从/工具选择（属模型行为层，交人类验收实测）。
- 未发现实现缺陷；仅一条工艺性观察：Gateway/HTTP keep-alive 客户端断开时服务端 `ConnectionResetError` traceback 未静音（非功能缺陷，建议后续一并处理）。

