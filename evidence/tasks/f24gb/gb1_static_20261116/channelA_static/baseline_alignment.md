# GB-A1 · 与既有 A1 静态结果的对照（只引用，不改写）

> 性质：对照说明，**不重跑、不改写**既有证据。本批只建入口 + 证据 schema。
> 事实源（只读）：`test_reports/f24gb/channelA/static/numbers_a1.json`（首轮 34 片）、
> `test_reports/f24gb/channelA/static/final/numbers_a1_final.json`（终态 34 片）。
> 两份 SHA-256（本批读取时）：
> - `numbers_a1.json` = `8770c7a43b02bee545c400a60876cae48d7479e51b39c233cde2fba1e98fff4d`
> - `numbers_a1_final.json` = `d387f833cf3850aaffb795c2324723434b176e0dbf54522c3ba86eaa056c9797`

---

## 1. 终态数字链（`numbers_a1_final.json`）

| 项 | 值 |
|---|---|
| 分片总数 | **34**（L0 9 / L1 17 / L2 8） |
| PASS | **32** |
| FAIL | **2** |
| BLOCKED | **0** |
| UNDECIDABLE / STALL / TIMEOUT | 0 / 0 / 0 |

### 1.1 两条 FAIL（均指向同一 intentional red 文件，不翻绿）

| shard | 终态 | 归因（引用原文） |
|---|---|---|
| `L1-g` | FAIL | `extra_legs[L1-g:detail]`：135 files → **134 PASS / 1 FAIL**；`remaining_red_file = src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts (FV-2a, FV-2b)`，定性为 **intentional red** |
| `R0/Fva-6tests` | FAIL | 同文件 `Fva2B3UnknownRunningEdge.test.ts`（FV-2a/FV-2b）导致的 4 files / 6 tests 腿红 |

> 两个 shard 的 FAIL 是**同一已知 intentional red** 的两次呈现；按六值原样保留，**未改写为 PASS**。

## 2. typecheck 残余（`extra_legs`，引用不改写）

| 腿 | 终态 | 说明 |
|---|---|---|
| `L0-e-node` | PASS | R7 修复后 tsgo exit 0；child RSS 766.762MB |
| `L0-e-web`（warm） | PASS | R8 修复后 tsgo exit 0；child RSS 1068.781MB；`rss_limit_mb=1536`、`rss_exception_ref=USER-20261107-RSS-1536` |
| `L0-e-web`（cold build） | **BLOCKED（残余）** | `cold_build_residual`：live-set 下界 ~1510.5MB / total 1537.9MB > 1536；`not_retried_this_round=true` → **仍为当前不可判定，不判产品红/绿** |

> 1536 例外仅限 cherry renderer-browser / web typecheck，需人类审批；**不得再高**；复跑通过才写 PASS。

## 3. 与首轮 `numbers_a1.json` 的差异（只引用）

首轮：`34` 片 = **PASS 16 / FAIL 4 / BLOCKED 14**；`known_blocker` = node/vitest 全量超 F40 默认 1024MB child-RSS 门，1536 例外当轮不下放。
终态：`34` 片 = **PASS 32 / FAIL 2 / BLOCKED 0**；差异来源（引用 `final/ledger` 与终态 attribution）：
- A-fix：L0-a D-T5 fixture `schemaVersion 1.9.0` → 114 passed；L1-a-1 route freeze 35→38 → 282 passed。
- R7/R8：typecheck node/web 修复（warm）→ exit 0。
- C-fix：L1-e-1 f27ClusterActions fixture → 43 passed。
- 其余 node/vitest 腿在 1536 审批下重跑或复用，BLOCKED 清零。
- `L2-c-1`、`L1-g`、`R0/Fva-6tests` 的最终归属见终态 shard 条目。

## 4. 本批为什么不重跑

1. **任务边界**：GB-A1 本批 = 入口 + 证据 schema（不跑重载全量）；重跑属后续批。
2. **写面隔离**：绝大多数分片的既有 runner（`run_l1_gb.py` / `run_l2_gb.py`）固定写入
   `test_reports/f24gb/channelA/static/{L1_gb,L2_gb}`；vitest/typecheck 会写 `modules/**`
   或 `cherry-studio-v1.9/**` 缓存。这些均在**本 WP 禁写面**内，故入口默认
   `BLOCKED(write_surface_guard)`，不执行。
3. **唯一例外**：`L0-b` 为最轻纯静态 smoke（6 tests、不 spawn dev、无显式外写），经 F40
   适配器执行并按 10+3 件留证（见 `evidence/L0-b/`）。它只证明**入口可执行**，**不代表**
   其余 33 片。
4. **证据复用前置门未在本批重验**：`GB-I5` 要求复用前验证 env/契约指纹；本批只引用既有
   结果，不宣称本轮 PASS。

## 5. 后续接续点

| 后续动作 | owner | 入口 | 备注 |
|---|---|---|---|
| 33 片全量重跑（含 L1-g 分片） | GB-A1 follow-up / GB-A-lead | `run_static_shards.py --execute <id>` | 需先解决 OUTDIR 重定向或取得外写授权 |
| 重载腿 1536 审批 | 人类 | 适配器 `--rss-limit-mb 1536 --approval-ref <ref>` | 仅 cherry renderer-browser / web typecheck |
| cold build 残余裁决 | GB-A-lead / 人类 | `resource_opt/results.json` | 当前 BLOCKED，不翻绿 |
| GB-B / RT 证据补齐 | 对应 lead | — | 本批不覆盖 B/RT |

> **状态声明**：本对照不构成 GB1 / CP-GB-A / CP-GB-final / A1 闭合；`mapping_verified` 等
> 仍由 R-05/GN-004 复核置真。
