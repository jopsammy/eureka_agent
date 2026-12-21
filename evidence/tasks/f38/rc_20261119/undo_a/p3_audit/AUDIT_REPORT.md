# P-3 独立复验（undo A 生产端 prokaryon 适配）

> 角色：P-3 独立复验叶（leaf）；不采信 P-3 自述；不改产品、不重启共享栈；只写 `undo_a/p3_audit/**`。
> 时间：2026-11-20 12:47–13:07（local）；共享栈全程 attach。

## 0. 一句话结论

P-3 的 **applied / 通道 A / 原回归可独立复现为真**；**blocked 项 P-3 实际只证明 `noop` 不变式（长会话末窗已 undo），没有覆盖 `blocked/no_previous_turn` 路径**，故该项按「空窗 blocked 回归」判 **UNDECIDABLE**（独立 fresh-session 复跑 blocked PASS，产品行为未见红）。未发现 seed 冒充、空 `applied`、伪造 journal。

## 1. 四项三值

| 项 | P-3 自述 | 独立结论 | 依据 |
|---|---|---|---|
| applied | PASS | **PASS** | `p3/adapter_applied_p3j/**` + 独立 `adapter_audit_applied4/**`（真实鼠标 undo；latest cp34→target cp33；applied 非空；文件 v2→v1；journal applied；DOM applied/complete） |
| blocked | PASS | **UNDECIDABLE** | `p3/adapter_blocked_p3d/**` 的 UI 实际返回 `status=noop`（长会话末窗已 undo），**不是** `blocked/no_previous_turn`；`not applied + no rollback` 成立，但未执行被要求的空窗 blocked 回归。独立 fresh-session 复跑 `blocked/no_previous_turn` = PASS |
| 通道 A | PASS | **PASS** | `p3/adapter_channel_a_final/**` PASS 3.618s；a/b/c/d 与 red-first 见 `channel_a_result.json`；映射红先证独立复现（product 1 / legacy 0） |
| 回归 | PASS | **PASS** | `p3/adapter_channel_a_regression_final/**` PASS 22.741s（`test_cui_producer` T1–T6 + 私有桥 E2E） |

## 2. 代码写面核验

- P-3 窗口（12:11–12:36）内 `modules/**` 仅两处源码变更：
  - `modules/模块14_崔判官系统/cui/producer.py`（mtime 12:24:17）
  - `modules/模块0_核适配层/u0_cui_producer.py`（mtime 12:24:07）
- `normalize_event` 原生映射 `tool.call` / `tool.result` / `session.terminal`（及 canonical `session.status{idle|terminal}`）；prokaryon `pre_exec=False`，before image 由 `baseline_prefixes` / `_path_after` / edit 反向重建。
- `u0_cui_producer.py` 具备 `--session-id` / `--after-seq` replay 补读、`--stop-file`、`--baseline-prefix`、`--terminal-poll`、`--require-terminal`。
- **未改**：
  - `u0_http_bridge.py`：mtime 2026-11-19 12:14:26、468196 bytes（早于 P-3）。
  - 核：未观察到写入。
  - `builtin_tools.py`：sha256 `e751c39b475c931c3aaa0aba7c035488f41bec29d9a72a64f81ae428c5e6148d`，mtime 2026-11-19 17:51:25（与 U-2 写前缀状态一致，P-3 未再改）。
  - `public/**`：当日无修改；cherry 最新 mtime 11:04:48（早于 P-3 12:11 启动）。

## 3. P-3 证据逐项核对

### 3.1 applied（`p3/report_real_turn_applied.json` / `adapter_applied_p3j/**`）

- cp 26 `coverage=complete`、`trigger=turn:ses_z6uxz5phaenferr5pqwld27l:15`，变更 = 新建 `sandbox/undo_turn_e2e/rt_p3q435lzal.txt`（before absent）。
- cp 27 `coverage=complete`、`trigger=…:16`，变更 = 同文件 v1→v2（before sha `ec5f…`，after sha `fb93…`）。
- undo：DOM `data-eureka-undo-receipt=1`、`verdict=complete`、`status=applied`、`target=#26`；`applied=[rt_p3q435lzal.txt]` ⊆ 本窗；文件 v2(`fb93…`)→v1(`ec5f…`) = reverse `before_hash`；journal 新增 `undo_execution status=applied target.seq=26`（seq 112，request `ui-6f55e64b…`）；CUI checkpoint seq 28 为 `trigger=undo`、`receipt_id=rcpt_ea1cd12f…`（与 DOM 收据一致）。
- 桥日志独立佐证：`POST /api/session/ses_z6uxz5phaenferr5pqwld27l/undo 200` @ 12:31:36。
- F40 九件套齐（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans），case wall 55.942s，orphans=[]。

### 3.2 blocked（`p3/report_real_turn_blocked.json` / `adapter_blocked_p3d/**`）

- producer `published=0`，无新 checkpoint、无 `undo_execution`、无回退。
- **但** UI 返回 `status=noop`（长会话已有 checkpoint 且末窗已 undo），不是 `blocked/no_previous_turn`；P-3 的 `instrument_notes` 也自述 “status=noop (already-undone)”。该用例没有覆盖空窗 blocked 响应路径 → 该项不能作为 blocked 回归的 PASS。
- F40 九件套齐，case wall 41.94s，orphans=[]。

### 3.3 通道 A / 回归

- `adapter_channel_a_final`：PASS 3.618s，a–d 全绿，red-first 6/6；`legacy_published=0 / product_published=1` 的映射判别可信。
- `adapter_channel_a_regression_final`：PASS 22.741s，T1–T6 + 私有桥 E2E。
- 两者 F40 九件套齐、orphans=[]、resource 均在门内。

## 4. 独立重跑（自建探针 / 自建断言）

探针：`p3_audit/audit_probe.py`（仅复用通用 UI/CDP 与 CUI 读取器；未 import P-3 探针、未复用 P-3 断言）。经 F40 唯一入口执行。

### 4.1 applied（`adapter_audit_applied4/**`，PASS 54.253s）

- 真实 UI 注入两回合（A1/A2），producer 由产品入口 `u0_cui_producer.py` 后台 Popen 启动（`--session-id/--after-seq/--terminal-poll/--baseline-prefix/--require-terminal/--stop-file`，stdout/stderr 重定向、CREATE_NO_WINDOW）。
- producer：`published=2`；frames 含 `tool.call=2 / tool.result=2 / session.terminal=3`；内核 replay 可见两次真实 `write` 调用。
- checkpoint：新 cp 33/34 均 `complete`；latest=34、parent=33。
- 真实鼠标 undo（`confirm_open_method=real_mouse`）：
  - `target_seq=33` == 前一 checkpoint（非 latest 34）
  - `applied=[sandbox/undo_turn_e2e/audit_p3abnwspja0.txt]` 非空且 ⊆ window
  - 文件 `v2-P3ABNWSPJA0`（sha `21885d…`）→ `v1-P3ABNWSPJA0`（sha `ab03…`）= reverse `before_hash ab03…`
  - journal：`undo_execution status=applied target.seq=33 applied=[…]` seq=140
  - DOM 原文：`状态: applied / 判定: 完成 / 覆盖度: complete / 目标检查点: #33 727eeda… (complete) / 已应用 (1) sandbox/undo_turn_e2e/audit_p3abnwspja0.txt / 冲突: 0 · 跳过: 0`
  - 桥日志：`POST …/undo 200` @ 13:04:59
- 器械自检：`producer_published=2`、`message_nodes=5`、`assistant_with_menubar=3`、`timeOrigin` 变化、`token_in_dom=true`、journal `frames=141 / bad=0`。

### 4.2 blocked（`adapter_audit_blocked/**`，PASS 86.663s）

- 新建 fresh session `ses_467i5ep22mo6zejlstbmlbew`（add-session + reload 后 message_nodes=0；CUI 无该 session checkpoint）。
- 两轮纯文本回合；producer `published=0`（frames 只有 message/session，无 tool.call）。
- 真实 UI undo：DOM `blocked=1 / reason=no_previous_turn`；无 receipt、无新 `undo_execution`、无回退。
- 桥日志：`POST /api/session/ses_467i5ep…/undo 200` @ 13:06:32。
- 器械自检：`message_nodes=4`、`timeOrigin` 变化、`nonce_in_dom=true`。

### 4.3 红先证（两跑制）

- applied 6/6 PASS：`applied_nonempty` / `target_is_parent`（RED=latest seq）/ `applied_subset_window`（RED=窗 path）/ `file_restored`（RED=restore false）/ `journal_undo`（RED=空 entry）/ `producer_mapping`（RED=legacy normalizer）。
- blocked 4/4 PASS：`blocked_present` / `no_applied_receipt` / `no_rollback_journal` / `producer_zero`。
- 映射单元独立红先证：同一组 prokaryon 帧，产品 `normalize_event` → published=1；pre-P-3 的 opencode-only 归一器 → published=0。

## 5. 共享面 / 清理

| 端口 | 前 | 后 |
|---|---|---|
| 23336 | 10508 | 10508 |
| 8770 | 23188 | 23188 |
| 5232 | 5160 | 5160 |
| 9392 | 22648 | 22648 |
| 23392 | 22648 | 22648 |
| 23333 | FREE | FREE |
| start_dev | 24292 alive | 24292 alive |

- 全程零重启共享桥/核；只停自己 Popen 的 producer（`alive_after=false`）；FA 适配器 `orphans=[]`。
- 审计进程扫描：无 `p3_audit` / `u0_cui_producer` / `audit_probe` 残留。
- 资源（本独立复验）：applied avail 10742→9882MB、child RSS max 109.6MB；blocked avail 10207→9790MB、child RSS max 142.5MB；均高于 6144MB / 1GB 门。

## 6. 未闭合 / 残余

1. **P-3 blocked 项语义不一致**：`status=noop` 不等于 `blocked/no_previous_turn`；建议主线程按「不变式 PASS / blocked 回归 UNDECIDABLE」记录，并以本独立 fresh-session blocked PASS 作为 blocked 行为证据。
2. **器械事实（非 P-3 代码缺陷）**：reload 后经 renderer store 选中会话可造成 UI 视觉 `eureka` 与桥 `madoka gate=chatbox` 漂移，此时 undo 返回 `503 madoka_inactive` 且无 DOM blocked 锚点；需 UI switch off→on 同步。正常路径是否同样漂移未在本片判定（本探针用 store 直选会话，属器械 setup）。
3. P-3 applied 证据的 `undo_http` 字段为 null（未捕获）；但桥日志 12:31:36 200 与独立复跑 13:04:59 200 已补第二证据源。
4. 本独立复验只对 P-3 的 undo A 生产端适配范围作结论，不越级闭合 f38 / current-note。

## 7. 证据路径与墙值

- 本报告：`test_reports/f38/rc_20261119/undo_a/p3_audit/AUDIT_REPORT.md`
- 汇总：`…/p3_audit/audit_summary.json`
- 自建探针：`…/p3_audit/audit_probe.py`
- 独立 applied：`…/p3_audit/report_audit_applied.json` + `adapter_audit_applied4/**`（F40 PASS 54.253s）
- 独立 blocked：`…/p3_audit/report_audit_blocked.json` + `adapter_audit_blocked/**`（F40 PASS 86.663s）
- 失败诊断（非产品红）：`…/p3_audit/report_audit_applied.json` 历史覆盖前有 `_inspect_*` 脚本与 `adapter_audit_applied{,2,3}`；503 根因为 madoka gate 漂移，见桥日志 12:57:48 / 12:58:57 / 13:00:13 / 13:00:38，成功为 13:04:59 / 13:06:32。
- 实际墙：applied 54.253s；blocked 86.663s；均 ≤120s，无 `wall_violation`。
