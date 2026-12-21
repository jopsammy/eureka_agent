# F702 面-C 全栈真提示注入 live · 实测发现（2026-11-26）

> 目的：把面-C「全栈 prompt 注入 live」（相对机制级 live 的另一条验证路径）做实/证伪。
> 手段：直接驱动**已在跑的真核** `http://127.0.0.1:23336`（prokaryon executor）+ 真模型 `deepseek:deepseek-flash`，POST `/session` + `/session/{id}/prompt`，B2 用例让模型调用 `bash` 执行 `echo`。
> 纪律：只读健康 + 自建隔离会话；不改共享核/桥；代码级 watchdog（90s）。

## 一、实测结果
- `probe_b2_bash.py` 跑通：会话到 `terminal`，messages 里出现文本 `B2_PROMPT_LIVE_OK`。
- **但器械自检揭穿假阳性**：messages 结构 = `user → assistant(parts:[] 空) → assistant(text:"B2_PROMPT_LIVE_OK")`，**无 `tool.call`、无 `tool.result`**。`has_bash_tool_call=false`。
- 即：**真模型把命令当"文本答案"打出，并没有真正调用 `bash` 工具**。`stdout_ok` 系字符串出现在 assistant text，非 bash stdout。
- `b2_bash_metrics.json` 已据实纠正 verdict → `UNDECIDABLE`（finding=`model_text_only_no_tool_call`）。

## 二、两条硬约束（为什么"全栈 prompt live"在此环境难做干净）
1. **共享核偏旧 + 不可单方重启**：核 23336 executor shard 启动 `2026-11-26T16:53:13`；`builtin_tools.py` 最终码 `17:05:26`（晚于 shard 启动）。共享核运行的是**偏旧快照**；而重启/替换共享核命中 AGENTS §4.15「影响全部支线」，须跨支线协同，**面-C 不得单方重启**。
2. **真模型不调工具**：`execution.py:1343` 按 V5=A 默认已把 `TOOL_SPECS`（含 `bash`/`task`）提供模型；但 deepseek-flash 对该 prompt **直接文本作答、不发起 tool_call**。这是模型工具调用行为，非面-C 代码缺陷（机制级探针直接 `dispatch_tool` 时功能正常）。

## 三、结论与边界
- **机制级 live（真 `ExecutionService` + 真 `builtin_tools`，fresh 进程/现码，经 `test_entry_adapter.py`）是面-C 的有效验证口径**（与面-B B3「已闭合（机制级）」同款），B2/B4/B5/B6/B7 均已 PASS。
- **全栈 prompt 驱动版**在此环境受「共享核旧快照 + 模型不调工具」双重限制，**未取得干净 PASS**；若要干净版，须①自起自有的新核实例（现码）②强制 `tool_choice`/换更强 tool-calling 模型——属独立、更重工程，且模型侧不保证成功。
- **不得把本文件的文本命中写成全栈 PASS**；不得据此判产品红绿。

## 四、复算
- 驱动：`python test_reports/f702/b/live_fullstack_20261126/probe_b2_bash.py`
- 证据：同目录 `b2_bash_metrics.json`（内含 session_id / state / messages 摘录 / has_bash_tool_call=false / 纠正后 verdict）。

## 五、v2 全实例重启后复测（2026-11-26，面-C）
- 已按授权**全面重启实例**：`start_dev.py --json` → dev-default ready；kernel=**prokaryon 23336（pid 25956，现码，17:25 启动 > 代码 17:05）**、bridge 8770、vite 5173、**provider=present（有 key）**、health 全 true。
- `probe_b2_bash_v2.py`（强工具强制提示：“必须发起 tool call，工具名 bash，参数 command=echo B2_FS_OK_02，禁止文字”）驱动真核：
  - state=terminal，**part_types=["text","text"]，tool_call_parts=[]**，`marker_in_any_tool_result=false`，`marker_in_any_text=true`。
  - verdict=**FAIL**（marker 仅文本、无 tool.result → 模型未真调工具，假阳性被拒）。
- 代码侧已核：`execution.py:1343` V5=A 默认把 `TOOL_SPECS`（含 bash/task）经 runner 传给模型；工具**已提供**，是**模型（deepseek-flash，§4.13 强制锁定）不发起 tool_call**。
- **结论**：全栈 prompt 驱动工具执行受**真模型工具调用能力**限制（两轮强提示均只文本作答），非面-C 代码缺陷；**机制级 live（真 ExecutionService + 真 builtin_tools，现码）为有效验收口径且 PASS**（与 B3 同款）。
- 环境现状：全实例已起、健康（kernel 23336 prokaryon 现码 / bridge 8770 / provider present）。

## 六、【重大纠正 2026-11-26 · 经中层根因分析】本文件第三/五节的"模型不调工具"结论错误（假阴性）
- 根因：我读的观测源错了——**只扫 `GET /message` 的 `parts[].type` 找 tool**，但 prokaryon 设计上 **`tool.call`/`tool.result` 不进 `/message` 投影**（`execution.py`：「tool 事件不入节点（与实时 /message 一致）」；`MessageNode` 无 tool_calls 字段）。故 parts 永远只有 text → 结构性假阴性。
- 真相（truth DB `event` 表，现核现码）：本文件第三/五节那两次"FAIL"的会话，账本里**真模型早就 `assistant.tool_calls=[bash{{echo <marker>}}]` → `tool.call` → `tool.result{{stdout:<marker>}}` 真执行了**。是我 verdict 逻辑读错地方，误判 FAIL。
- **正确 oracle**：读 `GET /api/event`(SSE) 或 truth DB `event` 表（按 `aggregate_id`=session_id 过滤）；PASS = 有 `tool.call` **且** `tool.result.stdout` 含 marker。中层已 fresh 实测 PASS（`test_reports/f702/c_orchestration/tool_call_rootcause/20261126T173940Z/`）。
- 结论订正：**deepseek-flash 工具调用正常、dev 未坏、F702 未修坏工具链**；全栈 prompt live **是可行的**，只是我需要用事件账本判据。见重做证据 `test_reports/f702/b/b2..b7/live-fs-*/`。
