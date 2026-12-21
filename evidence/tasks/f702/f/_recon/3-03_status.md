# 3-03 · F37 Homura's Gun 残差「锚点状态 / 契约一致性审计（漂移类）」· 状态核实与收口

> **角色**：面-E 残差执行叶 · 3-03（G0 元纪律已显式召回：`G0-zero-mask-meta-discipline-ritual` / 别名 Zero·lelouch·suzaku）。本叶为**末级叶**，未向下委派（故无子 `task_id` 需登记）。
> **写面**：仅 `modules/模块12_集群树可视化/**`（含其 `dist/` 构建产物）+ `test_reports/f702/f/**`。**未改** src 源码、未碰核心（session/bridge/adapter/EAS）、未碰 cherry-renderer 三文件、未直改 `public/`、未写 `.eureka/**`、未写 `.anchors/**`、未写 `current-note.md`。
> **装置**：未 spawn 核/桥/electron/dev；仅经 §4.13 唯一入口 `test_reports/_harness/test_entry_adapter.py` 拉起 `node`（tsc / vitest / vite build）——**本机 node 走 Python subprocess 绕过 PowerShell 安全层**；单案 ≤18.3s、整轮 ≤120s、`avail≥10.7GB`、无可见窗。
> **时间**：2026-11-27。
> **四锚读取**：`note.md`（全文）；`spec.md`（§三 范围/§十三-3 残差判 V1）；`checklist.md`（§一 C-HSG 表 / §九-§十二 live·签收 / §十三 B1）；`tasks.md`（WP-08 残差行、H-14 行、§十-§十二 台账）；`topology.md`（HSG live/写面）。路径 `D:\eureka_agent\.trae\specs\f37-homura-s-gun\` + F702 `zhongda/05-acceptance-release/`。

---

## 一、3-03 是什么（口径出处 + 一处诚实漂移登记）

| 依据 | 原文（逐字/指针） |
|---|---|
| F702 `spec.md:250` | `| 3 | 3-03 | F37 Homura's Gun 残余 | f37-* | 纳入（推断） | 1 |` |
| F702 `spec.md:286` | `| **F37** | 纳入 | 3-03 | 落地包已 [V] 接受带残差；治理状态/契约一致性载体（[推断]） |` |
| F702 `tasks.md:246` | `…3-03 F37…写面族各自；3-03 module12 避 D 组` |
| F702 `tasks.md:286` / `05-acceptance-release/face-tasks.md:34` | `| 3-03 | B6 | general | F37 残差 | test_reports/f37/** | 可降 9-02 | 待回填 | 未开始 |` |
| 面-E 纠正裁决 `_recon/DECISIONS_20261126.md` | v1 误把 3-03 当 CUI/模块14 残差**作废**；正确写面 = **module12**；语义 = **锚点/契约/子会话状态一致性判别、有无假闭合/静默漂移** |
| f37 UI 形态 `checklist.md:151`（B-C9-01） | `默认星座（cluster 类）+ 4 tabs + 缩放；目标锚点 querySelector 命中数 >0` |

> **漂移登记 D1（检测到，本叶不擅裁）**：F702 把 3-03 写面钉为 **module12**；但 f37-homura-s-gun 的 UI/数据实体在 **模块13**（`spec.md:104`：`modules/模块13_Homura-s-gun锚点契约/{core,extractors,validators,adapters,views,signal_api,ui}`；`CURRENT_STATE_20261120.json:43` relations source=`模块13…/ui/data/real_snapshot.json`）。**module12 src 里 f37/anchor-contract 语义 = 0**（`anchor` 仅 label 几何、`homura` 仅治理族名，`f37` 零命中）。⇒ 「3-03=module12」是**写面族分类**（面-E 唯一非 cherry 的 React 前端），非「残差代码实体在 module12」。此归属偏差属 F702 计划口径，**本叶只如实登记，不擅改 `.eureka/**`**。

---

## 二、F37-homura-s-gun 残差 · 逐项四值（★ = 人工/真核 live 门）

| # | 项 | 四值 | 证据（可复算） | 缺什么 / 说明 |
|---|---|---|---|---|
| 1 | **H-14f**（真实 task 锚点人类审阅门）★ | **BLOCKED** | `h14/f/CURRENT_STATE_20261120.json` `human_signoff.H-14f=false`、`note:"H-14f remains unsigned."`；审阅包已就位 `h14/f/REVIEW_PACKAGE_20261120.md`（22,744B）+ `SHORTEST_PATH_20261120.md` | **唯一缺 = 人类打开真实锚点答四问并回填 §五**（A/B/C 路径）。机器不可替代。 |
| 2 | **C-HSG-6**（legacy 86 分类守恒 + 人类复核）★ | **BLOCKED** | `h05/legacy_classification.json`：`total_anchors=86`、buckets `62/12/12`、status `74/8/4`；`h12/migration_dryrun.json.classification.matches_h05=true`；`human_signoff.C-HSG-6=false` | 分类证据守恒=**PASS**；**缺 = 人类复核/批准 86 id 集**（不得以机械守恒代签）。 |
| 3 | **C-HSG-12**（GN-004 T3 + 人类签收 + 迁移/回滚）★ | **BLOCKED** | `checklist.md:43` 未闭合；`G-HSG-2 T3=接受(警示放行)`；`h12/migration_dryrun.json`：`dry_run=true, applied=false, byte_restore_equal=true, reopen h01_violations=258`（intentional fail-closed）；`human_signoff.C-HSG-12=false / H2=false` | 只证「字节级可恢复」；**缺 = 新 T3 覆盖 + H2 人类签收 + 真实迁移/回滚窗口授权**（真实重入需新证据+权威，dry-run 不得绕过）。 |
| 4 | **锚点签收**（C-HSG-* 待最终签收 / H2 / 人类座签）★ | **BLOCKED** | `checklist.md` §一：C-HSG-1/3/5/7/8/9/11/13/14/15/18/19 均「待最终签收」；`CURRENT_STATE` human_signoff 四项全 false；note §十二 135 三镜 HUMAN_REVIEW 待签 | **缺 = 人类逐项签收**（本叶不代签）。 |
| 5 | **cluster-UI live**（C-HSG-10 / H-13d 真回合 / C-HSG-16）★ | **BLOCKED**（真实非空态 + 座签） | 机器面已闭：`checklist.md:47` C-HSG-16 live 已执行、§十一 四边界 live+d2 `H-13d v2=已闭合(机器面)`；但 `CURRENT_STATE.machine_chain.W2.live_nonempty_covered=false`、note「真实 live 非空态未取证」、§十二「人类观感/座签未完成」 | 机器面（三态 MDLT 3/3）成立；**缺 = 真实非空活跃集 live + 人类座签**；且此 UI 实体在**模块13**（见 D1），**不在 module12**。 |

> **机器面已闭合子项（不抹杀、不外推为 F37 闭合）**：B1.1 `body_hash 44/44 / validator 0 violations / root 6db48b4e…`；B2 59 对账 `CONDITIONAL_PASS`；B3 legacy 86 `PASS_WITH_RESIDUAL`；probe_v3 `467/0/33`；W3 UI MDLT 3/3。**机器链 PASS ≠ H-14f/C-HSG-6/C-HSG-12/签收**（`CURRENT_STATE.note` 明示「Machine truth only. NOT human signoff.」）。

---

## 三、锚点 / 契约一致性审计（漂移类）· 检测结论

> 这是 3-03 语义本体：判别「锚点/契约/子会话状态」是否一致、有无假闭合/静默漂移。以下均为**只读检测**所得，检测≠裁决。

| ID | 漂移 | 四值（检测） | 证据 | 处置 |
|---|---|---|---|---|
| **D1** | 3-03 写面=module12，但 f37 UI/实体在**模块13**；module12 无 f37 代码 | **UNDECIDABLE**（需 owner/人类确认写面口径） | 见 §一 D1；`modules/模块12…/src` `f37` 零命中 | 本叶只登记；不擅改 `.eureka`、不擅迁代码（O1 recon 已列「候选 C 需人类裁」）。 |
| **D2** | F702 计划面**仍写被撤回的 CUI 口径**：`P1_原子表.md:48` 与 `zhongda/05-acceptance-release/face-topology.md:29` 仍为 `8 态/G-7/GC/R4 + 通道 B`，而 `DECISIONS_20261126` 已更正为 module12/锚点一致性 | **BLOCKED**（检测=漂移**确认**；修复越界） | 两侧原文并存（见右列行号） | `.eureka/specs/**` 非本叶写面 ⇒ 报，不擅改；需面-E leader 回填以消漂。 |
| **D3** | 措辞漂移：`spec.md:286`=「治理状态/契约一致性载体」；`DECISIONS` 引「锚点状态/契约一致性审计（漂移类）」——非逐字 | **登记**（minor） | `spec.md:286` 原文 | 以 spec 原文为准；DECISIONS 为转述加注。 |
| **D4** | `.anchors` as-of 漂移：裁决基线 94 / 实测 99(+5) / 封存对象 86 | **BLOCKED**（基线待人类/owner 定） | `checklist.md`, `ledger/w3h_f37f40_brief.md:51/93` | 已如实双列登记；封存前须重绑 as-of（脚本 `--refresh-on-drift`）。 |
| **D5** | 自指状态漂移：`h14.task.f37-homura-s-gun` 状态 `closed → declared`（B1.1 后） | **登记**（已披露） | `CURRENT_STATE_20261120.json:51-62 status_transitions_vs_pre_b1` | B1 既有披露；非新漂移。 |

> **B3 随签残余（不压平）**：`root 字节漂移 8 / 重复 id 2 / 非 ASCII claim-id 30`（`CURRENT_STATE.machine_chain.B3.residuals`）——待人类/owner 裁决。

---

## 四、module12 静态验证 + 本叶唯一「真收口」

> 写面=module12，故在 module12 内做「一致性静检定」，并收口一个**真实存在的 src↔dist 契约漂移**。

### 4.1 真收口：module12 导出面 src↔dist 漂移（RED→GREEN）

| 项 | 内容 |
|---|---|
| **漂移** | `src/domain/runGate.ts:140 export function decideV2FactRunGate`（F701-a INT-W17 V2 run 门；`runGate.test.ts:119` RG-E1 断言 barrel **必须**导出它）经 `src/domain/index.ts:44` 导出；但 `dist/domain/index.d.ts` **缺该导出**（dist mtime `2026-11-16 21:38` **早于** src `2026-11-17 07:22/07:34` ⇒ dist 陈旧）。 |
| **RED（红先证）** | `domainParity.r9.test.ts`「本地 barrel 相对 dist 命名空间的额外值为空」 → `expected ['decideV2FactRunGate'] to deeply equal []`；**130/131 passed, 1 failed**。证据 `test_reports/f702/f/f3/run_state_tests_20261127T0405/**`。 |
| **修复** | 重跑 `vite build` 重建 dist（`✓ built in 15.31s`，dts 7348ms；`dist/domain/runGate.d.ts` 生成、`dist/domain/index.d.ts:34 export { decideV2FactRunGate }`、`dist/index.js` 含该符号）。证据 `…/f3/run_build_20261127T0408/**`。 |
| **GREEN（收口复验）** | 同 6 文件复跑：**6 files / 131 tests passed, 0 failed**（`…/f3/run_state_tests_green_20261127T0412/**`，status=PASS）。 |
| **四值** | **PASS（已闭合）** |

### 4.2 补充静检（非收口任何 F37 人/核门，仅证写面健康）

| 检查 | 结果 | 证据 |
|---|---|---|
| module12 `tsc --noEmit`（build 前） | **PASS** rc=0（6.9s）——TS6133 历史项无复发 | `…/f3/run_typecheck_20261127T0401/**` |
| module12 `tsc --noEmit`（build 后） | **PASS** rc=0（7.0s） | `…/f3/run_typecheck_postbuild_20261127T0413/**` |
| 状态/一致性域测 6 文件（clusterTree / domainParity / r15NodeStates / r15NodeIdentity / r13StructureState / runGate） | **131/131 PASS**（GREEN 跑） | 同上 GREEN |

> 说明：上述为 module12 自检（rules-3 §五 契约可验证性 / rules-0 §四-1 自主测试），**不等于**、**不冒充** F37 人/核门。

---

## 五、四值汇总

- **真收口 = 1 项**：module12 导出面 src↔dist 漂移（`decideV2FactRunGate` 陈旧 dist）→ RED 130/131 → 重建 dist → GREEN 131/131 + typecheck PASS。
- **仍 BLOCKED = 5 项（F37 残差本身）+ 1 项（D2 修复越界）**：
  - H-14f（人类审阅）/ C-HSG-6（人类复核）/ C-HSG-12（T3+H2+真实窗口）/ 锚点签收（人类逐项）/ cluster-UI live（真实非空 live+座签）——**均需真人或真核 live 窗口**，本叶红线内不可代做。
  - D2：F702 计划面残留「8态/G-7/GC/R4」旧口径，修复需写 `.eureka/specs/**`（越界）→ 需面-E leader 回填。
- **UNDECIDABLE = 1 项**：D1「3-03 写面 module12 vs f37 实体模块13」的归属口径，需 owner/人类确认，本叶不擅裁。
- **登记（不阻塞）= 2 项**：D3 措辞、D5 自指状态转移。
- **未凑绿声明**：F37-homura-s-gun **不因** 本叶任何动作而闭合；`H-14/F37` 仍 **未闭合**（`human_signoff` 全 false 未变）；机器面既有 PASS 原值保留、不外推。

---

## 六、是否触及 module12 代码（改了什么）

- **src 源码：未改**（`runGate.ts`/`index.ts` 等 mtime 未变）。
- **改 = 仅 `dist/` 构建产物重建**：`dist/domain/runGate.d.ts`（新增）、`dist/domain/index.d.ts`（含 `decideV2FactRunGate` 导出）、`dist/index.js`（3,198,633 B 重生成）、各 `.d.ts` 刷新至今日。修复使「发布 dist ↔ src 导出面」重新一致（parity 测试以 dist 为仲裁者）。
- **未碰**：其它模块、`.eureka/**`、`public/**`、`.anchors/**`、cherry-renderer、核心 `session/bridge/adapter`。

---

## 七、诚实边界

1. 本报告为 **STATIC（源码 + 单测复跑 + 构建复验 + 文件存在性）**；**未做 F37 真实 live / 真核注入 / 人工审阅**，故 cluster-UI live、H-14f、C-HSG-6/12、签收一律 `BLOCKED`，不写 PASS。
2. D1/D2 为**计划/锚点层漂移**，修复面不在 module12，本叶只检测登记、未擅改（NL-红线：只动 module12）。
3. `vite build` 峰值 child RSS ~1080MB 曾触发适配器默认 1024 gate（BLOCKED），但构建本身已在 gate 触发前完成（`✓ built in 15.31s`）；此后所有复验均在 gate 内 PASS、无残留进程（`node` vitest/vite 已清零）。
4. B3 残余（8/2/30）与 `.anchors` as-of 漂移已如实并列，**未抹平**。

---

## 八、接续入口

- F37 残差人/核门：`h14/f/REVIEW_PACKAGE_20261120.md`（H-14f §五）、`h05/legacy_classification.json`（C-HSG-6 批准）、`h12/**` + `CP-F37-SYS.md`（C-HSG-12/H2）。
- D2 消漂：面-E leader 回填 `zhongda/process/P1_原子表.md:48` 与 `zhongda/05-acceptance-release/face-topology.md:29`（8态/G-7/GC/R4 → module12/锚点一致性）。
- module12 收口证据根：`test_reports/f702/f/f3/run_state_tests_20261127T0405`（RED）、`run_build_20261127T0408`（build）、`run_state_tests_green_20261127T0412`（GREEN）、`run_typecheck_*20261127T04*`（typecheck）。
