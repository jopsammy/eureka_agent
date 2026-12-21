# f24-golden-baseline · 覆盖矩阵简报（coverage_brief.md）

> **锚位**：覆盖矩阵叶的交接简报（人类 2026-11-07：全部 S5 + F40 全部纳入；f25/f26 疯狂/指挥在飞项记录并每波回查）。
> **性质**：**静态登记与建议**。**不重写 f24 冻结表**（153 条目 / 136 行为类 / 21-61-71 / 28=15+13 均保持原值，只读引用）。
> **不宣称**：基线闭合、任何产品 PASS、任何支线闭合。
> **配套**：`coverage_matrix.md`（逐支线）＋ `f40_inclusion.md`（F40 纳入）＋ `test_reports/f24gb/coverage/**`（静态审计）。

---

## 一、结论摘要

| 项 | 值 |
|---|---:|
| 覆盖矩阵行数 | **22**（含 f24 三形态、f37 前身、URSL、F40 独立行） |
| 纳入基线范围 | **22 / 22** |
| 未纳入支线 | **0** |
| 部分纳入（本体纳入、证据不完整） | **13**（见 §二） |
| 已闭合 / 条件闭合 / 审计闭合 | 4 / 1 / 1 |
| 未闭合（含未实现） | 12 |
| 预留 / 未启动 | 2（f24-β / f35） |
| 规划中·执行中 | 1（f24-golden-baseline） |
| 冻结前身 | 1（f37-b7-reconcile-overhaul） |

> **「部分纳入」不是「未纳入」**：支线本体与判据已进矩阵；不完整的是其 A/B/RT 执行证据或收口裁决。

---

## 二、未纳入 / 部分纳入清单

### 2.1 未纳入支线

**0 条。** 人类裁决「全部 S5 + F40 全部纳入」已执行；无支线被排除。

### 2.2 部分纳入（按缺口类型分组）

| 组 | 支线 | 部分纳入的具体缺口 | 处置入口 |
|---|---|---|---|
| **执行面未满** | **f24-dual-channel-suite** | B 执行面 28/136（15 executed + 13 partial）；108 缺口；65 路径仅 7 有证据；RT 未纳入 | 黄金基线 GB-B2/GB-RT2 补；V-GB-2 逐条 |
| | **f24-golden-baseline** | A1 未闭合（R7/R8/R9、L1-e-1、L1-g）；B1 `mapping_verified=false` + 108 点/58 路径未执行；RT1 98 案 NOT_RUN | GB-A2/B2/RT2 + V-GB-2 |
| | **f28-capability-fusion** | 无一条判据整条闭合；C7 半项不可判定；8770 部署面仍旧码 | f28 Q1–Q7 人类裁 + GB-B2 |
| | **f29-runtime-config** | WP7/WP8/WP9 未开始；CP2/CP3/CP4 未闭 | f29 续推 + GB-B2 |
| | **f34-subagent-hang-guard** | C-f34-3 双通道未全绿；root-auto 真实路径当前不可判定 | f34 + GB-RT2 |
| | **f36-kernel-independence** | W6 集成 / W7 收口未完成；C-f36-1 待人类 | f36 + 协同 |
| | **f37-homura-s-gun** | H-14b–f 未启动；legacy 封存 / `.anchors` 归档未做 | f37 续推 |
| | **f38-cui-panguan-system** | Track A/B 未实现；V1 待裁；external oracle 未接线 → 48/48 UNDECIDABLE | f38 + GB-RT2 |
| | **f39-unified-termination** | W1 未开始；T11 fixture 不可判定；R4/typecheck web 资源 BLOCKED | f39 + GB-B2 |
| | **ursl-undo-semantics** | P2b/P3/P4/P5 未全开工；U1–U12 未闭 | URSL 续推 + GB-RT2 |
| **行为级 live 未闭** | **f25-eureka-planning-system** | C4 实际拉起、H3 通道 B、I1/I2、V4 未闭 | f25 + GB-LIVE |
| | **f26-mode-switch-system** | 疯狂档 Geass 预授权 / 疯狂档提示词 / 行为级 live 未闭 | f26 + §三 回查 |
| | **f27-agent-cluster-tree** | 生产未改；W1-β 未闭合；CP1–CP4 当前不可判定 | W1-β + GB-B2 |
| **未启动** | **f35-ux-soundscape** | B0 普查 / 人类确认 / 实现 / 听感验收全未开始 | f35 启动 |
| | **f24-beta-final-freeze** | 预留未启动（触发：S5 全闭合 + 分发前 + 主线程激活） | W3 收口门 |
| **历史对照** | **f37-b7-reconcile-overhaul** | 冻结前身；B7 未闭；不再新增 W1–W7 | 仅历史对照 |

### 2.3 非支线（空目录 / 同名占位，不计入未纳入）

- `.trae/specs/f23-rules-reconciliation/`（空）
- `.trae/specs/f25-prompt-methodology-unify/`（空）
- `.trae/specs/f26-s-cluster-generalization/`（空）

> 这三项不是可执行支线，**既不计入 22 行，也不属「未纳入」**；已在 `coverage_matrix.md §四` 显式登记。

---

## 三、每波回查表（f25 / f26 疯狂·指挥模式在飞项）

> **回查节拍**：每波开场 + 收口各一次（GB1/GB2/GB3/GB4 或任何基线波次）；**只记录状态变化，不据此改写 f24 冻结表**。无变化写「无变化 + 日期」。

| ID | 在飞项 | 当前状态 | 每波回查动作 | 升级条件 | owner |
|---|---|---|---|---|---|
| **F26-MAD-01** | 疯狂档 Geass 免裁决机制 | **代码已修 / live 未闭合** | 查 `test_reports/f26/**` 新增 live 证据；查 GN-004 复审记录；查 U1 `source=规则引擎` + `【疯狂档预授权】` 前缀 | 连续 2 波无 live 证据 → 登记「当前不可判定」并上报；发现常规/指挥档被误归一化 → 立即阻断 | f26 |
| **F26-MAD-02** | 疯狂档提示词 + G0 角色纪律 | **机器面 GREEN / live 未闭合** | 查 `test_reports/f26/prompt_segments_20261107/**`；查真实 dev 注入（无 question、不暂停） | 行为级与提示词不一致 → 阻断；G0 未显式调用 → 登记缺口 | f26 |
| **F26-CMD-01** | 指挥档行为纪律（WP9 / f26-C9） | **契约/设备面有证据；行为级 live 未闭** | 查 `wp9_command/**` + `wp1_contract/**`；查真实回合「中间不请示、关键节点汇报」 | 指挥档出现中间骚扰式请示 → 登记缺陷；关键节点不汇报 → 登记缺口 | f26 |
| **F25-PLAN-01** | H3 真实回合 MDLT（通道 B） | **当前不可判定** | 查 `test_reports/f25/**` 是否新增真实回合证据；查墙钟合规 | 连续 2 波不可判定 → 按 rules-5 §2.4 上报人类 | f25 |
| **F25-PLAN-02** | C4 规划体系实际拉起 | 未闭合 | 查真实 UI/提示词拉起 → 四锚 → T1 审查链 | 仅静态文档无 live → 不得称 C4 闭合 | f25 |
| **F25-PLAN-03** | K6 runtime 自动命名 / 会话命名 | runtime 已闭；dev/renderer 当前不可判定 | 查 dev 自动命名 + 核/DB/UI 三方一致 | 命名链不一致 → 登记 K2C/C2K 分叉 | f25 |
| **F25-PLAN-04** | V4 产品侧规划体系语义冻结 | **待人类 [V]** | 查人类裁决留痕；查四锚冻结 | 未获 [V] → 不得宣称 f25 定稿 | f25 / 主线程 |

> **回查产物**：建议每波把本表复制为 `test_reports/f24gb/coverage/recheck_<wave>.json`（结构化：id / status_before / status_after / evidence / changed / date），作为波次级证据；**未产也不得省略本表登记**。

---

## 四、建议 M1 补条目清单（不覆写 37 条，仅建议 append）

> 现状：`semantic_map.delta.md` 37 条只覆盖 **f39 8 / URSL 8 / f28 4 / f34 5 / f37 6 / f38 6**；其余已闭合/在飞支线**没有 M1 语义条目**。以下为**建议补充**（append-only，待 GB-M2 / GN-004 复核后落）。

| 建议 ID 前缀 | 来源支线 | 建议条目（示例） | 优先级 | 理由 |
|---|---|---|---|---|
| `S5-F23-` | f23 | AC 全谱融汇判定结果集（rules / skill / 治理 prompt / 退役 / 锁死标注）；双本语义对齐 | 中 | 闭合基座，f24 表侧 EX-2 未收 |
| `S5-F24-` | f24 / f24-golden | 条件闭合口径；153/136/28=15+13；黄金基线三通道与 F40 入口 | 高 | 基线自身语义未入 M1 |
| `S5-F25-` | f25 | 三问钩子 / 四锚产物 / T1 仪器 / 保存进度按钮 / K8 集群协同 | 高 | 产品侧规划体系是一等能力 |
| `S5-F26-` | f26 | madoka 启闭；三档（贤者/指挥/疯狂）；疯狂档预授权；G0 角色纪律 | 高 | EX-6 明示边界外，须显式纳入 |
| `S5-F27-` | f27 | V10.3 集群树；run/turn 存在性投影；终止+零父 user message | 中 | C9 证据主线 |
| `S5-F29-` | f29 | `.eureka` init/迁移；FC6a/FC6b reload；会话命名（EX-5） | 中 | C11 运行时配置 |
| `S5-F30-` | f30 | 品牌身份 / i18n canonical / 视觉 token | 低 | 已闭合，补登记即可 |
| `S5-F31-` | f31 | 落位审计 / 无用功能清点 / C12 | 低 | 已审计闭合 |
| `S5-F32-` | f32 | canonical 规则单一真相源 / 误导短语 lint / sync 测试 | 中 | 一级事故整改成果，防回退 |
| `S5-F33-` | f33 | 上游技能转化与切净 | 低 | 已闭合 |
| `S5-F35-` | f35 | 关键行为音效清单 / 触发链 / 开关 | 低 | 未启动，先登记规划态 |
| `S5-F36-` | f36 | 核独立看护 / lease / 多开不连带 | 中 | 多开纪律机制 |
| `S5-F40-` | f40 | 唯一入口；代码级墙；六值；10+3 证据；审批门；1536 例外 | **高** | 基线组件，必须可追溯 |

> **纪律**：以上是**建议**，不是既成条目；**未落 M1 前不得宣称已覆盖**。落条时须逐条带 `来源证据/消费者/owner/状态/判据/复算命令`，append-only，不覆写 37 条与 f24 153 条。

---

## 五、波次接续与不宣称

| 项 | 内容 |
|---|---|
| **下一波** | GB1 收口 → GB2（GB-LIVE prep/inject → A2 → B2 → RT2）→ GB3（M2/F1/F2）→ GB4（T3 + V-GB-1/2/3 + G2） |
| **前置阻塞** | A1 残余（R7/R8/R9、L1-e-1、L1-g）需人类 V-GB-2 裁决或授权；B1 `mapping_verified=false` 需 R-05/GN-004；共享窗口/资源门 |
| **每波必做** | 更新 §三 回查表；更新本 brief 的「部分纳入」；任何新语义 → §四 建议清单 |
| **不宣称** | 基线闭合；任何支线闭合；任何产品 PASS；F40 全局闭合 |
| **只读边界** | f24 冻结表（153/136/28=15+13）**不重写**；f24 证据只读；f24 主表 SHA-256 变化即 `BLOCKED` |

---

## 六、复算

```powershell
# 只读断言
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 静态审计（正式证据经 F40 适配器）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/coverage/audit_coverage.py `
  --case-id gb-coverage-static `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f24gb/coverage/evidence/<run>

# 行数速查
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/coverage_matrix.md" -Pattern '^\| \d+ \|').Count
```
