# f34 G-5 · 实现叶证据（2026-11-05）

> 范围：guard 从 `public/config_template/subagent_limits.schema.json` 的
> `timeouts.graceMs`（默认 30000）/ `timeouts.confirmMs`（默认 5000）读取配置。
> 边界：未写 public/cherry/opencode/current-note/S5；未重启共享核/桥；未启 dev；未 git。
> 三值状态：**f34 G-5 = 未闭合**（实现/定向回归全绿；待独立核验与合流）。

## 一、修改文件

| 文件 | 动作 | 关键位置 |
|---|---|---|
| `modules/模块0_核适配层/f34_hang_guard.py` | 修改 | L95 `SUBAGENT_LIMITS_REL`；L186 `subagent_limits_path`；L200 `_contract_timeout_default`；L229 `load_subagent_timeout_defaults`；L272 Config 新增 `subagent_limits_path`；L2470 `--subagent-limits`；L2504 `_resolve_timeout_ms`；L2512 `config_from_args` |
| `modules/模块0_核适配层/f34_hang_guard_standalone.py` | 修改 | L63-68 转发契约路径/仅显式时转发 grace/confirm；L308-313 默认 None；L361 传入 `subagent_limits` |
| `modules/模块0_核适配层/test_f34_subagent_limits_timeouts.py` | 新增 | 默认/自定义/defaults 回退/缺失同内置/fail-loud/CLI 覆盖/窗口语义不变/红先证 |

## 二、语义保持

- 仅新增 `graceMs` / `confirmMs` 的契约来源；`window_ms`、`tick_ms`、根策略、活动白名单、终止确认窗使用点均未改。
- `graceMs` 仍用于终止目标 T 后父 P 的一次性过渡窗；`confirmMs` 仍用于确认轮询 deadline。
- CLI 显式 `--grace-ms/--confirm-ms` 仍优先（且非法值 fail-loud）。
- 契约缺失/不可解析/非法值 → `HangGuardError`（禁止静默截断/兜底）；字段缺失 → 契约 `defaults` 段 → 内置默认（= 契约默认）。

## 三、红先证

1. **实现前（观察红）**：`red_g5_impl.txt` —— `load_subagent_timeout_defaults` 不存在、`--subagent-limits` 未识别，11 failed。
2. **套内反事实红**：`red_first_counterfactual.txt` —— `F34_G5_RED=1` 下故意断言“非法 graceMs=-1 被静默替换为 30000”，实际抛 `HangGuardError` → 期望失败（证明 fail-loud 有区分力）。
3. 正常跑同一用例：`12 passed, 1 skipped`。

## 四、绿测结果

| 命令 | 结果 |
|---|---|
| `pytest modules/模块0_核适配层/test_f34_subagent_limits_timeouts.py -q` | **12 passed, 1 skipped** |
| `pytest modules/模块0_核适配层/test_f34_hang_guard_logic.py -q` | **29 passed** |
| `pytest modules/模块0_核适配层/test_f34_hang_guard_integration.py -q` | **8 passed** |
| `pytest modules/模块0_核适配层/test_f34_eureka_guard.py -q` | **34 passed** |
| `python -m py_compile f34_hang_guard.py f34_hang_guard_standalone.py f34_eureka_guard.py` | exit 0 |

## 五、未完成

- 未跑独立核验/GN-004、未合流；未重启共享核/桥；未启 dev。
- 因此本叶只登记为“实现与定向回归完成”，**f34 G-5 状态 = 未闭合**。
