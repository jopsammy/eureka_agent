# f39 · S-D3b · W1 机器收口 brief

> **身份**：S-D3b（f39 W1 机器收口叶）· 2026-11-07
> **结论**：**f39 未闭合、W1 未闭合、V2 治理账本未签收、GN-004 / 人类 [V] 未取得**。本 brief 只报告本轮正式证据与缺口。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（2026-11-07，只读）。
> **写面**：f39 `ledger/**` + `note.md` + `.trae/documents/20261107_模块0_f39W1收口.md` + `test_reports/f39/**`。未写 `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS；未重启共享核/桥。

---

## 一、T3/T4 适配器化复跑（F40 唯一入口）

**运行门**：`case=120s / whole=300s / step/stall=30s`；whole 300s 走 `--approved-overrun --approval-ref F39-SD3B-20261107`；未超 5min 单轮。适配器状态 = 脚本退出码；产品值另记于 `case_*.json`。

| 轮次 | Shard | 适配器六值 | 产品值 | wall | 判读 |
|---|---|---|---|---|---|
| preflight r1 | preflight | BLOCKED | — | 0.012s | 审批门：whole=300s 未带 overrun，**未 spawn** |
| preflight r2 | preflight | **PASS** | — | 5.826s | 端口/owner/app 一致性、kernel/bridge/api、provider、UI 全 PASS |
| T3 r1 | t3_kernel_k | **PASS** | PASS | 25.772s | 首次适配器化，K 含 3 层孙 |
| T3 r2 | t3_kernel_k | **PASS** | PASS | 17.451s（整轮 17.481s） | **最终 T3 证据**；K=`[ses_e4c0bc509ffeR1BBJ51W8TTgMO]`，leaf_stopped=true（3ms），target_in_K=false |
| T4 r1 | t4_product_ui | STALL | — | 30.994s | **器械缺陷 D-T2**：probe 静默无 heartbeat；非产品红 |
| T4 r2 | t4_product_ui | FAIL | FAIL | 33.156s | **fixture/D-T4**：kernel B idle 但 UI 投影未收敛就动作；affected=0 |
| T4 r3 | t4_product_ui | FAIL | FAIL | 26.957s | **fixture/D-T4**：同上，加了投影门但目标终止后 B 出现新 run 残留 |
| T4 r4 | t4_product_ui | FAIL | UNDECIDABLE | 106.237s | **fixture**：root 列表渲染滞后，tree_not_ready；未注入（后确认 stray 树并 abort 清理） |
| T4 r5 | t4_product_ui | FAIL | UNDECIDABLE | 11.526s | **fixture**：panel 未开，root_not_rendered；未注入 |
| T4 r6 | t4_product_ui | **PASS** | PASS | 26.894s（整轮 26.921s） | **最终 T4 证据**；checks 12/12；affected=leaf only；cascade=1；targetRunId=null；running_residue=0 |

**最终证据路径**：

- preflight：`test_reports/f39/w1/adapter_20261107/preflight_r2/**` + `preflight.json`
- T3：`test_reports/f39/w1/adapter_20261107/t3_r2/**` + `case_t3_kernel_k.json`
- T4：`test_reports/f39/w1/adapter_20261107/t4_r6/**` + `case_product_ui.json`

**T4 fixture 加固（不改 oracle）**：root 渲染等待（≤10s）、投影读回门（target `waiting_children` + leaf `running`，≤25s）、tree-scoped residue（只统计本树 id）、DOM 收敛等待（≤10s）、heartbeat 写 `TEST_WALL_PROGRESS_FILE`。r2–r5 的失败/不可判定均归因为测试 fixture / 器械 / 采样（D-T2/D-T3/D-T4），**不是产品红**。

---

## 二、V2-1 / V2-2 记录

- **治理账本未改**：`f39-v2-kernel-affected-ids-20261105` = `awaiting_human`（`governance_query` 2026-11-07 复核）。**不伪造签发、不宣告 V2 终态**。
- **V2-1**（`abort` affected 承载形状）：**已实现** 响应变体 `AbortResult {success, affectedSessionIds[], accepted?, targetSessionId?, confirmedAt?}`；证据 `groups/session.ts:100-106,276-289`、`handlers/session.ts:272-305`；T3 真实返回该对象。
- **V2-2**（`cancelBackgroundJobs` resolver）：**已实现** resolver = `sessions.children(parentID) → child.id`，沿 session parent 树 BFS 闭包，返回 `cancelledJobIds/cancelledSessionIds/unresolvedSessionIds`；证据 `run-state.ts:113-114`、`session.ts:945-953,990-1068`；T3 三层样本 K 含孙、孙停止。
- 记录落点：`ledger/authorization.md`（V2-1/V2-2 状态段，append-only）。
- V1 `f39-v1-cluster-actions-2.0.0-20261105` 同样 `awaiting_human`；public 落位 ≠ 人类签收。

---

## 三、rules-6 变更档

- 文件：`.trae/documents/20261107_模块0_f39W1收口.md`
- 元数据：`issue_id=模块0-20261107-01`、`status=修复中`（**未进入终态**）、`related_files` 列 W1 核/桥/测试/本轮证据脚本/ledger/本档。
- 四章齐备（问题分析 / 修复方案 / 实现步骤 / 预期效果），并含「结果记录」与三段交接。
- 关联代码：W1 产品码为既有落盘、本叶未改；本叶新增收口脚本与文档。

---

## 四、closure ledger

- 文件：`ledger/w1_closure_ledger.md`（W1-01 ~ W1-25，逐项「判据 → 证据 → 三值」）。
- 已归位：
  - T3 = 已闭合（F40 PASS，t3_r2）
  - T4 = 已闭合（F40 PASS，t4_r6）
  - T10 main runId 逐字一致 = **子项 PASS**（`adapter_t10_parity_r1`，29.379s；值 `run:session_1793978118441_d9mfzv4eu:1794000867528:2`；`T10_run_id_main_exact_match=true`）
  - T11 = 已闭合（`t11_dedicated_20261107_r2`，18.747s，12/12）
  - T13 / LIVE-1/2/3 = 已闭合（既有 runstate 适配器证据）
  - V2-1/V2-2 = 已闭合（实现 + T3）；治理终态未闭合
- **仍未闭合 / 不可判定**：
  - V1/V2 治理终态（`awaiting_human`）
  - T10 旧 record 查询（`terminalRecordStore` 未落，W5-R）
  - T10 稳定采样（≥4 samples；当前 1 sample，D-T4）
  - T9 同帧（frameId/≤200ms，DOM 不暴露）
  - S3/S5 root human record 投递（W2 R5 残余）；S4 未执行
  - heavy：R4-7 BLOCKED；typecheck web BLOCKED
  - §4.2.1 补列 / f27/f34 ERRATA / JOINT-F34 / G-KERNEL/G-CHERRY/G-TEST ledger
  - GN-004 独立审查 + 人类 [V]
- **注意**：T10 的 probe **整案 product=FAIL**，唯一失败项是 `T11_turn1_origin_nodes=false`（D-T3 fixture）；不得写成 T10 整条 PASS 或 T10 FAIL。

---

## 五、Heavy（1536 上限；未申 2G）

命令统一：`node node_modules/vitest/vitest.mjs run --project=renderer-browser <file> -t <shard>`，`--rss-limit-mb 1536 --approval-ref USER-20261107-RSS-1536`，经 F40。

| Shard | 六值 | wall | child RSS max | adapter max | 结果 |
|---|---|---|---|---|---|
| R4-7 | **BLOCKED(resource)** | 24.047s | 1526.918MB | 27.539MB | 1526.918+27.539 >1536；单条最大用例，拆分不能降其峰值 |
| R4-8 | **PASS** | 17.492s | 1325.238MB | 27.531MB | 1536 内 |
| R5 UX | **PASS** | 19.640s | 1487.223MB | 27.578MB | 1536 内 |
| R5 F1 | **PASS** | 17.530s | 1331.156MB | 27.574MB | 1536 内 |
| typecheck web | **BLOCKED（未复跑）** | — | 历史 1513.1–1744.3MB | — | 无 1536/≤300s 分段通过证据；按任务口径保持 BLOCKED |

证据：`test_reports/f39/w1/adapter_20261107/heavy_r4/**`（每 shard 均含九件套证据；orphans=[]）。
**未物理拆文件**：R4-7 是单条最大用例，物理拆文件不能降低其单条峰值；且 cherry 测试文件不在本叶写面。按 describe 用 vitest `-t` shard 已把其余 3 组降到 1536 内。
**未做**：申 2G、改 1536 口径、改产品语义、改 cherry 测试文件。

---

## 六、Wall / 资源 / 清理

- **本叶 wall**：2026-11-07 10:44–11:05（约 21min，含静态读、live T3/T4、heavy、文档）。
- **单案 wall**：T3 r2 17.451s（整轮 17.481s）、T4 r6 26.894s（整轮 26.921s）、heavy 24.047/17.492/19.640/17.530s；**均 ≤120s**；整轮 whole=300s 均 ≤300s（overrun 已批）。
- **资源门**：preflight free 11622MB；T3 r2 preflight avail 7594.8MB；heavy avail min ≈9540.8MB；均 ≥6144MB。适配器 RSS 上限 1024MB（T3/T4）与 1536MB（heavy 人类批准）。
- **清理**：所有适配器 `orphans=[]`；本叶未启动 dev、未重启共享核/桥；最终 kernel busy=0；已 abort 清理 r4 stray nonce 树（`F39U1794020279`）。dev-45 的会话/终止记录为本轮真实测试副作用，未删改。

---

## 七、残余 / 接续

1. **主线程**：四锚状态对齐（append-only）与 G2 closeout；`current-note.md` 七字段由主线程写。
2. **V1/V2 治理终态**：人类裁决 / GN-004；本叶不代签。
3. **T10**：W5-R `terminalRecordStore` 落地后补旧 record 查询；稳定采样 ≥4 samples。
4. **T9**：同帧埋点方案；不得以 DOM 不可观测判红。
5. **S3/S5/S4**：root human record 投递、子会话视图停止。
6. **heavy**：R4-7 单条峰值需测试 owner 拆分/优化（本叶不改测试文件）；typecheck web 需分段方案或人类另行裁定。
7. **文档**：§4.2.1 补列、f27/f34 ERRATA、JOINT-F34、G-KERNEL/G-CHERRY/G-TEST ledger 仍缺。

**再次声明**：本 brief 不宣称 f39 / W1 / S5 闭合。
