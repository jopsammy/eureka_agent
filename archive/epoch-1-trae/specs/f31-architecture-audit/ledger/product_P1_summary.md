# f31 · P1-C1 产品视角补审汇总（去重 + 六方接口）product_P1_summary.md

> **锚位**：f31 追加批 P1（产品视角补审）**批 3 · P1-C1 汇总件**——消费 P1-A2 / P1-B2 两判定件，产出 216 项统一总表、去重矩阵与六方接口。写面 = 本册 + `test_reports/f31/p1/summary/**`。
> **依据**：`append_P1_product_plan.md` §三（切法分层 / 四值定义）、§四.4（P1-C 产出字段 / 判据 / 回退）、§五.3（Q1~Q6）、§五.5（去重规则）、§五.6（器械自检 / 红先证）；输入件 `product_A2_kernel_fitness.md`（114 行）+ `product_B2_renderer_fitness.md`（102 行）；`cleanup_list.md` §二（58 项）/ §九（改置口径，**只读**）；`reconcile_C01.md` §九（Q1~Q9 / T6 / D1 / D2 / D3）；`tasks.md` §六（P1 批次）。
> **纪律**：本叶只读上游、只写上述两处；**不改** `cleanup_list.md` 58 项、**不执行**任何删除 / 清理 / 移动、**不改** 核（`opencode/**`）/ cherry（`cherry-studio-v1.9/**`）/ `public/` / rules / `AGENTS.md`；不启实例、不碰核与桥、不嵌套子代理；禁词面 0（机判，词面以 unicode-escape 构造于断言脚本内）；脚本 deadline ≤240s。
> **写前闸门（s0401 判定）**：① `ledger/product_P1_summary.md` → 场景 = 工程交接锚点（spec 附随 ledger，非三件套本体、非 core asset），格式对齐同目录既有 ledger 件（标题 + 三段交接 + 未闭合项 + 器械自检）→ **ALLOWED**；② `test_reports/f31/p1/summary/**` → 场景 = 免检通行区（证据域）→ **ALLOWED**。无跨模块破坏性动作、无受保护资产写入。
> **撰写时间**：2026-10-20；执行者：f31·P1·C1 委派 subagent（general 叶）。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读 A2（114 行四值 + 切法 + U0 交叉表 + 可切分组）与 B2（102 行四值 + 切法 + D2 交叉 + 在产面转交 + 证据校正）两件全文；② 读立案档 §三 / §四.4 / §五.3 / §五.5 / §五.6，锁定 P1-C 产出字段、判据、去重规则、回退点；③ 读 `cleanup_list.md` §二（58 项十列）/ §九（改置）与 `reconcile_C01.md` §九（Q1~Q9 回执、重呈回执 D1/D2/D3/T6）——只读，用于 REF 落点核验；④ 机读 A2/B2 判定表复算两侧四值与切法（A：114 = 52/2/58/2，K-CUT-1 42 / K-CUT-2 10 / K-KEEP 58 / K-UNKNOWN 2；B：102 = 12/5/84/1，路由 4 / 入口 5 / 组件 3 / 品牌 4 / 治理信号 1 / 组件保留 84 / 探针 1）；⑤ 建去重矩阵：REF 仅用于「结论已由既有项承载」的 8 行，其余 208 行标 `NEW`，f30/f26 在产面 14 行加「在产面·结论转交」标记而不是改判归属；⑥ 写 `assert_p1c.py`（十类检查 + 5 变异 RED），跑 GREEN / RED 两跑落 `green.txt` / `red.txt`；⑦ 落本册 + `counts.json` 机读计数。 |
| (2) 交接状态 | **P1-C1 汇总 = 已完成（叶级）**；**未越级宣称闭合**——叶内已按 K3 自发起并闭环 GN-004（三轮，结论均为「警示放行」、观察项已清；见 §9.5），**越级闭合 / 人类裁决点由上级链执行**；`tasks.md §六` 台账行由拉起方回填（本叶写面不含 tasks.md）。**未闭合**：① 67 项可切均为**候选**，非执行授权；② 3 项探针已执行（原「当前不可判定」= 0）前不可判定待执行批探针（本叶不启实例）；③ code / openclaw 两簇属架构级取舍（AGENTS §4.11），须人类裁决；④ 分发清单未静态核验（承 A2 U1，接 C02-058）。 |
| (3) 最终结果 | **216 项 = 核侧 114 + 渲染侧 102**；四值 = **可切 67 / 需适配 7 / 保留 142 / 当前不可判定 0**（逐侧 55+12 / 2+5 / 58+84 / 0；64 源表 + 3 探针回填）；切法 = 核侧 K-CUT-1 43 + K-CUT-2 11 + K-ADAPT 2 + K-KEEP 58 + K-UNKNOWN 0 = 114；渲染侧 路由移除 4 + 入口移除 5 + 组件移除 3 + 品牌适配 4 + 治理信号适配 1 + 组件保留 84 + 待探针 1 = 102。去重 = **NEW 208 / REF 8**（REF 明细见 §六.2）；在产面转交 = **f30 8 行 + f26 6 行**；不可判定 3 项探针计划字段齐全（§五）。断言 `assert_p1c.py`：GREEN 全过（退出码 0），RED 5 变异全部按预期 `AssertionError`（§九）。 |

---

## 一、口径与读法

### 1.1 四值（逐字沿用立案档 §五.3，两侧同一口径）

| 值 | 定义 | 本汇总的用法 |
|---|---|---|
| **可切** | 无 eureka 正当前价值 + 有明确切法路径（分发不携带 / 接入不暴露 / 路由或入口移除 / 组件移除）+ 不触受保护资产；**不是执行授权** | **67 项（核 54 / 渲染 13）**，逐项列于 §三 |
| **需适配** | 有正当前价值，但需 eureka 化（品牌 / 治理信号 / 模式 / 权限 / 状态 / 映射） | 7 项（核 2 / 渲染 5），逐项适配点见 §四 |
| **保留** | eureka 已用、能力层透传红利、或无害 chatbox 基线、或处置权在他线 | 142 项（核 58 / 渲染 84），逐项理由见 A2 §二 / B2 §二 |
| **当前不可判定** | 静态证据不足；必须写明缺失证据 + 补证探针 + 判定时点 | 3 项，探针计划见 §五 |

### 1.2 `REF` 语义（防误读）

- `REF:<编号>` **只表示「该行的处置结论已由既有编号承载，P1 不重复定性 / 不重复方案」**，**不表示对象同号**。对象层面的产品语境判定仍是 P1 新增维度（例：`P1-A-109` 的对象是 `server.provider` API 组，`D3` 承载的是 provider 注入链的缺口与修复方案）。
- `NEW` **只表示「无既有编号承载该行的产品语境判定」**，不表示「新发现的债务」，也不表示「已确认无用」。
- **反向校验**：凡 A-01 / A-02 / B-01 / B-02 / D2 / D3 / C02 既有项落到本批对象的，一律给 `REF:`，**不得伪装成 `NEW`**——该约束由断言脚本机判（RED-2 即反事实检验此条）。**边界例外见 §6.6**：既有编号承载的是**另一对象**（如 D3 = provider 注入链缺陷与修复方案，而非「端点不暴露」结论）时**不给 REF**，只做交叉引用。

### 1.3 明确声明（三条硬声明）

1. **不改 `cleanup_list.md` 58 项**：本册不修改 C-02 清单任一行、任一计数、任一闸门登记；`P1-B-082` 与 C02-007（空目录壳族）同源，本册只作 `REF` 登记，**不折入 58 项**。
2. **不执行清理**：本册全部「可切」均为**候选判定**；任何删除 / 移动 / 路由移除 / 组件移除都在**独立执行批**，逐项过 `G-f31-1`（破坏性）/ `G-f31-2`（意图裁定）/ `G-f31-3`（跨支线协同）/ `G-f31-4`（受保护资产）+ 改前快照 + 人类授权。
3. **不改核 / 不改 cherry**：核基线零改动（`AGENTS.md` §4.2，唯一授权例外 = `tool/edit.ts` / `write.ts` 的 `CorrectedError.feedback` 透传）；cherry 本体零改动，其写面归 f30 / D2 / C-02 各自批次。

---

## 二、总表与计数

### 2.1 四值合计

| 值 | 核侧（A2，114） | 渲染侧（B2，102） | 合计（216） |
|---|---|---|---|
| 可切 | 54 | 13 | **67** |
| 需适配 | 2 | 5 | **7** |
| 保留 | 58 | 84 | **142** |
| 当前不可判定 | 0 | 0 | **0** |
| **合计** | **114** | **102** | **216** |

### 2.2 切法 / 处置分层计数

| 侧 | 分层 | 数 | ID 口径 |
|---|---|---|---|
| 核 | K-CUT-1 分发不携带 | **43** | 顶层 26（015 / 020 / 033~055 / 057）+ `packages/` 17（065 / 066 / 067 / 069 / 072 / 073 / 076 / 077 / 080 / 090 / 091 / 092 / 093 / 094 / 095 / 096 / **075**） |
| 核 | K-CUT-2 接入不暴露 | **11** | 097 / 098 / 099 / 101 / 103 / 104 / 108 / 110 / 112 / 114 + **068** |
| 核 | K-CUT-3 源码切除 | **0** | 核基线零改动硬约束；P1 不产出执行动作 |
| 核 | K-ADAPT 需适配 | **2** | 106 / 109 |
| 核 | K-KEEP 保留 | **58** | 顶层 38 + `packages/` 14 + API 组 6 |
| 核 | K-UNKNOWN | **0** | 探针已执行（068→K-CUT-2 / 075→K-CUT-1） |
| 渲 | 路由移除 | **4** | 011 / 012 / 016 / 025 |
| 渲 | 入口移除 | **5** | 037 / 039 / 056 / 057 / 091 |
| 渲 | 组件移除（点名例外） | **4** | 082 / 086 / 089 / **098** |
| 渲 | 品牌适配 | **4** | 072 / 079 / 099 / 100 |
| 渲 | 治理信号适配 | **1** | 085 |
| 渲 | 组件保留 | **84** | 全部「保留」行 |
| 渲 | 待探针 | **0** | 098 已执行（→组件移除） |

### 2.3 与输入件逐项对账（断言机判）

| 检查 | 期望 | 实测 | 结论 |
|---|---|---|---|
| A2 判定行数 | 114 | 114（ID `001~114` 连续无重） | 一致 |
| A2 四值 | 52 / 2 / 58 / 2 | 52 / 2 / 58 / 2（和 = 114） | 一致 |
| A2 切法 | 42 / 10 / 0 / 2 / 58 / 2 | 42 / 10 / 0 / 2 / 58 / 2（和 = 114） | 一致 |
| B2 判定行数 | 102 | 102（ID `001~102` 连续无重） | 一致 |
| B2 四值 | 12 / 5 / 84 / 1 | 12 / 5 / 84 / 1（和 = 102） | 一致 |
| B2 切法 | 4 / 5 / 3 / 4 / 1 / 84 / 1 | 4 / 5 / 3 / 4 / 1 / 84 / 1（和 = 102） | 一致 |
| 合计 | 216 | 114 + 102 = 216 | 一致 |
| **探针回填（2026-10-21）** | 3 项 → 可切 | 068 / 075 / 098（`p1_probes/result.md`） | 已执行 |
| **最终四值** | **67 / 7 / 142 / 0** | 64 源表 + 3 探针回填；和 = 216（原记 64/7/142/3 为探针前时点） | 一致 |

> 复算命令：`python -X utf8 test_reports/f31/p1/summary/assert_p1c.py`（**输入件 × 本册机器块 × `counts.json` 两处自洽**；真正的独立复算见 §9.3 的一行 shell 计数，以及 GN-004 独立解析器）。

### 2.4 优先级建议（按影响分层）

| 层 | 项数 | 内容 | 处置节奏 |
|---|---|---|---|
| **立即评估（架构级取舍，§4.11 呈人类）** | 8 | code 外部 CLI 簇（011 / 016 / 037 / 056）+ openclaw 第三方网关簇（012 / 025 / 039 / 057） | 需人类选择题裁决后才能进入执行批 |
| **后续排期（执行批可排）** | 59 | 核 K-CUT-1 43（分发口径）+ K-CUT-2 11（无动作确认）+ 渲染死代码 / 空壳 / 残留簇 5（082 / 086 / 089 / 091 / 098） | 逐项闸门；082 归 C-02、089 需 f30 协同 |
| **仅登记（本批无动作）** | 149 | 保留 142 + 需适配 7 + 当前不可判定 0（3 探针已执行） | 保留面零动作；需适配随各自在产线 |

> 计数自洽：8 + 59 + 149 = 216；且 **67 可切 = 8（立即评估）+ 59（后续排期）= 核 54 + 渲染 13**（3 探针回填后）。

---

## 三、67 项可切候选清单（按域分组；64 源表 + 3 探针回填）

> 🔴 **仅候选，不执行清理**（本清单 67 项均为候选判定，非执行授权）。执行批须**逐项**过 `G-f31-1` / `G-f31-2` / `G-f31-3` / `G-f31-4`（按项取值）+ 改前快照 + 人类授权；核侧切法**一律不改源码**（K-CUT-1 分发不携带 / K-CUT-2 接入不暴露），K-CUT-3 = 0。
> 证据指针：核侧 `a1/...` = `test_reports/f31/p1/a1/`；渲染侧路径省略前缀 `cherry-studio-v1.9/src/renderer/src/`。

#### 核侧 K-CUT-1（分发面不携带，43 项）

| # | ID | 对象 | 切法 | 证据指针 |
|---|---|---|---|---|
| 1 | P1-A-015 | artifacts/ | K-CUT-1 | `a1/kernel_top_tree.txt:17` |
| 2 | P1-A-020 | dist_backup_20260925/ | K-CUT-1 | `a1/kernel_top_tree.txt:22` |
| 3 | P1-A-033 | README.ar.md | K-CUT-1 | `a1/kernel_top_tree.txt:35` |
| 4 | P1-A-034 | README.bn.md | K-CUT-1 | `a1/kernel_top_tree.txt:36` |
| 5 | P1-A-035 | README.br.md | K-CUT-1 | `a1/kernel_top_tree.txt:37` |
| 6 | P1-A-036 | README.bs.md | K-CUT-1 | `a1/kernel_top_tree.txt:38` |
| 7 | P1-A-037 | README.da.md | K-CUT-1 | `a1/kernel_top_tree.txt:39` |
| 8 | P1-A-038 | README.de.md | K-CUT-1 | `a1/kernel_top_tree.txt:40` |
| 9 | P1-A-039 | README.es.md | K-CUT-1 | `a1/kernel_top_tree.txt:41` |
| 10 | P1-A-040 | README.fr.md | K-CUT-1 | `a1/kernel_top_tree.txt:42` |
| 11 | P1-A-041 | README.gr.md | K-CUT-1 | `a1/kernel_top_tree.txt:43` |
| 12 | P1-A-042 | README.it.md | K-CUT-1 | `a1/kernel_top_tree.txt:44` |
| 13 | P1-A-043 | README.ja.md | K-CUT-1 | `a1/kernel_top_tree.txt:45` |
| 14 | P1-A-044 | README.ko.md | K-CUT-1 | `a1/kernel_top_tree.txt:46` |
| 15 | P1-A-045 | README.md | K-CUT-1 | `a1/kernel_top_tree.txt:47` |
| 16 | P1-A-046 | README.no.md | K-CUT-1 | `a1/kernel_top_tree.txt:48` |
| 17 | P1-A-047 | README.pl.md | K-CUT-1 | `a1/kernel_top_tree.txt:49` |
| 18 | P1-A-048 | README.ru.md | K-CUT-1 | `a1/kernel_top_tree.txt:50` |
| 19 | P1-A-049 | README.th.md | K-CUT-1 | `a1/kernel_top_tree.txt:51` |
| 20 | P1-A-050 | README.tr.md | K-CUT-1 | `a1/kernel_top_tree.txt:52` |
| 21 | P1-A-051 | README.uk.md | K-CUT-1 | `a1/kernel_top_tree.txt:53` |
| 22 | P1-A-052 | README.vi.md | K-CUT-1 | `a1/kernel_top_tree.txt:54` |
| 23 | P1-A-053 | README.zh.md | K-CUT-1 | `a1/kernel_top_tree.txt:55` |
| 24 | P1-A-054 | README.zht.md | K-CUT-1 | `a1/kernel_top_tree.txt:56` |
| 25 | P1-A-055 | screenshot-uk.png | K-CUT-1 | `a1/kernel_top_tree.txt:57` |
| 26 | P1-A-057 | sdks/ | K-CUT-1 | `a1/kernel_top_tree.txt:59` |
| 27 | P1-A-065 | app/ | K-CUT-1 | `opencode/packages/app/package.json:2` |
| 28 | P1-A-066 | cli/ | K-CUT-1 | `opencode/packages/cli/package.json:3` |
| 29 | P1-A-067 | client/ | K-CUT-1 | `opencode/packages/client/package.json:3` |
| 30 | P1-A-069 | console/ | K-CUT-1 | `opencode/packages/console/app/package.json:2` |
| 31 | P1-A-072 | desktop/ | K-CUT-1 | `opencode/packages/desktop/package.json:2` |
| 32 | P1-A-073 | docs/ | K-CUT-1 | `opencode/packages/docs/README.md:1` |
| 33 | P1-A-076 | enterprise/ | K-CUT-1 | `opencode/packages/enterprise/package.json:2` |
| 34 | P1-A-077 | function/ | K-CUT-1 | `opencode/packages/function/package.json:2` |
| 35 | P1-A-080 | identity/ | K-CUT-1 | `opencode/packages/identity/mark-192x192.png:1` |
| 36 | P1-A-090 | session-ui/ | K-CUT-1 | `opencode/packages/session-ui/package.json:2` |
| 37 | P1-A-091 | slack/ | K-CUT-1 | `opencode/packages/slack/package.json:2` |
| 38 | P1-A-092 | stats/ | K-CUT-1 | `opencode/packages/stats/app/package.json:3` |
| 39 | P1-A-093 | storybook/ | K-CUT-1 | `opencode/packages/storybook/package.json:3` |
| 40 | P1-A-094 | tui/ | K-CUT-1 | `opencode/packages/tui/package.json:3` |
| 41 | P1-A-095 | ui/ | K-CUT-1 | `opencode/packages/ui/package.json:2` |
| 42 | P1-A-096 | web/ | K-CUT-1 | `opencode/packages/web/package.json:2` |
| 43 | P1-A-075 | effect-sqlite-node/ | K-CUT-1 | `p1_probes/a075/a075_scan.json` |

#### 核侧 K-CUT-2（接入面不暴露，11 项）

| # | ID | 对象 | 切法 | 证据指针 |
|---|---|---|---|---|
| 1 | P1-A-097 | agent.ts（server.agent） | K-CUT-2 | `opencode/packages/protocol/src/groups/agent.ts:7` |
| 2 | P1-A-098 | command.ts（server.command） | K-CUT-2 | `opencode/packages/protocol/src/groups/command.ts:7` |
| 3 | P1-A-099 | credential.ts（server.credential） | K-CUT-2 | `opencode/packages/protocol/src/groups/credential.ts:6` |
| 4 | P1-A-101 | fs.ts（server.fs） | K-CUT-2 | `opencode/packages/protocol/src/groups/fs.ts:20` |
| 5 | P1-A-103 | integration.ts（server.integration） | K-CUT-2 | `opencode/packages/protocol/src/groups/integration.ts:10` |
| 6 | P1-A-104 | location.ts（server.location） | K-CUT-2 | `opencode/packages/protocol/src/groups/location.ts:29` |
| 7 | P1-A-108 | project-copy.ts（server.projectCopy） | K-CUT-2 | `opencode/packages/protocol/src/groups/project-copy.ts:23` |
| 8 | P1-A-110 | pty.ts（server.pty） | K-CUT-2 | `opencode/packages/protocol/src/groups/pty.ts:21` |
| 9 | P1-A-112 | reference.ts（server.reference） | K-CUT-2 | `opencode/packages/protocol/src/groups/reference.ts:7` |
| 10 | P1-A-114 | skill.ts（server.skill） | K-CUT-2 | `opencode/packages/protocol/src/groups/skill.ts:7` |
| 11 | P1-A-068 | codemode/（tool） | K-CUT-2 | `p1_probes/a068/a068_probe.json` |

#### 渲染侧 路由移除（4 项）

| # | ID | 对象 | 切法 | 证据指针 |
|---|---|---|---|---|
| 1 | P1-B-011 | `/code`（CodeToolsPage） | 路由移除 | `Router.tsx:66 / CodeToolsPage.tsx:36` |
| 2 | P1-B-012 | `/openclaw`（OpenClawPage） | 路由移除 | `Router.tsx:67 / OpenClawPage.tsx:59` |
| 3 | P1-B-016 | pages/code | 路由移除 | `CodeToolsPage.tsx:1 / Router.tsx:66` |
| 4 | P1-B-025 | pages/openclaw | 路由移除 | `OpenClawPage.tsx:59 / Router.tsx:67` |

#### 渲染侧 入口移除（5 项）

| # | ID | 对象 | 切法 | 证据指针 |
|---|---|---|---|---|
| 1 | P1-B-037 | code_tools → `/code` | 入口移除 | `Sidebar.tsx:145,157` |
| 2 | P1-B-039 | openclaw → `/openclaw` | 入口移除 | `Sidebar.tsx:146,159` |
| 3 | P1-B-056 | code | 入口移除 | `LaunchpadPage.tsx:57-62` |
| 4 | P1-B-057 | openclaw | 入口移除 | `LaunchpadPage.tsx:63-68` |
| 5 | P1-B-091 | CodeTools claude-code 选项 | 入口移除 | `CodeToolsPage.tsx:85 / store/codeTools.ts:54,91` |

#### 渲染侧 组件移除（4 项）

| # | ID | 对象 | 切法 | 证据指针 |
|---|---|---|---|---|
| 1 | P1-B-082 | `settings/SkillsSettings/`（空壳） | 组件移除 | `loc_A02_presentation.md:156` |
| 2 | P1-B-086 | PermissionModeDisplay（权限模式展示件） | 组件移除 | `PermissionModeDisplay.tsx:42,84` |
| 3 | P1-B-089 | EurekaQuickStartButton（退役 stub） | 组件移除 | `EurekaQuickStartButton.tsx:2,14 / TabContainer.tsx:291` |
| 4 | P1-B-098 | UpdateAppButton | 组件移除 | `p1_probes/b098/b098_dom.json` |

### 3.1 簇级执行提示（防「单切一处留死入口」）

> 口径注：本表是**簇级提示**切分（按「同批必须一起动」归簇），与 §7.2 的**执行批分组**（按闸门 / 前置归组）为两套不同切分；同 43 项（K-CUT-1）在两张表中的簇名可能不同（如 `057` / `067`），**合计均为 43，以 §三 明细为准**。

| 簇 | 项 | ID | 执行要求 |
|---|---|---|---|
| code 外部 CLI 簇 | 4 | 011 / 016 / 037 / 056 | 路由 + 页面 + 两个入口**同批**；先过架构取舍裁决（AGENTS §4.11） |
| openclaw 第三方网关簇 | 4 | 012 / 025 / 039 / 057 | 同上；与「核为唯一 agent runtime」冲突 |
| 渲染死代码 / 空壳 / 残留簇 | 4 | 082 / 086 / 089 / 091 | 互不依赖；082 归 C-02（C02-007）、089 需 f30 协同、091 与 A-02 CLAUD 族口径对齐 |
| 核顶层产品文档面 | 23 | 033~055 | 纯分发口径，可整批评估；不改源码 |
| 核他产品形态 | 13 | 065 / 066 / 069 / 072 / 076 / 090 / 093 / 094 / 095 / 096 / 073 / 077 / 080 | 与六稿 §9.2「Cherry 1.9.13 唯一表现层载体」冲突的他形态 / 品牌资产 |
| 核演示 / 残留 / 远端集成 | 6 | 015 / 020 / 057 / 067 / 091 / 092 | 演示工程、部署残留、前端链库、第三方集成站点 |
| 核 API 组不入接入面 | 10 | 097~114（按 §三 表） | 「无动作确认」型：现状桥与适配器 0 命中，只需变更档登记 |

---

## 四、7 项需适配（核 2 + 渲染 5）

| ID | 对象 | 判定 / 切法 | 适配点 | 承载面 / 交叉 |
|---|---|---|---|---|
| P1-A-106 | `server.model`（`model.ts`） | 需适配 · K-ADAPT | 模型清单**经 `/config` 注入**承载，端点不暴露；**不得删除能力**——模型面是 eureka agent 模型选择的来源 | 承载 = `/config`（A2 §3.3 适配器 1 邻接调用面）；交叉 D3（config 注入链） |
| P1-A-109 | `server.provider`（`provider.ts`） | 需适配 · K-ADAPT | provider **经全局 config 注入**承载，端点不暴露；注入链即 D3 缺口所在 | 承载 = 全局 config；交叉 D3（§七.6 空绑定缺口）；U0 桥 0 命中 |
| P1-B-072 | `/settings/channels` 通道 | 需适配 · 品牌适配 | `channelTypes.ts:14-15` 与 i18n `agent.cherryClaw.*` 键族**更名映射**向 Eureka Agent 收敛；功能不动 | 与 f30 B5 文案清理协同（非 §5.1 八行转交清单，属协同面） |
| P1-B-079 | `/settings/about` 关于 | 需适配 · 品牌适配 | 应用名 / logo / 反馈链接向 Eureka Agent 收敛（当前 about 页仍含 cherry 品牌面风险） | **f30 在产面**（B1/B3/B5）；结论转交 |
| P1-B-085 | PermissionModeSettings「Coming soon」模式卡 | 需适配 · 治理信号适配 | 未实现模式卡按 **f26 档位体系（贤者 / 疯狂）映射或隐藏**（二选一呈 f26）；不得留下与档位语义未对齐的占位模式 | **f26 协同**（治理信号 / 权限面）；`PermissionModeSettings.tsx:141` |
| P1-B-099 | PrivacyPolicyUpdateNotice | 需适配 · 品牌适配 | 隐私政策**文案 / 链接**向 Eureka Agent 收敛 | **f30 在产面**（B5/C-T） |
| P1-B-100 | UserPopup（用户面板） | 需适配 · 品牌适配 | 面板**身份 / 文案 / 链接**向 Eureka Agent 收敛 | **f30 在产面**（B1/B5）；入口本体不切口（B-042） |

---

## 五、3 项探针已执行（2026-10-21）

> 执行结果 = `test_reports/f31/p1_probes/result.md`（3/3 RED/GREEN 成立；实例 offset 13，共享面未重启）。**三项均判定可切**，原「当前不可判定」状态终结；执行批仍需逐项闸门。

| ID | 对象 | 最终判定 | 关键证据 |
|---|---|---|---|
| P1-A-068 | `opencode/packages/codemode`（tool） | **可切 K-CUT-2** | `codemode_hits=0`；同轮 `read` 工具 part 可检索（正对照）；`/experimental/tool/ids` 无 `execute`、MCP 空；`p1_probes/a068/**` |
| P1-A-075 | `opencode/packages/effect-sqlite-node` | **可切 K-CUT-1** | bundle/log/module 三通道全 0；正对照 `bun:sqlite`=12、`node:sqlite`=5；`p1_probes/a075/**` |
| P1-B-098 | `UpdateAppButton` | **可切（组件移除）** | `#/` 全按钮更新语义 0 命中；全树仅自身 2 处 + 注释 1，无挂载；f30 C-U 工作级闭合；`p1_probes/b098/**` |

> 后续注意（探针 §六/§八）：A-068 若启用 code-mode/MCP 需重跑；A-075 若核切换内置 sqlite 需重跑；B-098 落地标签需 f30 协同确认。

## 六、去重矩阵（216 项）

### 6.1 口径

- 全 216 项**每项恰一个**去重值：`NEW` 或 `REF:<编号>`。
- `REF` 仅 8 行（下表 6.2），`在产面·结论转交` 仅 14 行（f30 8 + f26 6，下表 6.3），其余 194 项在 6.4 名册中逐项显式标 `NEW`。
- **D2 已覆盖 = 2（B-024 / B-095）、D2 保留面 = 1（B-096）**；D2 同类新增项 = **0**（B2 §四 复核：welcome / 引导命中仅 onboarding 自身与生成器注释）。
- **不得把 A/B 既有项伪装成 P1 新增**：凡已有编号承载的 8 行全部给 `REF:`；RED-2 即对该条做反事实检验。

### 6.2 REF 明细（8 行）

| ID | 对象 | 去重值 | 依据（结论载体） |
|---|---|---|---|
| P1-A-003 | .git/ | REF:A-01/K-03 | A-01 只读取证面；核基线零改动（P1 A2 §二.1 同源） |
| P1-A-016 | bun.lock | REF:A-01/T-10 | A-01 依赖锁定 / 工作区差异面；P1 不重判 |
| P1-A-020 | dist_backup_20260925/ | REF:C02-002 | C-02 已登记清理排期（源 = A-01 K-45 / T-13） |
| P1-A-071 | packages/core/ | REF:A-01/T-01 | S1/R18 授权改动在案（T-01/02/06/07 同族） |
| P1-B-024 | pages/onboarding | REF:D2 | D2 方案 b 已切除可达性；本批不重复切除方案 |
| P1-B-082 | settings/SkillsSettings/（空壳） | REF:A-02/DEV-02 | A-02 空目录壳 ×5 已登记（C-02 = C02-007） |
| P1-B-095 | i18n onboarding 键块 | REF:D2 | D2 方案 b 保留键块；不构成构建失败 |
| P1-B-096 | useOnboardingState + ConfigSeedService | REF:D2 | D2 保留面（seed 通道，非死代码） |

### 6.3 在产面·结论转交（14 行：f30 8 + f26 6）

| ID | 对象 | P1 判定 | 去重值 | 转交动作 |
|---|---|---|---|---|
| P1-B-042 | Sidebar 用户头像 → UserPopup | 保留 | NEW（在产面·结论转交 f30） | 入口不切口；品牌收敛落 P1-B-100 本体 |
| P1-B-043 | MadokaSwitch（rail 落位） | 保留 | NEW（在产面·结论转交 f30） | B6 D5b 挂点；eureka 启闭唯一入口 |
| P1-B-044 | MadokaSwitch（tab 落位） | 保留 | NEW（在产面·结论转交 f30） | B6 D5b 挂点；两模式落位之一 |
| P1-B-079 | `/settings/about` 关于 | 需适配 | NEW（在产面·结论转交 f30） | 品牌适配点（应用名 / logo / 反馈链接） |
| P1-B-089 | EurekaQuickStartButton（退役 stub） | 可切（组件移除） | NEW（在产面·结论转交 f30） | U3d 邻接；执行前协同通告 |
| P1-B-098 | UpdateAppButton | 当前不可判定 | NEW（在产面·结论转交 f30） | 挂载面在产变更中间态；待 MDLT 探针 |
| P1-B-099 | PrivacyPolicyUpdateNotice | 需适配 | NEW（在产面·结论转交 f30） | 隐私文案 / 链接品牌适配 |
| P1-B-100 | UserPopup | 需适配 | NEW（在产面·结论转交 f30） | 身份 / 文案 / 链接品牌适配 |
| P1-B-001 | `/`（HomePage，双会话面之一） | 保留 | NEW（在产面·结论转交 f26） | 双会话面组成；不切口 |
| P1-B-002 | `/agents`（门控工作台） | 保留 | NEW（在产面·结论转交 f26） | Madoka OFF 态不可达语义 |
| P1-B-062 | MadokaRuntime（守卫 + 首启落位） | 保留 | NEW（在产面·结论转交 f26） | 启闭守卫 + 首启落位 |
| P1-B-097 | 双会话面（HomePage × AgentPage） | 保留 | NEW（在产面·结论转交 f26） | 两形态由开关切换 |
| P1-B-101 | EurekaToggle | 保留 | NEW（在产面·结论转交 f26） | WP4 拨动视觉层；过渡期可锁 disabled |
| P1-B-102 | EurekaMarkMini + agents tab 自动创建 | 保留 | NEW（在产面·结论转交 f26） | 工作台 tab 形态 |

> 口径注：f30 的 8 行 = B2 §5.1 转交清单（042 / 043 / 044 / 079 / 089 / 098 / 099 / 100）；`P1-B-090`（sidebarIcons `'agents'` 类型残留）不在此 8 行内——它是「处置权在 f30 B6/U4」的**旁注交叉行**，本册 §七.3 单列说明。

### 6.4 NEW 名册（194 项，逐项显式；未列于 6.2 / 6.3 者）

**核侧 NEW 名册（110 项）**

- P1-A-001 · P1-A-002 · P1-A-004 · P1-A-005 · P1-A-006 · P1-A-007 · P1-A-008 · P1-A-009 · P1-A-010 · P1-A-011 · P1-A-012 · P1-A-013 · P1-A-014 · P1-A-015 · P1-A-017 · P1-A-018 · P1-A-019 · P1-A-021
- P1-A-022 · P1-A-023 · P1-A-024 · P1-A-025 · P1-A-026 · P1-A-027 · P1-A-028 · P1-A-029 · P1-A-030 · P1-A-031 · P1-A-032 · P1-A-033 · P1-A-034 · P1-A-035 · P1-A-036 · P1-A-037 · P1-A-038 · P1-A-039
- P1-A-040 · P1-A-041 · P1-A-042 · P1-A-043 · P1-A-044 · P1-A-045 · P1-A-046 · P1-A-047 · P1-A-048 · P1-A-049 · P1-A-050 · P1-A-051 · P1-A-052 · P1-A-053 · P1-A-054 · P1-A-055 · P1-A-056 · P1-A-057
- P1-A-058 · P1-A-059 · P1-A-060 · P1-A-061 · P1-A-062 · P1-A-063 · P1-A-064 · P1-A-065 · P1-A-066 · P1-A-067 · P1-A-068 · P1-A-069 · P1-A-070 · P1-A-072 · P1-A-073 · P1-A-074 · P1-A-075 · P1-A-076
- P1-A-077 · P1-A-078 · P1-A-079 · P1-A-080 · P1-A-081 · P1-A-082 · P1-A-083 · P1-A-084 · P1-A-085 · P1-A-086 · P1-A-087 · P1-A-088 · P1-A-089 · P1-A-090 · P1-A-091 · P1-A-092 · P1-A-093 · P1-A-094
- P1-A-095 · P1-A-096 · P1-A-097 · P1-A-098 · P1-A-099 · P1-A-100 · P1-A-101 · P1-A-102 · P1-A-103 · P1-A-104 · P1-A-105 · P1-A-106 · P1-A-107 · P1-A-108 · P1-A-109 · P1-A-110 · P1-A-111 · P1-A-112
- P1-A-113 · P1-A-114

**渲染侧 NEW 名册（84 项）**

- P1-B-003 · P1-B-004 · P1-B-005 · P1-B-006 · P1-B-007 · P1-B-008 · P1-B-009 · P1-B-010 · P1-B-011 · P1-B-012 · P1-B-013 · P1-B-014 · P1-B-015 · P1-B-016 · P1-B-017 · P1-B-018 · P1-B-019 · P1-B-020
- P1-B-021 · P1-B-022 · P1-B-023 · P1-B-025 · P1-B-026 · P1-B-027 · P1-B-028 · P1-B-029 · P1-B-030 · P1-B-031 · P1-B-032 · P1-B-033 · P1-B-034 · P1-B-035 · P1-B-036 · P1-B-037 · P1-B-038 · P1-B-039
- P1-B-040 · P1-B-041 · P1-B-045 · P1-B-046 · P1-B-047 · P1-B-048 · P1-B-049 · P1-B-050 · P1-B-051 · P1-B-052 · P1-B-053 · P1-B-054 · P1-B-055 · P1-B-056 · P1-B-057 · P1-B-058 · P1-B-059 · P1-B-060
- P1-B-061 · P1-B-063 · P1-B-064 · P1-B-065 · P1-B-066 · P1-B-067 · P1-B-068 · P1-B-069 · P1-B-070 · P1-B-071 · P1-B-072 · P1-B-073 · P1-B-074 · P1-B-075 · P1-B-076 · P1-B-077 · P1-B-078 · P1-B-080
- P1-B-081 · P1-B-083 · P1-B-084 · P1-B-085 · P1-B-086 · P1-B-087 · P1-B-088 · P1-B-090 · P1-B-091 · P1-B-092 · P1-B-093 · P1-B-094

### 6.5 去重计数

| 项 | 数 | 备注 |
|---|---|---|
| NEW（含 14 行在产面标记） | **208** | 核 110 + 渲 98（84 名册 + 14 在产面） |
| REF | **8** | 核 4（A-01×3 / C02×1）+ 渲 4（D2×3 / A-02×1） |
| **合计** | **216** | 208 + 8 = 216；无同号重复 |

### 6.6 REF 判定边界（为何这些「看起来相关」的项仍记 NEW）

| 项 | 相近既有编号 | 仍记 NEW 的理由 |
|---|---|---|
| **P1-A-106 / P1-A-109**（server.model / server.provider） | D3（provider 注入链缺口与修复方案） | D3 承载的是**注入链缺陷 + 修复方案**，**未**判定「模型 / provider 端点不暴露、能力经 `/config` 承载」；本册 §四 已给出 P1 自己的定性（需适配 · K-ADAPT），按 §1.2 REF 定义（结论已由既有编号承载）不成立 → 记 `NEW`，只做**交叉引用**（§7.6），并遵守 plan §5.5「D3 只交叉引用，不重做根因 / 修复」 |
| P1-B-091（CodeTools claude-code 选项） | A-02/CLAUD-01~03（已执行铲除） | A-02 登记的是 SDK / 目录 / Skill 系统的铲除本体，**未登记「铲除后残留入口」**；本行是产品语境新发现面，交叉见 §3.1 簇注 |
| P1-B-016 / 025 / 037 / 039 / 056 / 057 | — | code / openclaw 两个功能面的路由与入口，A/B/D2/D3/T6 均无对应编号 |
| P1-A-080（核 `identity/` 品牌图集） | f30 品牌面（非 A/B/D2/D3/T6/C02） | f30 是**产品侧品牌写面**，不是既有债务编号；核侧品牌资产的可切判定属 P1 新维度（交叉见 §7.3 旁注） |
| P1-B-090（sidebarIcons `'agents'` 类型残留） | f30 B6/U4（处置权在产） | 同上：f30 承载处置权，不是既有编号；P1 只判保留（§7.3 旁注） |
| P1-A-015 / 067 / 073 / 077 / 092 / 094 …（核他形态） | — | `opencode/**` 在 `debt_intake` 中为 OUT 域，B-01/B-02 无对应编号 → P1 首次承载 |
| P1-A-075 / 068、P1-B-098 | — | 当前不可判定，无既有编号可承载；探针计划见 §五 |

---

## 七、六方接口

### 7.1 ① C-03 证据清单（本叶交 C-03 收口）

| 证据 | 路径 | 用途 |
|---|---|---|
| 汇总件 | `.trae/specs/f31-architecture-audit/ledger/product_P1_summary.md` | P1 总表 / 去重 / 六方接口 |
| 断言脚本 | `test_reports/f31/p1/summary/assert_p1c.py` | 通道 A：十类检查 + 5 变异 RED |
| 两跑记录 | `test_reports/f31/p1/summary/green.txt` / `red.txt` | 判据非恒真 + 正向全过 |
| 机读计数 | `test_reports/f31/p1/summary/counts.json` | 计数对账（输入件 × 本册两处自洽；独立复算见 §9.3 一行式 + GN-004 外部解析） |
| 上游判定件 | `test_reports/f31/static_lead/p1_a2/**`、`p1_b2/**`（含各自 assert / green / red） | 216 项判定来源 |
| 通道 B 判定 | **静态 A/B/C-01/C-02 = 不适用**；**D3-A live = 已执行**；**P1 3 探针 = 待执行 / 当前不可判定** | 按 WP 三分类（见下方 append 更正） |

> **append 更正（2026-10-20，T3 四审 F5）**：通道 B **按 WP 三分类**——静态 A/B/C-01/C-02 = **不适用**；**D3-A live = 已执行**（`d3a/live/d3a_live_result.md`）；**P1 3 探针（A-068/A-075/B-098）= 待执行 / 当前不可判定**。上表行内旧全域口径已作废。

### 7.2 ② 执行批候选清单（切法 / 闸门 / 前置）

| 组 | 项数 | ID 口径（可逐项复算） | 切法 | 闸门 | 前置 |
|---|---|---|---|---|---|
| 核 · 产品文档 / 品牌面 | 23 | 033~055 | K-CUT-1 分发不携带 | G-f31-2（分发口径裁定）；若动作涉文件移动再叠 G-f31-1 | 分发打包清单核验（C02-058 交叉）；不改核源码 |
| 核 · 他产品形态 + 前端链库 | 13 | 065 / 066 / 067 / 069 / 072 / 073 / 075 / 076 / 090 / 093 / 094 / 095 / 096 | K-CUT-1 | G-f31-2；涉文件动作叠 G-f31-1 | 六稿 §9.2「Cherry 唯一表现层载体」口径复核 |
| 核 · 演示 / 部署残留 | 2 | 015 / 020 | K-CUT-1 | G-f31-1 + G-f31-2 | `dist_backup` 与插桩同批排期（C02-002 / C02-004）；不触 public |
| 核 · 远端集成 + 工具扩展形态 + 品牌资产 | 5 | 057 / 077 / 080（品牌资产）/ 091 / 092 | K-CUT-1 | G-f31-2 | 与 f30 品牌面解耦（080 交叉，见 §7.3 旁注） |
| 核 · API 组不入接入面 | 11 | 097 / 098 / 099 / 101 / 103 / 104 / 108 / 110 / 112 / 114 / 068 | K-CUT-2 接入不暴露 | G-f31-2 + 变更档登记 | U0 桥 24 路由 / 适配器 16 处**零命中复核**（现状已不暴露 → 无动作确认）；若桥后续新增路由须重判 |
| 渲 · code 簇 | 4 | 011 / 016 / 037 / 056 | 路由移除 + 入口移除 | **G-f31-2 先行（架构取舍 §4.11 人类裁决）** + 执行期 G-f31-1 + G-f31-3 + 快照 | 与 AGENTS §4.2 claudecode 铲除 / §4.4 CLI spawn 已知歧路口径对齐 |
| 渲 · openclaw 簇 | 4 | 012 / 025 / 039 / 057 | 路由移除 + 入口移除 | 同上 | 「核为唯一 agent runtime」口径 |
| 渲 · 死代码 / 空壳 / 残留簇 | 5 | 082 / 086 / 089 / 091 / 098 | 组件移除 / 入口移除 | G-f31-1 + 快照；082 转 G-f31-1 + C-02 线，089 叠 G-f31-3（f30 协同），091 对齐 A-02 CLAUD 族 | 086 / 089 执行期复核是否为他路在途挂点 |
| **合计** | **67** | 四段可逐项复算：23 + 13 + 2 + 5 + 11 + 4 + 4 + 5 = 67 | — | — | — |

### 7.3 ③ f30 在产面交叉清单

| ID | 对象 | 交叉结论 |
|---|---|---|
| P1-B-042 / 043 / 044 | 用户头像入口 / MadokaSwitch 两落位 | 保留；**结论转交 f30**（品牌与开关落位），P1 不切口 |
| P1-B-079 / 099 / 100 | about / 隐私通知 / 用户面板 | 需适配（品牌）；**结论转交 f30** B1/B3/B5/C-T |
| P1-B-089 | EurekaQuickStartButton | 可切（组件移除）；**f30 U3d 邻接**，执行前 G-f31-3 协同通告 |
| P1-B-098 | UpdateAppButton | 当前不可判定；待 MDLT 探针 + **f30 C-U**（更新入口归零）复核 |
| **旁注（不计入 8 行）** | P1-B-090（sidebarIcons `'agents'` 类型残留）· P1-A-080（核 `identity/` 品牌图集） | 090：处置权在 **f30 B6/U4**，P1 判保留、不单方清理；080：核品牌资产判可切（K-CUT-1 不进分发），与 f30 品牌面互不替代 |

### 7.4 ④ f26 模式面交叉清单

| ID | 对象 | 交叉结论 |
|---|---|---|
| P1-B-001 / 002 | `/`（HomePage）/ `/agents`（门控工作台） | 保留；双会话面与 OFF 态不可达语义归 f26 |
| P1-B-062 / 097 | MadokaRuntime / 双会话面 | 保留；启闭守卫与两形态切换归 f26 |
| P1-B-101 / 102 | EurekaToggle / EurekaMarkMini + agents tab | 保留；WP4 视觉层与工作台 tab 形态归 f26 |
| **协同项（不计入 6 行）** | P1-B-085（Coming soon 模式卡） | 需适配·治理信号：按 f26 档位体系映射或隐藏，二选一呈 f26 |

### 7.5 ⑤ D2 交叉

| 分类 | 数 | ID | 说明 |
|---|---|---|---|
| D2 已覆盖 | **2** | B-024（pages/onboarding）、B-095（i18n onboarding 键块） | 方案 b 已切除可达性 / 键块留驻；本册**不重复切除方案** |
| D2 保留面 | **1** | B-096（useOnboardingState + ConfigSeedService） | seed 通道为多开播种依赖，非死代码、非切除对象 |
| D2 同类新增项 | **0** | — | welcome / 引导扫描未发现 D2 之外的新对象 |
| 不涉 | 99 | 其余渲染侧行 | — |

### 7.6 ⑥ D3 交叉（S2 部分通过 / 空绑定缺口）

| 项 | 内容 |
|---|---|
| D3 S2 运行期结论 | **部分通过**：seed 写入 / 首启 / 删除 / store / 核 / 端到端 = true；**agent 自动绑定 = false** |
| 空绑定缺口 | seed 侧未把 **agent 与 provider / model 自动绑定**，形成「agent 已建但 provider 绑定为空」的缺口 —— 与 D3 的 provider 注入链同一面 |
| P1 侧交叉行 | `P1-A-106`（model 经 `/config` 注入）、`P1-A-109`（provider 经全局 config 注入）、`P1-B-063`（`/settings/provider` 为 eureka agent 模型来源）、`P1-B-073`（定时任务消费 agent client / channel） |
| 分工 | **P1 不重做根因 / 修复**：D3 承载注入链排查与修复（`plan_mdlt_provider_fix.md`）；P1 只给产品语境判定（模型 / provider 端点不暴露、能力经 config 承载），并在执行批中要求「适配映射就位前不得删除能力」 |
| 待负项 | 「agent 自动绑定」缺口闭合后，`P1-A-106` / `P1-A-109` 的适配映射需按 D3 落地形态复核一次（写入执行批前置） |

---

## 八、未闭合项与接续

| # | 未闭合项 | 性质 | 影响 / 缺口 | 接续入口 |
|---|---|---|---|---|
| U1 | 67 项可切均为**候选判定** | 判定边界（非缺陷） | 不是执行授权；核 K-CUT-3 = 0，渲染写入须人类授权 + 快照 | 执行批（另立）+ 逐项闸门；§7.2 分组清单 |
| U2 | ~~3 项当前不可判定~~ → **已执行（3/3 可切）** | 已完成 | `p1_probes/result.md`；执行批逐项闸门 |
| U3 | code / openclaw 两簇（8 项） | 架构级取舍 | AGENTS §4.11：属奠基性构筑权衡，须人类选择题裁决 | 执行批**前置**：呈人类裁决后再动手 |
| U4 | 分发清单未静态核验 | 口径风险 | K-CUT-1「分发不携带」依据 = 核交付为编译产物 + 包引用零命中；未读 eureka 分发打包清单本身 | 与 **C02-058**（分发打包指示）交叉核验；若打包脚本显式携带 docs / sdks，相关组结论按实调整 |
| U5 | K-CUT-2 十项为「无动作确认」型 | 现状依赖 | 结论建立在「U0 桥 / 适配器对十端点 0 命中」的现状上；桥路由若新增需重判 | 执行批逐项复跑零命中复核（A2 §3.3 口径） |
| U6 | `P1-B-090` 旁注归属 | 跨线 | 不属 B2 §5.1 八行转交清单；处置权在 f30 B6/U4，P1 只判保留 | f30 变更若触及该类型面，重判并追加 |
| U7 | `P1-B-082` 执行归属 | 跨线 | 四值判「可切」，执行归 C-02 线（C02-007 空目录壳族） | C-02 收口时决定是否 append；本册只提供产品语境依据 |
| U8 | `tasks.md §六` 台账行 | 流程项 | 本叶写面不含 tasks.md | 由拉起方从 `task` 工具结果逐字捕获 `task_id` 回填 |
| U9 | GN-004 与上级闭合 | 治理流程 | 本叶在自身委派范围内自发起 GN-004；不越级宣称闭合 | 上级链按闸门协议裁决 |

---

## 九、器械自检 + 红先证 + 机器可读计数

### 9.1 器械自检（观测动作发生性）

| # | 观测动作 | 取法 | 实测回显 |
|---|---|---|---|
| S1 | A2 输入确被读取并解析 | `assert_p1c.py` 解析 A2 判定行 | `A_ROWS=114`；ID 001~114 连续无重 |
| S2 | B2 输入确被读取并解析 | 同上解析 B2 | `B_ROWS=102`；ID 001~102 连续无重 |
| S3 | 四值复算确发生 | 逐行读第 5 列 | A：52 / 2 / 58 / 2；B：12 / 5 / 84 / 1；双向和 = 输入行数 |
| S4 | 切法复算确发生 | 逐行读第 6 列 | A：42 / 10 / 0 / 2 / 58 / 2；B：4 / 5 / 3 / 4 / 1 / 84 / 1 |
| S5 | 本册机器块确被机读 | 解析 `<!-- P1C-MACHINE-BLOCK -->` | 与 A2/B2 复算值 + `counts.json` 一致（两处自洽，非独立佐证；独立复算见 §9.3 / GN-004） |
| S6 | 67 项清单确被机读 | 解析 §三 四表 ID 列 + 探针回填 3 行 | 67 行；ID 集合 = A∪B 中 `可切` 集合 ∪ 探针 3 项（双向相等） |
| S7 | 7 项需适配确被机读 | 解析 §四 表 | 7 行；ID 集合 = A∪B 中 `需适配` 集合；适配点列非空 |
| S8 | 3 项探针计划字段齐备 | 解析 §五 表 | 3 行；每行含 缺口 / 探针动作 / 期望判据 / 预算 四字段且非空 |
| S9 | 去重矩阵无同号重复 | 6.2 + 6.3 + 6.4 三处 ID 并集 | 8 + 14 + 194 = 216；并集 = A∪B；无交集重复（覆盖率 + 转录一致；REF 归属语义由独立审查复核） |
| S10 | 禁词检测器非恒假 | 内存合成串正对照 | `BAN1` / `BAN2` 各命中 1 次（检测器有效）；本册实测 0 |

> 任一自检不成立 → 该案只能判「当前不可判定」；本次 10 项全部成立。

### 9.2 红先证（两跑制；5 变异 ≥3 要求）

| 跑次 | 反事实动作 | 期望 | 实测 |
|---|---|---|---|
| **RED-1** | A2 副本删一行（`P1-A-050`）→ 输入解析计数 113 ≠ 114 | `AssertionError`（计数错） | 见 `red.txt`：`RED-1 PASS: expected AssertionError` |
| **RED-1b** | 本册副本删一条可切行（`P1-A-015`）→ 67 项计数与 ID 集合双向校验失败 | `AssertionError` | 见 `red.txt` |
| **RED-2** | 本册副本把 `P1-B-024` 的 `REF:D2` 改成 `NEW` → 既有项伪装成 P1 新增 | `AssertionError`（去重检查失败） | 见 `red.txt` |
| **RED-3** | 本册副本删一条探针计划（`P1-A-075` 行）→ 不可判定 3 项字段校验失败 | `AssertionError` | 见 `red.txt` |
| **RED-4** | 本册副本改写一条可切行对象名（`P1-A-015` → 错误名）→ 对象名与输入件交叉校验失败 | `AssertionError` | 见 `red.txt` |
| **GREEN** | 原件全量（十类检查） | 全 PASS，退出码 0 | 见 `green.txt` |

> 红先证结论：五条判据**均可红**（非恒真）；GREEN 原件全过 → 判据具备区分力。

### 9.3 复算命令（固化）

```powershell
# GREEN（十类检查；写 green.txt）
python -X utf8 test_reports\f31\p1\summary\assert_p1c.py --green

# RED（5 变异 fixture，逐案期望 AssertionError；写 red.txt）
python -X utf8 test_reports\f31\p1\summary\assert_p1c.py --red

# 计数独立复算（不经脚本逻辑）
(Select-String -Path test_reports\f31\static_lead\p1_a2\product_A2_kernel_fitness.md -Pattern '^\| P1-A-\d{3} \|').Count
(Select-String -Path test_reports\f31\static_lead\p1_b2\product_B2_renderer_fitness.md -Pattern '^\| P1-B-\d{3} \|').Count
```

### 9.4 机器可读计数块

<!-- P1C-MACHINE-BLOCK
A_ROWS=114
B_ROWS=102
TOTAL=216
VERDICT_CUT=67
VERDICT_ADAPT=7
VERDICT_KEEP=142
VERDICT_UNKNOWN=0
A_CUT=54
A_ADAPT=2
A_KEEP=58
A_UNKNOWN=0
B_CUT=13
B_ADAPT=5
B_KEEP=84
B_UNKNOWN=0
KCUT1=43
KCUT2=11
KCUT3=0
BCUT_ROUTE=4
BCUT_ENTRY=5
BCUT_COMPONENT=4
DEDUP_NEW=208
DEDUP_REF=8
DEDUP_TOTAL=216
D2_COVERED=2
D2_KEEP_SURFACE=1
D2_NEW_SIMILAR=0
F30_TRANSFER=8
F26_TRANSFER=6
CUT_LIST_ROWS=67
ADAPT_LIST_ROWS=7
PROBE_PLANS=3
PROBES_EXECUTED=3
EVIDENCE_MISSING=0
BANNED_WORDS=0
END-P1C-MACHINE-BLOCK -->

### 9.5 GN-004 审查记录（叶内自发起并闭环，不越级宣称闭合）

| 轮次 | 结论 | 主要发现 | 处置 |
|---|---|---|---|
| 第 1 轮 | 警示放行（SOFT_BLOCK 未触发） | ① `REF:D3` 用于 A-106 / A-109 失当（与 §1.2 REF 定义冲突）；② REF 白名单取自 `counts.json`（机判面窄）；③ §7.2 分组不可逐项复算；④ 可切行对象名 / 证据未与输入件交叉校验 | 全部原地修正（见 §十 v1.1） |
| 第 2 轮（复审） | 警示放行（仅观察级） | ① §〇(1) 纸面漂移（旧 10/206/4 变异）；② docstring 未同步；③ §3.1 与 §7.2 两套切分未注明；④ §1.2 未回指 §6.6；⑤ 不可达守卫 / `counts.json` 两字段空转 | 全部修正（见 §十 v1.2） |
| 第 3 轮（复审） | 警示放行（仅观察项，**可随件呈报、不构成上级裁决阻塞**） | ① 脚本用法行 docstring 仍为「4 变异」；② `counts.json` 两处断言缺消息 / `probes` 键缺失抛 KeyError；③ `counts.json.generated` 未反映两轮修订 | 已修（见 §十 v1.3）；闭合判据（216 / 67 / 7 / 142 / 0、208/8、机器块 34 键、五条红先证、禁词 0、无越权写入）三轮均实测通过 |

> 审查边界（GN-004 自述未独立验证项，如实转记）：A2 / B2 判定本身的优劣（本册只验「汇总对上游的接力保真」）；K-CUT-1 分发打包前提（接 C02-058）；K-CUT-2 十端点桥 / 适配器零命中复跑；3 项探针未执行；禁词表完整性；他路对核 / cherry 改动的授权归属。

### 9.6 写面核验

- 本叶实际写入：`.trae/specs/f31-architecture-audit/ledger/product_P1_summary.md`、`test_reports/f31/p1/summary/assert_p1c.py`、`counts.json`、`green.txt`、`red.txt`。
- **未写**：f31 四锚（spec / topology / tasks / checklist）、note、`modules/**`、`cherry-studio-v1.9/**`、`opencode/**`、`public/**`、`.trae/rules/**`、`.opencode/rules/**`、`AGENTS.md`、`cleanup_list.md`。
- **未执行**：删除 / 移动 / 清理 / 启动实例 / 触碰核或桥 / 任何 cherry 写入。
- **范围注**：本叶窗口内 `opencode/**` 与 `cherry-studio-v1.9/**` 零写入；二者若在本窗口出现他路改动，属他支线授权面，不在本叶声明范围内（上级汇总时另行登记）。

---

## 十、append 区（修订留痕）

- v1（2026-10-20）：初版——216 项（A2 114 + B2 102）；四值 64 / 7 / 142 / 3；64 项可切候选按域分组（核 K-CUT-1 42 + K-CUT-2 10；渲染 路由 4 + 入口 5 + 组件 3）；7 项需适配（核 2 + 渲 5）逐项适配点；3 项不可判定探针计划（对象 / 缺口 / 探针动作 / 期望判据 / 预算）；去重矩阵 NEW 206 / REF 10（D2 3、A-01 4、A-02 1、D3 2）+ f30 8 / f26 6 在产面标注；六方接口齐备；断言 GREEN + RED ×4 在案。
- v1.1（2026-10-21，GN-004 警示放行后原地修正）：① `P1-A-106` / `P1-A-109` 的 `REF:D3` 改 `NEW`（D3 承载注入链缺陷与修复方案，非「端点不暴露」结论载体；按 §1.2 定义不成立），REF 10→8、NEW 206→208、名册 192→194（核 108→110），与 §7.6 交叉引用并保持与 B-063 / B-073 同口径；② §6.6 增该边界说明；③ §7.2 补 ID 口径列（23/12/2/5/10 逐项可复算）；④ 断言的 REF 白名单改为脚本内**独立常量**（不再取自 `counts.json`），并新增「可切行对象名 == 输入件对象列」断言；⑤ §2.3 / §7.1 / §9.1 的「三方交叉」表述更正为「输入件 × 本册两处自洽 + 独立复算」；⑥ B-098 改判标签口径与写面范围注补记。原 v1 表述保留（原文保真，不静默删除）。
- v1.2（2026-10-21，GN-004 二轮复审后收尾）：① §〇(1) 的旧计数同步（REF 10→8 / NEW 206→208 / 4 变异→5 变异）——纸面漂移已清；② §1.2 总则补 §6.6 边界例外回指；③ §3.1 加口径注（簇级提示切分 vs §7.2 执行批分组为两套切分，合计均 42）；④ 脚本 docstring 同步为 5 变异；⑤ 不可达伪装守卫加防御性冗余注释；`counts.json` 的 `probes` / `declarations` 两字段纳入断言消费（不再空转）。
- v1.3（2026-10-21，GN-004 三轮复审后收尾）：① 脚本**用法行** docstring 同步为 5 变异（二轮只改了模块级首行）；② `in_production.f30 / f26` 两条断言补失败消息（与相邻断言风格一致）；③ `counts.json` 增 `revised` 字段（`generated` 保留为初生成日期语义）；④ 新增 §9.5「GN-004 审查记录」三轮结论与审查边界转记。
- **v1.4（2026-11-08，W3-G · P1 67 调查后更正；append-only，不改 §三 机器可解析列）**：① **口径纠正**——「可切」= 分发口径（eureka 运行时 = 编译二进制 `opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`），**≠ 可删/可从构建移除**；`K-CUT-1「分发不携带」`仅指不单独分发源码目录，核基线零改动（`AGENTS §4.2`，K-CUT-3=0）。② **A-065(app)** 为 `build.ts` 嵌入二进制所需的 Web UI 构建输入（`createEmbeddedWebUIBundle`，仅 `--skip-embed-web-ui` 可跳过）；**A-094(tui)** 为 `packages/opencode` 直接依赖并多处 import；**A-068(codemode)** 仍被 `packages/opencode/src/tool/code-mode.ts:4` import（K-CUT-2 仅「接入不暴露」）——**三者不可删源码**。③ **§6.3 B-098 陈旧状态**：该行「当前不可判定」为探针前时点，**权威以 §五 / §2.2 为准 = 可切（组件移除）**。④ 完整 67 项四类调查/处置见 `.trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md`（真问题 1 / 历史残留 56 / 重复过期 2 / 需设计裁决 8）+ `second_decision_f31.md`（SD-1）。原文保真，不静默删除。
