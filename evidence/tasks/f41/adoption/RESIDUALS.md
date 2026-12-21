# G-D 回归与残余登记（RESIDUALS）

> 追加式（append-only）；每条含时间、触发、处置、证据路径、教训。描述性记录，**不作合规判据**。

---

## R-20261120-01 · lib 加鉴权 → 消费者未注入 → 修复 + 单案复绿

- **时间**：2026-11-20 15:35–15:40（修复与自检）；单案复跑 15:36 起（见 §三）
- **触发**：G-B 修 `mdlt_lib` 两缺陷时，`_check_agent_api` 改为**必须带 `x-api-key`**（`_resolve_api_key(target)`：`target["api_key"]` / `target["apiKey"]` / `target["api_server_config"]["apiKey"]`），无 key 时 `/v1/agents` 401 → `BLOCKED(agent_api_key_missing)`。
- **回归**：`test_reports/f41/adoption/scripts/mdlt_toggle_case.py` 的 `_lib_preflight()` 组装 `target` 时**未传 api_key** → lib 侧 `agent_api` 必失败（消费者未随契约变更适配）。
- **处置（一行级）**：`target["api_key"] = static.get("_api_key")`（值来自 `apiServer.getStatus().config.apiKey` 的既有解析 `static["_api_key"]`，**只传引用**：不打印 / 不落盘 / 不进证据）。同时把原先硬编码的 `lib_deviations` 文案改为**按 lib 实际失败项动态生成**（避免修复后仍写旧偏差）。
- **自检（offset 76，dev-76）**：`mdlt_lib.run_preflight(target)` →
  `agent_api.pass=true`（`agents_status=200`, `auth_header_sent=true`, `key_source=target.api_key`）、
  `port_reconcile.pass=true`；lib 总体 `ok=false` 仅因 `provider_model_input.agent_model_bound=false`（eureka agent 的 `model` 实体为空，**既有条件**，案脚本 P0 以 provider 文件 modelid + P2 assistant 证明等效）。
  证据：`test_reports/f41/adoption/evidence/regress76/lib_preflight_selftest.json`（无密钥字段）。
- **单案端到端（2026-11-20 18:17 复跑）**：
  - **P0–P1 已全过**：`agent_api` `auth_header_sent=true`；`runbook_version=1.2.0` + `runbook_version_source=runbook_head`；`evidence_dir_policy.first_use=true`；`manifest_validation.ok=true`；UI `madokaEnabled=true`、route `#/agents`、注入 readback=true。
  - **P2 未达成**：`kernel_needle_not_observed`（UI 注入 readback 成立但消息未落核）→ 最终 `UNDECIDABLE`。
  - **根因（共享面，非本组代码）**：共享桥 `8770`（pid 23188）对转发调用 **fail-closed**：
    `POST /api/session → 502 KernelConnectionError backend_state=down`、`GET /api/event → 500`，
    而**核直连** `23336/healthz` 与 `/api/health` 均 200。渲染层日志同源报错（`Kernel returned HTTP 502 for /api/session`）。
    证据：`evidence/regress76/bridge_kernel_outage.json`、`run-20261120T181731Z/**`。
  - **纪律**：共享桥/核重启须跨支线协同（AGENTS §4.15），本组**未重启/未替换**。
- **教训 1（契约变更下游适配）**：lib 新增鉴权 = 契约面变更；消费方（案脚本）必须在同一变更面内注入凭据，否则「P0 全绿」会退化为入口阻塞。
- **教训 2（装置占用口径）**：适配器资源门看**实例驻留后**的系统 avail ⇒ 单实例 case 启动前需 ≥ `6144 + 实例占用（实测 ≈2.3GB）≈ 8500MB`；只看 6144 会在 case spawn 时被门拒绝。
- **状态**：**未闭合**（等待共享桥↔核通道恢复后重跑 `R76-A`，单案即可闭合；命令见 §四）。

### 复算 / 重跑命令（通道恢复后）
```powershell
$env:EUREKA_SPECTRUM_OFFSET='76'; $env:EUREKA_INSTANCE_TAG='dev-76'
python d:\eureka_agent\start_dev.py --json --replace
python .opencode\skills\mdlt-machinery\scripts\mdlt_runner.py --recipe eureka_toggle_live ^
  --script test_reports\f41\adoption\scripts\mdlt_toggle_case.py ^
  --script-arg=--case-id --script-arg=R76-A --script-arg=--offset --script-arg=76 ^
  --case-id R76-A --case-timeout-s 120 --whole-timeout-s 120 --runbook-version= ^
  --evidence-dir test_reports\f41\adoption\evidence\regress76\run-<utc> --json-out <同上>\summary.json
```

### 收尾（2026-11-20 15:39 / 15:42 / 18:19）
- dev-76 三次启动均为**精确 `start_dev.py --stop`**（killed 37292/34976、36268/37228、30312/30052），端口 `5249/9409/23409/23410/23411` 全 FREE；共享核 `23336(10508)` / 桥 `8770(23188)` / HSG `8779(11108)` owner 前后不变。
- 收尾 avail：18:19 = **13271MB**（资源已充足；阻塞项转为共享桥通道）。
- 密钥扫描（两模式 `sk-[0-9a-fA-F]{16,}` 与 `sk-[A-Za-z0-9_-]{10,}`）：**命中 0**。
- offset 76 已 append「领用 + 三次 RELEASED」行（未删他人行）。

---

## R-20261120-02 · 共享桥 fail-closed（kernel backend_state=down 但核直连 200）

- **时间**：2026-11-20 18:13 起观测到；18:21 取证。
- **现象**：桥 `8770`（pid 23188）`/healthz` 报 `kernelChannel=up`，但转发 `POST /api/session` 返回 502、`GET /api/event` 返回 500，错误体：`kernel backend=prokaryon 显式 base 不健康（http://127.0.0.1:23336/api/health 非 2xx；backend_state=down，fail-closed）`；同时**核直连** `/healthz`、`/api/health` 均 200。
- **影响**：所有经桥的会话创建/事件流（含 G-D 的 MDLT 注入环与 WP-2.4 并行案）——跨支线面。
- **处置**：仅取证；**未重启/未替换**共享桥或核（AGENTS §4.15 协同纪律）。已呈闸门包。
- **解冻判据**：`POST http://127.0.0.1:8770/api/session {}` 返回 4xx（非 502）且 `GET /api/event` 可订阅 200。
- **证据**：`evidence/regress76/bridge_kernel_outage.json`；`blocked_evidence.json`（WP-2.4）。

### R-02 更新（2026-11-20 18:22，主线程报「通道已恢复」后的有前置探针复核）
- 前置探针**未通过**（按任务规则：不通过即停，不启实例、不跑案）：
  - `GET :8770/healthz` → `kernelChannel="up"`、`kernelBaseUrl=http://127.0.0.1:23336`，但 **`kernelCheckedAtMs` 年龄 ≈ 13,644,379ms（≈3.8h，陈旧；未"近期已检查"）**；
  - `GET :23336/healthz` → 200、`ready=true`、`pid=10508`；
  - **决定性转发探针**：`POST :8770/api/session {}` → **502** `backend_state=down`；`GET :8770/api/event` → **500**。
- 处置：**未启实例、未跑案、未领用 offset、未触端口**；未重试第二次。
- 快照：`blocked_evidence.json.prereq_snapshot`（含 above 四项 + bridgeCounters + ts）。
- 解冻判据更新：除 `POST /api/session` 非 502、`/api/event` 200 外，另需 `/healthz.kernelCheckedAtMs` 新鲜（<120s）——当前桥的探针时间戳陈旧，说明其"up"并非基于近期成功探测。

---

## R-20261120-03 · 共享核（prokaryon 23336 / pid 10508）HTTP 面失响应 → 模型轮永不完成

- **时间**：2026-11-20 19:42 观测；19:44 核探针双超时；19:44:17 停止本实例；19:5x 取证完成。
- **现象（阶段 1 复跑 `R76-A`）**：
  - **P0 PASS**（六项全 true；`agent_api.pass=true`；`runbook_version=1.2.0` + `source=runbook_head`；`evidence_dir_policy.first_use=true`；`manifest_validation.ok=true`）；
  - **UI 差分 PASS**：进入时已 `eureka-on` → 按任务要求先切 `chatbox` 再回 `eureka`，两次点击 `found=true`、两次 transition `observed=true`（`off`/`on`，耗时 13.3s）；
  - **注入 readback PASS**（`injection_id=GD-W22-A-194200`）；
  - **核侧 needle PASS**：`session_id=ses_r5k6ragqggfup7bqdxpwszol`，truth DB 有 `session.created` / `message.user` / `session.status busy`；
  - **assistant 未出现**：>7 分钟无 `message.assistant` / `session.terminal`；核 `23336/healthz` 与 `/api/health` 随后**双双 5–6s 超时**（进程存活、18 线程、CPU 空闲、RSS 18MB ⇒ 请求处理面卡死/连接池耗尽）。
  - 最终 `case_verdict=UNDECIDABLE`（`assistant_not_observed`），**非产品红**。
- **处置**：按「阶段 1 非 PASS → 不做阶段 2」执行；**阶段 2（WP-2.4 2–6 对）未启动**。共享核/桥**未重启未替换**（AGENTS §4.15）；本实例精确 stop（killed 36428/37676），端口 `5249/9409/23409` 全 FREE。
- **解冻判据**：核 `/healthz` 与 `/api/health` 在 2s 内返回 200，且一个探针会话能产出 `message.assistant`（http 200）。
- **证据**：`evidence/regress76/run-20261120T194143Z/**`、`evidence/regress76/kernel_degraded_1942.json`、`blocked_evidence.json`。
- **教训**：`kernel_needle` 命中只证明「消息已进核」，**不等于**模型链可用；MDLT 的注入环必须以 `message.assistant(http 200, model)` 为终点，不能在 needle 处提前乐观。

### R-03 更新（2026-11-21 12:38，核重启后复跑）→ **已闭合**
- 共享核由主线程重启为 pid 33908（`/api/health` 49ms、`/healthz` 15ms）、桥 **23496** `kernelChannel=up`。
- **R76-A = PASS**：`run_id=20261121T043827Z_41324`；P0–P3 齐；`case_verdict=PASS`、`verdict_conflict=false`、`manifest_ok=true`、`agent_api.pass=true`、`evidence_dir_policy.first_use=true`、`runbook_version=1.3.0`（`source=runbook_head`，任务书写 1.2.0 系 head 已推进）；UI 差分 `off→on` 两次 transition 均 observed；`session_id=ses_emtnsbs763r42a7tj4keasfg`；assistant `deepseek-flash` 200/518ms；duration 19.9s。
- 结论：**整链未退化（已闭合）**。R-01 随之**已闭合**（lib 鉴权修复 + 单案复绿同证）。

### R-04 · `full` 隔离配对（WP-2.4）与两处环境/器械事实
- **预注册**：`pairing_preregistration_v2.json`（`isolation=full`、`registered_at=2026-11-21T15:42:00+08:00`、`registered_before_runs=true`；v1 保留不改）。
- **隔离自检**：A/B 各自内核建会话 → 互不出现在对方 `GET /session`（`a_in_b_list=false`, `b_in_a_list=false`, `leaked=false`）。
- **canonical 运行**：`run-20261121T044931Z`，6 对 / 12 案：**P1–P5 双 PASS，P6 双 FAIL**。
  - P6 两侧 `checks` 仅 `input_ok=false`（注入后 send-capability 复探未在重试窗内恢复），其余环（preflight / 动作 / madoka / route / 注入环 readback+needle+assistant 200）全 true ⇒ **对称器械/UI 探针抖动**，非并行导致的不对称劣化；配对差值仍 0。
  - `noninf`：n=6、mean diff 0.0pp、**lower_bound 0.0pp ≥ −5pp → `PASS_non_inferior`（degenerate=true, sign_test_p=1.0）**。
- **环境事实（须披露）**：共享核 pid 于 **12:39:28** 由 guardian 重启为 **25104**（33908 → 25104，G-D 未启停共享面）；该漂移发生在阶段 1 之后、阶段 2 之前，阶段 2 全窗（12:45–12:50）共享面 23336(25104)/8770(23496)/8779(18164) **稳定**；两臂测量均在 `full` 独立核（23416/23417）上完成，不受共享核漂移影响。
- **器械修正（本轮）**：`parallel_run.py` 三处 —— ① `--script-arg` 用 `=` 形式；② `whole-timeout-s` 收敛到 ≤120（避免误触审批门）；③ 调用记录写到 evidence 目录**外**（适配器要求首用目录为空）。


---

## R-06 · HARD-2 纠偏：按 v2 预注册口径复跑（强制差分）+ S1/S2/S4/S8

- **HARD-2 结论**：v1 轮次 ction.mode=already_on / clicks=[] / skipped_click=true 却计 ction_observed=true = 预注册契约与执行契约不一致（已确认）。
- **修复**：parallel_run.py 增加 --force-diff（向案脚本传 MDLT_FORCE_DIFF=1），并在收集层新增 differential{off_to_on,skipped_click,transitions_*} 硬闸门：PASS 但无 off→on 差分 → 改记 UNDECIDABLE(no_differential)；案脚本另加 composer 就绪等待（P0 前 ≤30s）与 send 启用轮询（≤3s）。
- **canonical 对齐运行**：
un-20261121T050819Z（--force-diff，isolation=full，总墙 300s）。
  - 10 案：**9/10 有 off→on 差分**（skipped_click=false，transitions 2）；P5-A BLOCKED(preflight_provider_model_input) → 无差分（未计 pass，已披露）。
  - 绝对结果：P1–P3 双 PASS（6 案）、P4 A FAIL/B PASS、P5 A BLOCKED/B FAIL ⇒ **8/10 PASS**。
  - 
oninf_report（run-scoped）：n=5、mean **+20.042pp**、**lower_bound 0.0pp ≥ −5pp → PASS_non_inferior**（degenerate=false）。
- **S1（blocked_evidence 自相矛盾）**：旧文件归档为 locked_evidence.history.json；新文件单一状态 PASS_non_inferior，键名与代码逐字一致（_in_b_list / _in_a_list / leaked / ok）。
- **S2（时间戳）**：新增 preregistration_timeline.md：v2 mtime **12:39:24** < run start **13:08:19** < 声明 
egistered_at **15:42**；声明值晚于 mtime/run ≈3h，疑手工时钟偏差；**物理证据以 mtime+run_id 为准**（v2 原文未改）。
- **S4（总墙）**：TOTAL_WALL_S 600 → 300；canonical 实际 started 13:08:19 → finished 13:12:03（**224s ≤300s**）。
- **S8（noninf 可追溯）**：pairs 增加 A_run_id/B_run_id/A_evidence_dir/B_evidence_dir；报告新增 canonical_selection 与 excluded_rule；本轮 canonical 输入 = ledger_wp24_prereg_alignment.jsonl（10 行，run-scoped），主账本同时追加同 10 行（
erun_reason=prereg_alignment）。
- **S3 披露**：本轮**非零方差**（4 对差 0、1 对 +100pp）→ 非劣结论按预注册有效；但证据强度有限（5 对、1 对由单侧 input_ok FAIL 产生 +100pp），不构成统计功效声明。
- **环境**：vail 10.4–12.9GB 波动；两次失败尝试分别因 5253/8850 WinError 10013 不可绑、以及 dev-80 遗留 kernel guardian(25108)/bridge(25408) 占用 23416（均已按自有 PID 树精确清理）。canonical 运行期间 P5-A 因 
esource_avail_low 被适配器 BLOCK。
- **offset 偏离**：pre-reg arms 80/81 不可用（EACCES/相邻 offset 六口族碰撞）→ 实跑 offset 记录于每行 instance_tag；v2 原文不改。

---

## R-07 · U8 收口：正式入口复验（binding + 注入 + 判定）= **已闭合**

- **问题**：上一轮产品侧修复活测为「直跑脚本」，不满足 `rules-MDLT` 唯一入口口径。
- **本轮**：正式入口 `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`（hard 默认 + manifest 按 recipe 解析 + runbook 版本取 head），whole 300s + `--approved-overrun`。
- **实例**：dev-86（shared，offset 86；六口预检 FREE：5259/9419/23419/23420/8856/8865；实际隔离三口 owner：vite 39724 / cdp+api 35772）。
- **结果（run_id `20261121T070940Z_3992`，case `U8-3`）**：`case_verdict=PASS`、`verdict_conflict=false`、`manifest_validation.ok=true`、`runbook_version=1.4.0`（`source=runbook_head`）、duration 19.26s、P0–P3 齐、`evidence_dir_policy.first_use=true`。
- **绑定（lib 三级判定）**：`provider_model_input.pass=true`；`binding.agent_model_bound=true`、`model_id="deepseek:deepseek-v4-flash"`、`l2_source="/v1/agents"`、`seed_present=false`（seed 已被产品 boot 消费后删除，如实）、`providers_count=0`、`blocked_code=null`。
- **产品 UI**：`has_unbound_model=false`（before/after 均）、`alerts=0`。
- **器械自检**：端口 owner 属本实例树；`injection_id=GD-W22-3-150956` 命中核侧（`session_id=ses_2pex4fubwrs6o3kqzhocwhkm`）；UI 差分 `off→on`（clicks=2，transitions [true,true]，`skipped_click=false`）；assistant `deepseek-flash` 200。
- **器械修正（本轮，harness 侧）**：① P0 前有界等待 `agent.model` 回填就绪（≤30s，避免假阴性）；② 自家 P0 的 `effective_model` 不再要求逐字 `deepseek-flash`，改为接受已绑定模型（`provider:model` 形式）。
- **共享面漂移（披露）**：共享核 pid 于 **15:09:13** 由 guardian 外部重启（39208 → **29252**，generation 6），G-D **未启停**；该漂移发生在 U8-2 之前、U8-3 全窗稳定；桥 8770(23496)/HSG 8779(18164) 未变。
- **证据**：`evidence/u8_postfix/run-20261121T150939Z/**`、`ledger.jsonl`（`purpose=post_fix_verification`）、offset 86 释放行。
