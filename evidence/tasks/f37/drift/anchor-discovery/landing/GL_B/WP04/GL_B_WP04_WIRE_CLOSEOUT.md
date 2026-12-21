# GL-B · WP-04 桥接线（W2.5）组级收口包

- 日期：2026-11-16
- 角色：GL-B 组级 lead（D2 与索引注入）
- 人类裁决：**WP-04 桥接线必须做，端到端才算闭合**
- 契约：`GL_B_WP04_WIRE_CONTRACT.md`（同目录）
- 变更档：`20261116_模块0_WP04_桥接线.md`（同目录；`.trae/documents/` 镜像由主线程并）
- 性质：**组级收口（整合/验收/残差/台账）**；不宣称 WP-04 整体闭合、不宣称 C-AD 整体 PASS（GN-004 / 人类 `[V]` 未执行）。

---

## 0. 组级结论（一句话）

**R-WP04-V6（桥接线未做）在通道 A 范围内 = PASS**：D2 事件→claim 边界已接入生产桥消费路径（`feed → HSG → D2` 三支隔离），注入侧按「D2 候选行优先 / 不可用即 fail-closed / 冷启显式 FS 回退」四档取源；端到端 W-1..W-5 全绿，独立叶复跑 + 复算 + R1 复核全部通过。通道 B = `BLOCKED(no_dev_live_boundary)`。

> **「端到端」的精确口径（独立叶裁决）**：D2/HSG 两支为真实生产调用（`events_seen==ingested==N`、recall=1.0 实证）；`feed_kernel_event` 在探针中打桩**仅限 U1 账本 I/O**；`SSE→有界队列→消费线程` 闭环为**静态确认**（`_governance_consumer_loop`→`_consume_governance_event`），未动态跑。故本波次端到端 = **消费函数体级**，不是全链路进程级。

---

## 1. 接线机制（file:line，当前磁盘版本）

| 面 | 位置 | 内容 |
|---|---|---|
| D2 事件识别 | `u0_anchor_d2.py:1039` | 显式 ChangeRecord / `session.next.tool.success` / `message.part.updated`(tool completed) / `file.*`；非文件事件返回 None |
| 工具映射 | `u0_anchor_d2.py:991` | write→add\|modify（有旧行）、edit/multiedit/patch/apply_patch→modify、delete/unlink/remove→delete、rename/move→rename |
| D2 消费 | `u0_anchor_d2.py:1141` | `apply_change(event_bytes=…, before_hash_resolver=索引查询)`；events_seen/ingested/failed；非法即抛 |
| wiring 状态 | `u0_anchor_d2.py:937/948/959` | `set_wired` / `wire_status` / `reset_wire`；`EUREKA_ANCHOR_D2=0`→disabled |
| 磁盘兜底 | `u0_anchor_d2.py:659` | `root is None` → `_PROJECT_ROOT`（仅 bytes 缺失，显式 DEGRADED） |
| 行→记录 | `u0_hsg_signal.py:644` | `records_from_candidate_rows`（与 `header_records` 同形） |
| 同预算拼接 | `u0_hsg_signal.py:598/683` | `_splice_records` / `build_header_segment_from_records` |
| 来源四档 | `u0_hsg_signal.py:708` | `header_context(..., rows_provider=None)` + `source/degraded/blind_count` |
| 桥消费单元 | `u0_http_bridge.py:596` | `_consume_governance_event`（feed/HSG/D2 各自 try/except） |
| 桥循环 | `u0_http_bridge.py:619` | `_governance_consumer_loop` 调它 |
| 惰性导入 | `u0_http_bridge.py:573` | `_get_anchor_d2`（失败→None，注入侧 fail-closed） |
| 启动 wiring | `u0_http_bridge.py:5901` | `set_wired(True)`（`EUREKA_ANCHOR_D2=0`→disabled） |
| healthz | `u0_http_bridge.py:4459` | add-only `anchorD2`（异常不 5xx） |

---

## 2. 验收（组级，可机判）

| # | 判据 | 实测 | 判定 |
|---|---|---|---|
| **W-1 变更→注入 recall 1.0** | 1e4：`claims=rows=10000`，recall=1.0；注入段 `rendered_shown=3 + declared_remainder=9997 = claims`。1e5：`100000/100000`，recall=1.0 | `recall=1.0`；无静默丢（渲染文本独立解析） | **PASS** |
| **W-2 delete 消失** | `{gone,keep} → {keep}`；gone 不在候选行、不在注入段；before 取索引旧 `body_hash` | 集合差为空 | **PASS** |
| **W-3 >4KB 显式** | 4KB 后置头 → `blind_spots()=1`（`os.md: oversize_header_beyond_probe`）、注入结果 `blind_count=1`/`degraded=true`、**不入候选行** | 布尔 + 盲区清单 | **PASS** |
| **W-4 桥 down 显式失败** | `set_wired(False)`/disabled → `reason=d2_unavailable` + `degraded=true` + 空段；`capture_declared_docs` 调用 **0** | **无静默 FS** | **PASS** |
| **W-5 1e4/1e5** | 1e4 **6.64s**；1e5 **18.64s**（探针内）；adapter 墙 7.240 / 1.047 / 1.060 / 19.674s；whole **29.069s** | 均 <120s/300s | **PASS** |
| **W-6 F40** | 唯一入口 + 重活锁；9 件套；`orphans=[]` | 见 §4 | **PASS** |
| **W-7 红先证** | recall 7（含 4 条见证）/ delete_oversize 5 / bridge_down 4 / scale 3；独立叶自复现 **6/6** RED | `non_tautological=true` | **PASS（R1 修复后）** |
| **W-8 器械自检** | events/rows/claims/盲区 >0 且与期望一致；RSS 峰值 214.0MB；avail 最低 9384.6MB | `instrumented=true` | **PASS** |
| **W-9 独立核验** | 独立复跑 4/4 PASS + 独立复算 recall 1e4/1e5=1.0 + 反事实 A–D 全 ok | 见 §3 | **PASS** |
| 通道 B | 无 dev live boundary | `BLOCKED(no_dev_live_boundary)` | **BLOCKED** |

**1e6 未跑**（明确排除；产品三文件 grep `1e6|1000000` = 0 命中）。

> **W-5 数值 provenance 说明（口径统一，不改数字）**：本表 `1e4 6.64s / 1e5 18.64s` 为**本波次探针内计时段**；ledger `wire_wave.acceptance.W-5` 的 `1e4 6.40s / 1e5 20.83s` 为**另一轮读数**（同探针、不同轮次）。两值均远小于墙；差异属负载敏感（D-T4），**不是判据变化**。

---

## 3. 独立核验（Leaf-2，不采信实现叶自述）

- **V1 接线真实性 = PASS**：`_consume_governance_event` 真调 D2（非死代码）；四档来源与契约 §3.2 逐条一致；行→记录与 `header_records` 同形。
- **V2 独立复跑 = PASS**：run_id `20261116T064609Z_18956`（4/4 PASS，whole 39.371s，`orphans=[]`）；HSG 回归 `20261116T064733Z_11188`（**12 passed**）。
- **V3 独立复算 = PASS**：自写脚本直连生产函数；recall 1e4=10000/10000、1e5=100000/100000；delete `{gone,keep}→{keep}`；blind=1 且不入行；down `capture_calls=0`。
- **反事实/消融（全 ok）**：A 去 D2 → rows=0/recall=0.0 + `d2_unavailable`；B wired 但 disabled → fail-closed；C delete 无 before → `D2-E-BEFORE`（有 resolver 则成功）；D >4KB ≠ `no_header`。
- **R1（测试缺陷 D-T1，已闭合）**：原 `shown+remainder==claims` 代数恒真 → Leaf-1 改为「渲染文本重解析」见证（`claims==N ∧ rows==N ∧ reported_shown==rendered_lines ∧ rendered+declared_remainder==claims`）；独立叶自复现 6/6 RED 并判 **R1=PASS**（报告 §10）。
- **R2（provenance，已对账）**：`u0_http_bridge.py` 在 Leaf-1 之后被**外部并发改动**（`AB45C9CC…`/14:33:49 → `C056AE61…`/14:44:24，size 299347→299120；同期 `b7_readmodel.py`/`test_u0.py` 等亦被改）。当前版本接线完整、`py_compile` 通过、独立叶复跑 PASS；文档已同步（报告 §6 / 变更档 §5.4）。**本波次未覆盖、未回滚该外部改动**。

---

## 4. F40 证据索引

| 轮次 | run_id | 结果 | 证据根 |
|---|---|---|---|
| 实现叶（初版） | `20261116T064124Z_24920` | `{PASS:4}`，whole 30.561s，`orphans=[]` | `wire/evidence/probe_wire_run/` |
| 实现叶 HSG 回归 | `20261116T063916Z_26272` | pytest 12 passed | `wire/evidence/hsg_regression_run/` |
| 独立复跑 | `20261116T064609Z_18956` | `{PASS:4}`，39.371s | `wire/verify/evidence/probe_wire_run_leaf2/` |
| 独立 HSG 回归 | `20261116T064733Z_11188` | 12 passed，4.654s | `wire/verify/evidence/hsg_regression_run_leaf2/` |
| 独立复算 | `20261116T065416Z_26884` | PASS | `wire/verify/evidence/verify_independent_run/` |
| **实现叶（R1 修复后，权威）** | `20261116T070159Z_28352` | `{PASS:4}`，whole 29.069s | `wire/evidence/probe_wire_run_r1fix/` |
| **R1 修复后 HSG 回归** | `20261116T070254Z_25944` | 12 passed | `wire/evidence/hsg_regression_run_r1fix/` |
| 独立叶 R1 复核 | `20261116T070622Z_1728` | 6/6 RED 自复现；R1=PASS | `wire/verify/evidence/r1_recheck_run/` |

**产品指纹（现行，BLK-8 PASS）**：
- `u0_http_bridge.py` `15C12BD50F4006F31DF871A247254CAA016DEF372480F34BB52D724920AE1922`（`2026-11-16T17:43:24`，327036B）——当前磁盘版本；BLK-8 已在**此版本**上复跑（实现叶 + 独立叶全 PASS；行为一致、仅行号位移）。
- `u0_hsg_signal.py` `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589`（14:33:34）
- `u0_anchor_d2.py` `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE`（14:34:27）

**旧表述引文（历史，验收波次版本）**：`u0_http_bridge.py` `C056AE61…`（14:44:24，299120B）。该指纹**仅代表接线验收当时的版本**，已由 BLK-8 重跑取代；现行指纹以本段 / `WIRE_RESULTS_BLK8.md §1` / ledger `wire_wave.blk8.fingerprints` 为准。

---

## 5. 叶 task_id 台账（逐字；source = GL-B 从 `task` 工具返回结果捕获）

| 节点 | subagent_type | actual_agent_id | source | 状态 | 第二落点 |
|---|---|---|---|---|---|
| WP-04 Wire Leaf-1（实现+探针） | general | `ses_e1cf6ff45ffe5675f0K6BW51cO` | GL-B 从 `task` 工具返回捕获 | 已完成（叶级）；R1 修复 + 文档同步均同 task_id 续接 | `wire/LEAF1_WIRE_REPORT.md` |
| WP-04 Wire Leaf-2（独立核验） | general | `ses_e1ce65ad3ffeWBslbBrFNFO6z4` | GL-B 从 `task` 工具返回捕获 | 已完成（独立核验）；R1 复核同 task_id 续接 | `wire/verify/VERIFY_WP04_WIRE.md` |

- 嵌套：两叶均未再拉起子代理。
- 续接记录：Leaf-1 三次（实现 → R1 修复 → 文档同步）同 `task_id`；Leaf-2 两次（独立核验 → R1 复核）同 `task_id`。

---

## 6. 残差（不得写成整体闭合）

| ID | 残差 | 性质 | 去向 |
|---|---|---|---|
| R-WP04-V6 | **本波次闭合候选（通道 A）= 成立** | 集成缺口 | 主线程记；整体闭合待 GN-004/人类 |
| 端到端口径 | D2/HSG 真实；`feed_kernel_event` 打桩（U1 账本 I/O）；SSE→队列→线程闭环静态确认 | 覆盖边界 | 主线程/MDLT 动态补 |
| SSE 闭环 | 未动态跑 SSE→有界队列→消费线程 | 覆盖边界 | E2E/MDLT |
| `D2-E-PATH` | 仅静态核对（未构造真实缺 path 事件） | 覆盖边界 | 后续探针 |
| O(N) 注入 | `header_context` 每次经 `candidate_rows()`（不扫盘但非 O(k)） | 规模缺口 | WP-03 GAP-A2 |
| F8-G1 | >4KB 无逐条 visibility 字段 | 契约缺口 | WP-01 s0601 |
| GAP-D1/D2 | CUI 词表映射 / 内容层 reverse 真值 | 跨层 | WP-02/WP-08 |
| GAP-S1 | RDCW 溢出静默丢 | 变更源 | WP-05 |
| 通道 B | 无 dev live boundary | 边界 | `BLOCKED` |
| 外部并发改动 | 14:44:24 `u0_http_bridge.py` 被他支线改动（非本波次）；当前版本已核验 PASS | 协同观察 | 主线程对账 |

---

## 7. 是否可交主线程 / MDLT

- **可交主线程记「R-WP04-V6 桥接线已闭合（通道 A，消费函数体级端到端）」**；**不建议**记「WP-04 整体闭合」或「C-AD 整体 PASS」——GN-004 与人类 `[V]` 未执行。
- **MDLT（通道 B）**：当前 `BLOCKED(no_dev_live_boundary)`；若主线程提供 dev 实例与 live boundary，可按契约补「真实 dev 注入提示词 → 变更 → 注入 recall」的动态闭环（本波次未跑，不写 PASS）。
- 主线程待办：① `.trae/documents/` 变更档正式镜像；② `tasks.md` 台账回填两叶 task_id；③ 对账 14:44 外部并发改动来源（协同）。

---

## 8. 实际写过路径（GL-B 自证）

**GL-B 本波次写**：
1. `landing/GL_B/WP04/GL_B_WP04_WIRE_CONTRACT.md`
2. `landing/GL_B/WP04/GL_B_WP04_WIRE_CLOSEOUT.md`（本文件）
3. `landing/GL_B/WP04/ledger.json`（wire_wave / leaves / residuals）

**叶写面（叶自证 + 独立核验核对）**：产品三文件（Leaf-1）+ `wire/**`（Leaf-1：探针/回归/证据/报告/变更档）+ `wire/verify/**`（Leaf-2）。

**未写**：`public/**`、`cui/**`、`.trae/**`、`current-note.md`、根 `AGENTS.md`、`.anchors/**`、`.eureka/**`、cherry、其余 `modules/**`。
**未执行**：未跑 1e6 / dev / live；未重启共享核/桥；未 pip；未弹窗。

---

## 9. BLK-8 当前版本重跑（2026-11-16 晚）

- 触发：LAND-VERIFY **BLK-8** —— bridge `15C12BD5`（17:43:24，327036B）≠ 本文件 §4 的 `C056AE61`（14:44，299120B）。
- 重跑（F40 + 重活锁，1e4/1e5，**未跑 1e6**）：
  - 实现叶 `20261116T101350Z_31400`：**PASS 4**；HSG `20261116T101442Z_26020`（12 passed）。
  - 独立叶 `20261116T101658Z_26516`：**PASS 4**；复算 `20261116T101826Z_29840`；红先证抽检 `20261116T101931Z_32300`；HSG `20261116T101947Z_35480`（12 passed）。
- 判据：recall **1e4=1.0 / 1e5=1.0**；delete 消失；>4KB `blind=1` 且不入行；桥 down `d2_unavailable`+`degraded`+空段+`capture_calls=0`。
- 差异：**行为一致，仅行号位移**（WP-04 区 569–643 逐字一致；healthz 4457→4915-4931、`set_wired` 5901→6547；新增 ~463 行在 WP-04 区之外）。
- **判定：BLK-8 = PASS（当前版本无回归）**。结果文档：`WIRE_RESULTS_BLK8.md`；ledger `wire_wave.blk8`。
- **本文件 §4 的产品指纹对 `15C12BD5` 已过期**；现行指纹以 `WIRE_RESULTS_BLK8.md §1` / ledger `blk8.fingerprints` 为准。

---

## 10. BLK-8 二次漂移重跑（`15EA17B3`，2026-11-16 晚）

- 触发：LAND-GN004 —— bridge 又变为 `15EA17B3`（18:58:14，345769B），中间瞬态 `68ED78E2`（18:53）。
- 重跑（F40 + 重活锁，1e4/1e5，未跑 1e6）：
  - 实现叶 `20261116T112657Z_28476`（**PASS 4**）+ HSG `20261116T112735Z_29016`（12 passed）。
  - 独立叶 `20261116T112912Z_30312`（**PASS 4**）+ 复算 `20261116T113000Z_12072` + 红先证抽检 `20261116T113040Z_31132` + HSG `20261116T113051Z_34876`（12 passed）。
- 判据：recall 1e4/1e5=**1.0**；delete 消失；>4KB `blind=1` 不入行；桥 down `d2_unavailable` fail-closed。
- **WP-04 语义区 hash = `ab7ab0b6…3bf07e0`（1872 chars）未变** —— 文件增长在 WP-04 区之外。
- **判定：BLK-8（15EA17B3）= PASS**；三版本（C056AE61/15C12BD5/15EA17B3）行为逐项一致。
- **现行指纹钉在 `15EA17B3`**；bridge 持续被并发修改，文件再变需重跑（ledger `gn004_drift`）。
