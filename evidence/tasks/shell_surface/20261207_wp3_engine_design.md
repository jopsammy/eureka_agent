# 命令执行面 v2 设计稿（WP3 / 设计叶交付）

> 状态：设计稿（draft）。作者角色：叶（只读 + 仅写本文件）。
> 目标：让模型**一次写对**；Windows/macOS/Linux 同一套工具契约，平台差异在工具层吸收。
> 硬约束：不绕过治理（public/ 保护、write 权限矩阵、F702 安全阀基线 sv-baseline-v1 不变）。
> 元纪律：已按 G0-zero-mask-meta-discipline-ritual 做开题/关键判断/交付前三次召回；角色=叶，不转中层。

---

## 0. 结论先行

**最小可行 v2（P0+P1，约 1 个文件 + 测试，不新增工具名）**

1. `bash` 增参数：`cwd`、`env`、`stdin`、`timeout_s`（只减不增）、`max_output_bytes`、`argv`、`script`+`interpreter`、`shell`、`description`、`capture_stderr`（可选）。
2. 执行核心：`argv`/`script` 走 `shell=False` 直执（消灭 F4/F5/F7 的解析层根因）；`shell=powershell` 走 `-EncodedCommand`（UTF-16LE base64），顺带消灭 F4/F5。
3. 编码层：子进程 env 强制 UTF-8（`PYTHONUTF8`/`PYTHONIOENCODING`/`LC_ALL`）+ 每 call 注入 PS `[Console]::OutputEncoding`；解码回退链带 `encoding_used` 与可疑标记。
4. 有界输出 + 早停：reader 分块读、超过 `max_output_bytes` 后**继续 drain 但丢弃**（防管道阻塞），内容带 `stdout_truncated` 等 additive 字段。
5. 错误诊断层：把 exit_code + 合并流分类为可行动类别，输出 `content.diagnosis{category,hint,suggested_command?,suggested_argv?}`；**不做自动改写**。

**完整 v2（P2+P3）** 另含：`read` 行号/范围/二进制、独立 `edit`、`fs`（mkdir/move/copy/remove）、capability manifest 注入 tool description 与 system hint、独立 `exec` 工具、`run_in_background`、捆绑 shell。

**需人类裁决（详见 §12）**：① `run_in_background`（进程/资源治理）；② `timeout_s` 是否允许经豁免路径**延长**（当前只准缩短）；③ 新增 `exec`/`fs`/`edit` 是否改变 agent 工具子集矩阵；④ 是否关闭 bash 全开以让结构化工具成为真安全边界（当前**不关**，故结构化工具只算工程便利，**不是**安全边界）。

---

## 1. 现状锚点复核（真实代码）

| 事实 | 锚点 |
|---|---|
| `bash` 只有 `command` | `builtin_tools.py:128-146` |
| tool spec 动态构建（可在此拼 manifest） | `builtin_tools.py:581-592` |
| 默认墙 300s / env 覆写 / grant 消费 | `builtin_tools.py:653-654`、`:1536-1564` |
| 仓库根 & 会话根 `CURRENT_REPO_ROOT` | `builtin_tools.py:711-733`、`:1022-1024` |
| 路径根内解析（read/write/search） | `builtin_tools.py:1039-1053` |
| read：全文件、UTF-8 replace、无行号/范围/二进制识别 | `builtin_tools.py:1071-1098` |
| write 权限矩阵（eureka 仅 sandbox/undo_turn_e2e；general/GN-004 无写；public 引导 Geass） | `builtin_tools.py:724-733`、`:1101-1165` |
| 解码：utf-8→mbcs→latin-1 | `builtin_tools.py:1169-1179` |
| spawn：`shell=True`、无 `cwd`/`env`、Windows suspended+JobObject | `builtin_tools.py:1567-1596` |
| 运行：一次性 `proc.stdout.read()`（无上限）、exit_code=`returncode` | `builtin_tools.py:1782-1791`、`:1828-1832` |
| timeout/cancel：只回 typed code + 树杀证据，**不回已收 stdout** | `builtin_tools.py:1806-1822`、`:1732-1747` |
| 派发：白名单 + 运行时工具子集二次校验 | `builtin_tools.py:4036-4125` |
| 每 turn 把会话根写入 `CURRENT_REPO_ROOT` | `execution.py:2480-2486` |
| 回喂模型只含 `{ok,content,error_code}` | `execution.py:3185-3194` |
| system 装配顺序，环境提示为最后块 | `prompt_assembly.py:392-431` |
| 环境提示当前只一句话（OS+中文），进程级 lru_cache | `system_env_hint.py:247-265` |
| F1–F11 实证 | `.eureka/documents/20261207_壳层_命令壳失败模式与规避手册.md` |

**关键结论（设计由此展开）**：模型只看得到 `content` 与 `error_code`；因此一切 `hint/suggested_*` 必须放进 `content`（顶层新增字段到不了模型）。`read` 走会话根，`bash` 不传 cwd 因而继承**核进程工作目录**——两者根不一致，是"模型以为在仓库根、命令却在别处"的静默源。

---

## 2. 工具契约 v2（additive）

### 2.1 归属决策：不新增 `exec`（最小）；完整 v2 再加

- **最小 v2**：`bash` 增 `argv`/`script`，不新增工具名。理由：新增工具名要动 `ALLOWED_TOOL_NAMES`（`:87-88`）、`dispatch_tool`（`:4036-4125`）、`build_tool_specs`（`:581-592`）与各 agent 的 `effective_tool_names`/registry `allowed_tools` 子集——牵动治理工具矩阵，风险大于收益；模型已熟悉 `bash`。
- **完整 v2**：若要 telemetry 区分"结构化直执 vs shell"，再引入 `exec`：与 `bash` 共用执行核心，**强制 `shell=False`**，**不接受 `command`**，只收 `argv`/`script`。`bash` 仍是 shell 串入口。二者边界 = 解析层有无 shell。（新增工具名 = 治理相邻，需复核 §12-③。）

### 2.2 `bash` 参数 schema 草案（JSON）

```json
{
  "type": "object",
  "properties": {
    "command":   {"type": "string", "description": "Shell command string (legacy). Exactly one of command|argv|script."},
    "argv":      {"type": "array", "items": {"type": "string"}, "description": "Direct exec args, no shell. Preferred for paths/quotes/multiline-free tasks."},
    "script":    {"type": "string", "description": "Program text for interpreter (python|node|pwsh|powershell|sh|bash|cmd). Passed via stdin/-e/-EncodedCommand, avoids length wall & quoting."},
    "interpreter":{"type": "string", "enum": ["python","node","powershell","pwsh","sh","bash","cmd"]},
    "shell":     {"type": "string", "enum": ["auto","cmd","powershell","pwsh","sh","bash","python","node"], "description": "Shell dialect that parses `command`. auto = platform default (cmd on Windows, sh on POSIX). Never silently switches per-command."},
    "cwd":       {"type": "string", "description": "Working dir; absolute or relative to session workspace. Must exist. Default: session workspace (flag-gated)."},
    "env":       {"type": "object", "additionalProperties": {"type": "string"}, "description": "Extra env vars merged over inherited env."},
    "stdin":     {"type": "string", "description": "Text piped to child stdin (UTF-8). Bounded (<=1MiB)."},
    "timeout_s": {"type": "number", "description": "Upper bound; can only LOWER the governed wall (env/grant), never raise it."},
    "max_output_bytes": {"type": "integer", "description": "Cap on captured stdout bytes; overflow drained+discarded. 0 = legacy unbounded (discouraged)."},
    "capture_stderr": {"type": "boolean", "description": "Keep stderr separate in content.stderr (default false = merged, legacy)."},
    "description": {"type": "string", "description": "Human label for audit/telemetry only; never executed."}
  },
  "additionalProperties": false
}
```

### 2.3 逐项取舍

| 参数 | 为什么加 | 解决 | 默认 | 冲突/风险 |
|---|---|---|---|---|
| `argv` | 绕过 shell 解析：引号/换行/代码页/`&` 全部不参与 | F4/F5/F7 根因；路径含空格/中文 | 无（与 command 二选一） | 与 `command` 同给 → `bash_conflicting_args` |
| `script`+`interpreter` | 程序文本不经命令行，绕 8171 墙；可多行 | F5/F9；写文件/批处理可靠 | 无 | 选 python/node 时 cmd 环境不保证解释器存在（manifest 告知） |
| `shell` | 让模型显式选方言，避免"以为 bash 实为 cmd" | `ls` not recognized、单引号原样 | `auto`=平台默认 | **禁止静默换 shell**；只按显式值切换 |
| `cwd` | 修 `read` 走会话根 / `bash` 走核进程 cwd 的错位 | "明明有文件却说找不到" | 会话根（flag 可回 `process`） | 默认变更属行为变更 → flag + 公告 |
| `env` | 注入 `PYTHONIOENCODING`、业务变量，免前缀重写 | F1/F3；参数化 | 继承 env + 合并 | 值必须 string；不得写入密钥（调用方责任） |
| `stdin` | 大输入不占命令行；`python -` 读 | F9；批处理 | 无 | 写入需独立 writer 线程，防与读端互锁 |
| `timeout_s` | 模型可主动缩短自限 | 防呆等 | 不设=沿用 governed wall | **只准 `min(requested, wall)`**；延长=治理面（§12-②） |
| `max_output_bytes` | 现状无上限 `read()` 有 OOM/上下文风险 | 稳定性/上下文保护 | 1MiB（`=0` 回退无界） | 截断需继续 drain，否则子进程阻塞 |
| `capture_stderr` | 分离可提升诊断精度 | 诊断 | false（兼容合并流） | true 时 `stdout` 不再含 stderr（显示语义变化，opt-in） |
| `description` | 审计/事件可读 | 可观测性 | 无 | 仅记录，不参与执行 |

### 2.4 参数校验与 typed error（只增不改）

| 情形 | error_code | 附带（content） |
|---|---|---|
| `command`/`argv`/`script` 数量 ≠1 | `bash_conflicting_args` | `detail` + 允许组合 |
| `argv` 非 string 数组 / 空数组 | `bash_bad_argv` | 首个非法项索引 |
| `shell`/`interpreter` 非法值 | `bash_bad_arguments` | 允许枚举 |
| `cwd` 不存在 | `bash_cwd_not_found` | `resolved`、`nearest_existing`、`hint` |
| `cwd` 不可解析 | `bash_bad_cwd` | `detail` |
| `timeout_s` 非数/≤0 | `bash_bad_timeout` | 允许区间 |
| `stdin` 超 1MiB | `bash_stdin_too_large` | 实际大小/上限 |
| Windows 命令串过长 | `bash_command_too_long` | 长度/阈值/建议改用 `script`/`argv`/write 工具 |

保留既有：`bash_bad_arguments` / `bash_spawn_failed` / `bash_timeout` / `bash_cancelled` / `bash_failed` / `bash_internal_error`。

---

## 3. 执行管线

### 3.1 参数归一化 + 冲突检查

```python
def _normalize_bash_spec(parsed):
    forms = [k for k in ("command","argv","script") if parsed.get(k) is not None]
    if len(forms) != 1: return None, _error(... "bash_conflicting_args" ...)
    if "argv" in forms and not _is_str_list(parsed["argv"]): return None, _error("bash_bad_argv")
    if "script" in forms and not parsed.get("interpreter"): return None, _error("bash_bad_arguments")
    return spec, None
```

### 3.2 cwd 解析

```python
def _resolve_bash_cwd(raw):
    if raw in (None, ""):
        # P1 由 _run_bash 注入默认；P0 保持 None（= 继承进程 cwd，逐字旧行为）
        return default_cwd_or_none()
    candidate = Path(raw) if Path(raw).is_absolute() else _repo_root_path() / raw
    resolved = candidate.resolve()
    if not resolved.is_dir(): return None, "bash_cwd_not_found"
    return resolved, None
```

- **不做仓内限制**：bash 全开，`cd` 可到任意处；限制 `cwd` 只会制造不一致。仅校验"存在"。
- **不持久化 `cd`**：每次 call 新进程；跨调用 `cd` 持久化 = 会话级可变状态 + 并发/复现问题（且 F11 类）。用 `cwd` 参数替代。
- **默认值**：P0 保持 `None`（word-for-word 旧行为）；P1 起默认 = `CURRENT_REPO_ROOT`（会话根），由 `EUREKA_BASH_CWD_DEFAULT=process` 回退。属**行为变更**，单独公告。

### 3.3 spawn（保留 JobObject；不改旧签名）

现状测试以 `lambda command: (...)` monkeypatch `_spawn_bash_process`（`test_bash_process_tree.py:84-85`）。因此：

```python
# 旧路径：仅 command、无新参数 → 原样调用，保证旧 stub/旧测试继续成立
if spec.is_legacy_command_only():
    proc, job, method = _spawn_bash_process(spec.command)      # L1567 不变
else:
    proc, job, method = _spawn_process_v2(spec)                # 新函数，内部同 JobObject 逻辑
```

`_spawn_process_v2` 分支：

| 形态 | Popen |
|---|---|
| `argv` | `Popen(argv, shell=False, cwd=..., env=...)` |
| `script`+`python`/`node` | `Popen([interp, "-e"|"-c", script], shell=False, ...)`；或写临时文件后传路径（长脚本） |
| `script`+`powershell` | `Popen([ps, "-NoProfile", "-EncodedCommand", b64], ...)`（脚本内首行注入 OutputEncoding） |
| `script`+`sh/bash` | `Popen([shell, "-s"], stdin=PIPE, ...)`（脚本经 stdin，避长度墙） |
| `command`+显式 `shell` | 按方言构造：cmd → `cmd /d /s /c`；powershell → `-EncodedCommand`；sh/bash → `-c` |
| `command`+`auto` | 平台默认（Windows `cmd /d /s /c`，POSIX `sh -c`），**语义同现状** |

Windows 仍 `_CREATE_NO_WINDOW | _CREATE_SUSPENDED` → `job.assign` → `_resume_process`；失败回退 `taskkill /T`（沿用 `:1567-1596`、`:1678-1729`）。`env` = `{**os.environ, **spec.env, **utf8_recipe}`。

### 3.4 环境注入（UTF-8 配方）

```python
UTF8_ENV = {
  "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
  "PYTHONLEGACYWINDOWSSTDIO": "0",
  "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8",   # POSIX（不存在时子程序自行忽略）
}
```

- **副作用**：强制 UTF-8 会改变子程序对 locale 的假设（极少数依赖 GBK 输出的程序会不同）。用 `env` 可逐 call 覆盖；`EUREKA_BASH_UTF8_ENV=0` 关闭。
- cmd 内建命令不吃 env；PS 走 EncodedCommand 内注入 `[Console]::OutputEncoding=[Text.Encoding]::UTF8; $OutputEncoding=[Text.Encoding]::UTF8`。**不依赖 `chcp`**（F11：每次 call 新进程，chcp 不持久）。

### 3.5 IO：有界 reader（修正现状无上限）

```python
cap = spec.max_output_bytes if spec.max_output_bytes is not None else _env_int("EUREKA_BASH_MAX_OUTPUT_BYTES", 1 << 20)
state = {"kept": bytearray(), "total": 0, "truncated": False}
def reader():
    while chunk := proc.stdout.read(65536):      # 分块，非一次性
        state["total"] += len(chunk)
        if len(state["kept"]) < cap:
            state["kept"] += chunk[: cap - len(state["kept"])]
        # 超出部分继续读但丢弃 → 不阻塞子进程；不 OOM
        if state["total"] > cap and not state["truncated"]:
            state["truncated"] = True
```

- `max_output_bytes=0` → 回退 `read()` 无界（兼容开关，不推荐）。
- head/tail：超过 cap 时保留"前 cap 的 70% + 尾部 30% + 中间标记"，避免只看到开头。标记写入 stdout 文本，另给 `stdout_truncated/stdout_bytes_total`。
- 二进制：字节含 NUL 或 non-text 比例高 → `binary=true`，stdout 以 base64 或"已抑制"返回（默认抑制 + 提示用 read/attach）。
- timeout/cancel：**先 reader.join 短路，再回已收 stdout**（补齐现状只回证据、不回输出的缺口；`_bash_kill_error` 增 `content.stdout_partial`）。

### 3.6 退出码语义

- `content.exit_code = proc.returncode`（不变）。
- **单 `&`**（cmd）/管道：中间步失败不可传播是 cmd 语义，工具层**不修**；见 §5 诊断（warn + 建议 `&&`）。
- POSIX 可选 `strict`：`sh/bash` 下 `set -euo pipefail` 前缀（**opt-in**，因改变用户语义）；默认关。
- timeout/cancel 的 `exit_code` 仍按现状（进程被终止后 `returncode`），并加 `content.terminated=true`。

### 3.7 超时/取消（保持既有 typed）

`timeout_s` 只做上界收缩：

```python
governed = _resolve_bash_timeout(context, command_or_script)   # 既有 grant/env
wall = min(governed, spec.timeout_s) if spec.timeout_s else governed
```

- 父 halt → `bash_cancelled`；超 `wall` → `bash_timeout`；树杀证据（`tree_kill/orphan_count/kill_method`）与 JSONL 审计**原样保留**（`:1678-1747`）。
- **不允许** `timeout_s` 突破 `governed`（否则削弱 F34 时间墙治理）。

---

## 4. 编码与解码（根除 F1/F3，界定不可根除边界）

### 4.1 源侧

| 侧 | 做法 |
|---|---|
| python/node | env：`PYTHONUTF8=1`/`PYTHONIOENCODING=utf-8`（node 默认 UTF-8） |
| powershell | `-EncodedCommand`；脚本首行 `[Console]::OutputEncoding=[Text.Encoding]::UTF8; $OutputEncoding=[Text.Encoding]::UTF8` |
| cmd 内建 | 无法持久设代码页；`chcp 65001>nul &` **每次**前缀（接受 F11 成本，或提示改用 python/PS） |
| POSIX | `LC_ALL=C.UTF-8`（回退 `en_US.UTF-8`） |

### 4.2 解码回退链

```python
def _decode_console_v2(data, declared="auto"):
    chain = (["utf-8-sig", "utf-8"] if declared=="auto" else [declared]) + ["utf-8", "mbcs", "latin-1"]
    for enc in chain:
        try: return data.decode(enc), enc, False
        except (UnicodeDecodeError, LookupError): continue
    return data.decode("utf-8", "replace"), "utf-8/replace", True
```

- `content.encoding_used`、`content.decode_had_errors`、`content.encoding_suspect`（additive；不影响旧字段）。
- `encoding_suspect` 启发式：出现 `\ufffd`；或 GBK→UTF-8 典型 mojibake 片段（`Ã`,`Â`,`ä¸`,`ï¿½`）；或 `declared` 与实际命中不一致。
- `_decode_console`（`:1169-1179`）保留，`_decode_console_v2` 在其上扩展；旧调用点/测试不受影响。

### 4.3 F3 根除条件与不可根除边界

- **可根除**：同一调用内只用**一种**壳方言 + 该方言已强制 UTF-8（PS EncodedCommand / python / node / POSIX）。
- **不可根除**：用户用 `command` 串把 cmd 与 PowerShell 混进同一 `&&` 链（两个进程各自代码页）。工具层不静默重写；诊断提示"拆成两次调用或统一用 python 编排"。

---

## 5. 错误诊断层

诊断对象写入 **`content.diagnosis`**（模型可见）。诊断只**提示**，不重跑、不改写。

```json
{"category":"command_not_found","hint":"...","suggested_command":"dir","suggested_argv":["dir"],
 "suggested_tool":{"tool":"list","args":{"path":"."}},"evidence":{"exit_code":1,"matched":"not recognized"}}
```

### 5.1 分类规则

| category | 触发（合并流正则 / 退出码） | hint 要点 |
|---|---|---|
| `command_not_found` | `is not recognized as an internal or external command`；`CommandNotFoundException`；`command not found`；`无法将.*项识别为` | 该命令是 POSIX 命令或未安装；给迁移提示 |
| `syntax_error` | `was unexpected at this time`；`SyntaxError`；`unexpected token`；`TerminatorExpectedAtEndOfString` | 引号/括号/多行问题 → 建议 `argv`/`script` |
| `path_not_found` | `The system cannot find the path`；`系统找不到指定的路径`；`No such file or directory`；`cannot find the file` | 检查 cwd/路径分隔符；建议 `cwd` 或绝对路径 |
| `permission_denied` | `Permission denied`；`Access is denied`；`拒绝访问` | 权限/占用；非文本编码问题 |
| `quoting_eaten` | `shell=powershell` 且命令含 `"`；或 `was unexpected` | **预防**：PS 走 EncodedCommand；提示用 `argv`/`script` 或「」（F4） |
| `encoding_mojibake` | `encoding_suspect=true` | 输出编码可疑；建议显式 `shell`+`script`（F1/F3） |
| `timeout` | typed `bash_timeout` | 增大需豁免；或缩任务/后台（P3） |
| `nonzero_exit` | `exit_code != 0` 且未命中上述 | 看 stdout 末尾；用 `&&` 而非 `&` |
| `cwd_not_found` | typed `bash_cwd_not_found` | 给 `nearest_existing` |

### 5.2 迁移提示表（提示 ≠ 自动改写）

| 误用 | suggested（Windows） | suggested（跨平台优先） |
|---|---|---|
| `ls` | `dir` | `{"tool":"list"}` |
| `cat` | `type` | `{"tool":"read"}` |
| `grep` | `findstr` | `{"tool":"grep"}` |
| `rm` | `del` / `Remove-Item` | `{"tool":"fs","args":{"op":"remove"}}`（P2） |
| `cp`/`mv` | `copy`/`move` | `{"tool":"fs","op":"copy|move"}`（P2） |
| `mkdir` | `md` | `{"tool":"fs","op":"mkdir"}`（P2） |
| `pwd` | `cd` | — |
| `head`/`tail` | `Get-Content -TotalCount/-Tail` | `{"tool":"read","args":{"offset","limit"}}`（P2） |

**为什么只提示不自动改写**：① 语义不等价（`ls -la`→`dir /a` 细节不同）；② 静默替换会掩盖模型意图，错误被推迟到更远处才暴露；③ 自动改写本身是"新静默层"，与"一次写对"的透明目标相悖。

### 5.3 不引入新静默失败

- 诊断永不覆盖 `ok`/`exit_code`；只附加 `content.diagnosis`。
- 无法分类时**不臆造**：保留 `category="nonzero_exit"` 或省略，绝不标 `PASS`。
- `encoding_suspect` 为真时，`ok` 仍按退出码判，但附"输出可能乱码"标记（不掩蔽）。

---

## 6. 环境能力清单（capability manifest）

**探测一次（进程级 `lru_cache(maxsize=1)`，仿 `system_env_hint.py:247-249`）**：
`os_family`、`path_sep`、`default_shell`、可用 shells（cmd/powershell/pwsh/sh/bash/python/node + 版本号）、包管理器（pip/npm/uv/poetry）、`git`、`rg`、代码页、`max_command_len`（Windows ~8000）、`supports_pipefail`、`supports_encoded_command`。

**注入两处（都只加不删）**：
1. `build_tool_specs`（`:581-592`）：给 `bash` description 追加 ≤5 行 manifest 摘要（如 `Platform: windows; shells: cmd, powershell, python, node; prefer argv for quotes; max command ~8000 chars`）。
2. `system_env_hint.build_hint_text`（`:253-265`）：在"OS+中文"后附一行能力摘要（开关 `EUREKA_CAPABILITY_MANIFEST`）。

**缓存/失效**：进程内一次性（shell 不会中途出现/消失）；`EUREKA_CAPABILITY_CACHE=0` 关闭（测试）；env 变更纳入 prompt 装配指纹（`prompt_assembly.py:343-348` 已对 hint 做指纹）。

**隐私红线（硬）**：manifest **不含** hostname / username / 绝对路径 / 密钥。python/node 只报 basename + 版本（现状探针暴露过 `C:\Users\jopsa\...`、`D:\miniconda3\...`，v2 必须剥离）。探测失败 → 该字段省略，不编造。

---

## 7. 结构化工具补位与治理边界

| 工具 | 能力 | 治理归属 |
|---|---|---|
| `read` v2 | `offset`/`limit`(行)、`with_line_numbers`、二进制识别、`encoding` | 只读，沿用 `_read_allowed`（`:1056-1062`） |
| `edit`（新） | 精确替换：唯一匹配默认、`replace_all`、多编辑数组、原子写 | **同 `write` 矩阵**（`:1101-1165`）；eureka 仅 `sandbox/undo_turn_e2e/`；public 非 Geass 拒绝并引导 Geass(s0601) |
| `fs`（新，P2） | `mkdir/move/copy/remove`（`recursive` 显式） | 目标/源路径按 `write` 矩阵；public/anchors 拒绝非治理族 |

**「不绕过治理」的边界（必须写明）**：
- 结构化工具**复用** `_resolve_in_root` + `_write_prefixes` + public 引导逻辑，**不自建第二套权限**。它们让"被允许的写"更安全（原子、精确、可审计），**不扩大**任何 agent 的写面。
- 但 **bash 全开**（F702 sv-baseline-v1）意味着：结构化工具**不是**安全边界——模型仍可用 bash 写任意文件。因此**不得**宣称"用了 edit 就受治理保护"。若要让结构化工具成为真边界，必须关闭 bash 全开——**这是治理红线的不可逆决策，需人类裁决（§12-④）**。
- 结论：**不削弱** public/ 保护与 write 矩阵；新增结构化工具只在既有矩阵内提供更安全的默认路径。

---

## 8. F1–F11 覆盖矩阵

| F | 现象 | v2 处置 | 层 | 结论 |
|---|---|---|---|---|
| F1 | PS 输出 GBK 乱码 | PS EncodedCommand 内设 OutputEncoding；解码回退 + 标记 | 源侧+解码 | 解决（子程序硬写 GBK 时降为"标记可辨"） |
| F2 | echo 重定向三重污染 | **不自动改写**；诊断 `echo ... >` → 建议 `write`/`edit`；结构化工具绕开 | 提示+替代 | 部分（shell 开放下不可强制） |
| F3 | 混合链乱码 | 单方言 + 强制 UTF-8；混链诊断 | 源侧 | 可根除（单方言）；混链不可根除（§4.3） |
| F4 | 双引号被吞 | PS EncodedCommand；`argv`；诊断 quoting_eaten | 解析层 | 解决（PS/argv）；裸 `command`+cmd 仍有 cmd 语义 |
| F5 | here-string/多行不可用 | `script`+interpreter（stdin/-e）、PS EncodedCommand | 解析层 | 解决 |
| F6 | 同行 `%ERRORLEVEL%` 恒 0 | **cmd 语义不可修**；诊断检测 `%ERRORLEVEL%` → 用工具返回 exit_code / `/v:on` | 提示 | 不可解决（如实标注） |
| F7 | 单 `&` 吞失败 | **cmd 语义不可修**；诊断检测单 `&` → `&&`/python | 提示 | 不可解决（如实标注） |
| F8 | `2>nul` 拦不住 stdout 错误 | 诊断检测 `2>nul` → 用退出码/`if exist` | 提示 | 不可解决 |
| F9 | ~8171 长度墙 | 早停 `command_too_long`（阈值 ~8000）+ 建议 `script`(stdin)/`argv`/`write`；script 路径不受限 | 入口+替代 | 解决（script/argv）；shell 串部分 |
| F10 | PS 启动 226ms | 默认算 `cmd`；文件操作建议 python；manifest 告知 | 默认+信息 | 缓解（不可消除） |
| F11 | chcp 不持久 | 不依赖 chcp；每 call 注入编码 | 源侧 | 解决 |

---

## 9. 分阶段落地

| 阶段 | 改动 | 文件 | 风险 | 回退点 | 验收钩子 |
|---|---|---|---|---|---|
| **P0 边界硬化**（最小可独立验收） | 有界 reader；解码 v2；`command_too_long` 早停；`timeout_s` 只减；typed error 扩充；旧 spawn 签名保留 | `builtin_tools.py`（`_run_bash`/`_decode_console`/`_error`）+ 测试 | 低（小输出逐字不变） | `EUREKA_BASH_MAX_OUTPUT_BYTES=0` + 新字段不影响旧断言 | 旧 `test_task_bash.py`/`test_bash_process_tree.py` 全绿；新截断/解码用例 |
| **P1 argv/script + 诊断** | `argv`/`script`/`interpreter`/`shell`/`env`/`stdin`/`cwd`；`_spawn_process_v2`；PS EncodedCommand；诊断层；cwd 默认会话根（flag） | 同上 + `execution.py` 无需改（`CURRENT_REPO_ROOT` 已就位） | 中（spawn 分支、引号） | `EUREKA_BASH_V2=off` 走旧 `_spawn_bash_process(command)`；`EUREKA_BASH_CWD_DEFAULT=process` | argv 免引号、长脚本过墙、PS 引号保真、cwd 命中会话根用例 |
| **P2 结构化工具 + manifest** | `read` 行号/范围/二进制；`edit`；`fs.mkdir`；capability manifest 注入 spec+hint | `builtin_tools.py`（specs/dispatch/新 handler）、`system_env_hint.py` | 中（新工具名→工具子集矩阵） | 逐工具 env 开关；manifest `=0` 关 | 治理矩阵回归（eureka/public/GN-004 三态）、manifest 无路径泄露 |
| **P3 重决策** | 独立 `exec`；`run_in_background`；`fs.move/copy/remove`；捆绑 shell/持久 cwd | — | 高（进程/资源/安全） | 需人类裁决后单独立项 | 见 §12 |

---

## 10. 向后兼容

- **调用方/测试/事件字段不变**：`bash{command}` 结果仍为 `{ok, content:{stdout,exit_code}, error_code}`；新增字段全部 additive 于 `content`。
- **错误码只增不改**：既有 `bash_failed/timeout/cancelled/bad_arguments/spawn_failed/internal_error` 语义不动。
- **spawn 签名**：保留 `_spawn_bash_process(command)`；新参数走 `_spawn_process_v2(spec)`，旧 monkeypatch stub 继续成立。
- **开关（全 `EUREKA_*`）**：`EUREKA_BASH_V2`（off 回退）、`EUREKA_BASH_CWD_DEFAULT`、`EUREKA_BASH_MAX_OUTPUT_BYTES`、`EUREKA_BASH_UTF8_ENV`、`EUREKA_BASH_ENCODING`、`EUREKA_CAPABILITY_MANIFEST`、`EUREKA_CAPABILITY_CACHE`。
- **tool spec**：`additionalProperties:false` 下追加可选属性；旧模型只传 `command` 不受影响。
- **prompt 装配缓存**：manifest/hint 变化须纳入指纹（`prompt_assembly.py:343-348` 已有机制，追加 key）。

---

## 11. 反模式（不要做）

1. **自动改写用户命令**（`ls`→`dir` 静默替换）：语义不等价 + 制造新静默层 → 只给 `suggested_*`。
2. **静默换 shell**：`auto` 只按平台默认；不得因命令"像 bash"就切 sh。
3. **吞 stderr / 吞中间失败**：合并流可，但不得为"干净输出"隐藏失败；单 `&` 必须照实报 `exit_code` 并诊断。
4. **把 `BLOCKED`/超时写成 `PASS`/空值**：超时=`bash_timeout`+partial 输出；不可判定要显式。
5. **让 `timeout_s` 延长时间墙**：只准缩短；延长走豁免（F34 治理）。
6. **用结构化工具冒充安全边界**：bash 全开下它只是便利层，不得宣称治理保护。
7. **在 manifest/hint 泄露 hostname/user/绝对路径/密钥**：只报 basename+版本。
8. **一次性 `read()` 无上限**：必须分块 + 溢出 drain。
9. **`run_in_background` 无生命周期/回收**：不做无句柄后台（§12-①）。
10. **改 `_spawn_bash_process` 签名**：会打断既有测试/调用；用新函数。

---

## 12. 未决问题 / 需人类裁决

1. **`run_in_background`**：需要 typed handle + 轮询/终止工具 + 与 `bash_cancelled`/JobObject/§4.16 资源护栏对齐。**不做无句柄后台**。→ 需裁决是否立项、如何纳管。
2. **`timeout_s` 延长**：当前只准缩短。是否允许经 `governance_submit(exemption)` grant 延长（沿用现有 `time_wall_grant`，`:1506-1564`）？→ 治理口径需确认，不由本设计擅开。
3. **新增 `exec`/`edit`/`fs` 工具名**：会进入 `ALLOWED_TOOL_NAMES` 与 agent `effective_tool_names`/registry `allowed_tools` 子集（`:4036-4125`）。是否改变某 agent 可调用面？→ 需核对/裁决（本设计默认**不扩**任何 agent 的写面）。
4. **是否关闭 bash 全开以让结构化工具成为安全边界**：F702 sv-baseline-v1 为冻结基线；关闭属不可逆治理变更 → **需人类裁决**。在此之前结构化工具**只算便利层**。
5. **默认 cwd 改为会话根**：是否接受该行为变更（P1）？建议接受（修 read/bash 根错位），但需公告 + 保留 `process` 回退。
6. **cmd `chcp 65001` 前缀**是否可接受（F11 成本 vs 编码正确）？或一律建议 python/PS？→ 取默认策略需确认。
7. **当前不可判定**：核进程实际启动 cwd 未在本次只读中定位（`_spawn_bash_process` 不传 cwd，继承父进程，但父进程启动目录由 launcher 决定）。→ 需 runtime 审计叶给出 launcher cwd 实测；本设计默认值不依赖该值（P0 保持 None）。

---

## 13. 本叶元纪律自检（G0 召回）

- 开题：任务=设计（非实现），单文件写面，无共享写面 → 保持叶，不转中层；已读 leaf 参考。
- 关键判断：结论落在"工具层吸收 vs 提示模型"边界——凡 shell 语义不可修者（F6/F7/F8）**如实标不可解决**，未把"提示"包装成"修复"。
- 交付前：所有设计点回链 `file:line`；未编造 API；治理变更（P3/§12）显式标"需人类裁决"；未削弱 public/ 与 write 矩阵。
