# Q1 定稿整合记录（INTEGRATION）

> 整合时间：2026-12-05｜执行：Q1 组长（整合单闭合，未 spawn 下级）｜依据：`GAP_FILL.md` + `highlights_supplement.json`
> 纪律：只读产品；唯一写面 = `test_reports/promo_research/q1_highlights/`。
> 结论：**S01–S07 全部纳入最终目录（7 纳入 / 0 不纳入）**，并入原 24 条 → **最终 31 条**。
> 补充条证据逐条核验：**7 条全部核验通过**；其中 6 条存在需修正的行号/路径（S04/S05/S06/S07），已修正；**0 捏造、0 失效**。

---

## 一、逐条纳入决定与证据核验

| ID | 标题 | tier | 纳入 | 证据核验（修正后） | 决定理由 |
|---|---|---|---|---|---|
| **S01** | 形式化锚点契约（模块13 Homura-s-gun） | L1 | ✅ 纳入 | `core/INTERFACES.md:24`（共享类型 L24-31 + 协议 L33-43）VALID；`validators/README.md:3` VALID；`:68`（L-01~L-08 + 归档豁免 L83-87）VALID；`EVALUATION.md:66` VALID | 最硬核技术辨识度：Merkle 承诺 + 状态向量 + 能力令牌 + 回滚纪元 + 不判语义的机械校验器；原 24 条只到概念/UI，缺正式契约引擎。 |
| **S02** | 治理档位：贤者/指挥/疯狂（U7） | L1 | ✅ 纳入 | `u7_mode_configurator.py:21`（f26-Q1 语义 L21-28）VALID；`:52`（DISPLAY_TO_PRESET L52-56 / TIER L60-65）VALID；`工程目录拓扑.md:114` VALID | 宣发张力强（"权力可委托、治理永不关闭"），有冻结语义 + 代码；原 H02/H06 未覆盖"治理强度可调而不关闭"。 |
| **S03** | 机向人信号协议（U6，EC-6/EC-7） | L1 | ✅ 纳入 | `u6_human_signal_gateway.py:2`（唯一出口 + 四类信号）VALID；`:24`（ask_user 阻塞 / resolve 幂等 L24-33）VALID；`:52`（SignalType 四类 L56-61 / 契约 2.0.0 L67）VALID | 治理把判断交回人类的物理通道；原 H05 是审查者、H12 只提渲染，未把网关作为独立子系统。 |
| **S04** | 本地模型运行时（f44 F44-A） | L2 | ✅ 纳入 | `current-note.md:4` VALID；`:434`（F44-A：Q3_K_M/三后端/eureka-local/降级横幅/degraded）**修正自 419**；`:437`（FC1 PASS 49+18 / CPU 53.14 t/s）**新增** | 离线可运行（无网/无 key）+ 多后端 + 降级可观测/可审计；原 H24 只讲性能数字、H10 讲热加载，未覆盖运行时能力。 |
| **S05** | 状态投影引擎（U2） | L2 | ✅ 纳入 | `u2_state_projection.py:2`（投影器/断面/rebuild_history）**修正自 1**；`u2_checkpoint_detection.py:2`（B2 边界检测）**修正自 1**；`test_u2_b3b5.py:2`（三值闭合 B3 + 三段交接 B5）**替换不存在的 test_u2_closure_validation.py**；`test_u2_write_before_decision.py:2` VALID | "状态连续性"支柱的落地引擎；原 H03/H08/H20 只把状态/读模型/锚点当名词，未把 U2 作为独立对象。 |
| **S06** | 锚点净化方法（anchor-purification） | L4 | ✅ 纳入 | `anchor-purification/SKILL.md:3`（description）**修正自 2**；`current-note.md:498`（C4 三波 / −75.5% / 14 族 53 件）**修正自 488**；`ANCHORSHISTORY.md:27`（锚点折叠台账 / Wave3）**修正自 1066（越界，文件仅 1055 行）** | 让锚点体系长期不腐化的运维方法论；是 H20 能持续成立的方法，原 24 条未覆盖。 |
| **S07** | 人类控制面二次切分（X5 + X4） | L4 | ✅ 纳入 | `X4-kongming-spec-forge/SKILL.md:3`（description）**修正自 2**；`X5-zhongda-control-surface/SKILL.md:3`（description）**修正自 2**；`.eureka/specs/F702-kernel-potential-release/zhongda/`（01-gate-preflight…05-acceptance-release + F702-control-surface.md；含 face-spec/face-topology/face-tasks）VALID | 把规划落成人类可直接指挥的 3–5 个终端；原 H18/H21 是理论/调度哲学，缺"面向人类可操作性"落点。 |

---

## 二、修正明细（旧 → 新）

| 补充条#证据 | 文件 | 旧 | 新 | 原因 |
|---|---|---|---|---|
| S01#0 | `core/INTERFACES.md` | 24（quote 笼统） | 24（quote 精确到共享类型/协议区间） | 行号本对；补强 quote 支撑力 |
| S04#1 | `current-note.md` | 419 | **434** | 419 是 f29 W6 段，非 f44；F44-A 正文在 434 |
| S04#2 | `current-note.md` | — | **437**（新增） | FC1 49+18 / CPU 53.14 t/s 在 437，独立成条 |
| S05#0 | `u2_state_projection.py` | 1 | **2** | 1 是编码行；docstring（模块职责）在 2 |
| S05#1 | `u2_checkpoint_detection.py` | 1 | **2** | 同上 |
| S05#2 | `test_u2_closure_validation.py` | 1 | **`test_u2_b3b5.py`:2** | 原文件不存在；B3 三值闭合 + B5 三段交接测试在 test_u2_b3b5.py |
| S05#3 | `test_u2_write_before_decision.py` | 1 | **2** | 对齐 docstring |
| S06#0 | `anchor-purification/SKILL.md` | 2 | **3** | 2 是 `name:`；description 在 3 |
| S06#1 | `current-note.md` | 488 | **498** | 488 是 B8 残余；锚点净化三波在 498 |
| S06#2 | `ANCHORSHISTORY.md` | 1066 | **27** | 文件仅 1055 行，1066 越界；锚点折叠台账/Wave3 在 27 |
| S07#0 | `X4-kongming-spec-forge/SKILL.md` | 2 | **3** | 2 是 `name:`；description 在 3 |
| S07#1 | `X5-zhongda-control-surface/SKILL.md` | 2 | **3** | 同上 |
| S07#2 | `.eureka/.../zhongda/` | 空目录泛指 | 实际子面 + 文件 | 目录存在，quote 对齐实际结构（01–05 面 + control-surface + face-*） |

> S02/S03 全部证据原样 VALID，未修正。

---

## 三、tier 归属

- **L1 治理层与理论**（9）：原 H01–H06 + **S01、S02、S03**（形式化状态契约 / 治理强度档位 / 机向人信号出口，均属治理层）。
- **L2 自建核与运行时**（7）：原 H07–H11 + **S04、S05**（本地模型运行时 / 状态投影引擎，均为运行时实现）。
- **L3 表现层与交互**（6）：原 H12–H17，无补充。
- **L4 工程方法论与测试体系**（6）：原 H18–H21 + **S06、S07**（锚点运维方法 / 规划到控制面的方法论）。
- **L5 长程实践工艺**（3）：原 H22–H24，无补充。
- **合计 31 条**。

> 补充条统一加 `source=supplement`；原 24 条加 `source=original`。

---

## 四、未纳入项（沿用 GAP_FILL 判断，本轮未改）

| 对象 | 状态 | 不纳入理由 |
|---|---|---|
| 音景资产（模块15） | missing | 设计独特，但人类听感 W9 未签收，证据为资产级非体验级；待签收后再补。 |
| 品牌资产（模块11） | missing | 纯资产、无运行时、无独特理论。 |
| IDE 监视宿主（模块9） | missing | 真实工程但理论独特性低、宣发价值弱，可并入 H14/H19。 |
| U4 契约与校验器 / U5' Subagent 治理域 | partial | 概念已被 H06/H04 覆盖；5p 模块仅 `.gitkeep`（未实现）。 |
| 子代理机制 / F34 时间墙 / demand-first-review / s-series | partial/missing | 已被 H06/H13/H19/H23/H18/H21 覆盖或范围过窄。 |
| 通用外部 skill（code-review / gsap / impeccable 等） | generic | 非 eureka 独有差异化。 |

---

## 五、补充条引入的存疑（并入 REPORT_FINAL §四 QS1–QS6）

- **QS1** 打包/安装版：S04 本地模型为 dev 隔离 live，不等同安装版交付（F44-E defer）。
- **QS2** 模块13：S01 校验器只判机制合法性、不判语义真值（分权设计，非缺陷）。
- **QS3** 档位：S02 三档语义已冻结且有代码，但人类 Cherry UI 级联验收仍未发生。
- **QS4** 信号网关：S03 幂等/阻塞/失败分级有代码与阶段测试，真实 UI 回执端到端人类验收仍属未闭合面。
- **QS5** 锚点净化：S06 三波程序级闭合；"值不值得净化"仍是方法，非自动阈值。
- **QS6** 控制面切分：S07 有 F702 zhongda 实例，但 X4/X5 是方法论 skill，非运行时保证。

---

## 六、自检

- [x] `highlights_final.json` 合法 JSON（`json.load` 通过）；count=31（original 24 + supplement 7）。
- [x] 无重复标题（合并时断言 `len(titles)==len(set(titles))` 通过）。
- [x] 每条至少 1 个有效证据；证据项总数 107（原 84 + 补 23）。
- [x] S01–S07 逐条核验 path:line:quote；修正 6 条（S04/S05/S06/S07 共 10 处证据），0 捏造。
- [x] `REPORT_FINAL.md` 分层图 + 31 条详表 + 逐条证据 + 存疑 + 来源标注齐全。
- [x] 唯一写面 = `test_reports/promo_research/q1_highlights/`；未改产品代码/契约/规则/锚点。
