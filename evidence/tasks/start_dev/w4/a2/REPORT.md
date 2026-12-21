# Lane A（start-dev-owner）报告 — startup 无痛启动 / R17 分文件修复（V2）

> 角色：叶（Lane A），只负责 `start_dev.py` / `STARTUP.md` / freeze / A 证据。
> **不自签整体闭合**；组级验收、独立复核（Lane D）与最终裁决归 lead / 主线程 / 人类。
> 组级契约：`test_reports/start_dev/w4/GROUP_CONTRACT_V2.md`；变更档：
> `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`。

## 1. 冻结与单写（S1）

| 项 | 改前（frozen baseline） | 改后（当前） |
|---|---|---|
| `start_dev.py` sha256 | `2904B74F4595ADE76A522854663E284E19470764DE23E1A2DC62BEE52796CD8F` | `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757` |
| bytes | 128795 | 145102 |
| last_write_time | 2026-11-20T12:59:35+08:00 | 2026-11-20T13:17:19+08:00 |
| snapshot | `start_dev.2904...py`（保留） | `start_dev.8ACE927C...py`（新增，145102B） |
| FREEZE.json | 旧 hash | 已更新：new sha256/bytes/last_write_time/snapshot；`previous_sha256` 仍指 baseline `2904...`；owner 仍 `startup-remediation-middle-2 (single writer)`；FREEZE.json sha256=`A7441256593461E3C0BA1669DF5B038E87F714D2F941778BFF965F6F86689F36` |

- 开工核对：hash 与 bytes 与 GROUP_CONTRACT_V2 §1 一致；未发现漂移/他者写入。
- 新快照 = `test_reports/start_dev/w4/freeze/start_dev.8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757.py`（与当前 `start_dev.py` 字节一致）。
- 中间冻结件 `start_dev.01076CFB...py`（144722B）为本轮早先一版（缺 `owner_check_status` 显式字段），已被
  `8ACE927C...` 取代；保留为过程留痕（不删除）。
- 证据 `CODE_HASH.txt`：`test_reports/start_dev/w4/evidence/a2_20261120T055635Z_f41/CODE_HASH.txt`
  （`sha256=8ACE927C...` / `bytes=145102`）。

## 2. 改动文件（逐条）

1. `D:\eureka_agent\start_dev.py`（唯一产品代码改动）
2. `D:\eureka_agent\STARTUP.md`（启动语义同步）
3. `D:\eureka_agent\test_reports\start_dev\w4\freeze\FREEZE.json`（新 hash/bytes/mtime/snapshot）
4. `D:\eureka_agent\test_reports\start_dev\w4\freeze\start_dev.8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757.py`
   （**最终快照**，145102B，与当前 `start_dev.py` 字节一致；中间版 `start_dev.01076CFB...py` 仅过程留痕，非最终）
5. A 专属探针/证据（新增）：
   - `test_reports/start_dev/w4/a2/a2_common.py`
   - `test_reports/start_dev/w4/a2/make_fixtures.py`
   - `test_reports/start_dev/w4/a2/do_freeze.py`
   - `test_reports/start_dev/w4/a2/probe_a2_static.py`
   - `test_reports/start_dev/w4/a2/probe_a2_provider.py`
   - `test_reports/start_dev/w4/a2/probe_a2_child_ready.py`
   - `test_reports/start_dev/w4/a2/probe_a2_hsg.py`
   - `test_reports/start_dev/w4/a2/tmp/*`（UTF-8 无 BOM 的 provider 夹具；假 key 非真实凭据）
   - `test_reports/start_dev/w4/a2/out/*.json`（探针摘录）
   - `test_reports/start_dev/w4/evidence/a2_20261120T055635Z_f41/**`（**F41/F40 最终证据**，
     含各 case `case_result.json`）
   - `test_reports/start_dev/w4/evidence/a2_20261120T051749Z_final/**`（同代码早先 run，保留）
   - `test_reports/start_dev/w4/evidence/a2_20261120T051509Z_all/**`（同代码更早一版证据，保留）

未触碰：R17 harness、`public/`、`.eureka/`、`.anchors/`、`current-note.md`、其他支线文件。

## 3. 关键行为差异（对照契约 S2/S3/S4）

- **provider 默认 fail-closed（覆盖旧 degraded）**：
  - detached：`cmd_detach` 在 **spawn child 之前**调用 `check_provider_preflight`；空/缺 key →
    `status=failed` + `reason=provider_absent` + 非零退出（rc=1），**不 spawn kernel/bridge/dev**。
  - `--foreground`：`_startup_and_wait` 同口径预检；rc=2、state `status=failed`、
    `provider.status=absent`、错误消息含 `provider_absent`、不含 key。
  - 新增 `--allow-no-provider`（默认关）：空 key 放行 → `provider.status=absent_by_opt_in` 可见；
    与 `--require-provider` 同时给出 → rc=2 参数冲突。
  - `--require-provider` 保留（与默认等价）；`ProviderCredentialAbsent` 异常类型保留（Lane C 依赖）。
  - malformed / 条目缺失 / baseURL 非法 / provider 契约缺失仍 fail-loud
    （`provider_config_invalid` / 原 fail-loud 路径）。
  - 新增 env：`EUREKA_PROVIDER_CONFIG_PATH`（仅读取路径覆盖，不打印/不落盘 key）、
    `EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT=1`（预检通过后、任何 spawn 之前停止；
    detached 父结果 `phase=preflight_stop`；foreground state `status=stopped`,
    `stop_reason=test_stop_after_preflight`；`finish()` 会把 `phase` 归一为 `done`，故用
    `stop_reason` 作为稳定可见字段——如实说明，不伪称 `phase` 保留）。
- **detached child 就绪判据收紧（S3）**：
  - `_wait_child_ready` 仅当 `state.status∈{ready,degraded}` + `core_healthy` +
    `state.pid==child_pid` + vite/api(含 api+1) 端口 owner ∈ child 递归进程树 → ready。
  - child 退出（即使 exit=0）且不健康 → `failed` + `reason=dev_bringup` +
    `child_exit_code`/`dev_bringup_detail=child_exited`/`log_tail`。
  - state 自称 ready/degraded 但核心不健康、直到 stall/超时 → `dev_bringup`
    （`*_with_unhealthy_claim`），不再报 stall/timeout 伪 ready。
  - psutil 不可用 → `owner_check.ok=None` → `degraded` + WARN（禁止伪造 ready）。
  - 端口 owner 不属 child 树（连续 2 次）→ `dev_bringup(port_owner_mismatch)`。
  - 桥口不参与 owner 核对（共享桥可能属他实例）。
  - child 主体：`dev.wait()` 返回码非 0 → `state.fail('dev_bringup...')` + 非零返回；
    早退路径错误前缀统一为 `dev_bringup`。
- **HSG（S4）**：
  - `EUREKA_HSG_DISABLE=1` → `hsg.status=disabled`（不 spawn/不 attach；`ready_status` 接受 disabled；
    `evaluate_state_health().healthy` 在 disabled 时只看 core）。
  - 默认 8779  occupancy 语义保留：attach 或显式 `unavailable/failed`
    （`port_occupied_unhealthy`）；HSG 失败只降级 state（dev 仍 ready），不写成 dev failed。
  - `finalize_hsg` 对 disabled 直通返回，不重写。
- 保留：默认 detached、`--foreground`、`--status`、`--stop`、`--force/--replace`、异常/信号 finally、
  热路径不 netstat（owner 检查用 psutil）、代码级 deadline、只按自起 PID 树清理。

## 4. 测试与 F40/F41 证据

**唯一入口**：`python test_reports/_harness/test_entry_adapter.py`（4 case 同轮，whole=120s，
未使用超墙审批）。**F41 最终运行目录**：
`test_reports/start_dev/w4/evidence/a2_20261120T055635Z_f41/`

**F41 metering**：4 个探针均经 `a2_common.case_main` 写合法 `case_result.json`
（env `TEST_WALL_CASE_RESULT_FILE`；含 `status/case_verdict` 四值、`case_id`、`recompute`、
`key_assertions`）。适配器 `result.json` 的 `case_verdict` 均非 null、`verdict_conflict=false`。

| case | 状态 | adapter_status | case_verdict | wall | case_result.json |
|---|---|---|---|---|---|
| `01_probe_a2_static.py` | **PASS** | PASS | PASS | 1.082s | `a2_20261120T055635Z_f41/01_probe_a2_static.py/case_result.json` |
| `02_probe_a2_provider.py` | **PASS** | PASS | PASS | 4.747s | `.../02_probe_a2_provider.py/case_result.json` |
| `03_probe_a2_child_ready.py` | **PASS** | PASS | PASS | 17.843s | `.../03_probe_a2_child_ready.py/case_result.json` |
| `04_probe_a2_hsg.py` | **PASS** | PASS | PASS | 0.551s | `.../04_probe_a2_hsg.py/case_result.json` |

- `summary.json`：`counts={"PASS":4,"FAIL":0,"BLOCKED":0,"UNDECIDABLE":0,"STALL":0,"TIMEOUT":0}`，
  `exit_code=0`，`total_wall≈24.30s`；各 case `orphans=[]`。
- **程序性说明（诚实）**：首次调用误用 `--whole-timeout-s 300`，被审批门拒绝
  （`a2_20261120T051505Z_all`：4×BLOCKED、未 spawn、exit 2）；随后 `whole=120s` 的两轮
  （`a2_20261120T051749Z_final`、`a2_20261120T055635Z_f41`）均为 PASS。前一轮缺 F41
  `case_result.json`（D 项 #1），本轮已补；旧 run 不覆盖、保留为历史。

### 4.1 红先证（8 条；反事实 → 正向）

复算命令（均在工程根）：

```powershell
python test_reports/start_dev/w4/a2/probe_a2_provider.py
python test_reports/start_dev/w4/a2/probe_a2_child_ready.py
python test_reports/start_dev/w4/a2/probe_a2_hsg.py
python test_reports/start_dev/w4/a2/probe_a2_static.py
```

> 直跑（非适配器）时探针把同构 `case_result.json` 写到 `test_reports/start_dev/w4/a2/out/case_result_direct_<id>.json`（`source=direct`）；
> 正式证据以 `a2_20261120T055635Z_f41/<case>/case_result.json`（`source=adapter`）为准。
> **D 复算复核（本轮）**：`probe_a2_provider.py` 与 `probe_a2_child_ready.py` 已重跑，
> `RED_CONFIRMED`（provider 3 条 + exit0-unhealthy + ready-claim-stall）仍成立。

| # | 项 | 反事实（RED，expect AssertionError） | 正向（GREEN） |
|---|---|---|---|
| 1 | provider 分类 | 旧快照源码不含 `'reason': 'provider_absent'` → 断言存在即失败 | 新源码含；空 key 默认/`--require-provider` → rc=1、`reason=provider_absent`、`provider.status=absent` |
| 2 | `--allow-no-provider` | 旧快照不含该 flag → 断言存在即失败 | 新 `--help` 含；空 key + flag + STOP → rc=0、`provider.status=absent_by_opt_in` |
| 3 | 旧默认降级 | 旧快照仍含 `provider_status = 'absent'` 降级分支 → 断言不存在即失败 | 新源码无该分支；malformed/缺条目/baseURL 非法 → `provider_config_invalid` |
| 4 | exit0-unhealthy | 旧 `_wait_child_ready` 返回 `reason=child_exited` → 断言 `dev_bringup` 失败 | 新返回 `failed/dev_bringup`、`child_exit_code=0` |
| 5 | ready-claim unhealthy past stall | 旧返回 `reason=no_progress_2s`（stall）→ 断言 `dev_bringup` 失败 | 新返回 `failed/dev_bringup`、detail `no_progress_2s_with_unhealthy_claim` |
| 6 | owner 核对不可用 | 旧无 owner 检查，直接 `ready` → 断言 `degraded` 失败 | 新返回 `degraded`、`owner_check_status=unavailable`（`owner_check.ok=None`）+ WARN |
| 7 | owner 不属 child 树 | 旧直接 `ready` → 断言 `failed` 失败 | 新返回 `failed/dev_bringup`、detail `port_owner_mismatch` |
| 8 | HSG disabled 健康语义 | 旧 `evaluate_state_health(disabled).healthy=False` → 断言 `True` 失败 | 新 `core_healthy=True` 时 `healthy=True`（只看 core）；hsg ready 但 summary down → `healthy=False` |

红先证逐条输出见 `a2_20261120T055635Z_f41/{provider_probe.json,child_ready_probe.json,hsg_probe.json}`
与各 case `stdout.log`（含 `RED_CONFIRMED ...` 行）。

### 4.2 无 spawn 证据（provider fail-closed）

`provider_probe.json` 记录：
- 8 个 provider 场景前后：**实例端口 5248/9408/23408/23409 均未监听**；
- 共享面 owner 前后一致 `{5232:5160, 9392:22648, 23392:22648, 8770:23188, 23336:10508, 8779:11108}`；
- 每个 fail-closed case 均**无 `start_dev_state.json`**（child 未起），只落父结果；
- 假 key 未出现在父结果（断言 `FAKE_KEY not in parent_result`）。

## 5. 受保护共享面（未受影响）

测试前后 owner（psutil LISTEN）一致，且进程 create_time 均为 11-19/11-20（非 PID 复用）：

| 面 | owner pid | 结论 |
|---|---|---|
| dev-59 vite 5232 | 5160 | 未变（ctime 2026-11-19T17:58:38） |
| dev-59 cdp 9392 / api 23392 | 22648 | 未变（ctime 2026-11-19T17:58:47） |
| 共享桥 8770 | 23188 | 未变（ctime 2026-11-19T17:57:50） |
| 共享核 23336 | 10508 | 未变（ctime 2026-11-19T17:57:47） |
| HSG 8779 | 11108 | 未变（ctime 2026-11-20T10:51:44） |
| Cherry 23333 | 无监听 | 测试前即无监听，未变 |

- 未启停/未重启任何共享面；未按名/端口模糊杀；未使用 offset 59/71/72/74，仅 75 端口谱 + 自管 tag。

## 6. 残余 / 未闭合（如实）

| 项 | 四值 | 说明 |
|---|---|---|
| 真实 provider 下 detached/foreground 完整启动（含 owner 检查正向通过、HSG disable 真实运行） | **UNDECIDABLE / BLOCKED** | 本机 `Cherry-deepseek.options.apiKey` 实测 len=0；**未伪造**。真实 dev 启动预期 `BLOCKED(provider_absent)`，本轮不执行真实 dev（避免无谓 spawn），故 owner-check 的**真实 dev 正向路径**未活测。 |
| 无 psutil 环境下的降级路径 | **UNDECIDABLE** | 以单元级 monkeypatch（`_child_tree_pids→None`）证明 `degraded` 语义；未在真正缺 psutil 的解释器上运行。 |
| 真实 dev 的 stall/exit0 故障注入 | **UNDECIDABLE** | 以自起 dummy child + 合成 state 完成判据验证（不碰共享面）；未对真实 dev 注入。 |
| 旧 V1 探针 `test_reports/start_dev/w4/probe_require_provider.py` 的期望 | 集成提示 | 其期望 `--require-provider` 后写 `start_dev_state.json(status=failed)`；新语义在 **spawn 前**失败、只落父结果，不再写 child state。属有意的 fail-closed 变更，需由组 lead 统一切换到 a2 口径（本叶未改非 A 文件）。 |
| `EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT` 的 `phase` 字段 | 已说明 | `run_foreground` 收尾 `finish()` 会将 `phase` 置 `done`；稳定可见字段为 `status=stopped` + `stop_reason=test_stop_after_preflight`（不伪称保留 `phase`）。 |
| 自管测试残留 | 已知、非共享 | 探针在 `test_reports/instances/a2-*` 落了自管父结果；未清理（避免误删非本任务历史数据），不属共享面。 |
| 独立复核 | 待办 | 本报告为叶交付，**不是闭合声明**；需 Lane D 盲复核 + lead 集成 + 人类裁决。 |

## 7. 接续入口

- 代码：`D:\eureka_agent\start_dev.py`（hash `8ACE927C...`）。
- 复跑验证：先 `python test_reports/start_dev/w4/a2/make_fixtures.py` 重建夹具，再按 §4 命令经 F40 适配器运行。
- 回退：若 lead/人类判定失败 → 用 `test_reports/start_dev/w4/freeze/start_dev.2904...py`
  覆盖 `start_dev.py`，并把 `FREEZE.json` 的 `sha256/bytes/snapshot` 回写为旧值（`previous_sha256` 已有记录）。
