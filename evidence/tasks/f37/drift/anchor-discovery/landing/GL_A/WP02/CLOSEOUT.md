# GL-A · WP-02 收口包（2026-11-14）

> 组 lead：GL-A（持久核与变更源）。
> **现行口径（2026-11-16 同步）**：**持久化口径闭合**（机制面 + L4 独立核验 + 人类裁决）；**端到端 Δ100 字面红转 WP-09**（F median 322.5397ms >50；非 WP-02 持久化面）；**R1–R6 残差保留**（R1 sqlite append 无 1MB 帧守卫 / R2 Δ100 F 对 before 镜像敏感 / R3 crash 上界未标定 / R4 `replay_journal(0)` 瞬时物化 / R5 单条 >256KB 未测 / R6 durable truncate 未显式 fsync）。不宣称「端到端闭合 / WP-02 整体闭合」，闭合仍归人类 `[V]`。
> **旧表述引文（保留为历史）**：「状态：**未闭合（机制面已实现且经 L4 独立核验；Δ100 字面红 + R1/R2 待裁决）**」「不宣称 WP-02 已验收/闭合；闭合归 GN-004 + 人类 `[V]`」。

## 0. 一句话

CUI durable 持久核（WAL/NORMAL/批/缓存 + reverse 256KB 分段/清单/流式 + legacy 回退）已落地：
1e4 baseline **13.15s（L4 14.38s）≤30s**、无 204、读回 N/N、真 kill 崩溃恢复 0 丢失；
但 **Δ100 字面（ingest+checkpoint）= 322–532ms > 50ms（红）**，storage 口径（ingest+fsync）= 30–38ms；
口径维度与 R1（sqlite 无 1MB 帧守卫）须呈 GN-004/人类裁决。

## 1. 交付物索引

| 项 | 路径 |
|---|---|
| 变更档（rules-6 四章 + 结果） | `.trae/documents/20261113_模块14_WP02_CUI持久核.md` |
| 组契约/冻结接口/台账/残差 | `GROUP_CONTRACT.md` |
| 本收口包 | `CLOSEOUT.md` |
| 叶产物（L1/L2 自检） | `leaves/L1/**`、`leaves/L2/**` |
| 探针（L3） | `probes/**`（`RUNBOOK.md`、`common.py`、5 个 probe、crash writer/verifier） |
| 正式证据（L3，F40） | `evidence/RESULTS.md`、`evidence/RESULTS.json`、`evidence/RAW_EXTRACT.json`、`evidence/runs/20261114_wp02_{A,A2,B1,B2}/**` |
| 独立核验（L4） | `verify/VERIFY_REPORT.md`、`verify/probe_independent.py`、`verify/runs/**` |

## 2. 机制 / 文件

| 文件 | 机制 |
|---|---|
| `cui/adapters/sqlite/storage.py` | durable：WAL + `synchronous=NORMAL` + `wal_autocheckpoint=0` + 缓存 seq/offset + 批提交（仅 journal append，默认 500）+ `put_node` INSERT-first + `fsync`/`close` 提交；legacy：FULL + 逐对象 commit |
| `cui/core/journal.py` | `append(retain=False)`；段帧不驻留（恢复仍验链） |
| `cui/core/runtime.py` | `ingest` durable `sync=False`；reverse 小载荷旧单帧 / 大载荷 256KB 分段 + 清单（保留 `checkpoint_*`，api 兼容）+ `paths` 上限化 + 两格式恢复 + 段级流式迭代 |

开关：`CUI_DURABLE_MODE=durable|legacy`、`CUI_DURABLE_BATCH`（默认 500）、`CUI_DURABLE_SEGMENT_BYTES`（默认 262144，clamp [4096,1MB)）。
**`cui/api.py` 零改动**（清单沿用 `kind="reverse_delta"` + `checkpoint_*`，head 重建不动）；`public/**`、HTM1 索引零改动。

## 3. 实测数据（F40；L3 正式 + L4 独立）

| 判据 | 门槛 | L3 | L4（独立） | 判定 |
|---|---|---|---|---|
| 1e4 baseline | ≤30s | **13.1499s**（ingest 2.90 + ckpt 10.25） | **14.3813s**（2.56 + 11.82；另两跑 13.37/17.46） | ✅ |
| 无 `CUI-E-204` | 0 | durable 全程无 | durable 全程无 | ✅ |
| 读回 N/N | 10000/10000/10000 | ✅ | ✅ | ✅ |
| reverse 分段 | 段≤256KB、帧≤1MB、N/N | 9 段 / max 261,945B / 帧 360,738B | 9 段 / max 261,797B / 帧 361,982B | ✅ |
| 长路径清单 | 清单≤256KB | — | 164,072B（路径 1,261 字符，N=2000） | ✅ |
| 崩溃恢复（真 kill） | 0 丢失 / 非静默 | confirmed 1000 = events/reverse/tree 1000；integrity ok | 同；PID 31996 一致且退出 | ✅ |
| Δ100 字面（F） | ≤50ms | **387.0ms**（6 轮中位；322.5ms 复核） | **531.6ms**（带 before） | ❌ **红** |
| Δ100 storage（P） | ≤50ms | **30.07ms** | **38.05ms** | ✅（补充口径） |

RED：legacy memory 4000 → `CUI-E-204`；legacy sqlite 4000 → 96.8s + 单帧 1,164,705B；无 checkpoint 消融 → 崩溃判据 `AssertionError`；删段 → `CUI-E-302`。
器械自检：kill PID 一致且退出、journal rows>0、段数>0、seq/root 非空、verifier observed、`orphans=[]`、avail ≥7,460MB、RSS 峰值 194MB。

## 4. 叶 task_id 台账（逐字）

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| L1 存储 | general | `ses_e2a432006ffeVbF7ZKeM3B7NJU` | 已交付 |
| L2 reverse | general | `ses_e2a42e8c5ffeKdpS6IvSduMV0c` | 已交付 |
| L3 探针/证据 | general | `ses_e2a4298c3ffee8cWkrcnVgCGF4` | 已交付 |
| L4 独立核验 | general | `ses_e2a0d791dffeTINgvqGIqOwTh4` | 已交付 |

四叶均无嵌套（无下级 task_id）。

## 5. 残差（详见 GROUP_CONTRACT §9）

- **G-Δ100-F**：Δ100 字面红（322–532ms >50ms）→ 裁决点。
- **G-Δ100-P**：storage 口径 30–38ms ≤50ms → 是否采信由裁决方定。
- **R1**：sqlite `append_journal` 无 1MB 帧守卫（WP-02 前即存在）；legacy sqlite 可静默落 >1MB。
- **R2**：Δ100 F 对 `before` 镜像敏感。
- **R3**：L3 crash 上界 `n+100` 无标定（L4 `==n` 通过）。
- **R4**：`replay_journal(0)` 瞬时物化段行（1e5 未评估）。
- **R5**：单条记录 >256KB 边界未测；**R6**：durable truncate 未显式 fsync；**R7**：`u0_anchor_d2.py` 属 GL-B WP-04（非本组写面）。
- GAP-A1/A2 不在 WP-02（WP-03/06）；GAP-P1/P2 机制面已解。

## 6. 是否可进入 WP-05/06

**条件下放行（不得当作已验收输入）**：WP-02 冻结的持久化接口（journal/CAS/tree/checkpoint 水位、批提交、缓存 seq/offset、reverse 段/清单）已可用并被 L4 独立核验；
但 **Δ100 字面红 + R1/R2 未裁决**，因此：
- 可进行 WP-05/06 的**设计准备/接口消费**；不得宣称 WP-02 闭合；
- 进入正式实现前，须先由主线程/GN-004/人类裁决 Δ100 口径与 R1，并按 rules-6 回写变更档；
- 若裁决维持字面口径，则 Δ100 的 tree/checkpoint 成本应另立工作包（不属 WP-02 持久化面）。

> **2026-11-16 同步**：上列「不得宣称 WP-02 闭合」中的「闭合」仅指**端到端/整体**；**持久化口径已闭合**（人类裁决），**Δ100 端到端已转 WP-09**（见 §0 现行口径）。R1–R6 残差持续保留。

## 7. 写面自证（GL-A + 叶）

- GL-A：`GROUP_CONTRACT.md`、`CLOSEOUT.md`、`.trae/documents/20261113_模块14_WP02_CUI持久核.md`。
- L1：`cui/adapters/sqlite/storage.py`、`leaves/L1/**`。
- L2：`cui/core/runtime.py`、`cui/core/journal.py`、`leaves/L2/**`。
- L3：`probes/**`、`evidence/**`。
- L4：`verify/**`。
- **未写**：`public/**`、`.anchors/**`、`.eureka/**`、`.trae/rules/**`、`current-note.md`、HTM1 索引、`cui/api.py`、cherry。
- 无 dev/live、无共享核/桥重启、无 pip、无弹窗；测试装置均无窗 + finally 清理（`orphans=[]`）。
