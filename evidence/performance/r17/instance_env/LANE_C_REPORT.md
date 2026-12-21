---
timestamp: "2026-11-20 13:25:00"
issue_id: "模块0-20261120-02-C"
status: "修复中"
related_files:
  - "d:/eureka_agent/test_reports/r17/_harness/provision_arm_r17.py"
  - "d:/eureka_agent/test_reports/r17/_harness/kernel_launcher_r17.py"
  - "d:/eureka_agent/test_reports/r17/_harness/run_r17.py"
  - "d:/eureka_agent/test_reports/r17/_harness/shared_infra_r17.py"
  - "d:/eureka_agent/test_reports/r17/instance_env/archive_dev_log.py"
  - "d:/eureka_agent/test_reports/r17/instance_env/lane_c_checks.py"
  - "d:/eureka_agent/test_reports/r17/instance_env/archive_manifest.json"
  - "d:/eureka_agent/test_reports/r17/instance_env/code_hash.json"
  - "d:/eureka_agent/test_reports/r17/instance_env/baseline_owners.json"
  - "d:/eureka_agent/test_reports/r17/instance_env/final_evidence.json"
affected_modules: ["模块0"]
---

# Lane C（harness-owner）交付报告

> 角色：startup-remediation group / Lane C 叶。**不自签闭合**；本报告是 Lane C 的证据与残余清单，
> 供组 lead 与 Lane D 独立复核。未写 `current-note.md`，未改 `start_dev.py` /
> `launch_dev70_r17.py` / `public/` / `.eureka/**`。
> 变更档沿用 `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`
> （Lane C 章节）；本文件是 C 的第二落点与可复算证据索引。

## 1. 改了哪些文件（最终 sha256 / bytes）

| 文件 | bytes | sha256 |
|---|---:|---|
| `test_reports/r17/_harness/provision_arm_r17.py` | 22135 | `42BE500857C6DDCB5BF55E73E86428AC7977F065365C1436D8226F996D01DE8C` |
| `test_reports/r17/_harness/kernel_launcher_r17.py` | 12949 | `2AF3DE38F37F38932442FE17A638410F6BC6F48D68ADEB3F9A380F9754924345` |
| `test_reports/r17/_harness/run_r17.py` | 105442 | `6F6B4CCA0D510F1C26231DE47A551AE2DC4AC63D109986CFD17D31EE6D951FFA` |
| `test_reports/r17/_harness/shared_infra_r17.py` | 7370 | `5771A218812BDC65711B4099326249304C3598BCE7BBAB3EA29FDAF1342491EE` |
| `test_reports/r17/instance_env/archive_dev_log.py` | 7681 | `20303C98DDF7F8EBD89A9CE8D04E7A4A1E4D24CC3C554770569F5304B79AAB2B` |
| `test_reports/r17/instance_env/lane_c_checks.py` | 34889 | `003E9F079A304C435705BFE2E521A8ADDDBD231623D23AF17E7B3E8F7523C51F` |

机器可读版本：`test_reports/r17/instance_env/code_hash.json`（`py_compile` 全部 OK，`stale_hits={}`）。

**回滚基线**（GROUP_CONTRACT_V2 §1；本任务开工前实测）：

| 文件 | bytes | sha256 |
|---|---:|---|
| `provision_arm_r17.py` | 19116 | `4520511BC707BB10936B98104033666421684A0E6C23B94C1197B3005CCF573E` |
| `run_r17.py` | 98892 | `24FF5BC47FB4E837B4F9A71E8C450CB71875E2303EA14E7FB2DB19BB50F89777` |
| `shared_infra_r17.py` | 5709 | `144CD90DE041B5FD9CBDCD2A064529B5FB70439E7352D122AEA3CF2349564C53` |
| `kernel_launcher_r17.py` | 9984 | `97BF72CCA255091630D6B699189F6EF733FE1C52EB0809F274AAFE16B49134AF` |

回滚时只删本任务新建的 `arms/clean/userData-75/76`、`kernel-data-75/76`、
`instances/dev-75/76`、`provision-75/76.json` 及其 gate/log；**不删**旧
`arms/clean/userData`、`arms/clean/kernel-data`、旧 `provision.json`、旧日志 zip。

## 2. per-offset 路径契约（最终形）

```
userData   := ${R17_USER_DATA_DIR}   | test_reports/r17/arms/<arm>/userData-<offset>
kernelData := ${R17_KERNEL_DATA}     | test_reports/r17/arms/<arm>/kernel-data-<offset>
instance   := test_reports/instances/<R17_INSTANCE_TAG=dev-<offset>>/userData
              -> junction -> userData（provision 与 launcher 同一公式）
api cache  := <userData>/api-server-config-cache.json（port=api, host=127.0.0.1；
              其余字段逐字保留，apiKey 从不打印）
gate       := arms/<arm>/gate/kernel_launch_<offset>.json
              arms/<arm>/gate/launch_dev70_<offset>.json（legacy launch_dev70.json 仅作兼容回退）
              arms/<arm>/preflight_<offset>.json
              arms/<arm>/state_r17_<offset>.json
              arms/<arm>/provision-<offset>.json
logs       := arms/<arm>/logs/dev70_stdout_<offset>.log（默认 256MB 上限，超出改名为
              dev70_stdout_<offset>.log.old.<stamp>，不删除证据）
              arms/<arm>/logs/bridge_stderr_<bridgePort>.log 等
kernel     := arms/<arm>/kernel-data-<offset>/kernel_config_<offset>.json
              .../kernel_pid_<offset>.json
              .../logs/kernel_r155f_<offset>.log / .json
ports 75   := vite 5248 / cdp 9408 / api 23408 / api+1 23409 / bridge 8781 / kernel 23342
ports 76   := vite 5249 / cdp 9409 / api 23409 / api+1 23410 / bridge 8782 / kernel 23343
```

关键实现：

- `provision_arm_r17.py`：`arm_user_data_dir()/arm_kernel_data_dir()` 支持 env 覆盖；默认
  per-offset；`legacy_arm_dir_refused` 硬拒旧 `userData`/`kernel-data` 名；D free 门
  `R17_DISK_GATE_MB=3072`；输出含 `offset/path_contract/ports/disk`；证据写
  `provision-<offset>.json`，不覆盖旧 `provision.json`。
- `kernel_launcher_r17.py`：DATA/LOG/CFG/PID/LAUNCH/BLOCKED/CLEANUP 全部按 offset；
  `provider_presentation()` 如实输出 `provider_key_injected=false` / `provider_status=absent`；
  空 key 捕获 `ProviderCredentialAbsent` 后 `provider=None` + `EUREKA_PROVIDER_ABSENT=1`，
  仍可 READY；启动前先写 `status=starting` 的 PID 记录，start 超时也能用 `--stop` 精确清理。
- `run_r17.py`：`R17_OFFSET` 驱动 userData/kernel-data/state/preflight/gate/log/ports；
  preflight 增加 D free 门、五口 owner、`external_record`（23407 只读）、paths；
  `dev_prelaunch` 打印 D free 与 userData；`rotate_dev_log()`；launch json 逐 offset
  （legacy 回退仅在 payload 的 `offset/instance_tag` 不冲突时接受）；residue 检测不再
  写死 `dev-70`。
- `shared_infra_r17.py`：仍然**没有** start/stop 实现；新增只读记录 HSG 8779、
  human Cherry 23333、dev-59（5232/9392/23392）、外线 23407；`--start/--stop` 继续
  `BLOCKED(shared_restart_forbidden)`。

## 3. H3：691MB 日志归档（证据保全）

原始文件：`test_reports/r17/arms/clean/logs/dev70_stdout.log`

- bytes：`724432893`
- mtime：`2026-11-20T11:36:09`
- sha256：`CDB9D4E423EB102AC8D8034A7FDD28275FA8FFCA18C67A68A4382E4E2C33AAF8`

归档：`test_reports/r17/arms/clean/logs/dev70_stdout.log.zip`

- bytes：`27873823`
- sha256：`A3FFEA29B3527BFCD6040DFED4EF6C91E784971D73EBFB9F99CCA930B655F991`
- `ZipFile.testzip()` = `None`；namelist = `["dev70_stdout.log"]`
- 解压流读回：bytes `724432893`，sha256 与原始完全一致
- **先验证可读、后删除原文件**；manifest：`test_reports/r17/instance_env/archive_manifest.json`
  （sha256 `F7F02097997EB731F4F2C9EDAE935B2D8CB41890A25E3A6F7104892995EEE1A1`）

D: free：

- 归档前：`2985 MB`
- 归档后（manifest）：`3918 MB`
- 最终快照：`16517 MB`（其他进程释放了额外空间，非本任务删除；`final_evidence.json`）

结构门 `R17_DISK_GATE_MB=3072` 已在 provision 与 preflight 双处生效；preflight 的
`disk` 段含 `free_mb/gate_mb/ok`。

日志上限/轮转：`run_r17.DEV_LOG_CAP_MB=256`；`rotate_dev_log()` 在启动前把超过上限的
`dev70_stdout_<offset>.log` 改名为 `.old.<stamp>`，不删除任何证据。旧 691MB 文件不会被
新 offset 追加（旧名与新名分离）。

## 4. F40 证据（唯一入口）与四值

所有正式执行均经 `test_reports/_harness/test_entry_adapter.py`；未有直跑探针作为证据。
单案 ≤120s、整轮 ≤120s（archive 使用 `--approved-overrun --approval-ref "GROUP_CONTRACT_V2 §7 whole<=300s"`，
实际 13.1s）、step/stall 30s、RSS ≤1GB、avail ≥6144MB。

| 测试 | F40 证据目录 | 四值 |
|---|---|---|
| 日志归档 | `test_reports/r17/instance_env/f40_archive/c_archive_dev_log` | PASS |
| red: per-offset | `test_reports/r17/instance_env/f40_red_final2/red_per_offset` | PASS |
| red: junction | `test_reports/r17/instance_env/f40_red_final2/red_junction` | PASS |
| red: port-occupied | `test_reports/r17/instance_env/f40_red_final2/red_port` | PASS |
| red: disk-archive | `test_reports/r17/instance_env/f40_red_final2/red_disk` | PASS |
| red: provider | `test_reports/r17/instance_env/f40_red_final2/red_provider` | PASS |
| red: singleton | `test_reports/r17/instance_env/f40_red_final2/red_singleton` | PASS |
| red: shared | `test_reports/r17/instance_env/f40_red_final2/red_shared` | PASS |
| per-offset userData/kernel-data | `test_reports/r17/instance_env/f40_green_core3/green_per_offset` | PASS |
| junction | `test_reports/r17/instance_env/f40_green_core3/green_junction` | PASS |
| singleton | `test_reports/r17/instance_env/f40_green_core3/green_singleton` | PASS |
| disk/archive | `test_reports/r17/instance_env/f40_green_core3/green_disk` | PASS |
| provider presentation | `test_reports/r17/instance_env/f40_green_core3/green_provider` | PASS |
| static/CODE_HASH | `test_reports/r17/instance_env/f40_shared_static_final/green_static` | PASS |
| port-occupied (provision+preflight) | `test_reports/r17/instance_env/f40_port/green_port` | PASS |
| kernel READY without key (23342) | `test_reports/r17/instance_env/f40_kernel/green_kernel_ready` | PASS |
| shared owners / refusal / status | `test_reports/r17/instance_env/f40_shared_static_final/green_shared` | PASS |
| preflight 75/76 layer classification | `test_reports/r17/instance_env/f40_preflight_infra2/green_preflight_infra` | PASS |
| static final (earlier, same code except shared_infra) | `test_reports/r17/instance_env/f40_static_final2/green_static_final2` | PASS |

聚合摘要：`f40_green_core3/summary.json` = 6 PASS / 0 FAIL；`f40_red_final2` = 7 PASS；
`f40_port` / `f40_kernel` / `f40_preflight_infra2` 各 1 PASS；`f40_shared_static_final`
= 2 PASS（shared-owners + static）。归档 run `f40_archive` = 1 PASS。

历史/中间证据说明：早期 `f40_red`（red_port 因 listen backlog=1 误判）与
`f40_green_core`（static 因遗留 `dev-70` 注释）各有一条 FAIL，均已修正并以
`f40_red_final2` / `f40_green_core3` 的 PASS 证据为准；旧目录保留作 partial 证据。

只读依赖快照：kernel-ready 在 `start_dev.py` = 145102 B /
`8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757`
（mtime 2026-11-20T13:17:19）上执行；其 `read_provider_config` 仍在空 key 时抛
`ProviderCredentialAbsent`。若 Lane A 后续再改该文件，需按同一 case 重跑一次。

## 5. 红先证（≥5，逐条）

统一复算方式（示例；每条都把 `<case>`/`<mode>` 替换为下表值）：

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\r17\instance_env\lane_c_checks.py `
  --script-arg=<case> --script-arg=<mode> `
  --case-id=<case>_<mode> --evidence-dir test_reports\r17\instance_env\recheck_<case>_<mode> `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 `
  --rss-limit-mb 1024 --avail-floor-mb 6144 --cwd D:\eureka_agent
```

| # | 红先证（反事实） | 正向（绿） | 复算 case/mode |
|---|---|---|---|
| 1 | legacy 公式对 75/76 给出**同一** `arms/clean/userData`；断言 `legacy75 != legacy76` 必抛 `AssertionError` | 实际 `userData-75 != userData-76`，cache port 23408/23409 | `per-offset-userdata red` / `per-offset-userdata green` |
| 2 | legacy junction 目标 `arms/clean/userData` `!=` `userData-75`；断言相等必抛 | `realpath(instances/dev-75/userData)==…/userData-75`，76 独立 | `junction red` / `junction green` |
| 3 | 自绑 23409 后 `port_open(23409)` 为 True；断言 `not observed` 必抛 | provision 75/76 均 `BLOCKED(arm_provision_instance_running:[23409])`；preflight 75 `instance_api_plus1_busy:23409`、76 `instance_port_busy:[23409]` | `port-occupied red` / `port-occupied green` |
| 4 | 用错误 sha `0*64` 校验真实 zip；断言 `verify.ok is True` 必抛 | manifest 的 zip testzip/entry bytes/entry sha 全部一致 | `disk-archive red` / `disk-archive green` |
| 5 | pre-fix 的 `provider_key_injected=True`；断言 absent 时该值为 True 必抛 | `provider_presentation(None)` → false/absent；实际 kernel READY 且 false/absent | `provider-presentation red` / `green` + `kernel-ready green` |
| 6 | 断言 `userData-75 == userData-76` 必抛 | 两目录不同、marker 分别 offset=75/76、cache 23408/23409 | `singleton red` / `singleton green` |
| 7 | `shared_infra --start` 返回 `ALLOWED` 的断言必抛 | 实际 `BLOCKED(shared_restart_forbidden)`，owners 稳定 | `shared-owners red` / `green` |

每条红先证在 F40 `case_result.json` 中都有 `red_proven: true` 与
`counterfactual` 字段；正向在对应 green `checks` 中逐项为 true。

## 6. 共享面 / 外线 owner 证据（未受影响）

基线：`test_reports/r17/instance_env/baseline_owners.json`（2026-11-20T13:17:43）
最终：`test_reports/r17/instance_env/final_evidence.json`（2026-11-20T13:24:51）

| 端口 | LISTEN owner（基线） | LISTEN owner（最终） | 结论 |
|---|---|---|---|
| 8770 共享桥 | 23188 | 23188 | 不变 |
| 23336 共享核 | 10508 | 10508 | 不变 |
| 8779 HSG | 11108 | 11108 | 不变 |
| 23333 Cherry | — | — | 不变（无监听） |
| 5232 dev-59 vite | 5160 | 5160 | 不变 |
| 9392 dev-59 cdp | 22648 | 22648 | 不变 |
| 23392 dev-59 api | 22648 | 22648 | 不变 |
| 23407 外线 | — | — | 未触碰；preflight 只读记录 |
| 4096 legacy | — | — | 未触碰 |

`shared_infra_r17.py --start` / `--stop` 均返回
`BLOCKED(shared_restart_forbidden)`；`f40_shared_static_final/green_shared` 的
`owners_stable=true`、`status_readable=true`（8770/23336/8779 owner 与基线一致）。
本任务没有启动/停止/杀过共享桥/共享核/HSG/Cherry/dev-59；R17 dedicated
8781/8782/23342/23343 只由本测试自起自停（kernel 23342 已按记录 PID
`taskkill /PID 32356 /T /F` 清理，`port_free=true`）。

## 7. 残余 / BLOCKED / UNDECIDABLE（如实）

1. **offset 76 preflight 当前 BLOCKED（端口，非本任务缺陷）**：
   `BLOCKED(instance_port_not_bindable:['9409'])`。原因：`FlClashCore.exe`（pid 21100）
   以 **源端口 9409** 建立 ESTABLISHED 外连；不是 LISTEN，但 Windows 下 bind 失败。
   **未杀、未改端口**；待外线释放后 76 才可 boot。证据：
   `f40_preflight_infra2/green_preflight_infra/case_result.json` 的
   `verdict76` 与 `external_9409_readonly`。
2. **offset 75 cdp 9408 的外部源端口风险**：最终快照中 `wetype_renderer.exe`
   （pid 15860）以源端口 9408 建立 ESTABLISHED；测试时 preflight 75 已通过（当时未占用），
   但 cdp 9408 的 bindability 会被外部瞬时占用。属于端口谱的**外部风险**，不得杀；
   建议 lead 在 live 前重跑 preflight。
3. **旧 `arms/clean/userData` 是另一个 live 实例（dev-71）的 junction 目标**：
   `instances/dev-71/userData` 与 `dev-74` 仍指向旧 `arms/clean/userData`；本任务只读、
   未迁移、未删除；`config.json` / cache / `provision.json` 的 sha256 前后完全一致。
4. **旧 offset-70 兼容调用点未改**：`fixture_arm_selftest.py` 等仍按 `arms/<arm>/userData`
   断言；默认 offset 70 现在走 `userData-70`。这属于 C 写面外的旧自测，未修改；
   若 lead 要求旧自测继续绿，需要单独授权/更新。
5. **Lane B 集成要求**：`run_r17` 读 `gate/launch_dev70_<offset>.json`，并保留
   legacy `launch_dev70.json` 的兼容回退（仅当 payload 的 `offset/instance_tag` 不冲突）。
   B 的 launcher 若仍写 legacy 名，需在 payload 里带 `offset`/`instance_tag`（建议 B 直接写
   per-offset 名，或读 `R17_LAUNCH_JSON` 环境变量）。这是给 lead/B 的契约要求，不在 C 写面。
6. **provider 真实 dev 未跑**：key 当前为空（len=0）。kernel launcher 在 23342 上
   无 key READY 已证 `provider_key_injected=false` / `provider_status=absent`；真实 dev
   `BLOCKED(provider_absent)` 的端到端路径属 Lane A/B 验收，本报告不伪造 PASS。
7. **一次证据卫生事故（已处置）**：早期 `singleton` 证据曾把 cache 的 `apiKey` 原样写入
   `case_result.json`/`stdout.log`；已立即从这两个文件 scrub，并把检查器改为只输出
   `enabled/port/host`。最终对 `test_reports/r17/instance_env/**` 全量搜索 apiKey
   明文前缀为 **0 命中**；`green_singleton` 重新跑出的证据不含 apiKey。Lane D 可复核。
8. **未写 `current-note.md`、未宣称整体闭合**；A/B/C/D/lead 的整合与人类裁决仍待完成。

## 8. 交付物索引

- 代码：见 §1 六个文件。
- 证据：`test_reports/r17/instance_env/**`（F40 run 目录、`archive_manifest.json`、
  `code_hash.json`、`baseline_owners.json`、`final_evidence.json`、本报告）。
- 数据：`arms/clean/userData-75/76`、`arms/clean/kernel-data-75/76`、
  `instances/dev-75/76`、`arms/clean/provision-75/76.json`、
  `arms/clean/gate/kernel_launch_75.json`、`kernel_pid_75.json`、kernel logs。
- 旧证据：`arms/clean/logs/dev70_stdout.log.zip`（原文件已按 §3 验证后归档删除）。
