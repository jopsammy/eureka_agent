# W4 独立验收报告 — A′（W1 核守护 / W2 桥守护 / W3 helper 集成）

> 执行者：叶-W4（独立验收叶；只读产品代码，仅写 `test_reports/guardian_land/**`）
> 时间：2026-11-20 23:15–23:25（本机）
> 基线：`test_reports/guardian_land/_baseline_contract.md`（2026-11-20 23:10 冻结）
> 结论：**A/B = PASS（独立重跑）；C = PASS（bridge 口 8871 OS 级不可绑，替换为 8872，见 §6）；D 回归 106 passed；E 在用栈零扰动。**
> 唯一未闭合：W1/W2/W3 叶的 RED/GREEN 原文**已由中层从叶交付回复逐字补录于 §7.1**；RED 未回退代码重跑（W4 写面禁止），以改前快照静态复核 + 独立重跑 GREEN 补强。
> 中层交叉校验另跑 `live/smoke_w1.py`、`live/smoke_w2.py`（§16，与 W4 `live2/` 结果一致）。

---

## 1. 隔离与环境

| 项 | 值 |
|---|---|
| 核（A/B） | `127.0.0.1:24336` |
| 桥（B） | `127.0.0.1:8870` |
| 核（C） | `127.0.0.1:24337` |
| 桥（C） | 请求 `8871` → **OS 拒绝绑定（WinError 10013）** → 实用 `8872` |
| 隔离落点 | `test_reports/guardian_land/live2/**`（lease/guard/lock/launch-lock/reset/events/birth/stdout/stderr 全部隔离） |
| truth DB | `test_reports/guardian_land/live2/truth_w4.db` |
| 无窗 | 全部 spawn 带 `creationflags=0x08000000`（Guardian 内部为 `DETACHED|NEW_GROUP|NO_WINDOW`） |
| 清理 | 仅精确 PID（`psutil.terminate/kill` + `--stop`），**无 `taskkill /T`、无按名杀** |
| 资源 | 验收前 avail 10699MB，验收后 9142MB（均 ≥6144） |

**验收脚本**：`test_reports/guardian_land/live2/w4_acceptance.py`（代码级 110s 时间墙/阶段；两阶段分别执行）。
**原始结果**：`test_reports/guardian_land/live2/w4_results.json`。

---

## 2. 改动清单（以当前代码回读为准）

> 行号为**当前文件**行号；括号内为改前快照 `pre_snapshot/` 的对应缺口（静态回读）。全量 hunk 见 `live2/diff_out.json`。

### W1 — 核守护后端策略化

| 文件 | 位置 | 内容 |
|---|---|---|
| `modules/模块0_核适配层/kernel_guardian.py` | `719` `_cmdline_flag_value`；`730` `ProkaryonOwnershipPredicate`（F1/F2/F3 复用） | prokaryon 所有权谓词（exe=python ∧ cmdline 含 `模块i_EurekaProkaryon` ∧ `session/server.py` ∧ `--port`；配置了 truth_db 时校验 `--db`） |
| 同上 | `1128` `resolve_backend`；`1148` `truth_db_writable`；`1163` `_spawn_kernel_process` | `auto` 读 env；写平面可写性；无窗 detached spawn |
| 同上 | `1194` `KernelBackendStrategy`；`1265` `OpencodeBackendStrategy`；`1307` `ProkaryonBackendStrategy`；`1390` `build_strategy` | 双后端策略：扫描面/所有权/spawn/env/健康/写平面；opencode 分支保持旧行为 |
| 同上 | `1445` `KernelGuardian.__init__(backend=...)`；`2971-2978` CLI `--backend/--truth-db/--provider-contract/--model-ref/--host` | 新参数（默认 opencode，兼容直调） |
| `modules/模块0_核适配层/u0_kernel_standalone.py` | `102` `launch_detached`；`231-240` 转发 backend 三件套；`292-299` CLI | 全脱离 launcher（无窗 + launch lock + 有界就绪确认） |

### W2 — 独立桥 launcher + 桥守护登记

| 文件 | 位置 | 内容 |
|---|---|---|
| `modules/模块0_核适配层/u0_bridge_standalone.py` | `332-397` launcher env/命令/无窗 kwargs；`410` `launch_detached` | detached + no-window + DEVNULL stdin + 短锁 + 陈旧 pidfile 清理 + `already_running` |
| 同上 | `1081` `build_guard_payload`；`1119` `createTimeMs`；`1156` status 投影 | guard pidfile 增 `createTime`/`createTimeMs` |
| 同上 | `1258` `resolve_events_path` | 未显式 `--events` → `DEFAULT_EVENTS_PATH`（F-8 修正） |

### W3 — start_dev helper（ensure-only）

| 文件 | 位置 | 内容 |
|---|---|---|
| `start_dev.py` | `682` `_env_truthy`；`786-846` 隔离 env→CLI 映射/参数构造 | 隔离路径显式转发 |
| 同上 | `849` `ensure_kernel_guardian` | 探测已有 guard（backend 不一致 fail-loud）→ 否则 `launch_detached`，有界 8s；**不登记 RUNTIME** |
| 同上 | `1310` `ensure_bridge_standalone` | 探测/拉起 standalone → 有界等 `/healthz`；失败 fail-loud，不回落栈内 |
| 同上 | `2521` `--legacy-bridge-guard`；`2744-2765` prokaryon/opencode ensure 调用；`2781-2857` shared 模式 standalone-attach / legacy 回退 | 默认 standalone-attach，`--legacy-bridge-guard` 回退 |

> 契约不变项核验：`public/schema/kernel/kernel_sidecar.schema.json` 零写入；lease 载荷字段全部命中 schema（A5）。

---

## 3. A —— W1 收养 + 持续复活（隔离 24336）

| 步骤 | 结果 | 关键数字 |
|---|---|---|
| A1 手动起 prokaryon | PASS | PID **29128**；argv = `python session/server.py --host 127.0.0.1 --port 24336 --db live2/truth_w4.db`（与 `start_dev._spawn_prokaryon_server` 同源）；ready 2.56s |
| A2 guardian 收养 | PASS | **adopt**：lease `adopted=true`、`pid=29128`、`state=ready`；guardian PID **39628**；未起第二核（事件 `adopt`，`startup_scan count=1`） |
| A3 杀核 #1 | PASS | 29128 → **34944**；恢复 **5.04s**；leaseId `08e3d8a7…` → `4d075c4d…`；generation **1 → 2**；事件 `respawn_ok` |
| A4 杀核 #2 | PASS | 34944 → **41888**；恢复 **4.60s**；leaseId `4d075c4d…` → `627c5d17…`；generation **2 → 3** |
| A5 lease schema | PASS | `jsonschema.validate` 对 `public/schema/kernel/kernel_sidecar.schema.json` 通过；lease 键集与 schema 一致 |

事件原文（`live2/kernel_guardian_events.log`）关键行：

```
{"event": "adopt", "port": 24336, "pid": 29128, "leaseId": "08e3d8a7-...", "adopted": true}
{"event": "respawn_ok", "port": 24336, "pid": 34944, "leaseId": "4d075c4d-..."}
{"event": "respawn_ok", "port": 24336, "pid": 41888, "leaseId": "627c5d17-..."}
```

---

## 4. B —— W2 桥复活 + 目标核指回（隔离 8870）

| 步骤 | 结果 | 关键数字 |
|---|---|---|
| B1 `launch_detached` | PASS | `launched=true, reason=ready`；guard PID **27752**；pidfile 含 `pid` + `createTimeMs=1795187753597`；`/healthz` 200，`kernelBaseUrl=http://127.0.0.1:24336` |
| B2 杀桥 | PASS | **40224 → 42732**；恢复 **18.09s**；`kernelBaseUrl` 仍 24336 |
| B3 杀核（桥下） | PASS | 核 41888 → **30200**（guardian 恢复 **4.53s**，generation → 4）；桥代理 `/api/session/status` **200**，重连 **3.52s**；桥 PID 稳定（42732 未变）；`kernelChannel` `unknown → up`；`kernelBaseUrl=24336` |

> `bridge_standalone_guard.json` 全文已落 `w4_results.json → AB.steps.B1_bridge_launch.guardPidfile`。
> 桥侧健康探针时 `kernelChannel` 初始为 `unknown`（尚未核校验），B3 后为 `up`。

---

## 5. C —— W3 helper 集成烟测（隔离 24337 / 8872）

| 步骤 | 结果 | 关键数字 |
|---|---|---|
| 隔离 env | 已设 | `EUREKA_KERNEL_LEASE_PATH / STANDALONE_GUARD_PATH / LOCK_PATH / LAUNCH_LOCK_PATH / RESET_FLAG_PATH / EVENTS_PATH / BIRTH_DIR / STDOUT / STDERR / GUARD_STDOUT / GUARD_STDERR` + `EUREKA_BRIDGE_STANDALONE_GUARD_PATH / STDERR / LOG_DIR / STANDALONE_EVENTS` |
| C1 `ensure_kernel_guardian` | PASS | 返回 `ok=true, guardPid=30128, reason=ready`；guard pidfile 出现（`backend=prokaryon`）；**守护自起核** lease ready（kernel PID **35056**，3.57s）；**`RUNTIME['guardian'] is None`（未登记 RUNTIME）** |
| C2 `ensure_bridge_standalone` | PASS | 返回 `ok=true, guardPid=31352, reason=healthy`；`/healthz` 200（bridge PID **38372**）；`kernelBaseUrl=http://127.0.0.1:24337`（匹配）；guard pidfile 含 `pid`/`createTimeMs` |
| 清理 | PASS | 24337 / 8872 均无监听；精确 PID 清理；无残留 |

---

## 6. C 端口偏差（必须记录）

请求桥口 **8871** 在本机**不可绑定**，非端口占用：

```text
python -c bind(127.0.0.1, 8871) -> PermissionError(13, ..., 10013)
python -c bind(0.0.0.0, 8871)   -> PermissionError(13, ..., 10013)
bind 8870 / 8872 -> ok
netsh int ipv4 show excludedportrange protocol=tcp -> 5357 / 13508 / 50000-50059（不含 8871）
Get-NetTCPConnection -LocalPort 8871 -> 无监听
```

→ 判定为 **OS 级受限端口**（Windows 保留/权限面），非本工程缺陷。C 因此改用同隔离等级的 **8872** 完成 helper 集成验证；`w4_results.json → C.bridgePortSubstitution` 记录全量证据。**C 的 W3 helper 结论仍 PASS，但“8871 原端口”一项为 BLOCKED(env)。**

---

## 7. 红先证（两跑制）记录

**叶原始 RED/GREEN 文本未在盘**：已检索 `test_reports/guardian_land/**`、`.trae/documents/20261119-20`、`.trae/specs` 中 `kernel_guardian|guardian_land` 命中，未发现 W1/W2/W3 叶的 RED/GREEN 原文（仅有中层方案档 `20261120_模块0_新核新桥看护机制落地.md`，status=修复中，无两跑记录）。**如实登记为未闭合项。**

### 7.1 叶返回原文（补录；来源 = 会话 `task` 返回，2026-11-20）

> 说明：以下为 W1/W2/W3 叶交付回复中的 RED/GREEN 原文逐字补录；W4 已独立重跑 GREEN；RED 未重跑（回退产品代码超出 W4 写面），以 `pre_snapshot/` 静态复核补强。

**W1（kernel_guardian 双后端）**
```text
RED:
usage: kernel_guardian [-h] [--status] ... [--config CONFIG] [--env ENV]
kernel_guardian: error: unrecognized arguments: --backend prokaryon
EXIT=2

GREEN:
python -m 模块0_核适配层.kernel_guardian --backend prokaryon --status --guard-path <tmp>\g.json --lease <tmp>\l.json
{"guardPresent": false, ..., "backend": null, "leasePresent": false, "freshness": "blind"}
EXIT=0
```

**W2（u0_bridge_standalone launch_detached）**
```text
RED:
launch_detached: <MISSING>
IMPORT FAIL: ImportError: cannot import name 'launch_detached' from '...u0_bridge_standalone'

GREEN:
launch_detached: <function launch_detached at 0x...>
import ok: <function launch_detached at 0x...>
```

**W3（start_dev ensure / legacy 开关）**
```text
RED:
python start_dev.py --help | Select-String "legacy-bridge-guard"  → 无匹配；exit=0
python -c "import start_dev; print(hasattr(start_dev,'ensure_kernel_guardian'))" →
ensure_kernel_guardian= False
ensure_bridge_standalone= False

GREEN:
[--legacy-bridge-guard] [--foreground] ...
  --legacy-bridge-guard
help_rc=0
ensure_kernel_guardian= True
ensure_bridge_standalone= True
```


替代证据（**静态复核，非重跑 RED**）：

| 叶 | 改前快照（`pre_snapshot/`） | 命中 | 当前代码 |
|---|---|---|---|
| W1 | `pre_snapshot/kernel_guardian.py` | `--backend/prokaryon/build_strategy/ProkaryonOwnershipPredicate` **0** | `kernel_guardian.py:730/1128/1194/1307/1390`（57 命中） |
| W2 | `pre_snapshot/u0_bridge_standalone.py` | `launch_detached/createTimeMs` **0** | `u0_bridge_standalone.py:410/1119` |
| W3 | `pre_snapshot/start_dev.py` | `ensure_kernel_guardian/ensure_bridge_standalone/legacy-bridge-guard` **0** | `start_dev.py:849/1310/2521` |

- **独立重跑**：全部 GREEN（A/B/C 真实进程 + 单测/回归）。
- **仅复核**：RED 反事实未重跑（需回退产品代码，本叶写面禁止）；仅以改前快照静态确证“能力缺席”。

---

## 8. D —— 回归数字

| 命令 | 结果 | exit |
|---|---|---|
| `pytest test_u0_kernel_guardian.py test_kernel_guardian_prokaryon.py -q` | **67 passed**（3.83s） | 0 |
| `pytest test_u0_bridge_standalone.py test_u0_bridge_standalone_detach.py -q` | **30 passed**（49.91s） | 0 |
| `python tests/test_start_dev_guardian_ensure.py` | **Ran 9 tests — OK**（1.68s） | 0 |
| `py_compile start_dev.py kernel_guardian.py u0_kernel_standalone.py u0_bridge_standalone.py` | ok | 0 |
| **合计** | **106 passed / 0 failed** | — |

无与本任务无关的既有失败需要归因。

---

## 9. 隔离实测汇总表

| 阶段 | 杀前 PID | 杀后 PID | 恢复秒 | lease 前（leaseId·gen·state） | lease 后（leaseId·gen·state） | 桥 PID / kernelBaseUrl / kernelChannel |
|---|---|---|---|---|---|---|
| A 杀核 #1 | 29128 | 34944 | 5.04 | 08e3d8a7…·1·ready(adopted) | 4d075c4d…·2·ready | — |
| A 杀核 #2 | 34944 | 41888 | 4.60 | 4d075c4d…·2·ready | 627c5d17…·3·ready | — |
| B 杀桥 | 40224 | 42732 | 18.09 | 627c5d17…·3·ready | 627c5d17…·3·ready | 42732 / 24336 / unknown |
| B 杀核（桥下） | 41888 | 30200 | 4.53（桥代理重连 3.52） | 627c5d17…·3·ready | c85d9811…·4·ready | 42732（稳定）/ 24336 / **up** |
| C1 守护自起核 | — | 35056 | 3.57 | — | b1e2118c…·1·ready（adopted=false） | — |
| C2 standalone 桥 | — | guard 31352 / bridge 38372 | — | b1e2118c…·1·ready | 不变 | 38372 / **24337** / — |

---

## 10. E —— 在用栈零扰动

| 对象 | 验收前 | 验收后 |
|---|---|---|
| start_dev PID 21988 | alive | alive |
| 核 PID 30760 | alive；23336 LISTENING | alive；23336 LISTENING（owner=30760） |
| 桥 PID 31192 | alive；8770 LISTENING | alive；8770 LISTENING（owner=31192） |
| HSG PID 20780 | alive | alive |
| 4096 | 无监听 | 无监听 |

**前/后一致（同一 PID 未重启）**。隔离端口 24336/24337/8870/8871/8872 验收后**均无监听**；无 `guardian_land` 相关 Python/guard/bridge 残留进程（唯一两条 token 命中为 OS 浏览器 `msedgewebview2.exe` 与本次查询 `powershell.exe`，均非本工程）。

---

## 11. 未完成项 / 风险 / 回退开关

| # | 项 | 级别 | 说明 |
|---|---|---|---|
| 1 | 叶级 RED/GREEN 原文未自动落盘 | 低（已补录） | 中层已从叶交付回复逐字补录至 §7.1；RED 未回退代码重跑，以 `pre_snapshot/` 静态复核 + W4 独立重跑 GREEN 补强 |
| 2 | C 桥口 8871 OS 不可绑 | 低（环境） | 已用 8872 等价验证；如未来 8871 需启用，需人类确认该端口保留策略 |
| 3 | 桥重启恢复 18.09s | 观察项 | 明显慢于核（4.5s）；可能受桥首启/端口释放窗口影响，未做多次采样 |
| 4 | RED 未独立重跑 | 说明 | 回退产品代码超出本叶写面；非抵赖，已写明边界 |
| 5 | 事件面 `respawn_ok` 与 lease generation | 已核 | 三次 respawn 事件与 lease 变更一一对应 |

**回退开关**：
- 核后端：`--backend {auto,opencode,prokaryon}`（CLI）/ `EUREKA_KERNEL_BACKEND`
- 桥守护：`--legacy-bridge-guard` / `EUREKA_LEGACY_BRIDGE_GUARD=1` → 回退栈内 `SharedBridgeSupervisor`
- start_dev 旧核：`--legacy-kernel`
- 改前快照：`test_reports/guardian_land/pre_snapshot/`（5 文件）

---

## 12. 证据文件路径清单

| 路径 | 内容 |
|---|---|
| `test_reports/guardian_land/live2/w4_acceptance.py` | 本叶验收脚本（AB / C 两阶段，代码级时间墙） |
| `test_reports/guardian_land/live2/w4_results.json` | 各阶段原始结果（A/B/C/D/E/RED 静态） |
| `test_reports/guardian_land/live2/diff_out.json` | 改前快照 ↔ 当前代码 hunk 清单 |
| `test_reports/guardian_land/live2/w4_post_state.json` | 验收后在用栈 + 端口 + 残留探针 |
| `test_reports/guardian_land/live2/kernel_instance.json` / `kernel_standalone_guard.json` | A/B 隔离 lease / guard |
| `test_reports/guardian_land/live2/kernel_guardian_events.log` | adopt / respawn / respawn_ok 原文 |
| `test_reports/guardian_land/live2/bridge_standalone_guard.json` / `bridge_instance.json` | B 桥守护登记 / 侧车 |
| `test_reports/guardian_land/live2/bridge_standalone_events.log` | 桥 respawn 事件 |
| `test_reports/guardian_land/live2/bridge_logs/` | 桥日志 |
| `test_reports/guardian_land/live2/c/**` | C 隔离 lease/guard/events/logs |
| `test_reports/guardian_land/pre_snapshot/` | 改前快照（kernel_guardian / u0_kernel_standalone / u0_bridge_standalone / start_dev / bridge_guardian） |
| `test_reports/guardian_land/_baseline_contract.md` | 组级基线契约（只读） |

---

## 13. 判定

- **A（W1 收养 + 双次复活 + schema）**：**PASS**
- **B（W2 桥复活 + 目标核指回 + 桥下核恢复/重连）**：**PASS**
- **C（W3 helper + RUNTIME 未登记）**：**PASS**（bridge 口 8871 = **BLOCKED(env)**，以 8872 等价验证）
- **D（回归）**：**PASS**（106 passed / py_compile ok）
- **E（在用栈零扰动 + 残留清理）**：**PASS**
- **整体**：**A′ 的隔离实测面通过**；唯一未闭合 = 叶级 RED/GREEN 原文缺失（不影响本叶 GREEN 独立重跑结论）。

---

## 14. 执行环境备注（工具通道，不影响产品结论）

- 全部产品测试（AB / C / D）完成后，执行 `w4_post_state.py` 取得在用栈与残留快照（§10）。
- 其后一次「`Remove-Item` + `Get-NetTCPConnection` 批量枚举」命令使**本会话的 Shell 工具通道**持续无响应（`Write-Output` 亦超时），与产品代码/被验收对象无关；此后**未再 spawn 任何进程**，故 §10 状态仍为最终状态。
- 残留的少量一次性辅助脚本（`fix_escapes.py` / `check_enc.py` / `list_docs.py` / `patch_c.py` / `latest_docs.txt`）位于可写面 `live2/` 内，为过程产物，不参与验收判据。

---

## 15. 委派台账（task_id 逐字）

| 节点 | 任务 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|---|
| 中层 | 组级基线/调度/收口 | —（主线程外的 group lead） | — | `_baseline_contract.md`、本报告整合 | 已交付 |
| 叶-W1 | 核守护双后端策略化 | general | `ses_e069d4ebeffepusO57X6zXwmrb` | `kernel_guardian.py` / `u0_kernel_standalone.py` / `test_kernel_guardian_prokaryon.py` | 已完成 |
| 叶-W2 | 独立桥 launcher/登记 | general | `ses_e069d0694ffeQfGRQ7O16GrFHY` | `u0_bridge_standalone.py` / `test_u0_bridge_standalone_detach.py` | 已完成 |
| 叶-W3 | start_dev 集成 | general | `ses_e0691986bffeBRsroV0GsgakFu` | `start_dev.py` / `tests/test_start_dev_guardian_ensure.py` | 已完成 |
| 叶-W4 | 隔离真实复活验收 | general | `ses_e06812453ffe7wM3K7yH1JN1QJ` | `live2/**`、本报告 | 已完成 |

---

## 16. 中层独立交叉校验（`live/smoke_*.py`）

> 与 W4 独立验收是两套脚本、两套证据；结论一致。

| 阶段 | 结果 | 关键数字 |
|---|---|---|
| W1 首次自起（guard 全脱离） | PASS | 4.07s lease ready；guard 2356 / kernel 27108；generation 1 |
| W1 杀核 | PASS | 27108 → 5352；恢复 4.59s；leaseId 变更；generation 1→2 |
| W2 `launch_detached`（8870 → 24336） | PASS | `launched=true, reason=ready`；guard 42848；bridge 24180；`kernelBaseUrl=24336` |
| W2 杀桥 | PASS | 24180 → 36836；恢复 18.1s；base 仍 24336 |
| W2 桥下杀核 | PASS | 核 23616 → 39808；核恢复 4.01s；桥代理 `/api/session/status` 200、重连 3.51s；桥 PID 稳定；`kernelChannel=up`；base 24336 |

清理：隔离端口 24336/8870 均释放；无残留；在用栈 21988/30760/31192 与 23336/8770 全程未变。

