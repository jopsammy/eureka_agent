# GN-004 T3 阻断修正批 · 回执（gn004_t3_fix_receipt.md）

> **性质**：T3=阻断（H1/H2/H3 + M1~M5）的修正回执。**只改 f31 锚点/证据/脚本**；未改产品代码、public/rules/AGENTS、其他支线；未重启共享面。
> **复跑**：`python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py green` → **16/16 PASS**；`red` → **real_judges=9, detector_controls=1**。
> **声明**：**不宣称 f31 闭合**；待 GN-004 T3 复审 + 人类确认 M4 挂账边界。

---

## 一、H1 基准漂移

| 项 | 回执 |
|---|---|
| 旧副本检索 | 1,619 候选文件（.md/.txt/.json/.bak，大小窗 ±20KB）SHA256 比对 **0 命中** → **无字节级旧副本（如实登记）** |
| 变更来源 | `.trae/documents/20261019_模块0_并行上限残留澄清与收敛.md` L21/L34：残留点 = 拓扑 **L214**（§七 并行约束） |
| 结构复评 | `test_reports/f31/static_lead/c03/topology_reeval.py` → `topology_reeval.json`：模块 12 / 所有权 12 / DAG 12+6 / 启用 10 / 命名 OK / §七 含「不设固定上限」 |
| 结论 | 仅 §七 措辞漂移；四类结构面无变化 ⇒ **A-01..A-06 / C-01 无需重跑**；**新基线 = `BBAC6036…`** |
| 断言 | `assert_c03.py:281 check_topology_baseline`（S15）；`loc_audit_base.md:357 §3.4`；`c03_static_closure.md:141 §六之三` |

## 二、H2 反证自证

| 项 | 回执 |
|---|---|
| R2 | `assert_c03.py:415` → 临时 A2 副本删 1 行 → **调用真实 `check_inventory_counts(tempA2,tempB2)`**；实测 `A rows 114/113 != 114` |
| R6 | `assert_c03.py:436` → 临时 `counts.json` CUT=63 → **调用真实 `check_p1_summary(temp)`**；实测 `{'VERDICT_CUT': 63}` |
| R7（新增） | `assert_c03.py:443` → 临时拓扑 1 字节变异 → `check_topology_baseline(temp)`；实测 hash drift |
| 口径 | **真实判据反证 9/8**（R1/R2/R4/R5/R6/R7/R8/R9）+ **检测器正对照 1/1**（R3）；报告/锚点已同步 |

## 三、H3 过度声明 + 通道 B

| 项 | 回执 |
|---|---|
| 旧事实错误 | 删除「D3-A 不启动实例、不落代码」；改为**按 WP 重划**（`c03_static_closure.md:97 §五`） |
| §六 重写 | `c03_static_closure.md:116`：结构层检查 + **实质证据来源**（`vb-a/a01..a06`、`vb-common/verify_b1.py`、`c02/assert_c02.py` 等）；S1/S2/S5/S10 不再称「机判达标」 |
| 通道 B | 静态 A/B/C-01/C-02 = 不适用；**D3-A live = 已执行（会话级 PASS）**；**P1 3 探针 = 待执行** |
| S14 | `assert_c03.py:214 check_p1_source`：直接读 A2/B2 源表复算 216/64/7/142/3 + 探针 3，再与 counts.json 交叉 |

## 四、M1 闸门记录

| 闸门 | 回执 |
|---|---|
| G-f31-1 T6-A | `ledger/gate_records.md:8`：人类原话「①A 删非 .git」；范围 52 顶层项/保留 `.git`；快照 `t6/pre_delete_records.txt`；回退 `git checkout -- .` |
| G-f31-4 F4 | `ledger/gate_records.md:23`：人类 2026-10-19 授权；范围 **8 文件**（7 改动行）+ SHA256/大小；验证见 `note §9.4`；**未部署** |
| 台账 | `tasks.md:104 §1.4` + §四 已回填（G1 已执行 / G2 已裁 / G4 已授权未部署 / T2 已执行 / T3 阻断→修正批） |

## 五、M2 ~ M5

| 项 | 回执 |
|---|---|
| M2 cleanup FAIL | `d3a/fix/live_selfheal_cleanup.json` verdict=FAIL 系 8770 closed（本组三口 closed）；已在 `20261020_模块31_D3A自动绑定修复.md` + `package.md:152` 披露；`OFFSET_REGISTRY.md` 追加 2 条更正行；`incident_shared_bridge.md` 补 d3a3 收尾状态 |
| M2 typecheck | `test_reports/f31/d3a/fix/typecheck_node.txt`（RC=0 落盘） |
| M3 C-f31-4 第三态 | `spec.md:74` 增「已登记（补证/递延）」；`cf314_receipt_ledger.md` D3 = **已裁 + 部分执行** + 第三态说明（3 项不可判定=补证；Q5=递延） |
| M4 闭合边界 | `spec.md:136 §8.1` + checklist §九 + tasks §〇 + note ②：审计闭合 = **C-f31-1~8**；D3 agent 行/UI 门、F4 共享面部署、P1 64 项执行、3 探针 = **收口后残余/转交**；**需人类最终确认挂账** |
| M5 同步 | T2 写入 `spec §十`（task_id）+ tasks §1.4；重复 v9 → **v9b**；package 旧命令 → 16 checks / real 8+control 1；C-03 §一 删除「P1-C1 未启动」；`cleanup_list §七` 回指 §九 |

---

## 六、仍阻断 / 待复审

1. **GN-004 T3 复审**：本轮仅提交修正，**未自行通过**。
2. **M4 挂账边界需人类最终确认**。
3. 收口后残余（不并入审计闭合）：D3 agent 行/UI 门、F4 共享面部署、P1 64 项执行、P1 3 探针。
4. 执行期清理未执行（G-f31-1 逐项）。


---

## 七、三审（HARD-1/HARD-2 + M-1~M-4 + O-2~O-4）

| 项 | 回执 |
|---|---|
| HARD-1 topology | `topology.md:150`（C-03 判据）与 `:288`（双落点）改为三分类；`§十四` 追加 **v4**（变更日志/影响面/回退点） |
| HARD-1 S9/R9 | `assert_c03.py check_channel_b` 的 files 加入 `topology`（5 锚点）；`S16` 校验 topology C-03 行；新增 **R9**（拓扑副本删 D3-A/P1 两类 → 真实 check 必红） |
| HARD-1 范围更正 | 同步范围 = **spec / topology / tasks / checklist**；**note 另列**（阅读记录中的历史回声已标“原判”） |
| HARD-2 报告头 | `c03_static_closure.md:4` 性质行改「通道 B 按 WP 三分类」；`:23-24` 旧 NA 判据标“历史判据，已废止”并指向 `spec.md:77` |
| HARD-2 cleanup | `cleanup_list.md:282` 交接口同步三分类 |
| M-1 计数 | green **16/16**；red **real_judges=9 / detector_controls=1**；本回执已统一 |
| M-2 基准重钉 | `a03/a04/assert_*.py`、`c01/verify_items.py:313` 重钉 `BBAC6036…`；a05 无常量。**a03 = GREEN 6/6**；**a04 = GREEN（23/18/6；47 文件）**：2 项并发新增归因 = f36 `kernel_sidecar` + f27 `subagent_cluster_actions`（`a04/new_schema_attribution.md`），允许项缺失仍红（`red_concurrent_removed.txt`）；**c01 = 41 项 / 36 PASS / 5 REVIEW / 0 MISSING** |
| M-3 cleanup 对齐 | `§1.2 R3/R14`、`§三④`、`§四 T8` 按 §九 改置（006/010 执行期；005 移交；054 双树）；`:310` C-03 待办更新 |
| M-4 spec T3 | `spec.md §十` 记录：首轮阻断 → 二轮 HARD-1 阻断 → 本轮三审阻断 → **修正中**（不写过通过） |
| O-2 D3 授权 | `gate_records.md` 补 G-f31-4 对 `EurekaAgentService.ts` 的 D3 指令/变更档登记，注明**待人类最终确认授权边界** |
| O-3 勾选 | 修复档第三章两处 `- [ ]` 已更新为已完成 |
| O-4 C-f31-5 | 执行期 ack 保留未闭（不标闭合） |

**仍待人类**：M4 挂账边界确认；P1 3 探针执行授权；D3-A `EurekaAgentService` 写面授权边界确认；F4 共享面部署窗口。**本轮不宣称通过/闭合**。


## 八、四审警示放行修正（F1~F7）

| 项 | 回执 |
|---|---|
| F1 计数统一 | 全仓统一 **green 16/16 + real_judges 9 + detector_controls 1**；已修 spec:165/170、checklist:194、
ote:45、	asks:44/142、ssert_c03.py docstring；旧值 14/6、15/8 保留引文并标作废 |
| F2 S16 红先证 | 新增 **R10**（topology 副本删 C-03 行 → check_topology_channel_b(mut) 必红）；green/red 已重跑 |
| F3 C-03 台账 | 	asks:99 → 已完成（内联，见 §1.7）；	asks:207 C-03 id → 31 L1（内联，非subagent）；组级 ID 仅留 :255 |
| F4 重钉复跑 | a03 GREEN 6/6；**a04 FAIL=当前不可判定**（public/schema 23 vs 21，他支线 kernel/sidecar）；c01 36 PASS/5 REVIEW/0 MISSING；输出各自 
erun_after_rebase.txt |
| F5 P1 三分类 | product_P1_summary.md 追加 append 更正（静态不适用 / P1 3 探针待执行） |
| F6 C-f31-6 条件 | checklist:123 加「D3-A cherry 写面待 H3 人类确认授权边界」 |
| F7 S9 同锚 | 新增同锚单行共现断言（spec/checklist/tasks/note 各至少一行含三类）；c03:43 ledger 26→27 |

**仍待人类**：M4 挂账边界；P1 3 探针授权；D3-A EurekaAgentService 授权边界；F4 窗口。**不宣称闭合。**


## 九、五审修正（HARD-N1/N2 + F1/F4/F5/F6）

| 项 | 回执 |
|---|---|
| HARD-N1 数字 | 
econcile_C01.md:321 更新：**重跑 41 / 38 PASS / 3 REVIEW / 0 MISSING**（修正后）；**修正前 41 / 36 / 5 / 0**（原「41 PASS / 0 REVIEW」作废） |
| HARD-N1 5 项 | 
econcile_C01.md §6.2 逐条：T10 bun.lock（git status/diff 空，外部漂移/当前不可判定 + 复现命令）、CLAUD-05 ×2（判据方向反了 → 已修正）、BANNED（历史存量） |
| HARD-N1 脚本 | erify_items.py:226-233 方向修正（不存在=PASS / 存在=REVIEW）；输出 c01/rerun_after_rebase2.txt（41/38/3/0） |
| HARD-N2 | 
econcile:350 三分类；product_P1_summary:337 三分类；:339 补 D3-A live 已执行 |
| F1 | 
ote:55/88 → 16/16 + 真实反证 9 + 对照 1（旧 14/14 + 6/6 保留引文并标作废） |
| F4 | a03 指纹 RED：b-a/a03/red_fingerprint.txt（temp 拓扑 1B 变异 → (f) FAIL, RC=1）；c01 5 REVIEW 见 §6.2 |
| F5/F6 | spec:76 C-f31-6 补 H3 条件（D3 cherry 写面待人类确认授权边界）；P1 汇总已三分类 |
| 转义 | checklist:200、loc_A04:273-274 的 tab/bell 损坏已修（_fix_escapes.py）；checklist:14 改为 16/9+1 → v11 |
| 复跑 | ssert_c03.py green **16/16**；
ed **real_judges=9 / detector_controls=1** |

**仍待人类**：M4 挂账边界；P1 3 探针授权；D3-A 写面授权边界；F4 窗口。**不宣称闭合。**
