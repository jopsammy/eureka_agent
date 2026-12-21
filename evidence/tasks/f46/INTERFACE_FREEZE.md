# f46-system-env-hint · A0 接口冻结（INTERFACE FREEZE）

> **owner**：f46 lead（中层子代理）。**性质**：B1/B2 并行前的冻结基线；不改产品代码。
> **权威**：`.eureka/.anchors/specs/f46-system-env-hint/{spec,topology,tasks,checklist}.md`（固定副本 v1）。
> **写面**：本文件只落 `test_reports/f46/**`。
> **召回**：本节点已显式加载并召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch），按中层执行；继续向下传递召回块。

## 一、冻结的模块与签名（`session/system_env_hint.py`，新）

```python
@dataclass(frozen=True)
class SystemEnvHint:
    os_family: str            # "windows" | "mac" | "linux" | "unknown"
    is_chinese: bool | None   # True=中文, False=非中文, None=unknown
    source: dict              # 诊断：检测来源（{os: "...", lang: "..."}）

def _detect_uncached() -> SystemEnvHint            # 实际检测（测试矩阵直调）
def detect_system_env() -> SystemEnvHint           # 缓存包装（同一进程只探测一次，FC13）
def build_hint_text(hint: SystemEnvHint) -> str | None
def resolve_enabled(config) -> bool                # env off > config field；默认 True
def resolve_scope(config) -> str                   # "eureka+subagents"(默认) | "all" | "eureka"
def get_system_hint(config, agent: str = "") -> str | None
def log_startup_hint(logger, config) -> None
```

- `detect_system_env` 用 `functools.lru_cache(maxsize=1)` 或等价模块级缓存；测试可 `detect_system_env.cache_clear()`。
- 检测只读；**不**每请求 subprocess / 网络。Windows=ctypes；mac=`AppleLocale`(env/locale，必要时**启动时最多一次** `defaults read -g AppleLocale`，2s 超时、失败→unknown、无窗旗标)；Linux=env/locale。失败→unknown。
- `source` 只放来源标签，**不含** hostname/username/path/版本/密钥。

## 二、提示模板（逐字冻结）

| 情形 | 输出 |
|---|---|
| OS 已知 + 语言已知 | `本系统属于 {os} 系统，是{中文\|非中文}系统。` |
| OS 已知 + 语言 unknown | `本系统属于 {os} 系统。` |
| OS unknown + 语言已知 | `本系统是{中文\|非中文}系统。` |
| 两者 unknown | `None`（**不注入**） |

- `{os}` ∈ `windows|mac|linux`（小写）；`{中文|非中文}` = `中文`（is_chinese=True）或 `非中文`（is_chinese=False）。
- 逐字示例：`本系统属于 windows 系统，是中文系统。` / `本系统属于 mac 系统。` / `本系统是中文系统。`
- 无多余标点/空白；不加前缀冒号。

## 三、作用域（scope）语义（V1 已裁）

- `eureka+subagents`（**默认**）：`agent != ""` 且 **不属于治理三族** `{Geass, Homura, GN-004}` → 注入（含 eureka/general/自定义/未知非治理）。
- `all`：`agent != ""` → 注入（含治理三族）。
- `eureka`：仅 `agent == "eureka"` 注入。
- 空 agent `""` **一律不注入**。
- 非法 scope → 回退 `eureka+subagents`。

## 四、配置字段与 env（`session/config.py`，P2 单写）

`ExecConfig` 追加（默认值冻结）：

| 字段 | 类型 | 默认 | env | 合法值 | 非法回退 |
|---|---|---|---|---|---|
| `system_hint_enabled` | bool | `True` | `EUREKA_SYSTEM_HINT` | on/off/true/false/1/0/yes/no | 默认 `True` |
| `system_hint_scope` | str | `"eureka+subagents"` | `EUREKA_SYSTEM_HINT_SCOPE` | `eureka+subagents`/`all`/`eureka` | 默认值 |
| `system_hint_os` | str | `""` | `EUREKA_SYSTEM_HINT_OS` | `windows`/`mac`/`linux`/`unknown` | `""`（自动检测） |
| `system_hint_chinese` | str | `""` | `EUREKA_SYSTEM_HINT_CHINESE` | `true`/`false`/`unknown` | `""`（自动检测） |
| `system_hint_text` | str | `""` | `EUREKA_SYSTEM_HINT_TEXT` | 任意非空=逐字覆盖 | `""`（模板） |

- **env 读取位置 = `build_system_text` 装配期运行时读 `os.environ`（env off > config field）**：`resolve_enabled` 优先读 `os.environ["EUREKA_SYSTEM_HINT"]`，识别则用之，否则用 `config.system_hint_enabled`。其余 override 同样 env 优先。
- 布尔解析必须区分「非法→回退默认」与「off→False」（不得用“不在 true 集即 False”的宽松解析把非法值当 False）。

## 五、装配（`session/prompt_assembly.py`，P3 单写）

- 新增内部 `_system_hint_text(config, agent) -> str | None`（异常降级 None，不使主路径抛错）。
- `_build_system_text_uncached` 在 **step 5 自定义末尾之后**追加 **step 6 环境提示（最后一个 block，恰好一次）**：`_append_unique(parts, hint, strip=True)`。
- 保持 f45 顺序：治理前缀 → instructions/rules → 档位段 → skill 索引 → 自定义 agent prompt → **环境提示（新）**。
- `_fingerprint` 追加：`("system_hint_enabled", resolve_enabled(config))`、`("system_hint_scope", resolve_scope(config))`、`("system_hint_text", _system_hint_text(config, agent))`（含 text 才能让 override 变化使缓存失效，FC5）。
- 不改 `execution.py`；system 不写 durable、不进 `/message`。

## 六、启动日志（`session/server.py`，P4 单写）

- `main()` 在 `config = ExecConfig.from_env(...)` 与 `kernel_log = setup_kernel_logging(...)` 之后、`build_runtime(...)` 之前调用一次：
  ```python
  try:
      log_startup_hint(kernel_log, config)
  except Exception:
      pass
  ```
- 日志格式（一行，`eureka.kernel` logger）：`system_hint: enabled=%s os=%s chinese=%s text=%r`
- 不改启动顺序/端口/资源门；不每请求刷日志；不打敏感信息。

## 七、测试基线（`session/conftest.py`，P5a 单写）

- P5a 在 `session/conftest.py` 新增 **autouse** fixture，基线设 `EUREKA_SYSTEM_HINT=off`（`monkeypatch.setenv`），保护 f45 既有精确 prompt 断言。
- 新测试需 on：在用例内 `monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")`（fixture 之后生效）。
- P3 回归可用 `$env:EUREKA_SYSTEM_HINT='off'` env var 直跑，不依赖 conftest。

## 八、写面白名单（执行态，逐文件）

- 新建：`session/system_env_hint.py`、`session/test_system_env_hint.py`、`session/test_prompt_assembly_system_hint.py`、`session/test_execution_system_hint.py`、`session/test_server_system_hint.py`
- 修改：`session/config.py`、`session/prompt_assembly.py`、`session/server.py`、`session/conftest.py`
- 证据：`test_reports/f46/**`、`.eureka/specs/f46-system-env-hint/**`（草案回填）、`.trae/documents/20261203_模块0_系统环境提示.md`
- **禁止**：`public/**`、`.eureka/.anchors/**`、`.eureka/rules|skills|agents`、`opencode/**`、`cherry-studio-v1.9/**`、其他支线、`current-note.md`。

## 九、基线快照（写面审计用）

- 本仓无已提交 git 基线（`git status` 全为 untracked），故以 **文件 hash 快照** 为审计基线：`test_reports/f46/baseline_hashes.json`（A0 生成）。
- P6-post 交付前：对比仅白名单文件被新增/修改；`public/**`、固定锚点、治理人设、`opencode/**`、cherry 零改动。

## 十、叶子分工与依赖

- **B1（并行）**：P1 只写 `system_env_hint.py`；P2 只写 `config.py`。
- **B2（并行，依赖 B1 真实产物）**：P3 只写 `prompt_assembly.py`；P4 只写 `server.py`。
- **P5**：P5a(`test_*` + `conftest.py`) → P5b(execution 集成) → P5c(capture) → P5d(Windows live) → P5e(独立复核)。
- 每叶证伪/红先证：先证明能红，再证明能绿。
