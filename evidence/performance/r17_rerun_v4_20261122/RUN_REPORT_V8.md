# RUN_REPORT_V8 — R17-RERUN-V4 leaf UD-SAMPLE

> fresh userData + 新栈 + P0/smoke + completed 桶 + 条件 n21。**不宣称产品闭合。** 仅 harness live-test 证据。
> 人类已授权 fresh userData（旧目录归档不删）与 main F1 已落地（`EurekaAgentService.ts` 行 1359-1390，sha `4f45ce08…62bc7`，tsgo rc=0）。

## 环境（全程）
`EUREKA_LEASE_TTL_MS=180000` · `EUREKA_EXEC_CONFIG` 与 `EUREKA_KERNEL_CONFIG_PATH` → `…\kernel-data-70\kernel_config_70.json` · `EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000` · `TASK_MAX_DEPTH=3` · `MAX_TOOL_ROUNDS=12` · `MAX_MODEL_CALLS=16` · `R17_OFFSET=70` · `R17_INSTANCE_TAG=dev-70`。
实例：vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342。

## A) fresh userData（归档不删）
- 旧目录 MOVED（`shutil.move`，禁删）：
  - `userData-70` → `userData-70.archived-20261122T234419`（263704 files / 3742.2 MB，verified）
  - `kernel-data-70` → `kernel-data-70.archived-20261122T234419`（8 files / 44.4 MB，verified）
  - 证据 `_harness/fresh_v8_archive.json`。
- Re-provision（`provision_arm_r17.py --arm clean`）：**PROVISIONED**，sessions 199→0，agents 1，junction `instances/dev-70/userData` → 新 `userData-70`（reused/verified），provision JSON 无 BLOCKED（`arms/clean/provision-70.json`）。
- provider/model：`read_provider_config` ok（Cherry-deepseek key 存在、baseURL 存在，models 含 `deepseek-flash`；密钥只读注入、不打印、不落盘）。agents.db eureka `model=deepseek:deepseek-flash` → **agent_model_bound 满足**（P0 preflight 复核）。
- 证据 `_harness/probe_provider_v8.py`、`probe_model_bind_v8.py`。

## B) 起栈 + 就绪 + 3 分钟 CDP 稳定
- 序：`kernel_launcher_r17.py --arm clean` → `run_r17.py --arm clean --start-bridge` → `launch_dev70_r17.py --arm clean`（经 V4 `restart_instance` 审计路径）→ **READY**。
- 就绪：kernel `/healthz` ready + offset 70；`/session` 200；bridge kernelChannel=up→23342；CDP `/json/version`/`/json/list #/agents`；avail≥6144；readiness checks 全 true。
- **3 分钟有界观察（12×15s）**：**CDP 失败 0，kernel respawn 0**（PID 恒定 50948）。fresh 后显著改善。
- 证据 `runs/_BOOT_V8/{boot.json,readiness.json,observation_3min.json}`。

## C) completed 桶（KPI 语义，人类裁决）
- 实现（harness 改动，见 `CHANGES_COMPLETED_BUCKET_V8.md`）：
  - `v4_common.py`：`pre_stop_root_terminal_reason` / `natural_completion` 字段；`is_natural_completion`；`validate_sample` 最前置判 natural → `invalid(natural_completion)`；`classify_invalid` 映射。
  - `stop_pilot_r17.py`：pre-pause root truth terminal==`completed` → 早退 `invalid(natural_completion)`；`interrupted/cancelled/failed` 落回 root-stop。
  - `run_r17_root_n21_v4.py`：SUMMARY 单列 `natural_completion_n/cases`。
- 红先证（离线）`_harness/redfirst_completed_v4.py` → `redfirst_completed_v4.json`：**green 5 / red 4，all_ok=true**（completed→非 KPI、interrupted→仍 KPI、failed→非 natural、单标记消融证明非恒真；反事实断言均如期 AssertionError）。
- 实战计数（E，post-hoc 真值复核）：**natural_completion = 2**（S1-05 记录正确；S2-01 因终端写延迟记 selfcheck_failed，post-hoc 证实 completed）。

## D) REAL-POINTER-P0 3 smoke
- `runs/P0_SMOKE_V8/**`（见 `REPORT_D.md`）：真实指针落点 **2/3**（S1-01 interrupted 干净；S1-03 指针落点+flip、终端 completed；S1-02 tree_short 观测未成立）≥2/3 → 继续 E。

## E) F1 smoke 8
- `runs/R17_F1_SMOKE8/**`（见 `F1_SMOKE8.md`）：**valid 5/8**；natural 2；tree_short 1。
- **F1 验证（重点）**：interrupted → root record + DOM flip **5/5**；**`invalid(dom_flip_missing)=0`**；identity 0.0ms/例；t_ui_basis=state:cancelled。
- 计数：valid 5 / natural_completion 2 / tree_short 1；invalid_by_class: natural_completion 1, tree_short_model 1, selfcheck_failed 1；product_anomaly 0。
- **决策：valid 5/8 < 6 → 按 brief 停手报阻断（逐类计数）；未运行 n21。**

## F) 条件 n21
- **NOT RUN** —— E 门（valid≥6/8）未达。
- 若要继续：62.5% valid 率下 21 valid 约需 ~34 次尝试，落在 60 次预算内 → 是否授权 n21 / 先修 tree_short 与终端写延迟，属人类裁决。

## 四值归并（本次 session）
- n21：`NOT RUN`（E 门未达）。
- E 门判定：`UNDECIDABLE(insufficient_valid_samples)`（valid 5 < 6；非产品红，非 BLOCKED）。
- F1 目标：正面（interrupted flip 5/5，flip 缺口 0）；**不构成产品闭合**。

## G) 清理
- 精确 own start_dev PID 树 kill（root 424，含 vite/electron/kernel+guardian/bridge+guard/own-HSG 8779）。**six ports 5243/9403/23403/23404/8781/23342 FREE**；shared 23336/8770/23333/4096 未变；dev-77/dev-59 未触；residue=0。
- `runs/_CLEANUP_V8/CLEANUP_V8.json`（verdict PASS）；arms/clean/cleanup_v8.json（非覆盖副本）。
- **归档目录与数据未删除**（两 archived 目录 + 新 userData-70/kernel-data-70 全在）。
- `OFFSET_REGISTRY.md` 追加 release 行。

## 证据路径
- harness：`test_reports/r17_rerun_v4_20261122/_harness/{archive_userdata_v8.py,fresh_v8_archive.json,probe_provider_v8.py,probe_model_bind_v8.py,boot_observe_v8.py,redfirst_completed_v4.py,redfirst_completed_v4.json,analyze_samples_v8.py,probe_truth_*.py,cleanup_v8.py,cleanup_tree_v8.py,append_registry_v8.py,backup_v8/}`
- 改动：`v4_common.py`、`stop_pilot_r17.py`、`run_r17_root_n21_v4.py`（原文件备份于 `_harness/backup_v8/`）；变更档 `CHANGES_COMPLETED_BUCKET_V8.md`。
- runs：`runs/_BOOT_V8/**`、`runs/P0_SMOKE_V8/**`、`runs/R17_F1_SMOKE8/**`、`runs/_CLEANUP_V8/**`。

## 未闭合 / 不确定项（显式）
1. n21 未跑（E 门 valid 5<6）。
2. S2-01（E）与 S1-03（D）的 completed 终端 append 晚于 16s 测量窗（`EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000` 允许高达 120s）→ instrument 记 selfcheck_failed，post-hoc 为completed。属仪器时窗与写延迟不一致，未改仪器时窗（brief C 只要求 pre-stop 读）。
3. tree_short（D S1-02 / E S1-06）：cluster 树未达 ≥10 / 标签未渲染 / root 未解析，属观测未成立 transient，未归因为产品缺陷（无证据）。
4. task_id：本轮为主线程内联执行（非 task 工具拉起），无 subagent task_id。
