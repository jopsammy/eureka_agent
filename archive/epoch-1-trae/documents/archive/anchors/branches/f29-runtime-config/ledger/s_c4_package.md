# S-C4 · f29 WP7/8/9 + CP2/3/4/6 静态设计与裁决包

> **性质**：**静态设计与裁决包**。本文件只给可执行包、判据、缺口、回退与呈裁材料；**不跑 live、不启 dev、不碰共享核/桥、不改产品码、不写 `.eureka` 实体、不写 `current-note.md`**。**不宣称 C11 / CP2 / CP3 / CP4 / CP6 / f29 闭合。**
> **写面**：本文件 + `note.md`（append）。**禁止**写 `current-note.md`、`public/**`、产品码、`.trae/rules/**`、根 `AGENTS.md`、`.eureka/**` 实体。
> **时间**：2026-11-07 10:31–10:42（+08:00）；本节 mtime 为准。**时间墙**：静态单步 ≤30s、整轮 ≤5min；**无 live、无 dev、无无界循环**；只读资源采集。
> **资源门**：开工只读采集 avail = **10862MB**（≥6144）；未 spawn 任何进程；未触共享核 4096 / 桥 8770 / Cherry 23333。
> **四锚已读**：`.trae/specs/f29-runtime-config/{spec,topology,tasks,checklist}.md` + 同目录 `note.md`，逐份原文；路径与读取时间 = 2026-11-07 10:31–10:40（+08:00）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> **同读依据**：`s5-finalization/ledger/branch_gap_audit.md` f29 段（§二 行 9 / §四 C1-C11-V2 / §五 车道 B / §六）；`s5-finalization/ledger/topology_opt_proposal.md` §2.3（TK-3/TK-9）、§3.3（L-7）、§4.1（S-C4）、§4.2（L-7）；`f25-eureka-planning-system/ledger/s_c1_package.md`（V4 / TK-9 / W3-f29）；`AGENTS.md §4.1.1`（`.eureka` 受控写白名单）；`s5-finalization/cherry-write-surface.md` D 组；`test_reports/f29/**`（w1/w2 + cp2/cp4 五件）。
> **本包三值**：静态包 = `已闭合`（文档面）；WP7 = `未开始`；WP8 = `未开始`；WP9 = `未开始`；CP2 / CP3 / CP4 / CP6 = `未闭合`；f29 = `未闭合`。

---

## 〇、首屏结论（含口径修正）

1. **f29 剩余不只是 WP7/8/9**。按四锚现状，CP6（FC0–FC10 全满足）的真实缺口还包含：
   - **WP0 / FC0**：`tasks.md §四` WP0 = `未开始`（V2 已在批#1 批准，但 f29 侧「WP0 核查表 + 按支线留痕 + 核现态指纹」未落）→ CP0b / FC0 仍 `未闭合`；
   - **WP3 / FC3**：静态面绿、通道 B 未显式判绿（`checklist.md §九` 仍 `未闭合`）；WP2 三案真实回合的 IN-02 `completed` 是强候选证据，但锚点未回填；
   - **WP7/WP8/WP9**：全部 `未开始`；
   - **CP1 / CP2 / CP3 / CP4 / CP5 / CP6**：均 `未闭合`。
   > `branch_gap_audit.md` f29 行（「① WP7/WP8/WP9 未开始；② CP2/CP3/CP4 未闭；③ CP6 未启动」）是**粗分组**，**未列 WP0/WP3**；本包按四锚补列，不改审计文件。
2. **WP8 不是被 f25 骨架卡的**。WP8 的 `.eureka` 写面只有 `sessions.index.jsonl`（已存在、字段已定、§4.1.1 明列 f29/WP8）；真正硬门是 **V2 触核 title 授权 + TK-10 核令牌 + TK-3 U0 区段**。`branch_gap_audit` 的「f29 WP7/8/9 等 f25 骨架」应精确拆为：WP7/WP9 的 `.eureka/config/` 文件约定等 f25/V4；**WP8 不等 f25**。
3. **CP4 只剩人类 B-2**：证据侧（V2b + WP5/FC5 + WP4/FC4 + GN-004 两轮 CAUTION-PASS）已齐；唯一门 = `H-CP4-1` 人类收口裁决。CP4 收口**不自动**等于 CP2/CP3/CP6/f29 闭合。
4. **第一波 = 「静态三叶 ‖ → 单窗串行 live」**：f25/V4 冻结 + WP0/V2 留痕后，静态准备可 3 叶并行（WP7 配置/评估、WP8 只读测绘、WP9 词表草案）；live 必须单 dev 窗串行（WP8 → 回归 → WP7 → WP9），核令牌与 TK-7 决定宽度实际 = **2（1 静态 + 1 live）**，不是 3。

---

## 一、WP7 / WP8 / WP9 逐项可执行包

> 三行总表；逐项细节见 1.1–1.3。所有 `.eureka` 写入必须命中 `AGENTS.md §4.1.1` 白名单；未命中即 `ASK_USER`/`BLOCKED`。

| WP | 目标（FC） | f25 骨架依赖（精确） | 主要落点 | 写者 | 触核 / 令牌 |
|---|---|---|---|---|---|
| **WP7** | 全局锚点自动热加载（FC7） | **`.eureka/config/` 目录 + 文件名约定**（V4 冻结后）；提示词段栈落点属 **f23**，非 f25 | `.eureka/config/load-list.json` + 提示词段栈 | WP7 执行叶 | 不触核源码；活测需核（共享，只读/注入）；**TK-9** |
| **WP8** | 命名打通（FC8） | **无硬依赖**（`sessions.index.jsonl` 已存在；六目录约定不覆盖此行） | cherry `hooks/useTopic.ts` + `services/sessionNaming.ts`（新）+ U0 `title` + 核 `title` + `.eureka/sessions.index.jsonl` | WP8 执行叶 | **触核 title**：V2 + **TK-10** + **TK-3** + 核令牌 |
| **WP9** | 命名纪律提示词（FC9） | 若选 `.eureka/config/naming-prompt.md` 落点 → 依赖 `.eureka/config/`（V4）；若选提示词段栈 → 依赖 **f23** | 提示词（段栈或 `.eureka/config/naming-prompt.md`） | WP9 执行叶 | 不触核；静态为主；**TK-9**（仅 config 落点） |

### 1.1 WP7 · 全局锚点自动热加载（FC7）

- **目标**：`current-note.md`（等）作为**默认全局加载内容**；改动**下一轮生效**（不重启 CLI）；落**利弊评估记录**（token 成本 / 自认知漂移）；**默认保守**，可经 E6 开关切换。
- **f25 骨架依赖（精确）**：`.eureka/config/` 目录存在且**文件名级隔离约定**已由 f25 在 W0 定义并落锚（V4 冻结项）；六对标物目录中**只用到 `config`**。`load-list.json` 是本 WP 自有文件，不得写 `migration.json` / `settings.json` / `mask.json` / `mode_switch.jsonl`。
- **提示词段栈依赖**：落点依 **f23**（`spec.md §七 f23 → WP7 严格`）。若 f23 未定落点，WP7 只能先做 `.eureka/config/load-list.json` 计划层，**不得**把段栈写进核 prompt。
- **输入契约**：
  - WP6 刷新机制（`reload_config_light/heavy`，FC6a/FC6b = `已闭合`）；
  - `current-note.md`（工程根，已存在）；
  - `.eureka/config/settings.json`（E6 开关；**当前不存在**，默认保守 = 不默认全量热加载高危锚点）；
  - f23 提示词段栈落点与 token 预算口径。
- **输出契约**：
  - `.eureka/config/load-list.json`（加载清单：锚点路径、启用开关、token 估算、保守默认值）；
  - 提示词段接线（f23 落点）；
  - 利弊评估记录（token 成本 / 自认知漂移 / 不破坏既有假设）。
- **文件落点 / 写者**：
  - `.eureka/config/load-list.json` → 写者 = WP7 执行叶；白名单 = `AGENTS.md §4.1.1` 的 `.eureka/config/**`（f29 写者）；
  - 提示词段栈 → 写者 = WP7，落点按 f23；**不得**借 WP7 写 `.eureka/skills` / `.eureka/specs` / `.eureka/rules`。
- **验收判据（FC7）**：改 `current-note.md` → 下一轮 → 核侧可检索新内容；`load-list.json` 默认保守（高风险锚点不默认全量）；利弊评估记录落盘；通道 A（清单断言）+ 通道 B（注入 → 下一轮 → 逐环机判）双绿。
- **时间墙**：静态步 ≤30s/步；live 前置门 ≤120s；单 MDLT 案 **≤120s（装置墙）**，硬线 300s（超线须该轮人类显式授权）；stall 30s；整轮 ≤300s（≤5min）；资源 avail ≥6144MB、本进程 RSS <1GB；`finally` 只清本实例 PID 树。
- **回退**：`topology.md §十` WP7 = 不作锚点自动热加载（现状：靠 rules 引导）。操作面：删除 `.eureka/config/load-list.json` + 回退提示词段接线 + 删除利弊评估记录；证据保留。
- **白名单 / 禁区**：只命中 `.eureka/config/**`；**不得**整表重建 `.eureka`、不得写 `.eureka/config/mode_switch.jsonl`、不得写 `.eureka/rules|agents|archive|.anchors`。

### 1.2 WP8 · 命名打通（链，触核 title；FC8）

- **目标**：主 / 子 / **深度嵌套**会话**自动命名**（打通 cherry topic ↔ 核 title）；`.eureka/sessions.index.jsonl` 的 `name:"未命名"` 被自动填充；集群树下可迅速确认委派任务。
- **f25 骨架依赖（精确）**：**无硬依赖**。WP8 不写六对标物目录；只定点更新/追加 `.eureka/sessions.index.jsonl`（该行由 §4.1.1 **单列给 f29/WP8**）。真正前置 = **WP0/V2 触核授权留痕**（title 区段核查）+ **TK-10** + **TK-3** + 核令牌。
- **输入契约**：
  - 核既有 title 能力（`opencode/packages/**/title/**`，需 WP0 核查 file:line + V2 按支线一次性授权）；
  - cherry 命名链：`hooks/useTopic.ts::autoRenameTopic`（D 组已列名）+ `services/sessionNaming.ts`（新，D 组已列名）；
  - U0 桥 `title` 函数区段（`modules/模块0_核适配层/**`，TK-3）；
  - `.eureka/sessions.index.jsonl` 现有字段（`id / agent_id / agent_type / name / parent_session_id / source / workspace_key / ...`）；现状 `name:"未命名"`；
  - f26 的 `EurekaQuickStartButton` 形态（波次分离；若冲突则占位避让）。
- **输出契约**：
  - 主 / 子 / 深嵌套三轨迹自动命名（非「未命名」）；
  - `sessions.index.jsonl` 的 `name` 回填（定点更新/追加，**不得整表重建**）；
  - 给 f27 集群树消费的会话名。
- **文件落点 / 写者**：
  - cherry `hooks/useTopic.ts`（既有；D 组）→ WP8；
  - cherry `services/sessionNaming.ts`（新；D 组）→ WP8；
  - U0 `title` 函数区段 → WP8（TK-3；区段所有权隔离）；
  - 核 `opencode/packages/**/title/**` → WP8（**V2 + TK-10 + 核令牌**；快照 + 回归）；
  - `.eureka/sessions.index.jsonl` → WP8（§4.1.1 明列；定点更新/追加）。
- **验收判据（FC8）**：发起主 + 子 + 深嵌套会话 → 三轨迹**自动命名**（非「未命名」）；索引 `name` 回填可对账；集群树下可辨识；通道 A（命名链单测 + 索引回填断言）+ 通道 B（三轨迹活测）双绿；**命名不得阻塞会话创建（失败降级）**。
- **时间墙**：核改动 + `opencode serve` 回归作为独立案 ≤300s；三轨迹每条 ≤120s、整轮 ≤300s；stall 30s；资源门同上；核令牌期间**同刻仅一处改核**。
- **回退**：`topology.md §十` WP8 = 回退命名现状（`sessions.index.jsonl` 恒 `name:"未命名"`）。操作面：回退 cherry 两文件 + U0 title 区段 + 核 title 区段（按快照）+ 索引回填；证据保留。
- **白名单 / 禁区**：cherry 仅 D 组列名文件；核写面仅 title 区段（V2 范围）；**不得**改 `permissionModeTool` / `CodeToolsService.ts::run()`；**不得**写 `.eureka/config/`（v2 修正已明确 WP8 不写 config）；`sessions.index.jsonl` 不得整表重建。

### 1.3 WP9 · 命名纪律提示词（FC9）

- **目标**：提示词**精炼**（限长内）；产出命名满足纪律（限长 / 说清委派任务 / 人机双向定位）；**红先证两跑**（坏命名被纪律判据拒 = RED；合规命名通过 = GREEN）。
- **f25 骨架依赖（精确）**：若落点选 `.eureka/config/naming-prompt.md` → 依赖 `.eureka/config/` 文件约定（V4 / TK-9）；若落点选提示词段栈 → 依赖 **f23**（`spec.md §七 f23 → WP9 严格`）。**不得**把操作性正文塞进 SKILL.md（若借用 skill）。
- **输入契约**：WP8 命名链；命名词表口径；限长阈值；f23 落点或 `.eureka/config/` 约定。
- **输出契约**：命名提示词（精炼、限长、可机判的纪律判据）+ 红先证两跑证据。
- **文件落点 / 写者**：提示词段栈（f23）或 `.eureka/config/naming-prompt.md`（§4.1.1 `.eureka/config/**`）→ WP9；不改命名链代码。
- **验收判据（FC9）**：提示词限长静态断言通过；产出命名满足纪律；**红先证两跑成立**（RED = 反事实 `AssertionError`；GREEN = 正向通过）；通道 A + 通道 B 双绿。
- **时间墙**：静态红先证两跑各 ≤120s；live 命名案 ≤120s；整轮 ≤300s；stall 30s；资源门同上。
- **回退**：`topology.md §十` WP9 = 回退无命名纪律提示词（现状）。
- **白名单 / 禁区**：仅提示词落点；**不得**超长规则损耗 token；**不得**改 WP8 命名链代码；不得写 `.eureka` 他区。

---

## 二、CP2 / CP3 / CP4 / CP6 当前证据与缺口

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。**判据无独立证据 = 未定义**；本包不代裁、不代签。

| 检查点 | 定义（`checklist.md §三`） | 现有证据 | 缺口 | 三值 |
|---|---|---|---|---|
| **CP2（W2 收口）** | WP2 / WP7 / WP8 达判据 | WP2/FC2 `已闭合`（人类 2026-11-03 签收；三案 38/38；GN-004 `ses_e60bc958bffeXHD54vBV8BnTy5` CAUTION-PASS） | **WP7 未开始；WP8 未开始** | **`未闭合`** |
| **CP3（W3 收口）** | WP4 / WP9 达判据 | WP4/FC4 `已闭合`（核侧 spawn 五态 + eureka 侧消费；`checklist §十七/§十九`；`wp4_guardian_restart_verify.json`） | **WP9 未启动** | **`未闭合`** |
| **CP4（W4 收口）** | WP5 达判据 + 场景矩阵无空格 + 人类裁决 | `[V] V2b` `已闭合`（S4 2026-11-02，24 格冻结）；WP5/FC5 `已闭合`（24 格 + WP4/FC4）；GN-004 两轮 CAUTION-PASS（`ses_e5e6fb201ffeembpdpRu3fIxy5` / `ses_e5e683733ffeU3zqH4xIRcqKqP`） | **B-2：人类收口裁决未发生**（证据侧无待办） | **`未闭合`** |
| **CP6（f29 交付）** | FC0–FC10 全满足 + 活测清单 + note | 大量子项已闭 | **WP0/FC0、WP3/FC3、WP7/8/9、CP1–CP5、G2**（见下） | **`未闭合`** |

### 2.1 CP4 B-2 人类收口项（逐字来自 `test_reports/f29/cp4_signoff_sheet.md §四`）

- **H-CP4-1（收口）**：**A** 批准 CP4 收口（`已闭合`）／ **B** 要求补充材料（说明方向）／ **C** 暂不收口（保持 `未闭合`）。
- **H-CP4-2（边界强度）**：**A** 接受 W-2/W-3/W-4 为已登记边界 ／ **B** 要求补证（代表格真实 mask kernel 复跑 / guardian 全局层 / 五态含 `OPENCODE_CONFIG` 读回）。
- **H-CP4-3（SB-B 登记）**：**A** 已知悉并接受修正结果 ／ **B** 要求另立审查批复核。
- **H-CP4-4（H-3 性质）**：**A** 认可 H-3=A 为「对齐 `cp2_gn004_result.md §5` 选项 A 的推论」并五处标注 ／ **B** 本轮显式补记 H-3=A 为逐字裁决。

> B-2 = **H-CP4-1 未发生**。只有人类选 A 后，主线程才可把 CP4 回填 `已闭合`；**CP4 闭合 ≠ CP2/CP3/CP6/f29 闭合**（CP2 缺 WP7/WP8；CP3 缺 WP9；f29 仍有 CP6）。

### 2.2 CP6 待办（按 FC0–FC10）

| FC | 承载 | 现状 | CP6 缺口 |
|---|---|---|---|
| FC0 | WP0 | **未开始**（WP0 核查表 / V2 按支线留痕 / 核现态指纹未落） | 补 WP0 核查表 + V2 留痕；CP0b 未闭合 |
| FC1 | WP1 | `已闭合`（通道 A+B） | — |
| FC2 | WP2 | `已闭合`（人类签收） | — |
| FC3 | WP3 | **`未闭合`**（静态绿；通道 B 未显式判绿；WP2 IN-02 `completed` 为强候选） | 一次显式判定/回填 FC3（不代裁） |
| FC4 | WP4 | `已闭合` | — |
| FC5 | WP5 | `已闭合` | — |
| FC6a/FC6b | WP6 | `已闭合`（通道 A+B） | — |
| FC7 | WP7 | `未开始` | 本包 §1.1 |
| FC8 | WP8 | `未开始` | 本包 §1.2 |
| FC9 | WP9 | `未开始` | 本包 §1.3 |
| FC10 | WP10 | **未开始**（依赖 WP1–WP9） | 端到端 + 双通道 + 回退演练 |
| 检查点 | CP1/CP2/CP3/CP4/CP5 | 未闭合 | CP1 缺 WP3；CP2 缺 WP7/8；CP3 缺 WP9；CP4 缺 B-2；CP5 缺 WP10 |
| G2 | 主线程 | 未做 | `current-note.md` 七字段同步（**子代理只读，本包不写**） |

---

## 三、init / 迁移 / 热加载 / 命名：可执行步骤与不可逆点

> 目的：把四条流程的「怎么做、哪一步不可逆、需要什么人类授权 / V2 触核留痕」摊平，供 f25 骨架就绪后直接排期。

| 流程 | 可执行步骤（摘要） | 不可逆点 | 人类授权 / V2 留痕 | 现状 |
|---|---|---|---|---|
| **init（WP1）** | fast probe（工程根扫 `.eureka`）→ 缺失弹轻量框 → 批准写 `.eureka/` 骨架（对标物六项 + `config/`）→ 拒绝零落盘 | 写 `.eureka/**` 骨架目录 + `.gitkeep`；**拒绝路径必须零 mkdir / 零 write** | 仅 §4.1.1 白名单（无需 V2；不触核） | FC1 `已闭合` |
| **迁移（WP2/WP3）** | 分项多选（rules/skills/agents/specs/config/documents）→ 按名拉起 `eureka-migration` → 六对标物迁移 → 逐项对账 | 写 `.eureka/{skills,specs,documents,config}/**`；**原 `.trae`/`.opencode` 只读源，指纹必须不变**；D-WP2-9「选择面即写面」 | V2b `已批准`（24 格）；TK-9 文件级隔离；`.eureka` 白名单；s0601 不适用（非 public） | FC2 `已闭合`；FC3 `未闭合` |
| **热加载（WP6/WP7）** | WP6：轻 reload（同会话）/ 重 reload（dispose → 新会话）；WP7：`load-list.json` + 提示词段 → 下一轮生效 | WP6 重 reload 的 `POST /instance/dispose` **会处置该目录实例**（在途回合中断）；WP7 改加载清单改变**上下文 token 组成** | 无 V2（不改核源码）；共享核/桥只读 + 协同通告；§4.16 单次 ≤5min | FC6a/FC6b `已闭合`；WP7 `未开始` |
| **命名（WP8/WP9）** | WP8：cherry 命名链 + U0 title + 核 title → 三轨迹自动命名 + 索引回填；WP9：纪律提示词 + 红先证 | **改核 `title` 区段 = 不可逆路径**（须快照 + `opencode serve` 回归）；`sessions.index.jsonl` 写回填（定点，不整表重建）；命名失败须降级不阻塞会话 | **V2（按支线一次性）+ TK-10 + TK-3 + 核令牌**；§4.1.1 `sessions.index.jsonl` 行；cherry D 组 | WP8/WP9 `未开始` |

**V2 触核留痕清单（WP8 执行前必须齐）**：

1. **WP0 核查表**：核 `opencode/packages/**/title/**` 的 file:line 逐一登记；声明本轮需改区段；
2. **V2 按支线一次性授权记录**（批#1 已批准 V2 两 scope；f29 侧须落**本支线留痕**，不得以「S5 已批」代替）；
3. **核现态快照指纹**（改前 SHA256 / git 状态）；
4. **回归**：改后 `opencode serve` 起停 + title 能力读回；
5. **TK-10**：同刻不得与 f28/f36 并行改同一核区段；**TK-3**：U0 `title` 区段所有权隔离。

---

## 四、f25 骨架就绪后的第一波顺序（串并行 / 宽度 / TK-9 / TK-3）

> 「f25 骨架就绪」= **V4 语义冻结（含 `.eureka` 六目录约定）+ f25 W0 落锚**；不是仅「目录已存在」。（现状 `.eureka` 已有六目录 + `.eureka/config/`，但 V4 未冻结、约定未落锚。）

### 4.1 前置门（不过门不 spawn）

1. f25 **V4 冻结记录** + `.eureka` 六目录约定落锚（TK-9 起点）；
2. f29 **WP0 核查表 + V2 按支线留痕 + 核快照**（CP0b/FC0）；
3. WP6 刷新机制 `已闭合`（已满足）；
4. 资源门 avail ≥6144MB（当前 10862MB）；offset 领用（L-7 指定 47/48，先核 `OFFSET_REGISTRY` 是否过期）；共享核/桥 / Cherry owner 只读登记。

### 4.2 第一波（建议）

| 子波 | 内容 | 并行/串行 | 宽度 | 令牌 | 说明 |
|---|---|---|---|---|---|
| **A 静态准备** | WP7 `load-list` 计划 + 利弊评估草稿；WP8 核 title / cherry 链 / U0 title **只读测绘**；WP9 词表 + 提示词草案 | 三者并行（无 dev） | **3（静态）** | **TK-9**（WP7/WP9 只碰 `.eureka/config/` 计划文件）；TK-3/TK-10 **只读不写** | 静态准备**不闭合**；WP9 草案在 WP8 前只作素材 |
| **B live（单窗串行）** | WP8（核 title + cherry 链 + 索引回填）→ **回归**（`opencode serve`/`GET /config`）→ WP7 live（改 `current-note.md` → 下一轮）→ WP9 live（红先证两跑） | **串行**（TK-7 一窗一分支；核令牌） | **1 live** | **TK-10 核令牌**（WP8 唯一持令者）；**TK-3** U0 title 区段；**TK-9** `.eureka/config` 文件级隔离 | WP9 依 WP8；WP7 live 在 WP8 回归后 |
| **C 收口** | CP2（WP2+WP7+WP8）/ CP3（WP4+WP9）审查；WP10 端到端（CP5）；CP6 | 串行（依赖满足） | 1 | — | CP4 B-2 人类裁决**可与 A/B 并行**（人类通道，不占执行宽度） |

**实际宽度**：静态 A = 3；live B = 1（受 TK-7 / 核令牌 / 资源约束）；**整体 f29 live 宽度 = 1~2**（L-7 指定 1 个 f29 live 窗口；若资源回升可 WP7 与 WP8 分 offset，但核令牌仍单点）。**不得**把「静态宽度 3」写成「live 宽度 3」。

**TK-9（`.eureka/**` 文件级隔离）要点**：

- WP7 写 `.eureka/config/load-list.json`；WP9（若 config 落点）写 `.eureka/config/naming-prompt.md`；**不得**碰 `migration.json` / `settings.json` / `mask.json` / `mode_switch.jsonl`；
- WP8 只写 `.eureka/sessions.index.jsonl`（定点更新/追加，**不得整表重建**）；
- **不写** f25 未冻结区（`.eureka/specs/**` / `.eureka/skills/**` / `.eureka/rules/**` / `.eureka/agents/**`）。

**TK-3（`modules/模块0` U0 桥区段）要点**：

- 当前顺序 `f28 WP2 → f26 WP3 → f29 WP6/WP4 → f36 lease`；**WP6/WP4 已完成** → WP8 的 U0 `title` 区段排在 **f29 WP6/WP4 之后、f36 lease 之前**；
- WP7 原则上**不写 U0**（提示词段栈 / config），若确需 U0 只读，登记后让位给持令者。

---

## 五、待人类 / 残余 / 不宣称

**待人类（本包呈裁）**：

1. **CP4 B-2**：`H-CP4-1`（A 收口 / B 补材料 / C 暂不）；并知悉/裁量 `H-CP4-2/3/4`。
2. **f25 V4**：语义冻结（含 `.eureka` 六目录约定）——**第一波总前置**；V4 未签，WP7/WP9 的 `.eureka/config/` 写面不得消费。
3. **f29 V2 按支线留痕**：WP8 触核 title 前，确认 f29 侧授权记录 + WP0 核查表 + 核快照齐备（批#1 的 S5 级 V2 不等于 f29 留痕）。
4. **FC3 判定**：是否以 WP2 三案 IN-02 `completed` 回填 WP3/FC3（需主线程/GN-004 显式判定，本包不代裁）。

**残余 / 不宣称**：

- 本包**不宣称** C11、CP2、CP3、CP4、CP6、f29 任一闭合；不宣称 WP7/WP8/WP9 已执行。
- WP7 的提示词段栈落点、WP9 的落点仍依赖 f23；若 f23 落点变化 → 走 `topology.md §十三` 重开条件。
- WP8 的核 title 区段属**推断**，待 WP0 刺探确认（`topology.md §十二`）；若 E5/E7/title 同文件同区段 → 走重开条件（WP4/WP6 合并或区段隔离）。
- `branch_gap_audit.md` f29 行未列 WP0/WP3；本包按四锚补列，**不改审计文件**。

---

## 六、三段交接（本包）

### 6.1 工程过程（按序）

1. 逐份读 f29 四锚 + note 原文（spec / topology / tasks / checklist / note）；记「四锚已读」（2026-11-07 10:31–10:40 +08）。
2. 读 `branch_gap_audit.md` f29 段（§二 行 9 / §四 C11 / §五 车道 B / §六）、`topology_opt_proposal.md` §2.3（TK-3/TK-9）/§3.3（L-7）/§4.1（S-C4）/§4.2（L-7）、`f25 ledger/s_c1_package.md`。
3. 只读核对 `.eureka` 现状（六目录 + `config/{.gitkeep,migration.*,mode_switch.jsonl,opencode.eureka.json,settings.*}`；`load-list.json` / `naming-prompt.md` 不存在）、`sessions.index.jsonl` 字段与 `name:"未命名"`、`opencode.eureka.json` 的 `skills.paths`。
4. 只读核对写面：`AGENTS.md §4.1.1`（`.eureka/config/**` f29；`.eureka/sessions.index.jsonl` f29/WP8）、`cherry-write-surface.md` D 组（`hooks/useTopic.ts` + `services/sessionNaming.ts` 新）、TK-3/TK-10 现状。
5. 产出本包 + `note.md` append；**未开 dev、未跑 live、未跑 F40、未改产品码 / `.eureka` 实体 / rules / AGENTS / current-note**。

### 6.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| 本包（静态文档） | **`已闭合`** | 本文件 |
| WP7 / FC7 | **`未开始`** | `tasks.md §四`；本包 §1.1 |
| WP8 / FC8 | **`未开始`** | `tasks.md §四`；本包 §1.2 |
| WP9 / FC9 | **`未开始`** | `tasks.md §四`；本包 §1.3 |
| CP2 | **`未闭合`** | WP2 已闭；WP7/WP8 未开始 |
| CP3 | **`未闭合`** | WP4 已闭；WP9 未启动 |
| CP4 | **`未闭合`** | 唯一门 = B-2 人类收口 |
| CP6 | **`未闭合`** | WP0/FC0、WP3/FC3、WP7/8/9、CP1–CP5、G2 |
| f29 / C11 | **`未闭合`** | 不越级宣称 |

### 6.3 最终结果（产出物 + 接续入口）

**产出物**：

- `.trae/specs/f29-runtime-config/ledger/s_c4_package.md`（本文件）；
- `note.md §二十四`（append，最小三段交接）。

**验证结论**：WP7/WP8/WP9 的依赖、契约、落点、写者、判据、时间墙、回退已摊平；CP2/CP3/CP4/CP6 缺口已按四锚补列（含 WP0/WP3）；第一波顺序与 TK-9/TK-3 已给出。**本包为静态设计，不是闭合记录。**

**接续入口**：

1. 主线程先呈 **CP4 B-2**（`cp4_signoff_sheet.md §四`，可与静态工作并行）与 **f25 V4**；
2. V4 冻结 + WP0/V2 留痕后，按 §4.2 起 **A 静态三叶**（宽度 3），再进 **B 单窗串行 live**（WP8 → 回归 → WP7 → WP9）；
3. 每案经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口），落 10+3 证据；超墙须该轮人类授权；
4. 收口顺序：CP2（WP7/WP8）→ CP3（WP9）→ CP4（仅 B-2）→ WP10/CP5 → CP6（含 G2，主线程写 `current-note.md`）。

**本叶 `task_id`**：由拉起方从 `task` 工具结果捕获并回填；本叶不编造。

---

## 七、静态复算 / F40 说明

- 本包为**纯文档 + 只读核对**，**无测试执行**；按 S-C4 写面（`ledger/**` + `note.md`）不生成 `test_reports` 证据；不把文档复核写成测试 PASS。
- 若主线程要求正式静态复算，必须走 F40 唯一入口：
  `python test_reports/_harness/test_entry_adapter.py --script <checker> --case-wall 120 --whole-wall 300 ...`
  并落 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺证据不得 PASS。
- 本包内可复算的只读断言（示例）：
  - `Test-Path .eureka/config/load-list.json` = **False**；`Test-Path .eureka/config/naming-prompt.md` = **False**（WP7/WP9 未落文件）。
  - `Test-Path cherry-studio-v1.9/src/renderer/src/hooks/useTopic.ts` = **True**；`.../services/sessionNaming.ts` = **False**（WP8 写面一半未建）。
  - `Get-Content .eureka/sessions.index.jsonl -TotalCount 1` 含 `"name":"未命名"`（FC8 基线）。
  - `Get-Content .eureka/config/opencode.eureka.json` 含 `"skills":{"paths":[".eureka/skills"]}`（IN-02 修复现状）。
  - `Select-String .trae/specs/s5-finalization/cherry-write-surface.md -Pattern "useTopic|sessionNaming"` 命中 D 组（WP8 授权可复算）。
- **时间墙**：本包无 verdict；后续执行 WP7/WP8/WP9 按 §1.1–1.3 的墙执行；**无代码级墙或未获批超墙 = 第一等工程事故（§4.13 v46）**。

---

> **结尾声明**：本包是**静态设计 / 裁决材料**，不是闭合记录。C11 / CP2 / CP3 / CP4 / CP6 / f29 的闭合，必须在人类裁决、独立审查与真实证据齐备后另行登记。CP4 的唯一剩余门是 **B-2 人类收口**，本包不代签。
