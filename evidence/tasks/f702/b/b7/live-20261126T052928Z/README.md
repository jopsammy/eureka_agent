# F702 面-C · B7 · live 机制探针（RED-B7-11 子会话结构化身份）

- 写者：面-C 叶「B7 机制级 live 探针」
- 目标（只读）：`modules/模块0_核适配层/u0_task_subagent_synthesizer.py`（`consume`/`_consume_birth`/`_classify_session_kind`/`_admit_child`）、`modules/模块0_核适配层/u0_capability_ledger.py`（`admit_session`/`admitted_entries`/`audit_session_admissions`/`audit_admissions`）
- 方法：**进程内真实 `ExecutionService` + 真实 `builtin_tools.dispatch_tool`**（fake runner = `HangingRunner`，child 真挂住保持非终态）；**不涉 Electron / 真核 / 真模型**。脚手架对齐已验收 B3（`test_reports/f702/b/b3/run-20261125T181410Z/b3_probe.py`）/ B6（`test_reports/f702/b/b6/live-20261126T050951Z/probe.py`）。
- 时间：2026-11-26
- 唯一入口：**经 `test_reports/_harness/test_entry_adapter.py`**（代码级时间墙 + 证据契约）；探针自带代码级 watchdog（`Timer + os._exit`）作纵深防护。

## 一、结论（四值）

| 点 | RED id | verdict | 四项判据实测 |
|---|---|---|---|
| B7 | RED-B7-11 | **PASS** | ① `parent_id_structured=true`（合成 `subagent-start.parentSessionId==父sid`，且经判别器证明来源为 `parentID` 非 title）；② `four_kind_admitted=true`（`admitted_entries` 含该 child，`kind=spawn ∈ {fork,branch,compact,spawn}`，`admitted=true`）；③ `misattributed_entry_count=0`；④ `cluster_tree_parent_correct=true`（child 归属真实父，非挂根）。 |

adapter 终态：`status=PASS case_verdict=PASS verdict_conflict=false exit=0 wall≈0.525s orphans=[] wall_violation=false`。
补充机检：`real_event_chain_ok=true`（真实发射的 `session.created` 原文帧同样合成、父锚正确）；`audit_oracle_nonconstant=true`（P4 的 0 非恒真，见 §五）。

## 二、复算命令（原文）

正式（经 adapter，唯一入口）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\miniconda3\python.exe `
  --script-arg D:\eureka_agent\test_reports\f702\b\b7\live-20261126T052928Z\probe.py `
  --script-arg b7 --case-id b7 `
  --evidence-dir D:\eureka_agent\test_reports\f702\b\b7\live-20261126T052928Z\evidence `
  --json-out D:\eureka_agent\test_reports\f702\b\b7\live-20261126T052928Z\summary.json `
  --case-timeout-s 90 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --mdlt-gate off
```

直跑冒烟（不构成正式证据）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\f702\b\b7\live-20261126T052928Z\probe.py b7
```

## 三、证据文件

- `probe.py` —— 探针本体（argv=`b7`）
- `b7_metrics.json` —— 详细判据值 / 真实 child info / 真实 created 事件 / 合成结果 / 判别器 / watchdog（由正式 adapter run 最终写入）
- `result.json` —— 探针自写四值 verdict 摘要
- `summary.json` —— adapter 汇总（status / case_verdict / exit / orphans / wall）
- `evidence/b7/` —— adapter run-scoped 证据（`result.json` / `case_result.json` / `time_wall.json` / `preflight.json` / `orphans.json` / `phases.jsonl` / `stdout.log` / `stderr.log` / `cmd.json` / `resources.json` / `progress.txt`）
- `evidence/adapter.log` —— adapter 过程日志

## 四、真实 child 与合成结果对照（正式 run）

| 项 | 真实值（来自真实 child `SessionState` / 真实 `session.created`） | 合成结果 |
|---|---|---|
| child id | `ses_vtrglz6efymk6no4wrdsljvq` | `childSessionId=ses_vtrglz6efymk6no4wrdsljvq` |
| parentID | `ses_fxxlu63r7hpflpbjyguu4c2n` | `parentSessionId=ses_fxxlu63r7hpflpbjyguu4c2n`（==父 sid） |
| title | `b7child (@general subagent)` | `task=b7child (@general subagent)` |
| agent | `eureka` | `subagent={name:eureka, kind:task}` |
| `SessionState.metadata`（权威全量） | `{parent_session_id, tool:task, subagent_type:general, task_depth:1, description:b7child, title}` | 用于 `_classify_session_kind` → `session_kind=spawn` |
| 真实 `session.created.data.info.metadata`（核发射投影） | `{parent_session_id, title}`（白名单，不含 task_depth/subagent_type） | 仅用于真实事件链交叉核验 |

## 五、判据口径与发现

- **① parent_id_structured（来源是 parentID 非 title 的证明）**：主合成用真实 child 的 `info`（`info.parentID=父sid`、`info.id=child`）喂 `consume` → 恰 1 帧 `subagent-start`，`parentSessionId==父sid`。为排除「父锚来自 title」：
  - **判别器**：保留真实 `id/parentID/metadata`、仅把 title 去掉 task 签名（`b7child-no-signature`）→ 仍合成且 `parentSessionId==父sid`（若仍以 title 为门控则此处应为空=红）→ 证明父锚由 `parentID` 决定；
  - **反例**：`parentID=null` + 无签名 title → 零合成、零入账（G-3 保留，不静默挂根）。
- **② four_kind_admitted**：`_admit_child→ledger.admit_session` 落一条 `spawn`（四类之一），`admitted=true`。真实链路下 `session_kind` 归 `spawn`（task/general 路径；fork/branch/compact 无结构化类别声明，见下残差）。
- **③ misattributed_entry_count=0 / ④ cluster_tree_parent_correct=true**：`audit_admissions()` 对主链路入账表计算，父锚与 child 一致。
- **P4 非恒真机检**：对 `audit_session_admissions` 纯函数喂红/绿两极——`well_attributed`→0；`empty_parent`/`self_attached`/`bad_kind`→各 1。证明「0」不是恒零常量，审计判据能分辨错配。
- **真实事件链交叉核验**：把 `port.events_for(child)` 里的真实 `session.created` 原文帧（`data=原 properties`，含白名单 `info.metadata`）直接喂 `consume` → 同样合成、父锚正确（`real_event_chain_ok=true`）。两条来源（真实 `SessionState` 全量 metadata / 真实发射事件白名单 metadata）均从真实 child 派生，无手捏绕过。
- **发现（观测，非本叶写面）**：真实 `session.created.info.metadata` 仅暴露白名单键 `parentCherryId/parent_session_id/title`（`_PUBLIC_METADATA_KEYS`），**不含** `task_depth`/`subagent_type`/类别字段——与 `test_reports/f702/b/b7/unit-evidence.md §五-1` 残差一致。故 live 链路四类精确区分 fork/branch/compact 仍依赖 builtin/kernel 侧在 `session.created.info` 增发结构化 `session_kind`/`origin`；本探针按越写面禁令未改产品代码，`spawn` 为当前真实链路可得的正确归属。
- 未改任何产品源码 / `public/`；探针仅本 run 目录内新增。join 超时 + 精确清理（`parent.halt` → orphan watcher 中断 child → `service.shutdown`）；adapter `orphans=[]`。
