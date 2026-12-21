# F1 RESULT：核搜索工具阻断项修复 + 回归

- 修复者：叶（修缺陷 + 回归）
- 输入：`test_reports/search_capability/v1/REVIEW.md`（独立复核，2 阻断 + 5 非阻断）
- 被改文件：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`（仅 grep/glob/list 区段 + 顶部 `stat`/`sys` 导入）、`modules/模块i_EurekaProkaryon/session/test_search_tools.py`
- 未触碰：`execution.py` / `config.py` / `prompt_assembly.py` / `skills.py`、`public/**`、`.eureka/**`、桥、cherry、TUI；未引入第三方依赖

## 0. 结论（三值）

**已闭合（可复算）**：A1 / A4 / A3 / A2 / A4b / A5 确定性与 include 路径语义。测试 `test_search_tools.py` **49 passed**；回归四件套 + governance **188 passed**。

## 1. A1【阻断】junction / reparse point 读隔离绕过

- **复现（修复前机理）**：`cmd /c mklink /J public/link <仓外>` 后实测 `entry.is_symlink()=False`、`entry.is_dir(follow_symlinks=False)=True`、`entry.is_junction()=True`、`st_file_attributes=0x410`（探针 `probe_junction_check.py`）——旧实现只拦 symlink，故递归进入 junction 目标，Geass 读到 `public/link/evil.txt`。
- **修法**（`builtin_tools.py`）：
  - `_search_is_reparse(entry)`：`is_symlink()` / `DirEntry.is_junction()` / `st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT` 任一命中即视为不可跟随；文件与目录都跳过（`_search_iter_files`、`_run_list`）。
  - `_search_within(path, real_base)`：`os.path.realpath` 归属校验；目录进入前与文件产出前各校验一次。`real_base = realpath(允许根=搜索 base)`。
  - 纵深：`_search_iter_files` 产出 `rel` 前再跑一次 `_search_path_allowed(agent, rel)`（按 agent 复检读权限）。
- **复算**：`test_grep_and_glob_skip_junction_outside_root`、`test_absolute_junction_target_stays_out` **真跑未 skip**（mklink rc=0）：Geass 搜索结果恰为 `{"public/x.py"}`，junction 目录不被 grep/glob/list 遍历。

## 2. A4【阻断】正则灾难性回溯

- **修法**：
  - grep 扫描体移入子进程（`_SEARCH_RUNNER` 源码内嵌字符串，经 `python -c` 拉起；参数 stdin JSON；`creationflags=0x08000000` 无窗）；父进程只做权限校验 + 枚举 + 结果整形。
  - 父进程 `Popen.communicate(timeout=remaining+3s)`；超时 `kill()` + 回收 → `grep_timeout`（`ok=false`）。`_SEARCH_LAST_PROC` 暴露给测试断言 `poll() is not None`（无孤儿）。
  - 模式快速拒绝：长度 >500 或嵌套量词 `(...+)+` / `(...*)*` / `(...{m,n})+` → `grep_pattern_too_complex`（父进程先判，子进程不白跑）。
  - 纯字面量（无 `\^$.*+?()[]{}|`）→ 子进程内 `str.find` 快路径。
  - glob 侧：`_glob_to_regex` 只留作父进程**校验**（捕获 `[z-a]`/`[!]` 的 `re.error`）；实际匹配改为**非回溯 DP** `_glob_match`（O(模式×名字)），`*a*a*…*b` 不再指数回溯。
- **复算**：`grep{(a+)+$}` 对 29 字符行 → `grep_pattern_too_complex`，**0.001s**（≤3s 要求）；`glob{*a…*b}` 对 34 字符文件名 → **0.09s** 正常返回；注入 `sleep(30)` runner 的强制超时用例 → `grep_timeout`，**1.52s**，`proc.poll() is not None`。

## 3. A3 预算按 UTF-8 字节

- **修法**：`_search_payload_len` 改为 `len(json.dumps(item, ensure_ascii=False).encode("utf-8"))`；新增 `_search_fit_bytes(content, list_key, count_key)` 兜底整形（子进程结果回来后再压一次，超限置 `truncated=true, truncate_reason="bytes"`）。glob 用 `len(rel.encode("utf-8"))+4`。
- **复算**：200×500 CJK 行、`max_results=500` → `match_count=131`，序列化 **203957 字节 ≤ 204800**，`truncate_reason="bytes"`（修复前同场景 581037 字节 / 205305 字符）。

## 4. A2 env 无上界

- **修法**：新增 `_search_env_int/_search_env_float` 夹取；grep/glob 共用：`EUREKA_SEARCH_MAX_FILES ∈ [1, 200000]`、`EUREKA_SEARCH_TIMEOUT_S ∈ [1, 120]`；非法值经 `_env_int/_env_float` 回落默认后再夹取。
- **注意（测试口径调整）**：原 `test_budget_deadline_truncates`（设 `-1` 期望立即截断）与「下限 1s」直接冲突，已替换为 `test_budget_deadline_env_is_clamped_low`（负值夹到 1s，不再立即截断）+ `test_budget_env_bounds`（上限/下限/非法值三态）。

## 5. A4b 畸形 glob → internal_error

- **修法**：`_glob_validate` 前置拒绝反斜杠 / 未闭合 `[`；`_glob_to_regex` 编译异常捕获为 `glob_bad_pattern`（不再落 `glob_internal_error`）。
- **复算**：`[`、`\`、`[z-a]`、`[!]` 四例均返回 `glob_bad_pattern`。

## 6. 复核补充两项

- **grep 顺序确定性**：父进程 DFS `sorted(name)` + `stack.extend(reversed(subdirs))`，子进程按同一文件序 + 行号序 → 两次运行 `matches` 完全一致，同文件行号升序（`test_grep_order_deterministic`）。
  - 注：跨文件顺序为「DFS 名称序」，**不保证全局字典序**（与原实现一致，未改语义）。
- **include 路径分隔符**：含 `/` 时按完整相对路径、`*` 不跨 `/`（贴 ripgrep `-g`）；不含 `/` 时按 basename。`include="src/*.py"` → 仅 `src/app.py`（`test_grep_include_full_relative_path`）。实现由子进程 `_glob_match` 承担，父进程先做合法性校验。

## 7. 测试与实测数字

| 项 | 结果 |
|---|---|
| `test_search_tools.py` | **49 passed**（原 34；+15 新用例） |
| 回归 `test_web_tools/test_task_bash/test_tool_intent/test_execution/test_governance_file_tools` + search | **188 passed** |
| 单独回归 web/tash/intent/execution | 117 passed |
| junction 用例 | **真跑（未 skip）**，mklink rc=0 |
| grep 灾难性模式耗时 | 0.001s（快速拒绝） |
| glob 灾难性模式耗时 | 0.09s（DP） |
| grep 子进程强制超时 | 1.52s，无孤儿 |
| `modules` 树 grep（`def _run_grep`，1935 文件） | 1.22s（含子进程启动） |
| `modules` 树 glob（`**/*.py`） | 0.81s |
| CJK 大命中预算 | 203957 字节，reason=bytes |

复算命令（PowerShell）：

```powershell
python -m pytest "modules/模块i_EurekaProkaryon/session/test_search_tools.py" -q
python -m pytest "modules/模块i_EurekaProkaryon/session/test_web_tools.py" "modules/模块i_EurekaProkaryon/session/test_task_bash.py" `
  "modules/模块i_EurekaProkaryon/session/test_tool_intent.py" "modules/模块i_EurekaProkaryon/session/test_execution.py" `
  "modules/模块i_EurekaProkaryon/session/test_governance_file_tools.py" -q
```

## 8. 残余风险 / 未闭合

1. **junction 用例依赖 `mklink /J`**：本机成功真跑；在禁用 junction 的环境会 `skip`（用例内记录原因），非静默跳过。
2. **子进程启动成本**：每次 grep/glob 约 +80–120ms；`modules` 树实测仍在 1.2s / 0.8s 量级。
3. **grep 子进程硬超时 = 剩余 deadline + 3s**：灾难性回溯被快速拒绝时不触发；未知高危正则最坏约 23s 被杀（有界、无孤儿），非期望路径。
4. **`include` 语义变化**：原 `fnmatch`（`*` 可跨 `/`）→ 现路径感知（`*` 不跨 `/`，贴 ripgrep `-g`）；无既有用例依赖旧跨层行为。
5. **`grep` 跨文件顺序**：DFS 名称序，非全局字典序；未改既有语义，仅新增确定性断言。
6. **父进程枚举期内存**：`files` 列表按 `max_files`（默认 20000 / 上限 200000）有界，极端上限下 JSON 载荷可达数十 MB，仍在单次 ≤5min / RSS 1GB 门内（未实测 200000 极限）。
