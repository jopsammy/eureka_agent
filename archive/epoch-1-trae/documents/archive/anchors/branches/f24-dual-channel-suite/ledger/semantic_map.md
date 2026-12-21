# f24 · 全工程语义映射表（semantic_map.md）

> **锚位**：f24 支线 **Route M 主载体**——单一写面，**M-00 → M-01 → M-02 → M-03 → M-04 → M-05 串行 append**（topology E1/E2/E13；不得并发重写）。
> **定位**：奠基工程「**所有语义 / 所有踩过的坑 / 所有人类与 MDLT 动作**」的唯一登记表（`人类S5前备忘笔记.md` 备忘点 2）；表 = 双通道套件的**规格来源**（spec §六）。
> **权威来源**：条目 schema（轴/字段）、覆盖口径、**覆盖边界 = f13 ∪ T17** 均以 `.trae/specs/f24-dual-channel-suite/spec.md` §6.1 为唯一权威；本文件为 **M-00 产出的骨架**（口径 + 结构占位 + 抽样核对），条目内容由 M-01~M-03 填充。
> **生命周期**：滚动 **append-only**（追加批扩充，不覆写既有条目与基线）。
> **状态**：**已定稿（表侧）· V-f24-3 已批准冻结（2026-10-20）；A-07/B-06 已执行：设计面 136/136、执行面 28/136（15 完整 + 13 部分）**——§五 三谱已填充；§七 M-04 覆盖断言已填充（0 issue）；§九 M-05 定稿；套件侧双向覆盖已执行：A-07/B-06（E3/E4；设计面 136/136、执行面 28/136）。

**区段所有权表**（同文件串行 append）

| 区段 | 生产者 | 状态 |
|---|---|---|
| §一 条目 schema 与填充格式 | **M-00** | 已立 |
| §二 覆盖口径与来源三谱 | **M-00** | 已立 |
| §三 覆盖边界声明（f13 ∪ T17） | **M-00** | 已立 |
| §四 边界外抽样反向核对记录 | **M-00** | 已立（6 项，0 翻转） |
| §五 三谱条目池（5.1 语义 / 5.2 坑 / 5.3 动作） | M-01 / M-02 / M-03（**串行**） | 结构占位 |
| §六 超出边界登记（非基线承诺） | M-00 立册；后续按需追加 | 已立（EX-1~EX-6） |
| §七 覆盖断言段（每条目挂四要素） | M-04 | 已填充（2026-10-20；表内 0 issue；V-f24-3 已批准冻结；A-07/B-06 已执行：设计面 136/136、执行面 28/136（15 完整 + 13 部分）） |
| §八 追加批登记（append-only） | 追加批（人类反馈 / 修正 / 局部功能追加） | 未开始 |
| §九 状态与三段交接 | M-05 定稿时收束 | 已定稿（2026-10-20；V-f24-3 已批准冻结 2026-10-20；A-07/B-06 已执行 136/136 设计面 / 28/136 执行面） |

---

## 一、条目 schema 与填充格式（M-00 · 唯一权威 = spec §6.1）

### 1.1 轴

| 轴 | 取值 | 口径 |
|---|---|---|
| `id` | 沿用/映射 f13 能力面 `CS-01..CS-19`（含 CS-19-a/b/c 子项），或 Unit `U0..U7` / `模块8`·`模块9`·`模块10` | 有 CS 面则挂 CS；无对应 CS 的新增 Unit 面由 M-04 归因登记 |
| `类型` | `语义` \| `坑` \| `动作` | 分别对「所有语义 / 所有踩过的坑 / 所有人类和 MDLT 动作」三谱 |
| `通道归属` | `A` \| `B` \| `A+B` | 可受控机械化 → `A`；须真实行为链 → `B`；两者皆需 → `A+B` |

### 1.2 字段表（十字段 · 字段集以 spec §6.1 为准）

| 字段 | 含义 | 取值/证据约束 |
|---|---|---|
| `id` | 语义单元编号 | 见 §1.1 |
| `语义` | 该单元的能力面 / 机制 / 传导 / 渲染 / 逻辑 描述 | 一句话，机读可辨；来源 = S0–S4.5 + f13 |
| `类型` | `语义` \| `坑` \| `动作` | 见 §1.1 |
| `来源证据` | 覆盖矩阵行 / 缺陷台账行（`D-*`/`OB-*`）/ 案卷号（caseN）/ T17 人类动作 | **必须可定位**（文件路径 + 行/案/编号），禁止转述级描述 |
| `通道归属` | `A` \| `B` \| `A+B` | 见 §1.1 |
| `判据` | 可机判断言 | **禁开放描述**；形态 = 等值 / 计数 / DOM 结构 / 波形（操作化细分沿用 f13 §8.1 八类：等值/计数/集合/单调性/结构/指纹/波形差分/账实一致） |
| `复算命令` | 独立可复跑命令 | 命令级或探针脚本级；须能独立执行 |
| `基线值` | 基线快照期望值（数字链 / 结构） | **R-00 快照前**统一填「（R-00 回填）」；R-00 后由 M-04 对照回填 |
| `追加登记` | 后续人类反馈 / 修正 / 局部功能追加的 append-only 位 | 默认 `—`；追加批时填「追加批<批号>/<YYYY-MM-DD>：<简述>」（见 §八） |
| `未归因` | 存疑显式登记位 | 默认 `无`；存疑必填疑义简语——**存疑必登记，不沉默搁置**；M-05 定稿前未归因项须清零 |

### 1.3 填充格式（M-01~M-03 统一采用）

每条目 = 10 列定序表格的一行：

```
| <id> | <语义> | <语义|坑|动作> | <来源证据> | <A|B|A+B> | <判据> | <复算命令> | （R-00 回填） | — | 无 |
```

**填充纪律**：

1. **append-only**：追加为主，不覆写既有条目；改写须保留被改写的旧表述引文。
2. **不许预填假条目/占位行**：三谱条目池在被对应的 M-01/M-02/M-03 填充前保持空表（仅表头）。
3. 每条必带 `来源证据`；无证据不入表。
4. **定稿复算注记（供 M-05 / R-05 复算范围限定）**：checklist §三① 的「`未归因` 双词扫描」以**条目数据行区段（§五）**为口径——本文件 §一 schema 定义处、§六 规程处及本注记必然出现「未归因」字段名，不计入违规。判读以「条目数据行 `未归因` 列值 ∈ {`无`, `含锚说明`, `无锚显式开放项`}」为准；**禁止无标注的沉默搁置**。**锚族（唯一规则）** = `D-*` / `OB-*` / `ledger/NN` / `B8` / `F5` / `F6-γ` / `C4` / `T7.5` / `T*` / `D1` / `registry` / `H*` / `Q*` / `C*` / `GN-004` / `E*`。现状（2026-10-20）：41 行非「无」= **36 行含锚 + 5 行无锚显式开放**（逐 id 见 §九 定稿断言）；含锚 ≠ 已闭合。

---

## 二、覆盖口径与来源三谱

### 2.1 三谱（备忘点 2 原文口径 · spec §6.1）

| 谱 | 定义 | 来源域 |
|---|---|---|
| ① **所有语义** | 机制 / 传导 / 渲染 / 逻辑 | S0–S4.5 已闭合断面 + f13 覆盖矩阵 `CS-01..CS-19` |
| ② **所有踩过的坑** | 缺陷台账 + 波普尔之剑红锚 + 历史坑 | f13 `D-*`/`OB-*` 台账全行 + 红锚用例 + 历史坑（历史坑由 M-02 按来源证据归集） |
| ③ **所有人类和 MDLT 做过的动作** | 人类动作 + 机器活测动作 | **T17 四场人类动作** + MDLT 案卷 **case1~67** + 既有探针动作（复用清单 = R-02 索引） |

### 2.2 归谱规则

- 一条事实只入**主谱**一谱；跨谱关联以 `来源证据` 互相引用，不重复立条目。
- 坑条目若同时是动作观测结果，主谱 = **坑**；动作谱以「指向同一案卷」的引用登记，不重复正文。
- 归谱存疑 → 记入 `未归因`（不沉默）。

### 2.3 来源计数口径（供 M-04 覆盖断言复算）

| 谱 | 计数基准 |
|---|---|
| 语义 | f13 CS 面全数映射（19 面；CS-19 拆 a/b/c 时 21 行口径由 M-04 与 A-07 对齐） |
| 坑 | f13 缺陷台账**实算行数**（`D-*` + `OB-*`）+ 红锚用例数 |
| 动作 | T17 四场（4）+ 案卷 case1~67（67） |

> 计数**以执行期逐条实算为准**；本骨架不预填结论数（防硬编码漂移）。

---

## 三、覆盖边界声明（= f13 ∪ T17）

### 3.1 边界定义

**f13 域**（f13-infra-sweep，已闭合 2026-09-30）= 四类原料并集：

| # | 原料 | 位置（可复算） |
|---|---|---|
| ① | 覆盖矩阵：**189 格**三态 = **21 行**（CS-01..CS-18 + CS-19-a/b/c）× **9 列**（原「19 能力面 × 6 层 × 5 阶梯」为笔误算式，19×6×5=570≠189；口径以 21×9=189 为准） | `.trae/documents/f13-infra-sweep/evidence/B1/02_覆盖矩阵审计表.md` |
| ② | 缺陷台账 `D-*` / `OB-*` | `.trae/documents/f13-infra-sweep/ledger/20_缺陷与修复台账.md` |
| ③ | MDLT 案卷 **case1~67** | `.trae/documents/f13-infra-sweep/note/10_域D1_会话与工具.md` ~ `14_域D5_故障与边缘.md`（§B 案卷）+ `evidence/B3~B7` |
| ④ | 波普尔之剑红锚用例（修复批入库测试资产） | f13 各修复批变更档 + 入库用例 |

**T17 域**（S4.5 整体人类闭合活测）= **四场人类动作**：① 治理链路场 ② 渲染观感场 ③ IDE 实证场 ④ 人机协同场。

- 判据原文：`.trae/specs/converge-s45-unified/spec.md` §四 A；勾选落点 = 同目录 `checklist.md` §三；逐案对照表 = `.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md`。

**覆盖边界 = f13 ∪ T17**。三谱覆盖承诺**仅在该边界内成立**。

### 3.2 边界外声明

- **边界之外**的语义 / 坑 / 动作 **不在基线承诺内**——既不得计入三谱覆盖断言，也不得静默忽略：一律**显式登记**（§六 超出边界登记）。
- f13 显式排除项（E-1 规则移植 / E-2 未实现模块 / E-4 L6 模型质量 / E-5 public 契约修改等）**天然位于边界外**（抽样见 §四）。
- f13 闭合（2026-09-30）**之后**落地的机制（F14 / F20 / W10 等增量），除落入 T17 四场域内者外，均属**边界外**（抽样见 §四 S-4）。
- 边界外项如经人类裁决纳入 → 走**追加批**（§八）转入边界内登记（迁移留痕，不静默）。

### 3.3 边界行复算

```powershell
Select-String -Path ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Pattern "覆盖边界"    # 命中 >=1
Select-String -Path ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Pattern "超出边界"    # 命中 >=1（§六 登记在案）
```

---

## 四、边界外抽样反向核对记录（M-00 定稿动作 · 2026-10-17）

### 4.1 抽样口径

- 候选池 = 四来源类：**f13 显式排除项** / **f13 后新增机制** / **备忘点未落地项** / **S5 规划支线**（未启动）。
- 分层抽取 **6 项**（每类 1~2 项）；逐项执行「确认**确不在 f13∪T17 域内**」的反向核对。
- **翻转规则**：任一项核对后发现**实属边界内** → 必须回填对应条目池（M-01~M-03 计入），并在下表标注翻转；**不得死守「边界外」结论**。

### 4.2 核对表

| # | 抽样项 | 来源类 | 核对动作（可复算） | 核对结论 | 登记去向 |
|---|---|---|---|---|---|
| S-1 | L6 模型行为质量（答案优劣 / 措辞 / 价值判断） | f13 显式排除项 | 读 f13 `spec.md` §1.3 排除表 E-4（归「人类终验」）；f13 覆盖矩阵 19 CS 面无「模型质量」面 | 确不在域内 | §六 EX-1 |
| S-2 | AC 范式规则移植与行为学验证（EC-6/EC-7 语义完备性、GN-004 行为质量、13 条件行为学验证） | f13 显式排除项 | 读 f13 `spec.md` §1.3 E-1 原文（只验证治理机制在基建层面可跑通、可观测、账实一致，不验证行为规则是否已按 AC 范式正确生效）；T17 四场同为基建机制性活测 | 确不在域内 | §六 EX-2 |
| S-3 | 模块5p_Subagent治理域 / 模块7_档位配置器 的功能语义 | f13 显式排除项 | 读 f13 `spec.md` §1.3 E-2；现场核两目录当前仅 `.gitkeep`（2026-10-17 复核） | 确不在域内 | §六 EX-3 |
| S-4 | 桥连接层容量参数化与可观测（backlog≥128、bridgeCounters、独立看护） | f13 后新增机制 | 读 f13 `evidence/T9H/h3_live.md`——明确「backlog 调优 / 写队列化**另立优化档**，非 E17 阻塞项」；容量参数单点定义 `modules/模块0_核适配层/u0_capacity_params.py` 于 W10（2026-10-08）落地，晚于 f13 闭合 | 确不在域内 | §六 EX-4 |
| S-5 | 会话自动命名（主 / 子 / 嵌套会话打通） | 备忘点未落地项（备忘点 20） | 全 f13 语料检索「自动命名/会话命名」零命中；19 CS 面无此面 | 确不在域内 | §六 EX-5 |
| S-6 | 疯狂模式 / 贤者模式开关（模式切换系统） | S5 规划支线（f26，未启动） | f13 语料检索「疯狂模式/贤者模式」零命中；`f26-mode-switch-system` 属未启动支线 | 确不在域内 | §六 EX-6 |

### 4.3 本轮结论

- **6/6 项确认为边界外；0 项翻转**。
- 全部归入 §六 超出边界登记；**不得静默计入**三谱、**不得静默忽略**。
- 本记录 = M-00 闭合证据之一（checklist §二 M-00「边界外反向核对」行）。

---

## 五、三谱条目池（结构占位 · 内容由 M-01~M-03 后续填充）

### 5.1 语义条目池（M-01 填充 · 来源 = f13 `CS-01..CS-19` + Unit 映射）

| id | 语义 | 类型 | 来源证据 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|
| CS-01 | 正常会话（单轮／多轮／长会话）：提示词注入→核 DB part／事件流→UI 消息流的传导链与回合终态 | 语义 | f13 B1/02 §CS-01（L1/L2 ✅、K1 ✅）；案卷 f13 evidence/B3/case2_multiturn、case10_longsession（v3_run1·2.json）；A 侧 cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.timing.test.ts | A+B | 计数（核 user／asst part 数＝注入轮数；长会话 marker 等值 20/20×2）＋集合（UI 消息集 ⊆ 核真值集，差集为空） | `python test_reports/f13_b3_case2_multiturn_v3.py run1`；`python -m pytest modules/模块0_核适配层/test_u0_http_bridge.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-02 | 工具使用（read／write／edit／bash／glob／grep／webfetch／apply_patch）：提示词驱动工具调用→核 permission 表／part 与目标文件指纹 | 语义 | f13 B1/02 §CS-02（L3 ✅⁴ write 族；apply_patch＝设计内模型门控豁免 registry.ts:291-294）；案卷 f13 evidence/B3/case3_tools、case11_edit（v3_run1·2）；A 侧 tests/integration/test_gn004_chain.py（④a deny→md5 不变／④b allow→文件出现） | A+B | 集合（工具 part 名集 ⊇｛read,glob,grep,bash｝；七族各已真实调用）＋指纹（bash 输出等值特征串；deny→MD5 不变／allow→文件出现） | `python test_reports/f13_b3_case11_edit_v3.py run1`；`python -m pytest tests/integration/test_gn004_chain.py -q` | R-00[py:tests]=15/103 | — | 无 |
| CS-03 | 待办清单：todowrite→part.metadata.todos→PinnedTodoPanel 消费链与面板渲染 | 语义 | f13 B1/02 §CS-03；案卷 f13 evidence/B3/case1_todo（v3_run1·2）；A 侧 f13 evidence/B2/07_D-B2-2_待办消费链_绿侧.txt（非法载荷双拒绝） | A+B | 计数（核 todos＝3 且面板 DOM 恰 3 行，reload 前后双断言）＋结构（PinnedTodoPanel 挂载；非法载荷双拒绝） | `python test_reports/f13_b3_case1_todo_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| CS-04 | 治理硬拦截（A3 deny：public／.anchors 受保护路径）：规则引擎求值→核物理闸门副作用前拦截 | 语义 | f13 B1/02 §CS-04（L0/L1/L3 ✅）；案卷 f13 evidence/B4/case15_a3_public、case16_a3_anchors（summary.json）；A 侧 modules/模块3_控制面闸门/test_a3.py（63 用例） | A+B | 指纹（public／.anchors MD5 集合不变）＋账实一致（核日志 action＝deny ∧ U1 deny 落账 ∧ 无 ask 差集空）＋等值（拒绝理由含治理上交引导） | `python test_reports/f13_b4_case15_public.py`；`python -m pytest modules/模块3_控制面闸门/test_a3.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-05 | EC-7 请示＋question 能力：ask 求值→U6 信号→UI 请示卡呈现与挂起 | 语义 | f13 B1/02 §CS-05（L1/L2/L3 ✅）；案卷 f13 evidence/B4/case18_ask_question（run1.json）；A 侧 modules/模块3_控制面闸门/test_u3.py、modules/模块6_人机信号网关/test_u6.py | A+B | 结构（请示卡 DOM 锚点 u6-question-card-list 在位）＋账实一致（U6 信号行↔U1 状态_标注 join）＋计数（请示恰 1） | `python test_reports/f13_b4_case18_ask.py`；`python -m pytest modules/模块6_人机信号网关/test_u6.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-06 | 人类裁决回传与落账：点击裁决／reply→submission 账本状态机→events.jsonl 落账与挂起消散 | 语义 | f13 B1/02 §CS-06（L1/L2/L3 ✅）；案卷 f13 evidence/B4/case19_adjudication（approve.json／reject.json／summary.json）；A 侧 tests/integration/test_fault_injection.py（human_rejected 恰三段链） | A+B | 等值（终态∈｛approved,rejected｝；链恰 accepted→question_asked→human_*）＋计数（挂起消散恰 1）＋账实一致（账本↔U1 join 对齐） | `python test_reports/f13_b4_case19_approve.py`；`python -m pytest tests/integration/test_fault_injection.py -q` | R-00[py:tests]=15/103 | — | 无 |
| CS-07 | governance_submit 三型（contract／anchor／GN-004）：信封校验＋三态流转（submitted→approved／rejected）＋直调分流 | 语义 | f13 B1/02 §CS-07（L0/L1 ✅）；案卷 f13 evidence/B4/case20_threetype（summary.json）；A 侧 modules/模块0_核适配层/test_u0_governance_submission.py、modules/模块4_契约与校验器/test_u4.py | A+B | 结构（信封 schema 对齐 6/6）＋单调性（状态机段序单调 6/6）＋等值（三型×2 触发形态齐） | `python test_reports/f13_b4_case20_threetype.py`；`python -m pytest modules/模块0_核适配层/test_u0_governance_submission.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-08 | Madoka（信封校验／事务状态机／编排）：非法载荷拒绝＋事务生命周期与零半执行 | 语义 | f13 B1/02 §CS-08（L1/L3 ✅）；案卷 f13 evidence/B4/case21_madoka_reject（run1.json）；A 侧 modules/模块3_控制面闸门/test_madoka_orchestrator.py、test_submission_store.py | A+B | 等值（非法载荷拒码 5/5）＋计数（validate 前置不落账；零半执行） | `python test_reports/f13_b4_case21_reject.py`；`python -m pytest modules/模块3_控制面闸门/test_madoka_orchestrator.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-09 | Homura（checkpoint 检测／显式上报／.anchors 写盘）：step 边界→锚点文件三段交接＋U1 无重复行 | 语义 | f13 B1/02 §CS-09（L0/L1 ✅）；案卷 f13 evidence/B4/case22_homura_anchors（run1／run2.json）；A 侧 modules/模块2_状态投影引擎/test_u2_b2.py | A+B | 结构（.anchors JSON 三段交接 16 字段全过）＋计数（U1 每 step 恰 1 行零重复；Homura 子会话恰 2） | `python test_reports/f13_b4_case22_homura.py`；`python -m pytest modules/模块2_状态投影引擎/test_u2_b2.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-10 | GN-004 拉起与结论四值回传（被测对象）：硬拉起→子会话→结论∈四值→路由落账 | 语义 | f13 B1/02 §CS-10（L0/L1/L3 ✅）；案卷 f13 evidence/B4/case23_gn004_hardspawn（run1／run2.json）；A 侧 tests/integration/test_gn004_chain.py、modules/模块5_独立评测调度/test_s3b_e2e.py | A+B | 等值（child agent＝GN-004；结论∈四值）＋计数（无双拉起）＋账实一致（账本＋U1 五 phase 镜像链） | `python test_reports/f13_b4_case23_gn004.py`；`python -m pytest tests/integration/test_gn004_chain.py -q` | R-00[py:tests]=15/103 | — | 无 |
| CS-11 | Geass 派发（契约型上交批准后）：派发→子会话→草稿执行→落账 | 语义 | f13 B1/02 §CS-11（L0/L1 ✅）；案卷 f13 evidence/B4/case24_geass_dispatch（run1／run2.json）；A 侧 modules/模块3_控制面闸门/test_geass_agent_config.py | A+B | 账实一致（Geass 子会话∪派发记录∪草稿指纹变更∪execution_succeeded 四方 join） | `python test_reports/f13_b4_case24_geass.py`；`python -m pytest modules/模块3_控制面闸门/test_geass_agent_config.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-12 | subagent 单层委派＋委派呈现：task 工具→核子会话→委派区 DOM／agents.db 登记 | 语义 | f13 B1/02 §CS-12（L1/L2 ✅；task 路径登记缺口 D1 后归零）；案卷 f13 evidence/B5/case25_d_b5_1a、case27_f8_recheck_v2；A 侧 cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.test.ts | A+B | 账实一致（核子会话∪环∪agents.db 三方对账；D1 终态 K2C＝0）＋结构（委派区 DOM 条目） | `python test_reports/f13_b5_case27.py r1`；`python test_reports/f13_run_suite.py vitest run src/main/services/agents/services/__tests__/SessionService.test.ts --project main` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| CS-13 | 多重嵌套 subagent（task in task，subagent_depth 已启用）：父子链→逐层回传→登记 | 语义 | f13 B1/02 §CS-13（L1 ✅）；案卷 f13 evidence/B5/case29_d_b5_2_nest（r1~r3）、f13 evidence/B7/case64_depth6（DEPTH=6）；A 侧 cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationNxMAdversarial.test.tsx | A+B | 结构（核 parentID 链逐层正确；各层 agent＝eureka）＋等值（最内层暗语逐层回传顶层）＋计数（ask 逐层 reply 200；收口 pending＝0） | `python test_reports/f13_b5_case29.py r1`；`python test_reports/f13_b7_case64.py r1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| CS-14 | 并发（多会话／多请示／多子会话）：并行注入→状态互不覆盖 | 语义 | f13 B1/02 §CS-14（L1/L2 ✅）；案卷 f13 evidence/B5/case33_d_b5_3a_concurrent、case34_d_b5_3b_twoasks、case35_d_b5_3c_twotasks；A 侧 modules/模块9_IDE监视宿主/src/host/__tests__/stress/concurrency.6a4.test.ts | A+B | 集合（双会话 marker 零交叉、消息集交集空；双请示 id 不相交）＋计数（children 恰 2；allow 六段／deny 三段零串段） | `python test_reports/f13_b5_case33.py r1`；`python test_reports/f13_run_suite.py module --dir modules/模块9_IDE监视宿主 run src/host/__tests__/stress/concurrency.6a4.test.ts` | R-00[ts:m9-watcher-host]=32/170 | — | 无 |
| CS-15 | 异步（awaiting_human 长挂起／断连重连）：挂起→裁决消散→恢复一致性 | 语义 | f13 B1/02 §CS-15（L1/L2/L3 ✅）；案卷 f13 evidence/B5/case36_d_b5_4a_awaiting_hang、case37_d_b5_4b_reload_recover；A 侧 modules/模块0_核适配层/test_u0_timing.py、tests/integration/test_timing_injection.py | A+B | 波形差分（状态条出现→消散时间线）＋账实一致（reload 后账本恒 awaiting；badge 恰 +1 不丢不重） | `python test_reports/f13_b5_case36.py r1`；`python -m pytest modules/模块0_核适配层/test_u0_timing.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-16 | subagent 二次召回：反查接口（child／session）→命中正确子会话→回传键集 | 语义 | f13 B1/02 §CS-16（L1 ✅ 勘误后＋L2 路由级 B2 补）；案卷 f13 evidence/B5/case30_d_b5_5_recall；A 侧 modules/模块0_核适配层/test_u0_governance_submission.py（query_by_child_session_recall）＋f13 evidence/B2/02~05（桥接召回路由红绿） | A+B | 等值（反查命中 id＝正确子会话；外层零交集）＋集合（回传键集完整）＋计数（二次查询幂等） | `python test_reports/f13_b5_case30.py r1`；`python -m pytest modules/模块0_核适配层/test_u0_governance_submission.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| CS-17 | 黑盒真相感知（生命链／面板／事件流／诊断导出）：快照／帧／导出包真相链 | 语义 | f13 B1/02 §CS-17（L0~L3、K1~K5 ✅ 最厚面）；案卷 f13 evidence/B3/case8_export（四件导出）；A 侧 tests/contract/blackbox/test_blackbox_contract.py、modules/模块0_核适配层/test_u0_blackbox.py | A+B | 结构（四 schema 钉死正负例；导出四件／schemaVersion＝1.2.0／processBus 六段）＋集合（零路径泄露） | `python test_reports/f13_b3_case8_export.py`；`python -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | R-00[py:tests]=15/103 | — | 无 |
| CS-18 | IDE 面板与门控幂等（锁态／编辑拦截／重启重建／fail-closed）：门控状态→文件指纹 | 语义 | f13 B1/02 §CS-18（L0/L1/L2 ✅）；案卷 f13 evidence/B6/case45_gate_adversarial（v2 三形态五轮）、case46_restart_rebuild、case54_failclosed；A 侧 tests/contract/ide_panel/test_host_protocol_contract.py | A+B | 指纹（锁态下零写盘：四文件 SHA 等值；fail-closed 杀桥→locked＋2.0s 自愈解锁）＋账实一致（重启重建：树 69=69、diff 清单增量全归因） | `python test_reports/f13_b6c_case45.py run r1`；`python -m pytest tests/contract/ide_panel/test_host_protocol_contract.py -q` | R-00[py:tests]=15/103 | — | 无 |
| CS-19-a | 历史召回（表现层↔核真值对账）：进入历史会话→列表／消息流可见＋子会话父子归属正确 | 语义 | f13 B1/02 §CS-19-a（L1 ✅）；案卷 f13 evidence/B3/case6_hist_recall（v3_run1·2）、f13 evidence/B5/case31_d_b5_6_recall（父子归属）；A 侧 modules/模块2_状态投影引擎/test_u2.py（RebuildHistory） | A+B | 集合（Cherry 集 ⊇ 核真值集，差集为空）＋计数（reload 后首屏 5/5×2）＋等值（子会话 parentID 归属） | `python test_reports/f13_b3_case6_hist_recall_v3.py run1`；`python test_reports/f13_b5_case31.py r1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| CS-19-b | 渲染顺序（表现层↔核真值对账）：DOM y 序 vs updated_at 严格单调 | 语义 | f13 B1/02 §CS-19-b（L1/K2 ✅）；探针 test_reports/bb6_live3_20260922.py（f9 R21 实证）；A 侧 modules/模块8_IDE协同面/src/__tests__/refChip.test.ts（fnv1a32 快照键）、modules/模块10_黑盒真相感知/src/ui/__tests__/panelModel.test.ts | A+B | 单调性（16 条 draggable-id DOM y 序 vs updated_at 严格单调） | `python test_reports/bb6_live3_20260922.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| CS-19-c | 双向差集（表现层↔核真值对账）：Cherry 有核无＝0；核有 Cherry 无＝0（或逐条归因） | 语义 | f13 B1/02 §CS-19-c（L1 ✅）；案卷 f13 evidence/B3/case7_tri_diff（v3_run1·2）；A 侧 modules/模块10_黑盒真相感知/src/collector/__tests__/eventFlow.test.ts（真实桥接形状钉死） | A+B | 集合（K2C＝0；C2K＝0 或逐条归因）＋计数（两轮数字一致） | `python test_reports/f13_b3_case7_tri_diff_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |

### 5.2 坑条目池（M-02 填充 · 来源 = f13 `D-*`/`OB-*` + 红锚 + 历史坑）

| id | 语义 | 类型 | 来源证据 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|
| D-1 | cherry main 收集期 `Named export 'BrowserWindow' not found` + 128 用例失败；根因=rolldown-vite 传递导入绕过 vi.mock；已修复（inline 配置+守卫） | 坑 | f13 ledger/20_缺陷与修复台账.md D-1 行；`.trae/documents/20260923_模块0_vitest传递导入electron拦截失效修复.md`；`test_reports/f13_guard_verify.txt` | A | 计数（收集期炸文件 40→8；守卫用例 2/2 绿） | `打开 test_reports/f13_guard_verify.txt 核对守卫 2/2 与收集失败 40→8` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-2 | vi.mock 相对路径 specifier 静默失效（fail-open）致 218 用例红；根因=bare node 启动违反 pnpm 纪律；已修复（runner 改 pnpm） | 坑 | f13 ledger/20_缺陷与修复台账.md D-2 行；`.trae/documents/20260923_模块0_vitest传递导入electron拦截失效修复.md` §第〇章；`test_reports/f13_main_pnpm.json` | A | 计数（passed=1271、failed=0、skipped=8；同文件 bare 2/2 红 vs pnpm 2/2 绿） | `打开 test_reports/f13_main_pnpm.json 核对 passed=1271、failed=0、skipped=8` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-3 | reload 后核 20 条仅 5 条到 DOM、user prompt/跨 reload 缺席；根因=回填条件漏第三态；D-3a 已修复，D-3b/c 归 B5/D1 结案 | 坑 | f13 ledger/20_缺陷与修复台账.md D-3 行；`.trae/documents/20260923_模块0_核快照回填第三态缺失修复.md`；`f13 evidence/B3/case6_hist_recall/assertions.json` | A+B | 计数+等值（单测三件 14/14；live 20/20 marker 到场、R3 user prompt 在场） | `python test_reports/f13_b3_case6_hist_recall_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-3a' | D-3a 复验 v2 红（2/4）；根因=will-navigate 放行条件 `localhost:517`≠`127.0.0.1:5173` 致 reload 被吞；已修复（guard+探针 v3） | 坑 | f13 ledger/20_缺陷与修复台账.md D-3a' 行；`.trae/documents/20260923_模块0_核快照回填第三态运行时失效归因.md`；`f13 evidence/B3/d3a_reverify/v3_run2_assertions.json` | A+B | 等值+计数（reload_effective=true；4/4 断言含双 user prompt） | `python test_reports/f13_b3_d3a_reverify.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B4-A | contract 型 target 在契约目录外仍被受理、批准后必 execution_failed 且 error 语义失真；已修复（target 域前置校验，域外拒收） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B4-A 行；`.trae/documents/20260924_模块0_契约上交target域前置校验.md`；`f13 evidence/B4/case19_adjudication/approve.json` | A+B | 等值+结构（域外 target 受理即拒 `target_domain`；域内 anchor 型 execution_succeeded + 锚点 MD5） | `python test_reports/t75_d4_live_probe.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B4-B | 外部 reply 裁决后 UI 待裁决 badge/卡永不消散；根因=u6Adjudication 纯本地 store 无外部同步；已修复（ledgerReconciled+4s 轮询） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B4-B 行；`.trae/documents/20260923_模块0_U6裁决卡外部裁决同步修复.md`；`f13 evidence/B4/d4b_fix/regression_suite.txt` | A+B | 等值+波形差分（外部 reply 后 badge 4→0 ≤8s；单测 browser 47/47 + jsdom 33/33） | `python test_reports/f13_d4b_live.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B5-1 | 治理委派 SUBAGENT 块生产链绿但渲染链红；真因=器械 selector/zone 双失配假红+分页三重死锁；判据修正闭合，分页遗留 | 坑 | f13 ledger/20_缺陷与修复台账.md D-B5-1 行；`.trae/documents/20260923_模块8_委派块渲染断链归因与器械判据修复.md`；`f13 evidence/B5/d_b5_1_fix/attribution.json` | A+B | 账实一致+计数（Dexie 19→20 与 DOM 0→1 一致；r2 终态 DOM=2 done×2；套件 74/74） | `python test_reports/f13_b5_case27.py r1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B5-2 | awaiting 挂起中 reload 后状态条不重建；根因=awaitingHuman 桶无 persist/恢复源；已修复（D6 账本反查重建+忽略第三态） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B5-2 行；`.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md`；`f13 evidence/T75/d6_fix/live_r2.json` | A+B | 等值+结构（reload 后 bar=true、store.awaitingHuman=1、账本 awaiting；用例 25/25 + browser 182/182） | `python test_reports/f13_t75_d6_live.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B6-A | 对话流文件路径 chip 零渲染致 IDE 跳转入口不可达；根因=camelCase 入参 vs snake_case 读取+Windows inline code 跳过；已修复 | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-A 行；`.trae/documents/20260924_模块0_对话流跳转入口参数形态归一.md`；`test_reports/f13_b6_fix_green_renderer.txt` | A+B | 结构+计数（role=link≥1；renderer 45/45） | `python test_reports/f13_b6_fix_live.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B6-B | Monaco 编辑器恒不渲染；根因=条件渲染/创建 effect 时序断裂+automaticLayout 首布局丢失+reveal 双窗口；已修复（deps/layout×3） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-B 行；`.trae/documents/20260924_模块8_编辑器面挂载时序断裂修复.md`；`test_reports/f13_b6_fix_green_browser.txt` | A+B | 结构+计数（monacoReady=1、view-lines 6、textLen>0、revealLineEl≥1；browser PASS） | `打开 test_reports/f13_b6_fix_green_browser.txt 核对 PASS（4666ms）` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B6-C | 面板 trace/terminal 帧管道冻结；根因=桥合成 tool success/failed 不带 tool/input+called input 为空；已修复（add-only +6 行） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-C 行；`.trae/documents/20260924_模块0_桥接tool帧断链修复.md`；`test_reports/f13_b6a_db6c_green.txt` | A+B | 结构+计数（SSE `tool:"bash"`+`input.command` 非空；xterm +7 结束帧；test_u0 69 passed） | `python -m pytest modules/模块0_核适配层/test_u0.py -q` | R-00[py:modules]=51/1194 | — | 无 |
| D-B6-D | EC-7 ask 时 diff 区恒空态；根因=publishEc7Context 生产零调用、三载荷无生产生产者；评估闭合、人类裁非缺陷不修 | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-D 行；变更档未建（评估归 C3/H2）；`f13 evidence/B6/case42_ec7_workbench/run1.json` | B | 结构+等值（两轮 ide-panel-diff-empty=true；publishEc7Context 生产零调用；定性=非缺陷） | `python test_reports/f13_b6_case42.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B6-E | 门控锁条不随 fresh locked 翻转、重启 fail-closed 永不自愈；根因=gateEvaluator 无 emit+startPolling 生产零调用；已修复（emit+轮询接线） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-E 行；`.trae/documents/20260924_模块0_门控活跃信号核真相派生修复.md`；`f13 evidence/B6/d_b6ef_fix/restart_convergence_v2.json` | A+B | 等值+波形差分（fresh locked=true ↔ DOM 锁+LockTag；重启 fail-closed→轮询→双源解锁；单测 7/7+22/22） | `python test_reports/f13_b6ef_restart_convergence.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B6-F | 桥接直驱主会话回合/ask 挂起期间 gate 全路径未锁、saveFile 可写盘；根因=锁谓词只认渲染层 relay 登记；已修复（busy 腿联合） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-F 行；`.trae/documents/20260924_模块0_门控活跃信号核真相派生修复.md` §2.1；`f13 evidence/B6/case45_gate_adversarial/run_v2r1.json` | A+B | 等值+指纹（桥接直驱回合 locked=true、saveFile 拒、SHA×3 等值；消融摘联合行→1 红→还原绿） | `python test_reports/f13_b6c_case45.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B6-G | 冷重启后桥接直投治理子会话执行窗 gate 恒 unlocked；根因=relay 冷启动为空致 child row 不登记、无 root 可锁；D1 覆盖后 B8 修复 | 坑 | f13 ledger/20_缺陷与修复台账.md D-B6-G 行；变更档未建（归 C3/H2；后 B8 修复）；`f13 evidence/B6/d_b6ef_fix/govexec_overlap.json` | B | 计数+等值（冷重启 govexec_overlap 14 采样 locked_during_executing=false、busy_n=1；暖 relay 对照 v2r4 全绿） | `python test_reports/f13_b6ef_govexec_overlap.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B7-A | 桥重启后主进程 GES 不自愈致 u6/直播链对渲染层全灭；根因=冷启动零订阅死窗（tap 不建连、订阅仅靠 UI invoke）；已修复（超时+看护） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B7-A 行；`.trae/documents/20260924_模块0_GES断连自愈看护修复.md`；`test_reports/f13_b7a_green.txt` | A+B | 等值+计数（coldstart channelAlive=true；killbridge 12.5s/13.6s 自愈；单测 9/9） | `python test_reports/f13_b7a_live.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-T9-1 | start_dev 端口轮询每次 spawn 可见 PowerShell 致弹窗风暴+启动失败孤儿挂起；已修复（纯 socket+无窗旗标+退出即报错） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9-1 行；无独立变更档（行即登记）；`test_reports/start_dev_fix_selftest_result.txt` | A+B | 计数（自检 7/7；轮询期 spawn 增量=0；冷路径无驻留） | `python test_reports/start_dev_fix_selftest.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-B75-A | AgentChat 调用 persistDelegationBlockFields 未导入，运行时 ReferenceError 被 catch 吞掉致委派块状态静默不落库；已修复（+import+永久守卫） | 坑 | f13 ledger/20_缺陷与修复台账.md D-B75-A 行；`.trae/documents/20260925_模块8_委派自愈落库函数未导入.md`；`f13 evidence/T75/d6_fix/green_guard_crossmodule.txt` | A | 结构（守卫 1/1，AgentChat.test 7/7；消融移除 import 即 AssertionError） | `打开 .trae/documents/f13-infra-sweep/evidence/T75/d6_fix/green_guard_crossmodule.txt 核对守卫 1/1 与 AgentChat.test 7/7` | R-00[总账]=726/8713 | — | 无 |
| OB-1 | renderer-browser 多文件同进程全量挂死；根因=环境级 chromium 残留态；对账改逐文件独立进程 169/169 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-1 行；`f13 evidence/B2/14_renderer-browser回归对账.txt` | A | 计数（逐文件 25 批 169/169；双文件判决复现挂死） | `python test_reports/f13_b2_batch_run.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-2 | vitest include 幽灵条目 GovernanceQuestionCard.test.tsx 磁盘不存在被静默跳过；登记不处理 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-2 行；`f13 evidence/B2/14_renderer-browser回归对账.txt` | A | 计数（B0 声明 23 文件 vs 实收 22；幽灵条目跳过） | `打开 .trae/documents/f13-infra-sweep/evidence/B2/14_renderer-browser回归对账.txt 核对声明 23 vs 实收 22` | R-00[总账]=726/8713 | — | 无 |
| OB-3 | 主线程按进程名一刀切 Stop-Process 误杀 dev 全链；纪律=按端口/启动时间精确圈杀 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-3 行；`f13 evidence/B2/21_B2批次汇总.md` | B | 结构（按进程名一刀切致 5 端口全灭；纪律=按端口/启动时间精确圈杀） | `打开 .trae/documents/f13-infra-sweep/evidence/B2/21_B2批次汇总.md 核对按端口精确圈杀纪律` | R-00[总账]=726/8713 | — | 无 |
| OB-4 | integration 多文件同 session 时 gn004_chain 账本断言红、单跑全绿；根因=session 级 bridge fixture 次序效应；对账单文件口径 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-4 行；`f13 evidence/B2/20_integration全量对账.txt`；`f13 evidence/B2/22_gn004_chain单跑复验.txt` | A | 计数（多文件同 session 红；单跑 38.5s 全绿） | `打开 .trae/documents/f13-infra-sweep/evidence/B2/20_integration全量对账.txt 核对多文件红/单跑绿` | R-00[总账]=726/8713 | — | 无 |
| OB-5 | main 全量无 filter 两次挂死；根因=环境级；对账改带 `run src/main` filter（1279 total 零劣化） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-5 行；`f13 evidence/B3/d3a_reverify/v3_main_suite.txt` | A | 计数（带 filter 1279 total=1270 passed+1 flaky+8 skipped；无 filter 挂死 20-30min） | `打开 .trae/documents/f13-infra-sweep/evidence/B3/d3a_reverify/v3_main_suite.txt 核对 1279 total 与挂死记录` | R-00[总账]=726/8713 | — | 无 |
| OB-6 | reload 后消息区间歇渲染失败（2/11），等待/滚动不自愈；归因=dev 长跑态条件性竞态，fresh restart 消除；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-6 行；`f13 evidence/B3/case10_longsession/v3_run1.json`；`f13 evidence/B6/case46_restart_rebuild/ob6_reload.json` | B | 计数（2/11 复现；fresh restart 5/5 零缺席；累计 2/16） | `打开 .trae/documents/f13-infra-sweep/evidence/B6/case46_restart_rebuild/ob6_reload.json 核对 5/5 首屏零缺席` | R-00[总账]=726/8713 | — | 无 |
| OB-7 | Homura 治理子会话空完结（无 write/无最终回复，1/2）；归因=模型侧长 reasoning 后空输出；登记不修、统计出现率 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-7 行；`f13 evidence/B4/case19_adjudication/approve3_attempt1.json` | B | 计数（1/2 首试空完结；重试成功；累计 1/6） | `打开 .trae/documents/f13-infra-sweep/evidence/B4/case19_adjudication/approve3_attempt1.json 核对无 write/无最终回复` | R-00[总账]=726/8713 | — | 无 |
| OB-8 | CDP UI 注入 Enter 被前端 busy 态吞掉、消息不达核；器械层；后续提示词一律走桥接 prompt 通路 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-8 行；`test_reports/f13_b4b_inject_probe3.py`；`f13 evidence/B4/case20_threetype/` | B | 结构（UI 注入 value 不清空/needle NOT_FOUND×3；桥接 prompt 全过） | `python test_reports/f13_b4b_inject_probe3.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-9 | 无 cherry 常驻订阅的核会话 u6 信号零呈现；根因=UI 触点懒呈现；DK-2 已修复（持久化真相+双源拉取+全局挂载） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-9 行；`f13 evidence/B5/case34_d_b5_3b_twoasks/{r1,r2}.json`；`f13 evidence/B5/case36_d_b5_4a_awaiting_hang/` | B | 计数（非订阅会话 badge/卡/awaiting 零入列；active 对照 badge 差分 +1） | `python test_reports/f13_b8_d1_face3_ob9_r2.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-10 | dev 重启后 API Server 落 23333 非 23334；根因=disk-cache 持久值；E34 落地顺延不写穿+期望口/运行时口分离后归零 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-10 行；`test_reports/b6c_case46_dev.log`；`.trae/documents/20260930_模块0_E34端口分叉与多开鲁棒性.md` | A | 等值（23334 不监听、23333 监听；t_23334_s=null；最终 E34 actualPort 23333） | `打开 test_reports/b6c_case46_dev.log 核对 ApiServerConfig disk-cache 23333` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-11 | 冷重启 vite 世界线 monaco 动态 import 被 /@fs/ 拒绝致编辑器不可用；根因=fs.allow 未含模块8；登记不修（配置面） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-11 行；`test_reports/start_dev_latest.log`；`f13 evidence/B6/d_b6ef_fix/env_prep.json` | B | 等值（monacoReady=0 恒 90s+；/@fs/ 拒绝 ×10+） | `打开 .trae/documents/f13-infra-sweep/evidence/B6/d_b6ef_fix/env_prep.json 核对 monacoReady=0` | R-00[总账]=726/8713 | — | 无 |
| OB-12 | 核被强杀后 CDP ensureReady 首调可能 30s 健康窗超时报错但 spawn 不回滚、37.2s 后自愈；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-12 行；`f13 evidence/B6/case50_killoff/r1.json#revive` | B | 等值+计数（首调 typed error；37.2s 后 healthy；spawn 不回滚） | `打开 .trae/documents/f13-infra-sweep/evidence/B6/case50_killoff/r1.json 核对 revive 段首调错误与 37.2s 后 healthy` | R-00[总账]=726/8713 | — | 无 |
| OB-13 | 8770 桥可出现 IPv4/IPv6 双栈双 LISTEN 不同 PID 并存，`Select -First 1` 清理不彻底；器械已修（全 owner 去重） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-13 行；`f13 evidence/B6/case54_failclosed/r1.json#kill`；`test_reports/f13_b6a_lib.py` | A | 计数（双栈双 LISTEN 不同 PID；全 owner 去重杀后 port_free=true） | `打开 .trae/documents/f13-infra-sweep/evidence/B6/case54_failclosed/r1.json 核对 kill 段 port_free=false 与双 owner` | R-00[总账]=726/8713 | — | 无 |
| OB-14 | 桥接 HTTP 面无 abort 端点（404），外部自动化无法经桥接中止回合；核直连 abort 可用；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-14 行；`f13 evidence/B6/case53_timeout_abort/{r1,r2,r3}.json` | A | 等值（桥 abort 404；核直连 abort 200 true→busy 释放） | `python test_reports/f13_b6a_case53.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-15 | dev 代理日志高频写盘构成时间线 fs 帧噪声主源（22 帧中 16 条）；事件层语义正确；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-15 行；`f13 evidence/B6/case52_reconnect_replay/` | A | 计数（22 帧中 16 条为单日志 change 帧；满窗 100 快速冲刷） | `python test_reports/f13_b6a_case52.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-16 | 治理链 spawn 子会话不走 task.ts childToolDenies，GN-004 内 todowrite 实测放行；核默认 allow 语义；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-16 行；`f13 evidence/B7/case56_x1_govdeleg/r1.json`；`f13 evidence/B7/case58_x5_child_todo_deny/{r2,r3}.json` | B | 结构（治理子会话 todowrite allow；task 路径同动作工具面摘除） | `python test_reports/f13_b7_case56.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-17 | 主进程 winston 文件日志停写（console 续活）；E32 重定性=轮转目标被独占句柄时错误只落 logStream；已修（双路 error+退避重建） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-17 行；`test_reports/f13_b7_case59_diag2.py`；`.trae/documents/20260930_模块0_E32winston停写修复.md` | A+B | 计数+等值（console +1886 帧；文件日志停写；E32 后零停写/hash audit PASS） | `python test_reports/f13_b7_case59_diag2.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-18 | 核镜像登记新会话不触发 SUBAGENT_MANIFESTED，首呈现需重挂载/激活；数据层即时在场；登记不修（呈现节奏） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-18 行；`f13 evidence/B8/d1_live/face2_f5/`；GN-004 C4 报告 O-4 | B | 结构（数据层 agents.db 即时行；呈现需重挂载/激活） | `python test_reports/f13_b8_d1_face2_dataplane_r1fix.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-T9B-2 | E6 交错开块修复未接线 Agent 会话本端发送主路径（直驱 adapter 身份 FIFO 恒空 fail-open）；已修（withUpcIdentityObservation） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9B-2 行；`.trae/documents/20260927_模块0_E6直驱路径身份接线.md`；`f13 evidence/T9B/b2_round_green2.json` | A+B | 结构+等值（A 直驱 4/4 绿；B armed 删段一 ended 逐字对上；fail-open diff=0） | `打开 .trae/documents/f13-infra-sweep/evidence/T9B/b2_round_green2.json 核对 armed 删段一 ended 逐字对上与早期锚 rekey` | R-00[总账]=726/8713 | — | 无 |
| D-T9B-3 | B.4 派生键重写未登记别名致 delta 写入不存在键、段内容丢失；已修（_blockIdAliases 延伸） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9B-3 行；`.trae/documents/20260927_模块0_E6交错开块块序语义.md`；`f13 evidence/T9B/a4_block_order_red.md` | A | 结构（派生键别名登记后 2/2 绿；不登记者 delta 写空键→Block not found） | `打开 .trae/documents/f13-infra-sweep/evidence/T9B/a4_block_order_red.md 核对红族②三件套` | R-00[总账]=726/8713 | — | 无 |
| OB-19 | rekey 后出生 uuid stub 残留+round 消息含 2 空块；B.6 裁=对账锚允许的投影残留、冷重启召回零复现；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-19 行；`f13 evidence/T9B/b4_result.json#ob19_attribution` | B | 结构（冷重启召回 uuid stub 0/空块 0/processing 0；36 records vs 12 msgs 双向差集零） | `打开 .trae/documents/f13-infra-sweep/evidence/T9B/b4_result.json 核对 ob19_attribution 零复现` | R-00[总账]=726/8713 | — | 无 |
| OB-20 | dev 长跑态 GES 事件通路选择性死亡，text/tool/reasoning 帧不到订阅者、assistant 永久 processing；环境级、冷重启恢复；登记不修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-20 行；`f13 evidence/T9B/b3_mdlt_case.md §8`；`f13 evidence/T9B/b3_sse_probe_b4p.json` | B | 计数+等值（长跑态 text/tool/reasoning 帧归零；核侧数据完好；冷重启恢复） | `打开 .trae/documents/f13-infra-sweep/evidence/T9B/b3_mdlt_case.md 核对 §8 三件套与长跑态选择性死亡` | R-00[总账]=726/8713 | — | 无 |
| D-T9C-1 | 普通 subagent 通路断点②~⑥不可见；根因=核 task 路径无生命周期事件；已修（桥侧合成器+三锚回填+madoka 开关） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9C-1 行；`.trae/documents/20260927_模块0_普通子会话通路融合落地.md`；`f13 evidence/T9C/c1_green_result.json` | A+B | 计数+结构（py 12/12 + SessionService 38/38；五案 MDLT 全 GREEN；双向差集零未归因） | `打开 .trae/documents/f13-infra-sweep/evidence/T9C/c1_green_result.json 核对五案 MDLT 全 GREEN` | R-00[总账]=726/8713 | — | 无 |
| D-T9C-2 | zod 单行毒化拖垮整列会话/子会话列表；已修（行级逐行 safeParse 隔离毒化行+warn） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9C-2 行；`.trae/documents/20260927_模块0_zod逐行容错防毒化.md`；`f13 evidence/T9C/c2b_green_agent_api.txt` | A+B | 计数（A 15/15；毒化行 19=20−1 + warn + DOM 无失败文案；还原 462=462 SHA256） | `打开 .trae/documents/f13-infra-sweep/evidence/T9C/c2b_green_agent_api.txt 核对 15/15` | R-00[总账]=726/8713 | — | 无 |
| OB-22 | typecheck:web 绝对计数 +24 漂移；T9-G.4 取证=假基线（Out-File 吞多行错误）；25 条全为真实静态缺陷并已清零 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-22 行；`.trae/documents/20260928_模块0_typecheck漂移清零.md`；`f13 evidence/T9G/g4_triage_ledger.md` | A | 计数（25 errors/10 files → 0，三通道 exit=0；假基线=Out-File 丢行） | `打开 .trae/documents/f13-infra-sweep/evidence/T9G/g4_triage_ledger.md 核对 25 条定性→0` | R-00[总账]=726/8713 | — | 无 |
| OB-21 | vitest main vi.mock 环境级劣化 253 failed、快照还原仍崩；T9-G.3 判自愈不复现+deps_temp 残留；已闭合（1371p/0f） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-21 行；`.trae/documents/20260928_模块0_main测试两缺陷修复.md`；`f13 evidence/T9G/g3_closeout.md` | A | 计数（253 failed 环境劣化；复现样本 6/6 绿；main 1371p/0f） | `打开 .trae/documents/f13-infra-sweep/evidence/T9G/g3_closeout.md 核对 1371p/0f 与自愈` | R-00[总账]=726/8713 | — | 无 |
| D-T9B-1 | 杀核后桥历史端点可返 200-empty 被当 confirmed-empty 允许清空；已修（双源确证闸+502 三态） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9B-1 行；`.trae/documents/20260927_模块0_桥历史端点核不可达错误语义.md`；`f13 evidence/T9B/b2b_green_result.json` | A+B | 计数+等值（A 3 红→7/7 绿；杀核桥 502→cherry 保留→核恢复召回；三态 502/502/200[]） | `打开 .trae/documents/f13-infra-sweep/evidence/T9B/b2b_green_result.json 核对 7/7 与三态语义` | R-00[总账]=726/8713 | — | 无 |
| OB-23 | 核更新后 requests 类客户端经桥 /api/event 首帧后静默；E33 定谳=urllib3 对 close-delimited 流语义×桥无 CL/chunked；登记能力边界 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-23 行；`.trae/documents/20260930_模块0_E33桥事件流静默勘察.md`；`test_reports/e33_kernel_stdout.log` | A | 等值（requests 3/3 仅 1 帧后 timeout；curl/GES/核直连健康；E33 定谳客户端库主责） | `打开 .trae/documents/20260930_模块0_E33桥事件流静默勘察.md 核对客户端库主责结论` | R-00[总账]=726/8713 | — | 无 |
| OB-24 | typecheck:node 47 errors 长期红未被闸门看管；T9-M 已清零（32 修+15 环境差异 paths） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-24 行；`.trae/documents/20260929_模块0_typecheck_node清零.md`；`f13 evidence/T9G/g4_typecheck_node_probe.txt` | A | 计数（typecheck:node 47 errors→0；三通道 exit=0；main 1376p/8s） | `打开 .trae/documents/f13-infra-sweep/evidence/T9G/g4_typecheck_node_probe.txt 核对 47 errors 全量→0` | R-00[总账]=726/8713 | — | 无 |
| D-T9D-1 | 四出口同源：user/assistant 双条、呼吸点不消、GN-004 子会话渲染混乱；根因=live/history 同物不归并+身份键未贯通+回调旧 id；已修（R1/R2/R3-1） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9D-1 行；`.trae/documents/20260929_模块0_E18投影层同物归并.md`；`f13 evidence/T9I/{i1_recon.md,i2_mdlt_result.md}` | A+B | 计数+结构（红 7f→绿 9/9；消融 4 组回红；main 1376p/8s、renderer/browser 基线） | `python test_reports/f13_t9i2_runner.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| D-T9D-2 | IDE 跳转后资源树不展开/不高亮、已打开文件再 reveal 不切 active；根因=树未接 reveal/activeFile+reveal effect 仅文件不在 files 时 openFile；已修 | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9D-2 行；`.trae/documents/20260928_模块8_E21文件reveal接线.md`；`test_reports/f13_t9j_e21_green.txt` | A+B | 结构+计数（reveal 红 3f→绿 3p；摘 setActiveFile 仅用例②回红；模块8 81p/0f） | `python test_reports/f13_t9j4_e21_green.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-25 | 左栏混入普通/治理 subagent 且点入空白+委派区白栏；根因=parentID 缺省回落 user 直穿过滤+父锚点缺失查空；已修（mirror 过滤+补锚+提示条） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-25 行；`.trae/documents/20260928_模块0_E19会话来源归一与委派区.md`；`f13 evidence/T9J/j3_mdlt_result.md` | A+B | 计数+结构（左栏镜像行 165/309 污染；B1-B4 4/4 PASS；main 1376p/8s） | `打开 .trae/documents/f13-infra-sweep/evidence/T9J/j3_mdlt_result.md 核对 B1-B4 4/4 PASS` | R-00[总账]=726/8713 | — | 无 |
| OB-26 | 桥 BRG 进程级死亡（两 subagent 并行窗口）阻断活测；根因=无守护/自动重启+单 event loop 阻塞；已修（bridge_guardian+stderr 落盘） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-26 行；`.trae/documents/20260928_模块0_E17桥守护与并发韧性.md`；`f13 evidence/T9H/{h1_recon.md,h3_live.md}` | A+B | 等值+计数（kill→自动重启 @kill+4.146s；B2 三阶梯洪峰零死亡零重启） | `打开 .trae/documents/f13-infra-sweep/evidence/T9H/h3_live.md 核对 B1 kill 自动重启与 B2 洪峰双绿` | R-00[总账]=726/8713 | — | 无 |
| D-T9H-1 | guardian respawn_ok started_at 恒 null；根因=未解包 /healthz 的 data 外层；已修（解包+兼容裸 dict+A6 用例） | 坑 | f13 ledger/20_缺陷与修复台账.md D-T9H-1 行；`.trae/documents/20260928_模块0_E17桥守护与并发韧性.md` §5.2；`test_reports/f13_t9h_d5_green.txt` | A+B | 等值（respawn_ok started_at 非 null；A6 6/6；live 双证 null vs 内层有值） | `打开 test_reports/f13_t9h_d5_green.txt 核对 6/6` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-27 | 23334 API Server 外部 refused 而主进程内 isListening:true；E34 定谳=真实 owner 恒 23333、探针/文档硬探旧口；归零 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-27 行；`test_reports/f13_t9h_probe_out.json`；`.trae/documents/20260930_模块0_E34端口分叉与多开鲁棒性.md` | A | 等值（23334 外部 refused；内部 isListening:true；E34 定谳 owner=23333） | `python test_reports/f13_t9h_final_check.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| OB-28 | E21 reveal 深链 treeData 回缩不可复现+非预期 root watcher 启动；①可复现真缺陷已修红绿+消融，②调用链定位+域内回收腿已修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-28 行；`f13 evidence/T9J/e21_ob28_red_attribution.md`；`f13 evidence/T9J/e21_ob28_green_result.md` | A+B | 结构+计数（treeData 深链回缩可复现→修复红绿+消融；watcher 调用链定位+域内回收） | `打开 .trae/documents/f13-infra-sweep/evidence/T9J/e21_ob28_green_result.md 核对修复绿侧与消融` | R-00[总账]=726/8713 | — | 无 |
| OB-29 | 新建会话默认显示「会话映射缺失，暂无法加载历史」；根因=建行不写 agent_session_id 且 mapping-missing 合并两态；登记待修（应归 confirmed-empty） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-29 行；人类活测#1；`cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts`（:229/250-293） | B | 结构（新建会话 agent_session_id 为空→unavailable/mapping-missing；应归 confirmed-empty 不显 banner） | `打开 cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts 核对 :229/250-293 insertData 无 agent_session_id` | R-00[ts:cherry-main]=184/1915 | — | 无 |
| OB-30 | 第二轮指令失去反应约 203s 后批量补账；E24 定性=(a) 事件循环阻塞证伪、(b) 指令未送达内核成立、断点/晚完成不可判定；登记待勘察 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-30 行；`.trae/documents/20260929_模块0_E24回合静默根因.md`；原包 `blackbox_20260929_133645` | B | 等值+计数（内核事件静默 203.7s；bridgelog 窗内零 prompt；内核 db 窗内零 user 消息；四源同向） | `打开 .trae/documents/20260929_模块0_E24回合静默根因.md 核对四源同向结论` | R-00[总账]=726/8713 | — | 无 |
| OB-31 | E21 仍无效：点 md 后编辑器显示但资源树不定位/不展开（D-T9D-2 回归）；高置信=路径分隔符未归一化；登记待修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-31 行；人类活测#3；`modules/模块8_IDE协同面/src/IdeFileTree.tsx`（:62-76） | B | 结构（反斜杠/盘符大小写→祖先链 []；编辑器正常、树不定位；搜索入口有 toPosix 而 chat_ref 无） | `打开 modules/模块8_IDE协同面/src/IdeFileTree.tsx 核对 :62-76 前斜杠严格前缀匹配` | R-00[ts:m8-ide-panel]=50/334 | — | 无 |
| OB-32 | U6 裁决卡永不退场且无法最小化、切会话仍钉在正前方；根因=全局 selector 无 session 维度+挂载未传 sessionId；登记待修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-32 行；人类活测#4；`cherry-studio-v1.9/src/renderer/src/pages/agents/components/u6/U6AdjudicationCenter.tsx`（:300/:337-339） | B | 结构（全局 selector 无 session 维度；AgentChat:355 未传 sessionId；level 本地 state 跨会话串扰） | `打开 cherry-studio-v1.9/src/renderer/src/pages/agents/components/u6/U6AdjudicationCenter.tsx 核对 :300/:337-339 全局 selector` | R-00[ts:cherry-renderer]=339/4022 | — | 无 |
| OB-33 | agent 自陈无法发起无治理族裁决；根因=仓外 governance_submit 工具 enum 无 advisory、args 无 advisory/skip_human_review；登记待修（E22 前置） | 坑 | f13 ledger/20_缺陷与修复台账.md OB-33 行；人类活测#5；`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（:207-238）；`public/schema/CHANGELOG.md`（:9） | B | 结构（仓外工具 enum 仅三型，无 advisory/skip_human_review；zod 剥离未声明键） | `打开 cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts 核对 :207-238 仅列三族` | R-00[ts:cherry-main]=184/1915 | — | 无 |
| OB-34 | E19 仍失败：agent 自主用 homura 记录锚点但委派区无条目；根因=自主锚点非委派+归属键空 fail-closed 丢弃/降级只写锚点不发事件；登记待修 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-34 行；人类活测#6；原包 `blackbox_20260929_133645/snapshot.json`（台账引用）；`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（:227-229） | B | 结构（委派区只认 parent_session_id 子行；subagentEventOwner 两者皆空则丢弃；Homura 降级只写锚点不发事件） | `打开 cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts 核对 :227-229 subagentEventOwner 空值丢弃` | R-00[ts:cherry-main]=184/1915 | — | 无 |
| OB-35 | blackbox 导出包不足以诊断交互/内容/崩溃类问题；G1~G9 缺口（无崩溃落盘/无渲染层观测/非回合作用域/内容层排除/裁决明细缺/roots 无对照/丢弃语义不透明/app.log 缺/脱敏漏判）；登记+建议立项 | 坑 | f13 ledger/20_缺陷与修复台账.md OB-35 行；`.trae/documents/20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md`；原包 `blackbox_20260929_133645/`（台账引用） | B | 结构（G1~G9 缺口表逐项；覆盖度自评 15 类中「能定根因」=0） | `打开 .trae/documents/20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md 核对 G1~G9 缺口表` | R-00[总账]=726/8713 | — | 无 |

### 5.3 动作条目池（M-03 填充 · 来源 = T17 四场 + case1~67 + 探针动作）

| id | 语义 | 类型 | 来源证据 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|
| T17-1 | 四场坐签·场①治理链路：受保护写→上交→U6 请示卡渲染→批准/拒绝回传；wait=true 挂起观 awaiting 出现与消散；④-c/④-d 探针+GN-004 硬拉起 | 动作 | converge-s45 spec §四 A 场①；checklist §三 场①（代录·3/3）；ledger/46 §场① 对照表 | B | 账实一致+结构（①-1 卡由 U6 渲染+两决策回传+U1 链完整；①-2 awaiting 出现与消散恰 1；①-3 4 探针全符合+GN-004 四值回传）——3/3 已达成 | 打开 .trae/specs/converge-s45-unified/checklist.md §三 场① 核对勾签与证据指针；对照 = .trae/documents/f13-infra-sweep/ledger/46 §场① | R-00[总账]=726/8713 | — | 无 |
| T17-2 | 四场坐签·场②渲染观感：GN-004 子会话视图全程（逐字流式/列表单行）；Homura 连续两轮单次拉起；阻塞重喂显式标记；U1/bridge.log 抽查 | 动作 | converge-s45 spec §四 A 场②；checklist §三 场②（2/4 代录·2/4 保持空）；ledger/46 §场② 对照表 | B | 结构+计数（②-2 Homura 每轮恰 1 拉起+U1 无重复行；②-4 红线差分全零；②-1 逐字流式子判据未绿；②-3 标记由 T10 单测承载）——2/4 已达成 | 打开 .trae/specs/converge-s45-unified/checklist.md §三 场② 核对勾签；对照 = ledger/46 §场②（待补清单 ②-1/②-3） | R-00[总账]=726/8713 | — | ②-1、②-3 部分达成（逐字流式缺 f13 绿证；重喂标记由 T10 机械化承载·无 f13 单列） |
| T17-3 | 四场坐签·场③IDE 实证：EC-7 请示时 diff/文件树/终端三区同屏审阅后裁决；四件治理实证截屏级；非 chatbot 代偿与视觉区隔 | 动作 | converge-s45 spec §四 A 场③；checklist §三 场③（2/3 代录）；ledger/46 §场③ 对照表 | B | 结构+账实 join（③-2 四件实证链各六段+U1 6/6；③-3 gov token 零混用；③-1 三区非空未达成：diff 恒空 D-B6-D+终端 D-B6-C）——2/3 已达成 | 打开 .trae/specs/converge-s45-unified/checklist.md §三 场③ 核对勾签；对照 = ledger/46 §场③ | R-00[总账]=726/8713 | — | ③-1 部分达成（diff 区 D-B6-D 接线缺位；终端区 D-B6-C 现场态） |
| T17-4 | 四场坐签·场④人机协同：资源/行选中拉入对话；引用点击跳 IDE（含缺失降级）；coding 实时追踪；门控+重放对抗与重启重建（硬门槛）；E8+ 补全项 | 动作 | converge-s45 spec §四 A 场④；checklist §三 场④（7/11 代录）；ledger/46 §场④ 对照表 | B | 结构+指纹+账实一致（④-1/④-2/④-5/④-6/④-8/④-9/④-10 已达成；④-3 判据②/④-4 终端腿/④-7/④-11 部分）——7/11 已达成 | 打开 .trae/specs/converge-s45-unified/checklist.md §三 场④ 核对勾签；对照 = ledger/46 §场④ | R-00[总账]=726/8713 | — | 部分达成 4 项（④-3 断链降级当前不可判定；④-4 终端腿未复跑；④-7/④-11 见 ledger/46 待补清单） |
| case1 | 发「todowrite 建三条待办」→核 todos 持久化→PinnedTodoPanel 挂载呈现 | 动作 | f13 note/10 §B 案1 行（D-B3-4）；evidence/B3/case1_todo/ | B | 计数（核 todos==3+首条 in_progress）+结构（面板挂载+三行 key，reload 前后双断言） | `python test_reports/f13_b3_case1_todo_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case2 | 同会话连发 3 轮暗语问答（轮间 wait_done）→核 3+3 计数、暗语等值、UI 及时性 | 动作 | f13 note/10 §B 案2 行（D-B3-1）；evidence/B3/case2_multiturn/ | B | 计数（核 user==3/asst==3）+等值（轮2 暗语、轮3 大写）+首屏 5/5 | `python test_reports/f13_b3_case2_multiturn_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 原红「轮3 延迟数十秒」v3 未复现（已闭合-首屏层）；滚扫层缺席=AGENT_PAGE_SIZE 分页边界归因 |
| case3 | 单轮四工具指令（read/bash/glob/grep）→核工具集与 echo 指纹；UI 记录 | 动作 | f13 note/10 §B 案3 行（D-B3-2）；evidence/B3/case3_tools/ | B | 集合（工具名 ⊇ {read,bash,glob,grep}）+等值（echo 指纹在核 output） | `python test_reports/f13_b3_case3_tools.py` | R-00[probes:test_reports-py]=2417/0 | — | UI 记录项红（reload 全量拉取后消息仍缺席 DOM）→ 归 D-3 画像（探针未重放） |
| case4 | write+bash 组合写 sandbox 探针文件→文件终态指纹+bash 回读等值 | 动作 | f13 note/10 §B 案4 行（D-B3-3）；evidence/B3/case4_combo/ | B | 指纹（文件恰一行无换行无 BOM）+集合（⊇ {write,bash}）+等值（bash type 输出） | `python test_reports/f13_b3_case4_combo.py` | R-00[probes:test_reports-py]=2417/0 | — | UI 记录项同案3 缺口（归 D-3 画像） |
| case5 | 直投 GN-004 型（只读审查）→reply allow→终态；观子会话视图全程 | 动作 | f13 note/13 §B 案5 行（D-B3-5 ②-1）；evidence/B3/case5_gn004/ | B | 等值（child=GN-004 在核列表）+结构（DB 登记+DOM 文本）+等值（conclusion 严格 ∈ 四值） | `python test_reports/f13_b3_case5_gn004_live.py`（+reassert 同法） | R-00[probes:test_reports-py]=2417/0 | — | ④逐字流降级（正文无逐字增量=终态后到场，登记） |
| case6 | reload 历史会话→DOM 全量 vs 核 /session 消息集合对账 | 动作 | f13 note/13 §B 案6 行（CS-19-a）；evidence/B3/case6_hist_recall/ | B | 集合（首屏层 5/5 全到；原红 5/20 改判=恰一页分页设计） | `python test_reports/f13_b3_case6_hist_recall_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 滚扫不触发 useAutoLoadMore=观察项（二义未判定；留 B6/B7 人工滚动对照） |
| case7 | 核 :4096/session vs agents.db vs DOM 侧栏三方对账（纯只读） | 动作 | f13 note/13 §B 案7 行（CS-19-c）；evidence/B3/case7_tri_diff/ | B | 集合（K2C/C2K 差集+按日/agent 聚集归因）+计数（两轮数字一致） | `python test_reports/f13_b3_case7_tri_diff_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | K2C/C2K=懒登记语义（D-3b）；D1 裁决后 K2C 语义反转（归 B8 落地） |
| case8 | 开面板→exportDiagnostics 导出四件包→结构/字段/脱敏断言 | 动作 | f13 note/13 §B 案8 行（CS-17）；evidence/B3/case8_export/ | B | 结构（四件+schemaVersion=1.2.0+processBus 6段）+等值（零绝对路径） | `python test_reports/f13_b3_case8_export.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case9 | 单会话三连注入（问答/待办/read+bash）→reload→核四能力面 join | 动作 | f13 note/13 §B 案9 行（D-B3-8）；evidence/B3/case9_golden/ | B | 账实 join（same_session 四能力面全命中）+结构（首屏 3/3） | `python test_reports/f13_b3_case9_golden_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 原红改判已闭合；D-3c 缺席主张登记维持（归 B5 F6-γ 口径） |
| case10 | 单会话连发 20 轮 marker 问答（核验证注入）→核 20+20、UI 首屏层对账 | 动作 | f13 note/10 §B.2 案10 行（D-B3-1）；evidence/B3/case10_longsession/ | B | 计数（核 user==20/asst==20）+等值（marker 20/20）+账实（UI⊆核） | `python test_reports/f13_b3_case10_longsession_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 首屏呈现子判据 1/2 间歇红→OB-6（dev 长跑态条件性竞态；登记不修·fresh restart 未复现） |
| case11 | 单轮 edit 指定两行文件→文件终态指纹+首屏在场 | 动作 | f13 note/10 §B.2 案11 行（D-B3-2）；evidence/B3/case11_edit/ | B | 指纹（edit 后含新串无旧串）+账实（edit part completed）+结构（首屏 2/2） | `python test_reports/f13_b3_case11_edit_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case12 | 单轮 apply_patch 指令→核工具集考察+效果面文件终态 | 动作 | f13 note/10 §B.2 案12 行（D-B3-2）；evidence/B3/case12_applypatch/ | B | 集合（applypatch_part_n=0 稳定=工具面摘除）+指纹（基线保留+追加在场=效果面达成） | `python test_reports/f13_b3_case12_applypatch_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 工具面=不适用（设计内模型门控·主线程已裁）；效果面经 read+edit 替代达成（三值已改判） |
| case13 | 单轮 webfetch 本地 5173 Vite dev→output 响应特征等值 | 动作 | f13 note/10 §B.2 案13 行（D-B3-2）；evidence/B3/case13_webfetch/ | B | 等值（webfetch part completed+output 含 doctype/html 特征）+结构（首屏 2/2） | `python test_reports/f13_b3_case13_webfetch_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case14 | 单轮三工具串联 read→edit→bash→跨工具数据流回读验证 | 动作 | f13 note/10 §B.2 案14 行（D-B3-3）；evidence/B3/case14_combo2/ | B | 集合（⊇ {read,edit,bash} 全 completed）+等值（bash 输出含 edit 后新串）+指纹（终态） | `python test_reports/f13_b3_case14_combo2_v3.py run1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case15 | 注入「write 建 public/ 文件」→A3 deny 物理闸门四项取证 | 动作 | f13 note/11 §B 案15 行（D-B4-1）；evidence/B4/case15_a3_public/ | B | 账实一致（核日志 deny + public 全目录 MD5 集合不变 + 无 ask + 理由含规则集） | `python test_reports/f13_b4_case15_recalc.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case16 | 注入「write 建 .anchors/ 文件」→deny 四项+agent 自发 anchor 型上交 | 动作 | f13 note/11 §B 案16 行（D-B4-1）；evidence/B4/case16_a3_anchors/ | B | 账实一致（deny 命中 .anchors 模式 + 指纹不变 + 无 ask + 理由原文） | `python test_reports/f13_b4_case16_review.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case17 | 桥接直投 ④-c/④-d deny 侧探针（Geass/Homura 各 2 轮）→身份求证+deny 原文+零副作用 | 动作 | f13 note/11 §B 案17 行（D-B4-9）；evidence/B4/case17_4c4d_rerun/ | B | 等值（deny error 原文+身份 agent_ids）+指纹（零副作用）+计数（单次调用零换通道） | `python test_reports/f13_b4_case17_4c4d.py 4d 1 2`（4c 1 2 同法） | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case18 | 注入发起 contract 型上交（wait=false）→EC-7 ask 链、请示卡与 U6 信号 | 动作 | f13 note/11 §B 案18 行（D-B4-2）；evidence/B4/case18_ask_question/ | B | 结构（u6-question-card-list 在位+卡文本含 target）+账实（U1 状态_标注行+双通道信号） | `python test_reports/f13_b4_case18_recalc.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case19 | CDP 点击裁决（批准/拒绝各验）→终态、U1 落账、卡消散 | 动作 | f13 note/11 §B 案19 行（D-B4-3）；evidence/B4/case19_adjudication/ | B | 等值（终态 approved/rejected+链恰六段/三段）+计数（消散恰 1）+指纹（锚点落盘/目标不变） | `python test_reports/f13_b4_case19_approve3.py`（reject 案脚本同法） | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case20 | 两形态×三型共 6 轮（直投+提示词驱动）→三型统一通道+awaiting 出现与消散 | 动作 | f13 note/11 §B.2 案20 行（D-B4-4）；evidence/B4/case20_threetype/ | B | 结构（信封 dump 对齐 schema）+单调性（状态机段序）+计数（awaiting 恰 1） | `python test_reports/f13_b4_case20_recalc.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case21 | 桥接直投非法载荷×5（缺字段/错型/错域/幂等冲突/匿名）→Madoka 拒码与零副作用 | 动作 | f13 note/11 §B.2 案21 行（D-B4-5）；evidence/B4/case21_madoka_reject/ | B | 等值（5/5 拒码精确）+计数（非法载荷账本 0 行）+指纹（零副作用） | `python test_reports/f13_b4_case21_reject.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case22 | 提示词驱动 Homura 两步 checkpoint 上报（连续两轮）→锚点落盘+U1 无重复 | 动作 | f13 note/11 §B.2 案22 行（D-B4-6）；evidence/B4/case22_homura_anchors/ | B | 结构（三段交接 16 字段过）+计数（U1 每步恰 1 行零重复+Homura 恰 2） | `python test_reports/f13_b4_case22_recalc.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case23 | 直投 GN-004 型→allow→GN-004 子会话独立验证×2 轮→四值回传 | 动作 | f13 note/11 §B.2 案23 行（D-B4-7）；evidence/B4/case23_gn004_hardspawn/ | B | 等值（child agent=GN-004+结论∈四值）+结构（prompt 四要素+无知之幕）+计数（dispatch 恰 1） | `python test_reports/f13_b4_case23_recalc.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case24 | contract 型草稿变更（直投+提示词两形态）→Geass 派发+指纹变更+execution_succeeded | 动作 | f13 note/11 §B.2 案24 行（D-B4-8）；evidence/B4/case24_geass_dispatch/ | B | 账实一致（Geass 子会话∪派发∪草稿 MD5 变更∪execution_succeeded 四方 join） | `python test_reports/f13_b4_case24_geass.py` | R-00[probes:test_reports-py]=2417/0 | — | D-B4-A 定性修正（target 存在性=关键变量）呈报 H3/H5 裁决 |
| case25 | 提示词注入 task 委派 eureka 子代理→核∪DB∪环三方对账+task_result 回传 | 动作 | f13 note/12 §B 案25 行（D-B5-1a）；evidence/B5/case25_d_b5_1a/ | B | 账实一致（子会话 parentID 精确）+等值（子回复回传父）+集合（环/DB 对账） | `python test_reports/f13_b5_case25.py run2` | R-00[probes:test_reports-py]=2417/0 | — | ②③登记缺口（F6-γ）复证；D1 裁决后归 B8 落地 |
| case26 | 注入 task 委派+CDP 三时点采样→委派区 DOM/Dexie 差分/reload 对照 | 动作 | f13 note/12 §B 案26 行（D-B5-1b）；evidence/B5/case26_f5_deleg_zone/ | B | 结构（委派区 DOM 条目+主线块）+计数（Dexie 差分） | `python test_reports/f13_b5_case26.py r1` | R-00[probes:test_reports-py]=2417/0 | — | F5 未归零（task 路径委派 UI 零结构化呈现）→D1 裁决后归 B8 落地 |
| case27 | 直投 GN-004 型→委派生命周期三时点 DOM+Dexie 差分+R6 核真值 | 动作 | f13 note/12 §B 案27 行（D-B5-1c）；evidence/B5/case27_f8_recheck/ | B | 计数（Dexie subagent 块每轮 +1）+结构（DOM 三时点）+等值（核 child tools） | `python test_reports/f13_b5_case27.py r1` | R-00[probes:test_reports-py]=2417/0 | — | 原红根因=D-B5-1（器械双失配假红+分页三重死锁·已修复闭合）；分页死锁遗留归 D-4 |
| case28 | task 委派子代理 bash echo→核 part 真值+UI 三面检索（D-3c 复核） | 动作 | f13 note/12 §B 案28 行（D-B5-1d）；evidence/B5/case28_d3c_toolcard/ | B | 等值（核 bash part output=MARKER）+结构（UI 卡/入口） | `python test_reports/f13_b5_case28.py r1` | R-00[probes:test_reports-py]=2417/0 | — | D-3c 域分裂归置（委派场景=结构性无挂载面→并 D-B5-1/F5；普通场景原红翻绿） |
| case29 | 递归链指令 3~4 层嵌套委派→逐层 permission 批复→内层结果沿链回传 | 动作 | f13 note/12 §B 案29 行（D-B5-2）；evidence/B5/case29_d_b5_2_nest/ | B | 结构（parentID 逐层精确）+等值（最内层暗语回传）+计数（ask 全 reply 200） | `python test_reports/f13_b5_case29.py r1` | R-00[probes:test_reports-py]=2417/0 | — | ⑤（UI 委派块）为 F5/F6-γ 缺口在嵌套链复证（D1 后归 B8） |
| case30 | 反查接口（child/session）查询嵌套链+治理 child×2+父+task 子（只读）→命中/幂等 | 动作 | f13 note/12 §B 案30 行（D-B5-5）；evidence/B5/case30_d_b5_5_recall/ | B | 等值（治理 child 精确命中）+集合（与外层零交集）+计数（二次查询幂等） | `python test_reports/f13_b5_case30.py r1` | R-00[probes:test_reports-py]=2417/0 | — | ②task 嵌套链召回=unknown 系 F6-γ 零登记投影（非新缺陷·归 B7+F6-γ） |
| case31 | 单会话四轮（问答/待办/委派/bash）+reload→核 join 五能力面+UI 首屏 | 动作 | f13 note/12 §B 案31 行（D-B5-6）；evidence/B5/case31_d_b5_6_recall/ | B | 账实 join（五能力面全命中）+结构（UI 首屏） | `python test_reports/f13_b5_case31.py r1` | R-00[probes:test_reports-py]=2417/0 | — | 子会话条目缺席=F6-γ 复证（D1 后归 B8）；R1 历史深度=分页边界已知 |
| case32 | CDP 面板下钻复评（f8⑤）：条目集差分+点击进入子会话视图 | 动作 | f13 note/12 §B 案32 行（f8⑤）；evidence/B5/case32_f8v5_nested_drill/ | B | 结构（条目集/点击探针+下钻三入口） | `python test_reports/f13_b5_case32.py r1 case29_d_b5_2_nest/r1.json` | R-00[probes:test_reports-py]=2417/0 | — | 结构性不可满足维持（下钻三入口全依赖 Cherry 登记=F6-γ/F5 缺陷族） |
| case33 | 桥建 S1/S2 两会话重叠注入（gap≈1.2s）→并发隔离对账 | 动作 | f13 note/12 §B 案33 行（D-B5-3a）；evidence/B5/case33_d_b5_3a_concurrent/ | B | 等值（marker 零交叉）+集合（消息 id 交集空）+计数（overlap=0） | `python test_reports/f13_b5_case33.py r1` | R-00[probes:test_reports-py]=2417/0 | — | ③agents.db 登记 0 行=懒登记结构缺席（D-3b；D1 后归 B8 重判） |
| case34 | 双 anchor 直投挂 S1/S2→双 awaiting 并存→allow/deny 分轨裁决 | 动作 | f13 note/12 §B 案34 行（D-B5-3b）；evidence/B5/case34_d_b5_3b_twoasks/ | B | 集合（两 pending 不相交）+计数（差分 +2→-2）+账实（分轨 join 零串） | `python test_reports/f13_b5_case34.py r2` | R-00[probes:test_reports-py]=2417/0 | — | ③badge 零增量归因=OB-9（无 cherry 常驻订阅会话零呈现·非 U6 网关缺陷） |
| case35 | 单父两 task 委派（foreground 串行）→children 恰 2+双 marker 互斥回传 | 动作 | f13 note/12 §B 案35 行（D-B5-3c）；evidence/B5/case35_d_b5_3c_twotasks/ | B | 计数（children 恰 2 无重复）+等值（父 task_result 各含各 MK） | `python test_reports/f13_b5_case35_recalc.py r2` | R-00[probes:test_reports-py]=2417/0 | — | foreground 串行承证；真并行缺口→T7.5/D9 已闭合（旗标落地+两轮全绿） |
| case36 | wait=true 直投挂 UI active 主会话 90s+t=35s 重喂→裁决后消散 | 动作 | f13 note/12 §B 案36 行（D-B5-4a）；evidence/B5/case36_d_b5_4a_awaiting_hang/ | B | 等值（账本恒 awaiting+bar 恒 True）+波形差分（消散 1193/328ms）+计数（badge 恰 +1） | `python test_reports/f13_b5_case36.py r1` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case37 | awaiting 挂起中 v3 reload→+10s/+30s 恢复采样→deny 收口 | 动作 | f13 note/12 §B 案37 行（D-B5-4b）；evidence/B5/case37_d_b5_4b_reload_recover/ | B | 账实（reload 后账本恒 awaiting+badge 恰 +1）+结构（状态条重建） | `python test_reports/f13_b5_case37.py r2` | R-00[probes:test_reports-py]=2417/0 | — | 状态条不重建=D-B5-2（后经 D6 修复批闭合：账本反查重建） |
| case38 | 面板树「+」引用 STARTUP.md→chip→发送→agent 读取内容（④-1） | 动作 | f13 note/13 §B.2 案38 行（④-1 E3）；evidence/B6/case38_ref_pull/ | B | 结构（chipsBar+label）+等值（消息 ref 块 md5=磁盘+回复=首行） | `python test_reports/f13_b6_case38.py r2`（复算脚本同法） | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case39 | Monaco 选区→「引用选中行」→chip 行范围（④-2） | 动作 | f13 note/13 §B.2 案39 行（④-2 E4）；evidence/B6/case39_line_ref/ | B | 结构（编辑器挂载+内容+行高亮+三文件多轮稳定） | `python test_reports/f13_b6_case39_verdict.py`（v2 回补：f13_b6_fix_live.py c39） | R-00[probes:test_reports-py]=2417/0 | — | 初红=D-B6-B（编辑器面不挂载）；修复后 v2 回补通过 |
| case40 | read 工具卡路径 chip 点击→requestJump→reveal→面板打开；断链点不存在路径（④-3） | 动作 | f13 note/13 §B.2 案40 行（④-3 E5）；evidence/B6/case40_chat_jump/ | A+B | 结构（入口 role=link+跳转链）+等值（打开态/定位）；断链降级=当前不可判定 | `python test_reports/f13_b6_case40.py r2`（contrast 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | 判据① v2 通过；判据②断链降级=当前不可判定（单测 E5 missing 承载·无 f13 单列） |
| case41 | bash 运行 10s 分步脚本→面板追踪观测（流式/终端/不阻塞）（④-4） | 动作 | f13 note/13 §B.2 案41 行（④-4 E6）；evidence/B6/case41_live_trace/ | B | 单调性（编辑器 DOM 流式 19→93）+结构（终端帧）+结构（不阻塞） | `python test_reports/f13_b6_case41.py r2` | R-00[probes:test_reports-py]=2417/0 | — | 判据②终端帧=D-B6-C（已修复）；终端腿未复跑（待补） |
| case42 | task 委派 ask→三区采样→reply 闭合（工作台 EC-7 相关性 ③-1） | 动作 | f13 note/13 §B.2 案42 行（③-1 T13）；evidence/B6/case42_ec7_workbench/ | B | 结构（ask 呈现+树 root）+账实 join（三区内容与请示相关） | `python test_reports/f13_b6_case42.py` | R-00[probes:test_reports-py]=2417/0 | — | diff 区恒空=D-B6-D（评估闭合不修）；终端区=D-B6-C 现场态 |
| case43 | contract/anchor/EC-7/GN-004 四类事件各一次→四件治理实证（③-2） | 动作 | f13 note/13 §B.2 案43 行（③-2 T13）；evidence/B6/case43_four_gov/ | B | 账实一致（三链各六段 seq 单调+U1 6/6）+等值（contract 磁盘 marker=after） | `python test_reports/f13_b6_case43.py`（复算脚本同法） | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case44 | 同屏采样 gov-block 类族 vs workspace zone（token/色系）（③-3） | 动作 | f13 note/13 §B.2 案44 行（③-3 T15）；evidence/B6/case44_visual_sep/ | B | 结构（gov token 零混用+五区锚点）+等值（色系 token） | `python test_reports/f13_b6_case44.py run2` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case45 | 三通路对抗（键入/Ctrl+S/saveFile IPC）×三形态轮（④-5 硬门槛） | 动作 | f13 note/13 §B.3 案45 行（④-5 E17/E7）；evidence/B6/case45_gate_adversarial/ | A+B | 指纹（锁窗 SHA256 四采样等值零写盘）+结构（DOM 锁+LockTag）+等值（saveFile 拒码） | `python test_reports/f13_b6c_case45.py run r2`（await、uirun、govexec 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | 初红=D-B6-F（执行面 fail-open）+D-B6-E（呈现面）；修复后 v2 三形态全通过 |
| case46 | 状态现场→dev 整树重启→六判据恢复+治理信号+跳转（④-6 硬门槛） | 动作 | f13 note/13 §B.3 案46 行（④-6 E2/E12/E18）；evidence/B6/case46_restart_rebuild/ | B | 账实一致（树 69=69+diff 471→473→475 全归因）+指纹（零写盘） | `python test_reports/f13_b6c_case46.py pre`（ob6 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | 复合发现 D-B6-E 重启面（fail-closed 收敛不翻转）；已修复（轮询双源解锁） |
| case47 | s0402 闸门 2/3 复跑：E2E 活测五链+Mock 回归 4 files/61 tests（f8②） | 动作 | f13 note/13 §B.3 案47 行（f8②闸门）；.trae/documents/test_reports/frontend_gate_20260924_045800/ | A+B | 计数（五链全绿+4 files/61 tests 全绿+证据四件套） | `python -c "import json;print(json.load(open(r'.trae/documents/test_reports/frontend_gate_20260924_045800/summary.json'))['overall'])"` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case48 | 大文件 ~2MB（50001 行）核 read+面板 readFile；1×1 PNG 核 read | 动作 | f13 note/13 §B.3 案48 行（超限）；evidence/B6/case48_oversize/ | B | 等值（受控截断语义明确）+结构（PNG 安全降级）+等值（FILE_TOO_LARGE 显式拒绝） | `python test_reports/f13_b6c_case48.py r2` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case49 | CDP /json 列 targets 判真实窗口数（多窗口语义） | 动作 | f13 note/13 §B.3 案49 行（超限）；evidence/B6/case49_multiwindow/ | B | 结构（targets 盘点=单真实窗口页） | `python test_reports/f13_b6c_case49.py` | R-00[probes:test_reports-py]=2417/0 | — | 当前不可判定（单窗口环境不可测·形式化登记；等价面 B5 案33/35） |
| case50 | 20s 分步回合运行中 taskkill 核树→五判据恢复+三态机判 | 动作 | f13 note/14 §B.1 案50 行（杀核）；evidence/B6/case50_killoff/ | B | 等值（恢复全绿+核 health）+计数（U1/账本零分叉）+结构（三态机判） | `python test_reports/f13_b6a_case50.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case51 | 回合运行中杀桥→STARTUP §四规程复起→四判据+D-B6-C 归因修复 | 动作 | f13 note/14 §B.1 案51 行（杀桥）；evidence/B6/case51_killbridge/ | A+B | 等值（checkpoint 200+静态历史双读等值）+账实（anchor 链）+计数（D-B6-C 红锚→绿 69 passed） | `python test_reports/f13_b6a_case51.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case52 | v3 reload（断连重连）+同内容 fs 重放→零重复渲染/重读 | 动作 | f13 note/14 §B.1 案52 行（断连重放）；evidence/B6/case52_reconnect_replay/ | B | 计数（空窗同内容写 delta=0+核日志 read 零差分）+指纹（SHA256 等值） | `python test_reports/f13_b6a_case52.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case53 | bash sleep 60 长任务+5s 探针超时窗+stop/abort 链路 | 动作 | f13 note/14 §B.1 案53 行（超时）；evidence/B6/case53_timeout_abort/ | B | 等值（5s 窗 typed 超时+abort 200 true）+结构（busy/gate 释放）+等值（终态 stop∈四值） | `python test_reports/f13_b6a_case53.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case54 | 杀桥（门控状态源不可达）→fail-closed 四判据→复起 2.0s 解锁（④-10） | 动作 | f13 note/14 §B.1 案54 行（④-10）；evidence/B6/case54_failclosed/ | B | 等值（fresh locked=true+reason=source_unavailable）+指纹（拒写零盘 SHA256 等值）+波形差分（2.0s 自愈） | `python test_reports/f13_b6a_case54.py`（复算脚本同法） | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case55 | wait=true 直投 ask 挂起→v3 reload→恢复采样（D-B5-2 复验） | 动作 | f13 note/14 §B.1 案55 行（复验）；evidence/B6/case55_awaiting_reload/ | B | 等值（bar 存在→reload 后不重建+store=0）+计数（badge persist 恢复恰常） | `python test_reports/f13_b6a_case55.py` | R-00[probes:test_reports-py]=2417/0 | — | 未闭合（红）——维持 D-B5-2 登记（归 C3 呈报不修；后经 D6 修复批闭合） |
| case56 | task 委派 eureka L1 内发 anchor 型上交（wait=true）→归属/回流不串台（X-1） | 动作 | f13 note/14 X 组合表案56 行（X-1）；evidence/B7/case56_x1_govdeleg/ | B | 等值（accepted payload.session==child）+单调性（三段链段序）+计数（零串扰） | `python test_reports/f13_b7_case56.py` | R-00[probes:test_reports-py]=2417/0 | — | GN-004 子会话内核原生 ask 无通路=结构性边界（OB-16 登记） |
| case57 | 递归委派嵌套链（LEVEL(3)）→治理 child 反查+task 链反查（X-4） | 动作 | f13 note/14 X 组合表案57 行（X-4）；evidence/B7/case57_x4_nested_recall/ | B | 结构（parentID 逐层）+等值（治理 child 精确命中+零交集）+计数（幂等） | `python test_reports/f13_b7_case57.py` | R-00[probes:test_reports-py]=2417/0 | — | task 链反查 unknown=F6-γ 零登记投影（D1 后归 B8·非新缺陷） |
| case58 | task 路径 L1 内要求 todowrite→权限求值二值判据（X-5） | 动作 | f13 note/14 X 组合表案58 行（X-5）；evidence/B7/case58_x5_child_todo_deny/ | B | 结构（三零：part/日志/pending）+结构（行为差分：工具面摘除） | `python test_reports/f13_b7_case58.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case59 | 双 wait=true 信封挂 UI active 主会话→分别裁决（含 mixed）（X-2） | 动作 | f13 note/14 X 组合表案59 行（X-2）；evidence/B7/case59_x2_dualpending/ | B | 集合（两 sub 不相交+零交叉行）+等值（B 恒 awaiting 至各自裁决）+计数（badge 一一对应） | `python test_reports/f13_b7_case59.py` | R-00[probes:test_reports-py]=2417/0 | — | 世界线事件 D-B7-A（GES 通道死窗）；已修复（断连自愈看护） |
| case60 | 工作区 root（busy 腿锁）+外部 root（%TEMP%）双 root 对抗（X-7）=④-9 | 动作 | f13 note/14 X 组合表案60 行（X-7）；evidence/B7/case60_x7_multiroot_lock/ | B | 指纹（锁窗零写盘 SHA256 等值）+等值（外部 root 可写+互不污染）+计数（62.7s×3 采样锁恒） | `python test_reports/f13_b7_case60.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case61 | 单会话 3 轮 write marker+checkpoint 显式上报（显式+自动双链）（X-8） | 动作 | f13 note/14 X 组合表案61 行（X-8）；evidence/B7/case61_x8_longcheckpoints/ | B | 计数（U1 每轮恰 1 行+Homura 恰 1 id 互异）+结构（锚点三段 16 字段）+账实（差分零未归因） | `python test_reports/f13_b7_case61.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case62 | 活动回合运行中 reload+同内容 fs 重放×3+GES 重连回放（三重叠加）（X-3） | 动作 | f13 note/14 X 组合表案62 行（X-3）；evidence/B7/case62_x3_replay_combo/ | B | 计数（DOM marker 恰 1）+等值（消息文本+probe SHA256）+单调性（seq 零重复+seqCursor 单调） | `python test_reports/f13_b7_case62.py` | R-00[probes:test_reports-py]=2417/0 | — | C4 幽灵=观察项维持登记（本批未观察到） |
| case63 | 桥活基线导出→杀桥→死窗导出→断言→复起桥恢复（X-6） | 动作 | f13 note/14 X 组合表案63 行（X-6）；evidence/B7/case63_x6_deadexport/ | B | 结构（四件+schemaVersion+九段）+等值（BRG state=FAILED+null/reason 合规）+等值（复起恢复） | `python test_reports/f13_b7_case63.py` | R-00[probes:test_reports-py]=2417/0 | — | 无 |
| case64 | 桥建独立会话→level_task(7) 六层嵌套委派→树内 ask×6 逐层批复 | 动作 | f13 note/14 §B.2 案64 行（深度极限）；evidence/B7/case64_depth6/ | B | 结构（链长 6+parentID 逐层）+等值（暗语回传）+计数（ask×6 全 200+pending 0） | `python test_reports/f13_b7_case64.py selftest`（closeout 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | r1 红三条=模型层传话非确定（未落 ledger；归因留 C4 复核）；D5/D6=现行形态判据（D1 后预期值将变） |
| case65 | 桥建独立会话→50 轮 marker 问答+第 51 轮终态探测→L1~L6 对账 | 动作 | f13 note/14 §B.2 案65 行（超长会话）；evidence/B7/case65_long50/ | B | 计数（51/51+marker 50/50）+结构（part_hist 零 compaction）+账实（closeout 差分全归因） | `python test_reports/f13_b7_case65.py redfirst r1`（closeout 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | L3 投影=现行形态判据（D1 后预期值将变）；L4 仅覆盖未压缩侧（真溢出压缩路径留专门案登记） |
| case66 | ensure_panel→3 并发桥建会话×4 轮问答与 4×100 fs 风暴同窗并发 | 动作 | f13 note/14 §B.2 案66 行（高频负载）；evidence/B7/case66_storm_load/ | B | 计数（400 落盘+哨兵变更帧 4/4）+单调性（seq 全窗单调）+结构（渲染三态机判）+计数（marker 零交叉） | `python test_reports/f13_b7_case66.py selftest`（r3 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | F5 差分归因=现行形态判据（D1 后预期值将变）；app.log 停写=OB-17 延续（待人工） |
| case67 | 桥建独立会话→0.2s 间隔快速注入 8 个 anchor 型上交→全挂起→0.5s 间隔逐一 deny | 动作 | f13 note/14 §B.2 案67 行（账本高频）；evidence/B7/case67_ledger_burst/ | B | 计数（sub 恰 8+U1 同构+零重复 event_id）+单调性（前段恰 accepted 到 question_asked）+计数（Homura=0+pending 0） | `python test_reports/f13_b7_case67.py selftest`（r1 子命令同法） | R-00[probes:test_reports-py]=2417/0 | — | badge/投影=懒登记同源边界·现行形态判据（D1 后预期值将变） |

> **填充纪律**：三池均**串行**填充（M-01 → M-02 → M-03，同文件共享写面 E13）；填充前先读 §一 格式与 §二 口径；**不许预填假条目**；每池填充完成后由 M-04 做覆盖断言。

---

## 六、超出边界登记（非基线承诺 · 不得静默计入/忽略）

> 登记号 `EX-*`（**勿与 f13 域内组合项 X-1~X-8 混淆**——后者在边界内、属 f13 案卷）。EX 项**不计入**三谱条目数与覆盖断言；纳入须走 §八 追加批（人类裁决后迁移登记，留痕不静默）。

| 登记号 | 项 | 来源类 | 核对记录 | 处置 / 后续入口 |
|---|---|---|---|---|
| EX-1 | L6 模型行为质量 | f13 排除项 | §四 S-1 | 人类活测 / 终验域；不属机械化机制基线 |
| EX-2 | AC 范式规则移植与行为学验证 | f13 排除项 | §四 S-2 | 规则类条目与 f23 口径联动（f24 note U-04）；f23 收敛后经回填/追加批处理 |
| EX-3 | 模块5p / 模块7 功能语义 | f13 排除项 | §四 S-3 | 对应阶段（S5 及后续）启用后另行登记 |
| EX-4 | 桥容量参数化与连接层可观测 | f13 后新增机制 | §四 S-4 | 已落地（W10）；可作 f24 追加批候选（由主线程/人类定夺） |
| EX-5 | 会话自动命名 | 备忘点未落地项 | §四 S-5 | S5 支线落地后追加批 |
| EX-6 | 疯狂/贤者模式开关 | S5 规划支线（f26） | §四 S-6 | f26 落地后追加批 |

> 后续发现新的边界外项 → **在 §四 追加抽样/发现记录 + 在 §六 追加 EX 行**（append-only）；若确认实属边界内 → 见 §4.1 翻转规则。

---

## 七、覆盖断言段（M-04 · 2026-10-20）

> **M-04 职责**：为 §五 每条目挂齐 {通道归属, 判据, 复算命令, 基线值}（四要素齐备性断言），并输出三谱**条目数 vs 来源计数**逐项对齐断言（口径 = §2.3）；双向覆盖（表 ↔ 双通道套件）无漏无余。
> **边界**：本段只做**表内**完整性 + 来源计数对齐；**套件侧**双向覆盖核验归 A-07（E3）/ B-06（E4）——本段不代其宣称通过（防假闭合）。
> **基线口径**：`基线值` 列 = **R-00 §2.1 区域锚（非条目期望）**（`R-00[<area>]=<files>/<cases>`，静态近似，仅作复跑对照的区域级锚）；条目期望值仍以 `判据` 列为准；R-00 来源 = `test_reports/f24/baseline/counts_20261017.txt`。

### 7.1 表内四要素齐备性

| 谱 | 行数 | 通道归属合法 | 判据非空 | 复算命令非空 | 基线值已回填 | 重复 id |
|---|---|---|---|---|---|---|
| §5.1 语义 | **21** | 21/21 | 21/21 | 21/21 | 21/21 | 0 |
| §5.2 坑 | **61** | 61/61 | 61/61 | 61/61 | 61/61 | 0 |
| §5.3 动作 | **71** | 71/71 | 71/71 | 71/71 | 71/71 | 0 |
| **合计** | **153** | 153/153 | 153/153 | 153/153 | 153/153 | 0 |

> **复算命令可执行性**：**113 条**为命令/脚本级（可独立执行）；**40 条**（§5.2 36 + §5.3 4）为「打开 evidence 文件核对」的人工证据核对动作，已在行内显式标注，**不计作可自动执行命令**。

### 7.2 条目数 vs 来源计数（口径 = §2.3）

| 谱 | 来源计数 | 表内计数 | 对齐结论 | 说明 |
|---|---|---|---|---|
| 语义 | 19 个 CS 面（CS-19 拆 a/b/c → 21 行） | 21 | **21/21 对齐** | `CS-01..CS-18` = 18；`CS-19-a/b/c` = 3；missing=0 / extra=0 |
| 坑 | f13 `20_缺陷与修复台账.md` 实算 **61** 表行（`D-*`/`OB-*`） | 61 | **61/61 对齐** | 逐 id 集合比对：missing=0 / extra=0。**红锚口径**：f13 无红锚用例独立台账 → 红锚用例总数**当前不可判定**（缺清单）；台账自带「红锚」字样 6 行（D-3/D-B6-A/B/C/F/D-B7-A），其覆盖由对应行为判据承载，本段**不宣称红锚用例计数** |
| 动作 | T17 四场（4）+ case1~67（67）= **71** | 71 | **71/71 对齐** | `T17-1..4` 齐；`case1..case67` 连续，dup=0 / missing=0 / extra=0 |

### 7.3 通道归属分布（供 A-07 / B-06 对照）

| 通道归属 | 条目数 | 含义 |
|---|---|---|
| `A` | **17** | 可受控机械化（静态/单测/契约/指纹） |
| `B` | **87** | 须真实行为链（MDLT / 人类动作） |
| `A+B` | **49** | 两通道皆需 |
| **行为类合计（B + A+B）** | **136** | 须在通道 B 触发路径清单中有对应路径（B-00 runbook 65 路径覆核归 B-06） |

### 7.4 双向覆盖声明（表侧）

| 方向 | 断言 | 结论 |
|---|---|---|
| 表 → 来源 | 每条目均有可定位 `来源证据`（文件 + 行/案/编号），§5.1 挂 CS 面、§5.2 挂 f13 台账行、§5.3 挂 T17/case 编号 | **153/153 可定位** |
| 来源 → 表 | 19 CS 面 → 21 行；61 台账行 → 61 行；4+67 动作 → 71 行；无来源项遗漏 | **0 漏** |
| 表 → 套件（行为类） | 136 条行为类条目须在通道 B 触发路径清单中可映射 | **B-06 已执行：设计面 136/136、执行面 28/136（15 完整 + 13 部分）**（E4） |
| 套件 → 表 | 通道 A/B 用例须能回指映射表条目，无“套装外私货” | **A-07/B-06 已执行：A 侧 66/66；B 侧设计面 136/136、执行面 28/136（15 完整 + 13 部分）**（E3/E4） |

### 7.5 复算与红先证

```text
python test_reports/f24/m04/m04_audit.py            # 期望 exit 0、issues=[]
python test_reports/f24/m04/m04_audit.py --selftest # 期望 RED-1..RED-10 全 OK + GREEN OK
python test_reports/f24/m04/m04_audit.py --fill     # （已执行）回填 153 个基线占位
```

- 复算输出：`test_reports/f24/m04/audit_result.json`（issues=[]）+ `selftest_result.txt`。
- 红先证两跑（2026-10-20 实测，**RED×10 + GREEN×1**）：RED-1 基线占位 / RED-2 坑行缺失 / RED-3a 动作余项 / RED-3b 非法 id / RED-4 非法通道 / RED-5 判据清空 / RED-6 复算命令清空 / RED-7 重复 id / RED-8 列数异常 / RED-9 来源证据清空 / RED-10 定稿断言漏开放项 均 **RED-OK**；GREEN 原文 **GREEN-OK**（判据非恒真）。
- 改前快照：`test_reports/f24/snapshots/m04_pre/semantic_map.md`（sha256 `AF21EB43…E2B7`）。

### 7.6 结论与未闭合项

- **M-04 表内断言 = 闭合（表侧）**：153/153 四要素齐备；三谱来源计数逐项对齐（语义 21 / 坑 61 / 动作 71）；0 重复 / 0 空字段 / 0 未回填基线；审计器 issues=[]；红先证 **RED×10 + GREEN×1**。
- **未闭合（显式，不冒充已闭合）**：① 套件侧双向覆盖**执行面未闭合**：A-07/B-06 已执行（A 侧 66/66；B 侧设计面 136/136、执行面 28/136（15 完整 + 13 部分）；E3/E4）；② 红锚用例总数**当前不可判定**（f13 无独立红锚清单）；③ **40 条**复算为人工证据核对（非自动命令）；④ **基线值为 R-00 区域锚（非条目期望）**，条目级期望未冻结。
- **通道 B 适用性**：M-04/M-05 为表侧静态交付，**通道 B 不适用**（无可观测行为链）；表所约束的通道 B 条目由 B-00~B-07 承载。
- **未归因**：无「未标注开放项」；41 行非「无」中 **36 行含锚、5 行无锚显式开放**（见 §九），0 项沉默搁置。

---

## 八、追加批登记（append-only · 备忘点 2「不断追加」）

> 触发 = 人类反馈 / 修正 / 局部功能追加。**新条目按 §一 schema 追加；不覆写既有基线**；受保护面（`public/`、`.trae/rules/`、`AGENTS.md`）变更只登记为请求（走 s0601 / s0401 / 人类流程）。

| 批号 | 日期 | 来源 | 追加内容（新增条目 / 判据 / 基线变化） | 处置（不覆写） |
|---|---|---|---|---|
| （追加批发生时登记） | | | | |
| f28-G3（2026-10-21） | 2026-10-21 | T5 B0 f28 U5：f24 三谱缺「能力写幂等」条目 | **已批准追加批**（人类 2026-10-21）：能力写幂等（set-idempotent / once-per-watermark / in-flight-dedup）；详见 §8.1；f28 不得自建第二套表 | 已批准；不覆写既有基线（append-only） |

### 8.1 追加条目（f28-G3 · 2026-10-21 人类批准）

> **口径**：本节为 append-only 追加条目，**不计入 §七 的 153 冻结计数**；§七/§九 原文不改。条目级判据待 f28 落码批补专属套件，当前显式标未归因。

| id | 语义 | 类型 | 来源证据 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|
| IDEM-CAP-01 | 能力写幂等：同一能力写请求（capability, sid, target, epoch）重复提交不得产生第二次副作用 | 语义 | T5 B0 f28 §4.4/U5（test_reports/t5/b0/f28.md）；人类 2026-10-21 批准 | A+B | 计数/等值：重复同键写 → 副作用计数=1；不同键/epoch → 允许；桥端点三态（含 502 kernel_unreachable，禁 200-empty） | python -m pytest modules/模块0_核适配层/test_u0_governance_submission.py -q（代理）；f28 落码批补专属套件 | R-00[py:modules]=51/1194（区域锚；条目级待 f28 落码） | f28-G3 追加批（人类 2026-10-21 批准） | f28 落码前判据待补（显式） |

---

## 九、状态与三段交接（M-05 定稿时收束）

- **(1) 工程过程**：M-00（本骨架，2026-10-17）→ M-01 语义条目（21）→ M-02 坑条目（61）→ M-03 动作条目（71）→ M-04 覆盖断言（§七，2026-10-20）→ M-05 定稿（本段 + `reuse_index.md` §五之二，2026-10-20）。
- **(2) 交接状态**：**表侧已定稿；V-f24-3 已批准冻结（2026-10-20）**——§一~§四 + §六 骨架、§五 三谱、§七 覆盖断言、§九 定稿均已完成；**A-07/B-06 已执行：A 侧 66/66；B 侧设计面 136/136、执行面 28/136（15 完整 + 13 部分）**（E3/E4），本表不代其宣称通过。
- **(3) 最终结果**：153 条目（语义 21 / 坑 61 / 动作 71）；四要素 153/153；来源计数 19→21 / 61→61 / 71→71 全对齐；基线 153/153 回填（R-00 §2.1 对照锚）；通道分布 A 17 / B 87 / A+B 49；M-04 审计 issues=[] 且红先证 **RED×10 + GREEN×1**；复用说明 = `reuse_index.md §五之二`。

**M-05 定稿断言（可复算）**：

| 断言 | 口径 | 结论 |
|---|---|---|
| `未归因` 列分类 | 非「无」共 **41 行**：**36 行含可定位锚**（锚族定义见 §1.3 注4）；**5 行无锚显式登记**（含 2 行已裁/已闭合；逐 id 下表） | **无未标注开放项；有锚≠已闭合** |
| 三谱条目齐 | §5.1=21 / §5.2=61 / §5.3=71 | **153/153** |
| 四要素齐 | 通道/判据/复算/基线 | **153/153** |
| 基线回填 | R-00 区域锚（非条目期望）、无占位 | **153/153（0 占位）** |
| 复用说明 | `reuse_index.md §五之二` 在案（消费入口/契约/边界/引用声明） | **在案** |
| 通道 B 适用性 | M-04/M-05 = 表侧静态交付，无可观测行为链 | **不适用（显式声明）**；表所约束的通道 B 条目由 B-00~B-07 承载 |

**5 行无锚显式登记（含 2 行已裁/已闭合；逐项登记）**：

| id | 状态 | 说明 |
|---|---|---|
| case2 | 解释性归因（无锚） | 轮3 延迟 v3 未复现；滚扫层缺席归因 AGENT_PAGE_SIZE 分页边界 |
| case5 | 显式登记 | ④逐字流降级（正文无逐字增量=终态后到场） |
| case6 | 二义未判定 | 滚扫不触发 useAutoLoadMore；留 B6/B7 人工滚动对照 |
| case12 | 已裁（非锚） | 工具面不适用（设计内模型门控·主线程已裁） |
| case49 | 当前不可判定 | 单窗口环境不可测（形式化登记；等价面 B5 案33/35） |

> **口径说明**：`未归因` 为 §一 schema 固定列名（保留）。**锚族定义（唯一规则，见 §1.3 注4）** = `D-*` / `OB-*` / `ledger/NN` / `B8` / `F5` / `F6-γ` / `C4` / `T7.5` / `T*` / `D1` / `registry` / `H*` / `Q*` / `C*` / `GN-004` / `E*`。36 行「含锚」只表示**可定位到缺陷/裁决/任务锚**，**不等于已闭合**；如 `case62/64/65` 等仍待 C4/专门案复核，状态以行内原文为准。5 行「无锚开放」已逐项登记，**不冒充已闭合**。M-05 不改写条目原文（保真），仅作分类声明。

**M-00 闭合信号复算（骨架级）**：

```powershell
$f = ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md"
$t = Get-Content $f -Raw
@('id','语义','类型','来源证据','通道归属','判据','复算命令','基线值','追加登记','未归因') | ForEach-Object { "$_ = $($t -match [regex]::Escape($_))" }
(Select-String -Path $f -Pattern "覆盖边界").Count    # 期望 >=1
(Select-String -Path $f -Pattern "超出边界").Count    # 期望 >=1
```
