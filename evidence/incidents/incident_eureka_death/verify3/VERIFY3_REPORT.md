# Wave 3 末端独立复核报告（verifier leaf · 续接）

- 断面：2026-12-05 08:34–08:5x
- 角色：独立复核叶（只读 / 隔离测试 / 证据核验；**不改产品代码、不重启共享栈、不宣称全局闭合、不替代人类裁决**）
- 对象：Wave 3 = D-LR-1（桥 `_stream_events` 终态暂存）/ C1-U1m（manifest 并发）/ C2-F34（not_found 审计无界）/ L-R2 前端 116 回合 / PACK-HR / 资源与部署就绪
- 方法：代码只读审计 + 既有 pytest 复跑 + 原始证据独立复算（turns/log/DB/capture）+ 进程/端口/文件指纹 + 部署计划走查

> **一句话结论：D-LR-1 / C1-U1m / C2-F34 三处运行时修复在代码、测试与原始证据层面均成立，可随“核+桥”一次重启窗口部署到 dev/共享栈；但 Wave 3 **不可作为打包发布交付**——PACK-HR（`模块5` 未入包）为发布阻断；另有 V7 部署计划不完整、V6 资源硬门违规（L-R2 turn 段 5643–5774MB <6144）、V4 两项子覆盖 UNDECIDABLE。不得宣称全局闭合。**

---

## 0. 环境与证据索引

| 项 | 值 |
|---|---|
| 复核时间 | 2026-12-05 08:34–08:55 |
| avail | 8621MB（起）/ 8690MB（末），≥6144 |
| 共享栈（只读，全程未重启） | 23336=37500（起 01:30:29）/ 8770=27576（起 02:54:31）/ 8779=39180（起 01:30:41） |
| 隔离测试日志 | `verify3/v1_dlr_pytest.log`、`v2_u1_pytest.log`、`v3_f34_pytest.log` |
| 独立复算 JSON | `verify3/dlr_recompute.json`、`lr2_recompute.json` |
| 复算脚本 | `verify3/recompute_dlr.py`、`recompute_lr2.py` |

工具链：`D:\miniconda3\python.exe -m pytest`（详见 §1–§3）；无子进程残留，无窗口。

---

## 1. V1 D-LR-1（桥 `_stream_events` 终态暂存）—— **PASS（附 2 条低风险残差）**

### 1.1 代码审计（覆盖面）

- 内容事件面：`u0_http_bridge.py:2971-2991` `_CONTENT_EVENT_TYPES` 含 `session.next.text.{started,delta,ended}`、`reasoning.*`、`tool.*` 与 durable `part.text/reasoning.*`。
- 终态暂存：`:2989` 判定 `session.next.step.ended && finish != tool-calls` → `held_terminal[sid]`；同会话内容帧先 `_enqueue` 内容再冲刷终态（`:9904-9924`）。
- 有界兜底：暂存期把等待轮询缩到 `min(SSE_CLIENT_CHECK_INTERVAL, 0.4s)`（`:9773-9779`），超时冲刷（`:9785-9792`）；流结束/重连/客户端断开在 `finally` 冲刷（`:9938-9942`）。
- 覆盖 `message.assistant`：L0/L1 已证 `message.assistant → session.next.step.ended`，故被暂存；`text.*` 由 `_DurableTextMapper` 产出。`part.text` 形态亦在内容集。
- 不重复投递/乱序：held 帧只在“内容帧到达 / 非内容帧到达 / 超时 / finally”四种路径之一被 `_enqueue` 一次，随后 `pop/clear`；内容帧与 held 的相对顺序明确（内容先、终态后）。未发现双发路径。

### 1.2 测试与独立证据

| 证据 | 复算结果 |
|---|---|
| pytest `test_u0_http_bridge.py + test_f37_terminal_fallback.py + test_b7_bridge_integration.py` | **108 passed**（42.24s，`v1_dlr_pytest.log`） |
| RED `run_RED_20` | turns 20/20、**acked 3/20 = 0.15**、conv 0；capture 首转换 `step_first` |
| GREEN `run_GREEN_UNIQ_20` | turns 20/20、**acked 20/20 = 1.0**、conv 0；capture **step_before_text=0**、首转换 `text_first` |
| LAG 注入 `run_LAG_INJ_10` | **10/10 = 1.0**、conv 0；capture step_before_text=0（1108 帧） |
| 卡死注入 `run_INJECT` | T1 1.94s ack（未误杀 lag）；T2 HANG **12.16s** ack、`watchdog_fired_during_hang=true`；T3 2.01s ack（无死锁） |

- 独立复算：`dlr_recompute.json`（RED step_before_text=2 / GREEN=0 / LAG=0；turns 与 capture 逐项一致）。
- 判据对照：多回合 assistant 直播回显完整（116/116，见 V4）、DROPPED=0（V4 log）、终态不早于内容（GREEN capture=0）。

### 1.3 残差（低风险）

- **R-V1a**：`_is_delta_event`（`:2953-2965`）仍把 `session.next.text.delta` / `part.text.delta` 归入可丢 delta；慢消费者时 `_DroppingQueue.put_delta` 可丢并计数（`sseDeltaDrops`）。本修复**不保证 delta 级不丢**，只保证终态/全文帧不丢；Wave3 未做慢消费者压测（L-R2 `sseDeltaDrops=0` 是正常消费者）。
- **R-V1b**：0.4s 是“无任何上游事件的空闲窗”而非“hold 起始后 0.4s”；全局流持续有他会话事件时 held 可 >0.4s。更关键：若同会话内容晚于 0.4s 空闲冲刷才到，终态已发 → 仍可能复现 `DROPPED(settled)`。LAG_INJ 的 400/500ms part-delay 通过，但未覆盖“内容 >0.4s 后到”的极端。

**V1 结论：PASS**（顺序修复与三源证据成立；慢消费者 delta 丢与 >0.4s late-content 为低风险残差）。

---

## 2. V2 C1-U1m（`u1_ledger_manifest.py` 并发）—— **PASS**

- 修复代码：`u1_ledger_manifest.py:49` `_UPDATE_LOCK = threading.RLock()`；`update_after_append`（`:329-359`）持锁包裹 `_update_after_append_impl`；`_atomic_write_manifest`（`:455-482`）使用 **pid+tid+uuid 唯一 tmp** + fsync + `os.replace` + 5 代轮转。
- RED（`L-C1/RED.log`）：4 线程 → **errors_thrown=4**（`manifest 原子写失败`，WinError 共享 tmp）、`manifest_valid=False`、`sidecars=[]`。
- GREEN（`L-C1/GREEN.log`）：**errors=0**、`manifest_valid=True`、5 个 sidecar（`.1`..`.4`）；同日志 47 passed。
- 独立 pytest：U1 五文件 **47 passed**（3.07s，`v2_u1_pytest.log`）。
- 语义：锁只串行化同进程“读 manifest→计算→原子写/轮转”，不改 manifest schema/字段/代际；多进程同写仍非原子（既有设计级残差，L-C1 已登记）。

**V2 结论：PASS**。

---

## 3. V3 C2-F34（`time_wall_grant.py:320` + `builtin_tools` call site）—— **PASS**

- 代码：`time_wall_grant.py:320-325` `if record is None: return None`，**不再 `_append_audit(not_found)`**；`already_consumed`（`:326-332`）/`expired`（`:333+`）审计保留。裁决与计时路径不变（返回 None 的时机与修前一致，仅少一次审计写）。
- 调用侧：`builtin_tools.py:1548-1556` 取 `consume_grant`，`None` → 默认墙钟（**无裁决变化**）。任务所指 `builtin_tools.py:1776` 实际是 `_inflight_children_for`（无关）；真实 call site 为 `:1553`，且该文件 mtime 2026-12-03（**未改**）。
- RED/GREEN：RED `test_not_found_miss_not_audited` 25 次 not_found → **25 行 JSONL**、断言失败；GREEN **1 passed**（`L-C2/RED.log`、`GREEN.log`）。
- 回归：`test_time_wall_grant` 等六文件 **110 passed / 1 skipped**（55.41s，`v3_f34_pytest.log`）。
- 保留面：新测试同时断言真实 grant 的 `issued`/`consumed`/`consume_miss=already_consumed` 仍落审计（`test_time_wall_grant.py:235-247`）。
- 残差：JSONL 无轮转（低危，L-C2 已登记）。

**V3 结论：PASS**。

---

## 4. V4 L-R2 前端 116 回合证据 —— **PASS（静态复算）/ 2 子项 UNDECIDABLE / 独立 smoke UNDECIDABLE**

### 4.1 独立复算（原始 `turns.jsonl` / `result.json` / app log / DB）

| 判据 | 自述 | 独立复算 | 结论 |
|---|---|---|---|
| 回合 posted/acked | 116/116，ratio 1.0 | **116/116，ratio 1.0**（2+25+45+38+6） | ✅ |
| 主进程日志 `stream_finished` | 116 | **116** | ✅ |
| `session.next.text.started/delta/ended` | 116/116/116 | **116/116/116** | ✅ |
| `DROPPED(settled)` | 0 | **0** | ✅ |
| `TurnConvergenceError` | 0 | **0** | ✅ |
| DB assistant（nonce） | 116/116 | 单会话 `ses_yikdlh27…` **108/108**；DB **`SOAK-ACK` assistant=117**（116 本波 + 1 既有）；总 assistant=251（含非本波会话） | ✅（口径需写“nonce 匹配”，非总行数） |
| `sseWriteDrops` / `sseDeltaDrops` | 0 / 0 | 捕获 `bridge_healthz_counters` **0 / 0** | ✅ |
| 闲置 DOM/listener 斜率 | 0/min、0 | `analysis.json` idle_1/idle_2 **nodes=0、doc/win listeners=0** | ✅ |
| reload | 2/2 | `run_reload_2/result.json` **2/2 recovered、timeOrigin 均变化、madoka=eureka** | ✅ |
| 器械自检 | CDP/timeOrigin/DOM 锚点 | Chrome/146.0.7680.188；timeOrigin 1796429192977→1796429201760；cluster=3/nodes=2、blackbox=1、xterm=1、ideTree=69 | ✅ |

证据：`lr2_recompute.json`、`L-R2/{evidence_summary.json,analysis.json,run_*/turns.jsonl,captures/...}`、`test_reports/instances/dev-342/userData/logs/app.2026-12-05.log`。

### 4.2 子覆盖

- **已覆盖**：xterm（1）、集群树（`data-cluster-node-count=2`、Delegated 文本）、黑盒（`data-blackbox=chain`=1）、reload/回填、子代理委派（child `ses_xxyc…`）。
- **未覆盖 / UNDECIDABLE**：**Monaco=0**（未物化）、**治理卡/三族 govern=0**（stub 无策略触发）。非红。

### 4.3 独立短 smoke（10 回合）

**未执行，标 UNDECIDABLE**。理由（资源硬门）：本次起始 avail 8621–8690MB 虽名义 ≥8192，但 Wave3 实测同一全栈 `run_h15_cap25` 的 `first.avail=5643.3MB`、turn 段 5643–6140MB（均 <6144）；L-R2 自身 spawn 前 9751MB 仍在 turn 段跌破 6144。按 §4.16“<6144 停手”与本次硬约束，**不启动已知会越门的全栈**，不以未跑冒充 PASS。

**V4 结论：PASS（静态三源复算）/ Monaco 与治理卡 UNDECIDABLE / 独立 smoke UNDECIDABLE（资源不足）**。

---

## 5. V5 PACK-HR（打包缺口）—— **FAIL（发布阻断；未修，按指示）**

- `cherry-studio-v1.9/scripts/before-pack.js:172-183` `RUNTIME_MODULES` = 0/1/2/3/5p/6/7/13/14/模块i；**缺 `模块5_独立评测调度`**（目录实际存在，含 `u5_review_scheduler.py`）。
- `u0_http_bridge.py:11166` 在 `run_bridge()` 内 **裸导入** `from 模块5_独立评测调度 import u5_review_scheduler`；打包后该目录不随包 → 桥启动 `ModuleNotFoundError`。
- `assertRuntimeBundle()`（`before-pack.js:298-310`）的 required 只校验 `模块0/u0_http_bridge.py` 与 `模块i/__init__.py`，**不校验模块5** ⇒ 打包不会 fail-loud，运行时才崩。
- 修复建议（**未执行**）：在 `RUNTIME_MODULES` 加一行 `'模块5_独立评测调度'`（可选：在 `assertRuntimeBundle` 增加 `u5_review_scheduler.py` 必检）。授权边界：cherry 受控写面 / F44-E 打包批，需人类授权；属发布阻断，不属 D-LR-1/C1/C2 三处运行时修复。

**V5 结论：FAIL（打包发布阻断）**。

---

## 6. V6 资源 / 边界 / 共享栈 —— **FAIL（资源纪律）/ 其余边界 PASS**

- **资源违规（确认）**：`analysis.json` 最小 avail **5643.3MB**（run_h15 first），turn/多会话/panels/reload 多段 **5643–6140MB < 6144**；组报告已如实登记。无崩溃、无假死；**但违反 §4.16 硬门**。
- 无孤儿：L-DLR `cleanup.json` / L-R2 `cleanup.json` / L-C2 `cleanup.json` 均 `orphans=[]`；隔离端口 5514/9674/23674/23677/9111/9120、5515/9675/23675/23676/23678/9112/9121 **全 FREE**；无 dev-341/342 残留进程。
- 共享栈 owner 未变：23336=37500 / 8770=27576 / 8779=39180（复核时仍一致）。
- `public/`：2026-12-05 00:00 后 **0 个**新文件。
- 共享 DB：`truth_eureka.db` mtime **01:30:51**、`cold.db` **23:31:57**（均早于 Wave3；共享核重启后自然写）。**注意**：`modules/模块1/.../data/events.jsonl`（8:38:26）、`模块3/.../submission_events.jsonl`（8:38:50）在复核期间被**运行中的共享栈**写入，不能据此判定 Wave3 写过共享 DB；L-C1 审计脚本自述仅写 temp，L-C2 cleanup `shared_runtime_db_writes=0`。
- 改动文件清单 vs 实际：实际 Wave3 产品改动 = `u0_http_bridge.py`、`u1_ledger_manifest.py`、`time_wall_grant.py` + 新测 `test_u1_manifest_concurrency.py`、`test_time_wall_grant.py`；`builtin_tools.py` **未改**（mtime 12-03），WAVE3_REPORT §3 的 `builtin_tools.py:1776` 为陈旧 call-site 引用。另留 `data/b7-dev-340/341/342/` 隔离数据目录（非进程孤儿）。
- **是否影响结论**：ack/DROPPED/DB 属消息投递正确性，资源压力不改变计数语义；但内存/延迟类结论（RSS 斜率、reload 594→1373MB）运行在越门环境下，置信度应降级。**L-R2 的“合规长跑”资格不成立**。

**V6 结论：FAIL（资源纪律）；边界/共享栈/端口/PUBLIC 均 PASS**。

---

## 7. V7 部署就绪（`DEPLOYMENT_PLAN.md`）—— **FAIL（不完整，可补齐）**

- **覆盖**：D1/D2/D3/L-KM/L-MSG（§2/§4/§4b/§4d）、L-BM（§4c）、D-LR-1/C2（§4f）、C1（§4f“下次写入生效”）均有条目；PACK-HR 仅在 §4f 记“未修·发布阻断”。
- **不一致（关键）**：§2 仍写“**需重启的进程：仅核**”，但 §4f D-LR-1 需**重启桥**、C2 需**核/桥**、§4c L-BM 需**桥 + EurekaProkaryon exec（AEP）+ 模块12 dist/Cherry 重载**。一次重启窗口的真实范围 = 核 + 桥 + exec/AEP + 模块12 重建/Cherry 重载，**§2 口径错误**。
- **回退总表（§5）不全**：仅 D1/D2/D3；缺 L-KM（`EUREKA_PROMPT_CACHE_MAX=0`）、L-MSG（`EUREKA_SESSION_MESSAGES_HOT_MAX=0`）、L-BM（`*.orig` + 三进程）、D-LR-1（`.orig` + 桥重启，**无 env 开关**）、C1（`.orig`，下次写入）、C2（`.orig` + 核/桥重启）。
- **复算清单（§3）不全**：仅 D2/D3/回归/语义；缺 D1（1M）、L-KM、L-MSG、L-BM、D-LR-1（live 直播回显）、C1（manifest 并发 RED/GREEN）、C2（审计有界）。
- 标题“D2/D3 已落盘；D1 待本波”与 §4“D1 已落盘（Wave2a）”陈旧/矛盾。
- **缺项**：一次窗口的“进程→修复→回退→复算→窗口后健康检查”单表；部署顺序（核→桥→exec→模块12/Cherry）；PACK-HR 作为独立发布闸门（不属运行时窗口）；C1 在多进程共享账本拓扑下的限制说明。

**V7 结论：FAIL（部署计划不完整；补齐后可执行）**。

---

## 8. 与 Wave 3 / 叶自述不一致之处

1. **L-R2 器械自检**：`bringup_meta.json` `start_dev_state.status="degraded"`（phase `ports_ready`）、`bridge.owned=false`（`shared-standalone-attach`）、HSG `owned=false`/attached，且有“HSG 守护未在 15s 内就绪”告警；与 RESULT §七“start_dev_rc=0 / 自有 bridge（standalone，本实例）”存在口径差异。隔离端口仍成立（offset 342），但“实例完全自有”自检需降级表述。
2. **L-R2 日志计数**：`evidence_summary.json` `step_ended=621 / lines=11338`；复核原始 log `step_ended=756 / lines=11710`（log 在 summary 后继续增长）。`text.*=116 / DROPPED=0` 一致；step_ended 数字不可复算为同一值。
3. **L-R2 DB 口径**：DB 总 assistant=251（含非本波会话 `ses_h2q…` 90 条）、`SOAK-ACK` assistant=117；自述“DB 116/116”需明确为**run-unique nonce 匹配**，不是总行数。
4. **Wave 3 改动清单**：`builtin_tools.py:1776` 被列为 C2 file:line，但该文件未改（mtime 2026-12-03），实际修复仅 `time_wall_grant.py:320`；新测试文件未在 WAVE3_REPORT §3 表列出。
5. **V6 “共享 DB 零写入”**：Wave3 测试自述 temp-only，但复核窗口内共享运行期账本被 live 栈写入（8:38），mtime 不能作为“Wave3 零写共享 DB”的证据；应以脚本路径/cleanup 证据为准。
6. **资源违规**：Wave3 已如实登记 L-R2 turn 段 5643–5774 <6144；复核确认最小 5643.3，结论一致（但属硬门违规，非“仅观察”可豁免）。

---

## 9. 部署就绪结论

- **dev / 共享栈部署**：D-LR-1（桥）+ C1-U1m（下次写入/kernel）+ C2-F34（核/桥）可随**一次 核+桥 重启窗口**生效；当前共享栈进程启动时间（核 01:30:29 / 桥 02:54:31）均早于三文件 mtime（07:27 / 08:19 / 08:27），**三修复当前均未加载**，重启前不得声称线上已生效。
- **打包发布**：**不可**——PACK-HR（`模块5_独立评测调度` 未入 `RUNTIME_MODULES`）在打包桥启动必崩；需 F44-E / cherry 受控写面授权后加一行并重建。
- **部署计划**：**当前不可直接照单执行**——§2“仅核”错误、§5/§3 缺 L-KM/L-MSG/L-BM/D-LR-1/C1/C2；补齐“进程→回退→复算→健康检查”单表后方可。
- **验收前置**：需人类/主线程决定是否接受 L-R2 资源违规；补齐 V4 Monaco/治理卡触发与独立短 smoke（资源允许时）。

---

## 10. 残差清单（未闭合）

1. **PACK-HR**：打包缺 `模块5_独立评测调度` → 发布阻断（未修，方案见 §5）。
2. **V4 覆盖**：Monaco 未物化、治理卡/三族未触发（UNDECIDABLE）；独立 10 回合 smoke 未跑（资源不足，UNDECIDABLE）。
3. **V1 残差**：慢消费者 delta 可丢（既有 dropping 设计）；内容晚于 0.4s 空闲冲刷时仍可能复现终态先于 text。
4. **V2/V3 设计级**：U1 多进程同写仍非原子（进程锁未做）；U3/U5p 无界（L-C1 已登记）；C2 JSONL 无轮转。
5. **V6 资源**：L-R2 turn 段 avail 5643–6140 <6144（硬门违规）；reload renderer RSS 594→1373MB（>1GB 瞬态）。
6. **V7**：部署计划缺统一窗口/回退/复算表；§2 口径错误。
7. **磁盘残留**：`data/b7-dev-340/341/342/` 隔离目录未清（非进程孤儿）。

---

## 11. 边界声明

- 未修改产品代码、未写 `public/`/共享 DB、未重启/停止共享核/桥/HSG/electron；可交付写入仅 `test_reports/instances/incident_eureka_death/verify3/**`。pytest/import 产生的 `__pycache__`/`.pytest_cache` 为工具副产物（非产品代码/契约写入）。
- 隔离 pytest 均按自身 PID/子进程清理；复核后 24190/24191 及 Wave3 隔离端口 FREE，无孤儿。共享 B7 锁 owner 复核时为 pid=34980（2026-12-05 02:54 共享桥重启后的 worker），非测试 PID。
- **本报告为末端独立复核输入，不构成全局闭合，不替代人类裁决。** Wave 3 是否可上线由主线程/人类在补齐 PACK-HR 与部署计划后决定。
