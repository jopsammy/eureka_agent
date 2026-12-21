# f24 GB-LIVE / f39 多窗口 live 基建

> 目标：为 GB-A2 / GB-B2 / GB-RT2（以及 f39 T11/heavy 复跑）提供**按 offset 隔离**的 live 窗口。
> 纪律：AGENTS §4.13 v46（MDLT v2）/ §4.15（多开）/ §4.16（资源护栏）。
> 只读 attach 共享核与共享桥；**不 restart / 不 kill 共享面**；CDP 只连本实例。

## 1. 当前窗口（2026-11-07）

| offset | tag | vite | cdp | api | 状态 | 证据 |
|---|---|---|---|---|---|---|
| 46 | dev-46 | 5219 | 9379 | 23379 | **BLOCKED**（vite 5219 IPv4 EACCES 10013） | `preflight_46.json` |
| 47 | dev-47 | 5220 | 9380 | 23380 | **PASS** | `preflight_47.json` |
| 48 | dev-48 | 5221 | 9381 | 23381 | **PASS**（替代 46 的第二窗口） | `preflight_48.json` |

- 共享核 = `127.0.0.1:4096`（pid 3300）、共享桥 = `127.0.0.1:8770`（pid 11180）；两实例均 attach 只读。
- 每实例独立 userData：`test_reports/instances/dev-<N>/userData/`。
- 46 失败为环境级（IPv4 bind 被拒；`::1` 可绑但 vite 固定绑 127.0.0.1），未 spawn 成功；按自身 launcher 14460 精确清理，未按名杀进程。

## 2. 文件

| 文件 | 作用 |
|---|---|
| `launch_instance.py` | 按 `--offset N` 无可见窗拉起 `start_dev.py --no-kill`（env `EUREKA_SPECTRUM_OFFSET=N`） |
| `live_ports.py` | 唯一端口解析：`runtime_ports_dev-N.json` 优先，`base+offset` 回退；`prepare_live()` 把 f39 `live_common` 绑到该实例 |
| `preflight_offset.py` | 前置门（实例归属/端口三源/owner/agent API/madoka/#/agents/textarea/provider-model-key/资源），输出 `preflight_<N>.json` |
| `logs/dev-<N>.out.log` | 启动与运行日志（无可见窗） |
| `launcher_pid_<N>.json` | 本实例 launcher PID（清理依据，只按此 PID 树） |

## 3. 使用

```powershell
# 拉起（示例 offset 49）
python test_reports/f24gb/live_window/launch_instance.py --offset 49

# 前置门（PASS 才允许注入）
python test_reports/f24gb/live_window/preflight_offset.py --offset 49

# f39 T11 parity / T13 root（参数化端口，经 F40 适配器转发）
python test_reports/f39/w7/fix_20261106/runid_parity_20261107/multi_instance/run_probe_offset.py --offset 47 --probe t11
python test_reports/f39/w7/fix_20261106/runid_parity_20261107/multi_instance/run_probe_offset.py --offset 48 --probe t13
```

- 原 f39 探针文件**零改动**；`run_probe_offset.py` 在导入后绑定 offset 端口、输出目录与本实例 preflight。
- 会话 id：原探针默认沿用 dev-45 冻结 id（兼容）；新窗口用 `--root-cherry/--root-kernel/--b-cherry/--b-kernel/--c-cherry/--c-kernel` 指定，或 `--list-sessions` 只读枚举本实例 `agents.db`。
- B2/RT2 新探针可直接 `from live_ports import resolve, prepare_live` 复用端口解析与 CDP 绑定。

## 4. 边界（强制）

- **CDP 只连本实例**：`live_ports.guard_cdp()` 拒绝非 0 offset 连 baseline 9333。
- **共享核/桥只读**：本目录脚本只 attach，不 spawn/restart/kill 4096 / 8770；核/桥故障走跨支线协同，不单方重启。
- **禁止按名杀进程**：清理只用 `launcher_pid_<N>.json` / 本实例端口 owner 的精确 PID 树。
- **不碰人类 Cherry（23333）与他路实例**；不改 dev-45 会话数据。
- 单步 ≤30s、启动 ≤180s、单轮 ≤5min/实例、stall 30s、无可见窗、无无界循环。
- 正式执行/复跑仍须经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；本目录提供的是参数化探针与前置门，不替代适配器证据契约。
