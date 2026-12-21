# pyi 追加件（附录，**组装件不是整文件**）

> 目标：`public/interface_stub/U0_kernel_adapter.pyi`（既有 **2.0.0**，311 行）。
> 动作：**仅在文件末尾追加**下列符号 + 头部 `# @version` 改为 **2.1.0**（并追加 2.1.0 变更注释块）。
> **零删除、零改写**既有符号（`Event` / `Session` / `KernelMessage` / `AgentConfig` / `SubagentSpec` / `AgentHandle` / 异常类 / 9 个既有函数）。

## 一、来源（唯一正本）

- 类型与函数全文：`test_reports/f701a/tx/contract/pyi_diff_proposal.md` **§一（新增类型）+ §二（新增函数）**。
- **覆盖规则**：`§五（V2=A 后定稿补充）` **优先**于 §一/§二；当前差异**三处**（原写「仅两处」为漏列，F-11 已更正）：
  1. `TerminationCascade.on_missing` = `Literal["fail_closed"]`（**不含** `best_effort`；D2 关闭；见 §五）。
  2. `SessionTerminalEvent.causation_id` / `correlation_id` = `Required[Optional[str]]`（E-9）。
  3. `fetch_terminal` 返回类型 = `Optional[TerminalView]`（**覆盖 §二 的 `Optional[dict]`**；§五）。
- **另须补 4 个 §五 独有类型**：`ScopeTarget` / `ScopeSummary` / `CascadeSummary` / `TerminalView`（**§一/§二 未定义**，只在 §五；缺此四类会致引用未定义）。
- 若 §一 与 §五 仍冲突，**以 §五 为准**并在落盘记录中注明。

## 二、必须新增的符号（清单）

类型：`TerminationScope`、`TerminationCascade`、`TerminationRequest`、`TerminationResult`、`TerminalRef`、
`ScopeTarget`、`ScopeSummary`、`CascadeSummary`、`TerminalView`、`SessionStateView`、`SessionTerminalEvent`、`TerminationError`。

函数（追加在 `interrupt_session` 之后）：
`request_termination` / `fetch_session_state` / `fetch_terminal` / `replay_session_events`。

`interrupt_session`：**签名不变**，仅 docstring 补一句"受理 ≠ 终止"（计入同一 MINOR 批次）。

## 三、头部修改（唯一非追加改动）

```diff
-# @version 2.0.0
+# @version 2.1.0
```

并在头部注释末尾追加（示例）：

```text
# 2.1.0 变更（s0601，F701-a TX 终止事务契约族 1.0.0）：
# - 新增终止事务类型与 4 个函数（request_termination / fetch_session_state / fetch_terminal /
#   replay_session_events）与 TerminationError；既有符号签名不变。
# - on_missing 仅 fail_closed（D2）；causation_id/correlation_id 键必须存在、值可为 null（E-9）。
```

## 四、落盘后断言

- `^# @version` 行 = `2.1.0` 且**仅出现一次**（`(Select-String -Pattern '^# @version' | Measure-Object).Count` = 1）；
- `^async def (request_termination|fetch_session_state|fetch_terminal|replay_session_events)\(` 计数 = 4（**顶格锚定**，F-9；不用裸 `def ...`）；
- `class (ScopeTarget|ScopeSummary|CascadeSummary|TerminalView)\b` 计数 = 4（§五 独有类型，F-11）；
- `interrupt_session` 的 docstring 补句已就位且**签名未变**（§三）；
- 既有 9 个函数与 `class AgentHandle` 等**逐字未变**（与 `pre_landing_bytes/U0_kernel_adapter.2.0.0.pyi` 做 `diff`，应只有新增行 + 头部一行 + `interrupt_session` docstring 行）。
