# GROUP_REPORT V2 — startup 无痛启动 + R17 启动器（组级整合/残差）

> 组 lead：`startup-remediation-middle-2`（单一写权，仅 `start_dev.py`）。
> 本报告是**组级整合与残差包**，不是整体闭合；最终验收归主线程/人类，独立复核见
> `INDEPENDENT_REVIEW_V2.md`。V1 收口包已 `SUPERSEDED`。
> 变更档 = `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`；
> 契约 = `GROUP_CONTRACT_V2.md`。

## 1. 组级交付物与冻结

| 项 | 值 |
|---|---|
| `start_dev.py` | 145102 B / `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757`（mtime 2026-11-20T13:17:19+08:00） |
| `STARTUP.md` | 37841 B / `7F1117B64A53AF003B5199C89414106C8864A9CC1F460213D2EF651027116AD3` |
| `launch_dev70_r17.py` | 35242 B / `CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778` |
| `provision_arm_r17.py` | 22135 B / `42BE500857C6DDCB5BF55E73E86428AC7977F065365C1436D8226F996D01DE8C` |
| `run_r17.py` | 105442 B / `6F6B4CCA0D510F1C26231DE47A551AE2DC4AC63D109986CFD17D31EE6D951FFA` |
| `kernel_launcher_r17.py` | 12949 B / `2AF3DE38F37F38932442FE17A638410F6BC6F48D68ADEB3F9A380F9754924345` |
| `shared_infra_r17.py` | 7370 B / `5771A218812BDC65711B4099326249304C3598BCE7BBAB3EA29FDAF1342491EE` |
| FREEZE | `freeze/FREEZE.json` sha `8ACE...`；快照 `start_dev.8ACE...py` 与当前逐字一致；owner 不变 |

回滚基线：`start_dev.py` = `freeze/start_dev.2904B74F...CD8F.py`；R17 四文件 = GROUP_CONTRACT_V2 §1。

## 2. 子叶与 task_id

| Lane | subagent_type | actual task_id | 状态 |
|---|---|---|---|
| A start-dev-owner | general | `ses_e08a4c0bcffessoviWzUNSOEzA` | 完成（F41 证据已补齐） |
| B launcher-owner | general | `ses_e08a49a3effewfYhxPn6mmEkI1` | 完成（含跨叶 launch json 续接） |
| C harness-owner | general | `ses_e08a4710affeMEtkHvWBMFnaq5` | 完成 |
| D independent-verifier | general | `ses_e088abbabffeLtZm6dEKN5E2xU` | 完成（阻断 0；不复写整体 PASS） |

## 3. 行为结果（四值）

| 能力 | 结果 | 关键证据 |
|---|---|---|
| provider 默认 fail-closed（空 key） | **PASS** | `start_dev.py --require-provider --json`（offset 75）→ `status=failed / reason=provider_absent`，0.5s，无 spawn；`a2_20261120T055635Z_f41/02_*` |
| `--allow-no-provider` 显式诊断 | **PASS（语义）** | 与 `--require-provider` 冲突 rc=2；STOP_AFTER_PREFLIGHT 下 `absent_by_opt_in` 可见；真实 UI 活测 `UNDECIDABLE`（不碰共享面） |
| detached exit=0 + 不健康 → `dev_bringup` | **PASS（合成/钩子）** | `a2_.../03_probe_a2_child_ready.py`；真实 dev 活测 `UNDECIDABLE`（provider 空） |
| HSG 占用/失败/禁用可见 | **PASS（单元）** | `a2_.../04_probe_a2_hsg.py`；HSG live `UNDECIDABLE` |
| R17 cache 目标对齐（23408/23409） | **PASS** | 组级 preflight 75：`api_config_cache.ok=true`、`after_port=23408`、apiKey len 不变（未打印）；B `b2_resume_*` |
| per-offset userData/kernel-data/junction | **PASS** | `arms/clean/userData-{75,76}`、`kernel-data-{75,76}`；`dev-75/76` junction realpath 正确 |
| reconcile 20s/10 | **PASS** | 组级 preflight 75 输出 `20000/10`；env 覆盖 25000/11（B） |
| 真实 launch（provider 空） | **BLOCKED(provider_absent)** | 组级实跑：`spawned=false`，无 start_dev/dev 新进程/端口；B `provider_absent` case |
| R17 infra 8781/23342 未起 | **BLOCKED(infra_absent)** | 组级 preflight 75：`blockers=[dedicated_bridge_not_healthy, isolated_kernel_not_ready]`，pre 证据完整 |
| offset 76 | **BLOCKED(instance_port_not_bindable:9409)** | 外部 `FlClash` 源端口 9409；未杀、未改端口（D 证据 `off76_launch_blocked_76.json`） |
| 23407 外线 | **PASS（只读观察）** | preflight `forbidden_23407.owners=[] / instance_busy=false`；不杀 |

F40 证据：
- A：`test_reports/start_dev/w4/evidence/a2_20261120T055635Z_f41/`（PASS 4，exit 0，wall≈24.3s，
  4/4 `case_result.json`）。
- B：`test_reports/r17/arms/clean/f40/b2_resume_20261120T133358/`（PASS 8，exit 0，wall≈88.9s）。
- C：`test_reports/r17/instance_env/f40_*`（archive / red 7 / green core 6 / port / kernel / shared / preflight）。
- D：`test_reports/start_dev/w4/verify_v2/**`。

## 4. detached / foreground 集成

- launcher 启动命令 = `[python, start_dev.py, --foreground, --require-provider, --no-kill]`，
  `creationflags=0x08000000`（`(flags & DETACHED_PROCESS)==0`）；记录 `start_dev_pid`、
  `start_dev_parent`、`dev_pid`、端口 owner；cleanup 只用记录 PID 树。
- 合成 child：parent 关系 + recorded-tree 清理 PASS（B）。
- 真实 start_dev 子进程路径：provider 空时在 spawn 前 `BLOCKED(provider_absent)`，故真实
  parent/PID/owner 正向路径 = `UNDECIDABLE`（不伪造）。

## 5. 共享面未受影响（组级前后快照）

`5232=[5160]`、`9392=[22648]`、`23392=[22648]`、`8770=[23188]`、`23336=[10508]`、
`8779=[11108]`、`23333=[]`、`23407=[]`、`4096=[]`；R17 `8781/8782/23342/23343` 全程无监听。
未启停/重启共享核、共享桥、HSG、Cherry 或 dev-59；未按名/端口模糊杀。

## 6. 磁盘/日志

- `arms/clean/logs/dev70_stdout.log` 724,432,893 B（sha256 `CDB9D4E4...AAF8`）→
  `dev70_stdout.log.zip` 27,873,823 B（sha256 `A3FFEA29...F991`）；zip `testzip=None`、
  解压 readback bytes/sha 与原始一致；**先验证后删原件**。manifest =
  `test_reports/r17/instance_env/archive_manifest.json`。
- D free：归档前 2985MB → 归档后 3918MB（其后外部释放至 ≈24GB）；结构门 3072MB 生效。

## 7. 独立复核（Lane D）

- 12 项复核：**0 阻断、0 产品级 FAIL**；初始 2 个阻断（V1 文档口径、A F41 case_result）
  已复核关闭。
- 保留警示：76 dedicated 8782/23343 需调用方 env（不自动派生）；部分红先证偏弱
  （B reconcile / C preflight-infra / kernel-ready）；C port green 贴近 30s stall；
  `arms/clean/userData-75|76` cache 携带旧 42 字符 apiKey（未进证据、未打印）；
  B owner-drift schema 混排键。
- D 明确：不写整体 PASS、不替主张者闭合。

## 8. 组级整合发现（流程偏差，已处置）

- **dev-73 泄漏（A 叶 live 诊断）**：2026-11-20 13:51 Lane A 的 `--allow-no-provider` 活测实际
  启动了真实 `dev-73`（offset 73，vite 5246 / api 23406 / cdp 9406），并**只读 attach**
  共享桥 8770(23188)、共享核 23336(10508)、HSG 8779(11108)；父进程已退出，成为孤儿。
  组 lead 于 14:01 用记录状态执行 `start_dev.py --stop`（offset 73）：
  `status=stopped`、`ports_released=true`、killed=[13144,27676]；共享面 owner 前后不变，
  未重启/未杀共享核/桥/HSG。**残余**：发生了一次共享面只读 attach 与 dev-73 userData/日志
  写入（未注入提示词、未改 shared truth DB 结构）；A 报告中「未触碰共享面」应更正为
  「未重启/未杀；曾只读 attach」。
- **dev-71 遗留（非本组）**：pid 27316（offset 71，`--legacy-kernel --foreground`，13:00 启动）
  仍存活并持有 23404；属前序（已 cancelled）中层遗留，本组未启动、未杀、未接管。
- **dev-59（pid 24292）**：合法实例，未触碰。

## 9. 残差（如实）

- `UNDECIDABLE`：真实 provider/dev 全链路（key 为空）；真实 owner 正向路径；HSG live；
  detached exit0-unhealthy 真实注入（仅合成/钩子）。
- `BLOCKED`：offset 76（外部 9409）；R17 dedicated 8781/23342 未起（未自起，资源/共享纪律）。
- dev-73 共享 attach 侧效应（见 §8）；dev-71 遗留进程（非本组）。
- 风险：offset 75 cdp 9408 有外部瞬时 ESTABLISHED 风险，live 前须重跑 preflight；
  76 dedicated 端口需显式 env；旧 `arms/clean/userData`/`kernel-data` 未迁移（历史证据保留）。
- 旧 offset-70 自测（`fixture_arm_selftest.py`）仍按 legacy userData 断言，未改（非本任务写面）。
- G2：主线程 closeout 待办（本组不写 `current-note.md`）。

## 10. 闭合边界

本报告只声明 **组级交付与整合结果**：A/B/C 叶完成、D 独立复核 0 阻断、共享面未受影响。
**不声明**产品/全局/S5 闭合；真实 provider/HSG/76 等 `BLOCKED/UNDECIDABLE` 不折算为 PASS。
最终人类验收与 G2 归主线程。
