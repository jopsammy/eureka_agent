# WP-09 · Pack-on 收口包 · 独立核验报告（只读）

> 角色：收口文档独立核验叶（`general`，只读核验 + 仅写本报告）。
> 边界：不采信执行叶自述；只读文件/JSON/字段/mtime 取证。**本轮未跑 F40 / 1e6 / dev / live**，未改产品、证据、其它文档、`.trae/specs/**`、`current-note.md`。
> 核验根：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/`（下称 `WP09/`）。

## 0. 四要素

| # | 要素 | 内容 |
|---|---|---|
| ① | 核验对象 | `WP09/{ledger.json,CLOSEOUT_FINAL_20261115.md,RESULTS_FINAL_20261115.md,OB_CLOSEOUT_20261115.md,GROUP_CONTRACT.md}` + 证据 `WP09/verify/VERIFY_REPORT_FINAL_PACK.md`、`WP09/verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`；产品只读 `cui/root/tree.py`、`cui/root/nodes.py` |
| ② | 方法 | JSON 解析（`json.load`，等价 `python -m json.tool`）、逐字段比对、文档与 ledger 交叉对照、mtime 取证、证据目录扫描、反事实两跑制 |
| ③ | 判定 | 3 个核验项全部 **PASS**；无 FAIL。观察项见 §6（不构成 FAIL） |
| ④ | 结论 | Pack-on 收口包与 ledger 一致；产品未翻转、本轮无产品改动；`can_close_wp09=false` 诚实；**可交主线程**进入 GN-004/人类 |

## 1. 实际观测动作（已发生）

1. 读取 `WP09/ledger.json` 全文（291 行）。
2. 读取四份文档全文：`CLOSEOUT_FINAL_20261115.md`（81 行）、`RESULTS_FINAL_20261115.md`（50 行）、`OB_CLOSEOUT_20261115.md`（104 行）、`GROUP_CONTRACT.md`（250 行；§8/§9/§10 逐读）。
3. `python json.load` 解析 ledger：`VALID`（§3）。
4. 字段抽查输出：`status/verdict/decision/product_change_this_round/retention_owner/can_close_wp09/OB-2..OB-6/scale_1e5`。
5. `Get-ChildItem` 读取产品 mtime；`read` 工具读 `tree.py:98-127`（含 `116-118`）。
6. 扫描 `WP09/verify/runs/**` 目录与 `20261115T2248Z_FINAL_PACK_DEFAULT/**` 九件套；读 `A_pack_delta{,_v2}/summary.json`、`A_pack_delta/delta_f_pack_default/result.json`。
7. 检索 `VERIFY_REPORT_FINAL_PACK.md` 的 45.2163/34.4528/39.7699/46.5932/112.4036/61.28/retention 行。
8. 对 `anchor-discovery` 全域按 mtime ≥ 2026-11-16 00:00:00 扫描，确认 WP09 本轮仅文档级写入（08:11:19 / 08:11:35 / 08:12:08 / 08:15:16 / 08:15:24）。
9. 反事实两跑制脚本（§5），RED = 期望 `AssertionError`，GREEN = 期望通过。

## 2. 检查项判定（逐项 PASS/FAIL）

### A1 · ledger.json 结构与口径 — **PASS**

| 子项 | 期望 | 实测 | 位置 | 判定 |
|---|---|---|---|---|
| JSON 合法 | 可解析 | `json.load` 成功 | `ledger.json:1-291` | PASS |
| `status` | `pack_on_decided_retention_wp08_pending_review` 或等义 | `pack_on_decided_retention_wp08_pending_review` | `ledger.json:6` | PASS |
| `verdict` | `PASS_USER_MEDIAN_LE_50` | 同值 | `ledger.json:15` | PASS |
| `pack_default_decision.decision` | `on` | `on` | `ledger.json:17` | PASS |
| `pack_default_decision.product_change_this_round` | `false` | `false` | `ledger.json:20` | PASS |
| `retention_owner` | `WP-08` | `WP-08` | `ledger.json:22` | PASS |
| `can_close_wp09` | `false` | `false` | `ledger.json:12` | PASS |
| `remaining_gates` 仅 GN-004/人类；retention 明示非门 | 是 | 3 条门（GN-004 / 人类 `[V]` / 「全过方可闭合」）+ 第 4 条明写 `NOT a WP-09 gate: ... retention ... owned by WP-08` | `ledger.json:32-37`（非门声明 `:36`） | PASS |
| OB-2 | `decided_on_by_user` + `pending:false` | `decided_on_by_user` / `false` | `ledger.json:209-210` | PASS |
| OB-3 去向 | `WP-08` | `destination=WP-08` | `ledger.json:223` | PASS |
| OB-4/5/6 | 均 `fixed` | `fixed` / `fixed` / `fixed` | `ledger.json:226,230,234` | PASS |
| 1e5 残差 | 61.28 非目标 | `baseline_s=38.3, delta_ms=61.28, note=non-target for WP-09; recorded` | `ledger.json:103-107` | PASS |
| F40 诚实性 | 本轮无 F40、不伪造 | `closeout_f40_run:null`；历史 `f40_runs` 原样保留 | `ledger.json:198-199` | PASS |

### A2 · 四份文档与 ledger 一致 — **PASS**

| 断言 | CLOSEOUT | RESULTS | OB | GROUP_CONTRACT | 判定 |
|---|---|---|---|---|---|
| pack 默认 on 已裁 | `:75` | `:5`, `:50` | `:17-29` | `:238` | PASS |
| retention 归 WP-08 且非 WP-09 门 | `:79` | `:38`, `:50` | `:31-38`, `:91` | `:239` | PASS |
| 1e4 median ≤50 PASS | `:10`, `:77` | `:13` | `:9` | `:240` | PASS |
| 1e5 Δ 61.28 非目标 | `:13`, `:78` | `:22`, `:41` | `:13` | `:241` | PASS |
| `can_close_wp09=false` 仍成立 | `:6`, `:80` | `:4`, `:5` | `:15` | `:243` | PASS |
| 旧「待裁」仅作引文/历史 | `:3`, `:5-6`, `:76` | `:3`, `:48`, `:50` | `:11`, `:13`, `:19`, `:86` | `:224`, `:228`, `:238` | PASS（见 R-1） |
| 明确不宣称闭合 | `:80` | `:5` | `:4`, `:89` | `:243` | PASS |

一致性补充：`VERIFY_REPORT_FINAL_PACK.md:12,19-22,64-68` 的 L4 三次中位 45.2163 / 34.4528 / 39.7699ms、v3 46.5932ms、legacy 112.4036ms、1e5 61.28ms（`§1` 表 23 行）与 ledger `:41-107` 同值；`A_pack_delta_v2/summary.json` 的 `run_id=20261115T144557Z_8704` 与 ledger `f40_runs[1].run_id`（`:187`）一致（UTC 14:45:57 = 本地 22:45:57）。

### A3 · 产品未翻转 / 无本轮 F40 / 无 1e6 — **PASS**

| 子项 | 期望 | 实测 | 判定 |
|---|---|---|---|
| `tree.py` mtime | `2026-11-15 22:30:31` | `2026-11-15 22:30:31`（119442 B） | PASS |
| `nodes.py` mtime | `2026-11-15 22:11:50` | `2026-11-15 22:11:50`（49381 B） | PASS |
| `tree.py:116-118` 默认 on | `raw is None → return True` | `116: raw = os.environ.get("CUI_TREE_NODE_PACK")` / `117: if raw is None:` / `118: return True` | PASS |
| 无本轮 F40 run | 无新 run | `WP09/verify/runs/` 最新目录 = `20261115T2248Z_FINAL_PACK_DEFAULT`；11-16 仅 5 份文档写入（08:11-08:15） | PASS |
| 无 1e6 | 无 1e6 产物 | `WP09/**` 及 `impl/wp06/**` 下无含 `1e6` 的目录/文件 | PASS |

### A4 · JSON / 证据落盘 — **PASS**

- `ledger.json` → **VALID**（`python json.load`，与 `OB_CLOSEOUT_20261115.md:93-98` 记录一致）。
- 证据包九件套齐备：`20261115T2248Z_FINAL_PACK_DEFAULT/{A_pack_delta,A_pack_delta_v2,B_n1e5,C_contracts,D_regression,E_pack_repeat}/<case>/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}`。
- 透明披露：`A_pack_delta/`（run `20261115T144544Z_28900`）为 **BLOCKED 3（preflight 审批缺 `--approved-overrun`，未 spawn）**；PASS 轮为 `A_pack_delta_v2/`（`20261115T144557Z_8704`，PASS 3 / FAIL 0，58.912s）。`VERIFY_REPORT_FINAL_PACK.md` 明列（§运行表 + 证据索引），ledger 指向 v2 的 PASS run —— 无把 BLOCKED 当 PASS 的错读。

## 3. JSON 校验记录

| 文件 | 结果 |
|---|---|
| `WP09/ledger.json` | **VALID** |
| `WP09/verify/runs/.../A_pack_delta/summary.json` | VALID（`run_id=20261115T144544Z_28900`，cases 含 BLOCKED） |
| `WP09/verify/runs/.../A_pack_delta_v2/summary.json` | VALID（`run_id=20261115T144557Z_8704`，cases PASS） |
| `WP09/verify/runs/.../A_pack_delta/delta_f_pack_default/result.json` | VALID（`status=BLOCKED`, `wall_trigger=preflight`） |

## 4. 产品 mtime / 未翻转证据

```
tree.py    2026-11-15 22:30:31  119442 B
nodes.py   2026-11-15 22:11:50   49381 B
```

两者 mtime 早于本轮文档写入（11-16 08:11-08:15），与 ledger `product_change_this_round=false`、`write_surface_this_round` 仅 5 份 `WP09/**` 文档（`ledger.json:284-290`）自洽；`tree.py:118` `return True` 证明「默认 on」是既有代码事实而非本轮翻转。

## 5. 反事实与红先证（两跑制）

| # | 判据 | RED（反事实断言，期望 `AssertionError`） | GREEN（正向） | 结果 |
|---|---|---|---|---|
| R1 | 1e5 三跑区间覆盖 | 写成 `1.53–1.65` → 不覆盖 `1.780632` → **AssertionError** | `1.53–1.78` 覆盖三值（按两位小数呈现精度）→ 通过 | RED_OK / GREEN OK |
| R2 | ledger pack-on 口径 | 把 `status/verdict/decision` 改为 `pending*` → 判据 **AssertionError** | 实际 ledger 全字段匹配 → 通过 | RED_OK / GREEN OK |
| R3 | `redfirst_all_non_tautological` | 翻转 `red_first_aggregate` 任一 `non_tautological=false` → **AssertionError** | 实际 17/17 全 true → 通过 | RED_OK / GREEN OK |
| R4 | `baseline_1e5.elapsed_s` 未被改 | 文档值写 `1.487208`（另一跑值）→ 与制品 `1.529614` 不符 → **AssertionError** | summary 与 `baseline_1e5.json` 均 `1.529614` → 通过 | RED_OK / GREEN OK |

**器械自检（D-T1 规避）**：R1 首版用裸浮点闭区间比较，对 `1.529614 < 1.53`、`1.780632 > 1.78` 会误判为红（器械假红）。已按「文档以两位小数呈现」的语义改用 `round(v,2)` 后比较，红/绿区分力保持（`1.53–1.65` 仍红、`1.53–1.78` 绿）。观测动作均已实际发生（读文件、JSON 解析、字段比对）。

## 6. 残差 / 观察项（不构成 FAIL）

- **R-1（文档卫生）**：`CLOSEOUT_FINAL_20261115.md:5` 与 `RESULTS_FINAL_20261115.md:48` 在「修订提示 / OB 收口注」追加块中出现旧口径「pack 默认 on/off 待用户裁」，未在同一行做引号标注；但同文件头部已声明「旧表述引文」（`CLOSEOUT:3`）且后继段明确取代（`CLOSEOUT:6,76`；`RESULTS:50`），无读者可据此认定现行仍 pending。建议后续净化时把这两处也显式加「旧表述引文」标记（不属本轮 FAIL）。
- **R-2（证据域元数据追加）**：`impl/wp06/artifacts/summary.json` 的 mtime 为 11-16 08:12:51（晚于其 11-15 23:34 运行），属 W-06 收口轮元数据追加（见 WP06 报告），与 WP-09 无冲突。
- **R-3（其它支线活动）**：11-16 00:20–08:20 期间 `GL_C`/`wp05`/`wp08` 有大量新证据写入，非本方支线、不影响 WP-09 结论。
- **R-4（非本轮范围）**：`cui/core/freshness.py` mtime = 2026-11-16 00:20:12（WP-05 叶修复 host 名，见 `RESULTS_FINAL_20261115.md:6`），本轮未触碰、不纳入 WP-09 翻转判定。
- 已披露且不判红的既有事实：`ledger.json:200-205` 模块 14 未跟踪、无机械 git diff baseline；`residuals`（`:248-253`）pack prev 链增长归 WP-08、sqlite GC blob hash 归 WP-08、v1–v4 旧 reader 归 WP-08、1e5 61.28ms 非目标。

## 7. 结论

- **WP-09 收口包：PASS**（A1–A4 全 PASS，0 FAIL）。
- Pack 默认 **on 已由人类裁决**且**本轮产品零改动**（代码本就 on，`tree.py:118`）；retention 明确归 WP-08 且非 WP-09 门；1e4 median ≤50 为 PASS 判据，1e5 61.28ms 为非目标残差；`can_close_wp09=false`（GN-004 + 人类 `[V]` 未闭）表述诚实。
- **可交主线程**（进入 GN-004 / 人类 `[V]`）；本报告**不是闭合声明**。

## 8. 实际写过路径（本叶）

- `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/WP09_PACK_ON_VERIFY.md`（本文件）
- `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP06/WP06_O1_O4_VERIFY.md`（WP-06 报告，写面授权内）
- 另：仓库外临时脚本 `C:\Users\jopsa\AppData\Local\Temp\opencode\wp_verify_probe.py`（仅内存判据复算，不属工程写面）

未写：`WP09/**` 其它文件、`impl/**` 证据、`.trae/**`、`current-note.md`、产品代码。
