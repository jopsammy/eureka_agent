# G-D 迁移组整合报告（WP-2.2 → WP-2.3）

> 作者：G-D lead（中层）｜时间：2026-11-20 ｜ 写面：`test_reports/f41/adoption/**` + `OFFSET_REGISTRY.md`（append）
> 组级契约：`ledger_schema.md`（v1.0.0 冻结）｜账本：`ledger.jsonl`（9 行 = 6 WP-2.2 + 3 WP-2.3）
> 纪律：四值不压扁；`BLOCKED`/`UNDECIDABLE` 不作产品红绿；`rc` ≠ 产品结论。

---

## 一、降级登记（显式，不得静默）

| 项 | 原口径 | 实际 | 依据 | 影响 |
|---|---|---|---|---|
| WP-2.2 观察窗 | 2 周真实案观察 | **≥5 案抽样（5 案）** | `topology §12.3` 预授权 + G-D 任务书 | FC8「命中率 ≥95%」折算为 **5/5 命中 + 阶段齐全 100%**；非全量观察 |
| 记录 | `degradations.jsonl`（`window_downgrade` 行） | — | — | — |

> 另有 `degradations.jsonl` 的 `environment_blocker` 行：14:01–14:14 dev-73 被**外部终止**（非本组启停），期间首跑 `BLOCKED`。

## 二、WP-2.2（FC8）结果 — recipe `eureka_toggle_live` v1.0.0

manifest = `.opencode/skills/mdlt-machinery/references/manifests/eureka_toggle_live.md`（`manifest_source=references_manifest`，G-B 已落盘）；闸门 `warn`；实例 offset 73。

| run_id | recipe | P0–P3 | adapter_status | case_verdict | 命中 | duration_s | session_id | injection_id |
|---|---|---|---|---|---|---|---|---|
| 20261120T062940Z_12576 | eureka_toggle_live 1.0.0 | ✓✓✓✓ | PASS | PASS | ✓ | 21.043 | ses_igoj4jaoa2hjuw57osn3vwku | GD-W22-C1-142958 |
| 20261120T063027Z_31896 | eureka_toggle_live 1.0.0 | ✓✓✓✓ | PASS | PASS | ✓ | 20.972 | ses_igoj4jaoa2hjuw57osn3vwku | GD-W22-C2-143043 |
| 20261120T063106Z_28640 | eureka_toggle_live 1.0.0 | ✓✓✓✓ | PASS | PASS | ✓ | 11.557 | ses_igoj4jaoa2hjuw57osn3vwku | GD-W22-C3-143113 |
| 20261120T063133Z_24784 | eureka_toggle_live 1.0.0 | ✓✓✓✓ | PASS | PASS | ✓ | 11.587 | ses_igoj4jaoa2hjuw57osn3vwku | GD-W22-C4-143141 |
| 20261120T063211Z_30356 | eureka_toggle_live 1.0.0 | ✓✓✓✓ | PASS | PASS | ✓ | 13.231 | ses_igoj4jaoa2hjuw57osn3vwku | GD-W22-C5-143220 |

（表中 `run_id` 逐字取自 `summary.json`；C1 行 `retries=1`，C2–C5 `retries=0`。）

**指标（canonical 5 案）**
- `recipe_version` 命中率：**5/5 = 100%**（`manifest_ok ∧ recipe_id ∧ version ∧ phase_count=4`）
- 阶段齐全率：**5/5 = 100%**（`phases.jsonl` P0/P1/P2/P3 四行齐）
- 真实 provider：**5/5** assistant `http_status=200` / `model=deepseek-flash`
- 真实注入：**5/5**（UI 注入 readback + 核侧 needle + assistant 文本）
- PASS 5 / FAIL 0 / BLOCKED 0（canonical）/ UNDECIDABLE 0 / 重试 1（C1 的环境 BLOCKED 首跑）
- 最长单案 21.043s（≤120s）；5 案串行总墙 ≈78.4s；孤儿 5/5 `[]`

**账本含历史行**：`ledger_wp22.jsonl` 另有 1 条 14:10 的 `BLOCKED(preflight_target_identity)` 行（环境外杀期间），保留未删；`reconcile.py --phase WP-2.2` 对现存 6 行复算 = 6/6 命中，**FC8 分母以 canonical 5 案为准**。

## 三、WP-2.3（FC9）结果 — `hard` 结构闸门

| case | 材料 | manifest_reason | adapter_status | exit | wall | spawned? |
|---|---|---|---|---|---|---|
| H-C1 | manifest 路径不存在 | `manifest_missing` | BLOCKED | 2 | 0.0 | **否** |
| H-C2 | `recipe_id=unknown_recipe_x` | `recipe_unknown` | BLOCKED | 2 | 0.0 | **否** |
| H-C3 | `phases` 缺 P2 | `manifest_invalid` | BLOCKED | 2 | 0.0 | **否** |

未 spawn 证据（逐案）：`cmd.json.pid=null` / `exit_code=null` / `wall_actual=0.0` / `stdout.log=0B` / `stderr.log=0B` / `progress.txt=0B`。
**逃逸（FC9）= 0**：`reconcile.py --phase all` → `escape_count=0`；`escape_grep.txt` 记录全量 grep 与红先证（合成 RED 账本 → 2 条逃逸被捕获；真实账本 → 0）。

### `hard` 默认落法（不改适配器内置默认）
- **执行者默认**：`test_reports/f41/adoption/mdlt_runner.py`（新）+ `gate_default.json`（冻结）：缺省即 `--mdlt-gate hard` 且按 `--recipe` 自动解析 `--manifest`；显式降档须 `--allow-gate-override <reason>`（拒绝静默）。
- **验收证据**：`--dry-run` 输出含 `--mdlt-gate hard --manifest .../eureka_toggle_live.md`；实跑 `evidence/proof_default/run1` → 适配器在 hard + manifest 就绪下因 `script_not_found` BLOCKED（证明配置生效且仍不判语义）。
- **适配器内置默认 `off` 保持**：属 G-A 单写面 + 人类 V3，本组**未改**（`hard_default.md §三` 六条理由）；理论文本落 runbook/SKILL/rules 的 D1–D3 归 G-B/G-C（`hard_default.md §四`）。

## 四、器械自检（每类一条）

| 类 | 证据 |
|---|---|
| 进程 / 端口 owner | `preflight.json.ports.owners`：vite `[25240]`、cdp `[31396]`、api `[31396]`；共享核 23336 owner 10508、桥 8770 owner 23188（只读 attach，未重启） |
| 注入核侧检索 | `GD-W22-C5-143220` → truth DB `event.type=message.user, aggregate_id=ses_igoj4jaoa2hjuw57osn3vwku` |
| UI 状态差分 | C1 `settings.madokaEnabled false→true` + `[data-madoka-switch] state: chatbox→eureka / phase: idle`；C2 关→开一次；C3–C5 `already_on` |

## 五、偏差 / 残余（诚实登记）

1. **`mdlt_lib` 两处与运行期不符**（G-B 写面，本组未改、未 monkeypatch）：
   - `agent_api`：`/v1/agents` 未带 `x-api-key` → **401**（运行期 P0 由本案自检带 key 得 200）；原文见各案 `preflight.json.lib_preflight`。
   - `port_reconcile`：重启前 `runtime_ports_dev-73.json.cdp=null` 致失配（实际 9406 LISTEN）；`--replace` 后不复现。
2. **`red_first.json` 为通用反事实**（`false must raise`），非本案判据级红先证；满足清单字面（RED=AssertionError / GREEN=ok）但**强度偏弱**，建议 WP-2.4/后续以「注入环/开关断言」做判据级红先证。
3. **5 案共用同一核父会话** `ses_igoj…`（首案建立后复用）；recipe 未要求独立会话；若 WP-2.4 需独立会话需另设计。
4. **证据目录保留全部中间失败 run**（13:08–14:29 共 10 次 C1 尝试，含环境外杀与器械修正），未删除；账本 `retries` 只记「canonical 前失败次数」，**未计全部器械调试尝试**（见 `evidence/warn_W22-C1/run-*`）。
5. **安全事件（须上报）**：叶 A 调试期一次本地只读解析在工具控制台**回显了密钥值**（未落盘/未写证据；`adoption/**` 全量 `sk-<hex>` 扫描 = 0）。建议评估轮换；本组后续仅用 `present/len`。
6. **环境外杀**：14:01:03 dev-73 被外部终止（无 shutdown 日志、非本组启停；共享核/桥未受影响）；已重启并用 `--replace` 复位。

## 六、复算入口

```powershell
python test_reports\f41\adoption\reconcile.py --phase WP-2.2   # 命中/齐全（canonical 见 §二）
python test_reports\f41\adoption\reconcile.py --phase WP-2.3   # escape_count 必须 0
python test_reports\f41\adoption\reconcile.py --phase all --json-out test_reports\f41\adoption\reconcile_all.json
```

## 七、三值

| 项 | 三值 | 说明 |
|---|---|---|
| WP-2.2（FC8） | **已闭合（抽样口径）** | 5/5 命中、齐全 100%、5/5 PASS；非 2 周全量观察（显式降级） |
| WP-2.3（FC9） | **已闭合（结构闸门口径）** | 3 案 BLOCKED、未 spawn、逃逸 0、账本可复算 |
| `hard` 项目级默认（D1–D3 文本落地 / 适配器内置默认） | **未闭合** | 归 G-B/G-C 与 G-A+人类 V3；本组只交运行器默认 + 文本 + 验收 |
| 本组整体 | **未闭合**（待上级/人类验收） | 中层不自闭合 |

## 八、整链复绿（R76-A）——**尝试未达成**（2026-11-20 18:09–18:19）

| 项 | 结果 |
|---|---|
| 入口 | `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`（hard 默认 + manifest 解析） |
| 实例 | offset 76（dev-76，provider=present；精确 stop，端口清零） |
| 断言·P0 | `agent_api.pass=true` 且 `auth_header_sent=true`（key 注入修复生效） |
| 断言·计量 | `runbook_version=1.2.0` + `source=runbook_head`；`evidence_dir_policy.first_use=true`；`manifest_validation.ok=true` |
| 断言·P1 | `madokaEnabled=true`、route `#/agents`、注入 readback=true |
| 断言·P2 | **未达成**：`kernel_needle_not_observed`（消息未落核） |
| 最终四值 | **UNDECIDABLE**（非产品红/绿），`verdict_conflict=false` |
| 根因 | **共享桥 8770 fail-closed**：转发 `POST /api/session`→502 `backend_state=down`、`GET /api/event`→500，而核直连 `23336/api/health`=200；共享面，未重启（AGENTS §4.15） |

证据：`evidence/regress76/run-20261120T181731Z/**`、`evidence/regress76/bridge_kernel_outage.json`、`RESIDUALS.md R-20261120-01/R-02`。
复绿条件：桥↔核通道恢复（`POST /api/session` 非 502、`/api/event` 200）→ 重跑 R76-A 单案即可闭合。

### 八-补 · 桥修复后复跑（2026-11-20 19:41–19:44）——**逐环推进至 assistant 环，仍未闭合**

| 环 | 结果 |
|---|---|
| P0 六项 | **PASS**（`agent_api.pass=true` / `runbook 1.2.0 + runbook_head` / `first_use=true` / `manifest ok`） |
| UI 差分 | **PASS**（进入已 eureka-on → 强制 `off→on` 循环：2 clicks found / 2 transitions observed，13.3s） |
| 注入 readback | **PASS**（`GD-W22-A-194200`） |
| 核侧 needle | **PASS**（`ses_r5k6ragqggfup7bqdxpwszol`：`session.created` + `message.user` + `busy`） |
| **assistant** | **未发生**（>7min 无 `message.assistant`/`terminal`；随后核 `/healthz` 与 `/api/health` 双超时） |
| 最终 | `case_verdict=UNDECIDABLE`（`assistant_not_observed`），`verdict_conflict=false`；实例已精确 stop（36428/37676），端口全 FREE |

结论：整链只剩**共享核模型面**一环；`WP-2.4` 阶段 2 按规则未启动（阶段 1 非 PASS）。证据 `evidence/regress76/run-20261120T194143Z/**` + `kernel_degraded_1942.json`。

## 九、整链复绿结果（2026-11-21）与 `full` 隔离配对（FC11）

### 9.1 R76-A 复绿 = **PASS**（整链未退化 → 已闭合）
- `run_id=20261121T043827Z_41324`｜P0–P3 齐｜`case_verdict=PASS`、`verdict_conflict=false`、`manifest_ok=true`
- `agent_api.pass=true`（`auth_header_sent=true`）｜`runbook_version=1.3.0` + `source=runbook_head`｜`evidence_dir_policy.first_use=true`｜19.9s
- 器械自检：端口 owner（vite 26452 / api+cdp 26764）｜核侧 needle `ses_emtnsbs763r42a7tj4keasfg`｜UI 差分 `off→on` 两次 transition observed
- 证据：`evidence/regress76/run-20261121T123826Z/**`

### 9.2 `full` 隔离配对（v2 预注册，6 对 / 12 案）
| 项 | 值 |
|---|---|
| 预注册 | `pairing_preregistration_v2.json`（`isolation=full`, `registered_at=15:42`, `registered_before_runs=true`） |
| 实例 | dev-80 (5253/9413/23413/**23416**/8850/8859) 与 dev-81 (5254/9414/23414/**23417**/8851/8860)；六口 owner 均属本树 |
| 会话互不串 | A=`ses_5fqmzr…` / B=`ses_xdgtby…`；`a_in_b_list=false`、`leaked=false` → **full 生效** |
| 结果 | **P1–P5 双 PASS（10/12）**；P6 双 FAIL（仅 `input_ok=false`，其余环全 true；配对差 0） |
| noninf | n=6、mean 0.0pp、**lower_bound 0.0pp ≥ −5pp → `PASS_non_inferior`**（degenerate, sign_test_p=1.0） |
| 证据 | `evidence/parallel_full/run-20261121T044931Z/**`、`noninf_report.json`、`reconcile --phase WP-2.4`（12 行、escape=0） |

> 共享核 pid 于 12:39:28 由 guardian 重启（33908→25104，G-D 未启停）；阶段 2 全窗共享面稳定，两臂在各自 `full` 核上测量。


## 十、按预注册口径复跑（HARD-2 纠偏，2026-11-21）

> 本轮 = **按 v2 的 success_definition 复跑**（v2 原文未改）；关键差异 = 强制 off→on 差分（MDLT_FORCE_DIFF=1）并在收集层硬闸门。

| 项 | 结果 |
|---|---|
| canonical run | evidence/parallel_full/run-20261121T050819Z（full 隔离，总墙 300s，实际 224s） |
| 差分 | **9/10 案有 off→on**（skipped_click=false；P5-A preflight BLOCKED 无差分，未计 pass） |
| 逐案 | P1–P3 双 PASS；P4 A=FAIL(input_ok)/B=PASS；P5 A=BLOCKED(resource)/B=FAIL(input_ok) ⇒ **8/10 PASS** |
| 会话互不串 | A ses_5fqmzr… / B ses_xdgtby…；_in_b_list=false / _in_a_list=false / leaked=false |
| noninf | **n=5，mean +20.042pp，lower_bound 0.0pp ≥ −5pp → PASS_non_inferior**（degenerate=false） |
| 证据 | 
un-20261121T050819Z/noninf_report.json、ledger_wp24_prereg_alignment.jsonl、preregistration_timeline.md |

**S3 披露**：非零方差（4 对 0、1 对 +100pp）；结论按预注册成立，但**不构成统计功效声明**（5 对、单侧 input_ok 触发 +100pp）。
**残余**：input_ok 探针仍有间歇 false（P4-A/P5-B），P5-A 因并发期 avail 跌破 6144 被适配器 BLOCK；offsets 因 80/81 不可绑/六口族碰撞而偏离预注册（逐行记录 instance_tag）。

## 十一、U8 正式入口复验（2026-11-21）

| 断言 | 结果 |
|---|---|
| 入口 | `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`（hard + manifest 解析；runbook 版本取 head） |
| 案 | `U8-3` / run_id `20261121T070940Z_3992` / dev-86（shared, offset 86） |
| 判定 | `case_verdict=PASS`、`verdict_conflict=false`、P0–P3 齐、19.26s |
| manifest / runbook | `manifest_validation.ok=true`；`runbook_version=1.4.0` + `source=runbook_head` |
| 绑定 | lib `provider_model_input.pass=true`；`agent_model_bound=true`、`model_id=deepseek:deepseek-v4-flash`、`seed_present=false`（已被 boot 消费）、`providers_count=0`、`blocked_code=null` |
| UI | `has_unbound_model=false`（before/after）、`alerts=0` |
| 自检 | 端口 owner 属本树；核侧 needle 命中 `ses_2pex4fubwrs6o3kqzhocwhkm`；UI `off→on` 差分 2 transitions、`skipped_click=false` |

结论：**正式入口复验（含绑定）= 已闭合**。共享核 39208→29252 由 guardian 外部重启（G-D 未启停，U8-3 全窗稳定）。
