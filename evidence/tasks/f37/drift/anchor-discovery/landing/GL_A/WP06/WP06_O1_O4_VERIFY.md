# WP-06 · O-1/O-4 收口独立核验报告（只读）

> 角色：收口文档独立核验叶（`general`，只读核验 + 仅写本报告）。
> 边界：不采信执行叶/Leaf-2/Leaf-3 自述；只读文件/JSON/字段/mtime 取证。**未跑 1e6 / F40 / dev / live**，未改产品、测试、证据、其它文档、`.trae/specs/**`、`current-note.md`。
> 核验根：`test_reports/f37/drift/anchor-discovery/`（下称 `AD/`）——`AD/landing/GL_A/WP06/`、`AD/impl/wp06/`、`AD/gn004/WP06/`、`.trae/documents/20261115_模块14_WP06_冷启动分片.md`。

## 0. 四要素

| # | 要素 | 内容 |
|---|---|---|
| ① | 核验对象 | `impl/wp06/artifacts/{summary.json,baseline_1e5.json}`、`impl/wp06/verify/{independent.json,schema.json,race.json}`、`landing/GL_A/WP06/{GL_A_WP06_GROUP_CONTRACT.md,GL_A_WP06_STATUS.md}`、`gn004/WP06/GN004_WP06_REVIEW.md §4 O-1..O-4`、变更档 `.trae/documents/20261115_模块14_WP06_冷启动分片.md`；产品只读 `cui/core/sharding.py` / `cui/root/*` / `cui/core/freshness.py` |
| ② | 方法 | JSON 解析、7 个 phase 与运行期制品逐字段对账、`red_first_aggregate` 17 条独立重算、三值来源对照、`.trae/specs` 内容核对、mtime/目录扫描、反事实两跑制 |
| ③ | 判定 | 5 个核验项（含 O-1..O-4）全部 **PASS**；0 FAIL。观察项见 §7 |
| ④ | 结论 | 收口口径与证据一致；O-2/O-3/O-4 的修补落地；O-1 仅留主线程建议（checklist 仍「未测」被如实保留）；**可交主线程** |

## 1. 实际观测动作（已发生）

1. `python json.load` 解析 `summary.json`（919 行）/`independent.json`/`schema.json`/`race.json`/`baseline_1e5.json` → 全部 VALID。
2. 抽字段：`overall/aggregate_scope/redfirst_scope/redfirst_all_non_tautological/findings/phases/key_numbers`。
3. 逐 phase 对账：`baseline_1e4 / baseline_1e5 / resume / nonblocking / contracts / f38 / publish_faults` 的 `measurements` 与对应运行期制品（`baseline_1e4.json`、`baseline_1e5.json`、`resume_final_unique.json`、`build_injection.json`、`contracts.json`、`f38.json`、`publish_faults.json`）逐键比较。
4. `red_first_aggregate` 17 条独立重算（`red_ok ∧ green_ok ∧ non_tautological`）。
5. 读 `GN004_WP06_REVIEW.md:122-135`（O-1..O-9）与 `:166-170`（附录 A）。
6. 读 `schema.json` 全文；读 `independent.json` 的 `numbers/closures/summary`。
7. 读 `.trae/specs/f37-anchor-discovery/checklist.md:32-51`（C-AD-7/10/17 行）+ mtime。
8. 读变更档全文（51 行）；检索 `1.53/1.78/1.780632/with_items`。
9. `Get-ChildItem` 读取 `sharding.py`/`tests/test_cui_sharding.py`/`tree.py`/`nodes.py`/`freshness.py` mtime；`AD` 全域 11-16 mtime 扫描；`impl/wp06/runs` 最新目录与 `1e6` 目录扫描。
10. 反事实两跑制（§6）。

## 2. 检查项判定（逐项 PASS/FAIL）

### B1 · summary.json 口径与测量未改 — **PASS**

| 子项 | 期望 | 实测 | 位置 | 判定 |
|---|---|---|---|---|
| JSON 合法 | 可解析 | `json.load` 成功 | `summary.json:1-919` | PASS |
| `overall` | `PASS` | `PASS` | `summary.json:5` | PASS |
| 7 phases 状态 | 均 PASS | `baseline_1e4/baseline_1e5/resume/nonblocking/publish_faults/contracts/f38` 全 `PASS` | `summary.json:6-…`（各 `phases.<x>.status`） | PASS |
| `baseline_1e5.elapsed_s` 未改 | `1.529614` | `1.529614`（且与制品 `baseline_1e5.json:19` 逐键相等） | `summary.json:69-71` | PASS |
| 其余 phase 测量未改 | 与运行期制品一致 | 7/7 phase 的 `measurements` 与对应制品**逐键相等**（`baseline_1e4` 0.284648 / `resume_a/b_final_rows` 10000 / `p95_ratio` 1.5853 / `manifests_validated` 30 / `f38` 103+37 / `fallback_items` 1000） | `summary.json` phases vs `artifacts/*.json`（均 mtime 11-15 23:34-23:35） | PASS |
| findings 3 条 P1 | 3 条，均 `fixed-verified` | `WP06-PUBLISH-RACE`（`:838`）、`WP06-RESUME-NO-REUSE`（`:857`）、`WP06-READ_SHARD-OK-ITEMS`（`:864`），`status` 均 `fixed-verified` | `summary.json:836-869` | PASS |
| `aggregate_scope` | 明示仅 Leaf-2 | `Leaf-2 phases only; Leaf-3 P1 dispositions appended by GL-A closeout; not a rerun` | `summary.json:4` | PASS |
| `redfirst_scope` | 明示 per-phase 权威 | 「aggregate 级 red_first 为空是设计；per-phase red_first 权威…17 条全部 …判定；aggregate_scope 仅 Leaf-2 phases」 | `summary.json:916` | PASS |
| `redfirst_all_non_tautological=true` 的前提 | 17 条全 true | 独立重算 17/17 全 `true`（`BAD_COUNT=0`） | `summary.json:915` + 重算脚本输出 | PASS |
| 后续 P1 处置指向 | 有 | `aggregate_note` 指向 `verify/independent.json` / `verify/schema.json` | `summary.json:917` | PASS |

补充：`independent.json` 的 `criteria_pass=59` / `criteria_fail=0`（`:825-826`）、`redfirst_all_non_tautological=true`（`:829`）、`closures` 两条 P1 均 `closed`（`:10`、`:22`；`closures` 段），与 `summary.json.findings` 的三条 `fixed-verified` 相容（第三条为 Leaf-2 自产）。

### B2 · 组契约 additive `with_items` 说明与语义 — **PASS**

| 断言 | 证据 | 判定 |
|---|---|---|
| 契约 §2 签名含 `with_items: bool=False` | `GL_A_WP06_GROUP_CONTRACT.md:48-50` | PASS |
| additive 说明：默认严格五值 `{state,rows}`、合规 `definitions.readiness` | `GROUP_CONTRACT.md:57` | PASS |
| `with_items=True` 返回 `{state,rows,items}`，**非 Readiness 形状**（`additionalProperties:false` 会拒绝） | `GROUP_CONTRACT.md:57`（§3.11 `:71` 同口径） | PASS |
| `items` 仅经 `read_all()` 或显式 opt-in；不改变冻结五值消费面 | `GROUP_CONTRACT.md:57,71` | PASS |
| 语义冻结 §3.7 `ok` 只有 `{state,rows}` | `GROUP_CONTRACT.md:67` | PASS |
| `read_all` items 口径（I-7） | `GROUP_CONTRACT.md:68`；`schema.json:37` `read_all_items=800` | PASS |
| 产品实现相符 | `sharding.py:922-927`（`with_items: bool = False`）、`:952` 透传、`:954` `read_all`、`:1008` `with_items=True`、`:1040` 聚合 `items` | PASS |
| 真 schema 断言（旧 bug 形状仍判非法） | `schema.json:27`（`ok default {state,rows}`；旧 `ok+items` 仍 schema-invalid）、`:29-36`（`ok_default_valid=true`、`ok_with_items_invalid=true`） | PASS |

### B3 · O-4 三跑口径与三值溯源 — **PASS**

| 文档 | 口径 | 位置 | 判定 |
|---|---|---|---|
| STATUS | `1.53–1.78s（三跑，均≤5s；GN-004 1.780632s）` | `GL_A_WP06_STATUS.md:16`（另 `:33` O-4 注） | PASS |
| 组契约 | 「三跑 **1.53–1.78s**（Leaf-2 1.529614 / Leaf-3 1.651203 / GN-004 audit 1.780632，均 ≤5s）」 | `GROUP_CONTRACT.md:79` | PASS |
| 变更档 | `1.53–1.78s（三跑，均≤5s；Leaf-2 1.529614 / Leaf-3 1.651203 / GN-004 1.780632）` | `.trae/documents/20261115_模块14_WP06_冷启动分片.md:42` | PASS |

三值来源核对（各自独立可复算）：

| 值 | 来源 | 实测 | 位置 |
|---|---|---|---|
| `1.529614` | Leaf-2 `artifacts/baseline_1e5.json` | `1.529614` | `baseline_1e5.json:19` |
| `1.651203` | Leaf-3 `verify/independent.json.numbers` | `1.651203` | `independent.json:544` |
| `1.780632` | GN-004 audit 附录 A / 运行 stdout | `1.780632` | `GN004_WP06_REVIEW.md:170`；`gn004/WP06/evidence_f40/gn004_wp06/01_probe_gn004_wp06_audit.py/stdout.log:49` |

`1.53–1.78` 对三值（两位小数呈现）覆盖；反向用 `1.53–1.65` 判为不一致（§6 R1）。

### B4 · O-1 主线程建议 + `.trae/specs/**` 未被本叶修改 — **PASS**

| 断言 | 证据 | 判定 |
|---|---|---|
| STATUS 含 O-1 主线程建议（C-AD-7 / C-AD-10 / C-AD-17 建议文案） | `GL_A_WP06_STATUS.md:43-49`（表头明写「本叶不写 `.trae/specs/**`」，`:45`） | PASS |
| checklist 仍「未测」（O-1 现状未变） | `checklist.md:38`（C-AD-7）、`:41`（C-AD-10）、`:48`（C-AD-17） | PASS |
| 本叶未写 `.trae/specs/**` | 本叶写面仅两份报告；`checklist.md` / `tasks.md` 本轮内容核对为未改（仍「未测」） | PASS（说明见 R-3） |

> 口径说明：`checklist.md` mtime `2026-11-16 07:59:12`、`tasks.md` `08:06:20` 早于本轮收口文档（08:11-08:15），且**不能以 mtime 单独证明谁写了什么**；本叶的证明是（a）本叶全程只做读操作、写面仅两份报告；（b）checklist 三行内容仍为「未测」，与 GN-004 O-1 所述现状一致，未被改写成 PASS。

### B5 · 产品/测试未改、无 1e6 / 新 F40 — **PASS**

| 子项 | 期望 | 实测 | 判定 |
|---|---|---|---|
| `sharding.py` mtime | `2026-11-15 23:31:58` | `2026-11-15 23:31:58`（48331 B） | PASS |
| 测试文件 | 未改 | `tests/test_cui_sharding.py` mtime `2026-11-15 23:32:13`（与 WP-06 实现轮同批） | PASS |
| `impl/wp06` 最新 F40 运行 | 无 11-16 新 run | `impl/wp06/runs/` 最新 `all_reverify2_locked`（23:34:48）、`verify/runs/probe_f38_refix`（23:38:11）；11-16 仅有 `artifacts/summary.json` 元数据追加（08:12:51） | PASS |
| 无 1e6 产物 | 无 | `impl/wp06/**`、`landing/GL_A/WP09/**` 无含 `1e6` 的目录/文件 | PASS |
| `summary.json` 08:12 写入的性质 | 仅元数据追加 | 新增键 `aggregate_scope/redfirst_scope/aggregate_note` + Leaf-3 两条 findings；7/7 phase `measurements` 与 23:34 制品逐键相等 | PASS |

## 3. JSON 校验记录

| 文件 | 结果 |
|---|---|
| `impl/wp06/artifacts/summary.json` | **VALID** |
| `impl/wp06/artifacts/baseline_1e5.json` | **VALID** |
| `impl/wp06/verify/independent.json` | **VALID** |
| `impl/wp06/verify/schema.json` | **VALID** |
| `impl/wp06/verify/race.json` | **VALID** |

## 4. 产品 / 测试 / 证据 mtime

```
cui/core/sharding.py               2026-11-15 23:31:58   48331 B
tests/test_cui_sharding.py         2026-11-15 23:32:13   21062 B
cui/root/tree.py                   2026-11-15 22:30:31  119442 B
cui/root/nodes.py                  2026-11-15 22:11:50   49381 B
cui/core/freshness.py              2026-11-16 00:20:12   49363 B   （只读；WP-05 叶修复，非本轮）
```

`sharding.py` mtime 与本轮文档写入（08:11-08:15）无交集，支持「本轮收口不改产品」。

## 5. 独立重算（摘要）

- `red_first_aggregate`：dict，17 条；逐条 `red_ok ∧ green_ok ∧ non_tautological` → **全部 true**（BAD_COUNT=0）；声明值 `true` 与重算一致。
- `phases` 对账：7/7 与制品 `measurements` 逐键相等（`extra_keys=[]`、`diffs=[]`）。
- `race.json`：`p95_ratio=2.6117`、`race_failures=0`（`race.json:16-17`）与 `summary.phases.nonblocking` 口径同源；`independent.json` 记录的 `race_p95_ratio=2.6117`（`numbers` 段）一致。

## 6. 反事实与红先证（两跑制）

| # | 判据 | RED（期望 `AssertionError`） | GREEN | 结果 |
|---|---|---|---|---|
| R1 | 1e5 三跑区间 | `1.53–1.65` 不覆盖 `1.780632` → AssertionError | `1.53–1.78` 覆盖（两位小数呈现）→ 通过 | RED_OK / OK |
| R2 | WP09 pack-on 口径（跨包核对） | 改 `status/verdict/decision=pending*` → AssertionError | 实际 ledger 全匹配 → 通过 | RED_OK / OK |
| R3 | 17 条非恒真 | 翻转任一 `non_tautological=false` → AssertionError | 实际 17/17 → 通过 | RED_OK / OK |
| R4 | `baseline_1e5.elapsed_s` 未改 | 文档写 `1.487208`（另一跑）→ 与制品 `1.529614` 不符 → AssertionError | summary 与制品均 `1.529614` → 通过 | RED_OK / OK |

**器械自检（D-T1 规避）**：R1 首版裸浮点比较会把 `1.529614<1.53`、`1.780632>1.78` 误判为红（器械假红）；已改为按文档两位小数呈现精度 `round(v,2)` 比较，红/绿区分力保持。观测动作（读文件、JSON 解析、字段比对、目录扫描）均已实际发生。

## 7. 残差 / 观察项（不构成 FAIL）

- **R-1（aggregate 语义）**：`summary.json:913` `"red_first": {}` 为空是设计；该文件其余字段已明示 per-phase 权威（`:916-917`），自动门若只读 aggregate `red_first` 会误读 —— 建议后续消费方按 `redfirst_scope` 解析（已在文档侧消除歧义）。
- **R-2（探针产物与证据域的耦合）**：`summary.json` 在 11-16 08:12 被追加元数据（含 Leaf-3 P1 disposition），属证据域文件；本叶判定其「测量未改」依据为 7/7 制品逐键相等，而非 mtime。
- **R-3（O-1 仍未执行）**：checklist C-AD-7/10/17 仍「未测」，`tasks.md` 侧此前已写 WP-06 实现/核验完成——这是 GN-004 O-1 指出的「锚点状态未传播」，属**主线程 `[V]` 前动作**，不作为本轮 FAIL；本叶未写 `.trae/specs/**`。
- **R-4（外围支线耗时）**：`freshness.py` 11-16 00:20:12 属 WP-05 叶修复（`RESULTS_FINAL_20261115.md:6`），与本 WP 无写面交叠。
- 已知且已披露：WP-06 无生产接线 / 无通道 B（`GN004_WP06_REVIEW.md:134` O-9）；零片 manifest 边界（O-5）、half-shard 为术后构造（O-6）、历史未加锁 37.5s 已披露（O-7）——均不在本轮 O-1/O-4 核验范围，不据此判红。

## 8. 结论

- **WP-06 O-1/O-4 收口包：PASS**（B1–B5 全 PASS，0 FAIL）。
- O-2 additive 说明与语义在产品/契约/证据三侧一致；O-3 的 aggregate 口径已显式限定为 Leaf-2，且 `redfirst_all_non_tautological=true` 经 17/17 独立重算成立；O-4 的 `1.53–1.78s（三跑，均≤5s）` 在 STATUS / 组契约 / 变更档三处一致，三值均可溯源；O-1 仅留主线程建议，checklist 仍「未测」被如实保留。
- **可交主线程**（供其 `[V]` 前更新 `.trae/specs/f37-anchor-discovery/checklist.md`）；本报告**不是闭合声明**。

## 9. 实际写过路径（本叶）

- `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP06/WP06_O1_O4_VERIFY.md`（本文件）
- `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/WP09_PACK_ON_VERIFY.md`（WP-09 报告，写面授权内）
- 另：仓库外临时脚本 `C:\Users\jopsa\AppData\Local\Temp\opencode\wp_verify_probe.py`（判据复算，不属工程写面）

未写：`impl/**` 证据、`landing/GL_A/WP06` 其它文件、`.trae/**`（含 `.trae/specs/**` 与变更档）、`current-note.md`、产品/测试代码。
