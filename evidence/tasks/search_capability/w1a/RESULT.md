# W1a — 新核代码库搜索工具（grep / glob / list）证据摘要

- 支线 / 角色：W1a 叶（实现 + 自测），委派方 = 主线程
- 时间：2026-11-29
- 变更档：`.trae/documents/20261129_模块i_新核搜索能力缺陷诊断与修复设计.md` §2.1 W1（本叶不写该档，状态由主线程推进）
- 代码面：**add-only**，未改既有 7 工具的语义 / 描述 / spec

## 一、改动清单（文件 + 行区间）

| 文件 | 行区间 | 内容 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | 54–56 | 新增 `import fnmatch` / `import re`（既有 import 顺序未动） |
| 同上 | 47–52（docstring） | 追加 grep/glob/list 纪律条目（纯文档） |
| 同上 | 67–68 | `ALLOWED_TOOL_NAMES` 追加 `"grep", "glob", "list"` |
| 同上 | 273–301 / 303–328 / 330–350 | `TOOL_SPECS` 追加三个 spec（grep / glob / list） |
| 同上 | 1203–1586 | 搜索实现块：常量 + env + 权限入口 + 有界遍历 + 编码回退 + `_run_grep` / `_glob_to_regex` / `_run_glob` / `_run_list` |
| 同上 | 1637–1651 | `dispatch_tool` 追加 grep / glob / list 分支（`*_internal_error` 兜底） |
| `modules/模块i_EurekaProkaryon/session/test_search_tools.py` | 新建（351 行） | 34 个用例（权限 / 预算 / 编码 / 形状） |
| `modules/模块i_EurekaProkaryon/session/test_task_bash.py` | 236–240 | **仅**更新工具名元组精确断言（追加 3 个新工具 + 变更档指针） |
| `test_reports/search_capability/w1a/*` | 新建 | 本文件 + 红先证 / 绿日志 / 性能探针（证据，非产品代码） |

`test_tool_intent.py` **无需改动**：其断言从 `TOOL_SPECS` 派生（无精确元组），新工具名不命中既有 False 用例。

## 二、新增工具与参数

| 工具 | 参数（required 加粗） | 默认 / 上限 | 返回 `content` |
|---|---|---|---|
| `grep` | **pattern**(str, Python 正则) / path / include / max_results | 100 / 500 | `matches[{path,line,text}]`, `match_count`, `truncated`, `truncate_reason`, `scanned_files`, `elapsed_ms` |
| `glob` | **pattern**(glob，支持 `**`) / path / max_results | 200 / 1000 | `paths[]`(POSIX 排序), `count`, `truncated`, `truncate_reason`, `scanned_files`, `elapsed_ms` |
| `list` | path / max_results | 200 / 500 | `entries[{name,type,bytes}]`(目录尾 `/`、目录在前), `count`, `truncated`, `truncate_reason`, `elapsed_ms` |

错误码：`grep_bad_pattern` / `tool_bad_arguments` / `tool_not_allowed` / `path_not_allowed` / `*_cancelled` / `*_internal_error`。预算超限**不抛异常**，返回已收集结果 + `truncated=true, truncate_reason="budget"`。

硬约束落点：
1. 权限矩阵 = `_agent_of` + `_resolve_in_root` + `_search_path_allowed`（Geass 仅 `public`；Homura 仅 `.eureka/.anchors` / `.anchors`；其余全仓只读）；入口与越界一律 `path_not_allowed`，**不静默成空结果**。
2. 有界预算：`EUREKA_SEARCH_MAX_FILES`(20000) / `EUREKA_SEARCH_TIMEOUT_S`(20s，代码级 deadline) / `EUREKA_SEARCH_MAX_FILE_BYTES`(2MB) / `EUREKA_SEARCH_EXCLUDE`（默认 `.git,node_modules,__pycache__,.pytest_cache,.venv,venv,target,dist,build,out-offset-*,test_reports,cold-archive`，**只作用于遍历途中遇到的目录**，`path` 显式指向被排除目录内部时仍可进入）；符号链接不跟随；前 8KB 含 NUL 判二进制跳过。
3. 编码：`utf-8` → `mbcs` → `utf-8 errors="replace"`；单行 >500 字符截断加 `…`。
4. 总量：结果序列化估算 ≤200KB（超出置 `budget` 提前停）。
5. 取消：每文件检查 `context["session"].halt` → `grep_cancelled` / `glob_cancelled` / `list_cancelled`。
6. 不抛异常：dispatch 分支全部 `except` → typed `*_internal_error`。
7. 三个 description 均写明：优先于 bash、默认排除目录（list 除外）、结果上限、`path` 为仓库相对路径。

## 三、红先证（先红后绿）

1. **红**：先只写 `test_search_tools.py`（工具未实现）跑一次 → `red_pre_fix.txt`（同目录）：
   `33 failed, 1 passed in 1.64s`。失败形态 = `assert tool_not_allowed is True` / `KeyError: 'grep'`（spec 未登记）；
   唯一通过项 = `test_missing_agent_denied`（其断言本就期望 `tool_not_allowed`，属同码路，不构成绿证）。
2. **绿**：实现后同文件 → `green_search_tools.txt`：`34 passed`。

## 四、测试数字

| 套件 | 结果 | 日志 |
|---|---|---|
| `test_search_tools.py`（新增） | **34 passed** | `green_search_tools.txt` |
| `test_task_bash.py`（回归） | 27 passed | `green_task_bash.txt` |
| `test_tool_intent.py`（回归） | 35 passed | `green_tool_intent.txt` |
| `test_governance_file_tools.py`（回归） | 22 passed | `green_governance_file_tools.txt` |
| `test_execution.py`（回归） | 20 passed | `green_execution.txt` |
| 额外旁证（非契约要求） | `test_governance_entry.py` + `test_kernel_rules_skills.py` 24 passed；`test_a1_model.py` 41 passed | — |

新文件覆盖点：grep 命中/未命中/正则非法/include/max_results 截断、显式进入被排除目录、二进制跳过、mbcs 回退、长行截断、取消；glob `**/*.py` / `*.md` / 排序稳定 / max_results / 取消 / 缺参；list 排序 + 目录尾斜杠 + 单层 + max_results + 缺失路径；权限矩阵（Geass/Homura/GN-004/eureka/general/空 agent）；`../` 与绝对出仓逃逸；`MAX_FILES` / `TIMEOUT_S` budget 截断；`EUREKA_SEARCH_EXCLUDE` 覆写；`ALLOWED_TOOL_NAMES` 与三个 spec 的 `required`。

## 五、性能实测（真实仓库根，`perf_probe.py` / `perf_run.txt`）

`REPO_ROOT = D:\eureka_agent`，agent = eureka：

| 调用 | 结果 | 耗时 / 扫描 |
|---|---|---|
| `grep{pattern:"def build_system_text", include:"*.py", path:"modules"}` | ok, match_count=2 | **elapsed 516ms**, scanned_files=1932 |
| `grep{pattern:"TODO", include:"*.py", path:"modules"}` | ok, match_count=3 | elapsed 357ms, scanned_files=1932 |
| `glob{pattern:"**/*.py", path:"modules", max_results:50}` | ok, count=50, truncated(max_results) | elapsed 2ms, scanned 52 |
| `list{path:"modules"}` | ok, count=20 | elapsed 0ms |

量产实测：`modules/` 全树约 1.9k 文件，单次 grep ≈0.36–0.52s（含读盘），远低于 20s deadline；`scan` 计数与预算口径一致。

## 六、残余风险 / 需主线程裁决

1. **变更档状态未推进**：`20261129_模块i_新核搜索能力缺陷诊断与修复设计.md` 仍为「分析中」、第五章待填——本叶写面不含 `.trae/documents/`，请主线程更新（W1 核层已落地）。
2. **大仓库最坏情形**：默认 `max_scanned_files=20000` 时，极端慢盘 + 2MB 文件密集场景仍可能触 20s deadline 返回 partial（设计即如此，`truncate_reason="budget"`）；实测 `modules/` 无此风险。全仓根（≈70GB 排除后）未在本叶实测（超出 ≤40min 窗口），建议后续按需实测一次根级 grep。
3. **符号链接文件被整体跳过**（含指向真实文件的链接），与大仓库惯例一致；若有依赖 symlink 的代码布局需另行裁决。
4. **`include` 语义**：无 `/` 时按 basename 匹配（贴合 ripgrep `-g '*.py'`），含 `/` 时按仓库相对路径匹配；未做多 pattern（逗号分隔）支持——按本批 spec 不需要。
5. **未接桥/GUI/TUI**（W2–W4）：本叶只交付核层工具面；桥实时可见性仍按诊断档 B1 缺 `_DurableToolMapper`，人类活测前需 W2 落地。
