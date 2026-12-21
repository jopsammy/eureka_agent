# f29 · 运行时配置体系 · 结构面（topology.md）

> **锚位**：f29 规划**四锚点之「结构面」**（定形=`spec.md` / 结构=本文件 / 执行=`tasks.md` / 证据=`checklist.md`）。
> **定位**：承载 f29 的**工作图 / 点级矩阵（工作包级）/ 冲突图 / 最大独立集 / 调度设计 / 逐工作包委派就绪 brief / 回退 / 证据落点**。读者 = 调度者（主线程/人类）与 GN-004。**技术设计不混入本文件。**
> **生命周期**：**滚动（高频变）**；变更走 append 区，不覆写已闭合结论。
> **落地深化标准**（教训 §6.3）：点 = **最小可独立闭合交付单元**；六列 = 写面·装置·依赖·验证批次·上下文·**独立闭合判据**；拆点**从交付物反推**；**工作包级**冲突图 + 最大独立集 + 调度 + 逐工作包委派就绪 brief。
> **与 S5 上层异质**：S5 topology 是"支线级 + 波次图"（上层抽象级）；**f29 topology 是工作包级**（落地级），二者不同质。
> **上游一致性**：f29 属 S5 **W3 收口**（依赖 f23/f25；madoka 串行令牌在 f28 之后）、触核 → **[V] V2**、回退 = **f14 E62 `.eureka/sessions.index.jsonl` 现状**、写面与文件所有权图 §5.3 对齐（`hooks/useTopic`、`EurekaQuickStartButton`）。
> **修订记录 v1（2026-10-15）**：初版——11 工作包（WP0~WP10）+ 3 分支 + 集成段 + 工作包级冲突图/独立集/调度/逐包 brief。
> **修订记录 v3（2026-10-15）· 跨单元一致性就地修正**：**F3** §七/§十二 madoka 令牌行校正为 `f26 → f28`（f29 无 madoka 写面，不占）；**F8** 见 spec §八 坐签④ 挂载。详见 §十四 变更区。
> **修订记录 v4（2026-10-15）· 写法归一（结构统一）**：按 `s5-finalization/_统一写法规范.md` 归一——补 **§〇 支线定位**；重排为 15 节（§四=冲突图、§五=独立集、§六=调度、§七=委派结构与深度、§八=brief、**§九=接口表**、§十=失败回退、§十四=变更区）；§一 mermaid 校准（保留 subgraph 分支写法）；**接口表自旧 §十四 归位至 §九**；「独立闭合判据」EARS 化（数值照抄）；术语统一。**语义不变（WP 数 11、分支 M/R/N/I、独立集宽度 3、冲突边逐条一致）**。详见 §十四 变更区。
> **修订记录 v5（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：§4.1 边型列旧名「串行边」→「**严格依赖**」（严格依赖行 / 外部严格依赖行；与 `_统一写法规范.md` §三 一致）。语义不变。

---

## 〇、支线定位（一个「整体方案」）

f29 = **中层语义级支线 spec**，一个**整体方案**：运行时配置加载面的 10 组件（E1~E10，见 `spec.md §三 组件体系`）不是并列散物，而是**同一「运行时配置加载面」的不同环节**——"探测→迁移→屏蔽/双投影/开关；热加载；命名打通"通过**四条贯通线**（同一配置根 `.eureka/` / 同一核加载路径 / 上下文节约面 / 命名链）咬合成一体，**融汇贯通**共同决定「eureka 运行时配置体系」这一语义结果。

因此：**本支线不得再拆成多条支线**（拆则四条贯通线断裂）；**本支线内部**再拆**分支 + 工作包 + 并行委派 + 深度嵌套**（人类裁决㉔）。**设独立中层**：4 个分支（**M 发现·迁移·开关** / **R 配置刷新面** / **N 会话命名** / **I 集成段**），各带独立闭合判据（准入三问见 §七）。

---

## 一、工作图总览（含委派拓扑图）

- **根（主线程）**：f29 运行时配置体系——**一个「整体方案」**（探测/迁移/屏蔽/双投影/开关 + 热加载 + 命名，融汇贯通，共用 `.eureka/` 配置根与核配置加载路径）。
- **分支（闭包单元，中层）**：4 个——**M 发现·迁移·开关** / **R 配置刷新面** / **N 会话命名** / **I 集成段**。
- **工作包（单点）**：**11 个（WP0~WP10）**，每个 = 最小可独立闭合交付单元。
- **前置门**：WP0（触核授权核查 · [V] V2），独立于四分支、先行。

```mermaid
flowchart TD
  ROOT["f29 root（运行时配置体系）= 一个整体方案"]
  WP0["WP0 触核授权核查 [V]V2"]

  subgraph M["分支 M · .eureka 发现·迁移·开关"]
    WP1["WP1 探测 + init 引导"]
    WP2["WP2 迁移转化编排"]
    WP3["WP3 转换 skill 升级"]
    WP4["WP4 屏蔽 / 双投影 · 触核"]
    WP5["WP5 设置开关（场景穷举）[V]V2b"]
  end
  subgraph Rg["分支 R · 配置刷新面"]
    WP6["WP6 热加载（核侧）· 触核"]
    WP7["WP7 全局锚点自动热加载"]
  end
  subgraph N["分支 N · 会话命名"]
    WP8["WP8 命名打通（链）· 触核 title"]
    WP9["WP9 命名纪律提示词"]
  end
  subgraph I["分支 I · 集成段"]
    WP10["WP10 集成收口 + 双通道"]
  end

  ROOT --> WP0
  WP0 --> WP1
  WP0 --> WP4
  WP0 --> WP6
  WP0 --> WP8
  WP1 --> WP2
  WP3 --> WP2
  WP2 --> WP4
  WP2 --> WP5
  WP4 --> WP5
  WP6 --> WP7
  WP8 --> WP9
  WP1 --> WP10
  WP2 --> WP10
  WP3 --> WP10
  WP4 --> WP10
  WP5 --> WP10
  WP7 --> WP10
  WP9 --> WP10
```

> **图例**：实线 = 严格依赖边（忠实映射 §四 严格依赖关系）；`subgraph` = 分支（中层闭包单元）；调度边（共享装置/核令牌，§四）不入图，仅在 §六 承载。

**拟委派树清单**：`根 f29 → 分支 M/R/N/I → 工作包 WP0~WP10`（前置门 WP0 独立先行）。

**三层角色**：根 = 主控会话（受人类指挥）；分支 = 闭包单元（独立闭合判据 + 子树调度）；工作包 = 委派单元。

---

## 二、从交付物反推拆点（§4.6 拆点四步）

**第 1 步 列交付物**（从 `spec.md §四 闭合判据` + `§六 输出契约` 出发）：

| 交付物 | 候选工作包 |
|---|---|
| D0 核改动范围核查表 + V2 授权记录 + 核现态指纹 | WP0 |
| D1 探测核心（fast probe）+ init 引导（`.eureka/` 骨架） | WP1 |
| D2 迁移编排（多选框 + 拉起转换 skill 全自动迁移） | WP2 |
| D3 转换 skill 升级版（trae/opencode→eureka 内置） | WP3 |
| D4 屏蔽 / 双投影机制（原 `.trae`/`.opencode` 加载控制） | WP4 |
| D5 设置开关 + 场景穷举闭环矩阵 | WP5 |
| D6 热加载机制（核侧 reload，下一轮生效） | WP6 |
| D7 全局锚点自动热加载（current-note.md 等） | WP7 |
| D8 命名打通链（cherry topic ↔ 核 title，主/子/深嵌套） | WP8 |
| D9 命名纪律提示词（精炼 + 纪律判据） | WP9 |
| D10 端到端集成证据 + 双通道 + 回退演练 | WP10 |

**第 2 步 闭合检验**：11 候选**均能写出独立闭合判据**（见 §三 末列）——无"写不出判据"的伪点。**关键拆分**：D1（探测）与 D2（迁移编排）虽同属"工程根按钮流"，但**闭合单元不同**（探测 = 判定层〔给输入→输出有/无〕；迁移编排 = 产出层〔多选→迁移→对账〕）→ 拆为 WP1/WP2（**防"叶子=整个按钮流"失败形态**，教训 §6.2）。D4（屏蔽/双投影）与 D6（热加载）虽**同触核配置加载路径**，但**闭合单元不同**（屏蔽 = 加载**什么**；热加载 = **何时**重读）→ 拆为 WP4/WP6，以核令牌串行（防"叶子=整个核配置面"）。

**第 3 步 粒度双界（E1）**：下界 L_min = "可独立判定的最小语义单元"（如"给定 `.eureka` 存在/缺失 → 探测输出正确"）；上界 S = 单上下文可稳定完成（一个工作包 = 一次委派可完成）。11 点均落在 [L_min, S]。

**第 4 步 冲突面标注**：→ §三 六列矩阵。

**良构点五标准核对**：11 点均满足 ①有独立闭合判据 ②产出可交付 ③写面单一或已声明 ④上下文可隔离 ⑤粒度在界内。

---

## 三、点级矩阵（工作包级 · 六列）

| WP | 写面（文件/函数/区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **WP0** 触核授权核查（[V] V2） | 只读核 `opencode/packages/**`（配置加载路径：config 根 / 加载时机 / mask / title 区段）+ U0 桥 `modules/模块0_核适配层/**`；写本支线目录（核查记录） | 无 | — | VB-0（静态核对） | 可隔离 | 当核对核配置加载路径，核查表应落盘（本轮需改核区段逐一登记 + file:line）；**V2 按支线一次性授权记录**应在案；**未获授权时，核现态快照指纹应不变**；未授权 → WP4/WP6/WP8 应阻塞 |
| **WP1** 探测 + init 引导 | cherry `components/Eureka/EurekaProbeButton.tsx`（新）+ `hooks/agents/useEurekaProbe.ts`（新）；`.eureka/{schema,interface_stub,pre_generated_mock,global_mock,config_template,dependencies,test_cases,skills,agents,specs,documents,config}/.gitkeep`（init 骨架，目录级避让 f25）；U0 桥（探测只读路由，若需） | cherry dev 实例 | WP0（配置根约定冻结）+ f25（`.eureka/` 结构约定·严格·外部） | VB-1 | 可隔离 | 当在工程根触发 fast probe，应在时限内返回存在/缺失（单测）；**当缺失**，应弹轻量框请示（UI 活测）；**当批准**，骨架应**对标物六项齐** + `config/` 就位；**当拒绝**，**应不落盘不改动**（负向断言） |
| **WP2** 迁移转化编排 | cherry `components/Eureka/EurekaMigrationDialog.tsx`（新）；`.eureka/config/migration.json`；（拉起转换 skill 走核新会话） | cherry dev + 核（新会话活测） | WP1（骨架）、WP3（skill） | VB-2 | 可隔离 | 当分项多选（rules/skills/agents/specs/config/documents），应拉起转换 skill **全自动迁移** → **迁移对账**（逐对标物核对）；**原 `.trae`/`.opencode` 指纹应不变**（只读源） |
| **WP3** 转换 skill 升级 | `.eureka/skills/eureka-migration/**`（落点依 f23；升级自 `trae-to-opencode-migration`）：`SKILL.md` + `references/*.md`（映射表/六对标物） | 无（离线优先，纯文本） | f23（AC 全谱融汇迁移；skill 落点/口径·**严格**） | VB-1 | 可隔离 | 当交付转换 skill，skill 应存在（frontmatter 合规）；应支持 trae/opencode→eureka **六对标物**全自动迁移；**可独立核对**（给定源 → 迁移产出对账样例应通过） |
| **WP4** 屏蔽 / 双投影 | 核 `opencode/packages/**/config/**`（**mask 区段**，**触核**）；U0 桥 `config` 构造函数；`.eureka/config/mask.json` | 核（重启） | WP0（授权）、WP2（迁移结果决定屏蔽项） | VB-3 | 可隔离 | **当迁移模式**，原 `.trae`/`.opencode` **应不进上下文**（可观测：加载清单/ token 对照）；双投影 = eureka 真相源 + 源配置只读投影；**当不迁移模式**，应**直接兼容原配置**（无屏蔽，负向断言） |
| **WP5** 设置开关（场景穷举） | cherry `pages/settings/EurekaConfigSettings.tsx`（新）；`.eureka/config/settings.json` | cherry dev | WP2、WP4 | VB-4 | 可隔离 | 当运行**场景穷举矩阵**（有/无 `.eureka` × 迁移/不迁移 × 全局/项目级 × 屏蔽/双投影/兼容），应逐格可运行且结果正确；开关应**不改代码可切**；应最小打搅（负向断言：无冗余请示）；**V2b 记录**应落盘 |
| **WP6** 热加载（核侧） | 核 `opencode/packages/**/config/**`（**reload/watch 区段**，**触核**）；U0 桥 `reload` 触发 | 核（重启） | WP0（授权） | VB-3 | 可隔离 | 当改 AGENTS.md（或 skill），应**下一轮生效**（端到端活测，无需重启 CLI）；**派生问题评估记录**应落盘；热加载应**不破坏会话连续性**（同一会话消息序列连续） |
| **WP7** 全局锚点自动热加载 | 提示词段栈（落点依 f23，候选 `modules/模块0` 段库 / 核 prompt）；`.eureka/config/load-list.json` | 核（注入活测） | WP6（刷新机制） | VB-3 | 可隔离 | 当启用全局锚点热加载，`current-note.md`（等）应作为**默认全局加载内容**；改后应下一轮生效（活测）；**利弊评估记录**应落盘（token 成本 / 自认知漂移）；默认保守（可经 E6 开关） |
| **WP8** 命名打通（链） | cherry `hooks/useTopic.ts`（`autoRenameTopic` 链，**扩充至子/深嵌套**）+ `services/sessionNaming.ts`（新）；U0 桥 `title` 函数；核 `opencode/packages/**/title/**`（**触核**） | cherry dev + 核 | WP0（授权） | VB-5 | 可隔离 | 当主 / 子 / **深度嵌套**会话创建，应**自动命名**（三轨迹活测）；`.eureka/sessions.index.jsonl` 的 `name:"未命名"` 应被自动填充（索引对账）；集群树下命名应可迅速确认委派任务 |
| **WP9** 命名纪律提示词 | 命名提示词（落点依 f23，候选提示词段栈 / `.eureka/config/naming-prompt.md`） | 无（静态）/ 核（活测） | WP8（命名链） | VB-5 | 可隔离 | 当交付命名提示词，提示词应**精炼**（限长内，静态断言）；产出命名应满足纪律（限长 / 说清委派任务 / 人机双向定位）；**红先证两跑**应通过（坏命名被纪律判据拒 = RED；合规命名通过 = GREEN） |
| **WP10** 集成收口 + 双通道 | `test_reports/f29/**`（证据）；本支线目录（锚点回填 + 活测清单） | cherry dev + 核 + GN-004 | WP1–WP9 | VB-6（端到端） | 可隔离 | 当端到端复跑（**探测→转化→屏蔽/双投影 + 开关；热加载生效；命名打通**），应通过；通道 A + 通道 B 应全绿；器械自检 + 红先证应留档；**回退点演练应通过**（回 f14 E62 现状） |

**验证批次定义**：VB-0 静态核对（只读核/U0，无装置）；VB-1 静态批次（纯文本探测单测 / skill / init 骨架，无装置或仅轻量）；VB-2 迁移批次（cherry dev + 核新会话拉起转换 skill）；VB-3 核批次（一次核重启跑 WP4/WP6/WP7 活测）；VB-4 开关批次（cherry dev 跑场景矩阵）；VB-5 命名批次（cherry dev + 核跑三轨迹命名）；VB-6 端到端双通道批次。

**C2 验证批次最优合并**：VB-1 一次跑（WP1 单测 + WP3 静态断言，合并）；VB-3 一次核重启（WP4+WP6+WP7，合并——避免多次重启）；VB-5 一次 dev+核（WP8+WP9，合并——命名链一次活测）；VB-2/VB-4/VB-6 各一次。

---

## 四、冲突图（工作包级 · 边型四分类）

### 4.1 边分类规则（从矩阵到冲突图）

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 严格依赖（前置产出=后续逻辑输入，K ∉ Fold） | WP0→WP1/WP4/WP6/WP8；WP1→WP2；WP3→WP2；WP2→WP4；{WP2,WP4}→WP5；WP6→WP7；WP8→WP9；{WP1..WP9}→WP10 | **严格依赖** | 阻断性门禁 |
| 外部严格依赖 | f23→WP3（skill 落点/口径）；f25→WP1（`.eureka/` 结构约定） | **严格依赖（外部）** | 阻断性门禁 |
| 共享写面（同 **文件**） | WP4 ↔ WP6（核 `packages/**/config/**`） | **串行边（核令牌）** | 同文件必串（核令牌，见 §六） |
| 共享写面（同 **装置/文件簇**） | WP4, WP6, WP8（同触核 + U0 桥） | **调度边（核令牌/错峰）** | 串行令牌（保守；WP0 核查若证区段不相交 → 可降为文件级隔离） |
| 共享写面（同 **目录**，文件不相交） | WP1↔WP3（`.eureka/`）；WP1↔WP2↔WP5↔WP7（`.eureka/config/`） | **调度边** | 文件级隔离 + 占位避让（按子目录/文件明示不相交） |
| 共享装置（cherry dev 实例） | WP1, WP2, WP5, WP8, WP10 | **调度边** | 分时窗 / offset 领用（`AGENTS.md §4.15`）+ 批次合并 |
| 共享装置（核） | WP2（核新会话）, WP4/WP6/WP8（核代码）, WP10 | **调度边** | 错峰 + 核令牌（同刻一次核改） |
| 共享装置（GN-004 拉起） | WP5（V2b）, WP10 | **调度边** | 分时（同刻一次 T1） |
| 非严格依赖（风险标注） | WP1 → WP3（同 `.eureka/` 目录，松耦合） | **并行边 + 风险** | 标注目录占位避让风险 |
| 无关系 | 其余点对 | **并行边** | 进入独立集 |

### 4.2 冲突图（节点=11 工作包；边=4.1）

```
WP1 ──(目录调度)── WP3
WP1 ──(目录调度)── WP2 ; WP2 ──(目录调度)── WP5 ; WP5 ──(目录调度)── WP7 ; WP7 ──(目录调度)── WP8
WP1 ──(cherry dev 装置调度)── WP8
WP0 ══(严格)══ WP1 ; WP0 ══(严格)══ WP4 ; WP0 ══(严格)══ WP6 ; WP0 ══(严格)══ WP8
WP1 ══(严格)══ WP2 ; WP3 ══(严格)══ WP2 ; WP2 ══(严格)══ WP4
{WP2,WP4} ══(严格)══ WP5 ; WP6 ══(严格)══ WP7 ; WP8 ══(严格)══ WP9
{WP1..WP9} ══(严格)══ WP10
WP4 ══(核令牌·同一文件)══ WP6
{WP4,WP6,WP8} ──(核装置/核令牌)──
{WP2,WP4,WP6,WP8,WP10} ──(核装置错峰)──
{WP1,WP2,WP5,WP8,WP10} ──(cherry dev 装置调度)──
{f23} ══(严格·外部)══ WP3 ; {f25} ══(严格·外部)══ WP1
```

---

## 五、最大独立集（MIS）+ 宽度声明

> 独立集取最大（B4）：同批两两无冲突（写面不相交 + 无严格依赖 + 装置可共存或已调度）。

**MIS-1（批 1）**：
```
{ WP1, WP3, WP6 }   （3 点）
```
- 逐对复算（B1）：写面 = WP1 `cherry components/Eureka/EurekaProbeButton.tsx + hooks/agents/useEurekaProbe.ts + .eureka/*/.gitkeep`；WP3 `.eureka/skills/eureka-migration/**`；WP6 核 `packages/**/config/**（reload）`+ U0 `reload` —— **两两不相交**（WP1↔WP3 为 `.eureka/` 目录级共享 → 调度边占位避让；WP1/WP3 不触核，WP6 独占核 reload）；无内部严格依赖（均依赖 WP0/f23/WP0，已满足）；装置：WP1 用 cherry dev，WP6 用核（**错峰**：核重启先于 cherry 活测）→ 合法同批。
- **未纳入**：WP2（依 WP1/WP3）、WP4（依 WP0/WP2）、WP7（依 WP6）、WP8（依 WP0 且与 WP6 核装置/令牌冲突）、WP5/WP9/WP10（依前述）。

**MIS-2（批 2）**：
```
{ WP2, WP7, WP8 }   （3 点）
```
- 写面：WP2 `cherry components/Eureka/EurekaMigrationDialog.tsx + .eureka/config/migration.json`；WP7 提示词段栈 + `.eureka/config/load-list.json`；WP8 `cherry hooks/useTopic.ts + services/sessionNaming.ts + 核 title + U0 title` —— `.eureka/config/` 为目录级（文件名不相交）；cherry：WP2 `EurekaMigrationDialog` vs WP8 `hooks/useTopic`/`services/sessionNaming`（**文件不相交**，占位避让）；核：WP8 title 区段 vs WP4/WP6 config 区段（不同区段，且 WP4/WP6 不在本批）—— **无写面相交**。
- 依赖：WP2 依 WP1/WP3（批 1）✓；WP7 依 WP6（批 1）✓；WP8 依 WP0 ✓。
- 装置：WP2 用 cherry dev + 核（新会话）；WP8 用 cherry dev + 核（title 改）；**核装置错峰/令牌** → 同批内 WP2（核 = 新会话事件面）与 WP8（核 = 代码改 + U0）分时（先核代码改，后会话活测）——登记为调度。

**MIS-3（批 3）**：
```
{ WP4, WP9 }   （2 点）
```
- 写面：WP4 核 `config（mask）` + U0 `config` + `.eureka/config/mask.json`；WP9 命名提示词（提示词段栈 / `.eureka/config/naming-prompt.md`）——不相交（`.eureka/config/` 文件名不相交；核 mask 区段 vs 提示词段栈）。
- 依赖：WP4 依 WP0/WP2（批 1/2）✓；WP9 依 WP8（批 2）✓。
- 装置：WP4 用核（重启）；WP9 静态/核（活测）—— 核令牌：WP4 持令牌，WP9 活测让路（分时）。

**MIS-4（批 4）**：
```
{ WP5 }   （1 点）
```
- 依 {WP2, WP4}（批 2/3）✓。无冲突对象在批内（其余已批毕或依赖未满足）。

**MIS-5（批 5）**：
```
{ WP10 }   （1 点）
```
- 依 WP1–WP9 全达判据。

**B4 复核（独立集取最大）**：MIS-1 已含全部"仅受 WP0/f23/f25 外部门、无内部前置"的点（WP1/WP3/WP6）；WP8 因**核装置/令牌冲突**不可入 MIS-1（与 WP6 冲突）；WP2/WP7 有内部前置（WP1/WP3 / WP6）故不可入 MIS-1；MIS-1 **未被人为缩宽**。

> **宽度声明**：f29 结构可并行宽 = **3**；实际宽度 = min(结构机会, 主线程注意力, 失效隔离, 资源护栏)（`AGENTS.md §4.16`：并行最大化、不设固定自限；§4.15 offset/预算门）。

---

## 六、调度设计（共享装置 / 共享写面）

| 共享面/装置 | 涉及 WP | 调度设计 |
|---|---|---|
| 核 `opencode/**`（配置加载路径 + title） | WP4, WP6, WP8 | **核串行令牌**：同刻仅一处改核；**同刻排队默认序（非依赖）= WP4（mask）→ WP6（reload）→ WP8（title）**，或依区段核查结论**文件级隔离**（若区段不相交）；**本排程跨波天然错开——波次序 = WP6〔W1〕→ WP8〔W2〕→ WP4〔W3〕，与默认排队序不同、非依赖关系**；每次核改动后**回归**（`opencode serve` 起停验证） |
| U0 桥 `modules/模块0_核适配层/**` | WP1（探测只读）, WP4, WP6, WP8 | **占位避让**：各自函数区段不相交（probe / config / reload / title）；核令牌持有者优先；跨支线与 f28/f29 错峰 |
| `modules/模块3` madoka | f26/f28 | **串行令牌 f26 → f28**（上游 §七）；**不适用（f29 无 madoka 写面，不占该共享面）**——f29 全部 WP 均不写 `modules/模块3`；f29 内不具名独占（如涉则登记） |
| cherry 渲染层（`components/Eureka/**` + `hooks/**` + `pages/settings/**`） | WP1, WP2, WP5, WP8 | **文件级隔离 + 占位避让**（各建新文件；`hooks/useTopic.ts` 仅 WP8；`EurekaQuickStartButton` 若无必要不改）；跨支线与 f26/f27/f30 占位避让；f30 收敛段兜底 |
| `.eureka/`（init 骨架 + config 目录） | WP1, WP2, WP4, WP5, WP7, WP8 | **文件级隔离 + 占位避让**：`init` 只立目录（`.gitkeep`）+ `config/.gitkeep`；各 WP 各写 `config/<concern>.json`（migration/mask/settings/load-list/naming-prompt），**禁行级覆盖**；与 f25 的 `.eureka/skills`·`.eureka/specs` 目录级避让 |
| cherry dev 实例 | WP1, WP2, WP5, WP8, WP10 | **分时窗 / offset 领用**（`AGENTS.md §4.15`：`EUREKA_SPECTRUM_OFFSET`；CDP 连本实例口）；**批次合并**（VB-1/VB-5 各一次） |
| 核（`opencode serve`） | WP2, WP4, WP6, WP8, WP10 | **错峰**：核改动批（VB-3）先行，会话活测批（VB-2/VB-5）后行；单次测试 ≤5min（§4.16） |
| GN-004 拉起 | WP5（V2b）, WP10 | **令牌**：同刻仅一次 T1（U5 单点） |

> **不靠减路回避**：目录/装置/核单点冲突一律"排程"（令牌/错峰/占位避让），不因共享而砍点。

---

## 七、委派结构与深度（准入三问 + 深度自定）

**委派结构**：`根 f29 → 4 分支（M/R/N/I）→ 工作包 WP0~WP10`（分支 = 闭包单元/中层；工作包 = 委派单元）；前置门 WP0 独立先行。

**中层准入三问（每分支，带证据）**：

| 分支 | ① 闭包证据（有独立闭合判据） | ② 接口证据（跨界边入接口表） | ③ 净收益（省父层注意力 > 开销） | 结论 |
|---|---|---|---|---|
| **M（发现·迁移·开关）** | FC1（WP1）、FC2（WP2）、FC3（WP3）、FC4（WP4）、FC5（WP5） | 对 R 的"配置加载清单"接口；对 N 的"配置面（快速模型设置）"接口；对 f25 的 `.eureka/` 结构约定接口 | "探测→转化→屏蔽/双投影 + 开关"是**一体语义**（同步决定"发现什么→迁什么→屏什么→开关什么"），合并管理省父层注意力 | **建层** |
| **R（配置刷新面）** | FC6（WP6）、FC7（WP7） | 对 M 的"配置加载清单"接口（刷新 = 对清单的重读）；对核配置加载路径接口 | "刷新时机"（热加载）与"锚点热加载"是一体（同属"何时重读配置"），合并管理 | **建层**（薄） |
| **N（会话命名）** | FC8（WP8）、FC9（WP9） | 对 M 的"配置面（快速模型设置）"接口；对核 title 接口；对 f27 集群树消费接口 | "命名打通"与"命名纪律"语义相邻（同为命名链），合并管理 | **建层**（薄） |
| **I（集成段）** | FC10（WP10） | 对全部分支的收口接口；对 S5 C11 的支线级证据接口 | 集成/门/证据为收口段，独立闭合 | **建层** |

> 反模式自检：无空壳层（每分支有独立闭合判据）；无自利并案（未把应独立的 M/R/N 合并——三者写面/装置/接口不同）；无过深嵌套（f29 → 分支 → 工作包，最深 3 层；分支内可再嵌套，见下）。

**深度自定（分支内再分）**：

> 裁决㉔：深度不在上层固定；f29 内部可再嵌套。

| 分支 | 内部嵌套建议 | 门 |
|---|---|---|
| **M** | WP1 可拆 {探测核心〔判定层，纯函数单测〕, init 骨架〔产出层〕}；WP2 可拆 {多选 UI, 转换编排, 迁移对账}；WP4 可拆 {核 mask 区段, U0 config 构造, 双投影投影层}；WP5 可拆 {开关 schema, 场景矩阵逐格} | 每子单元一条判据/一格场景 |
| **R** | WP6 可拆 {派生问题评估〔先〕, reload 实现, 回归}；WP7 可拆 {利弊评估〔先〕, 加载清单接线} | 评估先于实现 |
| **N** | WP8 可拆 {主会话命名, 子会话命名, 深嵌套命名, 索引回填}；WP9 可拆 {命名词表口径, 提示词, 红先证} | 每轨迹独立闭合 |
| **I** | WP10 可拆 {通道 A 汇总, 通道 B 汇总, 回退演练} | — |

**嵌套反模式**：不得形成空壳层；不得为凑层级而拆；每加一层须有净收益说明。**触核子单元（WP4/WP6/WP8 的核区段）不得再被其他分支并发触碰**（核令牌单点）。

---

## 八、逐工作包委派就绪 brief（+ 回退点 + 证据落点）

> 准绳（§3.5）：任务足够干净 / 上下文足够独立 / 闭合判据足够明确。以下 brief 即委派时传入的隔离上下文骨架。回退点逐 WP 见 §十；证据落点见本节末。

**WP0 · 触核授权核查（[V] V2 前置门）**
- 边界：**只读**核 `opencode/**` 配置加载路径 + U0 桥；只写本支线目录核查记录。**不改任何代码**。
- 接口：产出 = 核改动范围核查表（file:line）+ V2 授权记录 + 核现态指纹；消费 = WP4/WP6/WP8（触核前置）。
- 判据：见 §三 WP0 行。
- 禁区：**不得绕过 [V] V2**；未获授权不得进入 WP4/WP6/WP8；不得夹带任何核改动。
- 前置：上游契约已存（S4.5 冻结）。

**WP1 · 探测 + init 引导**
- 边界：只写 cherry 探测组件/hook + `.eureka/**` init 骨架（目录 + config 占位）；不改 cherry 既有会话逻辑。
- 接口：fast probe 结果（存在/缺失）供 WP2 消费；`.eureka/` 骨架遵循 f25 目录结构约定；探测只读 U0 路由。
- 判据：见 §三 WP1 行。
- 禁区：**不改 `public/`、`.trae/rules/`、`AGENTS.md`**；未经批准**不落盘**（拒绝路径必须零改动）；不覆盖 f25 的 `.eureka/skills`·`.eureka/specs`。

**WP2 · 迁移转化编排**
- 边界：只写 cherry 迁移对话框 + `.eureka/config/migration.json`；迁移执行**交给转换 skill（WP3）**。
- 接口：消费 WP1 骨架 + WP3 skill（按名拉起）；产出迁移对账表。
- 判据：见 §三 WP2 行。
- 禁区：**不改动原 `.trae`/`.opencode` 本体**（只读源）；不得跳过对账；不得单点迁移（须分项多选）。

**WP3 · 转换 skill 升级**
- 边界：只写 `.eureka/skills/eureka-migration/**`（落点依 f23）。
- 接口：被 WP2 按名拉起；内容源 = 升级自 `trae-to-opencode-migration`；覆盖六对标物（rules/skills/agents/specs/config/documents）。
- 判据：见 §三 WP3 行。
- 禁区：**严格依赖 f23 落点决策**（未定不写）；不放操作性正文进 SKILL.md（深页）；不改源 skill 本体。

**WP4 · 屏蔽 / 双投影（触核）**
- 边界：核 `config` mask 区段（令牌内）+ U0 `config` 构造 + `.eureka/config/mask.json`；不改 U0 其他函数。
- 接口：消费 WP2 迁移结果（决定屏蔽项）；产出加载清单（供 WP6/WP7 复用）；**V2 授权前置**。
- 判据：见 §三 WP4 行。
- 禁区：**不物理删除源配置**（只屏蔽加载 / 只读投影）；**不改核其他区段**（令牌边界外不动）；§4.16 资源护栏。

**WP5 · 设置开关（场景穷举）**
- 边界：只写 cherry 设置页 + `.eureka/config/settings.json`。
- 接口：消费 WP2（迁移态）+ WP4（屏蔽态）；开关决定"迁移/屏蔽/兼容"三态；**V2b 门前置**。
- 判据：见 §三 WP5 行。
- 禁区：**场景矩阵不得留空格**（穷举级闭环）；不改代码才可切；不冗余请示（最小打搅）。

**WP6 · 热加载（核侧，触核）**
- 边界：核 `config` reload/watch 区段（令牌内）+ U0 `reload` 触发；不改核其他区段。
- 接口：消费核配置加载路径（与 WP4 同路径，**串行于 WP4**）；产出"派生问题评估记录"。
- 判据：见 §三 WP6 行。
- 禁区：**未做派生问题评估不得改**；热加载不得破坏会话连续性；§4.16 单次 ≤5min。

**WP7 · 全局锚点自动热加载**
- 边界：提示词段栈 / 加载清单（落点依 f23）；`.eureka/config/load-list.json`。
- 接口：消费 WP6 刷新机制；利弊评估先于接线；可经 E6 开关。
- 判据：见 §三 WP7 行。
- 禁区：默认保守（不默认全量热加载高危锚点）；**须落利弊评估**；不绕过配置面（不做隐式全局拼接）。

**WP8 · 命名打通（链，触核 title）**
- 边界：cherry `hooks/useTopic.ts`（扩充子/深嵌套）+ `services/sessionNaming.ts`（新）+ U0 `title` + 核 title 区段（令牌内）。
- 接口：消费核心 title 能力 + cherry 命名链；接通 f14 会话层（`.eureka/sessions.index.jsonl`）；供 f27 集群树消费。
- 判据：见 §三 WP8 行。
- 禁区：**不改 `permissionModeTool`/`CodeToolsService.ts::run()`**；命名**不得阻塞会话创建**（失败降级）；`EurekaQuickStartButton` 若与 f26 冲突则占位避让。

**WP9 · 命名纪律提示词**
- 边界：命名提示词（落点依 f23）；不改命名链代码。
- 接口：被 WP8 命名链消费。
- 判据：见 §三 WP9 行。
- 禁区：**提示词须精炼**（限长，静态断言）；**须红先证**（坏命名被拒）；不得引入超长规则损耗 token。

**WP10 · 集成收口 + 双通道**
- 边界：只写 `test_reports/f29/**` + 本支线目录锚点。
- 接口：汇聚 WP1–WP9 证据；触发 V2b 记录核对。
- 判据：见 §三 WP10 行。
- 禁区：不对未闭合前置做一致性断言（假闭合）；不得以"UI 点选通过"代替行为系统活测。

### 8.1 证据落点（双落点）

| 工作包 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| WP0 | 本支线目录（核查表 + V2 记录 + 指纹） | `test_reports/f29/wp0_authtouch/` | tasks §四 |
| WP1 | `.eureka/**`（init）+ cherry 探测组件 | `test_reports/f29/wp1_probe/` | tasks §四 |
| WP2 | `.eureka/config/migration.json` + cherry 对话框 | `test_reports/f29/wp2_migration/` | tasks §四 |
| WP3 | `.eureka/skills/eureka-migration/**` | `test_reports/f29/wp3_skill/` | tasks §四 |
| WP4 | 核 config 区段 + U0 桥 + `.eureka/config/mask.json` | `test_reports/f29/wp4_mask/` | tasks §四 |
| WP5 | cherry 设置页 + `.eureka/config/settings.json` | `test_reports/f29/wp5_switch/` | tasks §四 |
| WP6 | 核 config 区段 + U0 桥 | `test_reports/f29/wp6_hotreload/` | tasks §四 |
| WP7 | 提示词段栈 + `.eureka/config/load-list.json` | `test_reports/f29/wp7_anchor_reload/` | tasks §四 |
| WP8 | cherry 命名链 + U0 桥 + 核 title | `test_reports/f29/wp8_naming/` | tasks §四 |
| WP9 | 命名提示词 | `test_reports/f29/wp9_naming_prompt/` | tasks §四 |
| WP10 | `test_reports/f29/**` + 本目录 | `.trae/specs/f29-runtime-config/` | tasks §四 |

**双落点**：台账（tasks.md §四）+ 本节证据路径；活测清单另落本支线目录（供根级总索引汇聚）。

---

## 九、接口表（跨界边 · 输出/依赖/共享面）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| f23（W0）→ f29 | — | 收敛后 AC 全谱（skill/prompt/格式 落点） | rules/skills 写面（只读） |
| f25（W2）→ f29 | `.eureka/config/` + init 骨架（目录级避让 f25） | `.eureka/` 目录结构约定 + 规划 skill 落点 | `.eureka/**` |
| f28（W2）→ f29 | 核配置加载面能力（错峰） | 核配置面现状 + 回归结论 | 核 `opencode/` 错峰；`modules/模块3` 令牌（**不适用：f29 无 madoka 写面**）；U0 桥占位避让 |
| f26（W2）→ f29 | 探测触发挂点 | `EurekaQuickStartButton` 形态（启闭拨动） | cherry `EurekaQuickStartButton`/`AgentNavbar`（波次分离） |
| f29 → f27 | 会话命名（集群树节点名） | — | cherry `pages/agents` |
| f29 → f30 | 配置 UI 资产 | — | cherry 渲染层（收敛段兜底） |
| f29 ↔ 治理三族 | E6 开关与治理档位对齐 | 治理三族行为 | 治理 prompt |
| f29 → S5 总门 | 运行时可实际生效（C11 证据） | S5 上游四锚 | — |

---

## 十、失败回退锚点

| WP | 回退锚点 |
|---|---|
| WP0 | 核照现状冻结（不改） |
| WP1 | 不作探测/init（现状：工程根按钮仅启动，无 `.eureka` 引导） |
| WP2 | 不作迁移编排（手工迁移） |
| WP3 | 回退 `trae-to-opencode-migration` 原态（不升级为 eureka 内置） |
| WP4 | 不作屏蔽（现状：直接兼容 `.trae`/`.opencode`；双投影=都加载） |
| WP5 | 不作开关（现状：无场景开关） |
| WP6 | 回退核单次加载现状（重启 CLI 才生效） |
| WP7 | 不作锚点自动热加载（现状：靠 rules 引导） |
| WP8 | 回退命名现状（`.eureka/sessions.index.jsonl` 恒 `name:"未命名"`） |
| WP9 | 回退无命名纪律提示词（现状） |
| WP10 | 不作收口（保留逐 WP 现状） |
| **支线级** | **回退 f14 E62 `.eureka/sessions.index.jsonl` 现状**（S5 topology §九 f29 行） |

---

## 十一、树级自检（§4.7 A–E + §4.8 F）

- **A 结构完整**：A1 判据↔工作包双向覆盖（FC0–FC10 ↔ WP0–WP10，见 checklist §一）✅；A2 六列填满（无"待定"）✅；A3 每条边标型+依据 ✅。
- **B 并行合理性**：B1 MIS-1 逐对复算无冲突（WP1↔WP3 目录调度、WP6 独占核）✅；B2 每条串行边归因（"前置即逻辑输入"/"同文件必串"）✅；B3 逐点扫无"未归因串行"（WP8 入 MIS-2 而非 MIS-1 的归因 = 核装置/令牌冲突）✅；B4 独立集未缩宽 ✅。
- **C 调度**：C1 每共享面/装置有串行化或调度设计（核令牌/offset/占位避让，无减路回避）✅；C2 验证批次最优合并（VB-1/VB-3/VB-5）✅。
- **D 可复算**：D1 矩阵→冲突图→独立集重算一致 ✅；D2 假设清单（§十二，已验证 vs 推断）✅；**推断项不得用于合并/拆分**✅。
- **E 风险**：E1 逐 WP 回退点 ✅；E2 重开条件（§十三）✅。
- **F 树级**：F1 准入证据在案（§七）✅；F2 接口表（§八 brief 的接口 + §九）✅；F3 工作包=单点（11 点均过良构五标准）✅；F4 无空壳层、无未归因并案 ✅；F5 嵌套有净收益（§七）✅；F6 跨簇共享面有调度（§六）✅。
- **通过标准**：A–F 全过 + 无"未归因" → 可提交 T1。

---

## 十二、假设清单（推断项不得用于合并/拆分）

**已验证**（读源确认）：
- `.eureka/` 现仅 `sessions.index.jsonl`；其条目含 `{id, agent_id, name:"未命名", parent_session_id, source, workspace_key, accessible_paths, model, ...}` —— 命名现状 = 恒 `"未命名"`。
- `.trae/`：`rules/rules-0~8`（9）；`.opencode/`：`rules/rules-0~8`（9）+ `skills/`=**29**（11 s 系列 + popper-sword×3 + performance-lowering-meta + impeccable + gsap×8 + cross-branch-coordination + anchor-purification + acp-skill-creator-6-1 + `trae-to-opencode-migration` + technical-writing-friction-diagnostics）+ `opencode.json`。
- cherry v1.9 命名链：`hooks/useTopic.ts::autoRenameTopic`（`enableTopicNaming` 设置 + `fetchMessagesSummary` 快速模型 + `truncateText` 限长 15–50）；`pages/home/Messages/Messages.tsx`、`services/messageStreaming/callbacks/baseCallbacks.ts` 调用之；`pages/home/Tabs/components/Topics.tsx` 手动重命名（`isNameManuallyEdited`）。
- cherry `components/Eureka/EurekaQuickStartButton.tsx`：现状 = 顶部"Eureka Agent"小火箭**按钮**（非拨动；f26 将改造为启闭拨动）。
- U0 桥 = `modules/模块0_核适配层`（`u0_kernel_adapter.py`/`u0_http_bridge.py` 等；`__init__` 导出核交互函数）。
- 上游：f29 = W3、依赖 f23/f25、[V] V2、回退 f14 E62、madoka 令牌 f26→f28（f29 无 madoka 写面不占）、写面含 U0 桥与核 `opencode/`（授权）。

**推断（不得用于合并/拆分）**：
- opencode 核配置加载路径的具体区段（config 根 / reload 钩子 / mask 点 / title 区段）——**WP0 刺探确认**。
- opencode 不支持热加载的**特定理由 / 衍生风险**——**WP6 派生问题评估确认**。
- f23 收敛后的 skill/prompt 落点（决定 WP3/WP7/WP9 落点）——**推断**，待 f23。
- f25 的 `.eureka/` 目录结构约定（决定 WP1 骨架形态）——**推断**，待 f25。
- cherry dev 实例 / 核装置在多开下的 offset 与错峰粒度——**推断**（按 §4.15/§4.16）。
- 无描述 skill / 提示词段栈在 f23 后的装配形态——**推断**。

---

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| 人类对 [V] V2 授权范围/结论变化 | 重评 WP4/WP6/WP8 与触核令牌 |
| 人类对 [V] V2b（迁移模型/场景穷举）裁决变化 | 重算 M 分支拓扑与 WP5 场景矩阵 |
| f23 交付后 skill/prompt 落点与假设不符 | 重评 WP3/WP7/WP9 落点与接口 |
| f25 未闭合或 `.eureka/` 结构约定不符 | 重评 WP1 骨架与 M 分支（可能触发重开）；**WP1 启动前须与 f25 对『`.eureka/` 目录结构约定』命名一次并落锚**（f25 侧未显式命名该约定 → 防口径漂移） |
| 核加载路径核查暴露 E5/E7 不可分离（同文件同区段） | WP4/WP6 合并为单工作包（令牌内一体改）+ 重排 |
| 与 f28 共享核 / `modules/模块3` / U0 桥争用激化 | 重评错峰与 madoka 令牌 |
| 外部漂移（核 API / cherry 命名链变更） | 只改 U0 + 重评 WP4/WP6/WP8 |
| 人类对 f29 粒度/整体性裁决变化 | 重算工作图与独立集 |

---

## 十四、变更区（append-only）

> 变更须留三样：**变更日志 / 影响面 / 回退点**（先写后改）。不覆写已闭合结论。

- v1（2026-10-15）：初版——11 工作包（WP0~WP10）+ 4 分支（M/R/N/I）+ 工作包级六列矩阵 / 冲突图 / 最大独立集（MIS-1={WP1,WP3,WP6} 宽 3）/ 调度（核令牌、offset、占位避让）/ 逐包 brief / 回退 / 证据落点 / A–F 自检 / 假设清单 / 重开条件。
- **v2（2026-10-15）就地修正**（GN-004 T1 = **警示放行**；仅改本目录，尊重 append-only）：
  - **F-01**：§四「共享写面（同目录，文件不相交）」删除失实依据——移除 `WP1↔WP8（cherry components/Eureka/）` 及 WP8 在 `.eureka/config/` 组（**WP8 写面不含 `components/Eureka/`、亦不写 `.eureka/config/`**）；§5.1 对应边改标 `(cherry dev 装置调度)`。**WP1↔WP8 边型 = 共享装置（cherry dev）→ 调度边**（见 §四「共享装置（cherry dev 实例）」行：WP1, WP2, WP5, WP8, WP10）。
  - **F-02**：§三 WP1 依赖列补 `+ f25（`.eureka/` 结构约定·严格·外部）`，与 §四「外部严格依赖」对齐。
  - **F-03**：§七 核串行令牌「序 = WP4→WP6→WP8」改述为「**同刻排队默认序（非依赖）**；本排程跨波天然错开（波次序 = WP6〔W1〕→ WP8〔W2〕→ WP4〔W3〕）」，与波次序区分。
  - **观察-2**：§七/§十四 的 `modules/模块3` madoka 令牌标注「**不适用（f29 无 madoka 写面）**」减噪。
  - **观察-4**：§十三 重开条件补「WP1 启动前须与 f25 对『`.eureka/` 目录结构约定』命名一次并落锚」。
  - **影响面**：§三（WP1 依赖列）、§四（同目录共享写面行）、§5.1（cherry 边标）、§七（核令牌 / madoka）、§十三（重开条件）、§十四（接口表 f28 行）。**不涉点集 / 独立集 / MIS 宽度（3 不变）**。
  - **回退点**：v1 原文见本文件初版（版本快照）；本次为文本级修正，未改任何工作包边界、判据与调度结构。
- **v3（2026-10-15）· 跨单元一致性就地修正（GN-004 整体 = 警示放行）**：
  - **变更日志**：① **F3**——§七 调度设计 + §十二 假设清单的 madoka 令牌行校正为 **`f26 → f28`**（**f29 无 madoka 写面，不占该共享面**）；② **F8**——本支线**挂载 S5 坐签④（运行时体验）**（见 `spec.md §八`；时机 = W3 收口后）。
  - **影响面**：§七 / §十二；同步 `spec.md` §〇/§八/§九。**WP 数（11）、分支（M/R/N/I）、独立集（MIS-1 宽 3）不变**。
  - **回退点**：回退本 v3 条目即恢复 v2 措辞。
- **v4（2026-10-15）· 写法归一（结构统一）留痕**：
  - **变更日志**：按 `s5-finalization/_统一写法规范.md` 归一——① **补 §〇 支线定位**（不可再拆理由 + 四贯通线咬合）。② **重排为 15 节统一结构/顺序**（原 §四 边分类 + 原 §5.1 冲突图 → §四；原 §5.2 独立集 → §五；原 §七 调度 → §六；原 §一 中层准入三问 + 原 §六 深度嵌套 → §七；原 §八 brief + 原 §十 证据落点 → §八；**原 §十四 接口表 → §九**；原 §九 失败回退 → §十；原 §十一~§十三 顺延；**原 §十五 变更区 → §十四**）。③ **§一 mermaid 校准**（根节点「= 一个整体方案」；`[V]` 节点标注；**保留 subgraph 分支写法**；实线=严格依赖边，忠实映射 §四）。④ **术语统一**（§三 表）：收敛「叶」为「工作包」；「独立闭合判据」列统一命名。⑤ **「独立闭合判据」EARS 化**（当…应…以便…，数值/文件名/阈值照抄）。
  - **影响面**：本节 + 全文节标题/顺序 + §一 图 + §三 末列文字 + 内文交叉引用（§六/§七/§九 重定向）。**不改任何 WP 划分、分支（M/R/N/I）、独立集宽度（MIS-1 宽 3）、冲突边集合与结论**——语义不变。
  - **回退点**：回退本 v4 条目即恢复 v3 版式（快照 `topology.md.pre-normalize.bak` 为改前原文）。


- **v6（2026-11-09）· F-04 命名打通 / 索引投影落地（append-only）**：G1=A 在 WP8 写面补齐 `SessionService` 索引投影（新增主进程写面 = cherry-write-surface P 组）；G2=B 新增 `sessionNaming.ts`（WP9 校验器）；G3 治理命名同构（`registerChildSession` + `handleSubagentStart`）。**不改** WP 划分 / 分支 / 独立集宽度 / 冲突边；权威 = `ledger/f04_impl_brief.md`。

- **v7（2026-12-02）· 追加波 W6：工程仓初始化 + 逐轮热加载（append-only）**：
  - **变更日志**：新增分支 **P（工程仓初始化面）** + 4 工作包 **W6-A 工程仓穿透（触核）/ W6-B 初始化核心（主进程）/ W6-C UI 接线与演出 / W6-D 双通道验证**；新增判据 FC11–FC14（`spec.md §十五`）。
  - **拓扑**：`W6-A`（Python 核/U0 + Cherry 主进程 workdir）‖ `W6-B`（主进程新服务/IPC/preload）‖ `W6-C`（渲染层组件/挂点）三叶并行（写面文件不相交）；`W6-D` 在 A/B/C 后独立验证（不与实现者同人）。`W6-C` 依赖 `W6-B` 的 API 契约（先冻结契约再并行编码，用 mock 单测）；`W6-A` 与 `W6-B/C` 无写面交叠。
  - **共享面**：核令牌（W6-A 独占核执行面；W6-B/C 不触核）；cherry 主进程（W6-A 写 `EurekaAgentService.ts`；W6-B 写新服务 + `main/index`/`ipc` + `preload/index.ts`；文件不相交）；渲染层（W6-C 独占 `components/Eureka/**` + `Sidebar`/`TabContainer`/`useMadokaMode`）。
  - **人工裁决点**：工程仓=会话工作区 + 触核（已批）；模板复制与强制刷新语义（已批）；“不再提醒”勾选（已批）；独立演出（已批）。
  - **影响面**：仅追加分支/工作包/判据；不改 WP0–WP10 边界、既有独立集宽度与闭合结论。
  - **执行状态（2026-12-02）**：W6-A（含 A2 逐轮切根、A3 治理人设 app-first）/ W6-B / W6-C 实现完成；W6-D 独立验证 FC11/FC12/FC14 = PASS，FC13 = `BLOCKED`（无隔离可注入 dev，UI 活测未执行）。证据 `test_reports/f29/w6/**`。
  - **回退点**：删除本节 + `spec.md §十五` + `tasks.md §六 v23` + `checklist.md §二十九` + `note.md` W6 节 + 本波代码/证据。
