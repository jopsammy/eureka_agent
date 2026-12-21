# GL-B · WP-04（D2 边界）组级收口包

- 日期：2026-11-14
- 角色：GL-B 组级 lead（D2 与索引注入）；本波次 **WP-04**；下一波 WP-03（分片索引 + 注入）。
- 性质：**组级收口（整合 / 验收 / 残差 / 台账）**；不宣称 WP-04 整体闭合、不宣称 C-AD 整体 PASS（GN-004 / 人类未执行）。
- 组级基线：`GL_B_WP04_GROUP_CONTRACT.md`（同目录）
- 变更档：`.trae/documents/20261113_模块0_WP04_D2边界.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{spec.md §13.1/§13.2/§13.5, tasks.md §2 WP-04, topology.md §1.1/§3/§7/§10.2, checklist.md C-AD-1/5}`
- 证据根：`test_reports/f37/drift/anchor-discovery/impl/wp04/**`

---

## 0. 组级结论（一句话）

**WP-04 在通道 A 范围内、按组契约 §2/§3/§4 的可核要件 = PASS**：变更→注入 `recall=1.0`、delete 后消失、>4KB 显式盲区策略、事件 bytes 热路径零重读、候选行/Pending 真实契约校验、`.anchors` 零写；实现叶 3 案 F40 全绿 + 独立核验叶 3 案独立复跑全绿 + B1–B9 反事实/消融全 non-tautological，**未发现产品红**。通道 B = `BLOCKED(no_dev_live_boundary)`。

> **不是**：WP-04 整体闭合 / C-AD-1/5/13 整体 PASS / 落地闭合。GN-004 与人类 `[V]` 未执行；残差见 §7。

---

## 1. WP-04 文件与机制

| 层 | 文件 | 机制 |
|---|---|---|
| 产品模块（HTM1 后继） | `modules/模块0_核适配层/u0_anchor_d2.py`（新建，944 行） | 4KB 头探针 + claim 抽取（复用模块13 `parse_declared_text`，单一真相源）；事件 bytes 优先；delete before image；>4KB 显式盲区；候选行（AnchorRecord 语义，真实 schema 校验）；PendingStore（append-only JSONL，`closure_relevant=None`，幂等键不含 path）；**零写 `.anchors`**；无全表扫描 API |
| fixture | `impl/wp04/build_wp04_fixtures.py` | 确定性语料（60 文档）+ 5 份 F701 型（`misc/` 非注册前缀）+ 非 `.md` + `.eureka/` 类 + 7 层深 + >4KB 两类；ChangeRecord 用真实 `change_record.schema.json` 校验 |
| 探针（通道 A） | `impl/wp04/probe_wp04_d2.py` | 3 案（recall / oversize / contracts）；代码级墙（110s/30s/stall/RSS/avail）+ finally 清理；红先证；器械自检；真实 schema 反向校验 |
| 独立核验 | `impl/wp04/verify/{VERIFY_WP04.md,independent_checks.py,independent_result.json}` | 不采信自述；独立复跑 + B1–B9 独立反事实/消融 + file:line 核对 |
| 组级 | 本目录 | 契约 / 收口 / 台账 / 证据索引 / 残差 |

**关键 file:line（独立核验叶逐行核对）**：op 白名单 `:72,725-727`；无 else upsert `:767-828`；rename `from` 双向拒 `:729-732`；bytes 优先 `:636-642,765-811`（`disk_reads` 仅在 `:383` 增）；delete `:737-762`（不读盘）；no_header vs oversize_blind `:249-265`（`DEGRADED :251`）；候选行真实 schema `:857`、无信封 `:845-856`；`closure_relevant=None :575`；幂等键无 path `:507-527`；JSONL append `:596-604`；复用模块13 `:159-176,285`；`.anchors` 仅 docstring `:22,:584`（0 写路径）。

---

## 2. recall / delete / >4KB 数据（可机判）

| 判据 | 实测 | 判定 |
|---|---|---|
| 变更→注入 recall | `recall=1.0`（42/42）；`processed==Δ==12`；modified/added recall 均 1.0；8/8 modify `body_hash` 改变 + `generation=2` | **PASS** |
| delete 后消失 | `AD-037`/`AD-041` 在 `anchor_map()` 与 `candidate_rows()` 均无残留 | **PASS** |
| >4KB 显式策略 | `late_5kb.md` 标记偏移 **5002 > 4096** ⇒ `oversize_blind` + `DEGRADED` + `blind_spots()`；`bytes_read=4096`（有界）；`is_confirmed_empty(blind>0)=False`；`small_no_header`(43B) = `no_header`（确认空）；`early_8kb`(11115B) = `claimed`（可见） | **PASS** |
| 热路径零重读 | `disk_reads=0`；`misc/added_00.md` / `scopes/b/added_01.txt` 磁盘不存在仍抽取成功；消融：无 bytes 时 `disk_reads=1` + `DEGRADED` | **PASS** |
| 候选行契约 | 真实 `anchor_record.schema.json` 全通过；篡改 `FRESHISH` 必拒（报错原文留存） | **PASS** |
| Pending | 1 条过真实 schema；`closure_relevant=None`；rename 前后同键且不含 path；未产第二条 | **PASS** |
| `.anchors` 写 | 静态扫描 944 行 0 写路径；运行时 temp 下 `.anchors` 目录 0 个 | **PASS** |
| C-AD-1（WP-04 面） | 5/5 F701 型 + 非 `.md` + `.eureka/` 类 + 7 层深 全部可见 | **PASS** |
| C-AD-5（子面） | 只产候选 / `closure_relevant=null` / 不写 `.anchors`；preflight 拒绝归 WP-08 | **PASS（子面）** |

---

## 3. 红先证 / 归因锚 / 器械自检

- **探针内建红先证（10 条）**：recall 4（含 V2 modify 承重）/ oversize 2 / contracts 4（含 V1 ANCHOR-MISMATCH 动态例），全部 `red_ok + green_ok + non_tautological`。
- **独立核验 B1–B9**：B1 recall 独立分母+丢 Δ、B2 delete、B3 零重读、B4 >4KB 偏移、B5 schema 篡改、B6 幂等键/closure、B7 `disk_reads` 消融、B8 modify 承重、B9 ANCHOR-MISMATCH 动态；全部 non-tautological。
- **归因锚三件套**：缺陷栈（断言原文）/ 日志行（探针 stdout）/ 状态快照（`anchor_map`/候选行/计数器前后）；独立叶二次验证成立。
- **器械自检**：语料 60 / anchor 42 / `processed=12` / `anchor_map=42` / event_bytes_min=353B / `probe_hits=52` / 盲区 2 / F701 5 —— 全 `_ok=true`，`instrumented=true`。
- **自纠留痕**：独立叶初版 B4 oracle 缺陷（抽 1 文档断言 blind=2）被自身器械自检判 `UNDECIDABLE`（D-T1），修正后 PASS；中间证据保留。

---

## 4. 变更档

`.trae/documents/20261113_模块0_WP04_D2边界.md`（rules-6 四章 + §五 实施结果；`status=已完成`，**不置 `已关闭`**——GN-004 未执行）。

---

## 5. F40 证据索引（九件套）

| 轮次 | run_id | 结果 | 证据根 |
|---|---|---|---|
| 实现叶（补强后，最终） | `20261113T165426Z_33856` | `{PASS:3}`，exit 0，2.32s，`orphans=[]` | `impl/wp04/evidence/20261113T165426Z/**` |
| 实现叶（补强前） | `20261113T163740Z_32456` | `{PASS:3}`，1.67s | `impl/wp04/evidence/20261113T163740Z/**` |
| 前置拒绝留痕 | `20261113T163731Z` | `{BLOCKED:3}`（`approval_required`，未 spawn） | `impl/wp04/evidence/20261113T163731Z/**` |
| 独立复跑（补强前） | `20261113T164319Z_20900` | `{PASS:3}`，1.646s | `impl/wp04/verify/evidence/20261113T164300Z/**` |
| 独立反事实 B1–B8 | `20261113T164810Z_21028` | `{PASS}`，`instrumented=true` | `impl/wp04/verify/evidence/**` |
| 独立复跑（补强后，最终） | `20261113T165802Z_10964` | `{PASS:3}`，2.185s，`orphans=[]` | `impl/wp04/verify/evidence/20261113T165801Z_recheck/**` |

**制品**：`impl/wp04/artifacts/{recall,oversize,contracts}/`（`f701_recall.json` / `oversize_cases.json` / `contract_cases.json` / `anchors_write_scan.txt` / `result.json`）+ `artifacts/summary.json` + `artifacts/fixtures/**`（确定性语料 + manifest）。

**产品模块指纹**：`u0_anchor_d2.py` SHA256 `A8F3ADD31EE8CFF5649C1B1DC87BB0E20B2550C2957D01312F39301AFABC97FF`（补强前后一致；补强只改探针）。

---

## 6. 叶 task_id 台账（逐字；source = GL-B 从 `task` 工具返回结果捕获）

| 节点 | subagent_type | actual_agent_id（逐字） | source | 状态 | 第二落点 |
|---|---|---|---|---|---|
| WP-04 Leaf-1（实现 + 通道 A 探针） | general | `ses_e2a43a22cffeD3ahvDIJDCr7wz` | GL-B 从 `task` 工具返回结果捕获 | **已完成（叶级）**；补强轮同 task_id 续接成功 | `impl/wp04/LEAF1_REPORT.md` |
| WP-04 Leaf-2（独立核验） | general | `ses_e2a36f4c2ffewE7hp35csv7b5O` | GL-B 从 `task` 工具返回结果捕获 | **已完成（独立核验）**；补强后复核同 task_id 续接成功 | `impl/wp04/verify/VERIFY_WP04.md` |

- 续接记录：Leaf-1 第二轮（补强 V1/V2）用同一 `task_id=ses_e2a43a22cffeD3ahvDIJDCr7wz`；Leaf-2 第二轮（补强后复核）用同一 `task_id=ses_e2a36f4c2ffewE7hp35csv7b5O`。两次续接均返回同一会话上下文（确认 V1/V2 与回归）。
- 嵌套：Leaf-1 / Leaf-2 均未再拉起子代理。
- **tasks.md §3.2 回填建议**（GL-B 未写 `.trae/specs/**`，避免越写面；建议主线程/下一波回填）：GL-B lead 行 `actual_agent_id` 可由主线程回填本波次 GL-B 会话 ID；WP-04 行建议填 Leaf-1 / Leaf-2 上述 ID。

---

## 7. 残差（不得写成已闭合）

| ID | 残差 | 性质 | 去向 |
|---|---|---|---|
| **GAP-D1** | CUI `change/add/unlink` 侧映射未改（本波次只证消费端不猜：非法 op 显式拒） | 跨层缺口 | WP-02 / 桥 |
| **GAP-D2** | 内容层 reverse 真值、`(path,content_oid)` 连接键 | 跨层缺口 | WP-02 / WP-08 |
| **GAP-A2** | O(k) 分片注入段；本模块无全表扫描 API | 规模缺口 | **WP-03** |
| **GAP-S1** | RDCW 溢出 `TRUE+0字节` 静默丢 | 变更源缺口 | **WP-05** |
| F8-G1 | >4KB 无逐条 visibility 字段（按片级 `DEGRADED` + 盲区清单降级，未加字段） | 契约缺口 | 回 WP-01 s0601 |
| R-WP04-V3 | `PROBE_HEADER_TEXT` 死常量 | nit | 后续清理 |
| R-WP04-V4 | rename 带 bytes 时索引元数据按契约保持不变 | 契约已定 | WP-08 对账留意 |
| R-WP04-V5 | 探针 `anchor_mismatch_ok` 归入 `selfcheck`，真实回归会先判 `UNDECIDABLE` 而非 `FAIL` | 可诊断性（非阻断） | 后续探针增强 |
| **R-WP04-V6** | **桥接线未做**：D2 模块已就绪并验证，但 `u0_http_bridge.py` 未接入（改桥需主线程文件级令牌）；本波次交付 = D2 事件消费**机制** + 探针，不是生产链路接线 | 集成缺口（按任务约定不自行改桥） | 主线程裁决 / 下一波（WP-08 桥侧） |
| C-AD-5 子面 | `pending→闭合 preflight 拒绝` 未实现 | 跨 WP | WP-08 |
| C-AD-13 整体 | 三条 `.anchors` 直写路径退役 | 跨 WP | WP-08 |
| 通道 B | 无 dev live boundary | 边界 | `BLOCKED(no_dev_live_boundary)` |

**已闭合（非残差）**：R-WP04-V1（ANCHOR-MISMATCH 动态例，探针 + 独立 B9）；R-WP04-V2（modify 承重，探针 + 独立 B8）。

---

## 8. 是否可进入 WP-03

**可以进入 WP-03（有条件）**，理由与前置：

1. WP-03 的输入 = 「事件→claim 边界」+「候选行口径」，二者已由本波次冻结并验证（组契约 §2/§4）；`candidate_rows()` 直接作为 WP-03 formatter 的输入集合。
2. WP-03 不得依赖本波次未闭合项：GAP-A2（分片 + O(k)）正是 WP-03 本体；GAP-D1/D2 的 CUI/内容层缺口不阻塞索引构建（WP-03 只消费 `ChangeRecord` + 候选行）。
3. **前置约束**：WP-03 必须复用本波次 `u0_anchor_d2.py` 的 D2 输出（不得另造第二套抽取）；分片 SQLite 不得改 `public/schema`（字段缺口回 WP-01 s0601）；`InjectionSegment` 唯一 formatter 落 WP-03。
4. 本波次**未**产生 WP-04 整体闭合；GN-004 / 人类 `[V]` 仍待。

---

## 9. 实际写过路径（GL-B 自证）

**GL-B 本波次写**：
1. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP04/GL_B_WP04_GROUP_CONTRACT.md`
2. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP04/GL_B_WP04_CLOSEOUT.md`（本文件）
3. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP04/ledger.json`
4. `.trae/documents/20261113_模块0_WP04_D2边界.md`（四章 + §五 实施结果）

**GL-B 未写**：`public/**`、`.anchors/**`、`.eureka/**`、`modules/模块14_崔判官系统/cui/**`、`u0_http_bridge.py`、`u0_hsg_signal.py`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。

**叶写面（由叶自证 + 独立核验核对）**：Leaf-1 = `u0_anchor_d2.py` + `impl/wp04/**`（artifacts/evidence/报告）；Leaf-2 = `impl/wp04/verify/**`。

**未执行**：未跑 dev/live；未重启共享核/桥；未 pip；未弹窗；未新建 `.anchors` 写入。
