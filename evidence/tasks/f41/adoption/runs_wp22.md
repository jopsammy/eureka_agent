# WP-2.2 `warn` 试运行 —— 5 案结果与偏差登记（F41 / G-D / 叶）

> 执行者：F41 G-D 组叶（G-D-01 子任务）
> 时间：2026-11-20 14:14–14:33（本地 +08:00；含 13:55–14:12 的前置阻断轮）
> recipe：`eureka_toggle_live` v1.0.0（`references_manifest`）
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（逐案独立调用，`--mdlt-gate warn`）

---

## 〇、结论

**环境恢复后（lead `--replace` 重启，14:14:03 ready），W22-C1..C5 五案全部 PASS。**

| 指标 | 值 |
|---|---|
| `recipe_version` 命中率（canonical 五案） | **5/5 = 100%** |
| 阶段齐全率（`P0..P3` 四行） | **5/5 = 100%** |
| 产品判定 | **PASS 5 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0** |
| 真实 provider | 5/5 `assistant.model=deepseek-flash`、`http_status=200` |
| 注入环 | 5/5 `readback ∧ kernel_needle ∧ assistant_200` 全 true |
| 重试 | C1 canonical 行 `retries=1`（按 lead 指令）；C2–C5 `retries=0` |
| 孤儿进程 | 5/5 `orphans=[]` |
| 密钥泄露扫描 | 新证据目录 `sk-<hex>` 命中 **0** |

> 历史保留：13:5x–14:12 的 pre-restart 轮因 dev-73 实例被外部终止，产生过 1 条 `W22-C1=BLOCKED` 账本行与对应证据目录；**旧行不删**，与本轮 canonical 行并列（见 §六）。

---

## 一、环境事实（本轮，可复算）

| 项 | 值 | 证据 |
|---|---|---|
| offset / tag | 73 / `dev-73` | `runtime_ports_dev-73.json`（`asOf 14:14:01`，pid 31396） |
| 端口 | vite 5246 / cdp 9406 / api 23406 / kernel 23336 / bridge 8770 | 实际 LISTEN owner：vite 25240、cdp 31396、api 31396、kernel 10508、bridge 23188 |
| 共享核 / 桥 | kernel 23336 pid 10508（reused）；bridge 8770 pid 23188（shared-attach） | parent result；本轮未触碰 |
| provider | `status=present`、`credential_present=true` | `start_dev_parent_result.json` |
| UI 初始 | 首案前 `madoka=false/chatbox`；C1 由 off 点开 | `preflight.json.before` |
| 终止/重启 | 14:01:03 外部终止；14:14:03 lead `--replace` ready | parent result / 日志 |

---

## 二、5 案逐行结果（canonical）

| case_id | phase_presence(P0–P3) | adapter_status | case_verdict | manifest_ok | duration_s | hit? | 动作 / 注入 |
|---|---|---|---|---|---|---|---|
| W22-C1 | P0✓P1✓P2✓P3✓ | PASS | **PASS** | true | 21.043 | true | `off→on`（真实点击，phase 到 idle） |
| W22-C2 | P0✓P1✓P2✓P3✓ | PASS | **PASS** | true | 20.972 | true | `already_on` + 真实 `off→on` 差分 |
| W22-C3 | P0✓P1✓P2✓P3✓ | PASS | **PASS** | true | 11.557 | true | `already_on`（不点，动作差分由已开态成立） |
| W22-C4 | P0✓P1✓P2✓P3✓ | PASS | **PASS** | true | 11.587 | true | `already_on` |
| W22-C5 | P0✓P1✓P2✓P3✓ | PASS | **PASS** | true | 13.231 | true | `already_on` |

**hit 定义**（`ledger_schema §一`）：`manifest_source != none ∧ manifest_ok=true ∧ recipe/version 匹配 ∧ phase_count==4`。本轮五案五条全满足。

**每案 session / injection（逐字）**

| case_id | session_id | injection_id |
|---|---|---|
| W22-C1 | `ses_igoj4jaoa2hjuw57osn3vwku` | `GD-W22-C1-142958` |
| W22-C2 | `ses_igoj4jaoa2hjuw57osn3vwku` | `GD-W22-C2-143043` |
| W22-C3 | `ses_igoj4jaoa2hjuw57osn3vwku` | `GD-W22-C3-143113` |
| W22-C4 | `ses_igoj4jaoa2hjuw57osn3vwku` | `GD-W22-C4-143141` |
| W22-C5 | `ses_igoj4jaoa2hjuw57osn3vwku` | `GD-W22-C5-143220` |

> 五案均注入到同一核父会话（页面复用既有会话），needle 唯一，逐案核侧 `message.user` 命中；assistant 均 200/deepseek-flash。

---

## 三、器械自检（三类证据，五案一致）

| 类别 | 结果 | 证据 |
|---|---|---|
| 进程 / 端口 owner | **成立** | `preflight.json.ports.owners`：vite `[25240]`、cdp `[31396]`、api `[31396]`；api owner = runtime pid / parent owner；kernel 23336 owner 10508、bridge 8770 owner 23188（只读） |
| 注入核侧检索 | **成立** | 每案 `kernel.needle_hit=true` + `session_id` 非空；核 DB `event(type=message.user, data LIKE %needle%)` |
| UI 状态差分 | **成立** | C1/C2 真实 click 记录（`click_detail.found=true`，transitions observed）；C3–C5 `already_on`；`selfcheck.observations={port_owner:true,ui_action_diff:true,kernel_needle:true}` |

---

## 四、与 `mdlt_lib.run_preflight` 的两个偏差（本轮原文）

### 偏差 2：`agent_api` 未带 `x-api-key` → 401（**本轮运行期成立**）

canonical C1 `preflight.json.lib_preflight.checks[agent_api]` 原文：

```json
{"health_status": 200, "health_error": null, "agents_status": 401, "agents_error": "HTTPError", "agents_count": null}
```

- `mdlt_lib.py:509-528` 未构造 headers；`mdlt_lib.py:129-166` 只透传调用方 headers。
- 本叶自实现 P0 **带** `x-api-key`（从 `instances/dev-73/userData/api-server-config-cache.json` 内存读取，仅用于请求头；日志只记 `key_present=true`）→ `/v1/agents` 200，五案 `agent_api=true`。

### 偏差 1：`port_reconcile` 的 `cdp` 投影 `null`（**本轮不复现；pre-restart 轮已成立**）

- 13:53 的 `runtime_ports_dev-73.json` 为 `ports.cdp=null`，当时 `lib_preflight` 原文 `runtime_ports_match=false`（证据：`evidence/warn_W22-C1/run-20261120T061034Z/.../preflight.json`）。
- lead 14:14 `--replace` 重启后，`runtime_ports_dev-73.json` 的 `cdp=9406`，本轮五案 `lib port_reconcile=true`。因此该偏差在本轮**不可复现**，按历史证据登记。

> 两个偏差本轮均**未 monkeypatch、未改 lib**；原始结果仍落 `preflight.json.lib_preflight`。

---

## 五、测量口径偏差登记（显式，不静默）

1. **`send_enabled` 语义**：真实 UI 中发送按钮在输入为空时 `aria-disabled=true`（设计内）。若严格按「任何时刻 send enabled>0」判，注入成功后必为 false。
   - 处置：P0/P2 使用**非破坏性能力探针**——CDP `Input.insertText("x")` → 读 `aria-disabled=false` → 清空；证据 `input_probe.send_enabled_after=1`、`input_probe_cleared.send_enabled=0`。
   - 不改变 `injection_ring`（由真实发送 + 核侧 needle + assistant 200 判定）。
2. **`agent.model` 空**：Cherry agent 实体的 `model` 字段为空（`/v1/agents` → `""`；`ensureEurekaAgent` 对既有 agent 不更新 model）；但 provider 文件 `modelid=deepseek-flash` 且 P2 实测 assistant `model=deepseek-flash/http 200`。
   - 处置：`provider_model_input` 使用 `effective_model = provider_file_modelid`（当 agent.model 为空），并记录 `agent_model_bound=false`、`model_source=provider_file_modelid`；真实绑定由 P2 assistant 证明。**未改产品、未写 agent 实体。**
3. **P0 `route_agents`**：eureka off 时路由合法为 `#/`（chatbox），P0 只要求「真实 UI 路由读回成立」；`final.hash` 含 `/agents` 由 P2 判定（五案均 true）。
4. **证据归属（adapter-owned）**：适配器 finalize 覆盖 `result.json` / `time_wall.json` / `resources.json` / `orphans.json` / `cmd.json` / `phases.jsonl`；脚本侧同义证据保留为 `script_result.json` / `script_time_wall.json` / `script_resources.json` / `phases_script.jsonl`。`preflight.json` 由脚本 P0 写入后未被覆盖。
5. **C1 `retries`**：canonical 行按 lead 指令 `retries=1`。本轮 C1 实际经历过多次器械修复（心跳 STALL、off 未 settle、send 探针、tuple await 等），均为**器械/测量修复后复跑**，不构成产品判定；明细见各 run 目录 `progress.txt`。账本按指令只记 1。
6. **密钥纪律**：本轮未再回显任何原值；仅 `key_present=true / len` 级别信息，证据目录扫描 `sk-<hex>` = 0。

---

## 六、账本与历史

- `ledger_wp22.jsonl` 当前 **6 行**：1 行 pre-restart `W22-C1=BLOCKED`（历史，保留）+ 5 行 canonical（C1–C5 全 PASS）。
- 旧行不删、不改；canonical 以每案**最后一行**为准（C1 第 2 行、C2–C5 各 1 行）。
- `degradations.jsonl`：`window_downgrade` + pre-restart `environment_blocker`（历史）。

---

## 七、产物路径

| 产物 | 路径 |
|---|---|
| 驱动脚本 | `test_reports/f41/adoption/scripts/mdlt_toggle_case.py` |
| 账本 | `test_reports/f41/adoption/ledger_wp22.jsonl` |
| 本文件 | `test_reports/f41/adoption/runs_wp22.md` |
| C1 canonical | `test_reports/f41/adoption/evidence/warn_W22-C1/run-20261120T062940Z/W22-C1/` |
| C2 canonical | `test_reports/f41/adoption/evidence/warn_W22-C2/run-20261120T063026Z/W22-C2/` |
| C3 canonical | `test_reports/f41/adoption/evidence/warn_W22-C3/run-20261120T063106Z/W22-C3/` |
| C4 canonical | `test_reports/f41/adoption/evidence/warn_W22-C4/run-20261120T063133Z/W22-C4/` |
| C5 canonical | `test_reports/f41/adoption/evidence/warn_W22-C5/run-20261120T063211Z/W22-C5/` |
| pre-restart 历史 | `evidence/warn_W22-C1/run-20261120T061034Z/…`（BLOCKED）、`run-20261120T060848Z/…` 等 |

每案目录含：`preflight.json`、`selfcheck.json`、`result.json`、`script_result.json`、`red_first.json`、`time_wall.json`、`script_time_wall.json`、`orphans.json`、`resources.json`、`phases.jsonl`、`phases_script.jsonl`、`cmd.json`、`manifest_validation.json`、`case_result.json`、`stdout.log`/`stderr.log`/`progress.txt`。

---

## 八、未闭合项

1. `agent_model_bound=false`（Cherry agent 实体 model 空）——产品侧既有形态；本批以 provider 文件 + P2 assistant 证明等效，未改产品。若 FC8 要求实体字段非空，需 lead/产品侧另行裁决（不建议本支线改）。
2. 偏差 1（cdp null）在当前实例已消失；如需长期防回归，建议 G-B 在 lib 契约测试中保留该负例（已由 WP-1.1 覆盖，非本叶范围）。
3. 五案共用同一核父会话 `ses_igoj4jaoa2hjuw57osn3vwku`（页面复用）；若 WP-2.4 要求每案独立会话，需在并行编排时另行设计（本批未要求）。
