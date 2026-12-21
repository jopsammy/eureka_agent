# F702 面-C · B5 · live 机制探针（RED-B5-01 深度契约）

- 写者：面-C 叶「B4/B5/B6 live 机制探针」
- 目标（只读）：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`（`_env_max_depth_override` / `_contract_max_depth` / `_effective_max_depth`；`_run_task` 深度门）
- 方法：**进程内真实 `ExecutionService` + 真实 `builtin_tools.dispatch_tool`**，`fake runner = HangingRunner`；**不涉 Electron / 真核 / 真模型**。脚手架对齐已验收 B3。
- 时间：2026-11-26
- 唯一入口：**经 `test_reports/_harness/test_entry_adapter.py`**；探针自带代码级 watchdog。

## 一、结论（四值）

| 点 | RED id | verdict | 关键实测 |
|---|---|---|---|
| B5 | RED-B5-01 | **PASS** | 设 `EUREKA_TASK_MAX_DEPTH=1`：`_effective_max_depth()==1`（env 覆盖生效）。父 `task_depth=1`→child depth=2>1 → **fail-loud** `error_code=task_depth_exceeded`、**未创建 child**；父 `task_depth=0`→child depth=1≤1 → 放行（`arm=async`，child 元数据 `task_depth=1`）。`env_beats_contract=true`、`depth_parse_matches_contract=true`。 |

adapter 终态：`status=PASS case_verdict=PASS verdict_conflict=false exit=0 wall≈0.52s orphans=0 wall_violation=false`。

## 二、复算命令（原文）

正式（经 adapter，唯一入口）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\miniconda3\python.exe `
  --script-arg D:\eureka_agent\test_reports\f702\b\b5\live-20261126T050951Z\probe.py `
  --script-arg b5 --case-id b5 `
  --evidence-dir D:\eureka_agent\test_reports\f702\b\b5\live-20261126T050951Z\evidence `
  --json-out D:\eureka_agent\test_reports\f702\b\b5\live-20261126T050951Z\summary.json `
  --case-timeout-s 90 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --mdlt-gate off
```

直跑冒烟（不构成正式证据）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\f702\b\b5\live-20261126T050951Z\probe.py b5
```

## 三、证据文件

- `probe.py`（argv=b5）、`b5_metrics.json`、`result.json`、`summary.json`、`evidence/b5/`（adapter run-scoped）

## 四、判据口径与说明

- **判据**：超限 fail-loud（`task_depth_exceeded`，不静默、不建 child）、边界内放行、`depth` 解析=契约（env 覆盖生效）。
- **env 覆盖生效的证明**：真实 `public/config_template/subagent_limits.schema.json` 的默认 `maxDepth=0`（=不设上限）。若 `EUREKA_TASK_MAX_DEPTH=1` 未生效，`max_depth` 将回退为「无上限」，则 depth=2 **会被放行**。实测被拒（`task_depth_exceeded`、未建 child）⇒ env 覆盖**确实生效**。
- `_env_max_depth_override()` 读 `os.environ` → 1（env 数字优先级最高），与 `_effective_max_depth()` 实测一致。

## 五、发现（面-C 缺陷 / 潜在风险）

**B5 契约分支读路径与真实 schema 不一致（latent，当前行为无影响）**：

- 产品 `_contract_max_depth()` 读取**顶层** `data.get("defaults")`；但真实 `subagent_limits.schema.json` 的 `defaults` **不在顶层**，而在 `properties.defaults`（其默认值又在 `properties.defaults.properties.maxDepth.{default|const}`）。实测：`contract_top_level_defaults_raw=null`（产品读到的）、`contract_real_default_nested=0`（真实嵌套默认）、`contract_read_path_mismatch=true`。
- **当前影响 = 无**：真实默认 `maxDepth=0`（=不设上限），而产品因读不到也判为「无上限」（`_contract_max_depth()`→None）；两者都等价「unlimited」，故 RED-B5-01 放行/超限判据仍成立（由 env 驱动）。
- **潜在风险**：若未来把真实 schema 的 `defaults.maxDepth` 改为非 0（意图收紧默认深度），产品侧**会静默忽略**（仍读顶层不存在键 → 无上限），即「契约收紧不生效」。建议面-C owner 评估：把 `_contract_max_depth()` 改为读 `properties.defaults.properties.maxDepth.default`（或 `const`），或新增回归用例钉真实 schema 路径。**本叶仅记录，不改产品源码 / 契约。**
- 注：`test_task_bash.py` 的 `_write_limits_schema` 用**合成顶层** `{"defaults":{"maxDepth":N}}` 注入，恰好绕过了该路径差异，故通道 A 未暴露此点。

## 六、范围边界

- 本探针验证 env 数字覆盖与 fail-loud/边界放行；`env=0=无上限` 的语义由既有单元用例覆盖（`test_task_env_zero_depth_means_unlimited`），未在此重复。
- 未改任何产品源码 / 契约。
