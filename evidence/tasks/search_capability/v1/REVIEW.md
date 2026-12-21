# V1 独立复核：核搜索工具 + 桥工具帧

- 复核者：叶（独立复核者，只读被审代码）
- 复核快照：2026-11-29 20:00–20:10（**复核期间被审文件被并行支线修改，见 §4-补充**；所有结论已在最新文件上复算）
- 被审对象：W1a（`modules/模块i_EurekaProkaryon/session/builtin_tools.py` + `test_search_tools.py`）、W2a（`modules/模块0_核适配层/u0_http_bridge.py` `_DurableToolMapper` + `u0_kernel_adapter.py` 历史补参 + `test_search_tool_frames.py`）

## 0. 裁决

**需修复（NOT FIXED）。** 共 7 项：**2 项阻断 + 5 项非阻断**。

- 最严重 1：**A1 权限矩阵可被 Windows 目录 junction 绕过**——Geass（仅 `public/**`）实际读到了 `public/` 之外（junction 目标目录）的文件。见 §2-A1。
- 最严重 2：**A4 用户正则/glob 无回溯超时**——`(a+)+$` 对 29 字符行挂死 >12s（grep），`*a*a*…*b` 对 34 字符文件名挂死 >12s（glob），代码级 deadline 在内层匹配循环内不生效。见 §2-A4。
- 其余（非阻断）：A3 多字节预算按「字符」而非「字节」计（CJK 实测 581KB > 200KB）、A4b 畸形 `[...]` 落 `glob_internal_error`、B3 `ok` 缺失时误判 success（生产路径不可达）、B6 历史投影 dict 形态 `arguments` 未进 `state.input`、A2 env 无上界。

## 1. 复算证据（命令 + 真实输出摘要）

> 说明：本机所有命令均在 `D:\eureka_agent` 下执行；路径含中文模块名。复核期间 `builtin_tools.py`（20:03:23）、`u0_http_bridge.py`（20:01:22）被并行支线改动，下列数字均为**改动后重跑**。

1) W1a 回归（A7）：
```
python -m pytest modules/模块i_EurekaProkaryon/session/test_search_tools.py \
  .../test_task_bash.py .../test_tool_intent.py \
  .../test_governance_file_tools.py .../test_execution.py -q
=> 138 passed in 10.73s   (34+27+35+22+20，与自述一致)
```

2) W2a 帧测试：`python -m pytest modules/模块0_核适配层/test_search_tool_frames.py -q` → **14 passed**。

3) W2a 回归四件套：`test_u0_bridge_b5g20_text_delivery.py` + `test_f702_yellow_bridge_semantics.py` + `test_f37_w1_d2_prokaryon_tool.py` + `test_u0_kernel_backend_r13_5.py` → **58 passed**（连同帧测试 = 72，与自述一致）。

4) 声称的 2 个失败（复现）：
```
python -m pytest .../test_u0_http_bridge.py .../test_u0_bridge_sse_pool.py -q
=> 2 failed, 104 passed
WARNING u0.bridge:u0_http_bridge.py:9333 SSE 桥接核端异常: AttributeError:
        '_HeartbeatHost' object has no attribute 'server'
FAILED ...test_live_client_survives_many_silent_check_cycles
FAILED ...test_heartbeat_attempted_and_stream_reclaimed
```
**归因证明（非 W2a 引入）**：两处均在 `_stream_events` 里 `getattr(self.server, "_metrics", ...)` 直接求值 `self.server`（当前 `u0_http_bridge.py:9155` 同源写法；失败点 9333），发生在工具映射逻辑之外。注入 `_HeartbeatHost.server = None` 后单跑该用例 → **OK**。即失败=测试替身缺真实 handler 必有的 `.server`，与本次改动无关。

5) 红先证真伪：
- `w1a/red_pre_fix.txt` 末行 `33 failed, 1 passed`，失败态统一为 `{'error_code':'tool_not_allowed'}`（工具未注册）→ **真·实现前红**。
- `w2a/RED_pytest.txt` `12 failed, 2 passed, 1 error`，失败态为 `assertIsNotNone(_DurableToolMapper)` → **真·实现前红**；2 passed = 文本路径（不受影响）。
- 注：`w2a/RED_pytest.txt` 的 teardown `UnboundLocalError: _WATCHDOG`（:354）说明该红证跑的是**更早一版测试文件**（当前 :354 已是 `global _WATCHDOG`）。属证据件版本瑕疵，不影响结论。

6) A1/A3/A4 自建探针（`C:\Users\jopsa\AppData\Local\Temp\opencode\*.py`，只读仓库、自建临时根）：
```
probe_junction.py -> grep ok=True matches=public/link/evil.txt, public/link/s.txt
probe_cjk.py      -> count=378 trunc=budget chars=205305 utf8_bytes=581037 over200k=True
probe_limits.py   -> file-as-path path_not_allowed; UNC path_not_allowed;
                     linetrunc len=501; glob deterministic True; invalid/huge env ok
_child_regex.py (timeout=12) -> TIMEOUT（grep 灾难性回溯）
_child_glob.py  (timeout=12) -> TIMEOUT（glob 模式 ReDoS）
```

## 2. 核 grep/glob/list 发现（A1–A7）

### A1 权限矩阵绕过 —— **阻断** ❌
- 位置：`builtin_tools.py:1296-1303`（`_search_path_allowed` 只校验起始目录）、`builtin_tools.py:1350-1396`（`_search_iter_files`）；关键在 **:1378 `entry.is_symlink()` 与 :1380 `entry.is_dir(follow_symlinks=False)`**。
- 问题：Windows **目录 junction 不是 symlink**——`DirEntry.is_symlink()=False`、`is_dir(follow_symlinks=False)=True`（Python 3.13 实测，`is_junction()=True`）。因此递归进入 junction 目标目录；文件 `rel` 被拼成 `public/link/...`（看似在 public 内），内容实际读自仓外/`public` 外。
- 复现（实测输出见 §1-6）：在临时根建 `public/link -> secret`，`grep{pattern:needle,path:public}` 以 `agent=Geass` 调用，返回 `public/link/evil.txt`（"here_is_a_needle_outside_public"）与 `public/link/s.txt`（secret 内容）。
- 其余路径**已正确拒绝**（实测）：`public/../modules`、`public/sub/../../modules`、仓内绝对路径、UNC `\\?\C:\Windows`、`path` 指向文件 → 均 `path_not_allowed`；`PUBLIC`/`Public`/`public ` 归一化为 `public`（未越界）；`Homura .anchors/../modules` → 拒绝。
- 建议修法：`_search_iter_files` 增加 junction/reparse point 判定后再 `continue`（`getattr(entry,"is_junction",lambda:False)()` 或 `entry.stat(follow_symlinks=False).st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT`）；并在 **yield 时**对 `rel` 再跑一次 `_search_path_allowed(agent, rel)` 作为纵深。
- 阻断：**是**（Geass/Homura 的读隔离是该工具的核心承诺）。

### A2 预算可绕过 —— 非阻断（信息级）
- `_env_int/_env_float`（:469-486 附近）非法值回落默认 → 实测 `EUREKA_SEARCH_MAX_FILES=abc` 正常。
- `EUREKA_SEARCH_MAX_FILES/TIMEOUT_S` **无上界**：设 `1e9` 接受（实测 `huge env/huge timeout env` 均 ok）。默认 20000/20s 有效；`truncate_reason="budget"` 在 files/deadline/result-bytes 超限时置位（实测 `budget`）。
- junction 环：靠 `max_files`/deadline 兜底（scanned_files 只计文件，纯目录环依赖 deadline）→ 不构成无界，但与 A4 叠加可拉长。
- 建议：对 env 做上限夹取（如 timeout ≤ 120s、max_files ≤ 200000）。

### A3 输出预算 —— 非阻断（中）❌（超限）
- 位置：`_search_payload_len`（:1429-1433）用 `len(json.dumps(...))` = **字符数**；glob :1578/1583 用 `len(file_rel)` 同理。
- 实测：500 上限内命中 378 条 CJK 行，`truncate_reason=budget` 于 205305 **字符**触发，但实际 UTF-8 **581037 字节**（>200KB 约 2.8×）。
- 其余正确：`text` 截断 500 字符（实测 len=501 含省略号）；`\x00` 前 8KB 判二进制；**先 `stat().st_size` 再读**（:1402 附近），>2MB 跳过；单文件读入 ≤2MB 有界。
- 建议：预算改为 `len(json.dumps(...).encode("utf-8"))`（glob 用 `len(file_rel.encode("utf-8"))`）。

### A4 正则风险 —— **阻断** ❌
- 位置：grep `builtin_tools.py:1476-1478`（`for line: if not regex.search(line)`，内层**无 deadline/halt 检查**）；glob `:1576`（`matcher.match(target)`）；`_glob_to_regex` 把 `*`→`[^/]*`、`**`→`.*`，可组合出指数回溯。
- 实测：`grep{(a+)+$}` 对 `"a"*28+"!"` → 子进程 12s 超时被杀；`glob{*a*a*a*a*a*a*a*a*a*a*a*b}` 对 34×`a`+`c.txt` → 12s 超时。20s deadline 只在外层迭代检查，单次 `re.search` 无法被打断。
- `grep_bad_pattern` 仅捕获 `re.error`（:1445）；3.13 下 `a{1000000000}`/300 层嵌套均能编译，`OverflowError/RecursionError` 未被专门覆盖（若抛出会由 dispatch 兜为 `grep_internal_error`，非崩溃）。
- 建议：使用可中断匹配（第三方 `regex` 的 `timeout=`，或把匹配放子进程/线程并硬超时）；退路：匹配前把行截断到 `SEARCH_LINE_MAX_CHARS` 再 `search`（改变语义，需人类确认）+ 内层加 deadline 检查。
- 阻断：**是**（违反 §4.16「禁无界循环/必须代码级时间墙」，可挂死核工具线程）。

### A5 确定性 —— 通过 ✅
- `_search_iter_files` 每层 `sorted(iterator, key=name)` + `stack.extend(reversed(subdirs))`，单线程；grep 行序/文件序稳定；glob `paths.sort()`（:1592）。实测两次 glob 结果完全一致。

### A6 红先证真伪 —— 通过（附证据瑕疵）
- `red_pre_fix.txt` = 33 failed/1 passed，失败原因 `tool_not_allowed`（工具缺失）→ 真红；`green_search_tools.txt` 34 passed 与当前复跑一致。✅
- 瑕疵：`green_task_bash.txt`（27 passed）对应**10 工具元组**，但复核期间 W1b 已把 `test_task_bash.py:239-241` 改成 **12 工具元组**（+`websearch`/`webfetch`）；当前仍 27 passed，但该 green 件对当前测试文件不可逐字复现。

### A7 既有回归 —— 通过 ✅
- 实跑 138 passed（见 §1-1），与自述 34/27/35/22/20 全部一致。

## 3. 桥 `_DurableToolMapper` 发现（B1–B7）

### B1 双帧 —— 通过 ✅
- 接入序（当前 :9295-9307）：`_tool_frames = tool_mapper.map(event)`；`if not _tool_frames: _enqueue(event)`；随后 text 帧、tool 帧。durable `tool.call/result` 的 `_tool_frames` 非空 → **原文不再入队**；集成测试 `test_tool_call_and_result_reach_gui_namespace` 断言输出无 `tool.call`/`tool.result` 类型帧 → 无双重。已映射类型 `session.next.tool.*` 走 `return [event]` 恰一次。
- 边角：`call_id` 缺失时 `map` 返回 `[]` → 回落原样透传一条**原始 `tool.call/result`**（非双帧，但 GUI 不识别；建议接受或在 GUI 层忽略）。

### B2 去重 —— 通过 ✅
- 同 `(sid,callID)` 重复 call/terminal 各只发一次（单测 + 集成重放通过）；`_calls` 有界 4096（deque 淘汰最旧）；实测溢出后**新 callID 仍正常发帧**、被淘汰的旧 callID 再来按新状态重发（不误吞新 ID）。风险仅：>4096 个在途 callID 时可能重复发 terminal，属极端场景。

### B3 失败帧 —— 通过（附潜在隐患）
- `ok=false,error_code=null` → `error="tool_error"` 非空（实测）；`ok=true,error_code="warn"` → success 带 `error_code`；`ok` 缺失且无 error_code → **success**（实测 `content={"error":"boom"}` 也判 success）。生产发射端 `execution.py:2178/2203` 恒写 `"ok": bool(...)`，故当前不可达；若契约放宽（`ok` 可缺）则会静默吞错 → 建议要求 `ok` 必填或缺失时按 `content.error`/`detail` 判 failed。

### B4 文本路径零改动 —— 通过 ✅
- 无法做 git diff（仓库无任何 commit，被审文件均 `??` 未跟踪）。以结构+测试佐证：durable 文本事件 `tool_mapper.map` 必返 `[]` → `_enqueue(event)` 仍在 text 映射之前，顺序与改前一致；`test_text_frames_unchanged` 与 `test_u0_bridge_b5g20_text_delivery.py` 全通过（§1-2/§1-3）。

### B5 那 2 个失败 —— 通过（与本次无关）✅
- 已复现 2 failed/104 passed；根因 = 测试替身 `_Handler`/`_HeartbeatHost` 缺 `.server`，`getattr(self.server, ...)` 求值即 AttributeError（当前 :9333）。注入 `server=None` 后用例转 OK（§1-4）。位于工具映射逻辑之外，**非 W2a 引入**；但属同函数内的测试保真缺陷，建议补替身属性。

### B6 历史补参 —— 部分通过（低）❌（dict 形态）
- `u0_kernel_adapter.py:2009` `_tool_arguments_to_input` **只处理 `str`**，`dict` 返回 `None` → 实测 `arguments={"cmd":"ls"}` 时 `state={"status":"completed"}`，**无 `state.input`**；`arguments="[...]"` 才包成 `{"raw":...}`。
- 现存 readmodel 发射为 JSON 字符串（`execution.py:2100` 来自模型 `call.arguments`），故当前主路径 OK；但自述「dict 与 str 两种形态都覆盖」**不成立**（测试只覆盖 str）。建议：`dict` 直接返回，`list/其它` 包 `{"raw":...}`，与 `_DurableToolMapper._parse_input` 同口径。
- 无 state 消息形状：`state` 为 dict 时 `dict(state)` 复制后仅补 `input`，不覆盖既有键；无 result 时合成 `completed` 形状与 `r13_5` 一致（22 passed）；text/reasoning 分支未触碰。
- 注意：`test_search_tool_frames.py` 的 `tearDownModule` 现版已修 `global _WATCHDOG`，但 `RED_pytest.txt` 来自旧版（见 §1-5）。

### B7 红先证真伪 —— 通过（附版本瑕疵）✅
- RED 失败态 = `_DurableToolMapper` 不存在（`assertIsNotNone`）；2 passed 为文本路径，符合「先红后绿」；GREEN 14 passed 与当前复跑一致。

## 4. 跨批冲突（C）

- **C1（W1a vs W2a）**：**无同文件/同语义交叉**。W1a = `session/builtin_tools.py`+`test_search_tools.py`+`test_task_bash.py`；W2a = `模块0/u0_http_bridge.py`+`u0_kernel_adapter.py`+`test_search_tool_frames.py`。已核对无交集。
- **C2（工具名 vs tool_intent/精确断言）**：`tool_intent.py` 从 `TOOL_SPECS` 动态取词 → 新增工具自动生效；复跑 `test_tool_intent.py` 35 passed、`test_task_bash.py` 27 passed。✅
- **补充（复核期间发现的并行写面对撞，非 W1a/W2a 本身）**：`builtin_tools.py` 在 20:03 被 **W1b** 追加 `websearch/webfetch`（大小 74KB→100KB，`ALLOWED_TOOL_NAMES` 10→12），`test_task_bash.py` 同步改为 12 元组；`u0_http_bridge.py` 在 20:01 被其它支线修改（512KB→527KB，接入行 8867→9163）。⇒ W1a 的 `green_task_bash.txt` 已对不上当前文件；建议跨支线就 `builtin_tools.py`/`u0_http_bridge.py` 的写面做协同通告，避免证据件失真。

## 5. 需修复清单（按严重度）

| # | 严重度 | 位置 | 问题 | 复现 | 建议修法 | 阻断 |
|---|---|---|---|---|---|---|
| 1 | P0-安全 | `builtin_tools.py:1378-1384`（+1296-1303） | 目录 junction 绕过 Geass/Homura 读隔离 | §2-A1 探针：Geass 读到 `public/link/evil.txt` | `is_junction`/reparse-point 跳过 + yield 时再校验 `rel` | **是** |
| 2 | P0-可用性 | `builtin_tools.py:1476-1478`、`:1576` | 用户正则/glob 灾难性回溯，无内层时间墙 | `(a+)+$`/`*a*a*…b` 12s 超时 | 可中断 regex / 子进程硬超时 / 匹配前截行 | **是** |
| 3 | P2 | `builtin_tools.py:1429-1433`、`:1578/1583` | 预算按 char 计，CJK 超 200KB 约 2.8× | `probe_cjk`: 581KB | 改按 UTF-8 字节计 | 否 |
| 4 | P3 | `builtin_tools.py:1530-1540` | 畸形 `[...]` 落 `glob_internal_error` | `[!]`→`bad escape \Z`；`[z-a]`→`bad range` | 校验/转义字符集，或捕获 `re.error`→`glob_bad_pattern` | 否 |
| 5 | P3 | `u0_kernel_adapter.py:2009` | dict 形态 `arguments` 不进 `state.input` | `probe_bridge`: history_dict_args 无 input | `dict` 原样返回，与 mapper 对齐 | 否 |
| 6 | P3 | `u0_http_bridge.py:3225` | `ok` 缺失时误判 success | `ok_missing_with_error_content`→success | 要求 `ok` 必填或按 content 判 failed | 否 |
| 7 | P4 | `builtin_tools.py:1266-1279` 读处 | env 无上界，可放大扫描时长 | `EUREKA_SEARCH_TIMEOUT_S=1e9` 接受 | 夹取上限 | 否 |

## 6. 通过项（明确确认无问题）

- A5 遍历/匹配/排序确定性；A6 W1a 红绿真实；A7 138 passed。
- A1 的 `..`、仓内绝对路径、UNC、`path` 为文件、大小写/尾随空格归一化均正确拒绝或安全归一（junction 除外）。
- A2 非法 env 回落默认；`truncate_reason=budget/max_results` 置位正确；A3 行截断 500、二进制探测、stat 先行、2MB 上限。
- B1 无双帧；B2 4096 有界去重、溢出不误吞新 callID；B4 文本路径零改动；B5 2 个失败与本次无关（替身缺 `.server`，注入后转绿）；B7 W2a 红先证真实。
- C1 W1a/W2a 无同文件交叉；C2 新工具名不破坏 `tool_intent` 与精确断言。
- 自述数字核对：34 / 14 / 72 / 104+2 / 138 全部与实跑一致。

---

*注：本报告只读被审代码，未修改 `modules/**`、`public/**`、`.eureka/**`；探针脚本位于 `C:\Users\jopsa\AppData\Local\Temp\opencode\`。*
