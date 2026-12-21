# F701-a 子代理台账 / 证据索引

> 组级 lead 写；叶只读。`task_id` 逐字取自 task 工具返回结果。

## 台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| F701-a / G | — | general | 共享库 + 契约 selftest + 注册 + 作业卡 | （本中层自身会话） | 本文件 + `.trae/documents/20261121_模块0_R17双路径取证harness.md` | 双路径输出契约 v1 | 无（首建） | 进行中 |
| F701-a / L1 | [P1] | general | `r17add_case_p0.py` + manifest + `r17_add_r17_01/README.md` | `ses_e02653a9effei5syfyMSWZgD7i` | `test_reports/r17_add_r17_01/README.md` | 同组：双路径契约 v1 | 契约不变，重派同叶 | 已完成（静态） |
| F701-a / L2 | [P1] | general | `r17add_case_normal_stop.py` + `r17add_case_state_compare.py` + 2 manifest + `_02/_05` README | `ses_e026517e5ffergZXsfPYIMjt10` | `test_reports/r17_add_r17_02/README.md` / `_05/README.md` | 同组 | 契约不变，重派同叶 | 已完成（静态） |
| F701-a / L3 | [P1] | general | `r17add_case_hit_area.py` + `r17add_case_root_read.py` + 2 manifest + `_03/_04` README | `ses_e0264f1c1ffew6sVWpMDdZ95uA` | `test_reports/r17_add_r17_03/README.md` / `_04/README.md` | 同组 | 契约不变，重派同叶 | 已完成（静态） |
| F701-a / L4 | [P1] | general | `r17add_case_child_stop.py` + manifest + `_06/README.md`（recipe 优先） | `ses_e0264ca51ffe1o7EjaRfiY6EgQ` | `test_reports/r17_add_r17_06/README.md` | 同组 | 契约不变，重派同叶 | 已完成（静态） |

## 组级契约（冻结）

- 共享库：`_harness/r17add_lib.py`（单写者 = 本中层）。
- 输出契约：`pointer_mode / real_pointer / dom_click / 各自 verdict / basis`；DOM 不得升级 case PASS。
- 写面：叶只写各自 case/manifest/作业卡；不写 `r17add_lib.py`、`recipes.yaml`、`public/**`、`current-note.md`。
- 装置窗口：dev-77 是共享单页 → **活测只由本中层串行执行**，叶禁止真实运行。

## 证据（run-scoped）

- 运行根：`test_reports/r17_add_r17/runs/<utc>/`，每 case 一子目录。
- 冒烟：`test_reports/r17_add_r17/runs/<utc>/r17add-selftest/`（见 `_smoke/` 的早期直跑记录，非正式证据）。

| 时间（UTC） | recipe | 模式 | verdict | 证据 |
|---|---|---|---|---|
| 20261121T103144 | r17add_dual_path_contract | static | PASS | `runs/20261121T103144/r17add-selftest` |
| 20261121T103233 | r17add_cluster_hit_area | readonly | FAIL(caliber_drift) → 异常候选 | `runs/20261121T103233/r17add-hit-area`（+`ANOMALY.md`） |
| 20261121T103315 | r17add_p0_four_step_dual | real | UNDECIDABLE(tree_gate) → 仪器缺陷（ping 240 被拒） | `runs/20261121T103315/r17add-p0-real` |
| 20261121T103557 | r17add_p0_four_step_dual | real | UNDECIDABLE(step3 modal) → 目标已终态 | `runs/20261121T103557/r17add-p0-real` |
| 20261121T103902 | r17add_p0_four_step_dual | real | UNDECIDABLE(tree_gate) → 闸门过严 | `runs/20261121T103902/r17add-p0-real` |
| 20261121T104024 | r17add_p0_four_step_dual | real | **PASS** | `runs/20261121T104024/r17add-p0-real` |
| 20261121T104049 | r17add_p0_four_step_dual | dom | OBSERVED_ONLY（对照，不产生 PASS） | `runs/20261121T104049/r17add-p0-dom` |

## 仪器修正登记（非产品红）

1. `tree gate` 由 `nodeCount>=4` 放宽为 `>=2`（root + 至少 1 子）；P0 只需一个可终止的子节点，
   3 子全齐不是判据。
2. gate 窗口截断 → `UNDECIDABLE`（四步未进入，不判产品红）。
3. **bash `ping -n` 上限 180**：`ping -n 240` 被 `bash_not_allowed` 拒绝导致子代理秒完成；
   建树提示词统一改 `ping -n 180`。
4. 增加核侧「真忙」第二证据源 `_kernel_liveness`：DOM `running` 可能滞后核终态 ~1s，
   目标必须先过核侧未终态检查，否则 `UNDECIDABLE(target_not_live_busy)`。
5. `r17add_lib` 补 `snap`/`wait_until`/DB 读函数再导出（叶脚本用 `L.snap` 时曾缺失）。


## F701-a 统一端到端收口（2026-11-21，dev-77 新代码）

### A–E 结果（全部经 F40 `--mdlt-gate hard`，run-scoped）

| case | recipe / 模式 | verdict | 关键证据 |
|---|---|---|---|
| A | r17add_p0_four_step_dual / real | **PASS** | `test_reports/f701a/e2e_closeout_20261121/runs/A-20261121T113216/r17add-p0-real`：ownRect 65.39x74.78、hit polygon.inAnchor、四步 PASS、t_decide 页面时钟、核 interrupted（terminal_id/interrupt_id） |
| B | r17add_ui_normal_stop / real + panel open | **PASS** | `runs/B-20261121T113408/r17add-normal-stop`：pause_hit occluded=false、trusted 2、delta 7.8ms、核 interrupted |
| C | r17add_cluster_hit_area / four_step（v1.1.0） | **PASS** | `runs/C-20261121T113630/r17add-hit-area-fourstep`：ownRect 非0、四步 PASS、核 interrupted（delta ~21ms） |
| D | r17add_bridge_kernel_state / core | **PASS** | `runs/D-20261121T114529/`（term-first + state-core）：核/桥 /state 200、event/reason 一致、bridge status=confirmed、unknown 双方 404 |
| E | r17add_root_read_four_layer / ui_adopt | **PASS** | `runs/E-20261121T114746/r17add-root-read`：真实指针选项 trusted 2、detail 无 fetch-error、adopt /message 200 n=2 |

### harness 修正（本支线，非产品）

1. `r17add_case_p0.py`：**gate 前必须先开面板**（`[data-cluster-node]` 只在面板挂载时存在；面板关时 nodeCount 恒 0 → 假 UNDECIDABLE）。
2. `r17add_case_normal_stop.py`：+`--ensure-panel`（面板开场景）、+`--max-stop-ms`（默认 2000）、`t_decide` 改用页面时钟 `t_action`、新增 pause 中心 `elementFromPoint` 遮挡探针、`decide_stop` PASS 需 `terminal_delta_ms<=max` 且 reason!=completed；补 fast/slow GREEN。
3. `r17add_case_hit_area.py`：新增 `--mode four_step`（v1.1.0）——ownRect 非0 + 四步真实指针 + 核 interrupted；`--build-tree`；`_wait_progress` 修 stall（wait_until 无心跳）。
4. `r17add_case_state_compare.py`：新增 `--scope core`（核/桥 /state + unknown 404 + terminal 一致），normalise kernel(flat)/bridge(data.terminal)，补 core RED/GREEN。
5. `r17add_case_root_read.py`：新增 `--scope ui_adopt` + `--select-session` + `--select-root`（durable-only 会话先选侧栏再选根节点），adopt `/message` 探针；compact 卡无语义正文不算失败。
6. `r17add_lib.py`：+`http_json_status/kernel_state_raw/bridge_state_raw`（r17f_lib 把 4xx 折叠成 ERR，无法区分 404 与传输失败）。
7. manifest/registry：`r17add_cluster_hit_area` 1.0.0 → **1.1.0**（判据从 0x0 改为 ownRect 非0 + 四步）；`recipes.yaml` 同步 1.1.0。

### 仪器/环境事件

- **DOM stuck running 异常**（11:40–11:43）：核 `state=idle` 无 terminal、DOM 节点 running、“添加会话” disabled → 所有 `new_session` BLOCKED。证据见 `test_reports/f701a/e2e_closeout_20261121/ANOMALY_STUCK_RUNNING.md`。仅以 `Page.reload`（非栈重启）恢复：BEFORE running/disabled → AFTER succeeded/enabled。
- **kernel guardian churn**：本次窗口内 `/api/health.pid` 由 10668 → 30680 变化（多次），durable 账本未受影响；`/state` 不 adopt（设计），durable-only 会话 `/state` 404 且 `/message` 200。
- adapter：脚本 rc=4（UNDECIDABLE）仍被标 `adapter_status=FAIL`；按 B-106 以 `case_result.json` 为准。
\n
## F701-a 统一收口 · 第二轮（2026-11-21，后端工具调度修复后）

### 栈（只读核对）

- kernel 23349 LISTEN owner = **34812** = `/api/health.pid`（`healthy/ready`）
- bridge 8788 LISTEN owner = **35800** = `/healthz.pid`（`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23349`）
- vite 5250 / CDP 9410 / API 23410 owner = 17304 / 34184 / 34184
- 前端新代码：`[data-cluster-node]` ownRect=`65.39×74.78`（非 0）；panel 开时 pause 中心 `elementFromPoint`
  = `svg.lucide-circle-pause`（`occluded=false`）

### A–F 结果（F40 hard，独立 run）

| case | recipe / 模式 | verdict | 证据 |
|---|---|---|---|
| A | r17add_p0_four_step_dual / real | **PASS** | `runs/A-20261121T132021/r17add-p0-real`（panel_open_at_start=true；四步 PASS；核 interrupted seq5） |
| B | r17add_ui_normal_stop / real + panel open | **PASS** | `runs/B-20261121T132035/r17add-normal-stop`（occluded=false，trusted 2，delta **5.5ms**，interrupted） |
| C | r17add_cluster_hit_area / four_step v1.1.0 | **PASS** | `runs/C-20261121T132046/r17add-hit-area-fourstep`（ownRect 非0，四步，interrupted seq5） |
| D | r17add_bridge_kernel_state / core | **PASS** | `runs/D-20261121T132107/`（term-first+state-core；核/桥 200、event/reason 一致、unknown 404） |
| E | r17add_root_read_four_layer / ui_adopt | **PASS** | `runs/E-20261121T132124/r17add-root-read`（adopt 200 n=2，无 fetch-error） |
| **F** | **r17add_multi_task_parallel / UI** | **PASS** | `runs/F-20261121T132255/r17add-multi-task` |

**MDLT overall：A–F 6/6 PASS**（recipe 级；非产品 KPI）。

### F 事件序列（核真值，root `ses_fu6ygvjc7ypjbh4s7qwxo3eo`）

```
seq4 tool.call   task call_00_JMuDSd4…  (C1)
seq5 tool.call   task call_01_d2HQlj…  (C2)
seq6 tool.call   task call_02_hUDDH1…  (C3)
seq7 tool.result task call_00… ok=true
seq8 tool.result task call_01… ok=true
seq9 tool.result task call_02… ok=true
...  seq15 session.terminal reason=completed term_7c62ecd7…
```

判据：`task_calls=3`、`task_results=3`、逐 `tool_call_id` 配对成立、`max(call.seq)=6 < min(result.seq)=7`（同批先写）、
`session.terminal` 存在、DOM 四节点 `succeeded`（无 running）、「添加会话」前后均 enabled。
**上轮 stuck running 在本场景未复现。**

### harness 变更（仅测试面）

- 新增 `r17add_case_multi_task.py`（F）+ manifest `r17add_multi_task_parallel.md` + recipes 登记 1.0.0。
- `r17add_case_p0.py` 增加 `panel_open_at_start` 记录（A 的起始面板状态入证）。
- 其余 A–E 沿用上一轮已修 harness（无再改）。

### P5（child-stop n≥21）可执行命令（本轮**不跑**）

```powershell
# 一个批次（<=10 样本，<=110s），串行多批 -> 聚合
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --script-arg --out-dir --script-arg test_reports/f701a/p5_20261121/runs/b1/<case> `
  --script-arg --n --script-arg 10 `
  --script-arg --samples-file --script-arg test_reports/f701a/p5_20261121/samples.jsonl `
  --script-arg --batch-id --script-arg b1 `
  --case-id p5-b1 --evidence-dir test_reports/f701a/p5_20261121/runs/b1 `
  --case-timeout-s 110 --whole-timeout-s 120 --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md

# 收口（第三次或之后）
python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --out-dir test_reports/f701a/p5_20261121/finalize --finalize `
  --samples-file test_reports/f701a/p5_20261121/samples.jsonl
```

预计：单样本约 6–8s（建树另 ~3s/树）；21 valid ≈ **170–200s** ⇒ **2–3 批**（每批 ≤10 样本、≤110s），
严格串行；风险 = kernel guardian churn（重启后 runtime 会话丢失，`--finalize` 会报
`UNDECIDABLE(insufficient_valid_samples)`，不凑数）。**不得据本轮任何数据声称 `<300ms` 达标。**


## P5 child-stop n≥21（2026-11-21，dev-77）

### 终局

**FAIL** — `threshold_exceeded(p50=385.9ms, p95=951.2ms, threshold=300ms)`；
`valid_n=22`（36 samples，8 批串行），`identity` 22/22 ok，`t_main` 来源
`eureka:cluster-terminal.endedAt`；`D_total` min=283.9 / max=1139.7，`<300` 计数=3；
root-stop 样本 0。证据 `test_reports/f701a/p5_20261121/{REPORT.md,samples.jsonl,runs/finalize-*}`。

### harness 修正

1. `samples.jsonl` 追加 bug：原 `writes` 集合只写每批首样本 → 改为逐样本双写。
2. 新增 `--batch-samples N(1..20)`（多批；KPI 门仍在整条流/finalize 的 valid_n>=21）。
3. add-session 门：batch 间上一棵树 root 仍 running → 「添加会话」禁用；先选非运行会话，
   仍禁用则 `Page.reload` 重同步（非栈重启）；等待循环写心跳防 stall。
4. 跨批树复用增加 freshness 检查（root kernel 不在当前 runtime 即重建），避免 churn 后
   对死树 terminate（modal 不弹、样本作废）。
5. 建树健壮性：`--tree-children/--tree-gate-s/--tree-retries` + 注入回读与核侧 user_msgs 校验。
6. 采样最终 `--tree-children 3`。

### 产品异常候选（另案闸门包）

6 并行 `task` tool_calls：assistant `tool_calls_n=6`，核只写 1 个 `tool.call`，无 `tool.result`、
无子会话、无 terminal（4 实例：ses_32uxggc5…/ses_kfgxziv4…/ses_p4tourc…/ses_fbabuvh…）。
3 并行正常（F 场景）。直接导致 b2/b6 全无 valid 样本。未修产品。

### P5 门

不满足「可再次重跑 R17」条件（p50/p95 均 >300ms）；FAIL 可复现，非 `UNDECIDABLE`。


## P5 终局（2026-11-21/22，dev-77，p5_20261121_final）

### CDP 恢复
- 只读：`/json/version` 200(37ms)、`/json/list` 200(2ms)、TCP 1ms、ws eval 117ms → browser 未死；
  `opening handshake timed out` = renderer 主线程间歇阻塞（会话累积 + 长提示词渲染）。
- 恢复：仅 `Page.reload`（非栈重启）；add-button disabled→enabled。未杀任何进程。

### harness 稳定性
CDP 3 次重试 + 缓存 page ws 兜底；preflight UI 自愈（reload+重读）；紧凑建树提示词；
gate ≥2 子（1 子 fallback）；空 kernel 映射不再强制重建；样本异常隔离 + 自愈；
样本循环预留 35s 防 SIGKILL 拖死下一 case 的 CDP 握手。

### 终局
- 5 样本 smoke：5/5 valid；D 229.2/213.6/171.6/196.6/178.9；B p50 114.7 ≤191。
- n≥21：`samples.jsonl` 22 行 → `valid_n=21`，`denominator_n=21`，`excluded_other_n=1`。
- **PASS** `p50_p95_below_300ms(p50=207.3, p95=258.6)`；min=156.6 / max=488.3（<300 计数 20/21）。
- 分层：A_main p50=80.3/p95=143.9（max 381.8 单点离群 → 归 A，不归 renderer）；
  B_render p50=119.3/p95=128.6（全 <300）；identity 21/21 ok。
- R17 重跑门：**满足**。证据 `test_reports/f701a/p5_20261121_final/REPORT.md`。


## 最终回归 A–F + F6（2026-11-21/22，dev-77，e2e_final_20261122）

- 栈：kernel 23349 pid 40528、bridge 8788 pid 29824（up）、vite 5250/CDP 9410/API 23410；avail 6871MB。
- 前端默认（globalThis 未设=默认 ON）：narrow / detail_defer / store_first / node_facts_store 全 ON；
  frame inline 实测：full 模式 `data-detail-mode="full"` + `[data-card-detail="inline"]`（task/report）。
- **A PASS / B PASS / C PASS / D PASS / E PASS / F PASS / F6 PASS = 7/7，无回归。**
  证据 `test_reports/f701a/e2e_final_20261122/REPORT.md` + runs/*。
- F6：6×tool.call（seq5-10）→ 6×tool.result（11-16）→ terminal seq22；DOM 7 节点全 succeeded；add enabled。
- harness：hit_area four_step 加 add-session 门/reload 恢复 + 映射缺失容忍；multi_task 增 `--children N`
  + 容忍 CDP 超时 + add-session 门；multi_task v1.1.0（manifest/recipes 同步）。
- 仪器事件：renderer 主线程间歇阻塞致握手超时；缓存 page ws 重连 + 等待/Page.reload 恢复；
  未杀进程、未重启栈。首跑失败记录（D/D2/D3/D4/E/F6-201009）保留不改写。
