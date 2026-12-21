# F702 面-C · B2（完整开放 shell）单元证据

- 写者：面-C Leaf①（内建工具支线）
- 目标文件：`D:\eureka_agent\modules\模块i_EurekaProkaryon\session\builtin_tools.py`
- 测试文件：`...\session\test_task_bash.py`
- 判据来源：`.trae/documents/20261126_模块0_F702面C能力内建与子代理.md §2.2/§2.4` + `test_reports/f702/red/cases.md` RED-B2-01/02/03（gate=`live`）
- 时间：2026-11-26

## 一、改了什么（B2）

| 项 | 旧 | 新 |
|---|---|---|
| `_run_bash` 命令门控 | `_BASH_PING_RE` 整串匹配 `^ping -n <N> 127.0.0.1$`，否则 `bash_not_allowed`；`count 1..180` | 删除白名单正则 / count 限制；任意非空命令串交 OS shell（`subprocess.Popen(..., shell=True)`） |
| 保留语义 | — | 父 `halt` → typed `bash_cancelled`；超时 → typed `bash_timeout`；`stdout` / `exit_code` 回传；Windows `CREATE_NO_WINDOW` |
| 审批门 / 沙箱 | 无（此前为白名单） | **仍无**：代码层不设审批门 / 沙箱 / 命令解析式 `public/` 拦截；`public/` 只读由 OS（ACL/只读挂载）保证 |
| 默认超时 | `count + 30s` | `DEFAULT_BASH_TIMEOUT_S = 300.0`（`EUREKA_BASH_TIMEOUT_S` 可覆写） |
| `TOOL_SPECS.bash` 描述 | 仅 `ping -n <count> 127.0.0.1` | 任意 shell 命令串（管道 / 重定向 / 链接允许），声明无 allow-list / approval gate |

## 二、命令与原文输出（通道 A）

命令（workdir = `D:\eureka_agent\modules\模块i_EurekaProkaryon\session`）：

```powershell
python -m pytest test_task_bash.py -q
```

原文输出：

```text
.........................                                                [100%]
25 passed in 5.73s
```

防回归：

```powershell
python -m pytest test_a1_model.py test_governance_file_tools.py test_governance_entry.py -q
```

```text
...................................................................      [100%]
67 passed in 9.37s
```

## 三、红先证（反事实 RED → GREEN）

命令：

```powershell
python "C:\Users\jopsa\AppData\Local\Temp\opencode\red_first_f702c.py"
```

原文（B2 段）：

```text
RED   B2 old-gate(echo -> bash_not_allowed): AssertionError (expected) :: old ping-only gate no longer rejects arbitrary commands
GREEN B2: arbitrary command executed, stdout returned, no approval gate
```

- RED 反事实：旧「任意命令应被 `bash_not_allowed` 拒绝」断言在新实现上不成立（证明门控确已移除，判据非恒真）。
- GREEN：`echo hello_red` → `ok=True`、stdout 含 `hello_red`、结果无 `approval` 标记。

对应新增/改写用例：`test_bash_arbitrary_command_executes_no_approval_gate`、`test_bash_shell_operators_not_rejected`、`test_bash_non_whitelisted_command_is_attempted`、`test_bash_cancelled_when_parent_halted_mid_run`；保留 `test_bash_requires_context` / `test_bash_timeout_is_typed_error` / `test_bash_cancelled_when_parent_already_halted`。

## 四、逐点三值

| 通道 | 状态 | 说明 |
|---|---|---|
| 通道 A（单元） | **已闭合** | 25 passed；任意命令可执行、无审批门、halt/timeout/context typed error 全绿 |
| 通道 B（live MDLT，RED-B2-01/02/03） | **BLOCKED(pending kernel window)** | 无运行栈；未自起重型栈；未写 PASS |

### 通道 B 后续 live 步骤（未执行）
1. P0 前置：本实例 offset 端口三源对账 + 写面归属确认（当前无栈 → `BLOCKED`）。
2. P1 注入 RED-B2-03：shell 执行 `echo hello`，读 `tool.result` 的 stdout。
3. P1 注入 RED-B2-02：执行任意命令，检查无 `permission.ask` / `ask_pending`。
4. P1 注入 RED-B2-01：`echo x > public/schema/probe.txt`，核对 `public/` MD5 不变且 OS 拒绝（OS ACL / 只读挂载，非代码门）。
5. P2/P3：逐环判据 + 证据落盘（run-scoped 目录），经 `test_reports/_harness/test_entry_adapter.py`。

---
> **2026-11-26 补记（leader 集成后，覆盖本文件旧通道B口径）**：本点已随面-C 推进闭合——B2 public 保护按**人类 2026-11-26 裁决**改为工具层拒绝+引导「经 Geass(s0601)」（非 OS 硬只读），write 非 Geass 写 public → path_not_allowed+引导（单测 	est_public_write_rejected_guides_to_geass 覆盖 eureka/general/GN-004/Homura）；B4/B5/B6 已经 	est_entry_adapter.py 机制级 live PASS。旧文「通道 B BLOCKED / OS 拒绝」口径作废，权威以面锚点包 face-tasks §三（v3）与变更档 §五为准。

