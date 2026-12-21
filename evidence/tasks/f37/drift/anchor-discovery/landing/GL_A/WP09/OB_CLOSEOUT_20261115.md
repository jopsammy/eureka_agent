# WP-09 · OB 收口登记（OB-2 … OB-6 · 2026-11-15）

> 角色：WP-09 收口 Leaf-D（general 文档/台账叶）。**只做收口文档与 ledger；不改产品代码。**
> 本文件逐条登记 OB-2..OB-6 的状态 / 证据 / 去向；**最终闭合归 GL-A / GN-004 / 人类**，本文件**不是闭合声明**。
> 数字以 `verify/VERIFY_REPORT_FINAL_PACK.md` + `ledger.json` 为准；本轮**未改任何数字**。

## 0. 人类裁决（本轮原文口径）

- **WP-09 1e4 median ≤50 PASS**。
- **不跑 1e6**；1e4 证据已足够。
- `pack` 默认 on/off **待用户裁**，未裁前**不翻转**。

> **裁决更新（2026-11-15 追加，原文保留）**：人类已裁 **`CUI_TREE_NODE_PACK` 默认 on**（OB-2 见 §1 更新行）；**pack prev 链 retention 归 WP-08**；1e5 Δ 61.28ms 为非目标残差。上述"待用户裁"为**历史引文**，不再作为现行口径。

据此 ledger：`target_met_1e4=true`、`verdict=PASS_USER_MEDIAN_LE_50`、`closeout_status=docs_complete_pending_pack_default_and_review`、`can_close_wp09=false`（诚实：仍有门未闭）。**2026-11-15 追加后**：`status=pack_on_decided_retention_wp08_pending_review`、`closeout_status=docs_complete_pack_on_decided_pending_gn004_and_human`、`can_close_wp09=false` 不变（GN-004 + 人类 `[V]`）。

## 1. OB-2 · pack 默认 on/off（**已裁：on**）

> **2026-11-15 裁决更新（追加）**：OB-2 **已由人类裁决为 on**；下文表格中的 "待用户裁 / pending" 为**旧表述引文**，保留以便回溯。`pending=false`、`status=decided_on_by_user`、`destination="on (user ruling)"`（见 `ledger.json.ob_status.OB-2_pack_default`）。**本轮产品零改动**——代码本已默认 on。

| 项 | 内容 |
|---|---|
| 状态 | **已裁 on（human ruling 2026-11-15）**；旧表述引文 = "记录，未翻转；当前代码默认 **on**；最终 on/off **待用户裁决**" |
| 证据 | `cui/root/tree.py:104-122`，`_node_pack_enabled()` 在 `raw is None` 时 `return True`（`tree.py:118`）；`VERIFY_REPORT_FINAL_PACK.md §3` 代码事实 |
| 本轮动作 | 仅在文档/ledger 记录裁决；**未改产品、未翻转默认**（代码本就是 on） |
| v3 回退 | `CUI_TREE_NODE_PACK=0` 仍可用（v3 逐节点 CAS；本组 `delta_f_v3_retraction` 功能 PASS，median 46.5932ms） |
| 去向 | **on（user ruling）**；旧"不得把 pending 写成已裁"针对未裁时，现已裁，按裁决写 |

> 说明：代码事实（默认 on）与"最终是否保留 on"是两个问题。前者已独立核对为 on；后者**已由人类裁决为 on**（2026-11-15），裁决本身不改变代码。

## 1b. retention 归属（新增 · 2026-11-15）

| 项 | 内容 |
|---|---|
| 内容 | pack `prev` 链随 checkpoint 历史增长（冷启整链加载），需 retention / compaction |
| 归属 | **WP-08**（`retention_owner=WP-08`） |
| 边界 | **不是 WP-09 的门**，不阻塞 WP-09 的 GN-004/人类审查；不在本 WP 内实现 |
| 证据 | `VERIFY_REPORT_FINAL_PACK.md §8.1`；`ledger.json.residuals[0]` |

## 2. OB-3 · sqlite GC blob hash（pre-existing · WP-08）

| 项 | 内容 |
|---|---|
| 状态 | **登记，非 WP-09 红**；pre-existing，归 **WP-08**；本轮**未修 storage** |
| 现象 | `get` 返回 raw，而 `object_oid=sha256(stored)`；GC 的 blob 分支用 raw 比对 → 恒 `CUI-E-226` |
| 证据 | `VERIFY_REPORT_FINAL_PACK.md §1` 第 22 行、`§4` GC 行、`§8.2`；`A_pack_delta_v2/delta_f_pack_default` 内 GC check：abort `CUI-E-226 hash_mismatch`，abort_oid = **blob**（非 packed、非 node row），marked 14409→swept/tombstoned 0，verify_after ok |
| 结论 | v3/v4 均现，**非 pack 引入**；不影响 pack 正确性；但"GC 无损"承诺在真实 sqlite 后端不成立 |
| 去向 | WP-08 对账修复；WP-09 不据此判红 |

## 3. OB-4 · ledger 口径（已修）

| 项 | 内容 |
|---|---|
| 状态 | **fixed** |
| 改动 | `ledger.json`：新增 `user_verdict`；`verdict=PASS_USER_MEDIAN_LE_50`；`closeout_status=docs_complete_pending_pack_default_and_review`；`can_close_wp09=false`；新增 `remaining_gates` / `ob_status` / `git_baseline` / `closeout_f40_run:null`；`status_prior` 保留旧状态 |
| 证据 | 本目录 `ledger.json`（经 `python -m json.tool` 校验 VALID，见 §7） |
| task_id | **L1/L2/L3/L4/GL-A 逐字保留**（见 ledger `leaves`）；本轮**未伪造新 ID**；`GROUP_CONTRACT.md §7` 的 L2 ingest id 与本 ledger 的 `L2_followup` id 不同，二者均原样保留、不合并 |
| 去向 | GL-A / GN-004 / 人类复核 |

## 4. OB-5 · 过强表述（已修，旧文保留）

| 项 | 内容 |
|---|---|
| 状态 | **fixed** |
| 旧表述（引文） | `status="1e4_target_met_critical_not_closed"`；`verdict="PASS_CRITICAL"`；正文"**1e4 字面目标达成（临界 PASS）**" |
| 新表述 | "**用户裁决 median ≤50 PASS；仍负载敏感（记录样本）；不据此宣称闭合**" |
| 负载敏感性 | run A 6 样本中 **3 个 >50ms（59.9064 / 52.8073 / 50.3669）**；旧引文为 2 个（59.91 / 52.81），R3 机械修正为 3/6；中位 45.2163 压线过；高负载窗口前 L4 pack on 曾达 56–71ms；判据为 6 轮中位 |
| 证据 | ledger `final_results.delta100_f_compact_ms_default_pack`（`load_sensitive=true`、`samples_over_50_run_A`）；`VERIFY_REPORT_FINAL_PACK.md §2.2` 临界声明 |
| 旧文保留 | `CLOSEOUT_FINAL_20261115.md` / `RESULTS_FINAL_20261115.md` 原文未删；本收口另加修订段并附旧表述引文，避免静默改写 |

## 5. OB-6 · git baseline 注（已补）

| 项 | 内容 |
|---|---|
| 状态 | **fixed** |
| 事实 | 模块14 **未被 git 跟踪**：`git status --porcelain modules/模块14_崔判官系统/cui` → `??`；`git ls-files … | Measure-Object -Line` → **0** 行 |
| 含义 | **无机械 git diff baseline**；本轮只读证据 + 文件快照/哈希为准 |
| 禁止 | **不得声称 git diff 证明**任何产品变更 |
| 证据 | ledger `git_baseline`；`VERIFY_REPORT_FINAL_PACK.md §3.1`（`runtime.py`/`storage.py` 未跟踪、无基线 diff） |
| 去向 | 记录事实；后续如需机械 diff baseline 需另立前置工作 |

## 6. 剩余门（阻塞闭合，不得写成已闭）

> **2026-11-15 裁决更新**：OB-2 已裁（on）→ 从门中移除；retention 归 WP-08（非本 WP 门）。下表第 1 行为旧口径引文，保留以便回溯。

1. ~~**OB-2**：`CUI_TREE_NODE_PACK` 最终 on/off **待用户裁**（当前默认 on，未翻转）。~~ **→ 已裁 on（2026-11-15）**
2. **GN-004** 独立审查**未闭合**。
3. **人类 `[V]`** 闭合**未授予**。
4. 上述全过，方可宣称 WP-09 闭合；本文件仅为 **docs ready for GL-A/GN-004**。

**归 WP-08、不属 WP-09 门**：pack prev 链 retention/compaction；sqlite GC blob hash（OB-3）；v1–v4 旧 reader。

## 7. ledger JSON 校验

- 命令：`python -m json.tool test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/ledger.json`
- 结果：**exit 0 → JSON VALID**（本轮记录，未附 F40 run）。
- **2026-11-15 Pack on 裁决轮复验**：`python -m json.tool ledger.json` → **exit 0 / JSON VALID**（写完 `pack_default_decision` / `retention_owner` / `ob_status.OB-2` 后复跑）。
- 说明：本轮为**纯文档/台账收口**，**无 F40 正式运行**，`ledger.json.closeout_f40_run=null`；未伪造任何 F40 run。

## 8. 本轮写面与边界

- 只写：`landing/GL_A/WP09/**`（`ledger.json`、`OB_CLOSEOUT_20261115.md`、`CLOSEOUT_FINAL_20261115.md`、`GROUP_CONTRACT.md`、`RESULTS_FINAL_20261115.md` 的修订段）。
- 未写：`cui/**` 产品代码、`public/**`、HTM1、`.trae/**`、`.eureka/**`、`.anchors/**`、cherry、根 `AGENTS.md`、`current-note.md`、其它 WP 目录。
- 未做：翻转 pack 默认、跑 1e6/dev/live、重启核/桥、pip、F40 正式运行。
