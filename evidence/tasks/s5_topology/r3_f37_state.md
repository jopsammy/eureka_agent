# R3 · F37（Homura-s-gun System）只读状态盘点与 S5 拓扑影响分析

> **性质**：只读侦察叶产出。**未修改任何项目文件**（唯一写入 = 本文件）；**未启动/停止 dev / 核 / 桥**；**未执行任何 live 测试**；未触碰 `.anchors/**`、`public/**`、共享面。
> **事实截止**：2026-11-01（依据 `current-note.md` 2026-10-30 / 10-31 / 11-01 段 + f37 四锚 + `test_reports/f37/hsg/**` 证据）。
> **判据纪律**：三值（已闭合 / 未闭合 / 当前不可判定）；无证据项一律标「当前不可判定」，不用「看起来完成了」推定；每条结论附路径。
> **本文件不宣称任何支线 / F37 / S5 闭合。**

---

## 〇、三段交接

### (1) 工程过程

1. 读 f37 四锚（`spec.md` 577 行 / `topology.md` 229 行 / `tasks.md` 611 行 / `checklist.md` 199 行）。
2. 读三份变更档：系统诊断与架构（38,668 B）、legacy86 新标准迁移与样张（4,753 B）、HSGUI 产品化（文件实际名 `20261031_模块13_HSGUI产品化.md`）。
3. 读 `current-note.md` 头部 F37 三块（11-01 / 10-30 设计收敛 / 10-30 升级）。
4. 读 `test_reports/f37/hsg/**` 关键证据：h14/a（inventory 48 条 + REPORT + ledger）、h01 draft/fixtures、h13c 快照生产者、new_standard（86 文档 + snapshot_v2）、ui-redesign/samples/frozen_new_standard_v2。
5. 交叉核对 S5 总门（`s5-finalization/spec.md` §三 C1–C12 + `topology.md` §一/§三）、f25/f26/f29/f24 四锚、`public/schema` 实存、模块13 实存规模、Homura/Geass 双落点一致性。
6. 汇总：总表 → H-14 拆解 → 契约依赖 → S5 总门 → 直接回答 → 建议。

### (2) 交接状态

- 本盘点（R3）= **已完成**（本文件边界内）。
- F37 = **未闭合**；H-14 = **未闭合**（a 已完成，b/c/d/e/f 未启动）；CH-HSG-1/2 = **未启动**。
- 下一接续：H-14b 分类 → H-14c 文档 → H-14d 校验 → H-14e 真实实践 UI → H-14f 人类审阅；与契约面（CH-HSG-2）并行不冲突（见 §5.2）。

### (3) 最终结果

- F37 状态总表（§1）；H-14 剩余 5 项可执行拆解（§2）；契约阻塞面与文件级返工判断（§3）；S5 总门关系明确回答（§4）；五个关键问题的逐项直答（§5）；关键路径与「契约先行 / 呈现后置」拆分建议（§6）。

---

## 一、F37 总表

### 1.1 波次与子项

| 项 | 内容 | 三值状态 | 证据 / 判据位置 |
|---|---|---|---|
| 设计对齐 | 四锚设计 | **已闭合** | G-HSG-0 r4 = CAUTION-PASS（P0=0）；人类门 H1 已批准（2026-10-30）· `tasks.md:53,75` |
| **W1** | H-00 拓扑登记 / H-01 schema / H-04 scope / H-05 legacy | **已闭合**（CAUTION-PASS，P0=0/P1=0） | `tasks.md:54,340-346` |
| **W2** | P2 清障 + H-02 `anchor_validate` + H-06 提取 L0–L3 | **已闭合**（CAUTION-PASS，P0=0/P1=0） | `tasks.md:55,399-401` |
| **W3** | H-03a Homura 11 条 / H-03b 三族工具恢复 / H-07a/b core | **已闭合**（CAUTION-PASS，P0=0/P1=0） | `tasks.md:56-57,458-463` |
| **W4** | H-08 星座折叠 / H-09 signal_api+views | **已闭合**（CAUTION-PASS，r4 P0=0/P1=0） | `tasks.md:58,505-509` |
| **W5** | H-10 UI / H-11 双通道 / H-12 收口 dry-run | **机器闭环；未最终闭合** | G-HSG-W5 r2 CAUTION-PASS（P0=0/P1=0）；G-HSG-2 T3 = 接受（警示放行，P0=0/P1=0/P2=7）· `tasks.md:524,540-543` |
| **W6 / H-13** | UI 产品化（`@eureka/hsg-ui` + cherry 薄挂点 + 真实快照） | **未闭合**（P0 产品 dev 验证通过，archive 86 可见；待人类观感/签收） | `tasks.md:556-561`；`.trae/documents/20261031_模块13_HSGUI产品化.md:53-55` |
| **W7（H-14a）** | 真实 `.trae` 48 task 只读盘点 | **已闭合（task 级）** | `test_reports/f37/hsg/h14/a/REPORT.md:24`；48/48、0 失效引文 |
| **W7（H-14b）** | task 分类与可映射性 | **未启动** | `tasks.md:66`（待回填） |
| **W8（H-14c/d/e/f + G-HSG-H14）** | 文档生成 / 独立校验 / 真实实践 UI / 人类审阅 / GN-004 | **未启动** | `tasks.md:67-71` |
| **CH-HSG-1** | `checkpoint_ref` 空值 / `per_*` 写侧收紧 | **未启动**（前置已裁① = 保持合法空值、只读归因；写侧收紧仍须 s0601+人类） | `spec.md:499`；`tasks.md:51,183-189` |
| **CH-HSG-2** | `anchor/v1` + signal + adapter schema 落 public | **未启动**（待人类批准 public 落位 + s0601 + Geass） | `tasks.md:52,191-197`；`test_reports/f37/hsg/ch1`、`ch2` 目录**均不存在** |
| 公共裁 D（`evidenceCoverage` 红线） | 先 warn 后 block | 已裁；阈值为实现期项 | `spec.md:500,515` |

### 1.2 public schema 状态（关键负事实）

| 检查 | 实测 | 判定 |
|---|---|---|
| `public/schema/**` 文件数 | **24** | — |
| 其中 anchor / signal / inconsistency / adapter 契约 | **0 个**（唯一命中 `subagent/subagent_signal.schema.json`，与 F37 无关） | **未落位**（CH-HSG-2 = 0%） |
| `modules/模块13/validators/anchor_validate.py` 的默认 schema | `test_reports/f37/hsg/h01/draft/anchor.schema.json` | **生产校验器依赖证据域草案**（非 public），CH-HSG-2 前不具备契约效力 |
| 86 legacy 文档 H-01/H-02 | 86/86、0 violations（各 2 批） | 证据具备（格式半侧已验证） |

> 路径：`public/schema/**`（24 文件枚举）；`modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py`（`DEFAULT_SCHEMA = .../test_reports/f37/hsg/h01/draft/anchor.schema.json`）；`current-note.md:9`。

### 1.3 UI / legacy 状态

| 项 | 状态 | 证据 |
|---|---|---|
| UI 风格 | **已批准并冻结**（风格/交互基准，只读） | `test_reports/f37/hsg/ui-redesign/samples/frozen_new_standard_v2/FROZEN.md:3,21`（明确「冻结的是视觉/交互风格，不是 F37 闭合」）；140/140、红先证 4/4 |
| 产品 UI 与冻结风格的关系 | **未对齐**（冻结件是静态 HTML 样张；产品库 `@eureka/hsg-ui` 仍是 H-13 旧风格） | `modules/模块13.../ui/react/src/**`；见 §3.4 G-1 |
| legacy 86 文档化 | **已完成**（86 独立文档，每文档 1 block/1 claim，body_hash 互异） | `test_reports/f37/hsg/new_standard/documents/*.md` = 86；`.trae/documents/archive/anchors/legacy/*.md` = 86 + `index.md` |
| legacy 物理封存 / U1 `anchor.archived` tombstone / `seal --apply` | **未执行** | `spec.md:23`；`.trae/documents/20261031_模块13_legacy86新标准迁移与样张.md:64,68` |
| `.anchors` 归档 | **未执行**（只读方案就绪） | h05 封存脚本存在但未执行（`tasks.md:293`） |
| W6 人类观感 / 签收 | **未发生** | `checklist.md:41`（C-HSG-10 未闭合） |

### 1.4 判据面（C-HSG）摘要

| 判据 | 现状 | 三值 |
|---|---|---|
| C-HSG-1 四锚+GN-004+人类 | G-HSG-0 r4 + H1 已批；H2 最终签收未发生 | 部分 / **未闭合** |
| C-HSG-2 schema（草案） | 4 正 / 22 反，W1 闭合；public 落位未执行 | 草案**已闭合**，public **未落位** |
| C-HSG-3/4/5/7/8/9/13/14/15/18/19 | 证据具备，W2/W3/W4 已闭合 | **证据具备、待最终签收** |
| C-HSG-6 legacy 分类守恒 | 62/12/12=86；**人类复核未发生** | **未闭合** |
| C-HSG-10 UI | W6 叶级 + P0 dev；产品观感未验收 | **未闭合** |
| C-HSG-11 双通道 | A 67/67+2 / B 22/22；T3 待签收 | 机器闭环、**未签收** |
| C-HSG-12 迁移/回滚 | dry-run 可恢复；真实窗口未执行 | **未闭合** |
| C-HSG-16 push 四边界 live | 库级具备；live 未执行 | **未闭合** |
| C-HSG-17 迁移归因 | 940=205/394/1/340；1,032=995+37；6,498=6,486+12；写侧 CH 未批 | **不得宣称治愈** |
| C-HSG-20 风格冻结 + 86 文档直达 | 已批准冻结；86/86 | 证据具备、**F37 终态未闭合** |
| C-HSG-21 H-14 映射 | H-14a 48/48；可映射 43 / 不可映射 5 | **未闭合**（b–f 未启动） |

---

## 二、H-14 剩余工作量拆解（b/c/d/e/f）

> 单位纪律：48 个 task（`.trae/specs/<slug>/`），**不是** 1,619 个 documents；documents 只作证据引用（`spec.md:536-539`）。
> 全局前置实测：四锚完整 **16/48**；缺 topology **32**、checklist **6**、tasks **5**、spec **4**（4 个空目录）；`status_raw=unknown` **0**；`authority_raw=none` **5**；可映射 **43**（closure 30 / evidence 13）；不可映射 **5**（4 空目录 + f24-beta）。证据：`test_reports/f37/hsg/h14/a/inventory.json`（137,116 B，48 条）、`a/REPORT.md:30-32,99-142`、`a/ledger.md`。

### 2.1 逐项拆解

| 子项 | 输入（实测路径） | 输出（写面） | 闭合判据 | 依赖 | 规模（文件 / 条目 / 测试） | 可并行点 |
|---|---|---|---|---|---|---|
| **H-14b** | `h14/a/inventory.json`（48 条）、`INVENTORY.md`、`g1..g4`（4×30–35 KB）、`REPORT.md §五/§六` | `h14/b/classification.json` + 不可映射清单 + 判定理由 | 48/48 有分类；每条 `status/authority` 只来自原文（0 推断）；载明 32 个缺 topology、6 缺 checklist、5 缺 tasks、4 空目录的处置 | H-14a（已完成） | 2 叶；**48 条目**；新增 1–2 文件；**0 产品文件**；无测试（属盘点结论） | 2 叶并行（分类 / 不可判定复核） |
| **H-14c** | H-14b 分类；H-01 draft schema（`h01/draft/anchor.schema.json`）；参考模板 = 86 legacy 文档（`new_standard/documents/*.md`，已证 1 block/1 claim 可行） | `h14/c/documents/<task>.md`（**先 staging，不写 `.trae`**）；逐文档 `body_hash`；逐条 evidence/authority 依据 | 每文档 1 block / 1 claim；`check_h01`/`check_h02` **0 violations**；**0 条无依据 closure**；**0 条伪 human/GN-004** | H-14b | **44 份文档**（30 closure + 13 evidence + 1 deferred=f24-beta）；4 叶 × ~11；≥2 校验批（86 legacy 先例 = 2 批） | 4 叶并行，按写面（每组独立子目录）互斥 |
| **H-14d** | 44 份 H-14c 文档；`h01/tools/check_h01.py`；`validators/anchor_validate.py`（H-02） | `h14/d/validation/**`（分批报告）、证据引用可解析审计、authority 伪造成分审计 | 0 violations（分批）；**0 未解析 evidence ref**；0 伪 authority；GN-004 抽样结论 | H-14c | 2 叶；≥2 批；**44 份 × 8 规则**；GN-004 抽样（建议 ≥6 份，覆盖 closure/evidence/deferred） | 2 叶并行 + GN-004 独立 |
| **H-14e** | H-14d 通过后的 44 份文档；**冻结风格样张**（`frozen_new_standard_v2`）；现有快照生产者 `ui/live_snapshot.py`（v1，硬钉 86 legacy） | `h14/e/snapshot*.json` + 真实实践 UI sample + verify 报告 + 红先证/自检 | UI 快照**只消费 H-14 语料**；**legacy 86 不冒充**真实实践；DOM 断言命中数 >0；红先证两跑；器械自检成立 | H-14d | 1 builder + 1 verifier；**新生产者 1**（现 v1 生产者不可复用，见 §3.4 G-2）+ 快照 2 + sample 1 + verify 脚本 2；若采用 v2 契约：`ui/react` 侧 **6–8 文件**（`snapshot.ts`/`types.ts`/`fixtures.ts`/测试/`HsgOverlay.tsx`） | builder/verifier 串行（verifier 依赖 builder 产物） |
| **H-14f** | H-14e 样张 + 快照 + 冻结风格 | 人类审阅记录（`h14/f/**`）+ 继续/修正裁决 | 人类能从**一个真实 task 锚点**打开四锚/证据并说出「为什么可信/不可信」 | H-14e | **0 代码**；1 份人类记录；1 个决策 | 人类门，不可并行替代 |
| G-HSG-H14 | 上述全部 | 审查报告 | 无 BLOCK；语料未伪造;UI 未以 legacy 冒充 | H-14e | 1 次独立审查（+ 复审） | 独立于 builder |

### 2.2 三个必须先裁/先定的阻断点（H-14 内部）

| # | 阻断点 | 事实 | 处置归属 |
|---|---|---|---|
| **B-1** | `.trae/specs` 内 fenced `anchor` 块 = **0**（盘点实测） | 44 份文档为「新增文档」，不是「改既有锚点」；写面限定 `h14/c/**` 可避免触碰 `.trae` | H-14c 直接遵守，不需裁决 |
| **B-2** | H-14a B-6：4 个**空目录**是否计入 48/48「已映射」 | 现状按「目录存在即覆盖、内容不可映射」处理；未裁 | **人类裁决点**（否则 H-14b 对 4 条只能标「当前不可判定」） |
| **B-3** | spec §15.3 要求「每个 task 锚点**必须带四锚 refs**」，但 **32 个 task 缺 topology** | 规格与事实冲突：要么写「缺失声明」，要么只映射 16 个完整 task | **H-14b 必须显式裁决并留痕**（建议：仍生成 claim，但 `anchors_missing` 显式列出，不伪造存在性） |

> 另需 H-14b 处置的三处既有矛盾（H-14a 已登记，未消解）：f8 同目录三处状态不一致（`spec §十` 有条件闭合 / frontmatter 待活测 / checklist 规划中）；f23 多轮重开；7 个冷藏桩（f16–f22 现行目录为冷藏桩，权威在 `.trae/documents/archive/anchors/branches/<slug>/`）。路径：`h14/a/REPORT.md:196-201`。

### 2.3 依赖与并行结论（拓扑面）

```text
H-14a(完成) → H-14b → H-14c(4叶) → H-14d(2叶+GN-004) → H-14e(builder→verifier) → H-14f(人类)
                                   └─ 可与「契约面 CH-HSG-2」完全并行（无共享写面）
```

- **H-14 与 CH-HSG-2 无写面交集**：H-14 写 `test_reports/f37/hsg/h14/**`；CH-HSG-2 写 `public/schema/**`（经 Geass）。可并行。
- **H-14 与 W6 产品 UI 无写面交集**（H-14e 写 h14/e 与可能的 `ui/react` 契约层；见 G-2 风险）。
- **不可并行**：H-14c 同文档双写；H-14e builder/verifier 同窗口；H-14f 替代 H-14e。

---

## 三、契约依赖分析

### 3.1 `anchor/v1`（CH-HSG-2）到底阻塞谁

| 对象 | 是否被阻塞 | 判据 |
|---|---|---|
| **f37 自身（W1–W6）** | **不阻塞**（已闭合/机器闭环） | 全部基于 `test_reports/.../h01/draft` 草案（`anchor_validate.py` 的 `DEFAULT_SCHEMA` 即指向该草案） |
| **H-14b/c/d** | **不阻塞** | 复用同一草案 + `check_h01/check_h02`；86 legacy 文档已 0 violations 证明可行 |
| **f25（规划四锚）** | **不阻塞开工**；仅「格式复用面」受限 | f25 四锚中**零处**引用 `anchor/v1` / `f37`（grep 0 命中）；其 K2 模板为 `.eureka/specs/_template/{spec,topology,tasks,checklist,note}.md`，只要求「四锚 + note」结构，不含声明块 |
| **f26（模式/启闭）** | **不阻塞** | grep 0 命中；其契约写面是 `public/interface_stub/U7*` + `config_template/governance_mode_preset`（s0601 MINOR），与 anchor schema 无交集 |
| **f29（`.eureka` init/迁移）** | **不阻塞开工**；仅「迁移产物格式面」受限 | grep 0 命中；f29 迁移目标按 f23 `anchor_landing_map.md` 为 `.eureka/.anchors/{specs,documents,state,craft}`；若未来要求「每份 spec/document 带 anchor 块」，则迁移即产出格式 |
| **f24 / f24-β（全局基线）** | **间接阻塞（基线面）** | f24 `ledger/semantic_map.md:171` CS-09 判据 = 「`.anchors` JSON 三段交接 **16 字段全过**」；CS-04 = `.anchors` 受保护路径 MD5 不变。F37 计划把 `.anchors` 降为 legacy 归档、声明改文档级块 ⇒ **基线语义会变** |

**结论**：`anchor/v1` 的缺位**不阻塞任何支线开工**；它阻塞的是「**对外宣称存在公共锚点契约**」这一主张，以及「**跨模块按 schema 消费锚点**」这一未来能力。当前消费方仅 module13 自身 + H-14 语料（均用草案）。

### 3.2 `checkpoint_ref` / `per_*`（CH-HSG-1）阻塞谁

| 对象 | 是否被阻塞 | 判据 |
|---|---|---|
| f25 / f26 / f28 / f29 | **不阻塞** | 均为产品侧行为/配置，不消费 U1 账本主键 |
| H-14（b–f） | **不阻塞** | H-14 的证据引用是**文件路径**（四锚/note/documents），不 join 账本 `checkpoint_ref` |
| 任何「迁移已治愈」声明 | **阻塞** | `spec.md:420,499`：940/995 仅只读归因；C-HSG-17 明令「写侧 CH 未批不得宣称治愈」 |
| f24 基线再冻结（C2b） | **阻塞（若收紧先行）** | CS-04/CS-09 的行含 `per_*`/`.anchors` 语义；`ref_kind` 落地属 schema 变更 |
| 前身 `f37-b7-reconcile-overhaul`（B7） | **阻塞** | B7 的 `legacy_open` 取数源 = `anchor.id ∩ ledger.checkpoint_ref`；主键语义不裁，B7 无法给「说对了」 |

### 3.3 若 CH-HSG-2 不先落 public，f25/f29 现在开工的返工面（文件级）

| 触发条件 | 返工文件/对象 | 今日返工量 | 开工后会扩大的量 |
|---|---|---|---|
| 仅「开工」不写 anchor 块 | — | **0 文件**（`.trae` 内 fenced `anchor` 块实测 = 0） | 仍 0 |
| f25 把声明块写进模板 | `.eureka/specs/_template/{spec,topology,tasks,checklist,note}.md`（**5**）+ `.eureka/skills/kongming-spec-forge/SKILL.md` + `references/{规划方法论,锚点规范,T1自检地图,四锚装配件}.md`（**4**） | **9 文件** | + 规划体系此后产出的**每一份** spec（字段集若变即需重写块 + 重算 `body_hash`） |
| f29 迁移时按「文档带块」口径 | `.trae/specs/**`（295 md）/ `.trae/documents/**`（1,619 md）中**实际带块的文档**（今日 0） | **0 文件** | 与已带块文档数成正比；另需重算每份 `body_hash`（剔除块后正文） |
| legacy 归档件 | `.trae/documents/archive/anchors/legacy/*.md`（86）+ `legacy-86.anchor.md` | 若 schema 变更：**86 份 body_hash + 86 claim 字段** | — |

> **结论（可执行）**：**「CH-HSG-2 未落 public」本身不构成 f25/f29 的开工阻塞**，因为今日锚点块零存量；真正风险是「在草案上先写块」。可执行纪律 = **f25/f29 在 CH-HSG-2 落地前不向 `.trae`/`.eureka` 写入 `anchor` 块，只写结构（四锚+note）**——则返工面锁定在 0–9 文件。

### 3.4 三个已实证的契约/载体缺口（不在四锚登记内，建议登记）

| # | 缺口 | 实证 | 影响 |
|---|---|---|---|
| **G-1** | **冻结风格未进产品 UI**：冻结件是静态 HTML 样张，`@eureka/hsg-ui` 仍是 H-13 旧样式 | `frozen_new_standard_v2/index.html`（69,182 B）vs `modules/模块13.../ui/react/src/**`（38 文件）；H-14a–f 任务表**无「风格移植」项** | 冻结只约束样张，不约束产品；「人类已批准的风格」与「用户实际看到的界面」之间存在未登记落差 |
| **G-2** | **快照契约 v1/v2 未裁**：产品 UI 硬校验 `hsg-ui-snapshot/v1`（不符即抛错）；真实实践样张用 `hsg-new-standard-snapshot/v2` | `ui/react/src/snapshot.ts`（`if (value.schema !== 'hsg-ui-snapshot/v1') throw`）；`ui/live_snapshot.py`（`SCHEMA="hsg-ui-snapshot/v1"`，硬钉 `EXPECTED_JSON_ANCHORS=86`，且「出现 active anchor/v1 即拒绝」）；`new_standard/snapshot_v2.json`（`hsg-new-standard-snapshot/v2`） | H-14e 必须先裁 v1 兼容投影 or v2 升版；v2 将改 `ui/react` 6–8 文件 + GL-0 的 `h13/CONTRACT.md` |
| **G-3** | **f23 双落点已漂移**（F37 W3 单边改 modules 副本） | `.eureka/agents/Homura/prompt.md` 5,046 B / **无** `anchor_validate`、`asserted_at`、`body_hash`、11 条规则；`modules/模块2.../Homura_prompt.md` 7,195 B / **有**。同形：`.eureka/agents/Geass/prompt.md` 2,334 B 无「完整工具/s0601」；`modules/模块3.../Geass_prompt.md` 2,506 B 有 | f23 闭合证据含「三族 prompt 双落点」；C3「无未归因分歧」需登记该漂移（**归因**：H-03a/H-03b 只改 modules 侧） |

### 3.5 F37 的 anchor 体系是否应视为 S5 新「基座契约」（类比 f23）？

**判断：否——当前不应登记为 S5 基座契约；应登记为「候选标准 + 局部契约」。**

| 对照维度 | f23（确为基座契约） | F37 anchor 体系 |
|---|---|---|
| 消费方 | 全员（rules/skills/三族 prompt 被每条支线与每个 agent 消费） | 仅 module13 自身 + H-14 语料；**0 个外部消费者**（f25/f26/f29 全文 grep 0 命中） |
| 契约载体 | `.opencode/rules` + `.opencode/skills` + `.eureka/`（已在 S5 输入契约 §四-3 列明） | **public 内 0 文件**（CH-HSG-2 未启动）；校验器默认 schema 指向 `test_reports/` 草案 |
| S5 规则面 | 已在 s5 spec 输入契约列明 | s5 spec/tasks/checklist **零登记**（仅 spec §十 T1 残留 SOFT 提及「F37 写面」） |
| 缺位后果 | 全链断裂 | **无支线断裂**；仅「锚点可被跨模块消费」这一未来能力缺位 |

→ 若强行按 f23 类比登记，会把「一个未落 public、无外部消费者、命名已冻结但字段集仅草案」的东西作为全员前提 ⇒ 违反 demand-first（无消费者先扩共享面）；且会**追溯要求 48 个既有 task 重写锚点**（今日 0 存量）。

**建议口径**：登记为「**S5 可选标准**」——凡新增 task 锚点可携带 `anchor/v1` 块（契约定案后），但 S5 的 C1 不要求存量 48 task 回溯补块。

---

## 四、S5 总门关系（明确回答）

### 4.1 F37 是否出现在 C1–C12 / 9 支线中？

**没有。明确回答：F37 完全不在 C1–C12 与 9 支线（f23~f31）内。**

| 判据 | 内容 | 是否点名 F37 |
|---|---|---|
| C1 | 9 支线各达闭合判据 | **否**（9 支 = f23 f24 f25 f26 f27 f28 f29 f30 f31 · `s5-finalization/spec.md:111`） |
| C2 / C2b | f24 全局双通道复跑 / F24-β 分发前再冻结 | 否（泛指全支线） |
| C3 | AC 全谱融汇（f23）无未归因分歧 | 否（但见 G-3 漂移） |
| C4 / C5 | f25 规划体系 / f26 档位启闭 | 否 |
| C6 | 品牌（f30） | 否 |
| C7 | 人类活测：各支线 checklist + 根目录总索引 + 终审坐签 | 否（按「各支线」泛化，F37 不在支线集） |
| C8 | GN-004 T3（交付前，无 `[SOFT_BLOCK]`）+ 人类批准 | 否（S5 T3 ≠ F37 T3） |
| C9 / C10 / C11 / C12 | f27 / f28 / f29 / f31 | 否 |

补充事实：`s5-finalization` 全四锚中 F37 仅 2 处被提及，均为**审查残留**而非判据——`spec.md:144`（T1 二审残留 SOFT 之一「F37 写面」）、`topology.md:86,88`（f23 内部「锚点相关内容并入 Homura prompt」的人类例）。**无任何 C 判据绑定 F37。**

### 4.2 不纳入的后果

| 判据 | 不纳入的后果 | 严重度 |
|---|---|---|
| C1 | S5 可在 F37 仍开放时闭合；**但发布版会带一个未闭合、用户可见的锚点 UI**（HsgEntry 已常驻 `AgentNavbar`，`H-13b`） | 中（发布面诚实性） |
| C2 / C2b | f24 基线含 CS-04/CS-09 的 `.anchors` 语义；若 F37 后续改锚点写路径后再冻结，**基线需重做**；反之先冻结则 F37 改动会使基线失效 | **高（顺序陷阱）** |
| C7 | F37 的 21 条 C-HSG 与未执行 live 项**不进活测总索引** ⇒ 人类终审看不到该面；与其「冻结风格已获批准」的可见度不匹配 | 中高 |
| C8 | T3 审查将看到：一个未登记支线已实写 cherry 构建 alias（`electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts`，与 f27 共享）⇒ 未上报写面冲突，**SOFT_BLOCK 风险** | 中高 |
| C3 | f23 交付物（Homura/Geass prompt）已被 W3 单边改动、双落点漂移 ⇒ 「无未归因分歧」需补登记，否则 C3 证据面不实 | 中 |

### 4.3 纳入的后果（供人类裁决，不作主张）

- C1 由 9 支变 10 支 ⇒ F37 必须在「档 C 全量」下走完 C-HSG-1~21：即 **H-14 + CH-HSG-1/2 + C-HSG-16 live + 人类签收**全部成为发布门。
- 与 4.2 对照：纳入提升诚实性、消除顺序陷阱；代价是把「未落 public、无外部消费者」的锚点体系升为发布门 ⇒ 与 §3.5 判断冲突。
- **折中（建议呈裁）**：不纳入 C1，但把 F37 的三项**并入既有判据**——①C7 活测总索引增补 F37 行（零契约成本）；②C2b 冻结前显式登记「F37 锚点写路径未变 / 或已变」；③C8 审查前提交 F37 写面对照表（含 cherry 构建 alias 与 f27 的共存证据）。

---

## 五、关键问题直接回答

### 5.1 F37 不闭合是否阻塞 f25/f26/f28/f29/f24-β？

| 支线 | 判定 | 依据 |
|---|---|---|
| **f25 规划体系** | **不阻塞**（可开工） | f25 四锚零引用 anchor/v1（grep 0）；K2 模板只要求四锚+note；风险仅为「提前写块」的 9 文件返工（§3.3） |
| **f26 模式/启闭** | **不阻塞** | 零引用；唯一交集 = Geass+人类**单条串行契约通道**排期（f26 需 s0601 MINOR 扩三档） |
| **f28 能力融汇** | **不阻塞** | 零引用；共享面为核 `opencode/` 与 cherry 渲染，与 F37 无交集 |
| **f29 运行时配置** | **仅契约面受限**（可开工） | `.eureka` init/迁移格式面（§3.3）；另 `E8 全局锚点自动热加载` 与 `.anchors` 语义有交集，需在 CH-HSG-1 裁后定稿 |
| **f24-β（分发前再冻结）** | **阻塞（基线面）** | CS-09 判据钉 `.anchors` 16 字段三段交接；F37 的 `.anchors` 降级/文档级声明迁移若未定案即冻结，基线立即失效；须先取得「F37 不改 `.anchors` 写路径」的显式声明或等待其迁移定案 |

### 5.2 F37 能否在 H-14e/f 之前先「契约面闭合」？最小契约闭合集是什么？

**能。** 依据：H-14 与契约面无写面交集（§2.3），且 H-14a–d 复用同一草案；`spec.md §15.5` 的验收与 `topology.md §13.3`「H-14f 未过不得宣称 **H-14** 闭合」约束的是 **H-14**，未把 H-14 作为 C-HSG-2/3/4/5 的前置。

**最小契约闭合集（建议命名 MC，仅建议，不宣称已闭合）**：

| # | 内容 | 文件 / 判据 | 现状 |
|---|---|---|---|
| MC-1 | H-01 草案升为 **v1.0.0 契约候选**（字段集冻结，含 `asserted_at` 14 必填、notary 派生字段拒收、L-04/L-08 归档豁免谓词） | `h01/draft/anchor.schema.json` + `fixtures_manifest.json`（4 正 / 22 反） | 已具备 |
| MC-2 | **CH-HSG-2**：`public/schema/{anchor,anchor_evidence,anchor_scope,inconsistency,signal}.schema.json` + `anchor_adapter.interface.json` 落位（s0601 + Geass + 人类；版本号 + CHANGELOG） | 6 文件；`public/schema/CHANGELOG.md` | **未启动（0/6）** |
| MC-3 | H-02 校验器改指 public 契约并复跑：`DEFAULT_SCHEMA` → `public/schema/anchor.schema.json`；4 文件批 / 22 反 / legacy 86 = 0 violations；p95 <100ms | `validators/anchor_validate.py` + `h02/**` | 待 MC-2 |
| MC-4 | 判据签收：C-HSG-2/3/4/5/19 证据束 + GN-004 审查 + 人类签收 | `checklist.md §一` 对应行 + GN 记录 | 证据具备、未签收 |
| MC-5 | **（次波，非最小集）CH-HSG-1**：`ref_kind` / 空 ref 写侧收紧 + 三端适配（U1/U3/U2） | `public/schema/governance_event_log.schema.json` + `modules/模块3/**` | 未启动 |

- **MC 不包含**：H-14（C-HSG-21）、W6 产品观感、C-HSG-10/20、C-HSG-16 live、C-HSG-6 人类 legacy 复核、C-HSG-12 真实迁移/封存。
- **必须同时声明的边界**：MC 是「契约面子闭合」，**不等于 F37 闭合**。因为人类已裁 **档 C 全量**（`spec.md:498`），C-HSG-20/21 属档 C ⇒ F37 总闭合仍须 H-14 + W6 + live + 签收。
- **MC-3 的隐含前提**：一旦 MC-2 落位，`public/` 受 §三 保护，任何字段调整须再走 s0601 ⇒ MC-1 的字段集必须在 MC-2 前冻结（当前 22 反 fixture 已把边界钉得较实）。

### 5.3 已冻结 UI 样张（`frozen_new_standard_v2`）与 H-14e/f 的关系

| 维度 | 冻结样张 | H-14e/f |
|---|---|---|
| 性质 | **风格/交互基准**（静态 HTML 样张，只读） | **数据真实性基准**（真实 48 task 语料 → 快照 → 样张 → 人类判断） |
| 数据源 | `new_standard/snapshot_v2.js` + `new_standard/documents/*.md`（**86 legacy**） | 必为 **H-14 真实 task 锚点**（legacy 86 不得冒充，`spec.md:566`） |
| 与 F37 闭合的关系 | `FROZEN.md:21` 明示「冻结的是视觉/交互风格，不是 F37 闭合」 | H-14f 未过 ⇒ H-14 不得宣称闭合 |
| 复用关系 | H-14e 的样张**应沿用冻结风格**（否则人类审阅对象与已批准风格不一致） | H-14e 需换数据源 + 换快照契约（G-2） |
| 关键落差 | 冻结件 ≠ 产品 UI（G-1） | H-14e 只产出样张，**不自动完成产品 UI 风格移植**（未登记项） |

> 一句话：**冻结解决「长什么样」，H-14e/f 解决「拿什么数据看」。二者正交且互补；但「产品界面是否改成冻结风格」是第三件事，当前无任务承载（G-1）。**

---

## 六、结论：剩余关键路径与拆分建议

### 6.1 F37 剩余关键路径（按依赖，不按时间）

```text
[契约面 MC]                                  [真实实践面 H-14]                [呈现/签收面]
H-01 草案冻结(已具备)
   → CH-HSG-2 落 public (Geass+人类)   ┐
   → H-02 改指 public + 复跑            ├─ 与 H-14 全程并行（无写面交集）
   → C-HSG-2/3/4/5/19 签收(MC-4)        ┘
                                          H-14b → H-14c → H-14d
                                                       → H-14e (含 v1/v2 契约裁 + 新生产者)
                                                       → H-14f 人类审阅 → G-HSG-H14
                                                                        ↘
[遗留必修，独立于上面两支]                                                 [F37 总闭合]
legacy 86 物理封存 / U1 anchor.archived / seal --apply (人类窗口)
.anchors 归档（人类授权）
C-HSG-6 人类复核 / C-HSG-12 真实迁移
C-HSG-16 live（SI 私面或授权窗口，≤5min）
C-HSG-10 / W6 产品观感
(次波) CH-HSG-1 ref_kind/空 ref 收紧
G-3 f23 双落点回归（Homura/Geass prompt 对齐）
G-1 冻结风格 → 产品 UI 移植（未登记项，需先立项）
```

### 6.2 建议的「契约先行 / 呈现后置」拆分（只建议，不宣称闭合）

| 批 | 名称 | 内容 | 产出 | 为何可先行 |
|---|---|---|---|---|
| **P1** | 契约面（MC） | MC-1→MC-2→MC-3→MC-4 | `public/schema/` 6 文件 + 校验器改指 + 4 判据签收 | 不依赖 H-14；不与任何支线共享写面；把「生产校验器依赖 `test_reports/` 草案」这一架构异味清除 |
| **P2** | 真实实践语料（H-14b/c/d） | 分类 → 44 文档 → 0 violations | `h14/b|c|d/**` | 与 P1 并行；写面在证据域；可先在草案上完成，避免 P1 的 s0601 排队 |
| **P3** | 呈现面（H-14e/f + G-2） | 先裁快照契约 v1/v2 → 新生产者 → 样张 → 人类审阅 | `h14/e|f/**` | 必须等 P2；v2 决定会波及 `ui/react` 6–8 文件，宜在 P1 契约冻结后一次改 |
| **P4** | 收尾面（独立） | legacy 封存/tombstone/seal、C-HSG-6/12/16/10、G-3 回归、G-1 风格移植（若立项） | h12/ch1/ch2 证据 + 人类记录 | 需人类窗口与 live；与 P1–P3 无写面冲突 |
| **P5** | 总闭合 | F37 T3（含 H-14）+ 人类签收 | 审查记录 | 只能在 P1–P4 完成后 |

**给 S5 主线的三条低成本、零契约成本动作（建议）**：
1. **C7 索引增补 F37 行**（1 处文档增补，不改变 9 支结构）。
2. **C2b 冻结前加一行显式声明**：「F37 锚点写路径本批未变 / 已变（附证据）」，消除 §4.2 的顺序陷阱。
3. **C8 T3 前提交 F37 写面对照表**（含 `electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` 与 f27 的 alias 共存证据），把 r4 已识别的「隐藏高险」显性化。

---

## 七、未验证项 / 当前不可判定

| # | 项 | 原因 | 状态 |
|---|---|---|---|
| 1 | H-14a 盘点结论的运行期真实性（如 C-HSG-16 live、共享面复测） | 只读盘点，未跑 live | **当前不可判定**（h14/a/REPORT.md:202 自陈） |
| 2 | H-14c 是否会触碰 `.trae` | 四锚限定 staging 在 `h14/c/**`；但「归档复制另批」的落点批未定义 | **当前不可判定**（需 GL-0 定义「另批」） |
| 3 | 4 个空目录是否计入 48/48 | H-14a B-6 呈裁未决 | **当前不可判定** |
| 4 | 冻结风格与产品 UI 的差距是否需立项（G-1） | 无任何任务/判据承载 | **未登记项**（非「不可判定」，是「无载体」） |
| 5 | f37 对 `AgentNavbar` / cherry 构建 alias 与 f27 的最终共存 | f27 未闭合（W1-β/R9） | **当前不可判定** |
| 6 | `public/schema` 是否有其他支线正在排队等 Geass | Geass 为单条串行通道（r4 已识别） | **当前不可判定**（本盘未查引擎队列） |

---

## 八、证据索引（本报告引用）

| 类别 | 路径 |
|---|---|
| f37 四锚 | `.trae/specs/f37-homura-s-gun/{spec,topology,tasks,checklist}.md` |
| 变更档 | `.trae/documents/20261030_模块0_Homura-s-gun_系统诊断与架构.md`；`.trae/documents/20261031_模块13_legacy86新标准迁移与样张.md`；`.trae/documents/20261031_模块13_HSGUI产品化.md` |
| 现状源 | `current-note.md`（行 9 / 11 / 13 三块 F37 段） |
| H-14a | `test_reports/f37/hsg/h14/a/{inventory.json,INVENTORY.md,REPORT.md,ledger.md,g1..g4/**}` |
| 声明契约草案 | `test_reports/f37/hsg/h01/draft/anchor.schema.json`；`h01/fixtures/**`（4 正 / 22 反）；`h01/tools/check_h01.py` |
| 校验器 / 提取 / core | `modules/模块13_Homura-s-gun锚点契约/{validators,extractors,adapters,core,views,signal_api}/**`（合计 77 文件，排除 ui 与 dist） |
| 产品 UI / 快照生产者 | `modules/模块13.../ui/react/src/snapshot.ts`（v1 硬校验）；`ui/live_snapshot.py`（`hsg-ui-snapshot/v1`，硬钉 86） |
| 新标准 / 冻结 | `test_reports/f37/hsg/new_standard/{documents/*.md×86,snapshot_v2.json,legacy-86.anchor.md}`；`test_reports/f37/hsg/ui-redesign/samples/frozen_new_standard_v2/{FROZEN.md,MANIFEST.sha256.json}` |
| 治理 prompt 双落点 | `.eureka/agents/{Homura,Geass}/prompt.md` vs `modules/模块2.../Homura_prompt.md`、`modules/模块3.../Geass_prompt.md` |
| S5 总门 | `.trae/specs/s5-finalization/{spec,topology,tasks,checklist}.md` |
| f24 基线行 | `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md:166,171`（CS-04 / CS-09） |
| 同系列前序 | `test_reports/s5_topology/r4_alt_topologies.md` |

---

> **本文件边界重申**：只读侦察；不构成 F37 / H-14 / S5 任何闭合声明；不含人类裁决替代。所有「建议」均待 GL-0 / 上级 / 人类裁决。
