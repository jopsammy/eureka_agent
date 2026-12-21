---
timestamp: "2026-12-11 14:00:00"
issue_id: "模块i-20261211-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块0_核适配层/startup_ui/phases.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_provider_error_classification.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_model_retry.py"
  - "d:/eureka_agent/modules/模块0_核适配层/startup_ui/tests/test_phases.py"
affected_modules: ["模块i", "模块0"]
---

# provider 错误分类 + 显式反馈 + 429 重试（wave-9 攻坚叶）

> 强制召回：本节点已显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）与 `popper-sword-coding`（红先证 + 红归因锚 + 收口回归）。
> 前序调研：`.trae/documents/20261211_模块i_provider错误码与韧性覆盖调研.md`。

## 第一章 问题分析

### 1.1 问题现象（改前实测行为，file:line 证据）

- `_chat_plain`（`model_runner.py:790`）解析 `choices[0].message` 后直接返回，**不读** `finish_reason` / `base_resp` / `input_sensitive` / `output_sensitive`。
- `_chat_stream`（`model_runner.py:884`）从 SSE `data:` 帧只累积 `delta`，`[DONE]` 即视为完成，**不读** `finish_reason` / `base_resp` / 敏感标记。
- 后果（fail-open / 假闭合）：
  - MiniMax `HTTP 200 + base_resp.status_code!=0` 且有 `choices` ⇒ **静默成功**；缺 `choices` ⇒ 被压成 `model_bad_response`（语义丢失）。
  - `finish_reason=content_filter` / `input_sensitive=true` ⇒ 空文本或半截文本**当成功**。
  - `finish_reason∈{insufficient_system_resource, aborted}` ⇒ 半截答案**静默交付**。
  - `HTTP 429` ⇒ `model_http_429` 立即终态失败（`MODEL_RETRYABLE_CODES` 无 429），瞬态限流无有界退避。

### 1.2 影响范围

模型调用层（`model_runner.py`）+ 重试/终态映射（`execution.py`）+ 人类提示静态表（`startup_ui/phases.py`）。不改 `public/**`（`model_*` 命名空间由 `terminal_event.schema.json` 正则 `^(TX_[A-Z_]+|model_[a-z0-9_]+)$` 已授权；新码均匹配，无需契约变更）。

### 1.3 根因

provider 业务层错误（嵌体 `base_resp` / 敏感标记 / `finish_reason`）未被解析；可重试闭集只覆盖传输层瞬态，未含业务限流。

## 第二章 修复方案

### 2.1 统一错误码税则（与 Geass 契约一致，逐字）

| code | retryable | is_success | 触发 |
|---|---|---|---|
| `model_http_429` | true | false | HTTP 429；或 MiniMax `base_resp.status_code==1002` |
| `model_content_filtered` | false | false | `finish_reason==content_filter`；或 `input_sensitive/output_sensitive==true`；或 base_resp∈{1026,1027} |
| `model_generation_interrupted` | true | false | `finish_reason∈{insufficient_system_resource, aborted}` |
| `model_provider_error` | false | false | MiniMax `base_resp.status_code!=0` 其余（1004/1008/2013…） |

`finish_reason==length` **不判错**（正常截断）；`stop`/`tool_calls`/`None` 正常。

### 2.2 实现要点

- `ModelCallError` 增加可选 `error_details: dict`（附加字段透传至终态 `error_details`，不改 public schema）。
- `_chat_plain`：解析 `choices[0].finish_reason` + `data.base_resp` + 敏感标记；命中税则 raise（带 `error_details`：`provider` / `base_resp_status` / `finish_reason` / `message`）。`choices` 缺失且 `base_resp!=0` ⇒ `model_provider_error`（不再压成 `model_bad_response`）。
- `_chat_stream`：数据帧即时检测 `base_resp!=0` / 敏感标记 → 即时 classify raise；累积末帧 `finish_reason`，`[DONE]` 后按税则判定并 raise。保持 TTFT / 流间隔 / 中断 / 不完整语义不变。
- `execution.py`：`MODEL_RETRYABLE_CODES` 增 `model_http_429`、`model_generation_interrupted`（不加 `model_content_filtered` / `model_provider_error`）；`_fail_model` 合并 `exc.error_details`（含 `message`），`await_child_terminal` 已透出 `error_code+error_details`（`builtin_tools.py:3647-3686`），retryable 走透明重试。
- `startup_ui/phases.py`：`ERROR_HINTS` 补 4 码中文 hint；**不入** `DEGRADED_ERROR_CODES`（理由见 §2.3）。
- **密钥安全**：`error_details` 只含 provider 标签 / `base_resp` 业务码/文案 / `finish_reason` / 一句中文原因，绝不回显密钥或请求头。

### 2.3 替代方案与风险

- 是否入 `DEGRADED_ERROR_CODES`：`429`/`generation_interrupted` 属瞬态，重试成功则不呈现为终态；若以终态呈现说明重试已耗尽，不应被归为「降级但可继续启动」。`content_filtered`/`provider_error` 是明确失败。**故四码均不入 DEGRADED**。
- 风险：误判可重试性；已用确定性构造 `base_resp`/`finish_reason` 先红后绿覆盖（RED-1..4 + 反向）。

## 第三章 实现步骤

- [x] 1. `model_runner.py`：`ModelCallError.error_details` + provider 标签/税则分类 + `_chat_plain` 接线
- [x] 2. `model_runner.py`：`_chat_stream` 即时 + 末帧分类接线
- [x] 3. `execution.py`：`MODEL_RETRYABLE_CODES` + `_fail_model` 透传
- [x] 4. `startup_ui/phases.py`：`ERROR_HINTS` 补码
- [x] 5. 红先证测试 + 回归

## 第四章 预期效果与验证方式

- RED-1：`base_resp=1008` + choices 带 content ⇒ 改前静默成功，改后 `model_provider_error`（带 base_resp=1008）。
- RED-2：`finish_reason=content_filter` / `input_sensitive=true` ⇒ 改前成功，改后 `model_content_filtered`。
- RED-3：HTTP 429 ⇒ 改前立即 failed，改后重试（成功 / 耗尽 failed 带 429）。
- RED-4：`finish_reason=aborted` ⇒ 改前成功，改后 `model_generation_interrupted` 且可重试。
- 反向：`stop`/`length` 不 failed。
- 回归：`test_model_retry.py`、`test_model_stream_walls.py`、`test_a1_model.py`、`test_phases.py` 全绿（数字见终态）。
- 回滚：四码均 add-only；删除解析分支即恢复旧行为（不改 schema）。

## 第五章 最终结果

### 5.1 税则码 file:line 落点

| code | 分类落点 |
|---|---|
| `model_http_429` | `model_runner.py:856`（base_resp 1002）；HTTP 429 经既有 `model_http_{code}`（`model_runner.py:905` / `1182`）；可重试集 `execution.py:394` |
| `model_content_filtered` | `model_runner.py:859`（1026/1027）、`869`（敏感标记）、`872`（finish_reason=content_filter） |
| `model_generation_interrupted` | `model_runner.py:876`（finish_reason ∈ {insufficient_system_resource, aborted}）；可重试集 `execution.py:395` |
| `model_provider_error` | `model_runner.py:867`（base_resp!=0 其余；含 choices 缺失时不再压成 bad_response） |
| 分类统一入口 | `model_runner.py:845` `_classify_provider_failure`；`error_details` 构造 `model_runner.py:813` |
| plain 接线 | `model_runner.py:958`（`_chat_plain` 判定先于正常解析） |
| stream 即时 | `model_runner.py:1118`（数据帧 `base_resp`/敏感即时） |
| stream 末帧 | `model_runner.py:1223`（`[DONE]` 后 finish_reason 判定） |
| 终态透传 | `execution.py:4846`（`details.update(error_details)`）+ `execution.py:3073`（call site） |

### 5.2 红先证（popper-sword 消融手法，改前 RED 实测）

以「摘掉新增分类分支 / 恢复旧重试闭集」做变因对照（非常驻测试，脚本 `wave9_red_ablation.py`）：

```
RED-1  base_resp=1008 + choices content: ('SILENT_SUCCESS', 'MUST-NOT-BE-OK')
RED-2  finish_reason=content_filter:     ('SILENT_SUCCESS', '')
RED-4  finish_reason=aborted:            ('SILENT_SUCCESS', 'half answer')
RED-3  old retry set contains model_http_429          : False   → 旧行为 429 立即终态 failed
RED-3  new retry set contains model_http_429          : True    → 新行为有界退避重试
RED-4b old retry set contains generation_interrupted  : False
RED-4b new retry set contains generation_interrupted  : True
GUARD content_filtered retryable (must be False)      : False
GUARD provider_error  retryable (must be False)       : False
```

⇒ RED-1/2/4 改前均为**静默成功**（fail-open 实证）；RED-3 旧闭集无 429（立即失败）。
GREEN（改后）：`test_provider_error_classification.py` 20 用例全绿、`test_model_retry.py` 新增 n/o/p/q/r/s 全绿。

### 5.3 回归计数

| 套件 | 结果 |
|---|---|
| `test_provider_error_classification.py`（新增） | 20 passed |
| `test_model_retry.py` + `test_model_stream_walls.py` + 新增分类 | 53 passed |
| `test_a1_model.py` | 45 passed |
| `test_task_child_error_passthrough.py` / `test_failed_terminal_error_code.py` / `test_delta_stream_continuity.py` / `test_cancel.py` / `test_execution.py` | 41 passed |
| `startup_ui/tests/test_phases.py` | 5 passed |

### 5.4 人类 / 模型反馈落点

- **人类**：`startup_ui/phases.py:86-89` `ERROR_HINTS` 四码中文 hint；**均不入** `DEGRADED_ERROR_CODES`（瞬态码以终态呈现说明重试已耗尽；另两码明确失败；`phases.py:93-95` 注释登记理由）。
- **模型**：`_fail_model` 把 `exc.error_details`（含 `message` / `provider` / `base_resp_status` / `finish_reason`）并入终态 `session.terminal.data.error_details`；`await_child_terminal`（`builtin_tools.py:3647-3686`）已原样透出 `error_code+error_details` 到 task 工具返回 content。`429`/`generation_interrupted` 走 `_chat_with_retry` 透明重试（不打扰模型）。

### 5.5 pending-activation

`model_runner.py` / `execution.py` / `startup_ui/phases.py` 为运行期代码，**需重启核 / 桥生效**（本叶按指令不重启、不构建、不跑 live）。回滚 = 删除解析分支（add-only，无 schema 变更）。

### 5.6 三值状态

`已闭合`（代码 + 红先证 + 回归 + 文档齐备；运行时生效待重启属 pending-activation，非本叶缺口）。
