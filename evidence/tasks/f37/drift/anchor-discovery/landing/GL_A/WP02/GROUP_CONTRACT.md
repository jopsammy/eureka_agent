# GL-A · WP-02 组级契约与持久化基线（frozen 2026-11-13）

- 组 lead：GL-A（持久核与变更源）
- 波次：W2（F-7 6 波）；WP-01 契约门已闭（五类 schema 落 `public/schema/anchor/`，只读）
- 性质：**组级基线与叶契约**；不产生 PASS；闭合归 F40 证据 + 独立核验 + GN-004。
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md §13, tasks.md §2 WP-02, topology.md §1.1/§3/§6/§7/§10, checklist.md C-AD-7}`；
  `gap-plan.md §1.3`；`gap/GAP_REPORT.md §2.3/§2.4/§3.1`。
- 变更档：`.trae/documents/20261113_模块14_WP02_CUI持久核.md`

## 1. 组目标（WP-02 交付）

1. WAL + `synchronous=NORMAL` + 批 500 + 缓存 seq/offset（GAP-P1/P4）。
2. reverse 256KB 分段 + 清单 + 流式 undo（GAP-P2）。
3. `CUI_DURABLE_MODE=legacy` feature flag 回退。
4. 验收：1e4 baseline ≤30s、Δ100 ≤50ms、无 `CUI-E-204`、读回 N/N、崩溃恢复（真 kill/重启，不丢已确认写、不产生静默 FRESH）。
5. 证据九件套（F40）；红先证 + 归因锚 + 器械自检。

## 2. 写面隔离（硬）

| 节点 | 允许写 | 禁止写 |
|---|---|---|
| GL-A（本 lead） | 本目录（组契约/基线/收口/台账）、变更档 `.trae/documents/20261113_模块14_WP02_CUI持久核.md` | 产品代码、`public/**`、`.anchors/**`、`.eureka/**`、`.trae/rules/**`、`current-note.md` |
| L1 存储叶 | `cui/adapters/sqlite/storage.py`（仅此文件）与 `landing/GL_A/WP02/leaves/L1/**` | 其他产品文件、`cui/api.py`、`cui/core/**`、`public/**`、HTM1、`.trae/**` |
| L2 reverse 叶 | `cui/core/runtime.py`、`cui/core/journal.py` 与 `landing/GL_A/WP02/leaves/L2/**` | 其他产品文件、`cui/api.py`、`cui/adapters/**`、`public/**`、HTM1、`.trae/**` |
| L3 探针叶 | `landing/GL_A/WP02/probes/**`、`landing/GL_A/WP02/leaves/L3/**` | 产品代码、`public/**`、`.trae/**` |
| L4 独立核验叶 | `landing/GL_A/WP02/verify/**` | 产品代码、实现叶证据目录（只读） |

- **`cui/api.py` 禁改**；如确需改 → 返回闸门包给主线程取文件级令牌（本批预计不需要）。
- 契约字段缺口 → 回 WP-01 s0601，不得就地加字段。

## 3. 冻结接口（L1/L2/L3 必须一致）

### 3.1 环境开关

| 变量 | 默认 | 取值 | 说明 |
|---|---|---|---|
| `CUI_DURABLE_MODE` | `durable` | `durable` \| `legacy` | legacy = WP-02 前行为（FULL + 逐对象 commit + 单帧 reverse） |
| `CUI_DURABLE_BATCH` | `500` | int ≥1 | 每 N 次 **journal 记录追加**提交一次（durable）；CAS/tree/checkpoint 写共享当前事务，不单独触发提交 |
| `CUI_DURABLE_SEGMENT_BYTES` | `262144` | int，clamp [4096, 1048576) | reverse 段有效载荷上限 |

- core 不得 import adapters；`runtime.py`/`journal.py` 直接读 env；`storage.py` 直接读 env。
- 非法值：批量 min 1；段大小 clamp；模式非法按 `durable`（并在 status/探针记录实际生效值）。

### 3.2 耐久语义（冻结）

- `ingest()` = 受理（durable 下可缓冲，`journal.append(sync=False)`）。
- 批量提交边界：**journal 记录追加**使 pending ≥ `CUI_DURABLE_BATCH` → COMMIT + BEGIN；`put/put_node/publish_checkpoint/write_root` 等 CAS/tree 写共享当前事务，不单独触发提交（持久边界仍为 `fsync_journal`/`checkpoint`/`close`）。
- durable 打开时设 `PRAGMA wal_autocheckpoint=0`（避免每次批提交触发 WAL checkpoint）；`cache_size` 可设 -65536、`temp_store=MEMORY`（不改语义）。
- `checkpoint()` 返回 = 持久：`publish_checkpoint` + `write_root` + `fsync_journal` 落盘；reverse 段 + 清单在此后同一/紧随提交边界持久。
- `fsync_journal()` = 提交当前事务并重开写事务（durable）；legacy 保持原 `commit`。
- `close()` = 提交 + 关闭。
- 崩溃恢复：只保证**已提交**事务存活；未提交缓冲可丢（显式文档化，不写成 FRESH）。

### 3.3 journal 帧/记录格式（durable reverse）

- 段记录：`kind="reverse_delta_segment"`，字段：
  `checkpoint_root`、`checkpoint_seq`、`segment_id`（0 基）、`payload={"records":[{"path":str,"value":{...}}], "digest": sha256(canonical_json(records_list))}`、
  `idempotency_key="reverse_delta_seg:{root}:{seq}:{i}"`。
- 清单记录：`kind="reverse_delta"`（**沿用旧 kind，保证 `cui/api.py` head 重建不改**），字段：
  `checkpoint_root`、`checkpoint_seq`、`checkpoint_manifest_oid`、`checkpoint_coverage`、`paths`（**分段时上限化**：最多 256 条 + `paths_count` + `paths_digest`，见下）、
  `payload={"segmented":true, "segment_count":N, "total_records":M, "segments":[{"seg_id":i,"records":c,"bytes":b,"digest":d}], "reverse":{}}`、
  `idempotency_key="reverse_delta:{root}:{seq}"`。
- **清单自身必须 ≤ `CUI_DURABLE_SEGMENT_BYTES` 且 ≤1MB**：`paths` 取排序后前 256 条（`paths_truncated=true`），并写 `paths_count`、`paths_digest=sha256(canonical_json(全部路径))`；完整路径集合可由段记录逐段恢复（不得因清单截断而丢映射）。
- 小载荷（整帧 canonical JSON ≤ `CUI_DURABLE_SEGMENT_BYTES` 且 ≤1MB）仍写旧单帧：
  `kind="reverse_delta"`, `payload={"reverse":{...}}`（f38 兼容，必需）。
- 每帧必须 ≤1MB（`journal.encode_frame` 保持硬校验，不调大）；每段 ≤ segment_bytes。
- 恢复：同时支持旧单帧、段+清单；清单存在且所有段 digest 校验通过才组装该 checkpoint 的 reverse。

### 3.4 存储缓存

- durable 打开时加载一次 `last_seq/last_hash/next_offset`（`SELECT … ORDER BY seq DESC LIMIT 1`）；
- 每次 append 用缓存计算 offset/seq/prev_hash，不再逐次 SELECT；
- `truncate_journal` 后重载缓存；单写者前提（写锁）不变；
- 幂等查询保留（`journal(idem)` 建索引，`CREATE INDEX IF NOT EXISTS`）。

## 4. 叶任务与验收（可并行）

| 叶 | 任务 | 闭合判据 | 证据落点 |
|---|---|---|---|
| L1 | sqlite durable/legacy + 批 + 缓存 | 1e3 smoke：durable 较 legacy 明显加速；seq/offset/幂等/truncate 契约不破；`CUI_DURABLE_MODE=legacy` 行为等同旧 | `leaves/L1/**` |
| L2 | reverse 自适应分段 + 清单 + 恢复 | 1e4 reverse 分段帧 ≤256KB、清单段数/记录数正确、重开恢复 N/N；旧单帧格式不破 | `leaves/L2/**` |
| L3 | F40 探针/证据（依赖 L1+L2） | 五 case：1e4 baseline、Δ100、读回 N/N、无 204、真 kill 崩溃恢复；每判据 RED+GREEN + 器械自检 | `probes/**` + `evidence/runs/**` |
| L4 | 独立核验（不采信自述） | 独立复跑 + 代码事实核对 + 四值结论 | `verify/**` |

- L3 探针必须经 `test_reports/_harness/test_entry_adapter.py` 执行（唯一入口），证据九件套。
- 叶产物不得写 `public/**` / HTM1 / `cui/api.py` / `.trae/**` / `current-note.md`。

## 5. 红先证 / 归因锚 / 器械自检（L3 必做）

- 每判据两跑：RED（反事实断言/消融，必须 `AssertionError`）+ GREEN（正向通过）；拍脑袋窗口常量禁止。
- 1e4 baseline RED：同判据（≤30s）在 **legacy 消融**（`CUI_DURABLE_MODE=legacy`，N 按 legacy 实测底噪标定，首选 N=4000，实测 >30s）上必红；GREEN：durable 1e4 ≤30s。
- 无 204 RED：legacy 大载荷（~3000 条 add）必抛 `CUI-E-204`；GREEN：durable 1e4 无 204。
- 读回 RED：legacy 204 后读回 <N（判据必红）；GREEN：durable 读回 N/N。
- 崩溃恢复 RED：消融（无 checkout/用 legacy 逐条 commit + kill 前未 checkpoint）→ 已提交计数不一致必须红；GREEN：durable checkpoint 后 kill → confirmed N/N。
- 归因锚三件套：缺陷栈（`CUI-E-204` 原文 + `journal.py:73`）、日志/计数行、注入前后状态快照。
- 器械自检：真 kill 的 PID 与子进程 PID 一致且进程已退出；journal 行数 >0；段帧数 >0；checkpoint seq/root 非空。

## 6. 共享装置窗口与资源

- 唯一测试入口 F40；`case ≤120s`、`whole ≤300s`、`step/stall 30s`、`RSS<1GB`、`avail≥6144MB`、finally 清理。
- 同一时刻仅 1 个重性能 case；探针 `creationflags=0x08000000` 无窗；不碰共享核/桥/人类 Cherry；不跑 dev/live。
- 每 case 独立临时目录（`tempfile.mkdtemp`），结束删除；不删既有证据目录。

## 7. 失败回退

| 失败 | 回退 |
|---|---|
| durable 持久化回归 | `CUI_DURABLE_MODE=legacy`；回滚 L1 改动 |
| reverse 分段/恢复缺陷 | `CUI_DURABLE_MODE=legacy`（单帧）；回滚 L2 改动 |
| 性能不达标 | 保 partial 证据；调批/段参数（有标定）后重跑；不得放宽判据 |
| 崩溃恢复失败 | 保留现场；回 W2 检查点；不得把 BLOCKED 写成 PASS |

## 8. 叶 task_id 台账（由 GL-A 从 task 工具结果逐字捕获）

| 叶 | subagent_type | actual_agent_id | 来源 | 状态 |
|---|---|---|---|---|
| L1 存储 | general | `ses_e2a432006ffeVbF7ZKeM3B7NJU` | GL-A 从 `task` 工具返回结果逐字捕获 | 已交付（存储面）；L4 独立核验 0.1–0.4 已证 |
| L2 reverse | general | `ses_e2a42e8c5ffeKdpS6IvSduMV0c` | GL-A 从 `task` 工具返回结果逐字捕获 | 已交付（reverse 面）；L4 独立核验 0.5–0.11 已证 |
| L3 探针/证据 | general | `ses_e2a4298c3ffee8cWkrcnVgCGF4` | GL-A 从 `task` 工具返回结果逐字捕获 | 已交付（A/A2/B1/B2 证据） |
| L4 独立核验 | general | `ses_e2a0d791dffeTINgvqGIqOwTh4` | GL-A 从 `task` 工具返回结果逐字捕获 | 已交付（`verify/VERIFY_REPORT.md`） |

> 嵌套：四叶均未再拉起 subagent（无下级 task_id）。L4 自身 id 由 GL-A 逐字捕获。

## 9. 残差登记（本波次不闭合）

**已解决（仅指机制面）**：

- GAP-P1（FULL + 逐对象 commit）：durable 1e4 baseline **13.15s（L3）/ 14.38s（L4）**，≤30s；legacy 消融 4000 = 96.8s（>30s）作反事实。
- GAP-P2（反向 Δ 单帧 >1MB → `CUI-E-204`）：durable 1e4 reverse **9 段**（max payload 261,945B / L4 261,797B），无 204，读回 N/N；legacy memory 4000 必抛 204（RED）。

**未闭合 / 裁决点（不得写成已完成）**：

| # | 残差 | 状态 | 去向 |
|---|---|---|---|
| **G-Δ100-F** | Δ100 字面（100 change ingest + **checkpoint**）≤50ms：L3 **387.0ms**、L4 **531.6ms**（带 before 镜像）→ 红 | **未闭合（产品红，字面口径）** | 主线程 / GN-004 / 人类裁决口径；不静默换维度 |
| **G-Δ100-P** | Δ100 storage 口径（100 change ingest + `journal.fsync()`）：L3 **30.07ms**、L4 **38.05ms** → ≤50ms | 已测（补充证据，非字面 GREEN） | 与 `gap-plan §3` 原型 `apply_delta` 同维；是否采信由裁决方定 |
| **R1** | sqlite `append_journal` 无 1MB 帧守卫；legacy sqlite 可落 1,164,705B 单帧而不抛 204 | 事实登记（WP-02 前即存在；非回归） | L1/后续批补守卫，或契约显式登记 sqlite 例外 |
| **R2** | Δ100 F 对 change 是否带 `before` 敏感（322.5 vs 531.6ms） | 口径风险 | 随 G-Δ100-F 一并裁决 |
| **R3** | L3 `crash_green` 上界 `n+100` 无标定依据 | 测试窗口（D-T1） | L4 用 `==n` 独立通过；后续收紧 |
| **R4** | 段帧不驻留仅对 `Journal._records` 成立；`replay_journal(0)` 仍瞬时物化全部段行 | 内存残差 | WP-06/08 流式 replay；1e5 未评估 |
| **R5** | 单条记录 >256KB 时该段可 >segment_bytes（Windows 路径上限下不可达） | 边界未测 | 超长路径策略批 |
| **R6** | `Journal.recover` 的 truncate 修复在 durable 下未显式 fsync | 低风险观察 | 后续批（幂等，不丢已提交） |
| **R7** | `modules/模块0_核适配层/u0_anchor_d2.py`（mtime 落窗） | 非 WP-02 写面：文件头自述 **WP-04**，属 GL-B 并行 W2 | GL-B 对账 |
| GAP-A1 | memory 后端 1GB 交叉点 ≈2.15e6 | 不在 WP-02（memory 未改） | WP-03/06 |
| GAP-A2 | 注入段全扫 O(N) | 不在 WP-02 | WP-03 |
| 崩溃窗口 | checkpoint 发布与 reverse 持久之间的窗口沿用旧行为 | 未扩大、未宣称原子 | 记录 |

## 10. 判定与去向（GL-A 结论）

- **机制面**：durable 持久核（WAL/NORMAL/批/缓存）、reverse 分段+清单+恢复、legacy 回退、崩溃恢复 0 丢失、读回 N/N、无 204 —— **已实现并经 L4 独立核验（代码事实 + 独立复跑）**。
- **验收面**：`Δ100 ≤50ms` 字面口径 **红**（322–532ms）；`Δ100` storage 口径 30–38ms（≤50ms）。**维度未裁决前不得宣告 WP-02 已验收 / 闭合**。
- **进入 WP-05/06 的建议**：可在「WP-02 冻结持久化接口已可用 + Δ100 字面红与 R1/R2 已知」前提下**条件下放行**给 WP-05/06 的设计准备；**不得**把 WP-02 当作“已验收输入”，不得宣称闭合。Δ100 口径与 R1 须先呈 GN-004 / 人类裁决并回写变更档。
