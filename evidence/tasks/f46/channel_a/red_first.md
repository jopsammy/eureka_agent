# f46 · P5b 集成测试 · 红先证（两跑制）

> 叶：P5b（general）。写面：`test_reports/f46/**`。对象：`session/test_execution_system_hint.py`（P5b 新建）。

## 一、判据

FC7 核心判据 = 「on 模式下 eureka 会话捕获的首条 system 含环境提示」。
必须以**反事实**证明该断言**能红**（非恒真），再以正向跑证明能绿。

## 二、RED（反事实：detection 强制 unknown → 提示不注入）

- 机制：`system_env_hint.get_system_hint` 在 os/lang 两者 unknown 时 `build_hint_text → None`（INTERFACE_FREEZE §二 冻结），不注入。用 env override 驱动，**不改产品代码**。
- 命令（child 继承 env，server 侧 override 生效）：

```powershell
$env:EUREKA_SYSTEM_HINT_OS='unknown'; $env:EUREKA_SYSTEM_HINT_CHINESE='unknown'
python test_reports\_harness\test_entry_adapter.py `
  --script D:\miniconda3\python.exe `
  --script-arg -m --script-arg pytest `
  --script-arg modules/模块i_EurekaProkaryon/session/test_execution_system_hint.py `
  --script-arg -q --script-arg -k --script-arg test_eureka_system_hint_on_injected_not_projected `
  --cwd D:\eureka_agent `
  --evidence-dir test_reports/f46/channel_a/red_first `
  --case-timeout-s 60 --whole-timeout-s 120
Remove-Item Env:EUREKA_SYSTEM_HINT_OS,Env:EUREKA_SYSTEM_HINT_CHINESE
```

- 结果：`1 failed`，`adapter_status=FAIL`，`exit_code=1`。
- 失败点（证据 `red_first/01_python.exe/stdout.log`）：

```
>       assert _contains_hint(content), f"on 模式 system 未含环境提示: ..."
E       AssertionError: on 模式 system 未含环境提示: 'Instructions from: ...rules-0.md...'
E       assert False
```

⇒ 断言在提示缺失时确实失败（能红）。

## 三、GREEN（正向）

- 命令：见 `integration_execution.json` 对应 adapter run（run_id `20261203T080529Z_38420`）。
- 结果：`3 passed in 0.59s`，`adapter_status=PASS`，`exit_code=0`。

## 四、复算

1. 清 `prompt_assembly._CACHE` 由测试内 autouse fixture 保证。
2. RED 复跑：放入上面 env override 后执行同命令、仅选 ON 用例。
3. GREEN 复跑：不设 override，跑全文件（3 用例）。
4. 两跑同时成立 ⇒ 判据非恒真。
