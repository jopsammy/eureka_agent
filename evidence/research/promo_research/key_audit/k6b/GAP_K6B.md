# GAP_K6B — 设计文档源类别关键决策缺口扫描

> 扫描叶：K6b（设计文档源类别）。as_of 2026-12-08。只读扫描；写面 = `test_reports/promo_research/key_audit/k6b/`。
> 判据：决策承载（批准/否决/授权/裁决/立项/冻结/闭合/明确取舍/架构分叉/契约冻结/不可逆）。
> 对照基线：41（retained_old_key）+ K5（new_key/upgraded/partial/exp_adv）+ K6a（人类备忘类 19 条）。

## 一、总量与分布

- 抽取关键决策 **20 条**：**新增（gap=true）18 条**，**细化/部分（gap=partial）2 条**。
- tier：关键 9 / 重要 10 / 常规 1。
- 按域：核架构/Prokaryon/契约/度量 **10**；品牌/模块11 **3**；公共契约(schema) **2**；治理约束 **1**；集群树/模块12 **1**；HSG/模块13 **1**；watcher/模块9 **1**；blackbox/模块10 **1**。

| 域 | 条目 | gap |
|---|---|---|
| 核架构 / Prokaryon / 契约 / 度量 | K6B-01,02,03,05,06,07,08,09,10,20 | 8 true + 2 partial |
| 治理约束（永久账单/禁区） | K6B-04 | true |
| 集群树 / 模块12 | K6B-11 | true |
| HSG / 模块13 | K6B-12 | true |
| 品牌 / 模块11 | K6B-13,14,15 | true |
| 公共契约 / schema | K6B-16,17 | true |
| watcher / 模块9 | K6B-18 | true |
| blackbox / 模块10 | K6B-19 | true |

## 二、最硬 5 条（不可逆 / 架构分叉 / 契约冻结）

1. **K6B-03 · 10 面改名映射 + 不可逆面分级 + 工具名不改（demand-first）** — `compat_proposal@0.md:56`。产品面零 opencode 名词、内核面最小改名；面 2/8/9/10 MAJOR 不可逆须双写窗口；工具名/表名/Context Epoch 不改。41 只有 fork+rename 方向，无分级映射。
2. **K6B-05 · 终态作用域 session 级 → run 级（execution_contract 0.2.0, 2026-11-18）** — `execution_contract@0.md:295`。terminal 只关当前 run，新 prompt 开新 run；影响状态机/可续接。41 无（K2-12 为核终止事务，非执行 run 语义）。
3. **K6B-07 · G-TOOL-1 工具权限矩阵（2026-12-07）** — `architecture_contract@1.md:76`。read 全 agent 全仓可读、write/edit/patch 全 agent 可写、唯一硬约束=非 Geass 写 public/** 被拒→Geass(s0601)；bash 完整开放 shell；无 tool 轮次硬上限。晚于 41 cutoff。
4. **K6B-13 · logo 定稿 03 Ember 暖橙 + 造型 A Sliced E（2026-10-18）** — `模块11/FINAL_README.md:3`。token #C2410C/#F5A623。41 仅到『logo B2 先出候选』。
5. **K6B-16 · W3 question 运行时 v2 事件入公共契约（2026-12-07, event_envelope 1.2.0 MINOR）** — `public/schema/CHANGELOG.md:5`。EC-7 选择题事件化、经 s0601 人类直接授权 Geass；晚于 41 cutoff，属不可逆契约面。

## 三、遗漏特征（设计文档 vs 变更档的差异）

1. **架构基线契约整类缺失**：设计文档承载 @0/@1 契约的架构基线（四平面/AEP/五不变量/权威层级/永久账单 13/禁区 14/10 面改名映射），变更档通常只引用不重述；41 抽取自变更档 → 整类基线契约未入 41。
2. **模块级所有权/依赖/迁移结构裁决只在模块文档**：模块12 R0 行为中性迁移+端口化（K6B-11）、模块9 零依赖+MessagePort（K6B-18）、模块10 第三视觉域（K6B-19）——不进变更档。
3. **资产定稿落在资产 README/FINAL_README**：logo 03 Ember、字体 Segoe→Inter（K6B-13/14）、品牌归档模块11（K6B-15），41 只到候选。
4. **契约冻结/版本推进授权链内嵌 CHANGELOG**：含晚于 41 cutoff 的 question.v2 1.2.0（12-07）、SSE 错误帧 1.0.0（11-26）；41 未覆盖。
5. **『实现即架构』的较晚裁决**：G-TOOL-1 权限矩阵（12-07）、A1 model_runner 自调 provider（K6B-06）、run 级终态（K6B-05）、冷面 N/A→IMPLEMENTED + outbox（K6B-10）——变更档尚未回抽，仅在契约/README 生效。

## 四、部分覆盖（gap=partial，需并入而非新增）

- **K6B-09** 权威层级：K5(K2-04) 已覆盖『维度分权威』；本扫描补四本账 B1–B5 定义 + 9 类差异归因闭集 + 跨维度不作等值对账。
- **K6B-20** 单写/收敛：K5(K2-03) 已覆盖单写账本；本扫描补『V1/V2 执行路径收敛为同一实现 + 分片无 DB 写句柄』细化。

## 五、证据与路径

- 产出：`test_reports/promo_research/key_audit/k6b/decisions_k6b.json`（20 条，含 evidence{path,line,quote}）、本文件 `GAP_K6B.md`。
- 纪律：只读；未 spawn 下级；所有条目附原文 path+line+quote；未找到精确原文者已标注（本批全部 high confidence，均有明确行号引用）。
