# f31 · C-03 双通道收口 · 通道 A 静态断言报告（c03_static_closure.md）

> **锚位**：`test_reports/f31/static_lead/c03/`（证据域）；对应 WP = **C-03 双通道证据 + 收口**（spec `C-f31-7`）。
> **性质**：**通道 A（过饱和机械化）静态收口**；**通道 B 按 WP 三分类**（静态不适用 / D3-A live 已执行 / P1 3 探针已执行 3/3→可切；见 §五）。本报告**不宣称支线闭合**，只提供 C-03 的可复算证据。
> **写面**：本目录；未改 f31 四锚/note、modules、cherry、public、rules、AGENTS。
> **执行者**：f31 静态语义层 group lead（本文档）＋ 脚本 `assert_c03.py`。
> **日期**：2026-10-20。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读 f31 四锚 + note、`cleanup_list.md`、`reconcile_C01.md`、P1-A1/B1、D3 两档、W1 拓扑复核 §三/§四/§八；② 收三叶产出（P1-A2 / P1-B2 / D3-A）；③ 写 `assert_c03.py`（16 项正向断言 + 真实判据反证 9 + 检测器正对照 1）；④ 收口批并入 C-f31-4 归零台账与 P1-C1 汇总；⑤ 跑 GREEN/RED 两跑；⑥ 落本报告。 |
| (2) 交接状态 | **C-03 通道 A = 16/16 GREEN**；反证 = **真实判据 9/9 + 检测器正对照 1/1**；**通道 B = 按 WP 判定**（静态面不适用；D3-A live 已执行；P1 3 探针已执行 3/3→可切）。**C-f31-4 已归零（S13）**；**P1-C1 已完成（S14）**；**C-03 已闭合（审计范围）**：GN-004 T3 = 警示放行；M4 人类确认。 |
| (3) 最终结果 | 16 项断言全绿；引用扫描 17 关键引用 + A2 113 + B2 159 条证据引用，**未解析 0**；禁词新产出 0（历史存量 1 条登记）；本组 9 件声明产物全部落在授权写面；C-f31-4 仍待裁 0；P1 汇总 216/67/7/142/0（3 探针已执行）。 |

---

## 一、C-03 判据与范围

现行判据 = `spec.md:77` C-f31-7（按 WP 三分类）。

> **历史判据（已废止，2026-10-20 T3 三审）**：~~当收口双通道，通道 A 应全绿且红先证两跑，**通道 B** 应判「不适用」含理由（静态审计，无提示词行为链），C-f31-1~8 证据齐。~~ 废止原因：全域 NA 与 D3-A live/P1 探针自相矛盾。

本报告覆盖：通道 A 全绿 + 红先证两跑 + 通道 B **按工作包**判定 + C-f31-1~8 证据映射。**不覆盖**：清理执行（执行期独立断面）、GN-004 **T3**（T2 已执行=警示放行，见 checklist §四）。C-f31-4 与 P1-C1 已并入（§六之二）。

---

## 二、通道 A 断言清单（16 项，全绿）

复算：`python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py green` → `green.txt`

| # | 断言 | 判据 | 实测 | 结论 |
|---|---|---|---|---|
| S1 | 六落位域分册齐（**结构层：存在性**） | `ledger/loc_A01..A06` 各 1 + `loc_audit_base.md` | 6 域 + 基准 1 = 7 件 | 结构层 PASS（实质见 `vb-a/a01..a06`） |
| S2 | Route B 三件齐（**结构层：存在性**） | `debt_intake` + `debt_B01` + `debt_B02` | 3/3 | 结构层 PASS（实质见 `vb-common/verify_b1.py`） |
| S3 | 支线锚点齐 | 四锚 + note + `reconcile_C01` + `cleanup_list` | 7/7 | PASS |
| S4 | 判据↔工作包映射 | checklist 中 `C-f31-1..8` 各 ≥1 | 8/8 | PASS |
| S5 | 清理清单结构（**结构层：行/列**） | 58 行 `C02-nnn`，每行含 `G-f31-*` 或 `N-A` | 58 行；无闸门列 0；唯一 ID 58 | 结构层 PASS（实质见 `c02/assert_c02.py` + `selfcheck.txt`） |
| S6 | 判定表完整 | A2 行 = 114、B2 行 = 102；每行恰一个四值；证据列非空 | 114 / 102；四值和 = 行数 | PASS |
| S7 | 禁词（条目级） | 新产出（A2/B2/D3A）禁词 = 0；审计域仅允许历史存量 | 新产出 5 文件 0 命中；ledger 27 文件 1 命中（`d3_settings_api_mdlt.md:37` 标题，历史存量，登记不修） | PASS（等值登记） |
| S8 | 引用扫描 | 17 关键产物存在；A2/B2 证据引用可解析 | key 17/17；A2 113/113；B2 159/159；未解析 0 | PASS |
| S9 | 通道 B **三类**在案（HARD-1） | 5 锚点（spec/topology/tasks/checklist/note）均含「静态不适用 + D3-A live 已执行 + P1 3 探针已执行」；3 条证据路径存在 | 5 锚点 × 3 类 + 证据 3/3 | PASS |
| S10 | 写面边界（**声明层：本组产出**） | 本组声明产出全部落在授权写面 | 9 件声明产物 → 授权根内 9/9 | 声明层 PASS（不证明他支线未写；并发观测见下注） |
| S11 | C-03 产物齐 | 脚本 + 报告 + green + red | 4/4 | PASS |
| S12 | D3-A 三案 + 唯一推荐 | S1/S2/S3 三案齐、含推荐 | 3/3 + 推荐 S2 | PASS |
| S13 | C-f31-4 归零台账 | 17 行逐项状态 ∈ {已裁/已执行/已登记}；仍待裁 0 | 17/17 已归零 | PASS |
| S14 | P1-C1 汇总计数（**直接读源表**） | A2/B2 源表 + 3 探针回填（result.md）复算 216/67/7/142/0；再与 `counts.json` 交叉 | 一致 | PASS |
| S15 | 基准指纹 + 结构面（H1 + post-closure） | 当前 SHA256 = `A9AD4AAB…`（28,170B）；模块树 13 / 所有权 13 / DAG 12+6 / 启用 11 | 实测全部一致（`topology_reeval.json` + §六之四） | PASS |
| S16 | topology C-03 判据行（三审） | `topology.md` C-03 行逐字含**静态不适用 / D3-A live 已执行 / P1 3 探针已执行**（原待执行） | 三类齐 | PASS |

> **S10 口径更正（2026-10-20 收口批）**：原「受保护面窗口内零写入（扫描 9,302 文件）」是**单支线窗口**下的断言；收口批处于多支线并行（`§4.15` 默认态），同期观测到 `modules/`、`public/schema/` 等他支线写入（f34/kernel guardian 面）。全局零写入**不是本组可断言的事实**，已改为**本组声明的 9 件产物落在授权写面**；他支线写入**不归因本组**、仅登记并发观测。

> **S7 对象口径**：禁词断言的对象 = **判定/方案正文（条目级）**；本报告与组级包属**元描述**，可能出现禁词名称（用于说明断言本身），不计为条目级命中。

### 2.1 引用扫描方法论（可复算）

- **A2**：取每行末列「证据」，正则提取 `path.ext[:line]`，按仓库根解析存在性。
- **B2**：证据多为裸文件名；建立 `cherry-studio-v1.9/src/renderer/src` 文件名索引（`os.walk`），命中即解析；未命中再回退 `test_reports/f31/p1/b1/` 与 `ledger/`。
- **关键产物**：17 条固定清单（工具、vb-common、各叶断言脚本、D2/T6/C01/C02 目录、本组三件产出）逐一 `os.path.exists`。
- **器械自检**：S8 运行时实际读取并解析 114 + 102 行、159 + 113 条引用、17 条关键路径；计数非零。

---

## 三、反向验证（真实判据 9 例 + 检测器正对照 1 例）

复算：`python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py red` → `red.txt`

| # | 类型 | 反事实动作（**调用真实判据**） | 实测 |
|---|---|---|---|
| R1 | 真实判据 | 域清单删 `loc_A04_public.md` → `check_domains()` | `AssertionError: domain count != 6` |
| R2 | 真实判据 | **临时副本** A2 删 1 行 → `check_inventory_counts(tempA2, tempB2)` | `AssertionError: A rows 114/113 != 114` |
| R3 | 检测器正对照 | 含禁词夹具 → `BANNED.findall` 期望 0 | `AssertionError: banned words found: 1` |
| R4 | 真实判据 | checklist 副本删 `C-f31-5` → `check_criteria()` | `AssertionError: criteria missing: ['C-f31-5']` |
| R5 | 真实判据 | 关键引用换不存在路径 → `check_refs()` | `AssertionError: key refs missing: [...]` |
| R6 | 真实判据 | **临时 counts.json** 改 CUT=63 → `check_p1_summary(temp)` | `AssertionError: p1 summary counts drift: {'VERDICT_CUT': 63}` |
| R7 | 真实判据 | **临时拓扑** 1 字节变异 → `check_topology_baseline(temp)` | `AssertionError: topology hash drift: 7FBB67A3…` |
| R8 | 真实判据 | spec 副本删除 D3-A 类（改回「不适用」）→ `check_channel_b({'spec': mut})` | `AssertionError: C-f31-7 missing D3-A executed` |
| R9 | 真实判据 | topology 副本删除 D3-A/P1 两类 → `check_channel_b({'topology': mut})` | `AssertionError: topology missing D3-A live executed category` |
| R10 | 真实判据 | topology 副本**删 C-03 行** → `check_topology_channel_b(mut)` | `AssertionError: topology C-03 row not unique: 0` |

> 结论：**真实判据反证 9/9**（R1/R2/R4/R5/R6/R7/R8/R9/R10 调用真实函数，含临时副本，非局部变量自证）+ **检测器正对照 1/1**（R3）。

---

## 四、器械自检（观测动作发生性）

| 观测类型 | 动作 | 回显 |
|---|---|---|
| 文件读取 | 域/债务/锚点/清单/判定表逐文件读 | 7 + 3 + 7 + 1 + 2 件全部读到，行数 > 0 |
| 行解析 | 判定表行正则 | A2 114 行、B2 102 行；C02 58 行 |
| 引用计数 | A2/B2 证据列提取 | 113 + 159 条；未解析 0 |
| 声明产物 | 写面边界 | 本组 9 件全部落在授权根 |
| 两跑 | green / red | `GREEN_RESULT=OK checks=16`；`RED_EXPECTED_ASSERTION=OK real_judges=9 detector_controls=1` |

> 任一项不成立 → 本报告只能判「当前不可判定」；本次全部成立。

---

## 五、通道 B（**按工作包重划**）

> **H3 更正**：旧表述（D3-A 仅方案、不触实例/代码）与事实不符（实际 offset 12 多跑 + 代码修复）。通道 B 不能对整条支线一刀切，按 WP 分列：

| WP 组 | 通道 B 判定 | 依据 |
|---|---|---|
| Route A（A-00..A-06） | **不适用** | 静态落位对账（文件/引用），无行为链 |
| Route B（B-00..B-02） | **不适用** | 静态债扫描/引用扫描 |
| C-01 / C-02 | **不适用** | 汇总裁定/清单，静态文档 |
| C-03（本文） | **不适用** | 静态断言与证据收口 |
| **D3-A（S2 seed + 自动绑定）** | **适用，已执行** | MDLT 提示词注入 → eureka 回合 → 核会话/assistant 逐环机判：V8 **会话级 PASS**（`dev-12-d3a3`；`inject_v8.json`）；另有 UI 绑定跑 PASS；`self-heal` 日志为直接证据 |
| **P1 3 探针** | **适用，已执行（3/3 可切）** | `p1_probes/result.md`：A-068→K-CUT-2 / A-075→K-CUT-1 / B-098→组件移除 |

**理由**：静态审计（A/B/C-01/C-02）不驱动 agent 行为，替代取证 = 静态断言 + 引用扫描；D3-A 与 P1 探针属于**行为系统验证**，必须按 MDLT 记录。对齐 `AGENTS.md §4.13` 与 tasks §3.2。

**边界**：清理执行后的行为回归归各功能支线；D3-A 的 live 证据归本支线（已产出），不并入 C-03 的静态断言分母。

---

## 六、C-f31-1~8 证据映射（**结构层检查 + 实质证据来源**）

> **H3 更正**：S1/S2/S5/S10 是**结构层/声明层**断言，不单独构成「实质判据达标」。实质结论必须挂各 WP 的独立案卷；下表逐条给出真实来源。

| 判据 | 结构层检查（本报告） | 实质证据来源 | 状态 |
|---|---|---|---|
| C-f31-1 落位审计闭合 | S1 存在性 + S15 基准结构 | `vb-a/a01..a06/{green,red}.txt`、`a0N_evidence*`、`test_reports/f31/vb-common/green.txt` | 实质达标（叶级） |
| C-f31-2 无用功能清点闭合 | S2 存在性 | `vb-common/verify_b1.py` + B-01/B-02 各叶 `green.txt/red.txt`、`test_reports/f31/b01|b02/**` | 实质达标（叶级） |
| C-f31-3 清理清单闭合 | S5 行列结构 | `c02/assert_c02.py` + `selfcheck.txt` + `green.txt/red.txt`（58 项六字段/闸门） | 实质达标（结构+字段） |
| C-f31-4 意图不符已裁定/已呈 | **S13** 17 行归零 | `ledger/cf314_receipt_ledger.md` + `reconcile_C01 §九` + `exec_t6 §六` | **达标（裁定链 + 机判）** |
| C-f31-5 跨支线协调边界 | 闸门分布（G-f31-3 21 / 不触 13 / N-A 24） | `cleanup_list §一/§二` + C-02 案卷 | 结构达标；逐项执行待执行批 |
| C-f31-6 受保护资产未擅改 | **S10 仅声明层（本组 9 件）** | M1 闸门记录（T6-A / F4）+ 各 WP 只读案卷；他支线并发写入不归因 | 声明 + 闸门记录；**不主张全局零写入** |
| C-f31-7 双通道 | S9（5 锚点 × 3 类 + 证据 3）+ S16（topology 判据行） | 本报告 §五；d3a/live/**；product_P1_summary.md 探针 3 | **静态不适用 ✓ / D3-A live 已执行 ✓ / P1 3 探针已执行（3/3 可切）** |
| C-f31-8 无未定位分歧 + GN-004 | S7 禁词 0 | **GN-004 T3 未在本组拉起**；T2 已执行=警示放行 | **未闭合（T3 上级闸门）** |

---

## 六之二、收口批并入证据（C-f31-4 / P1-C1）

| 项 | 证据 | 机判 |
|---|---|---|
| **C-f31-4 归零** | `ledger/cf314_receipt_ledger.md`：Q1~Q9、T6、C02-054、D1/D2/D3、B-00 §七、T8、无法判定 3 共 **17 行**；状态 ∈ {已裁 / 已裁+已执行 / 已执行 / 已登记}，**仍待裁 0** | S13 |
| **P1-C1 汇总** | `ledger/product_P1_summary.md` + `test_reports/f31/p1/summary/{counts.json,assert_p1c.py,green.txt,red.txt}`：TOTAL **216** = 可切 **67** / 需适配 **7** / 保留 **142** / 当前不可判定 **0**；去重 NEW 208 + REF 8 = 216；3 探针已执行；f30 8 / f26 6 | S14（叶子 10/10 + RED 5/5） |
| **C-f31-4 残余（非裁定缺口）** | 执行期清理未执行；D3 agent 行/UI 门需授权面；GN-004 T3 上级 | §七 U1/U4/U5 |

## 六之三、H1 基准漂移复评（S15）

| 项 | 值 |
|---|---|
| T0 SHA256 | `298B7B5B…`（26161 B / 2026-10-15 12:43） |
| 当前 SHA256 | **`BBAC6036A777BC9FE012F5D48E80A7E1366066B897661397A52EC9ED7B607069`**（26253 B / 2026-10-19 23:22:38） |
| 变更来源 | `.trae/documents/20261019_模块0_并行上限残留澄清与收敛.md` 记载残留点 = 拓扑 **L214**（§七 并行约束措辞） |
| 字节级旧副本 | **无**（1,619 候选文件哈希扫描 0 命中；如实登记） |
| 结构面复评 | `topology_reeval.py` → 模块树 12 / 所有权 12 / DAG 12+6 / 启用 10 / 命名 OK / §七 含「不设固定上限」 |
| 结论 | 漂移仅 §七 措辞，四类结构面无变化 → **A-01..A-06 / C-01 无需重跑**；**新基线 = `BBAC6036…`**（S15 当时判据；f30 模块11 后已重钉，见 §六之四） |

## 六之四、Post-closure 结构新增（f30 模块11，2026-10-21）

- f30 H1 新建 `modules/模块11_品牌资产/` 并更新 `工程目录拓扑.md`（模块 12→13 / 所有权 12→13 / DAG 注记 v5 / 启用表 f30 行 / 生成表模块11）。
- **新基线**：SHA256 `A9AD4AABD9E8F5BEEBF6270814D748C0E37715DEDF24A10B8F7E9793B0144D77` / 28,170 B；结构面 modules 13 / ownership 13 / DAG 12+6 / enable 11。
- 性质 = f31 审计闭合后的结构新增（f30 终裁驱动），**不是 f31 偏差**；f31 审计快照以 pre-change 为准，**F24-β 分发前重新冻结**。S15 已重钉，C-03 green 16/16 已复跑。

> 详见 `ledger/loc_audit_base.md §3.4` + `c03/topology_reeval.json`。

## 七、未闭合项（显式，非沉默）

| # | 项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | **GN-004 T2/T3**（检查点 / 交付前审查） | 上级闸门 | 主线程拉起（本组不得越级宣称闭合） |
| U2 | ~~C-f31-4 语义裁定~~ → **已归零（S13；17 行、仍待裁 0）** | 已完成 | `ledger/cf314_receipt_ledger.md` |
| U3 | ~~P1-C1 汇总 + 去重~~ → **已完成（S14；216/67/7/142/0）** | 已完成 | `ledger/product_P1_summary.md` + `test_reports/f31/p1/summary/**` |
| U4 | **P1 可切候选执行**（核 52 + 渲染 12） | 执行批 + 逐项闸门 | G-f31-1 / G-f31-2（架构取舍）/ G-f31-4 |
| U5 | D3-A S2：**V8 两次 PASS + 会话级自愈 live 验证**（`dev-12-d3a3`）；余 = ① agent 行/model 门（需 AgentService/Bootstrap 授权面）② 共享桥间歇不可用 | 部分闭合 | `d3a/live/d3a_live_result.md` + `d3a/fix/**` |
| U6 | **历史存量禁词 1 条**（`d3_settings_api_mdlt.md:37` 标题） | 历史文本 | 非本组写面；已逐条等值登记（不改） |
| U7 | P1-B-098 挂载面 / P1-A-068 / P1-A-075 | 当前不可判定 | 探针计划见各判定表 |
| U8 | F4：exe 构建 + SI 私面验证（本批仅计划） | W1-β/T2 协同窗 | `test_reports/f31/f4/deploy_package.md`；共享面不得单方重启 |
| U9 | 共享核 lease 缺失 / 桥 8770 不可用（外部事件） | 共享面协同 | `d3a/live/incident_shared_bridge.md`（本组只读/未重启） |
| U10 | 台账回填（`tasks.md §六`） | 上级 | 主线程（本组写面不含四锚） |

---

## 八、复算命令

```powershell
python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py green
python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py red
# 产出：green.txt / red.txt（本目录）
```
