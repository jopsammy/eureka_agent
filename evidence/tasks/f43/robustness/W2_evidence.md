# f43 W2（集成中层）证据摘要：PID 复用保护 + 启动 bat 集成 + 真实 E2E

- 日期：2026-12-02
- 变更档：`.trae/documents/20261202_模块0_f43启动bat集成与真实E2E.md`
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（run-scoped）

## 一、改动

| 文件 | 改动 |
|---|---|
| `start_dev.py` | 新增 `_cmdline_matches_instance` / `_pid_verified_instance` / `_record_pid_reuse_guard`；`_should_clear_stale_state` 增 `pid_verified_fn`；`cmd_detach` / `_stop_instance` 仅在「pid 存活且 cmdline 可核验为本实例」时保护/终止；spawn 前失败补发 bringup 终态；`wait_api_ready` 只采纳 owner ∈ dev child 树 的候选口（修外部 Cherry 23333 被误当本实例 API）。 |
| `启动Eureka座签活测.bat` | 计算 tag/bringup 目录，先以 `pythonw`（缺失回退 `python`）拉起 `startup_ui/run.py --tag --bringup-dir --always-on-top`，再以同一 `EUREKA_BRINGUP_DIR` 运行 `start_dev.py`。 |
| `test_reports/f43/robustness/test_f43_pid_reuse_guard.py` | 新增单测（红先证）。 |
| `test_reports/f43/show/test_f43_real_e2e.py` | 新增真实 E2E 驱动。 |

## 二、PID 复用保护（通道 A 红先证）

| 运行 | 证据目录 | 结果 |
|---|---|---|
| GREEN | `test_reports/f43/_runs/w2pid_green_20261202/` | PASS=1（G1–G9 全 PASS：外部 cmdline→不可核验；可清 state；`_stop_instance` 不终止外部 pid；可核验 pid 仍可终止；guard 事件落盘） |
| RED | `test_reports/f43/_runs/w2pid_red_20261202/` | PASS=1（RED-CONFIRMED：旧语义仅 `pid_alive` 会阻断启动并把外部 pid 纳入终止集合；新判据拒绝） |

判据非恒真：若新判据等价旧语义，RED 断言失败。

关键语义：`state.pid` 存活但 cmdline 不含 `start_dev.py` / `electron-vite` / U0 模块标记 → **视为陈旧**：
不阻止启动、不杀该 pid、清/覆盖 state，并 append `instances/<tag>/pid_reuse_guard.jsonl`。

## 三、真实 E2E（脏现场等价双击）

- 证据：`test_reports/f43/_runs/e2e_20261202g/01_test_f43_real_e2e.py/`
  - `case_result.json`（status=PASS，17/17 checks）
  - `phase_elapsed.json`、`bringup/<run>.jsonl`、`bringup/ui/observation.json`
- 结果：**PASS**（adapter `counts={'PASS':1}`，total_wall 38.6s）

### 3.1 逐项判定

| 判据 | 结果 |
|---|---|
| api 外占（外部 Cherry 22768 占 23333）非 fatal，实际口顺延 | ✅ 实际 api = **23334**，state=ready |
| 核/桥复用 | ✅ kernel 23336 pid 25248 reused；bridge 8770 pid 26840 attach |
| 13 阶段真实到达 | ✅ 全部到达（见 §3.2），seq 1..27 连续、单 run_id |
| renderer_interactive 早于 run terminal | ✅ seq 26 < 27 |
| UI 显示 == 事件 | ✅ `displayed_phases` 与事件阶段完全一致，`auto_closed=true` |
| UI 就绪后自动关闭 | ✅ UI(pid 29200) 退出 rc=0 |
| 四类外部进程存活 | ✅ 22768 / 25248 / 26840 / 4224 全程存活（清理后仍存活） |
| 自停 | ✅ `start_dev --stop` 精确停本实例 dev；核/桥/HSG 未动；5173/9333/23334 释放 |

### 3.2 首批真实启动阶段耗时（累计 elapsed_ms）

| phase | 终态 | 累计 ms | 阶段 ms |
|---|---|---:|---:|
| boot | ok | 6 | 2 |
| preflight | ok | 26 | 2 |
| config_seed | skip | 31 | 0 |
| disk_gate | ok | 3020 | 1 |
| kernel | ok | 3423 | 403 |
| bridge | ok | 4441 | 1017 |
| dev_spawn | ok | 4507 | 66 |
| vite | ok | 10980 | 6473 |
| api | ok | 15138 | 4158 |
| runtime_ports | ok | 15197 | — |
| hsg | ok | 15227 | 83 |
| ports_ready | ok | 15232 | — |
| renderer_interactive | ok | 31285 | 16053 |
| run terminal ok | ok | 31286 | — |

**总启动到 run terminal：31.286s**（核/桥/HSG 均复用；api 顺延 23334）。

### 3.3 资源实测（adapter resources.json）

- `avail_mb_min` = **13998.4**（该 run 实际全程 ≥6144）
- `child_rss_mb_max` = **2123.2**（DUT 启动峰值；adapter 本轮以 `--rss-limit-mb 3072` 运行——全栈 dev 启动 DUT 峰值 >2048 的测量装置参数，非产品契约）

## 三之二、bat 验证

- bat 保持 **GBK 编码**；插入 UI 启动块后统一转为 **CRLF** 换行（LF-only + 中文在 `cmd.exe` 会被误切词条、把注释/命令当外部命令执行；转换后 `--check` 正常 `rc=0`、`provider_key_present=true`）。
- UI 启动路径与 E2E 实跑命令一致：`pythonw startup_ui/run.py --tag dev-default --bringup-dir <dir> --always-on-top`（E2E E1/E6/E7 已证 pythonw 生效、自动关闭 rc=0）。

## 四、诚实边界 / 遗留

1. **现场 `pid=4588` 已不在**（`psutil` / `Get-Process` 均无此进程）：E2E 起始 state 为上一次残留（stopped/旧 pid），
   仍验证「陈旧 state → 不阻断启动」；**「存活但不可核验外部 pid」由单测 G1/G4/G7 覆盖**（不依赖真实外部进程，避免误杀风险）。
2. E2E 为**单次真实 run**；n≥21 统计基线与回归守卫未做（S1/S6）。
3. `wait_api_ready` owner 过滤依赖 psutil；psutil 不可用回退旧行为（父进程 owner 核对仍兜底）。
4. 前置排障中历史 attempts `e2e_20261202c/d/e/f` 因资源/旧 api 就绪缺陷 BLOCKED/FAIL（均未 PASS，作为红证据保留）；最终 `e2e_20261202g` PASS。
5. GN-004 独立观察未发起；三源对账（owner vs runtime_ports vs state）仍未接。
