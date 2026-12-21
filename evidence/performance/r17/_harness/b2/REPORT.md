# Lane B — R17 launcher (`launch_dev70_r17.py`) V2 报告

> 角色：`startup-remediation-middle-2` 组 · Lane B 叶（launcher-owner）。**不自签闭合**。
> 组契约：`test_reports/start_dev/w4/GROUP_CONTRACT_V2.md`；变更档：
> `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`。
> 写面：仅 `test_reports/r17/_harness/launch_dev70_r17.py` + `test_reports/r17/_harness/b2/**`
> + 运行产生的 `test_reports/r17/arms/<arm>/gate/**`。未改 start_dev / provision / run /
> shared_infra / kernel_launcher / public / current-note。

## 1. 改了什么（逐条）

| # | 需求 | 实现 |
|---|---|---|
| L1 | cache gate 不信旧 cache | `inspect_api_cache(repair=True)`：目标 userData 的 `api-server-config-cache.json` **先**把 `port`/`host` 就地校验/重写为目标 `api`/`127.0.0.1`（其余字段与 `apiKey` 逐字保留，**不打印/不落盘 key**，仅记录字段名/长度），**再**判 ok。不再读取 `arms/clean/userData` 的 23404。 |
| L2 | 全参数化 | `R17_OFFSET / VITE / CDP / API / API_PLUS1 / BRIDGE / KERNEL / INSTANCE_TAG / USER_DATA_DIR / KERNEL_DATA` 全可配；默认 `arms/<arm>/userData-<offset>`、`arms/<arm>/kernel-data-<offset>`；每次运行先打印 plan（目标端口 + cache 路径）。 |
| L3 | reconcile | 测试默认 `delay=20000ms / attempts=10`；`R17_RECONCILE_DELAY_MS` / `R17_RECONCILE_MAX_ATTEMPTS` 覆盖并打印/写入 plan 与 launch state；生产默认（start_dev 不注入）未改。 |
| L4 | foreground 集成 | spawn `[python, start_dev.py, --foreground, --require-provider, --no-kill]`，仅 `CREATE_NO_WINDOW`（**无 DETACHED_PROCESS**）；记录 `start_dev_pid`、parent(ppid) 校验、`dev_pid`（来自 `start_dev_state.json`）、端口 owner；失败清理只用记录 PID 树。provider 空 key 在 spawn **前** `BLOCKED(provider_absent)`（懒 import `start_dev.read_provider_config`，捕获 `ProviderCredentialAbsent`，不打印 key）。 |
| L5 | 四值 | `verdict` = `PASS / FAIL / BLOCKED / UNDECIDABLE`；`value` 保留 `READY/NOT_READY/BLOCKED/PREFLIGHT_OK/DRY_RUN` 以兼容 run_r17（`exit=0` 不等于 PASS 的语义由 `verdict` 承载）。分类：`provider_absent / port_occupied / singleton_lock / dev_not_ready / infra_absent`（+ `resource_avail_low / cache_mismatch / user_data_* / forbidden_*`）。保存日志/owner/D free/userData/state。 |
| L6 | 端口 | busy/bindable 覆盖 `vite/cdp/api/api+1`；`23407` 只读记录 owner、永不杀；冲突 `BLOCKED(port_occupied)`。 |

### hash / bytes

| 文件 | 旧（V2 基线） | 新 |
|---|---|---|
| `test_reports/r17/_harness/launch_dev70_r17.py` | 14516 B / `949E588973723C354805BE8732F341771D3EE258C985452324A73E5A826FFB2C` | **33681 B / `9010EA85A3A9898D87AC5C5AA337CF75EB607C12812A9317CB02DC35AAEFED47`** |

旧文件逐字备份（RED 反事实用）：`test_reports/r17/_harness/b2/legacy/launch_dev70_r17.949E5889.py`（同旧 hash）。

`py_compile` 通过（launcher 与 b2 测试脚本）。

## 2. 目标值 / 实际值（不含 key）

| 项 | offset 75 目标 | offset 76 目标 |
|---|---|---|
| vite / cdp | 5248 / 9408 | 5249 / 9409 |
| api / api+1 | 23408 / 23409 | 23409 / 23410 |
| bridge / kernel | 8781 / 23342 | 8781 / 23342 |
| userData（默认） | `arms/clean/userData-75` | `arms/clean/userData-76` |
| kernel-data（默认） | `arms/clean/kernel-data-75` | `arms/clean/kernel-data-76` |
| api cache 目标 | `userData-75/api-server-config-cache.json` port=23408 host=127.0.0.1 | `userData-76/...` port=23409 |
| reconcile | 20000ms / 10 | 20000ms / 10 |

实测（GREEN）：cache 23404 → 23408（fixture），`apiKey` 长度 32→32 不变、字段集 `{apiKey,enabled,host,port}` 不变、`enabled=true` 保留；env 覆盖 `25000/11` 生效。全程未打印 key 值（fixture 使用非真实 dummy key）。

## 3. `--foreground` 集成证据

- plan 实测 argv：`['D:\\miniconda3\\python.exe', 'D:\\eureka_agent\\start_dev.py', '--foreground', '--require-provider', '--no-kill']`。
- `creationflags = 134217728 (0x08000000)`，`detached=false`，`(flags & 0x8)==0`；新源码无 `DETACHED =` / `DETACHED |`。
- 合成 child（`python -c "time.sleep(20)"`）证明：`parent_ok=true`（ppid==launcher pid），`kill_recorded` 后 `alive_after=false`、`cleanup.ok=true`（只按记录 PID 树）。
- **真实 start_dev 父子/PID/端口 owner 未产生**：provider key 为空 → 真实启动在 spawn 前 `BLOCKED(provider_absent)`（`spawned=false`，start_dev PID 集合与端口集合前后一致）→ 见残余 R1。

## 4. F40 证据（唯一入口）

- 适配器：`test_reports/_harness/test_entry_adapter.py`（`--case-timeout-s 120 --whole-timeout-s 120`）。
- run 目录：`test_reports/r17/arms/clean/f40/b2_20261120T131900`
  （`run_id=20261120T051900Z_22244`，`exit_code=0`，`total_wall=64.9s`）。
- 结果：**PASS 7 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**（summary.json）。
- 每 case 的 `b2_<case>.json` 内含 `code_hash`（launcher 新 hash）与 red/green 明细。

| case | 四值 | 证据 |
|---|---|---|
| cache_repair | PASS | `…/b2_20261120T131900/cache_repair/b2_cache_repair.json` |
| per_offset | PASS | `…/per_offset/b2_per_offset.json` |
| port_23407 | PASS | `…/port_23407/b2_port_23407.json` |
| reconcile | PASS | `…/reconcile/b2_reconcile.json` |
| provider_absent | PASS | `…/provider_absent/b2_provider_absent.json` |
| infra_absent | PASS | `…/infra_absent/b2_infra_absent.json` |
| foreground_integration | PASS | `…/foreground_integration/b2_foreground_integration.json` |

（每个 case 目录另含适配器 `result.json / time_wall.json / preflight.json / resources.json / orphans.json`。）

## 5. 红先证（逐条：反事实 + 正向 + 复算命令）

复算统一入口：

```powershell
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" --cwd "D:\eureka_agent" `
  --evidence-dir "<新目录>" --case-timeout-s 120 --whole-timeout-s 120 `
  --case-id cache_repair --script "D:\eureka_agent\test_reports\r17\_harness\b2\b2_launcher_tests.py" --script-arg case=cache_repair
# 其余 case 同上替换 --case-id / case=<name>
```

1. **cache_repair**
   - RED（实测旧文件）：`legacy --preflight-only`（offset 70，读 `arms/clean/userData` 23404）→ `rc=2, value=BLOCKED, reason=api_config_cache_port_mismatch:23404!=23403`；纯旧比较 `23404==23408 → False`。
   - GREEN：目标 fixture cache 23404 → `pre.api_config_cache={ok:true, repaired:true, after_port:23408}`；字段/apiKey 长度不变。
2. **per_offset**
   - RED：旧源码 `UD_EXPECT = ARM_ROOT / "userData"`、`KERNEL_DATA = str(ARM_ROOT/"kernel-data")`（无 offset 分量；75/76 同路径）。
   - GREEN：plan 75→api 23408/api+1 23409；plan 76→api 23409/api+1 23410；userData/kernel-data/cache 路径互异；默认（无 override）分别以 `userData-75/76`、`kernel-data-75/76` 结尾。
3. **port_23407**
   - RED：旧源码无 `API_PLUS1`、无 `23407`，busy 仅 `INST`（3 口）。
   - GREEN：`port_checks` 含 4 口（含 api+1 23409），`forbidden_23407.port=23407` 且记录 owners；测试进程占住 23409 时 → `BLOCKED(reason_class=port_occupied, reason 含 23409)`。
4. **reconcile**
   - RED：旧源码硬编码 `3600000` / `0`。
   - GREEN：默认 `20000/10`；env `25000/11` 生效并打印。
5. **provider_absent**
   - RED：旧 spawn 为 `[python, START_DEV, "--no-kill"]`，无 `--foreground`/`--require-provider` → 不会前置 fail-closed。
   - GREEN：真实启动路径 `rc=2, value=BLOCKED, verdict=BLOCKED, reason_class=provider_absent, spawned=false`；start_dev PID 集合与 6 口 open 集合前后一致。
6. **infra_absent**
   - RED：旧源码无 `R17_USER_DATA_DIR` / `R17_KERNEL_DATA` 参数化（无法产出 per-offset 完整证据）。
   - GREEN：8781/23342 未起 → `BLOCKED(class=infra_absent)`；`pre` 仍含 cache(ok)/userData/4 口检查/owners/protected_owners，且 8781/23342 owner 前后一致（未启停共享/专用面）。
7. **foreground_integration**
   - RED：旧源码 `DETACHED | CREATE_NO_WINDOW`，无 `--foreground`/`--require-provider`。
   - GREEN：argv/flags/detached 断言 + 合成 parent→child + 记录树清理。

## 6. 保护面 owner（前后）

`test_reports/r17/_harness/b2/evidence/baseline_protected_owners.json`（13:14:44）→
`after_protected_owners.json`（13:20:15）→ 对比 `protected_owner_drift.json`：

- dev-59：5232=[5160]、9392=[22648]、23392=[22648] 不变；
- 8770/23188=[]、23336/10508=[]、11108=[]、23333=[]、8779=[11108]、4096=[]、23407=[] 均不变；
- 8781/23342 全程 `[]`（未启动）；
- 新实例口 23408/23409/23410 运行后 `[]`（无泄漏）。

## 7. 残余（如实）

- **R1（L4 live 部分）`BLOCKED(provider_absent)`**：provider key 为空（实测 len=0），真实 dev 无法启动；因此真实 `start_dev` 父子关系 / dev PID / 端口 owner / 失败清理**未观测**（拒绝伪造）。已用 synth child 证明 spawn/parent/记录树清理机制，argv/flags 由 dry-run 证明。
- **R2 `infra_absent`**：R17 dedicated 8781/23342 未起，按纪律不自起。preflight 证据完整但真实 READY 路径未走。
- **R3 跨 lane 依赖（非本叶写权）**：`run_r17.py` 仍以 `gate/launch_dev70.json` 为固定 launch json；本 launcher 按 offset 写 `launch_dev<offset>.json`（offset 70 即 `launch_dev70.json`，向后兼容；75/76 需 Lane C 更新读取或 `R17_*` 约定）。`provision_arm_r17.py` 在本次观测时仍落 `arms/<arm>/userData`（无 `-<offset>`）；本 launcher 默认按契约取 `userData-<offset>`，故 offset 75/76 真实启动前需 C 落地 per-offset provision + junction，否则 preflight 会 `BLOCKED(user_data_missing|not_linked)`（诚实失败，不降级）。
- **R4 23407 占用分支 `UNDECIDABLE`**：当前 23407 空闲；未占用该禁用口，仅验证「不在实例 busy、只读记录 owners、无杀路径」。
- **R5 并发写面观测**：`start_dev.py`（145102 B / `8ACE92…`）、`provision_arm_r17.py`、`run_r17.py`、`shared_infra_r17.py`、`kernel_launcher_r17.py` 的现 hash 已偏离 GROUP_CONTRACT_V2 §1 基线，系 Lane A/C 并行修改所致，**非本叶改动**。
- **R6 一次被适配器前置拒绝的调用**：`…/arms/clean/f40/b2_20261120T131854` 是首次调用时未给 `--whole-timeout-s`（默认 300>120 触发 `approval_required`）的 BLOCKED 记录，**未 spawn 任何 case**；正式证据用 `--case-timeout-s 120 --whole-timeout-s 120` 的 `b2_20261120T131900`。
- 未写 `current-note.md`；未宣称整体闭合；等待组 lead / Lane D 独立复核。

---

## 8. Resume：跨叶 launch-json / gate-dir 路径契约（2026-11-20 续接）

组 lead 指出的跨叶缺口（C 的 `run_r17.py` 传 `R17_LAUNCH_JSON` / `R17_GATE_DIR`，
期望 `arms/<arm>/gate/launch_dev70_<offset>.json`）已在本叶最小修复。

### 8.1 新 hash / bytes
- `launch_dev70_r17.py`：**35242 B / `CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778`**
  （§1 的 33681 B / `9010EA85…` 为本次续接前；旧 14516 B / `949E5889…` 仍为 RED 基线备份）。
- 仍只改 `launch_dev70_r17.py` + `b2/**`；gate/判据/四值语义未变。

### 8.2 路径契约（最终形）
- `GATE` = `R17_GATE_DIR`（绝对或相对 ROOT）优先，缺省 `arms/<arm>/gate`。
- launch payload 输出路径：
  - `R17_LAUNCH_JSON` 存在 → **只写该路径**；
  - 否则写 `GATE/launch_dev70_<offset>.json`（**C 契约名**）、`GATE/launch_dev<offset>.json`、
    `GATE/launch_state_<offset>.json`；仅当 `offset==70` 追加 `GATE/launch_dev70.json`（75/76 不覆盖）。
- 所有 launch payload 均含 `offset` + `instance_tag`。
- `preflight` / `blocked` / `plan` 落点同样用 `GATE`（尊重 `R17_GATE_DIR`），per-offset 文件名不变。
- 真实启动阶段若在 spawn 前被拒（如 `provider_absent`），`emit_blocked` 也会把 `BLOCKED` payload
  写入 launch payload 路径 —— 使 `run_r17` 能读到 `value=BLOCKED`，而不是等待超时。

### 8.3 F40 证据（resume run）
- 目录：`test_reports/r17/arms/clean/f40/b2_resume_20261120T133358`
  （`run_id=20261120T053358Z_28036`，`exit_code=0`，`--case-timeout-s 120 --whole-timeout-s 120`）。
- 四值：**PASS 8 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**（total_wall≈88.9s）。
- 重点 case：
  - `per_offset` PASS：75 targets `[launch_dev70_75.json, launch_dev75.json, launch_state_75.json]`，
    76 targets `[launch_dev70_76.json, launch_dev76.json, launch_state_76.json]`；两两不同；
    `offset/instance_tag = 75/dev-75, 76/dev-76`。
  - `infra_absent` PASS：`BLOCKED(infra_absent)`；`GATE/launch_blocked_75.json` 与
    `GATE/launch_preflight_75.json` 均存在，payload `offset=75, instance_tag=dev-75`。
  - `launch_json_paths` PASS：a) `R17_GATE_DIR` 生效（plan 落临时 gate）；b) 75/76 target 不同；
    c) preflight BLOCKED 落临时 gate；d) `R17_LAUNCH_JSON=<tmp>/custom_launch.json` →
    payload `{value:BLOCKED, reason_class:provider_absent, offset:75, instance_tag:dev-75}`；
    e) legacy `launch_dev70.json` 哨兵被 75/76 运行后逐字不变。

### 8.4 红先证（resume）
- RED（实测旧文件/静态）：旧 `launch_dev70_r17.py` 无 `R17_LAUNCH_JSON` / `R17_GATE_DIR`，
  无 `launch_dev70_%d` / `launch_preflight_%d`，仅硬编码 `"launch_dev70.json"`；故 run_r17 传 env
  也无法拿到 per-offset payload。
- GREEN：见 8.3（env 覆盖、per-offset 三写、legacy 不覆盖、blocked 落点、launch-json 覆盖）。
- 复算：`python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent --evidence-dir <新目录>
  --case-timeout-s 120 --whole-timeout-s 120 --case-id launch_json_paths --script …\b2\b2_launcher_tests.py --script-arg case=launch_json_paths`
  （其余 case 同法替换）。

### 8.5 保护面复核（resume 前后）
- `b2/evidence/resume_after_protected_owners.json`（13:33:37）→
  `resume2_after_protected_owners.json`（13:35:xx）→ `resume2_protected_owner_drift.json`：
  `all_same=true`。5232=[5160]、9392=[22648]、23392=[22648]、8779=[11108]；
  8770/23188、23336/10508、11108、23333、4096、23407、8781、23342 均 `[]` 不变；23408/09/10 运行后为空。
- 无残留 launcher 进程。

### 8.6 残余（resume）
- R1/R2 不变：provider key 空 → 真实 dev/父子/PID/owner 未观测（`BLOCKED(provider_absent)`）；
  dedicated 8781/23342 未起（`BLOCKED(infra_absent)`）；未自起/不劫持。
- R3 收窄：launch-json 路径契约已对齐 C；`run_r17` 是否在 `provider_absent` 时正确把
  `launch_dev70_<offset>.json` 的 `BLOCKED` 转为 `dev_launcher_blocked` 需由 C/组级联调确认
  （本叶只保证 payload 落点与值正确）。
- 未写 `current-note.md`；不自签闭合。
