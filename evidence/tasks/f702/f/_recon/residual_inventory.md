# F702 面-E · 残差登记基线盘点（残差登记 / V1 收口前置）

> **性质**：只读盘点登记（recon）。面-E 叶产出，**只承接证据/残差登记，不写产品核心**（3-08 F39 核侧写面归面-B；面-E 只登记）。
> **依据**：`zhongda/05-acceptance-release/face-spec.md`（§二 INV-E-2/3/4、FC11）、`face-tasks.md`（E-B6 / §六 F39）、`face-topology.md`（§二 点级矩阵 / §三 冲突图）；F702 `spec.md §十三-2/§十三-3`（残差纳入表）；各分支四锚 + `current-note.md`（B1/B4/活跃支线路由）。
> **三值口径**：`已闭合` / `未闭合` / `当前不可判定`（禁止二值；BLOCKED/UNDECIDABLE 不得写成 PASS/绿）。
> **诞生时间**：2026-11-26；本文件**唯一落点** = `test_reports/f702/f/_recon/residual_inventory.md`。
> **免责**：本盘点**只登记现状、判定归属与依赖**，不执行、不改在飞 residual、不宣称任何产品绿。状态以各支线四锚 + `current-note` 为准；本文件滞后时以原文为准。

---

## 〇、总览表

| 项 | 映射（F702 §十三-2） | 三值状态 | owner / 写面 | 装置 | 可否独立（不依赖核心 live） | 错峰要求 |
|---|---|---|---|---|---|---|
| **3-01** | F24 双通道 + F24-β 再冻结（`f24-dual-channel-suite` + `f24-beta-final-freeze`） | **未闭合**（F24=条件闭合〔2026-10-21〕；F24-β=预留未启动） | f24 证据（`test_reports/f24/**`）；F24 支线已折叠冻结 | STATIC | **可独立**（静态/证据；β 再冻结属分发前门，非核心 live） | 无 RB；与 F5/3-06 同独立集可并行 |
| **3-03** | F37 残余（`f37-*`，落地包 [V] 接受带残差） | **未闭合**（F37 未最终闭合；落地不可全包闭合） | 按 face 权威 = **module12**（见 §二 归属待澄清）；证据 `test_reports/f37/**` | **RB（≤2）** | **不可独立**（通道 B / live-UI 依赖） | **与面-D D6/D7/D8 共享 RB ≤2，须错峰**（不同时 >2） |
| **3-05** | F3-A 模式通道 human UI live 收口（`f26` F3-A 残余） | **未闭合**（f26 整体未闭合；human Cherry UI live 未闭合） | `f26` 区段（**与面-D 渲染文件级隔离**）；证据 `test_reports/f26/**` | SI | **不可独立**（human UI live 依赖） | 与面-D 渲染文件级隔离，不占 RB |
| **3-06** | F31 架构审计 live 门（`f31-architecture-audit` CP6） | **未闭合**（审计 C-f31-1~8=已闭合〔2026-10-21 人类终裁〕；**CP6 live 门未闭合**） | `f31` 证据（`test_reports/f31/**`） | STATIC（+ CP6 live 门） | **部分**（静态残余可静态判；CP6 batch2 运行期冒烟属 live → 整点不可独立） | 无 RB；与 F5/3-01 同独立集可并行 |
| **3-08** | F39 核侧统一终止（`f39-unified-termination`，全量纳入 A/V8，M3 阶段化） | **未闭合**（未实现、T1 警示放行；核心 T1–T3+W1–W7 未做） | **核侧写面（session/bridge）归面-B（post-core，面-B 持令牌）；面-E 只读证据/残差登记** | ISO-KB | **不可独立**（核心写面属面-B，须 post-core） | post-core 串行复用面-B 已释放令牌 |
| **3-09** | F29 产品侧迁移/init（`f29-runtime-config`） | **未闭合**（WP2/WP4/WP5/WP6 等多项未闭合；WP4 启动侧部分已闭合） | init/config 投影；证据 `test_reports/f29/**` | DEV-CLEAN | **部分**（静态投影可；迁移/init 通道 B live 依赖） | DEV-CLEAN 独立登记，**不并入 DEV-SI** |
| **F35** | accepted residual（`f35-ux-soundscape`） | **已闭合（accepted residual，人类 2026-11-24 裁）**；原值保留、**不宣称技术全绿** | 无新增写面（accepted；`test_reports/f35/**` 证据 + current-note B4） | — | **可独立**（accepted，无需核心 live） | 无装置 |
| **F38/Rb+** | **非本包（不纳入、不阻塞 V1）** | — （显式标注：`9-01` 独立隔壁，m13 已移除 V1） | 不在面-E / F702 写面 | — | 不适用 | 不适用 |

> **合计登记项**：6 支线（3-01/03/05/06/08/09）+ F35 accepted residual + F38/Rb+ 非本包 = **8 项**（其中 6 实质 V1 残差、1 accepted residual、1 非本包）。

---

## 一、逐项登记（6 支线）

### 3-01 — F24 双通道 + F24-β 再冻结

- **三值状态**：**未闭合**。分拆：
  - `f24-dual-channel-suite`：**条件闭合**（2026-10-21 人类终裁：V-f24-1/2/4 批准、V-f24-3 批准冻结；T3 五审警示放行 + SB-A′ 知悉；残余挂账 = **B-07b / G2 UI / P5 R3/R5/R9**）。
  - `f24-beta-final-freeze`（F24-β）：**预留（未启动）**——S5 全部支线闭合后、分发前执行；未执行前**不得宣称分发基线最终冻结**。
- **owner / 写面**：`f24 证据`（`test_reports/f24/**`）；F24 任务族已于 2026-11-24 锚点净化 Wave3 折叠冻结（旧锚在 `archive/anchors/branches/f24-dual-channel-suite/`）。F24-β 写面 = 其自身四锚 + 证据。
- **闭合判据**（face-topology §二）：**136 案 live + β 再冻结**（双通道 136 案 + F24-β 分发前再冻结/零劣化）。
- **证据落点**：`test_reports/f24/**`（含 `channelA/`、`channelB/`、`baseline/`、`close_gap/`、`b07b_static_20261112/`、`d10_settle_20261116/` 等）；F24-β 将于 `test_reports/f24-beta/**`（预期待建）。
- **可否独立**：**可独立**（STATIC，不依赖核心 live；β 再冻结是分发前门，不依赖核心 live）。
- **错峰**：无 RB；面内独立集 `{F5, 3-01, 3-06}` 可并行（RO-BR/STATIC/STATIC）。

### 3-03 — F37 残余（module12 写面）

- **三值状态**：**未闭合**。`f37-homura-s-gun` 未最终闭合（H-14f / C-HSG-6 / C-HSG-12 / 人类签收未发生）；`f37-anchor-discovery` 落地包 **[V] 已接受（带残差）、LAND-G2 done，但不可宣称全包闭合**（残余含 WP-08 `8态/G-7/GC/R4`、WP-09 `0.40/1e5`、通道 B 全 UI 后置）。
- **owner / 写面**：**归属待人类/面-E owner 澄清**——face 权威（`face-spec §一`、`face-topology §二`、F702 `topology §16.6`、tasks §9.4）将 3-03 写面标为 **module12**、判据取 `8 态/G-7/GC/R4 + 通道 B`；但 `f37-homura-s-gun` 的 UI 落在 **模块13（HSG UI）**、`f37-anchor-discovery` 的 CUI 落在 **模块14**。**module12 与具体 f37 子支线的对应关系在 spec 未明示**（module12 = 集群树可视化，其 HSG/锚点展示挂接关系未在 3-03 行写明）。→ 登记为 **写面归属待人类澄清**；执行前须面-E owner/人类确认 3-03 实际写面是 module12 本体还是 f37 某子支线的 module12 区段。
- **闭合判据**（face-topology §二）：**8 态 / G-7 / GC / R4 + 通道 B**（源自 `f37-anchor-discovery` WP-08/WP-09 残余口径）+ F37 自身最终闭合门（H-14f 人类审阅 / C-HSG-6 人类复核 / C-HSG-12 真实迁移+签收）。
- **证据落点**：`test_reports/f37/**`（含 `hsg/`、`w1/..w4/`、`anchor_audit/`、`drift/`、`b7/`）。
- **可否独立**：**不可独立**（通道 B / live-UI 依赖；F37 最终闭合依赖人类签收）。
- **错峰**：**RB ≤2，与面-D 渲染 D6/D7/D8 共享，须跨面调度错峰**（D6/D8 或 D7 与 3-03 不同时 >2）。此为**唯一硬装置冲突项**。

### 3-05 — F3-A 模式通道 human UI live 收口（f26 区段）

- **三值状态**：**未闭合**。`f26-mode-switch-system` 整体未闭合（C1/C6 无条件已闭合、C4 条件闭合、C2 chat 行为面已闭合、C3/C9 机器面已闭合；**C5 未闭合**〔chat 态能力面未完全不可达〕、**C7/C8 未闭合**；human Cherry UI live / b7 `persistentInconsistencies=13` / 生产 8770 正向令牌路径 UNDECIDABLE 为残余）。
- **owner / 写面**：`f26 区段`（**与面-D 渲染文件级隔离**，不越界写面-D）；证据 `test_reports/f26/**`。
- **闭合判据**（face-topology §二）：**human UI live + R18 只读归因**（3-05 合并 F3-A 残余与 R18 child p95 尾 / B_bridge 残差的**只读归因**；产品修属性能主线，不越权）。
- **证据落点**：`test_reports/f26/**`（含 `f3_ui_only_20261107/`、`f26_close_20261108/`、`w0/..w4m1b/` 等）；R18 只读归因借 `test_reports/r18/R18_REPORT.{html,md}`。
- **可否独立**：**不可独立**（human UI live 依赖 SI 装置 + 真实 Cherry UI；R18 已出报告但只作只读归因，不构成 3-05 闭合）。
- **错峰**：SI 装置；与面-D 渲染**文件级隔离**，不占 RB。

### 3-06 — F31 架构审计 live 门（CP6）

- **三值状态**：**未闭合**。`f31-architecture-audit` **审计范围（C-f31-1~8）已闭合（2026-10-21 人类终裁）**；但 **CP6（交付前 T3 + 人类坐签 / batch2 运行期冒烟 live 门）未闭合**（53 项只能 register_no_action〔落 `opencode/**` 禁写面〕，G1/G2 人类「关闭或显式接受」未完成；batch2 运行期冒烟未执行，属 CP6 live 门，不冲抵 59 项）。
- **owner / 写面**：`f31 证据`（`test_reports/f31/**`）。
- **闭合判据**（face-topology §二）：**CP6 live 门**（batch2 运行期冒烟单列 live + CP6 残余 G2 聚合接受 + 交付前 T3）。
- **证据落点**：`test_reports/f31/**`（含 `cp6_residual_20261112/`、`cp6_closeout_20261116/`、`cp6_static_20261110/`、`c01/`、`c02/` 等）。
- **可否独立**：**部分**——静态残余（53 项技术命题）可静态唯一确定、不需 live；**CP6 live 门（batch2 冒烟）属 live**，故整点**不可独立**。
- **错峰**：无 RB；STATIC，与 F5/3-01 同独立集可并行。

### 3-08 — F39 核侧统一终止（面-E 只承接证据/残差登记）

- **三值状态**：**未闭合**。`f39-unified-termination` **未实现、未闭合、T1 警示放行**（v14/v15）；核心 **T1–T3 + W1–W7 未做**，仅 run-state 子集 T10/T11/T13/LIVE 通过；W0 契约/核设计草案已落盘但 W1 未开始；V1/V2 未冻结/开工。
- **owner / 写面**：**核侧写面（session/bridge）归面-B（post-core 复用，面-B 持令牌）**；**面-E 仅只读证据/残差登记，不写核心**。M3 阶段化：计 1 锚点，工作量按 F39 自身四锚 T1–T13、执行期展开子点（F39-a 契约/abort 树 / F39-b affected/cascade / F39-c run-state 终态 / F39-d 复活链…）+ P0–P4 预注册，**不塌为 1 工作点/1 台账行**。
- **闭合判据**（face-topology §二 / face-tasks §六）：**T1–T3 + W1–W7；M3 子点 + P0–P4**（按 F39 四锚）。
- **证据落点**：`test_reports/f39/**`（`w0/..w7/`、`geass_landing_20261105/`、`regression_20261105/` 等）；面-E 仅登记，不新增核心证据。
- **可否独立**：**不可独立**（核心写面属面-B，必须 post-core 串行复用面-B 已释放令牌）。
- **错峰**：ISO-KB；按面-E spec「F39 核侧 post-面-B 串行复用」调度。

### 3-09 — F29 产品侧迁移/init

- **三值状态**：**未闭合**。`f29-runtime-config` 多项未闭合：WP2（FC2 迁移转换执行不稳定 / IN-02 间歇）、WP4（FC4 mask/compat，启动侧已闭合、dual「源只读投影」消费侧）、WP5（FC5 待 WP4）、WP6（FC6a/FC6b 通道 A+B 已闭合，但整体 CP1 未闭合）；V2b 已闭合（S4）。整体**未闭合、不宣称闭合**。
- **owner / 写面**：`init/config 投影`（`.eureka/config` 产品侧配置，不入 public）；证据 `test_reports/f29/**`。
- **闭合判据**（face-topology §二）：**迁移/init 达判据**（FC1–FC10 主判据链；见 `f29 spec §四`）。
- **证据落点**：`test_reports/f29/**`（含 `w0/`、`w1/`、`w2/`、`f04_impl/`、`f04_reuse/`、`wp8_static_20261110/` 等）。
- **可否独立**：**部分**——静态投影/选择面可静态判；迁移/init 的通道 B（提示词注入驱动真实迁移）依赖 live，故整点**不可独立**。
- **错峰**：**DEV-CLEAN 独立登记，不并入 DEV-SI**（4-02/1-01 尾与 f29 共用 DEV-CLEAN）。

---

## 二、F35 accepted residual（原值保留）

- **三值状态**：**已闭合（accepted residual，人类 2026-11-24 裁）**；**原值保留、不宣称技术全绿**。
- **内容**：`f35-ux-soundscape` = key 行为音效系统。**音频资产 V4 已验收冻结**（V1~V4 四版保留；catalog 22 音全指 V4；question_asked 接通；settings v2+212）；**runtime `root_pacing` 生产者缺位为保留残差**（F34-E guard 未运行 → root_pacing 生产者缺位；三段代码路径已验证但生产者缺位）。
- **计点口径**：**不计 36 核心 / 29 缺陷**（F702 spec §十三-3 / INV-E-2）。
- **owner / 写面**：无新增写面（accepted residual）；证据 `test_reports/f35/**`（`review_v4/`、`root_pacing_wiring/`、`f35_tf/` 等）+ 支线 `f35-ux-soundscape`。
- **闭合判据**：**音频资产 V4 已验收冻结 + `root_pacing` 生产者缺位作为保留残差登记可见；原值保留、不宣称技术全绿；人类门/座签前保留残差可见**。
- **可否独立**：**可独立**（accepted，无需核心 live）。
- **诚实边界 / 交叉登记**：`current-note.md` **B4 仍列「F35 未全局闭合」**（V4 已批准全冻结 + 代码级接线完成，`root_pacing` 生产者缺位）——本项按 F702 人类裁决登记为 **accepted residual 闭合**，**同时保留 current-note B4 的「未全局闭合 / 生产者缺位」残差可见**；二者不矛盾：accepted residual = 人类接受该残余、原值保留、不要求技术全绿。**人类门/座签前须确认保留残差可见**（INV-E-2 / §六 面人裁点「F35 残差可见性」）。

---

## 三、F38/Rb+ — 非本包（显式登记，不纳入、不阻塞 V1）

- **状态**：**非本包**（F702 `spec §2.1 V8`、`§十三-8`；`9-01` 判官 `f38-cui-panguan-system` 含 Rb+，为**独立隔壁支线**）。
- **处置**：**不纳入 F702、不阻塞 V1**；m13 已移除 V1（V7）。本盘点**不夹带**其为本包项，仅作显式可见登记（FC11 要求「排除项与隔壁显式留可见，不沉默」）。
- **owner / 写面**：不在面-E / F702 写面；其自身支线 `f38-cui-panguan-system`（Track A/B 未实现，V1 spec 冻结待人类裁）。

---

## 四、在飞残差证据（只读参考，禁止写/改/阻塞）

> 说明：`test_reports/f702/residual/laneA/`、`laneB/` 为**在飞并行**证据（面-B 残差收尾），**面-E 不写不碰**。二者与面-E 6 支线**不是同一批**；此处仅作登记参考，避免面-E 误入。

| lane | 归属（明确） | 在做什么（只读观察） | 与面-E 6 支线关系 |
|---|---|---|---|
| `laneA`（`run-20261126T090611Z`） | **面-B**（残差收尾叶 A） | R-2 legacy 全量镜像有界分页 / R-10 安全扫改事件静默触发 / R-7 c13 P-1 观测点错配（机制级 PASS，待独立复核；不宣称产品全绿） | **非面-E 6 支线**；属面-B 残差（R-1..R-10 族），面-E 不得写/阻塞 |
| `laneB`（`run-20261126T090426Z`） | **面-B**（残差收尾叶 B） | R-3 `/session` 增量 `start=` 读模型下界 / R-8 stub→merge 契约 / R-1 B9 per-shard 定稿（机制级 PASS，待独立复核；不宣称面闭合） | **非面-E 6 支线**；属面-B 残差，面-E 不得写/阻塞 |

- **归属判定**：两 lane 均**明确属面-B**（报告自述「残差收尾叶 A/B」），**无「归属待人类澄清」**。面-E 与 laneA/laneB 的写面交集仅在 `test_reports/f702/residual/**` 目录树，但内容归属分属面-B/面-E，**不得互相覆盖或阻塞**。
- **依赖提示**：laneB R-3 端到端 `?start=` 的接线（`http_api.py`/`execution.py`/`router.py`）属**他叶写面**（面-B），laneB 已把语义钉在读模型层（`readmodel/query.py`），端到端待接线叶；此为面-B 内部未闭合，不经面-E。

---

## 五、边界与不确定点（诚实登记）

1. **只承接登记、不写核心**：本盘点仅产出本文件；**未写/未改任何核心产品、`public/`、`.eureka/specs/**`、在飞 `test_reports/f702/residual/**`**；未跑 pytest/vitest/探针/采样；未连端口；未 spawn/停进程。
2. **3-03 写面归属待澄清（唯一明确不确定项）**：face 权威标 3-03 写面 = **module12**，判据取 `8态/G-7/GC/R4 + 通道 B`（源自 f37-anchor-discovery 残余）；而 f37-homura-s-gun（模块13）/ f37-anchor-discovery（模块14）均非 module12。**module12 与具体 f37 子支线的挂接关系在 spec 未明示 → 写面归属待人类/面-E owner 澄清**；执行前须确认，否则可能误写面。
3. **F35 双登记张力**：F702/face = `accepted residual 闭合`（原值保留）；`current-note B4` = `未全局闭合`（`root_pacing` 生产者缺位）。本盘点**并存登记、不择一压平**——accepted residual 是「人类接受残余、原值保留」而非「技术全绿」。
4. **3-06 / 3-09 的「部分可独立」**：静态面可静态判、不需 live；但 CP6 live 门 / 迁移通道 B 属 live，故**整点判为不可独立**（不把静态残余达标误报为整点闭合）。
5. **F39 阶段化**：3-08 按 M3 计 1 锚点但工作量为实质大工程（T1–T13 展开子点）；**面-E 只承接证据/残差登记，核侧写面归面-B（post-core 串行）**——登记不代表面-E 承担核心实现。
6. **状态时效**：上述三值取自各支线四锚 + `current-note`（截至 2026-11-26）。若支线在飞状态变化（如 F24-β 启动、F37 人类签收、F39 post-core 起、F29 迁移收口），以原文为准并更新本表。

---

## 六、登记闭合自检（本叶）

- [x] 6 支线（3-01/03/05/06/08/09）逐项登记：三值 / owner·写面 / 闭合判据 / 证据落点 / 可独立性 / 错峰。
- [x] F35 accepted residual 原值保留（V4 冻结 + `root_pacing` 生产者缺位保留残差；不宣称技术全绿）。
- [x] F38/Rb+ 显式标注「非本包（不纳入、不阻塞 V1）」。
- [x] 3-03 RB ≤2 与面-D D6/D7/D8 跨面错峰要求明确。
- [x] 明确「只承接登记、不写核心」；未碰在飞 residual（laneA/laneB 只读）。
- [x] 归属未明项显式登记（3-03 写面 module12 对应关系待澄清）。

> **回退点**：本叶仅新建 `test_reports/f702/f/_recon/residual_inventory.md`；回退 = 删除本文件。无其他写面副作用。
