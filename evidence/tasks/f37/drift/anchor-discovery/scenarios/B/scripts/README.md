# 场景 B · 脚本骨架说明（大纲，不执行）

> 本目录是 **场景发散 B（长尾 / 运营）** 的脚本**大纲**，不是可执行测试套件。
> 未加 `--implemented` 时，所有脚本只输出 `BLOCKED(skeleton_only)`，**不触碰产品代码、不写证据、不 spawn 子进程、不弹窗**。
> 正式执行必须经 `test_reports/_harness/test_entry_adapter.py`；本目录脚本不得直跑产出闭合证据。

## 【强制召回块 · 逐字保留并向下传递】

> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

## 文件映射

| 文件 | 覆盖案 | 说明 |
|---|---|---|
| `_skel_common.py` | — | 通用守卫、时间墙、证据契约、红先证占位 |
| `b_manual_import_purify.py` | B-OPS-01..07 | 人工锚点 / 迁移导入 / 净化 |
| `b_homura_pending.py` | B-HOM-01..03 | Homura 降级 / pending |
| `b_multiwriter_cluster.py` | B-MW-01..03、B-CLU-01..02 | 多写者 / 多实例 / 集群 |
| `b_scale_reconcile.py` | B-SCL-01..03、B-REC-01..03 | 规模 / 对账预算 / 资源 |
| `b_coldstart_retention.py` | B-COL-01..04、B-RET-01..03 | 冷启动 / not_ready / retention |
| `b_ui_session_injection.py` | B-UI-01..05 | MDLT / 会话 / 注入载体 |
| `b_env_observability_gov.py` | B-ENV-01..05、B-OBS-01、B-GOV-01 | 环境边界 / 可观测 / 契约 |

## 使用方式（仅实现后）

```powershell
# 只列登记表（安全，不执行）
python test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_manual_import_purify.py --list

# 只打印前置/断言计划（安全，不执行）
python ...\b_manual_import_purify.py --case B-OPS-03 --dry-run

# 实现完成后，经 F40 唯一入口执行（示例）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_manual_import_purify.py `
  --script-arg --case --script-arg B-OPS-03 --script-arg --implemented `
  --case-timeout-s 120 --whole-timeout-s 300
```

> 命名约定：`SCENARIOS.md` 中提到的 `run_<case>` 是**实现后的约定名**；当前骨架统一用 `RUNNERS` 字典映射到 `_stub`，实现时把对应项替换为 `run_<case>` 即可。

## 实现时必须补齐

1. **前置**：实例归属/端口/资源/数据 fixture；MDLT 类还须 `AGENTS.md §4.13 v2` 的 8 项前置门。
2. **时间墙**：脚本内 `TimeWall`（第二层）+ F40 适配器（第一层）；每步 deadline；stall 判定；`finally` 清理。
3. **红先证**：每判据 RED（期望 `AssertionError`）+ GREEN；记录 `red_ok/green_ok/non_tautological`。
4. **器械自检**：观测动作确实发生（DOM 命中、核侧可检索、PID/端口 owner 一致、reload `timeOrigin` 变化）。
5. **证据九件套**：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。
6. **六值**：`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT`；超时不得写空/False。
7. **重活**：1e6 / >30s 磁盘重活先取 `test_reports/_harness/heavy_case_lock.py`；全机串行。
8. **不写面**：`public/**`、`.anchors/**`、`.eureka/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md` 一律不写。

> 本目录未执行任何测试；所有 `run_*` 均为占位。
