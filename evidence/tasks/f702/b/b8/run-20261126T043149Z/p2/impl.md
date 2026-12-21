# B8 / G19 · 实现（V5=A 默认给工具）

> run = `20261126T043149Z`。写者 = 面-B ⑥执行引擎 **T-exec + T-toolintent**（`session/execution.py` + `session/tool_intent.py`）。
> 判定 owner ≠ 实现者 → **待独立复核**。

## 一、「明显不需要」的最终定义（窄 · 确定性 · 可辩护）

**定义**：仅当**本轮用户文本为空 / 纯空白**时，判定「明显不需要工具」（`is_obviously_no_tool`）。
其余**一律提供工具**（`default`）。

**理由**：
1. **窄**：只排除「没有任何可作用内容」的空文本——此时工具确实无从施展；不做语义猜测。
   `What is 2+2?` / `帮我读一下这个文件` 等虽可能简单，但**仍有对象、仍可能用工具**，不属此类。
2. **确定性**：`not isinstance(text,str) or not text.strip()`，同一输入永远同一输出（无 LLM / 无启发式）。
3. **可辩护**：不靠词表放行，直接对齐 V5=A 裁决「默认给工具，除非明显不需要」；不自行扩词表当裁决门。

**运维开关**：`EUREKA_TOOL_POLICY`
- 缺省 / `default` / 任意非 `legacy` 值 ⇒ `default`（默认给工具）。
- `legacy` ⇒ 逐字回退旧硬门：`tools = TOOL_SPECS if has_tool_intent(text) else None`（对照 / 事故回退）。
- 解析：`tool_intent.resolve_tool_policy()`（每轮读 env，支持运行期切换）。

## 二、改动（行号 + diff 摘要）

### `session/tool_intent.py`（sha256 `abb873af…` → `c3546e91…`）
- 模块 docstring 升为「工具意图判定 + 工具提供策略（V5=A）」：澄清 `has_tool_intent` **仅观测/提示**，不作裁决门。
- 新增 `import os`（L15）。
- `has_tool_intent` 文档加注「观测/提示用，V5=A 起不作裁决门」（函数体不变）。
- 新增（L94–129）：
  - `TOOL_POLICY_ENV="EUREKA_TOOL_POLICY"`、`POLICY_DEFAULT="default"`、`POLICY_LEGACY="legacy"`；
  - `resolve_tool_policy(environ=None) -> str`（legacy 精确匹配，其余 → default）；
  - `is_obviously_no_tool(text) -> bool`（空/纯空白）；
  - `should_provide_tools(text, *, policy=None, environ=None) -> bool`（default: `not is_obviously_no_tool`；legacy: `has_tool_intent`）。

### `session/execution.py`（sha256 `5cd25bdf…` → `d77c8f3d…`）
- L29：`from tool_intent import has_tool_intent` → `..., should_provide_tools`。
- L1308–1314（原 L1309–1311 硬门）：
  ```python
  user_text = self._turn_user_text(sess, message_id)
  # V5=A：默认给工具，除非明显不需要；tool_intent 仅观测，不作放行门；legacy 逐字回退。
  tool_intent = has_tool_intent(user_text)
  tools = TOOL_SPECS if should_provide_tools(user_text) else None
  ```
- `message.assistant.data.tool_intent`（L1638）**保留**（= `has_tool_intent` 结果，诊断能力不丢）。
  **未**改 `_model_chat`/`delta_sink` 写路、`_append_assistant` 双形分支、B1 安全阀、B3 release、B9 淘汰。

### 测试适配（T-toolintent / E2 文件，最小改）
- `session/test_tool_intent.py`：新增 policy 单测（`resolve_tool_policy` / `is_obviously_no_tool` / `should_provide_tools` default+legacy），**不改**既有 `has_tool_intent` 用法。
- `session/test_a1_model.py`：
  - 原 `test_pure_text_prompt_requests_without_tools` → `test_legacy_pure_text_prompt_requests_without_tools`（显式 `EUREKA_TOOL_POLICY=legacy`，校验 legacy 逐字旧行为）；
  - 新增 `test_default_policy_offers_tools_for_pure_text`（default：纯文本也带 tools，`tool_intent` 仍 False）；
  - `multi_task` 4 例（3/6/8 并行 task、append fail-closed）加 `monkeypatch.setenv("EUREKA_TOOL_POLICY","legacy")`：其子会话 prompt="reply ok"（无词表意图）在 default 下会拿到工具，与多轮 fake provider 作用产生递归——这些用例专测「N 个 task 调用录制」，故显式走 legacy（父 prompt 含 task/tool 词表→仍给工具，子 prompt 无意图→不给）。**产品代码未因测试而改**。

## 三、回退开关

| 开关 | 值 | 行为 |
|---|---|---|
| `EUREKA_TOOL_POLICY` | `legacy` | 逐字旧硬门（无词表意图 ⇒ `tools=None`） |
| `EUREKA_TOOL_POLICY` | 缺省 / `default` | V5=A 默认给工具（仅空/纯空白不给） |
| 代码级回退 | — | 场景回退点 = `face-topology §六 B8`「维持硬门（仅异常）」 |

## 四、写面与未改确认

- **B8 只改**：`session/execution.py`、`session/tool_intent.py`（写面）+ `session/test_a1_model.py`、`session/test_tool_intent.py`（测试）。
- **保持同字节**（快照 pre/post 相同）：`session/builtin_tools.py`、`session/router.py`、`session/model_runner.py`、`session/config.py`、`modules/模块0_核适配层/u0_kernel_adapter.py`、`public/**`（92 文件 sha256 全同）。
- **外部并发改动（非 B8）**：`session/http_api.py`（mtime 12:42:22）、`u0_http_bridge.py`（mtime 12:33:35）在本叶窗口内被**其它并行叶**修改（A4/C4b 等面-B 兄弟支线）；B8 未编辑二者。证据 = mtime + 本叶编辑面仅上列 4 文件。
