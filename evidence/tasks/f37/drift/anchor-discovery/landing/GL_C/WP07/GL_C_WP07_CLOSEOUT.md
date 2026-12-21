# GL-C · WP-07（多写者）组级收口 / 闸门包

> **O-R3-5 修正（后加，2026-11-15）**：本文件正文中「W-VERIFY-1 = 未闭合」「无静默丢写」为**首轮历史表述**。现状：
> - **W-VERIFY-1 已于 WP-08 修复**（`u0_anchor_index._reload_mmr` 在写事务内重载 peaks）；其验收判据 = **C-AD-19**（顺序两实例 + 锁关闭反事实；见 `C_AD_19_RESULT.md` / `C_AD_19_REGISTRATION.md`）。§3 表中「未闭合」「须作为 WP-08 首发」为历史状态，不再代表现状。
> - **C-AD-15 的「无静默丢写」作用域** = **CAS 调用方 + 单写者（开锁）**；**不是无条件**，也**不承诺多写者**。详见 `C_AD_19_REGISTRATION.md §3`。
> - 原始正文保留不改（以便回溯）。

> **状态更新（2026-11-16 同步）**：**C-AD-19 = PASS（判据）**；**GN-004 R4 = CAUTION-PASS**（HARD=0 / SOFT_BLOCK=0；O-R3-1..6 已实际闭合）；W-VERIFY-1 已由 WP-08 修复。**WP-07 整体仍未闭合**——**不承诺真实并发多写者**；R4 跨片 2PC 未解；C-AD-19 文本/证据列缩写观察保留；待人类 `[V]`。旧「GN-004 未自主发起」为历史表述。

- 日期：2026-11-15
- 角色：GL-C 组级 lead（一致性与边界；本轮 WP-07，后续继续持有 WP-08）
- 组级基线：`GL_C_WP07_GROUP_CONTRACT.md`；数据：`RESULTS.md`；台账：`ledger.json`
- 变更檔：`.trae/documents/20261115_模块14_WP07_多写者.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-07, topology.md §10.5, checklist.md C-AD-15}`

---

## 0. 组级判定（三值，不收口整体）

**旧表述引文（历史）：WP-07 = 已闭合（叶级 + 通道 A + 独立核验，限 C-AD-15 范围）**；**现行（2026-11-16）**：C-AD-19 = PASS（判据）、GN-004 R4 = CAUTION-PASS、**WP-07 整体未闭合**（不承诺真实并发多写者；R4 跨片 2PC；待人类 `[V]`）。「多写者下 root/MMR 承诺」= 未闭合（W-VERIFY-1 已由 WP-08 修复，见 `C_AD_19_RESULT.md`）。

- C-AD-15（无静默丢写 / 争用显式 busy / kill 后 `integrity_check=ok` / `accepted==applied+explicitly_rejected`（幂等重复单列）/ 两写者 20/20 / naive RMW 反例红先证）：**PASS**（通道 A + 独立核验双证）。
- 实现：`storage.py` 立即事务 + `busy_timeout`；`u0_anchor_index.py` 版本列（内部 `row_version`）+ 立即事务承重；WP-03 回归 93 tests OK、冒烟 5/5、WP-03 专项 9/9。
- **不宣称整体闭合**：GL-C 不自行宣称；最终验收归主线程 / GN-004 / 人类。`W-VERIFY-1` 未解前不得宣称 root/MMR 多写者安全。

---

## 1. 验收证据（索引）

| 判据 | 证据 | 结果 |
|---|---|---|
| 无静默丢写 | `impl/evidence_f40/20261115T141500Z_wp07_full/`（R2）、`impl/verify/evidence_f40/20261115T141953Z_verify/`（twowriter raw truth） | ✅ 两写者 20/20；`final_row_version=40==applied` |
| 争用显式 busy | 同上（R3/busy） | ✅ `IDX-E-BUSY` / `CUI-E-206`，无静默 |
| kill 后 `integrity_check=ok` | 同上（R4/kill） | ✅ 未提交不可见；损坏库可检出 |
| 计数守恒 + 幂等单列 | 同上（R2 43=40+3、R6 10000=10000+0、R5 幂等单列） | ✅ |
| 两写者 20/20 + naive RMW 红先证 | 通道 A R1/R2 + 独立 naive/twowriter | ✅ 双证 |
| 1e4 | R6 / scale1e4 | ✅ accepted=applied=10000，0.17–0.19s |
| WP-03 未破 | Leaf-1 93 tests + WP-03 9/9；Leaf-3 独立 wp03 检查 | ✅ 投影==ROW_FIELDS、root/peaks 不变 |
| F40 六值 | 两次 run：`PASS:6` / `PASS:7`，exit 0，`orphans=[]` | ✅ |

---

## 2. 机制留痕（二选一报备）

| 层 | 选择 | 理由 |
|---|---|---|
| CUI `storage.py` | **立即事务**（`BEGIN IMMEDIATE` + `busy_timeout`） | OQ-O/Q13 推荐 (a)；journal seq 为读-改-写计数，立即事务串行化即时消除静默丢写；不改 WAL/NORMAL |
| HTM1 `apply_changes` | **版本列**（内部 `row_version`）+ 立即事务承重 | 任务显式要求 index `apply_changes` 版本列；内部列不入 `ROW_FIELDS`，不改公开 schema；`expected_versions` 提供显式 CAS（陈旧写 fail-closed） |

---

## 3. 闸门包 / 未闭合项

| ID | 项 | 状态 | 去向 |
|---|---|---|---|
| **W-VERIFY-1** | 两写者并发持久化 MMR 被按实例覆盖（`leaf_count=21` vs 期望 `41`）；行数据正确但 root/MMR 承诺静默缺失对方叶 | **未闭合**（不在 C-AD-15 计数范围） | **WP-08**（多写者 root 对账）；未解前不得宣称 root/MMR 多写者安全 |
| R4 | `router.db` ↔ `shard_n.db` 跨库非原子（无 2PC） | 承接 GL-B 残差 | WP-08 |
| WP07-BUSY | busy 超时默认 5000ms（env 可调） | 已登记 | 运维 |
| GN-004 | **R4 = CAUTION-PASS**（HARD=0 / SOFT_BLOCK=0；`gn004/WP07_R4/`） | 已发起 | 人类 `[V]` 仍待 |
| G2 | 全局现状同步 | 归主线程 | LAND-G2 |

---

## 4. 是否可交主线程 / 进入 WP-08

**建议：可交主线程；可进入 WP-08，但须把 `W-VERIFY-1` 作为 WP-08 首发项（多写者 root 对账）。**

- WP-07 的 C-AD-15 在通道 A + 独立核验双证下成立；代码事实无矛盾；WP-03 无回归。
- **限制**：不得以 WP-07 结果宣称「多写者下 root/MMR 承诺安全」——该面由 `W-VERIFY-1` 明确标为未闭合，归 WP-08。
- 若主线程要求「WP-07 必须同时保证 root/MMR 多写者安全」→ 需扩大范围（MMR peaks 重算/合并 + 回归），当前**未做**，应回闸门包裁决。

---

## 5. 叶 task_id 台账（逐字；GL-C 从 `task` 工具结果捕获）

| 节点 | subagent_type | actual_agent_id（逐字） | 状态 | 第二落点 |
|---|---|---|---|---|
| Leaf-1（实现） | general | `ses_e207ae246ffemNIBZIYy1lXITw` | 已完成（叶级） | `impl/LEAF1_REPORT.md` |
| Leaf-2（通道 A + F40） | general | `ses_e2075c7dbffexVghsbmuDLsQnd` | 已完成（叶级） | `impl/LEAF2_REPORT.md` |
| Leaf-3（独立核验） | general | `ses_e206f6f58fferr95suUOe6c8KG` | 已完成（独立） | `impl/verify/VERIFY_WP07.md` |

- 三叶均无再嵌套子代理（未再拉起下级）。
- 无续接（各叶一次闭合）；无 ID 丢失。

---

## 6. 实际写过路径（GL-C / 三叶）

**产品代码（仅这两文件）**：
1. `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`
2. `modules/模块0_核适配层/u0_anchor_index.py`

**D 档**：
3. `.trae/documents/20261115_模块14_WP07_多写者.md`

**组包**：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/**`
- `GL_C_WP07_GROUP_CONTRACT.md`、`RESULTS.md`、`GL_C_WP07_CLOSEOUT.md`、`ledger.json`
- `impl/{LEAF1_REPORT.md,LEAF1_SMOKE.py,LEAF1_WP03_CHECK.py,LEAF2_REPORT.md,probe_wp07.py,worker_wp07.py,results/**,evidence_f40/**}`
- `impl/verify/{independent_wp07.py,independent_result.json,VERIFY_WP07.md,results/**,evidence_f40/**}`

**未写**：`cui/core/runtime.py`、`cui/root/tree.py`、`cui/cbor.py`、`cui/root/nodes.py`（GL-A 在用）；`public/**`、`.anchors/**`、`.eureka/**`、cherry、`.trae/rules/**`、`.trae/specs/**`、根 `AGENTS.md`、`current-note.md`。

**未执行**：未跑 1e6/1e7、未跑 dev/live、未重启核/桥、未 pip、未弹窗；重活（>30s）持 `heavy_case_lock`（Leaf-2 整轮 7.172s，锁已释放）；Leaf-3 5.383s 未取锁且未抢他路锁。
