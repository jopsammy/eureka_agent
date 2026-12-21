# GAP_K6D — 泛化缺口扫描（任务四锚 note/checklist 源类别）

> 扫描叶：K6d｜as_of 2026-12-08｜只读扫描，唯一写面 = `test_reports/promo_research/key_audit/k6d/`
> 产物：`decisions_k6d.json`（28 条：15 gap + 13 对照覆盖）

## 一、结论摘要

- **基线事实**：41 的 314 条决策中，`source_main` 命中 **`note.md` 仅约 2 条**、`checklist.md` 约 1 条、`spec.md` 约 7 条 —— **spec note/checklist 基本未被系统扫描**（K5 主要扫 spec.md + 变更档）。这正是 K5 指出的遗漏。
- 本扫描面：`.trae/specs` 46 个 note + 50 个 checklist；`.eureka/specs` 10 个 note（另 7 个 `.eureka/.anchors/specs` 为 Homura 固定镜像，去重）。强标记命中：`.trae` 467 条、`.eureka` 76 条。
- **新增 gap 关键决策 15 条**（其中 2 关键 / 12 重要 / 1 流程）：
  - 真正无 41/K5 对应：**9 条**（K6D-01/02/03/06/07/08/09/11/12）。
  - 部分对应、需补锚的细化裁决：**6 条**（K6D-04/05/10/13/14/15）。
- 按 spec 分布：f31 3、f38-b 2、F701-a 2，f26/f39/f38-cui/r15/f34/f25/f23/f37-b7 各 1。

## 二、判定方法

- **决策承载判据**：只取含人类权威（裁决/指令/否决/批准/授权/签收/立项）或定稿/冻结/阶段闭合/架构分叉/明确取舍者。
- **note 的甄别**：note 是「过程 / 诊断 / 裁决」混合体。剔除三类噪声——
  1. **状态/进度句**（做到哪了、证据计数、BLOCKED 清单）；
  2. **执行自述**（我读了 X、我改了 Y、GN-004 CAUTION-PASS）；
  3. **未决待裁项**（「待人类裁决」= 尚未发生的决策，只作线索不作决策）。
- 只把「裁决已发生 + 方向/边界被改变」的句子计为决策；裁决出处优先取人类原句或含逐字口径的段落。
- `in_41` 三值：`yes`=41/K5/K6a 有同主题条目；`partial`=有相邻/文档级条目但未单列该裁决；`no`=无对应。`gap=true` ⇔ 需补锚（`no` + `partial`）。
- 覆盖核验：对 41（314 条）+ K5（new/upgraded/partial/experiment/retained/important）+ K6a（19 条）合并文本按主题关键词比对。

## 三、新增（gap）关键决策

| id | spec / 源 | 线 | 裁决 | 为何关键 | in_41 |
|---|---|---|---|---|---|
| K6D-01 | f26 note | 615 | SD-02 A：Madoka「关」= 行为/直投关闭；共享核内部配置=人类接受残余 | eureka/chatbox 启闭的产品验收边界 | no |
| K6D-06 | f38-cui note | 135 | 崔判官自建统一底座（取消 Track A/B；cui.core+双适配+分层 root+Py/Rust+IDE） | CUI 最重架构分叉 | no |
| K6D-02 | f31 note | 454 | D7=A：聚合接受 53 项 candidate_static（保留/无动作/不可删） | 审计遗留面收口 | no |
| K6D-03 | f31 note | 499 | H1–H5=切干净（6 死组件零 import 直接删） | 死代码处置方向 | no |
| K6D-04 | f31 note | 17 | 人类终裁·审计闭合=C-f31-1~8，残余切割 | 「审计闭合≠清理闭合」口径 | partial |
| K6D-05 | f39 note | 17 | v12 activity-scoped 终止（runningRuns(subtree)/waiting_children/subtreeActivity/核递归） | 终止语义核心机制 | partial |
| K6D-07 | f38-b note | 1089 | G3 结项 A：接受 S3 −2 限定收口 | CUI 研究阶段门 | no |
| K6D-08 | f38-b checklist | 129 | 阈值「取严」：效应量门四维，出结果后不得改 | 一致性判据可证伪口径 | no |
| K6D-09 | r15 note | 112 | 「不要再打地鼠只修 4 个尾」，回答杠杆点/策略 | 性能方法论重定向 | no |
| K6D-10 | f34 note | 343 | C-5 统一模型（逐层上判；作废 case0/1/C 框架→T1~T8） | 卡死仲裁核心机制 | partial |
| K6D-11 | f25 note | 295 | 14min DUT 真实回合=合规（v31 豁免，装置侧 ≤5min） | 时间墙适用范围落地 | no |
| K6D-12 | f23 note | 13 | F23 正式闭合（2026-10-17；E6 重开=追加更正） | AC 迁移主线里程碑 | no |
| K6D-13 | f37-b7 checklist | 347 | v1.2 人类最终裁决：已批准基线，实施未启动；G1-C（GN-004 切出对账） | B7 对账冻结基线+治理边界 | no |
| K6D-14 | F701-a note | 357 | 「全部批准 A」批量：V2 契约参数 + V3/E-1/V4/共享栈 | 终止事务契约基线 | partial |
| K6D-15 | F701-a note | 797 | N 口径：解锁 64 / N 档 10–160 / 160 非上限 / FPS p95/p99 口径 | 集群树/渲染规模验收 | partial |

## 四、同构遗漏域（按 spec）

- **f31-architecture-audit**：审计终裁闭合 + D7=53 + H1–H5，三条全部或主要只存 note。
- **f38-b-cui-strategy-search**：G3 结项与「阈值取严」只存 note/checklist（VISION 与 closeout 之外的判据口径）。
- **eureka/specs/F701-a**：逐参数「全部批准 A」与 N 口径成组裁决在 note §14.1/§19.1，41 只有相邻的 V2 五件/N=20 解锁条目。
- **f26-mode-switch-system**：指挥档已覆盖，但 **SD-02 启闭语义**完全未覆盖。
- **f38-cui-panguan-system**：统一底座架构在 note 历史段，K5 的 K3-CUI-02 只到 11-02 七裁决。
- **f39-unified-termination**：activity-scoped 终裁在 note 修订记录，41 只到 affected[] 唯一集合。
- **f23/f25/r15/f37-b7**：各有一条主线/方法论裁决只存 note/checklist。

## 五、对照覆盖样本（gap=false，证明比对而非全量漏抓）

f45 custom-agent（V1–V8，41 DEC-202612-013）、f46 system-env-hint（V1–V5，DEC-202612-012）、f34 立项（Q3-074）、f27 移交 W1-β（Q3-011）、f36 D15 裁定（Q3W2-202610b-14）、f30 H1 终裁（Q3W2-202610b-22）、f26 指挥档（W2-202611a-13/28）、f38-b 不追量级（DEC-202612-034）、popper-sword 固化（W2-202608-20）、f37-drift M3（Q3-078）、f38-undo-turn（Q3-083）、f28 W4M2（W2-202611a-18）、f24-golden GB2 节奏（W2-202611a-15）。

## 六、这一源类别的遗漏特征（note 怎么写、怎么区分决策）

1. **裁决藏在修订记录/历史段**：note 的 `修订记录 vN` 与 `append-only` 段常直接写「人类终裁/裁决=X」，最易被变更档式抽取漏掉（如 f39 v12、f38-cui 11-04、f31 v27）。
2. **裁决与执行/证据同句**：如「GN-004 CAUTION-PASS + 人类批准 + 实现完成」连写，抽取器若只认「人类裁决」词会漏，若整句收又混入噪声。
3. **裁决以「门/编号」存在**：D7=A、C-5、G3、N-1..4、SD-02 等，需靠上下文（同段的人类原句）才判为决策，不宜按关键词单抓。
4. **`待人类裁决` 高密度**：note 中大量「待裁」是**未决态**，不是决策；误当决策会虚增（本扫描已排除）。
5. **compact/多轮 append**：同一 note 多次追加，早期结论可能已被后续终裁覆盖（如 f32 方向更正、f39 v12）；需按 append-only「较新优先」取终态。
6. **镜像双份**：`.eureka/.anchors/specs` 与 `.eureka/specs` 内容重叠，必须按决策去重，否则 F701/F702 会翻倍虚增。

## 七、局限与未闭合

- 未逐字通读超大 note（f38-b 198KB、f34 134KB、F701-a 229KB），采用「强标记抽取 + 定点回读原文」；可能仍有个别裁决只在长段落叙述而未命中强标记。
- `.eureka/.anchors/specs` 固定镜像按同主题与 `.eureka/specs` 去重；若镜像含后被回退的旧裁决，以 working 副本为准。
- 「无决策」清单（json summary）表示该 note 无**新增 gap**（覆盖或纯执行），非「零内容」。
- 所有条目均标 `confidence`；未在原文核到的未入册。

## 八、路径

- 数据：`test_reports/promo_research/key_audit/k6d/decisions_k6d.json`
- 本报告：`test_reports/promo_research/key_audit/k6d/GAP_K6D.md`
