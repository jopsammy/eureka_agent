# F26-LIVE-CLOSE · f26 最小 live/复跑收口叶 · 执行 brief（2026-11-08）

> **角色**：F26-LIVE 收口叶（1 个 live 窗口，offset 45：vite 5218 / cdp 9378 / api 23378）。
> **四锚已读（重入闸门，2026-11-08，逐份原文）**：`.trae/specs/f26-mode-switch-system/{spec,topology,tasks,checklist}.md` + `note.md`；另读 `ledger/{f26_close_package,w5_c5_live_brief,w4m1c_c5_brief,w5l1_live_brief,w5l1b_live_brief}.md` 与 `s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,sd02_a_resolution}.md`。**记录 = `four_anchors_read`：spec.md / topology.md / tasks.md / checklist.md + note.md（2026-11-08 逐份原文）。**
> **写面**：`test_reports/f26/**`（脚本 + 证据）、`test_reports/instances/OFFSET_REGISTRY.md`（append 领用/释放）、`.trae/specs/f26-mode-switch-system/{ledger,tasks,note,checklist}.md`（append）。**未写** `public/**`、`current-note.md`、`DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、他支线文件。
> **边界（已遵守）**：未重启/停止/替换共享核 4096（pid 29888）与共享桥 8770（pid 24132）；未触人类 Cherry 23333（pid 16492）；未按名杀；产物码改动 = **0**。
> **非声明**：本 brief 不宣称 C1–C9 / f26 / 坐签① 闭合；**证据成立 ≠ 签收**；**接受 ≠ 闭合**；`BLOCKED` / `UNDECIDABLE` 不写成 PASS。

---

## 〇、首屏结论

| 项 | 六值 / 结论 | 证据 |
|---|---|---|
| **A1** C1 契约复跑 | 适配器 GREEN = **PASS**（34 passed / 1 skipped / 15 subtests，2.09s）；RED = **FAIL（预期红，1 failed AssertionError）** | `test_reports/f26/f26_close_20261108/c1_contract_rerun{,_red}` |
| **A2** C3 under-current-bridge | 主案（单案）= **FAIL(rc4 → MDLT UNDECIDABLE)**：dispatch GN-004 + execution_started，但 `execution_succeeded` 未在 120s case 墙内到达；**补充 terminal watch（同一 submission）= PASS**：`execution_succeeded` + child GN-004 结论在案 | `a2_madness_run` / `a2_terminal_watch_run` + `combo_eureka_madness/result.json` + `a2_terminal_watch/result.json` |
| **A3** C5 上下文/演出补证 | **PASS**：同一 eureka 会话（agents.db + kernel + UI topic 三重一致）、消息/part 计数单调、相位链 `searching→to-chatbox→idle` / `engaging→arriving→idle`、红先证 4/4、器械自检全绿 | `a3_context_run2` + `a3_context/result.json`（run1 = D-T3 器械失败，已登记） |
| **清理** | **PASS**：5218/9378/23378 全 closed；4096/8770/23333 owner 前后不变 | `test_reports/f26/w5l1/cleanup.json` |
| **设计分叉** | **无新增** | — |

- **A2 关键口径**：单案未在 120s 内等到终态（GN-004 DUT 实际执行 ≈ 2m40s）；按 §4.13 单案判 `UNDECIDABLE`。**同一 submission** 的终态由第二个 F40 案（只观察、不重注入）捕获 → `dispatch_started.agent=GN-004` + `execution_succeeded` + child 结论成立。**拆分观测，不把单案 UNDECIDABLE 改写成 PASS。**
- **C1/C3/C5/C9**：全部 **证据成立、未签收**（详见 §三）。**C1 契约复跑 = PASS**（1.2.0/1.2.0/1.1.0 与实现一致）。

---

## 一、装置与前置

- **领用/释放**：`test_reports/instances/OFFSET_REGISTRY.md` append（offset 45，领用 + 释放，保留行不删）。释放后三口 FREE。
- **共享面（只读 attach，未重启）**：4096(pid **29888**) / 8770(pid **24132**) / 人类 Cherry 23333(pid **16492**)。启动前 avail **15,243MB**；稳态 avail ≈ 12,940MB；probe RSS 49.4MB（<1GB）；dev-45 树 RSS 1,914.6MB（另记，不计入 MDLT 器械阈值）。
- **启动**：`test_reports/f26/w5l1/launch_dev45.py`（`EUREKA_SPECTRUM_OFFSET=45` + `start_dev.py --no-kill`，DETACHED|CREATE_NO_WINDOW）；launcher pid **38284**；vite owner 39648；electron(9378/23378) 12324。
- **preflight（F40；`a2_preflight_run`，PASS，12.1s）**：实例归属 dev-45/45；端口三源 all_equal=23378（runtime_ports / renderer / 主进程 getStatus / LISTEN owner 12324）；agent API `/health`=200、`/v1/agents`=200；eureka 已开（真 UI `data-madoka-state=eureka`，phase idle）；route `#/agents`；kernel provider `Cherry-deepseek` hasApiKey=true / `deepseek-flash`；renderer chat provider deepseek enabled+hasKey=true；输入口 textarea=3 / 主输入在 / 无 toast；资源 PASS。
- **清理**：`cleanup_dev45.py`（自起 launcher 38284 PID 树 `/T /F` + 本实例端口 owner；cmdline 守卫；**未按名杀**）→ `verdict=PASS`；三口全 closed；共享面 owner 前后不变。

---

## 二、A1 · C1 契约复跑（通道 A，无 dev）

**命令（F40 唯一入口）**

```text
python test_reports/_harness/test_entry_adapter.py \
  --script python --script-arg -m --script-arg pytest \
  --script-arg "modules/模块7_档位配置器/test_u7.py" --script-arg -q \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref F26-LIVE-CLOSE-A1-20261108 \
  --evidence-dir test_reports/f26/f26_close_20261108/c1_contract_rerun
```

| 项 | 结果 |
|---|---|
| GREEN | 适配器 **PASS**；`34 passed, 1 skipped, 15 subtests passed in 0.21s`；wall 2.092s；exit 0 |
| RED（`F26_RED_FIRST=1`） | 适配器 **FAIL（预期红）**；`1 failed, 34 passed`；唯一失败 = `test_red_first_madness_claims_human_approval`，`AssertionError: assert False is True`；判据非恒真 |
| 契约版本核对 | `.pyi` **1.2.0**（`@version 1.2.0`；`RulesetPreset` 9 字段 / `U3Strategy` 7 字段 / `is_human_approval_required`）；schema **1.2.0**（description `@version 1.2.0`，三档 + Q1 两字段 enum/default 正确）；presets **1.1.0**（三档显式值 + `decision_source`） |
| 实现对齐 | `test_u7.py` 34 项绿覆盖 T1–T9 + Q1（load_preset / compile / gate 真值 / 归一 / 异常 / 映射 / 签名 / 真值源唯一） |
| 器械/红先证 | GREEN 真实收集并运行（stdout 显示 34 passed）；RED 仅反事实失败 |

**残余（非功能）**：`test_dataclass_field_order_matches_stub` 仍硬编码字段序（不解析 `.pyi`）；`u7_mode_configurator.py:4-6` docstring 仍写 1.1.0；`.pyi:19` docstring 写“7 字段”实列 9；`__init__.__all__` 未导出 `is_human_approval_required` / `default_mode_name` / `TIER_TO_PRESET`。均 PATCH 级文本，未改。

**A1 结论**：**C1 契约复跑 PASS**（1.2.0/1.2.0/1.1.0 与实现一致）。**C1 = 证据成立、未签收**。

---

## 三、A2 · C3 under-current-bridge（live，同一 submission 拆分观测）

### 3.1 主案（扩展等待至 `execution_succeeded`）

**脚本改动（仅 `test_reports/f26`）**：`combo_probe_live.py`（`combo_probe.py` 副本，OUTROOT 指向 `f26_close_20261108`）——`run_gov_submit` 对 `*_madness` **不再在 dispatch/execution_started 停止**，改为等待 `execution_succeeded`/`human_rejected`，自限 ~110s（case 墙 120s）；madness legs 新增 `dispatch_agent_gn004` + `execution_succeeded`；新增 `wait_terminal`；未达终态 → `UNDECIDABLE`（rc4），不写 PASS。

| 项 | 结果 |
|---|---|
| F40 结果 | 适配器 **FAIL（rc4）**；MDLT 四值 = **UNDECIDABLE**；wall **114.5s**（case 墙内自然结束） |
| 已观测链 | `accepted → question_asked → human_approved(source=madness_preauthorized) → dispatch_started(agent=GN-004, child=ses_e47124f55ffeFsg672aBYOW9NZ) → execution_started`；**无 human_rejected**；`submission_status=executing` |
| legs | ui_tier / bridge_mode / review_court_active / ec7_disabled / auto_continue_true / compaction_exposed / discipline_present / gov_auto_approved_no_human / dispatch_agent_gn004 / no_human_question_pending = **true**；`execution_succeeded` = **false（墙内未观测）** |
| 红先证 | `gov_auto_approved_no_human` = true；`execution_succeeded` 反事实未成立（leg 为 false，不可证非恒真，如实登记） |
| 根因（诚实边界） | GN-004 DUT 真实执行 ≈ **2m40s**（10:12:27 accepted → 10:15:07+ succeeded；kernel child 40 parts）；**> 单案 120s 墙**。按 §4.13，等待装置墙内未观测 = `UNDECIDABLE`，非产品红。 |

### 3.2 补充 terminal watch（同一 submission，不重注入）

**脚本**：`a2_terminal_watch.py`（只读 ledger + kernel DB；PROGRESS 心跳；代码级墙 ~105s）。

| 项 | 结果 |
|---|---|
| F40 结果 | 适配器 **PASS**；wall **12.6s**；exit 0 |
| 终态链 | `accepted → question_asked → human_approved(madness_preauthorized) → dispatch_started(GN-004) → execution_started → execution_succeeded` |
| child | `ses_e47124f55ffeFsg672aBYOW9NZ`，agent **GN-004**，parts=40；尾段结论 = **CAUTION-PASS（警示放行）**，明确「无 HARD_BLOCK、无 SOFT_BLOCK」 |
| legs | dispatch_started / dispatch_agent_gn004 / execution_started / execution_succeeded / no_human_rejected = **全 true** |
| 红先证 | `execution_succeeded` = true → 反事实 AssertionError 成立（`red_first_ok=true`，判据非恒真） |
| 器械自检 | ledger_exists=true / events_seen=6 / submission_observed=true / child_exists=true / child_agent=GN-004 |

**A2 结论**：**C3 = 证据成立、未签收**；**`execution_succeeded` 已含**（拆分观测：主案 dispatch + execution_started，补充观察同一 submission 的终态）。**不宣称单案 PASS**。

---

## 四、A3 · C5 上下文/演出补证（live，同窗口）

**脚本**：`a3_context_probe.py`（真实 UI 拨动；确定性参照 = 真实 UI 选中 eureka agent → agents.db 映射 → kernel session；快速相位采样 0.15s）。

| 项 | 结果 |
|---|---|
| F40 结果（有效绿） | **PASS**；wall **14.0s**；exit 0 |
| 同一会话 | before/after 均为 agents.db `session_1794020480679_cmu08ccu0`（agent_type=**eureka**）→ kernel `ses_e4c0bdbfdffeuyjCAsP2EZdz52`；UI topic 同为 `agent-session:session_1794020480679_cmu08ccu0` |
| 消息单调 | message_count 27→27；part_count 65→65；last_part_id 不变；UI topicMsgCount 21→22、idsLen 49→50（不减） |
| 相位链 | chatbox：`searching → to-chatbox → idle`；eureka：`engaging → arriving → idle` |
| legs | chatbox_reached / eureka_returned / before_is_eureka_agent / same_kernel_session / same_agents_db_session / same_ui_topic / topic_msg_monotonic / kernel_parts_monotonic / history_fingerprint_kept / phase_chain_observed = **10/10 true** |
| 红先证 | same_kernel_session / same_agents_db_session / same_ui_topic / kernel_parts_monotonic = **4/4 `red_first_ok=true`** |
| 器械自检 | madoka_anchor=1 / textareas=3 / agents.db+kernel DB 可读 / owners_stable=true |

**首跑（run1）= FAIL（D-T3 器械缺陷，已登记）**：首版以「拨动前 UI 当前 topic」为参照，该 topic 是 code-agent 注册的会话（A2 回合），与 eureka agent 的正式会话不同 → `same_topic_id=false` / `nonce_history_present=false`；且相位仅采到 idle。**修正 = 先经真实 UI 选中 eureka agent，再以 agents.db→kernel 映射为参照 + 0.15s 快速相位采样**；run2 为有效绿。**run1 未转写为产品红，run2 不掩盖 run1。** 证据：`a3_context_run`（run1 adapter 证据 + `stdout.log` 内 VERDICT/legs；脚本 `a3_context/result.json` 已被 run2 覆盖，run1 摘要以 adapter stdout 为准）/`a3_context_run2`（run2）。

**A3 结论**：**C5 上下文/演出补证 = 证据成立、未签收**。**「启动演出」仍非独立视觉断言**（仅相位链 engaging/arriving 的机判证据），登记残余。

---

## 五、C1/C3/C5/C9 更新三值（本叶）

| 判据 | 本叶前三值 | 本叶后 | 依据 / 剩余缺口 |
|---|---|---|---|
| **C1** | 未闭合（静态一致 / 待 1.2.0 后复跑） | **证据成立、未签收**（**契约复跑 PASS**） | A1 GREEN 34P/1S/15sub + RED 反事实；文本陈旧 PATCH 级未改 |
| **C3** | 未闭合（证据成立、未签收） | **证据成立、未签收**（**含 execution_succeeded**） | A2 主案 UNDECIDABLE（墙）+ terminal watch PASS（同一 submission） |
| **C5** | 未闭合（证据成立、未签收；SD-02 A） | **证据成立、未签收**（**上下文/相位机器断言补齐**） | A3 10/10 legs；SD-02 A 9 项 `ACCEPTED-RESIDUAL（人类 A）`不变；**演出视觉未独立断言** |
| **C9** | 未闭合（提示词/行为证据成立；编译产物待复跑） | **证据成立、未签收**（**编译产物侧随 A1 覆盖**） | A1 覆盖指挥档编译字段；提示词/行为证据沿用既有；三档行为矩阵仍散落 |

**不得**以本表等同 C1–C9 / f26 / 坐签① 闭合。

---

## 六、签收仍缺什么（显式）

1. **C7 双通道聚合**：本叶补 C1 复跑 + C3 终态 + C5 上下文；仍需把通道 A/B 索引聚合成单一报告（C7 口径按收口包 Q4）。
2. **C8 整体回退演练**：`wp8_rollback/` 已废；需明确新落点（cherry 渲染 + i18n + 模块7/3）。
3. **新鲜 T3**：现有 T3 快照早于 W4-M1/M1b/M1c、W5-C5、W5-L1/L1b、F3-A final2、D-PL-1；坐签前须主线程拉起。
4. **G2**：主线程提交 → Homura 对齐 `current-note` 七字段 → 主线程验收（本叶不写）。
5. **C5 演出视觉**：A3 已有机判相位链；若人类要求“启动演出”独立证据，需补视觉断言。
6. **C2 / C4 口径**、C8 契约指纹、C9 三档矩阵聚合：沿用既有状态，未由本叶改判。
7. **A2 单案严格口径**：若要求「单案 120s 墙内到 execution_succeeded」，当前 DUT（GN-004 ≈2m40s）不可满足；需人类裁定 DUT 豁免或接受拆分观测（本叶按 §4.13 记为 UNDECIDABLE + 补充 PASS）。

---

## 七、测试缺陷 / 残余登记（D-T）

| 类型 | 现象 | 处置 |
|---|---|---|
| D-T3 fixture/参照 | A3 run1 以「拨动前 UI topic」为参照，该 topic 属 code-agent 注册会话，非 eureka agent 会话 → 假 FAIL | 改为真实 UI 选中 eureka agent + agents.db→kernel 映射；run2 有效绿；run1 保留 |
| D-T4 器械/时序 | A2 主案 110s 内未等到 GN-004 终态（DUT ≈2m40s） | 不延长 beyond case 墙；单案 UNDECIDABLE；同 submission 第二案捕获终态 |
| 器械自检 | A2 主案 `execution_succeeded` 反事实未成立（leg false） | 如实登记；终态案 red_first_ok=true 补证非恒真 |
| 残余 | A2 拆分观测（两案） | 若人类要求单案，需 DUT 豁免/更长墙（未获批，不执行） |

---

## 八、三段交接 + wall

- **(1) 工程过程**：读四锚 + note + 6 ledger + 3 裁决对齐 → A1 F40 GREEN/RED + 契约版本核对 → 起 dev-45 + preflight PASS → A2 主案（扩等到 execution_succeeded）→ A2 terminal watch（同一 submission）→ A3 context probe（run1 器械失败 → run2 PASS）→ 精确清理 + 释放 + 共享 owner 核对 → 本 brief + 四锚 append。
- **(2) 交接状态**：**未闭合（证据成立、未签收）**。A1 PASS；A2 终态链成立（拆分观测）；A3 PASS；C1/C3/C5/C9 均未签收。
- **(3) 最终结果**：证据 `test_reports/f26/f26_close_20261108/**`；脚本 `c1_contract_rerun{,_red}` / `a2_preflight_run` / `a2_madness_run` / `a2_terminal_watch_run` / `a3_context_run{,2}`；产品码改动 0；`public/current-note/DECISION_SHEET` 零改动。
- **wall**：A1 GREEN 2.09s / RED 1.61s；preflight 12.1s；A2 主案 114.5s（case 墙内）；A2 终态 12.6s；A3 run1 14.2s / run2 14.0s；全程 case ≤120s、whole ≤300s、step/stall 30s（代码级）；无 >5min 单轮、无无界循环、无按名杀、无共享面重启。

---

## 九、复算入口

```text
# A1 GREEN
python test_reports/_harness/test_entry_adapter.py --script python --script-arg -m --script-arg pytest \
  --script-arg "modules/模块7_档位配置器/test_u7.py" --script-arg -q \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref F26-LIVE-CLOSE-A1-20261108 \
  --evidence-dir test_reports/f26/f26_close_20261108/c1_contract_rerun

# A2 主案（需先起 dev-45）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f26/f26_close_20261108/combo_probe_live.py \
  --script-arg --combo --script-arg eureka_madness \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref F26-LIVE-CLOSE-A2-20261108 \
  --evidence-dir test_reports/f26/f26_close_20261108/a2_madness_run

# A2 终态（同一 submission）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f26/f26_close_20261108/a2_terminal_watch.py \
  --script-arg --submission --script-arg <submission_id> \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref F26-LIVE-CLOSE-A2-TERMINAL-20261108 \
  --evidence-dir test_reports/f26/f26_close_20261108/a2_terminal_watch_run

# A3
python test_reports/_harness/test_entry_adapter.py --script test_reports/f26/f26_close_20261108/a3_context_probe.py \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref F26-LIVE-CLOSE-A3-20261108 \
  --evidence-dir test_reports/f26/f26_close_20261108/a3_context_run2
```
