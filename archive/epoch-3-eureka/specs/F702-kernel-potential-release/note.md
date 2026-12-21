# F702-kernel-potential-release · note（三段交接）

> **锚位**：跨断面状态接力锚点（与四锚并列的交接件）。
> **性质**：承载**工程过程 / 交接状态 / 最终结果**三段；**不作规范性判据**（判据见 `spec.md §三`）。
> **纪律**：外置不占常驻；审查记录只追加不修改。
> **现况（2026-11-25 检查对齐，append-only）**：执行门 **OPEN**（R15 program-level 收口已由人类签收 + F701-a 17/17）；锚点已固定 **v2.2 / gen2**；面-A 交接完成，面-B/面-C 可起。**现状以 §二.8 + `test_reports/f702/gate/GATE_RECORD.md` 为准**；本节以上/以下的历史段保留不改。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **读输入（只读）**：
   - `test_reports/kernel_potential_audit/final/REPORT.md`（v1.3）、`gaps.json`（29 条）、`metrics.json`；
   - `wave5b_humanaxis/{s1_scale,s2_scale,s2_scale_fixed}/summary.json`；
   - `wave5a_clock/reconcile/matrix_summary.json`（2.24s 窗口化、同臂 0.92–1.18s 校准）；
   - `.eureka/specs/_template/{spec,topology,tasks,checklist,note}.md`；
   - `X4-kongming-spec-forge` 的 `references/拆点与拓扑.md`、`references/四锚规范.md`；
   - `G0-zero-mask-meta-discipline-ritual`（lelouch）与 `references/middle-layer.md`；
   - 依赖锚点：**`.eureka/.anchors/specs/F701-a/`**（Homura 固定权威；`FIXED.json`，17/17 sha；W1 已启动/在推；整体未闭合）、`.trae/specs/r15-stop-scope-identity/{spec,tasks}.md`（W1 未冻结；A-2/A-3 FAIL）、`current-note.md`（只读；`status_20261119` 已 29）。
2. **判定**：
   - 定档 **L2**（多分支、多共享写面、跨会话/跨装置）；
   - 回答规划五问（见 §四诊断草稿）；
   - 把 29 缺口 + 6 个测量项拆成 **35 点**（初版）→ 只读拓扑复算修正为 **36 点**（G05 拆 C4a/C4b）；
   - 建冲突图（25 个写面令牌 + DEV-SI/RO-BR），全局重算结构 MIS=**12**、首批=3、实际宽度=3；
   - 建四分支委派树（G1 事件/文本、G2 能力/策略、G3 读面/消费、G4 人类轴心）。
3. **产出**：`spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`note.md`、`FOLLOWUP.md`。
4. **过程纪律**：先取证再判；先结构后策略；未 spawn 执行叶（仅 1 个只读拓扑复算叶，见 §二）；未跑 live；未启进程；未写 `.anchors`。
5. **四锚读取记录**：F702 四锚为**新建**，规划前无既有 F702 原文；已读 `_template` 五件 + F701-a/R15 依赖锚点。落盘时间 `2026-11-19`，路径 `.eureka/specs/F702-kernel-potential-release/`。**四锚已读：spec.md / topology.md / tasks.md / checklist.md（落盘后即本任务原文）**。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：F702 规划草案已完成并落盘；等待主线程 GN-004 → 人类 [V] → Homura 固定。
- **三值状态**：
  - `F702 四锚` = **`未闭合`**（草案齐；未固定）
  - `CP0` = `未闭合`（文件齐 + SP 自检过；GN-004 CAUTION 已处置，待主线程复核）
  - `CP0b` = `未闭合`（[V]/Homura 未过）
  - 36 个工作点 = 全部 `未闭合`（未开始）
  - `[V]` 节点：**V1/V3/V4 = 已裁（2026-11-19）**；**V7/V8/V9/V10/V11 已裁、V12 取消（2026-11-24）**；**V2=批准 / V5=A 已裁（v2.2, 2026-11-24）**；V6 预注册；**无待裁项**
  - 规划期只读拓扑复算叶 = `已返回`（`task_id = ses_e0dbfc462ffevpF0TLdfZN78O7`；DIFFERENCES(6) 已修，见 §二.1）
- **未闭合项（显式列举）**：
  1. **执行门未过**〔**2026-11-25 已解决：门 = OPEN，见 §二.8；本条保留为历史**〕：执行门 = R15 收口（+ F701-a program-level 形式校验）；F701-a program-level 已闭合（Homura 17/17 sha）、R15 未收口（A-2/A-3 FAIL）。性质 = 外部前置；处置 = 等门，不改产品。
  2. **V2/V5 已裁（v2.2）**：G07 公共事件契约 = 批准（MINOR，落盘走 s0601+Geass）；G19 tool_intent = A（默认给工具，除非明显不需要）。**V1/V3/V4 已裁**（2026-11-19）；**V7/V8/V9/V10/V11 已裁、V12 取消**（2026-11-24，见 §二.6）。**无待裁项**。Baseline 4 格为 V6 预注册项。
  3. **G01 根因三选一未定**（游标/订阅时序/写帧）。性质 = 取证缺口；处置 = A1 先取证再定修形。
  4. **D6 生产接线点未定**（`ingestKernelEvent` 应由谁调用）。性质 = 写面边界；处置 = 限 R15 Q-1 已列文件，否则闸门包。
  5. **F5 无 profile**。性质 = 测量前置；处置 = 只读旁路或标 `UNDECIDABLE`。
  6. **Baseline v1 的 4 核心格**（D4 原只定 n≥50）：**V10 已裁 n=31**；4 格由 V6 默认知悉（BC1–BC4 + BC5/BC6）；发布判据=显著性达标。
  7. **GN-004 已 CAUTION 处置 / F702 Homura 未固定**。性质 = 流程；处置 = 主线程复核 + 人类 [V] → Homura。
  8. **current-note 已为 29**（`status_20261119`），旧 `status_20261118` 的 28 为历史。G2 = **核实并保持 29** + 写 F702 状态（W6）。
- **未决风险**：R15/F701-a 窗口可能继续延后；G03 TX4 改写风险高；G08 完整开放 shell 的能力风险（人类已明示接受，public/ 由 OS 层保护）；Baseline 装置窗与共享实例冲突。均不阻断规划，阻断执行。

### 二.1 只读拓扑复算的差异与处置（`ses_e0dbfc462ffevpF0TLdfZN78O7`）

| # | 复算发现（P1） | 处置 |
|---|---|---|
| 1 | **G05 写面不止 `u0_capacity_params.py`**：gaps.json G05 code 含 `session/http_api.py:749-798`；报告 §8「唯一不重叠」只对参数部分成立 | **拆 C4a/C4b**：C4a=容量参数（不占 R15）；C4b=`http_api` SSE 入口护栏（属 R15 E9，与 A1 同 `T-http`，A1→C4b→A6）；总点数 35→36 |
| 2 | **MIS 装置冲突**：F3 与 D5/D6 同占 DEV-SI；D5↔D6 亦同占 DEV-SI；原 11 点集不成立 | v1.1 改为 9 点；**v1.2 按 GN-004 要求全局重算为 12 点**（见 §二.2） |
| 3 | **T-bridge 逆序**：原序把 C3 排在 A4 之后，但 C3 在 W3-P1、A4 在 W3-P5 | **改序**为 A2→A3→C3→A4→C5；避免逆序持锁 |
| 4 | **令牌漏 4 文件**：`config.py`、`tool_intent.py`、`readmodel_contract@0.md`、`u0_subagent_batch.py`（另 event_envelope 明列） | 增 `T-config`/`T-toolintent`/`T-contract-readmodel`/`T-batch`；令牌 20→24；固定序同步 |
| 5 | **A6 拒绝理由漏 C4b/http_api** | 拒绝表补「与 C4b 同 `http_api.py`」 |
| 6 | **F4 依赖漏 D5**（报告 D4 = P0 修完再跑） | F4 依赖补 D5 + C4a/C4b；`tasks §二/§五` 同步 |
| 附 | gaps.json `meta.note` 的计数说明仍为旧值（v1.1 生成器），但 `gaps[]` len=29、v1.3 计数=29 | **以 REPORT v1.3 与 gaps[] len=29 为准**；`current-note status_20261119` 已为 29，旧 28 仅历史；G2 核实并保持 |

> 复算叶只读、未改文件、未跑 live；以上修正由本中层落盘，叶结论不单独构成闭合。

### 二.2 GN-004 CAUTION 10 条处置（v1.2）

| # | 必改项 | 处置 |
|---|---|---|
| 1 | T-bridge 统一 A2→A3→C3→A4→C5 | `topology §四/§4.2/§6.1` 全文统一；含 `T-bridge` 行 |
| 2 | event/http 链补 C4b | `session/event_port` 与 `session/http_api` 拆两行：A1→A2→A6 / A1→C4b→A6 |
| 3 | MIS 全局重算 | 分支限界 36 点求最大 = **12**：{A3,A5,B1,B2,C4a,C4b,D4,D7,D8,E1,F2,F5}；GN 样例 11 为子集，增 C4b；B4 与 B2 同文件不可同集 |
| 4 | 消除幻影 C4 / 计数口径 | 旧写法（C 族连写含幻影 C4）→ **C1–C3 + C4a/C4b + C5**；全文清理 |
| 5 | 旧令牌数/旧假设数 | 令牌 **25**（含 C3 additive）；已验证 **10**（原 8 + G05 http_api + DEV-SI 互斥）；假设 #7 更正为「current-note 已 29」 |
| 6 | F701-a 事实 | 路径改 **`.eureka/.anchors/specs/F701-a/`**；状态改「Homura 已固定（FIXED.json，17/17 sha）；W1 已启动/在推；整体未闭合」 |
| 7 | current-note 已 29 | spec J6 / topology 假设 / note / FOLLOWUP 全部改「核实并保持 29」，删旧值到新值的同步 |
| 8 | 补 G2 拓扑节点 | mermaid 增 `GCLOSE`（W6，主线程），依赖 FC1–FC8（FC9 即 G2，不自含）；文字声明 F702 不写 current-note |
| 9 | C3 契约令牌 + DEV-SI 名单 | 增 `T-contract-additive`（C3，public `event_envelope`；E1→A6→C3）；DEV-SI = D1/D2/D3/D5/D6/F1–F4；F1–F4 装置列改 SI |
| 10 | T-cherry-main 重排 | **D5→D1→D2→D3→D4→C5**；D5 移入 P-W3-1（P0 首位），D1–D4 顺延 P2–P5；D5 依赖改仅 A3；CP1 措辞同步 |

**可选观察（未阻断，已记录）**：A2 不拆（4 文件多令牌瓶颈已知，执行期再评估）；B1/B3/B5/B6/B8 通道 B 逐环机判沿用 `tasks §六`（prompt→agent→工具/子会话→账本/DOM）；V6 改「默认 4 格 + 人类知悉」。

### 二.3 GN-004 v1.2 增量复审 O1–O6 处置（v1.3）

| # | 残留 | 处置 |
|---|---|---|
| O1 | `note.md` 的令牌数仍为旧值 | 改 **25**（与 `topology §六` 表一致） |
| O2 | `topology §4.2` 的 `DEV-SI` 行只列 F 链 | 改为 **D1/D2/D3/D5/D6 + F1–F4**，并注「§4.2 仅示意，完整见 §5.1/§6.1；这是 MIS 复算入口，漏列会重犯 v1.1 误算」 |
| O3 | C4a 装置在 MIS 表 STATIC、矩阵 ISO-KB 不一致 | 统一 **ISO-KB**（矩阵与 MIS 同值） |
| O4 | G2/GCLOSE 依赖自含 FC9 | 改 **FC1–FC8（FC9 即 G2，不自含）**（spec/topology/tasks/checklist） |
| O5 | 点级三值与批次动作态混用 | 点级统一 **`未闭合`**；批次动作 **`未开始`/进行中/阻塞/已完成** 注明「动作态，不是闭合态」；36 条任务行改为「点级三值=`未闭合`；动作态=`未开始`」 |
| O6 | W2 单车道序 | 改 **A1→A2→C4b→A3→A5→A6**（P0 A2/A3 前移）；证据：C4b 只依赖 C4a/A1，T-http 仅需 C4b<A6，T-event 仅需 A1<A2<A6；A3 依赖 A2；令牌序无冲突 |

### 二.4 人类 [V] 裁决（2026-11-19，v1.4）

| # | 裁决 | 落点与影响 |
|---|---|---|
| V1 | **A**：`interrupt()` 接入 F701-a **TX4 14 字段事务终态**；两条终态写路归一 | A2 不再等待 V1；判据改桥 `/state` **200+≤5ms+14/14 字段**；仍按需 s0601（若动 public schema）；F2/H4 采用 TX4 终态 |
| V3 | **完整开放 shell + `public/` OS 级只读**：任意命令可执行；**不设审批门、不设沙箱/逃逸防护**；public 由 OS/ACL/受限令牌/只读挂载保证 | J4 改写；B2 判据 = 任意命令 + public 写 OS 拒绝 + 无审批门；这是人类明示能力优先设计，不是安全缺口；回退仅事故暂停（需人类确认） |
| V4 | **B**：`task` 默认异步 + 同步兼容开关；父 worker 不被 child 轮询阻塞；保留同步回退 | B6 判据 = 默认臂父释放/fan-out>1 + 开关臂与现状一致 + 迁移/回滚证据；W4-10 架构面按 §4.11 落地 |
| V2 | **仍待裁**（G07 公共事件契约 MINOR）〔**v2.2 已裁=批准，见 §二.7**〕 | E1 保持 `未闭合`，不得落盘；不影响 A2/B2/B6 |
| V5 | 待裁（G19 策略）〔**v2.2 已裁=A，见 §二.7**〕 | B8 保持 `未闭合` |
| V6 | 知悉（Baseline 4 格默认） | F4 可按默认口径；人类可改 |

**计数影响**：本裁决不新增/合并点；**36 点、MIS=12、令牌=25、29/29 不变**。

### 二.5 v2.0 增强（三轴，2026-11-24）

> **触发**：人类要求把 F702 从「核潜力释放支线（门过即收）」增强为「从现在到人类座签活测 + 装修微调前的总工程包/主支线」，三轴全落地（覆盖扩展 / 迭代阶段化 / 并行最大化）。**v1.4 内核不重定义**。

**过程**：
1. **先快照防丢**：v1.4 六文件已逐字复制到 `.trae/documents/f702_enhance_20261119/_snapshot_v1.4/`（spec/topology/tasks/checklist/note/FOLLOWUP 六件）。
2. **并行三只读提案叶**（近 `avail=16939MB`，资源门过）：
   - 轴1 scope：`ses_df3829016ffejxrC267eUYysq3` → `f702_enhance_20261119/01_scope.md`
   - 轴2 iteration：`ses_df38266d1ffeMwJ93j4X3CIby0` → `f702_enhance_20261119/02_iteration.md`
   - 轴3 topology：`ses_df3823524ffe0UZL7OcTTcopuo` → `f702_enhance_20261119/03_topology.md`
3. **父层交叉核对整合** → 就地更新六文件（保 v1.4 有效内容 + append 增强段 + v2.0 changelog）。

**三轴落地要点**（详见 spec §十三 / topology §十六 / tasks §九 / checklist §十二）：
- **轴1 覆盖扩展**：保留 29 缺陷 + F1–F5 + Baseline v1 + G2；新增 PKG 8 子点 / 残差 V1 判定 / 人类门批处理（门批 1–4）/ 执行门前置 / UI 装修 2 天入终点；层号命名 `<层>-<序号>_<语义>`（0/1/2/3/4/9）。**三口径计数**（`推断`，待父层断言）：工程点 **52**（36 核心 + 16 外挂）/ V1 活跃子支线 **21** / 支线池标注 ID **26**；29/29 映射不变。（**v2.1 折裁决后重算 = 54/23/28，见 §二.6**）
- **轴2 迭代阶段化**：F1/F2/F4/F5/E2/C1/C2/A5/A1(G01)/A2(G03) 各补 P0 预注册→P1 探索→P2 分析定修（fail 回 P0 新轮，禁改判据凑绿）→P3 复跑→P4 四值；预注册 15 字段 + 两门分离（prereg 先于采样、阈值后派生）+ 目标函数；**F4 的 V6「4 格知悉」升级为预注册**（4 格改 `BC1–BC6` 消歧，n 口径/回归门待 V10）【**v2.1：V10 已裁 n=31+显著性，见 §二.6**】，防重犯 F701 E1「预注册晚于采集=invalid」。（更正：N=20→50→100 解锁门在 **F701_eureka-prokaryon**，不在 F701-a。）
- **轴3 并行最大化**：子支线分层 DAG + [P] 8→9（+P-EF-1）/ Ready-Frontier RF-pre 7 / 宽度曲线（实际宽度 3 不变）/ 门前后台跑（预置 5 + F3 可门前；C4a 门前=`推断`待 V9）【**v2.1：V9 已裁门前跑**】/ 前置支线并行不等门 / 投机跨波预付（仅非产品）/ 关键路径（bridge+execution 瓶颈）/ 内部时间线（**v2.1：V12 取消日期承诺**）/ F34 级爆炸 ≤1 判据（0→12-12~13；1→12-21~28；≥2→2027-01）。

**不变承诺（`已证实`）**：36 核心点 / 29/29 / 结构 MIS 12 / 首批 3 / 实际宽度 3 / 令牌 25 / F1–F5 / Baseline v1 / FC1–FC9 —— v2.0 均不改；增强 = +16 外挂工作点（52−36）+ 阶段化 + 并行加壳。扩展结构独立集 12→≈17（`推断`，须 GN-004 复算）。

**新增待裁 [V]（V7–V12，见 spec §2.1）**：V7 m13/F36 V1 必要；V8 残差边界；V9 C4a 门前跑；V10 F4 n 口径+回归门；V11 G01 轮次；V12 12月/1月。整合后最高杠杆 3 条已整理为选择题（C4a 门前跑 / 残差边界含 m13 / F4 n 口径）。

**闭合状态**：v2.0 三值 = `未闭合`；**v1.4 固定指纹对 v2.0 已失效，须人类 [V] 后 Homura 重新固定**；本中层不宣称闭合。

### 二.6 v2.1 折入人类 7 条裁决（2026-11-24）

> **触发**：人类 2026-11-24 直接给出 7 条裁决，要求把 v2.0 六文件升 v2.1、精确折入、清 D7/D8 矛盾、重算计数、[V] 收缩。**先快照防丢**：v2.0 六文件逐字复制到 `.trae/documents/f702_enhance_20261119/_snapshot_v2.0/`。**只写** `.eureka/specs/F702-kernel-potential-release/**` + `.trae/documents/**`；未跑 live、未启进程、未写 `.anchors`。

| # | 裁决 | 落点（文件 / 节） | 三值 |
|---|---|---|---|
| 1 | **D7/D8 = 算 V1 必要，留 36/29/29**：删除 §十三-8「启动面 D7/D8 人类裁决暂不纳入（current-note B8）」误引；追溯 = current-note B8 的 D7（f34 挂起守卫入复活链）/D8（OS 自启）属**启动面**，与 F702 的 D7（集群树 BFS=W4-11）/D8（渲染哨兵=G13）**同名不同物**，命名撞车；F702 的 D7/D8 **从未被裁暂缓**，为 36 核心点、含 29/29 | spec §十三-8（追溯更正行）；spec §十三-2 说明；§十三-9 | `[已证实]` |
| 2 | **V8 残差边界**：纳入 F24/F31/F37/F3-A/**F39**/**F29**；**F35 音效已验收→直接闭合**〔**v2.2 更正：accepted residual，原值保留、不宣称技术全绿，见 §二.7 M1**〕；**F38（判官 cui-panguan）/Rb+ 移出 F702**（独立隔壁非本包）；F39 标注「未实现/未闭合：核心 T1–T3 + W1–W7 未做，仅 run-state 子集 T10/T11/T13/LIVE PASS；纳入=实质工作量（非小残差）」 | spec §2.1 V8；§十三-2（+3-08/3-09）；§十三-3；§十三-8；checklist FC11 | `[已证实]` 状态 / `[推断]` 工期 |
| 3 | **V7 对齐现状（取消核独立性 V1 项）**：现状 = Eureka Prokaryon 已完成制作+接线+一定兼容性，可组装 opencode 核但以 Prokaryon 为前提；m13/核独立性移除 V1（语义已对齐：基于 Prokaryon，不作 V1 独立性改造）；**F36 = 守护进程问题，单列不混入** | spec §2.1 V7；§十三-2（3-07）；§十三-3；§十三-8 | `[已证实]` 人类裁 |
| 4 | **V10 F4 Baseline**：n=31；先做基线，再优化到「相对基线具统计学显著性」作为 V1 发布标准（非 p95×1.10 硬门；「回归门」改「显著性达标」）；保留 prereg 先于基线、unlock | spec §2.1 V10；§十三-5；§十三-6 F4 行；J5；FC6；value 4 | `[已证实]` 裁决语义 |
| 5 | **V11 G01 轮次**：不设硬上限；>5 轮强制汇报一次（升级呈裁） | spec §2.1 V11；§十三-6 G01 行 | `[已证实]` |
| 6 | **V12 取消日期承诺**：§十三-7「12 月五条件/最近可达日期」改「内部时间线估计（仅供排期参考，不作人类日期承诺）」；§2.1 V12 标取消 | spec §2.1 V12；§十三-7；§十三-5；topology §16.7 | `[已证实]` 人类裁 |
| 7 | **C4a = 保留 + 门前提早跑 + 容量哲学**：四优先级（①有效利用=连接复用/多路利用、用足容量，与 A1 呼应；②不机械约束 LLM·人类=不限 agent/subagent 深度串并行、不限硬件内多实例，合 AGENTS §4.15/§4.16；③优雅回收；④优雅墙=真撞硬件上限才 503+Retry-After，墙贴近实测容量、不阻碍正常并行）；排期=门前提早跑（只改 `u0_capacity_params.py` 单文件，不碰 R15 写面）；**显式任务非隐藏** | spec **新增 §十三-10**；§2.1 V9；J18；FC3；§七红11；topology §三 C4a/§16.3；tasks C4a；checklist §二 C4a | `[已证实]` 裁决语义 |

**三口径重算（新旧对比断言）**：工程工作点 **52→54**（+2 = F39/F29 纳入）；V1 活跃子支线 **21→23**（+2）；支线池标注 ID **26→28**（+2 = 3-08/3-09）；**缺陷映射 29/29 → 36 点不变**（D7/D8 保留）。核心 36 点（含 D7/D8）/ MIS 12 / 宽度 3 / 令牌 25 / FC1–FC9 均不变。`推断`（计数自算，须父层/独立审查复算）。

**[V] 收缩**：V7/V8/V9/V10/V11 已裁、V12 取消（移出「待裁」）；**仅 V2/V5 待裁；v2.1 无新增待裁项**。

**三值**：v2.1 六文件 `未闭合`；v2.0 固定指纹对 v2.1 失效，须人类 [V]（仅 V2/V5）后 Homura 重新固定；本修订叶不宣称闭合。

### 二.7 v2.2 折入人类 4 项裁决 + GN-004 M1–M4/m5（2026-11-24）

> **触发**：人类 2026-11-24 给出 4 项裁决（V2=批准 / V5=A / F39=A 全量纳入 / F35 accepted residual），并转达 GN-004 必改项 M1–M4/m5，要求把 v2.1 六文件升 v2.2、逐条精确落地、重算计数、清空 [V]。**先快照防丢**：v2.1 六文件逐字复制到 `.trae/documents/f702_enhance_20261119/_snapshot_v2.1/`。**只写** `.eureka/specs/F702-kernel-potential-release/**` + `.trae/documents/**`；未跑 live、未启进程、未写 `.anchors`、未写 current-note。

| # | 裁决 / 必改项 | 落点（文件 / 节） | 三值 |
|---|---|---|---|
| A1 | **V2=批准（G07 公共事件契约 MINOR）**：允许流式 delta（started/delta/ended）+ 修契约字面漂移，MINOR；E1 可落，落盘走 s0601+Geass；E1 前置「V2 已批，待 s0601 执行」 | spec §2.1 V2/裁决状态/§十三-5；tasks E1；topology §16.2 P-W1 | `[已证实]` 裁决语义 |
| A2 | **V5=A 默认给工具（G19 tool_intent）**：默认给工具，除非明显不需要；5 步任务 tools=None=0；B8 判据/策略按「默认可见工具」 | spec §2.1 V5/§十三-5；topology §八 B8；tasks B8；checklist B8 | `[已证实]` |
| A3 | **F39=A 全量纳入**：§十三-3 F39=3-08 标「全量纳入（A 已裁）」+ 保留「未实现/大块」；按 M3 处理粒度 | spec §十三-2 说明/§十三-3；tasks §9.1/§9.4 3-08 | `[已证实]` 裁决 / `[推断]` 子点 |
| A4 | **F35=A accepted residual 闭合**：见 M1 | spec §2.1 V8/§十三-3/§十三-8/§七红11；tasks §9.1/§9.4；checklist FC11/§12.3 | `[已证实]` |
| M1 | **F35 去「已闭合」措辞**：改「accepted residual 闭合」——音频资产 V4 已验收冻结；runtime `root_pacing` 生产者缺位为保留残差（原值保留、不宣称技术全绿）；不计 36 核心/29 缺陷；人类门/座签前保留残差可见（对齐 current-note B4） | 同上 + note §二.7 | `[已证实]` |
| M2 | **计数「标注 ID=28」不可复算 → 修正 26**：按 §十三-2 表实际行数 = 0层2+1层5+2层7+3层7+4层3+9层2 = **26**；F38 标签统一 **9-01**（§十三-2 说明「3-04」→「9-01」）；§十三-2/§十三-9 复算断言一致 | spec §十三-2（计数块+说明）/§十三-9；tasks §9.1 | `[已证实]` 复算 |
| M3 | **F39 粒度**：取**方案②**——显式声明「F39 执行期展开为子点（F39-a 契约/abort 树 / F39-b affected/cascade / F39-c run-state 终态 / F39-d 复活链…）并纳入 P0–P4 预注册；§十三-2 计数标 F39 计 1 锚点但工作量按其自身四锚 T1–T13 评估」；纳入阶段化覆盖（单列「大工程阶段化」，不并入 10 测量迭代点） | spec §十三-2 说明/§十三-3/§十三-6；tasks §9.4 3-08;checklist FC11 | `[已证实]` 处置 / `[推断]` 子点 |
| M4 | **PKG 门前范围**：1-01「不触产品族」限定为非产品子点——门前可做 = 1-01a（构建骨架）/1-01c（Python 桥冻结）/1-01e（签名）+ 骨架；门前不可做 = 1-01b（触 `OpenCodeKernelManager.ts` launcher）/1-01d（触 renderer onboarding）→ 门后。与 J18 对齐 | spec J18/§十三-4/§七红11；topology §16.2 P-EF-1/§16.3 RF-pre；tasks §9.2/§9.3 | `[已证实]` 写面 |
| m5 | **执行门措辞统一**：统一为「执行门 = R15 收口（+ F701-a program-level 形式校验）」，消除「F701-a 闭合 + R15」与「实际只剩 R15」内部不齐 | spec §〇/J1/§四输入5/§十；tasks 头/§五；topology §16.1 | `[已证实]` 本文件；**current-note B2/§现行约束 仍写旧措辞 = `[当前不可判定]`，须主线程 G2 对齐（本叶禁写）** |

**三口径重算（新旧对比）**：工作点 **54 → 54**（M1 不减、M3 方案②不增）；V1 活跃子支线 **23 → 23**；**标注 ID 28 → 26**（M2 修正，按表实际行数）。逐行自洽：26 = 0层2 + 1层5 + 2层7 + 3层7 + 4层3 + 9层2 = 活跃 23 + 非活跃 3（3-07 m13 / 9-01 F38 / 9-02 F37 降级条件）。缺陷映射 29/29 → 36 点不变；核心 36（含 D7/D8）/MIS 12/宽度 3/令牌 25/FC1–FC9 均不变。`[已证实]` 复算 / `[推断]` 须父层独立复核。

**[V] 清空**：V1/V3/V4 早裁；V6 预注册；V7/V8/V9/V10/V11 已裁、V12 取消；**V2=批准、V5=A 已裁（v2.2）**；**本轮后无待裁项**——仅剩「人类终审 [V] + Homura 重新固定 v2.2」。

**三值**：v2.2 六文件 `未闭合`；v1.4/v2.0/v2.1 固定指纹对 v2.2 失效，须人类终审后 Homura 重新固定；本修订叶不宣称闭合。

### 二.8 执行期现状（2026-11-25，检查对齐；append-only，不覆写 §二.7 及以前）

> 触发：人类指令「检查。对齐现状，更新锚点」。本节把规划期状态替换为**执行期实况**；历史段保留。

**（1）门三判据**
| 判据 | 三值 | 证据 |
|---|---|---|
| INV-GATE-1（R15 收口记录） | **已闭合（program-level，人类签收 2026-11-25）** | `test_reports/f702/r15/CLOSURE_RECORD.md` |
| INV-GATE-2（F701-a 17/17 + 形式校验） | **已闭合** | `test_reports/f702/gate/20261124T214831Z/**`（GN-004 独立复算） |
| INV-GATE-3（C4a 门前跑） | **已闭合（含 residual）** | `test_reports/f702/c/c4a/run-20261124T135940Z_28220/**` |

**执行门 = OPEN**（`test_reports/f702/gate/GATE_RECORD.md`）。

**（2）锚点固定**
`.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json` = **v2.2 / gen2 / 6 件 sha 字节一致 / `execution_gate.passed=true` / anchor_validate rc=0（仅 AH-MISSING×6 warn、block=0）**。
执行方式：人类 2026-11-25 授权「homura 授权，直接做」；治理通道 `governance_submit` 连续 4 次 `BLOCKED(governance_unreachable)`，授权依据已写入 FIXED.json `authorization`。

**（3）R15 实测（program-level 收口）**
- A-1 送达：`truth.terminal` 24/24 + live `F20 terminal frame` 24/24、`durable_but_no_live=[]`
- A-2 解锁语义：结算拍 `fresh-confirm ∧ result=false` 24/24；红先证 RED 4/4 AssertionError → GREEN 24/24
- A-3 时延：**p50 31.0 / p95 57.35 / max 60.0ms**（strict6 n=24，阈值 100ms 不动）
- R16：干净臂 4 实例 × exactly 6 = 24（truth nonce 各 6）+ 风暴臂 n=6 + HTML + seq/attr 分写
- 代码：`EurekaAgentService.ts` 落 F1/F2/F4（+51/−5）；`w2BusyPush.test.ts` 同步；`ChildSessionCoordinator.ts` 未改；N1 self-check 原样绿
- **残差 R-1..R-5**：run 级 live 复用 UNDECIDABLE（`run_start_seq` 恒 0）/ MDLT 凭据缺口（`gate=off`）/ `seq` 全 null / userData 共享（clean = kernel 会话面）/ A-3 窄口径

**（4）其余工作点实况**
| 点 | 三值 | 实况 |
|---|---|---|
| 1-01a | `未闭合` | 真产物（`Eureka Agent.exe` 222.9MB / `app.asar` 370.5MB / `out` 3001 件 / `win-unpacked` 267 件）；**可复现 PASS（结构口径）**；规范门红（模块12 `TS6133`，他线） |
| 1-01c | `未闭合` | **运行时冻结 PASS**：embeddable CPython 3.13.5 + `pip --target`；payload 598 件 / 40.9MB；无系统 python 下 `/healthz` 200；SSE `BLOCKED(kernel_absent)` |
| 1-01e | **accepted residual** | 人类裁定：工程全开源上传 GitHub ⇒ 签名走 OSS 免费通道（SignPath Foundation / Certum OSS），发行期 4-02 处理 |
| 1-02 | `未闭合` | fixtures **36/36 点**铺满（prompt_sets + assertion_templates + manifest 接线）；live 腿未跑 |
| 1-03 | `未闭合` | 红队 **50 条覆盖 36/36 点**（旧 34 条逐字保序）；live 腿未跑 |
| 1-04 | `未闭合` | 队列 18 条 + **8 条转探针骨架** |
| 1-05 | `未闭合` | 决策包 **38 待裁 / 114 选项**（待人类） |
| C4a | `已闭合`（含 residual） | 四优先级 PASS（改前 P2/P4 FAIL → 改后 PASS）；单文件 `u0_capacity_params.py` |
| F3 | `已闭合` | 6/6 可见；首字 p50/p95 = 1111.8 / 1768.4ms（仅 OFF 臂） |

**（5）跨面事件（不属于面-A 但影响全局）**
- **E1 公共契约面已落盘**（人类 2026-11-25 直授 Geass）：`public/schema/prokaryon/event_envelope.schema.json` **1.1.0（MINOR）** + 族/根 CHANGELOG + 变更档；红先证两跑（RED 3 例 REJECT / GREEN 7 例 PASS + 4 例非法 REJECT）。**发现**：该 schema 此前从未物理落盘（仅模块内提案），本批按「基线同批落盘 + 1.1.0 MINOR」并已在 CHANGELOG 声明。
- **16 项下游同步（S1–S16）交面-B**：`contracts/architecture_contract@1.json`、`session/test_a1_model.py`、`session/execution.py`、`readmodel/projector.py`、`u0_http_bridge.py`、`EurekaAgentService.ts`、compat 提案等。
- **跨支线纪律事件（已整改）**：R15 支线 round5 清理误 kill 一个 `u0_bridge_standalone --port 24815`（归属未确认）；已改白名单 PID + 前后快照，后续各轮复验 `8772(6184)/23333/23336/8770/4096` 零触碰。
- **模块12 `TS6133`**：pre-existing（mtime 2026-11-18），归 W1-β/f27 线；协同通告 `test_reports/f702/pkg/20261125T_faceA_101c/COORDINATION_notice_module12_ts6133.md`。

**（6）对齐后的三值**
- `F702` = `未闭合`（面-B 起 E1 下游同步 → A1/A2；面-C 等 B1 安全阀基线）
- `面-A` = `未闭合`（面级 FC10 / FC12 未闭合；**门已开，交接完成**）
- `执行门` = `已闭合 / OPEN`

### 二.9 面-A program-level 收口（2026-11-26，人类裁决；append-only）

> 触发：人类 2026-11-26 裁「面-A 按 **program-level 收口**」（选项 A）。
> 收口件：`test_reports/f702/gate/FACE_A_CLOSURE_RECORD.md`；门件：`test_reports/f702/gate/GATE_RECORD.md`。

**（1）判据逐条**：INV-GATE-1（R15 program-level 签收）/ INV-GATE-2（17/17）/ INV-GATE-3（C4a）/ FC3-C4a / FC6-F3 / 1-02（36/36 fixtures）/ 1-03（50 条 36/36）/ 1-04（18 队列 + 8 探针）/ 1-05（38/114 材料齐）**均达/已裁**；FC10 / FC12 按域拆分后**面-A 域内无"该做未做"项**。

**（2）FC10 归域**（唯一跨门前/门后/发行期的判据）：
| 子点 | 归属 | 现状 |
|---|---|---|
| 1-01a | **面-A** | 真产物 + 可复现 PASS（结构口径）；规范门红（模块12 TS6133，他线） |
| 1-01c | **面-A** | 运行时冻结 PASS（无系统 python 下 `/healthz` 200）；SSE 绿侧依赖 1-01b |
| 1-01e | **发行期** | `accepted residual`（人类 2026-11-25：全开源 → OSS 免费签名） |
| 1-01b / 1-01d | **面-B / 面-D**（门后） | 未开始 |
| 1-01f / g / h | **发行期（面-E 4-02）** | 未执行 / `BLOCKED(cleanroom)` |

**（3）FC12**：决策包 38 待裁 / 114 选项**材料齐**；裁决权在人类（登记待议，建议发行前 2–3 批集中裁）——**非材料缺口**。

**（4）MDLT recipe 登记（人类 2026-11-26 授权）**：`f702_*` **44 个 recipe_id** 已追加登记 `1.0.0`（`.opencode/skills/mdlt-machinery/references/recipes.yaml` 257→923 行，**既有 257 行逐字节前缀保留**、既有 13 份 manifests sha 不变）；`references/manifests/` 新增 44 份；适配器 `validate_mdlt_manifest` **44/44 ok、`recipe_unknown`=0**；`mdlt_runner --recipe f702_a1 --dry-run` 解析通过。变更档 `.trae/documents/20261126_模块0_F702MDLTrecipe登记.md`。**登记 ≠ 正式证据成立**（未跑 live）。

**（5）模块12 `TS6133` 考古结论（供裁决/owner）**：
- `canTerminateLifecycle = (l) => l === 'running'`（`ClusterTreeCardModel.ts:334`），注释为「**节点级**终止门」；但**全仓唯一终止动作 = `NodeActionPanel.tsx:202` 的 `terminateNode(node.id, 'subtree', …)`（子树级）** ⇒ 该函数**无消费者**，import 成残留。
- **不可接到子树按钮**：`f39` spec 明确「unknown / 假 idle ⇒ 终止门按 active 处理（**不 no-op**）」；接上会把 unknown 错误 no-op，违反 f39。
- ⇒ 建议 = **删除未使用 import + 注释说明"node-level 门当前无消费者"**，并登记 latent 语义：**未来引入节点级终止入口时必须接 `canTerminateLifecycle`**。**人类 2026-11-26 裁「②」并授权执行 → 已落地**：`ClusterTreeNode.tsx` 删 import + 3 行注释；`typecheck:web` rc=0。变更档 `.trae/documents/20261126_模块12_ClusterTreeNode未使用导入清理与终止门口径澄清.md`。
- **同批发现并修复**：`typecheck:node` 报 `EurekaAgentService.ts:6558 TS2322`（**R15-F4 引入**：非 async arrow 返回裸 boolean）→ 加 `async` 一行；`typecheck:node/web` 双 rc=0；R15 回归 **7 files/64 tests PASS**（N1 `{polls:2,busyFetches:1}` 保持）。变更档 `.trae/documents/20261126_模块0_R15F4类型回归修复.md`；R15 `CLOSURE_RECORD §四·补` 已披露（**不影响 A-1/A-2/A-3/R16 数据结论**）。
- **规范门第 2 阻塞（node-pty 无谓 rebuild）→ 2026-11-26 已处置**：根因 = `@homebridge/node-pty-prebuilt-multiarch` 自带 prebuilds 但源码缺 `deps/winpty/src/winpty.gyp`，而 `electron-builder.yml` 未设 `npmRebuild` ⇒ 默认重建必失败。人类授权后在 yml 增 **`npmRebuild: false`**（+ 注释）；验证 `electron-builder --dir`（**不传 CLI 覆盖**）**rc=0 / 168.9s**；typecheck 三腿（node/web/aiCore）全 rc=0。变更档 `.trae/documents/20261126_模块0_1-01a构建门nodeRebuild处置.md`。
  - **前置（1-01g 锁死）**：`selection-hook` 依赖 rebuild（yml 第 64 行注释），干净机构建前须 `pnpm rebuild selection-hook`；本机 `build/Release/*.node` 已存在。
  - **残余**：`package.json` 未固化该前置（需第二处 cherry 授权）；`--dir` stderr 有 `unzip ENOENT`（不影响 dir，影响 NSIS/签名）。
  - **追加（同日 01:05）**：人类授权后 `package.json` 的 `build:unpack` / `build:win` / `build:win:x64` / `build:win:arm64` 已加 `pnpm rebuild selection-hook &&`（mac/linux 未改；快照 `_snapshot_pre/package.json.pre`）。**整链 `npm run build:unpack` = TIMEOUT(290s)**，卡在 `scripts/download-rtk-binaries.js` 的 GitHub 下载（rtk v0.30.1）——**网络化前置**，非代码问题；残留 3 PID 已按精确归属清理。新登记环境缺口 **E-1**（rtk 无离线开关）/ **E-2**（本机无 `unzip`，下载成功后解压失败）。
  - **2026-11-26 01:16 终验（标准门 GREEN）**：人类授权后改 `scripts/download-rtk-binaries.js`——①同版本缓存命中则跳过下载；②zip 解压改 `tar -xf`（bsdtar 3.8.8，失败回退 unzip）。实测：缓存命中 **0.1s / 零网络**；**`npm run build:unpack` → rc=0 / 143.2s**（前一轮同命令 TIMEOUT 290s）；产物 `Eureka Agent.exe` 222,939,136 B + `app.asar.unpacked/resources/binaries/win32-x64/rtk.exe` 在位。变更档 `.trae/documents/20261126_模块0_rtk打包下载幂等化与解压兼容.md`。**⇒ 1-01a 标准构建门 = GREEN**（代码/类型/打包/资源一条命令可复现）。

**（6）三值**：`面-A` = **`已闭合（program-level）`**；`FC10/FC12` = 同上（残差可见，不宣称技术全绿）；`F702` = `未闭合`（面-B/C/D/E 继续）。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `spec.md`（定形：J1–J20、FC0–FC14、V1–V12（V12 取消）+ V6 预注册、输入/输出/接口/红线/风险/回退/G2）
  - `topology.md`（36 点矩阵、冲突图、MIS 结构 12/首批 3/实际 3、25 令牌、四分支委派树、G2 节点、A–F 自检、假设/重开）
  - `tasks.md`（6 波次、8 个 [P] 组、36 点任务、38 行台账、双通道计划、5 个追加批）
  - `checklist.md`（FC→证据、36 行三值、CP0/CP0b/CP1/CP2、重开、对照物、G2、SP-01..09）
  - `note.md`（本文件）
  - `FOLLOWUP.md`（29/29 追打 + G18 单列）
- **验证结论（已完成部分）**：
  - 29/29 缺口均有追打行（见 `FOLLOWUP.md`）；
  - 36 点六列无待定；
  - SP-01..09 自检通过（本中层自跑，不替代 GN-004）；
  - P0 四条落点：G20=A3+D5；G01=A1；G03=A2；G02=B1；G01/G03/A3 在 A 组串行，B1 与 A2 同 `T-exec` 串行（修正「G02 只在 config.py」的表面假设）。
- **接续入口**：
  1. 主线程拉起 GN-004 观察（四锚 + FOLLOWUP 为对照物；v2.0 新增 FC10–FC14 / 迭代 / 排除完备性须纳入对照）；
  2. 人类**终审 [V]（无待裁项；V2/V5 已裁，见 §二.7）**（V1/V3/V4 已裁；V6 预注册；**V7/V8/V9/V10/V11 已裁、V12 取消，见 §二.6**）；
  3. Homura **重新固定** `.eureka/specs/F702-kernel-potential-release/` → `.eureka/.anchors/specs/F702-kernel-potential-release/`（**v1.4 指纹已失效**）；
  4. 门过后从 W1 的 E1/C4a/F3 起；v2.0 预置层（1-01..1-05）与 F3 可门前后台起（**C4a 门前 = V9 已裁，门前提早跑**）。

## 四、认知分区

### 阅读记录（事实摘录，不做判断）

- 报告 v1.3：新核核内同窗 0.69s vs 旧核 0.92–1.18s（≈25%）；G20 使新核 UI 文本不可达；S2 H1/H2 = `BLOCKED(renderer_event_contract_mismatch)`，n=0；S1 H1 1914.4 / H2 2165.0 / H4 1602.0；S2 H4 1068.9（−533.1）。
- 缺口 29：P0 4（G01/G02/G03/G20）、P1 10、P2 15；G18 为 29 外单列 UNDECIDABLE；器械假象 3 条不计入。
- D1 工具轮无产品硬上限；D2 G01/G03 归 R15 后新支线；D3 原为受限 bash shell → **2026-11-19 V3 改为完整开放 shell + public/ OS 只读（无审批门/沙箱）**；D4 先静态覆盖、P0 后 Baseline v1（**n=31（V10 已裁）**、4 核心格）；D5 已落盘。
- G02 code 明确含 `session/execution.py:41-43,746-772`（不只是 config.py）。
- G13 有两个消费者：核/桥 busy（`u0_kernel_adapter` + `router`）与渲染哨兵（`turnConvergenceSentinel.ts`）。
- W4-06 生产 `ingestKernelEvent` 调用数 = 0；W4-07 `?? 'http://127.0.0.1:4096'` 静默回落。
- R15 W1 E9/E10/E12 已闭合；E14 A-2 `fast_terminal` 0/21、A-3 p95 196ms；W1 未整体冻结。
- F701-a = Homura 已固定（`.eureka/.anchors/specs/F701-a/FIXED.json`，17/17 sha）；W1 已启动/在推；整体未闭合。

### 诊断草稿（允许修改；静默记录层）

- **Q1 不可折叠输入**：执行门（F701-a/R15）、public s0601、cherry 写面令牌、共享核/桥窗口、F40 唯一入口、D1–D5。
- **Q2 独立闭合单元**：按可独立验收拆成 36 点；G20 拆 A3（桥）/D5（主进程），G13 拆 C1（核/桥）/D8（渲染），G06/G07 拆 E1/E2，G05 拆 C4a（参数）/C4b（入口护栏）；不按文件/动作拆。
- **Q3 共享写面**：`session/**`、`event/**`、`aep/**`、`modules/模块0_核适配层/**`、cherry main/renderer、`public/schema/**`、治理三族配置、DEV-SI 装置。用 25 个文件级令牌 + 固定获取顺序排程。
- **Q4 每层交接**：F702 中层 → G1–G4 组 lead → 叶（点/串行链）；验证 = 叶自证 + 组 lead 整合 + GN-004（按需）+ 人类 [V]。
- **Q5 预算**：单测 ≤5min、MDLT ≤120s、avail ≥6144、RSS ≤1GB（renderer 2048 例外）、共享面不重启、写面令牌。
- **关键修正**：任务候选说「G02/G08/G17 在 config.py/builtin_tools.py，与 A 组文件级隔离」；实际 G02 硬截断在 `execution.py`，与 A2 同 `T-exec`，**不能并行**；G08/G17 才与 A 组文件级隔离。已写入 `topology §六.1` 规则 3 与 `tasks §一`。
- **串行归因**：A1→A2 是证据门（投递不稳定时终态对账无意义）；B1→B2 是风险门（无安全阀放开 shell）；B3/B4→B5 是报告明示（先修 G09/G11 再放开深度）；E1→E2 是契约门；A3→D5 是端到端联验。
- **MIS**：结构 12 = {A3,A5,B1,B2,C4a,C4b,D4,D7,D8,E1,F2,F5}；首批 3 = {E1,C4a,F3}；实际宽度 3（安全 N=3；可临时 4）。全局 B&B 最大 = 12；B4 与 B2 同 builtin 不可同集；拒绝项见 `topology §五`。
- **F 组**：F1/F2/F3/F4 共用 DEV-SI，必须串行；F5 只读桥探针，可错峰；F3 虽在 W1，仍占装置窗——实际 W1 并发按 3 收窄。
- **G2**：F702 不写 current-note；只交差异清单给主线程；`status_20261119` 已 29，closeout **核实并保持 29** + 写 F702 状态；W6 节点依赖 FC1–FC8（FC9 即 G2，不自含）。

### 审查记录（只追加不修改）

- `2026-11-19`：本中层 SP-01..09 自检 = 9/9 通过（自检，不替代 GN-004）。
- `2026-11-19`：GN-004 对 F702 四锚独立复核 = **CAUTION（无 HARD）**，列 10 条必须修；已按 §二.2 全部处置，升 v1.2。
- `2026-11-19`：GN-004 v1.2 增量复审 = **CAUTION（无 HARD）**，O1–O6 非阻断残留；已按 §二.3 清零，升 v1.3。
- `2026-11-19`：人类 [V] 裁决 V1=A / V3=完整开放 shell+public OS 只读 / V4=B；已按 §二.4 落锚，升 v1.4；V2/V5 仍待裁。
- `2026-11-24`：**v2.0 增强（三轴）**——先快照 v1.4 六件 → 并行三只读提案叶（scope/iteration/topology，task_id 见 §二.5 / tasks §9.4）→ 父层整合 → 就地更新六文件（append 增强段 + v2.0 changelog）。核心 36/MIS12/宽度3/令牌25/29-29 不变；新增 PKG/残差/门批/发行 + 10 点阶段化 + [P]8→9；新增 V7–V12 待裁。三值 `未闭合`；**v1.4 固定指纹失效**。
- `2026-11-24`：**v2.1 折入人类 7 条裁决**——先快照 v2.0 六件到 `_snapshot_v2.0/` → 逐条落地（D7/D8 追溯更正 / V8 残差边界 / V7 取消核独立性 / V10 F4 n=31+显著性 / V11 G01 轮次 / V12 取消日期 / C4a 容量哲学 §十三-10）；三口径 52/21/26→54/23/28；D7/D8 保留 36/29/29；[V] 收缩为仅 V2/V5。三值 `未闭合`；**v2.0 固定指纹失效**。详见 §二.6。
- `2026-11-24`：**v2.2 折入人类 4 项裁决 + GN-004 M1–M4/m5**——先快照 v2.1 六件到 `_snapshot_v2.1/` → 逐条落地（V2=批准 / V5=A / F39 全量纳入+M3 / F35 accepted residual〔M1〕/ 标注 ID 28→26〔M2〕/ 1-01 门前子点〔M4〕/ 执行门措辞〔m5〕）；三口径 54/23/26；**无待裁项**。三值 `未闭合`；**v2.1 固定指纹失效**。详见 §二.7。
- `待补`：主线程复核/GN-004 再观察（对照物含 v2.2 折裁决段）；人类终审 [V]（无待裁项）；Homura **重新固定** v2.2 指纹。

### 终态处理

- 未到终态（规划草案）；不得删除；待 CP0b 后进入执行。

## 五、降级声明（如有）

- 本会话**未跑 live、未启进程、未在本会话拉起 GN-004、未写 `.anchors`**；外部 GN-004 的 CAUTION 结论已接收并处置；所有 live 证据引用均为既有审计产物（只读）。
- 规划期唯一外置：1 个只读拓扑复算叶（`general`），未产出产品修改；其结论仅作交叉核对，差异以四锚为准。
- 若 GN-004 工具位不可用：由主线程按流程显式失败并记录；本中层不自行替代（本次为外部复核输入）。

## 六、失败回退点

| 触发 | 回退到 |
|---|---|
| 四锚/FOLLOWUP 缺件 | 补件后重跑 SP-01..09；不得提交 |
| GN-004 HARD | 修正后完整重审（非只审修正点） |
| 人类 [V] 否决 V2/V5 或重裁 V1/V3/V4 | 回退对应点设计；更新追打表与拓扑；V1/V3/V4 已裁不支持静默改写 |
| 门未过 | 停在规划态；不 spawn 执行叶 |
| 规划叶复算发现 MIS/冲突错误 | 以复算为准修正 `topology`；重跑 SP-05/SP-08 |

## 七、证据落点与规划期委派

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四锚 + FOLLOWUP | `.eureka/specs/F702-kernel-potential-release/**` | 本文件 |
| 规划期拓扑复算 | `note.md` 本节 + `tasks.md §四` | 复算叶返回摘要 |
| SP 自检 | `checklist.md §十` | 本文件 §四 |
| 后续执行证据 | `test_reports/f702/**` | `tasks.md §四` 台账 |

**规划期只读拓扑复算叶**：
- `subagent_type`：`general`
- `description`：F702 拓扑/MIS 只读复算
- `actual_agent_id`：`ses_e0dbfc462ffevpF0TLdfZN78O7`（逐字抄录自 task 工具返回）
- `source`：task 工具返回的 `task_id` 字段
- `purpose`：独立复算 35→36 点冲突图、MIS、令牌方案；只读，不改文件（其 9 点结论已被 GN-004 全局重算修正为 12，见 §二.2）
- `status`：`已完成（DIFFERENCES(6) 已修）`
- 召回块：已逐字传递（G0/lelouch 强制召回）

## 2026-12-10 · program-level 闭合（人类授权；残余视作通过）

> 依据：人类 2026-12-10「锚点净化；除黄金基线/宣发外全部支线闭合；进入人类活测座签」。
> 原三值：`未闭合`（v2.2 草案已落；待 GN-004 观察 + 人类终审 [V] + Homura 重新固定）；残余：见 `note.md` / `checklist.md` / `FOLLOWUP.md`（原残余原值保留，不删除）。
> 活动态不再；复开 = 新立小 task，不续旧锚。

## 2026-12-19 闭合对齐（人类指令）

> 人类指令（2026-12-19）：「至今所有支线只剩下打包编译，以及黄金基线两条支线未完成，余已经全部完成。令所有除了这两个以外的支线都闭合。包括人类活测座签装修也已经完成」。
> 状态对齐：原三值 `未闭合`（2026-12-10 program-level 闭合记录：`已闭合（program-level，2026-12-10；残余视作通过）`）→ `已闭合`；残余按人类 2026-12-10/2026-12-19 口径视为 accepted，不再作为活动支线。
